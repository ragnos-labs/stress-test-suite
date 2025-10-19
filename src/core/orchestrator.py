"""
Test Orchestrator module for coordinating stress testing activities.

This module provides the TestOrchestrator class which is responsible for
coordinating the execution of various stress testing tools, managing
their lifecycle, and aggregating results.
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum

from .config import Configuration
from ..tools.load_blaster import LoadBlaster
from ..tools.api_hammer import APIHammer
from ..tools.chaos_monkey import ChaosMonkey

logger = logging.getLogger(__name__)


class TestStatus(Enum):
    """Enumeration for test execution status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class TestResult:
    """Data class representing test execution results."""
    test_id: str
    tool_type: str
    status: TestStatus
    start_time: float
    end_time: Optional[float]
    metrics: Dict[str, Any]
    errors: List[str]


class TestOrchestrator:
    """
    Main orchestrator for stress testing operations.
    
    The TestOrchestrator is responsible for:
    - Managing test execution lifecycle
    - Coordinating multiple testing tools
    - Aggregating and reporting results
    - Handling test configuration and scheduling
    """
    
    def __init__(self, config: Configuration):
        """Initialize the TestOrchestrator with configuration.
        
        Args:
            config: Configuration object containing test settings
        """
        self.config = config
        self.active_tests: Dict[str, Any] = {}
        self.test_results: List[TestResult] = []
        self.tools = {
            "load_blaster": LoadBlaster(config),
            "api_hammer": APIHammer(config),
            "chaos_monkey": ChaosMonkey(config)
        }
        
    async def schedule_test(self, test_type: str, test_config: Dict[str, Any]) -> str:
        """
        Schedule a stress test for execution.
        
        Args:
            test_type: Type of test to run (load_blaster, api_hammer, chaos_monkey)
            test_config: Configuration specific to the test
            
        Returns:
            Test ID for tracking the test execution
            
        Raises:
            ValueError: If test_type is not supported
        """
        if test_type not in self.tools:
            raise ValueError(f"Unsupported test type: {test_type}")
            
        test_id = f"{test_type}_{int(asyncio.get_event_loop().time())}"
        
        test_info = {
            "id": test_id,
            "type": test_type,
            "config": test_config,
            "status": TestStatus.PENDING,
            "tool": self.tools[test_type]
        }
        
        self.active_tests[test_id] = test_info
        logger.info(f"Scheduled test {test_id} of type {test_type}")
        
        return test_id
    
    async def execute_test(self, test_id: str) -> TestResult:
        """
        Execute a scheduled stress test.
        
        Args:
            test_id: ID of the test to execute
            
        Returns:
            TestResult object containing execution results
            
        Raises:
            KeyError: If test_id is not found
        """
        if test_id not in self.active_tests:
            raise KeyError(f"Test {test_id} not found")
            
        test_info = self.active_tests[test_id]
        test_info["status"] = TestStatus.RUNNING
        
        start_time = asyncio.get_event_loop().time()
        logger.info(f"Starting execution of test {test_id}")
        
        try:
            tool = test_info["tool"]
            config = test_info["config"]
            
            # Execute the test using the appropriate tool
            metrics = await tool.execute(config)
            
            end_time = asyncio.get_event_loop().time()
            test_info["status"] = TestStatus.COMPLETED
            
            result = TestResult(
                test_id=test_id,
                tool_type=test_info["type"],
                status=TestStatus.COMPLETED,
                start_time=start_time,
                end_time=end_time,
                metrics=metrics,
                errors=[]
            )
            
            self.test_results.append(result)
            logger.info(f"Completed execution of test {test_id}")
            
            return result
            
        except Exception as e:
            end_time = asyncio.get_event_loop().time()
            test_info["status"] = TestStatus.FAILED
            
            result = TestResult(
                test_id=test_id,
                tool_type=test_info["type"],
                status=TestStatus.FAILED,
                start_time=start_time,
                end_time=end_time,
                metrics={},
                errors=[str(e)]
            )
            
            self.test_results.append(result)
            logger.error(f"Test {test_id} failed with error: {e}")
            
            return result
    
    async def cancel_test(self, test_id: str) -> bool:
        """
        Cancel a scheduled or running test.
        
        Args:
            test_id: ID of the test to cancel
            
        Returns:
            True if test was cancelled successfully, False otherwise
        """
        if test_id not in self.active_tests:
            return False
            
        test_info = self.active_tests[test_id]
        
        if test_info["status"] in [TestStatus.PENDING, TestStatus.RUNNING]:
            test_info["status"] = TestStatus.CANCELLED
            
            # If test is running, attempt to stop it
            if test_info["status"] == TestStatus.RUNNING:
                try:
                    await test_info["tool"].stop()
                except Exception as e:
                    logger.error(f"Error stopping test {test_id}: {e}")
                    return False
            
            logger.info(f"Cancelled test {test_id}")
            return True
            
        return False
    
    def get_test_status(self, test_id: str) -> Optional[TestStatus]:
        """
        Get the current status of a test.
        
        Args:
            test_id: ID of the test
            
        Returns:
            Current test status or None if test not found
        """
        if test_id not in self.active_tests:
            return None
            
        return self.active_tests[test_id]["status"]
    
    def get_test_results(self, test_id: Optional[str] = None) -> List[TestResult]:
        """
        Get results for completed tests.
        
        Args:
            test_id: Optional test ID to filter results
            
        Returns:
            List of test results
        """
        if test_id:
            return [r for r in self.test_results if r.test_id == test_id]
        return self.test_results.copy()
    
    async def cleanup(self):
        """Clean up resources and stop any running tests."""
        logger.info("Cleaning up orchestrator resources")
        
        # Cancel all running tests
        for test_id, test_info in self.active_tests.items():
            if test_info["status"] == TestStatus.RUNNING:
                try:
                    await test_info["tool"].stop()
                    test_info["status"] = TestStatus.CANCELLED
                except Exception as e:
                    logger.error(f"Error stopping test {test_id} during cleanup: {e}")
        
        # Clean up tool resources
        for tool in self.tools.values():
            try:
                await tool.cleanup()
            except Exception as e:
                logger.error(f"Error cleaning up tool: {e}")