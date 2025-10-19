"""
REST API server for the stress-test-suite framework.

This module provides the FastAPI application for programmatic interaction
with the stress testing tools and orchestrating test execution.
"""

import asyncio
import logging
from typing import Dict, Any, Optional, List
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from ..core.orchestrator import TestOrchestrator
from ..core.config import Configuration

logger = logging.getLogger(__name__)

# Global orchestrator instance
orchestrator: Optional[TestOrchestrator] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan."""
    global orchestrator
    
    # Startup
    logger.info("Starting up API server")
    config = Configuration({})
    orchestrator = TestOrchestrator(config)
    
    yield
    
    # Shutdown
    logger.info("Shutting down API server")
    if orchestrator:
        await orchestrator.cleanup()


# Create FastAPI application
app = FastAPI(
    title="Stress Test Suite API",
    description="API for orchestrating stress testing operations",
    version="0.1.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Dependency to get orchestrator instance
async def get_orchestrator() -> TestOrchestrator:
    """Get the global orchestrator instance."""
    if orchestrator is None:
        raise HTTPException(status_code=503, detail="Orchestrator not available")
    return orchestrator


# Pydantic models for API requests/responses
class TestRequest(BaseModel):
    """Model for test creation requests."""
    test_type: str
    config: Dict[str, Any]


class TestResponse(BaseModel):
    """Model for test creation responses."""
    test_id: str
    status: str


class TestStatusResponse(BaseModel):
    """Model for test status responses."""
    test_id: str
    status: str
    metrics: Optional[Dict[str, Any]] = None
    errors: Optional[List[str]] = None


class HealthResponse(BaseModel):
    """Model for health check responses."""
    status: str
    version: str


# API Routes
@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(status="healthy", version="0.1.0")


@app.post("/api/v1/tests", response_model=TestResponse)
async def create_test(
    test_request: TestRequest,
    background_tasks: BackgroundTasks,
    orchestrator: TestOrchestrator = Depends(get_orchestrator)
):
    """
    Create and schedule a new stress test.
    
    Args:
        test_request: Test configuration
        background_tasks: FastAPI background tasks
        orchestrator: Test orchestrator instance
        
    Returns:
        Test ID and status
    """
    try:
        # Validate test type
        valid_types = ["load_blaster", "api_hammer", "chaos_monkey"]
        if test_request.test_type not in valid_types:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid test type. Must be one of: {valid_types}"
            )
        
        # Schedule the test
        test_id = await orchestrator.schedule_test(
            test_request.test_type, 
            test_request.config
        )
        
        # Execute test in background
        background_tasks.add_task(orchestrator.execute_test, test_id)
        
        return TestResponse(test_id=test_id, status="scheduled")
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating test: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/api/v1/tests/{test_id}", response_model=TestStatusResponse)
async def get_test_status(
    test_id: str,
    orchestrator: TestOrchestrator = Depends(get_orchestrator)
):
    """
    Get the status of a specific test.
    
    Args:
        test_id: ID of the test
        orchestrator: Test orchestrator instance
        
    Returns:
        Test status and metrics if available
    """
    try:
        status = orchestrator.get_test_status(test_id)
        
        if status is None:
            raise HTTPException(status_code=404, detail="Test not found")
        
        # Get test results if available
        results = orchestrator.get_test_results(test_id)
        metrics = None
        errors = None
        
        if results:
            metrics = results[0].metrics
            errors = results[0].errors
        
        return TestStatusResponse(
            test_id=test_id,
            status=status.value,
            metrics=metrics,
            errors=errors
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting test status: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.delete("/api/v1/tests/{test_id}")
async def cancel_test(
    test_id: str,
    orchestrator: TestOrchestrator = Depends(get_orchestrator)
):
    """
    Cancel a running or scheduled test.
    
    Args:
        test_id: ID of the test to cancel
        orchestrator: Test orchestrator instance
        
    Returns:
        Cancellation status
    """
    try:
        success = await orchestrator.cancel_test(test_id)
        
        if not success:
            raise HTTPException(
                status_code=404, 
                detail="Test not found or cannot be cancelled"
            )
        
        return {"status": "cancelled"}
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cancelling test: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/api/v1/tests", response_model=List[TestStatusResponse])
async def list_tests(
    orchestrator: TestOrchestrator = Depends(get_orchestrator)
):
    """
    List all tests and their statuses.
    
    Args:
        orchestrator: Test orchestrator instance
        
    Returns:
        List of test statuses
    """
    try:
        results = orchestrator.get_test_results()
        
        test_statuses = []
        for result in results:
            test_statuses.append(TestStatusResponse(
                test_id=result.test_id,
                status=result.status.value,
                metrics=result.metrics,
                errors=result.errors
            ))
        
        return test_statuses
    
    except Exception as e:
        logger.error(f"Error listing tests: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/api/v1/tools")
async def list_tools():
    """
    List available testing tools.
    
    Returns:
        List of available tools and their capabilities
    """
    tools = [
        {
            "name": "load_blaster",
            "description": "Generate high-volume traffic to test system capacity",
            "parameters": [
                "target_url",
                "concurrent_users",
                "duration",
                "ramp_up_time",
                "request_rate",
                "method",
                "headers",
                "body"
            ]
        },
        {
            "name": "api_hammer",
            "description": "Stress test REST APIs with configurable request patterns",
            "parameters": [
                "base_url",
                "endpoints",
                "method",
                "total_requests",
                "concurrent_requests",
                "headers",
                "body",
                "auth"
            ]
        },
        {
            "name": "chaos_monkey",
            "description": "Introduce controlled failures to test system resilience",
            "parameters": [
                "experiment_type",
                "target_service",
                "target_process",
                "target_port",
                "intensity",
                "duration",
                "blast_radius"
            ]
        }
    ]
    
    return {"tools": tools}


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.
    
    Returns:
        Configured FastAPI application
    """
    return app


def run_server(host: str = "0.0.0.0", port: int = 8000, reload: bool = False):
    """
    Run the API server.
    
    Args:
        host: Host to bind to
        port: Port to bind to
        reload: Enable auto-reload for development
    """
    uvicorn.run(
        "src.api.server:app",
        host=host,
        port=port,
        reload=reload
    )


if __name__ == "__main__":
    run_server()