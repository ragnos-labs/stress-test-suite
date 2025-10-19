"""
API module for the stress-test-suite framework.

This module provides the REST API server for programmatic interaction
with the stress testing tools and orchestrating test execution.
"""

from .server import create_app

__all__ = ["create_app"]