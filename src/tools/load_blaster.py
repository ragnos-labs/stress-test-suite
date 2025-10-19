"""
Load Blaster module for high-volume traffic generation.

This module provides the LoadBlaster class which is responsible for generating
high-volume traffic to test system capacity and performance under load.
"""

import asyncio
import logging
import time
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
import aiohttp
import statistics

logger = logging.getLogger(__name__)


@dataclass
class LoadTestConfig:
    """Configuration for load testing."""
    target_url: str
    concurrent_users: int
    duration: int  # seconds
    ramp_up_time: int  # seconds
    request_rate: int  # requests per second
    method: str = "GET"
    headers: Optional[Dict[str, str]] = None
    body: Optional[str] = None


@dataclass
class LoadTestMetrics:
    """Metrics collected during load testing."""
    total_requests: int
    successful_requests: int
    failed_requests: int
    average_response_time: float
    min_response_time: float
    max_response_time: float
    p95_response_time: float
    p99_response_time: float
    requests_per_second: float
    bytes_transferred: int


class LoadBlaster:
    """
    Load testing tool for generating high-volume traffic.
    
    The LoadBlaster is capable of:
    - Generating concurrent user traffic
    - Gradual ramp-up of load
    - Collecting detailed performance metrics
    - Supporting various HTTP methods and configurations
    """
    
    def __init__(self, config):
        """Initialize the LoadBlaster with configuration.
        
        Args:
            config: Global configuration object
        """
        self.config = config
        self.session: Optional[aiohttp.ClientSession] = None
        self.is_running = False
        self._stop_event = asyncio.Event()
        
    async def execute(self, test_config: Dict[str, Any]) -> LoadTestMetrics:
        """
        Execute a load test with the given configuration.
        
        Args:
            test_config: Configuration dictionary for the load test
            
        Returns:
            LoadTestMetrics object containing test results
        """
        config = LoadTestConfig(**test_config)
        self.is_running = True
        self._stop_event.clear()
        
        logger.info(f"Starting load test against {config.target_url}")
        logger.info(f"Concurrent users: {config.concurrent_users}, Duration: {config.duration}s")
        
        # Create HTTP session
        connector = aiohttp.TCPConnector(limit=config.concurrent_users * 2)
        timeout = aiohttp.ClientTimeout(total=30)
        self.session = aiohttp.ClientSession(
            connector=connector,
            timeout=timeout,
            headers=config.headers
        )
        
        try:
            # Execute the load test
            metrics = await self._run_load_test(config)
            logger.info("Load test completed successfully")
            return metrics
            
        finally:
            if self.session:
                await self.session.close()
            self.is_running = False
    
    async def _run_load_test(self, config: LoadTestConfig) -> LoadTestMetrics:
        """Run the actual load test with the given configuration."""
        start_time = time.time()
        response_times = []
        successful_requests = 0
        failed_requests = 0
        bytes_transferred = 0
        
        # Calculate ramp-up delay between users
        ramp_delay = config.ramp_up_time / max(config.concurrent_users - 1, 1)
        
        # Create tasks for concurrent users
        tasks = []
        for i in range(config.concurrent_users):
            # Schedule user start with ramp-up delay
            delay = i * ramp_delay
            task = asyncio.create_task(
                self._user_simulation(config, delay, start_time + config.duration)
            )
            tasks.append(task)
        
        # Wait for all users to complete
        user_results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Aggregate results from all users
        for result in user_results:
            if isinstance(result, Exception):
                logger.error(f"User simulation failed: {result}")
                failed_requests += 1
            else:
                user_metrics = result
                response_times.extend(user_metrics["response_times"])
                successful_requests += user_metrics["successful_requests"]
                failed_requests += user_metrics["failed_requests"]
                bytes_transferred += user_metrics["bytes_transferred"]
        
        # Calculate final metrics
        total_requests = successful_requests + failed_requests
        actual_duration = time.time() - start_time
        
        if response_times:
            avg_response_time = statistics.mean(response_times)
            min_response_time = min(response_times)
            max_response_time = max(response_times)
            p95_response_time = self._percentile(response_times, 95)
            p99_response_time = self._percentile(response_times, 99)
        else:
            avg_response_time = min_response_time = max_response_time = 0
            p95_response_time = p99_response_time = 0
        
        requests_per_second = total_requests / actual_duration if actual_duration > 0 else 0
        
        return LoadTestMetrics(
            total_requests=total_requests,
            successful_requests=successful_requests,
            failed_requests=failed_requests,
            average_response_time=avg_response_time,
            min_response_time=min_response_time,
            max_response_time=max_response_time,
            p95_response_time=p95_response_time,
            p99_response_time=p99_response_time,
            requests_per_second=requests_per_second,
            bytes_transferred=bytes_transferred
        )
    
    async def _user_simulation(
        self, 
        config: LoadTestConfig, 
        start_delay: float, 
        end_time: float
    ) -> Dict[str, Any]:
        """Simulate a single user's behavior during the load test."""
        await asyncio.sleep(start_delay)
        
        response_times = []
        successful_requests = 0
        failed_requests = 0
        bytes_transferred = 0
        
        # Calculate request interval based on request rate
        request_interval = 1.0 / config.request_rate if config.request_rate > 0 else 0
        
        while time.time() < end_time and not self._stop_event.is_set():
            request_start = time.time()
            
            try:
                # Make HTTP request
                async with self.session.request(
                    method=config.method,
                    url=config.target_url,
                    data=config.body
                ) as response:
                    response_data = await response.read()
                    request_time = time.time() - request_start
                    
                    response_times.append(request_time)
                    bytes_transferred += len(response_data)
                    
                    if response.status < 400:
                        successful_requests += 1
                    else:
                        failed_requests += 1
                        
            except Exception as e:
                logger.debug(f"Request failed: {e}")
                failed_requests += 1
            
            # Wait for next request interval
            if request_interval > 0:
                elapsed = time.time() - request_start
                sleep_time = max(0, request_interval - elapsed)
                await asyncio.sleep(sleep_time)
        
        return {
            "response_times": response_times,
            "successful_requests": successful_requests,
            "failed_requests": failed_requests,
            "bytes_transferred": bytes_transferred
        }
    
    def _percentile(self, data: List[float], percentile: float) -> float:
        """Calculate the percentile value of a list of numbers."""
        if not data:
            return 0
        sorted_data = sorted(data)
        index = (percentile / 100) * (len(sorted_data) - 1)
        if index.is_integer():
            return sorted_data[int(index)]
        else:
            lower = sorted_data[int(index)]
            upper = sorted_data[int(index) + 1]
            return lower + (upper - lower) * (index - int(index))
    
    async def stop(self):
        """Stop the currently running load test."""
        logger.info("Stopping load test")
        self._stop_event.set()
        self.is_running = False
    
    async def cleanup(self):
        """Clean up resources used by the LoadBlaster."""
        if self.session:
            await self.session.close()
        logger.info("LoadBlaster cleanup completed")