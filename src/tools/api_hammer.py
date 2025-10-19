"""
API Hammer module for API stress testing.

This module provides the APIHammer class which is responsible for stress testing
REST APIs with configurable request patterns and comprehensive metrics collection.
"""

import asyncio
import logging
import time
import json
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass
from enum import Enum
import aiohttp
import statistics

logger = logging.getLogger(__name__)


class HTTPMethod(Enum):
    """Enumeration of supported HTTP methods."""
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    DELETE = "DELETE"
    PATCH = "PATCH"
    HEAD = "HEAD"
    OPTIONS = "OPTIONS"


@dataclass
class APITestConfig:
    """Configuration for API testing."""
    base_url: str
    endpoints: List[str]
    method: Union[str, HTTPMethod] = HTTPMethod.GET
    total_requests: int = 1000
    concurrent_requests: int = 10
    duration: Optional[int] = None  # seconds
    headers: Optional[Dict[str, str]] = None
    body: Optional[Union[str, Dict[str, Any]]] = None
    auth: Optional[Dict[str, str]] = None
    timeout: int = 30
    follow_redirects: bool = True


@dataclass
class APITestMetrics:
    """Metrics collected during API testing."""
    total_requests: int
    successful_requests: int
    failed_requests: int
    status_code_distribution: Dict[int, int]
    average_response_time: float
    min_response_time: float
    max_response_time: float
    p95_response_time: float
    p99_response_time: float
    requests_per_second: float
    bytes_received: int
    errors: List[str]


class APIHammer:
    """
    API testing tool for stress testing REST APIs.
    
    The APIHammer is capable of:
    - Testing multiple endpoints simultaneously
    - Supporting various HTTP methods and authentication
    - Collecting detailed performance metrics
    - Handling different request patterns and payloads
    """
    
    def __init__(self, config):
        """Initialize the APIHammer with configuration.
        
        Args:
            config: Global configuration object
        """
        self.config = config
        self.session: Optional[aiohttp.ClientSession] = None
        self.is_running = False
        self._stop_event = asyncio.Event()
        
    async def execute(self, test_config: Dict[str, Any]) -> APITestMetrics:
        """
        Execute an API stress test with the given configuration.
        
        Args:
            test_config: Configuration dictionary for the API test
            
        Returns:
            APITestMetrics object containing test results
        """
        config = APITestConfig(**test_config)
        self.is_running = True
        self._stop_event.clear()
        
        logger.info(f"Starting API test against {config.base_url}")
        logger.info(f"Endpoints: {config.endpoints}, Total requests: {config.total_requests}")
        
        # Prepare authentication if provided
        auth = None
        if config.auth:
            auth = self._prepare_auth(config.auth)
        
        # Create HTTP session
        connector = aiohttp.TCPConnector(limit=config.concurrent_requests * 2)
        timeout = aiohttp.ClientTimeout(total=config.timeout)
        self.session = aiohttp.ClientSession(
            connector=connector,
            timeout=timeout,
            headers=config.headers,
            auth=auth
        )
        
        try:
            # Execute the API test
            metrics = await self._run_api_test(config)
            logger.info("API test completed successfully")
            return metrics
            
        finally:
            if self.session:
                await self.session.close()
            self.is_running = False
    
    async def _run_api_test(self, config: APITestConfig) -> APITestMetrics:
        """Run the actual API test with the given configuration."""
        start_time = time.time()
        response_times = []
        status_codes = {}
        successful_requests = 0
        failed_requests = 0
        bytes_received = 0
        errors = []
        
        # Prepare request body
        body = None
        if config.body:
            if isinstance(config.body, dict):
                body = json.dumps(config.body)
            else:
                body = config.body
        
        # Create semaphore to limit concurrent requests
        semaphore = asyncio.Semaphore(config.concurrent_requests)
        
        # Create tasks for requests
        tasks = []
        for i in range(config.total_requests):
            # Select endpoint for this request
            endpoint = config.endpoints[i % len(config.endpoints)]
            url = f"{config.base_url.rstrip('/')}/{endpoint.lstrip('/')}"
            
            task = asyncio.create_task(
                self._make_request(
                    semaphore, 
                    config.method.value if isinstance(config.method, HTTPMethod) else config.method,
                    url, 
                    body,
                    start_time + (config.duration if config.duration else 3600)
                )
            )
            tasks.append(task)
        
        # Wait for all requests to complete
        request_results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Aggregate results from all requests
        for result in request_results:
            if isinstance(result, Exception):
                logger.debug(f"Request failed: {result}")
                failed_requests += 1
                errors.append(str(result))
            else:
                request_metrics = result
                response_times.append(request_metrics["response_time"])
                status_code = request_metrics["status_code"]
                status_codes[status_code] = status_codes.get(status_code, 0) + 1
                
                if 200 <= status_code < 400:
                    successful_requests += 1
                else:
                    failed_requests += 1
                
                bytes_received += request_metrics["bytes_received"]
        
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
        
        return APITestMetrics(
            total_requests=total_requests,
            successful_requests=successful_requests,
            failed_requests=failed_requests,
            status_code_distribution=status_codes,
            average_response_time=avg_response_time,
            min_response_time=min_response_time,
            max_response_time=max_response_time,
            p95_response_time=p95_response_time,
            p99_response_time=p99_response_time,
            requests_per_second=requests_per_second,
            bytes_received=bytes_received,
            errors=errors[:10]  # Limit to first 10 errors
        )
    
    async def _make_request(
        self, 
        semaphore: asyncio.Semaphore,
        method: str,
        url: str,
        body: Optional[str],
        end_time: float
    ) -> Dict[str, Any]:
        """Make a single HTTP request with metrics collection."""
        async with semaphore:
            if time.time() > end_time or self._stop_event.is_set():
                return {
                    "response_time": 0,
                    "status_code": 0,
                    "bytes_received": 0
                }
            
            request_start = time.time()
            
            try:
                async with self.session.request(
                    method=method,
                    url=url,
                    data=body
                ) as response:
                    response_data = await response.read()
                    request_time = time.time() - request_start
                    
                    return {
                        "response_time": request_time,
                        "status_code": response.status,
                        "bytes_received": len(response_data)
                    }
                    
            except Exception as e:
                logger.debug(f"Request to {url} failed: {e}")
                raise
    
    def _prepare_auth(self, auth_config: Dict[str, str]) -> Optional[aiohttp.BasicAuth]:
        """Prepare authentication based on configuration."""
        auth_type = auth_config.get("type", "").lower()
        
        if auth_type == "basic":
            username = auth_config.get("username")
            password = auth_config.get("password")
            if username and password:
                return aiohttp.BasicAuth(username, password)
        
        # Add other authentication methods as needed
        # (Bearer token, API key, etc.)
        
        return None
    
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
        """Stop the currently running API test."""
        logger.info("Stopping API test")
        self._stop_event.set()
        self.is_running = False
    
    async def cleanup(self):
        """Clean up resources used by the APIHammer."""
        if self.session:
            await self.session.close()
        logger.info("APIHammer cleanup completed")