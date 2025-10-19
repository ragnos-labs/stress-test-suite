"""
Logging utility module for the stress-test-suite framework.

This module provides logging setup and configuration utilities for the
stress testing framework.
"""

import logging
import logging.handlers
import sys
from pathlib import Path
from typing import Optional
import structlog
from pythonjsonlogger import jsonlogger


def setup_logging(
    level: str = "INFO",
    format_string: Optional[str] = None,
    file_path: Optional[str] = None,
    max_file_size: int = 10485760,  # 10MB
    backup_count: int = 5,
    json_format: bool = False
) -> None:
    """
    Set up logging configuration for the application.
    
    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        format_string: Custom format string for log messages
        file_path: Path to log file (optional)
        max_file_size: Maximum size of log file before rotation
        backup_count: Number of backup log files to keep
        json_format: Whether to use JSON format for logs
    """
    # Convert string level to logging constant
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    
    # Default format
    if format_string is None:
        if json_format:
            format_string = "%(asctime)s %(name)s %(levelname)s %(message)s"
        else:
            format_string = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)
    
    # Clear existing handlers
    root_logger.handlers.clear()
    
    # Create formatter
    if json_format:
        formatter = jsonlogger.JsonFormatter(format_string)
    else:
        formatter = logging.Formatter(format_string)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(numeric_level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # File handler (if file path provided)
    if file_path:
        # Create directory if it doesn't exist
        log_path = Path(file_path)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Use rotating file handler
        file_handler = logging.handlers.RotatingFileHandler(
            file_path,
            maxBytes=max_file_size,
            backupCount=backup_count
        )
        file_handler.setLevel(numeric_level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
    
    # Configure structlog
    _configure_structlog(json_format)


def _configure_structlog(json_format: bool = False) -> None:
    """
    Configure structlog for structured logging.
    
    Args:
        json_format: Whether to use JSON format for logs
    """
    # Configure processors
    processors = [
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]
    
    if json_format:
        processors.append(structlog.processors.JSONRenderer())
    else:
        processors.append(structlog.dev.ConsoleRenderer())
    
    structlog.configure(
        processors=processors,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """
    Get a structured logger instance.
    
    Args:
        name: Logger name
        
    Returns:
        Structured logger instance
    """
    return structlog.get_logger(name)


class LoggerAdapter:
    """
    Adapter class for adding context to log messages.
    
    This class provides a convenient way to add context information
    to log messages throughout the application.
    """
    
    def __init__(self, logger_name: str, **context):
        """Initialize the logger adapter with context.
        
        Args:
            logger_name: Base logger name
            **context: Initial context key-value pairs
        """
        self.logger = get_logger(logger_name)
        self.context = context
    
    def bind(self, **kwargs) -> 'LoggerAdapter':
        """
        Create a new adapter with additional context.
        
        Args:
            **kwargs: Additional context key-value pairs
            
        Returns:
            New LoggerAdapter with combined context
        """
        new_context = self.context.copy()
        new_context.update(kwargs)
        return LoggerAdapter(self.logger.name, **new_context)
    
    def debug(self, message: str, **kwargs):
        """Log a debug message with context."""
        self.logger.bind(**self.context, **kwargs).debug(message)
    
    def info(self, message: str, **kwargs):
        """Log an info message with context."""
        self.logger.bind(**self.context, **kwargs).info(message)
    
    def warning(self, message: str, **kwargs):
        """Log a warning message with context."""
        self.logger.bind(**self.context, **kwargs).warning(message)
    
    def error(self, message: str, **kwargs):
        """Log an error message with context."""
        self.logger.bind(**self.context, **kwargs).error(message)
    
    def critical(self, message: str, **kwargs):
        """Log a critical message with context."""
        self.logger.bind(**self.context, **kwargs).critical(message)


class TestLogger:
    """
    Specialized logger for stress testing operations.
    
    This class provides logging methods specifically tailored for
    stress testing scenarios, including test execution and metrics.
    """
    
    def __init__(self, test_id: str, test_type: str):
        """Initialize the test logger.
        
        Args:
            test_id: Unique identifier for the test
            test_type: Type of test being executed
        """
        self.test_id = test_id
        self.test_type = test_type
        self.logger = LoggerAdapter(
            "stress_test",
            test_id=test_id,
            test_type=test_type
        )
    
    def test_started(self, config: dict):
        """Log test start event."""
        self.logger.info("Test started", config=config)
    
    def test_completed(self, metrics: dict):
        """Log test completion event."""
        self.logger.info("Test completed", metrics=metrics)
    
    def test_failed(self, error: str):
        """Log test failure event."""
        self.logger.error("Test failed", error=error)
    
    def test_cancelled(self):
        """Log test cancellation event."""
        self.logger.info("Test cancelled")
    
    def request_started(self, request_id: str, url: str):
        """Log request start event."""
        self.logger.debug("Request started", request_id=request_id, url=url)
    
    def request_completed(self, request_id: str, status_code: int, response_time: float):
        """Log request completion event."""
        self.logger.debug(
            "Request completed",
            request_id=request_id,
            status_code=status_code,
            response_time=response_time
        )
    
    def request_failed(self, request_id: str, error: str):
        """Log request failure event."""
        self.logger.debug("Request failed", request_id=request_id, error=error)
    
    def metric_collected(self, metric_name: str, value: float):
        """Log metric collection event."""
        self.logger.debug("Metric collected", metric_name=metric_name, value=value)