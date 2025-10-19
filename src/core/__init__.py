"""
Core module for the stress-test-suite framework.

This module provides the core components that coordinate all testing activities,
including the orchestrator, configuration management, and shared utilities.
"""

from .orchestrator import TestOrchestrator
from .config import Configuration

__all__ = ["TestOrchestrator", "Configuration"]