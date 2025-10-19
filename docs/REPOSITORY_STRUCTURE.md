# Repository Structure

This document explains the organization and purpose of the stress-test-suite repository structure.

## Overview

The stress-test-suite repository is organized to promote clear separation of concerns, maintainability, and extensibility. The structure follows Python best practices and is designed to support both development and deployment workflows.

## Directory Structure

```
stress-test-suite/
├── src/                   # Source code directory
│   ├── core/             # Core framework components
│   ├── tools/            # Testing tools implementations
│   ├── cli/              # Command-line interface
│   ├── api/              # REST API server
│   └── utils/            # Shared utilities
├── tests/                # Test suite
├── docker/               # Docker configuration
├── docs/                 # Documentation
├── configs/              # Environment configurations
└── examples/             # Usage examples
```

## Detailed Breakdown

### src/ - Source Code

The `src/` directory contains all the application source code. This layout allows for clean packaging and prevents import conflicts.

#### src/core/ - Core Framework Components

The `core/` directory contains the fundamental framework components that coordinate all testing activities.

**Files**:
- `__init__.py` - Package initialization and core exports
- `orchestrator.py` - Main orchestrator that coordinates test execution
- `config.py` - Configuration management system
- `models.py` - Data models and schemas
- `exceptions.py` - Custom exception classes

**Purpose**:
- Provide the central coordination logic for all testing tools
- Manage configuration across the entire application
- Define shared data structures and interfaces
- Handle application-wide concerns like logging and monitoring

#### src/tools/ - Testing Tools

The `tools/` directory contains implementations of the various testing tools.

**Files**:
- `__init__.py` - Package initialization and tool registry
- `load_blaster.py` - Load testing implementation
- `api_hammer.py` - API testing implementation
- `chaos_monkey.py` - Chaos engineering implementation
- `base_tool.py` - Abstract base class for all tools

**Purpose**:
- Implement specific testing functionalities
- Provide consistent interfaces across different tool types
- Enable easy addition of new testing tools
- Handle tool-specific configuration and execution logic

#### src/cli/ - Command-Line Interface

The `cli/` directory contains the command-line interface for the stress testing suite.

**Files**:
- `__init__.py` - Package initialization
- `main.py` - Main CLI entry point
- `commands/` - Subcommand implementations
  - `load_test.py` - Load testing commands
  - `api_test.py` - API testing commands
  - `chaos_test.py` - Chaos testing commands

**Purpose**:
- Provide user-friendly command-line interface
- Support various testing scenarios through subcommands
- Handle command-line argument parsing and validation
- Format and display test results

#### src/api/ - REST API Server

The `api/` directory contains the REST API server implementation.

**Files**:
- `__init__.py` - Package initialization
- `server.py` - FastAPI application setup
- `routes/` - API route definitions
  - `tests.py` - Test management endpoints
  - `results.py` - Results retrieval endpoints
  - `status.py` - System status endpoints
- `models/` - API data models
  - `requests.py` - Request models
  - `responses.py` - Response models

**Purpose**:
- Provide programmatic interface for test management
- Support remote test execution and monitoring
- Enable integration with external systems
- Handle API authentication and authorization

#### src/utils/ - Shared Utilities

The `utils/` directory contains shared utility functions and classes.

**Files**:
- `__init__.py` - Package initialization
- `config.py` - Configuration utilities
- `logging.py` - Logging setup and utilities
- `metrics.py` - Metrics collection and reporting
- `helpers.py` - General utility functions

**Purpose**:
- Provide reusable functionality across the application
- Implement cross-cutting concerns
- Standardize common operations
- Reduce code duplication

### tests/ - Test Suite

The `tests/` directory contains all test code, organized by type and component.

**Structure**:
```
tests/
├── unit/                 # Unit tests
│   ├── test_core/       # Core component tests
│   ├── test_tools/      # Tool implementation tests
│   ├── test_cli/        # CLI tests
│   └── test_utils/      # Utility tests
├── integration/         # Integration tests
│   ├── test_api/        # API integration tests
│   └── test_workflows/  # End-to-end workflow tests
├── fixtures/            # Test fixtures and data
└── conftest.py          # Pytest configuration
```

**Purpose**:
- Provide comprehensive test coverage
- Separate unit and integration tests
- Include test fixtures and mock data
- Configure testing framework and utilities

### docker/ - Docker Configuration

The `docker/` directory contains Docker-related configuration files.

**Files**:
- `Dockerfile` - Main application Dockerfile
- `docker-compose.yml` - Development environment setup
- `docker-compose.prod.yml` - Production environment setup
- `nginx.conf` - Nginx configuration for reverse proxy

**Purpose**:
- Enable containerized deployment
- Support development and production environments
- Provide consistent runtime environments
- Facilitate scaling and orchestration

### docs/ - Documentation

The `docs/` directory contains project documentation.

**Files**:
- `MIGRATION_STRATEGY.md` - Migration planning document
- `REFACTORING_RECOMMENDATIONS.md` - Code quality guidelines
- `REPOSITORY_STRUCTURE.md` - This file
- `DEVELOPMENT_WORKFLOW.md` - Development process documentation
- `RISK_MITIGATION.md` - Risk assessment and mitigation
- `API_REFERENCE.md` - API documentation
- `USER_GUIDE.md` - User guide and tutorials

**Purpose**:
- Provide comprehensive project documentation
- Support developer onboarding
- Document architectural decisions
- Guide users and contributors

### configs/ - Environment Configurations

The `configs/` directory contains configuration files for different environments.

**Files**:
- `default.yaml` - Default configuration settings
- `development.yaml` - Development environment settings
- `testing.yaml` - Testing environment settings
- `production.yaml` - Production environment settings
- `logging.yaml` - Logging configuration

**Purpose**:
- Separate configuration from code
- Support multiple deployment environments
- Enable environment-specific settings
- Facilitate configuration management

### examples/ - Usage Examples

The `examples/` directory contains example configurations and usage patterns.

**Files**:
- `basic_load_test.yaml` - Simple load test configuration
- `complex_api_test.yaml` - Advanced API test configuration
- `chaos_experiment.yaml` - Chaos engineering example
- `scripts/` - Example scripts
  - `run_load_test.py` - Script to run a load test
  - `monitor_results.py` - Script to monitor test results

**Purpose**:
- Provide practical usage examples
- Demonstrate advanced features
- Serve as templates for user configurations
- Support learning and exploration

## Import Structure

The project uses a clear import structure to maintain modularity and avoid circular dependencies:

```python
# Core imports
from src.core.orchestrator import TestOrchestrator
from src.core.config import Configuration

# Tool imports
from src.tools.load_blaster import LoadBlaster
from src.tools.api_hammer import APIHammer
from src.tools.chaos_monkey import ChaosMonkey

# Utility imports
from src.utils.logging import get_logger
from src.utils.metrics import MetricsCollector
```

## Package Dependencies

The package dependencies are organized to minimize coupling:

- **Core**: Minimal dependencies, focuses on coordination
- **Tools**: May have specific dependencies for their functionality
- **CLI**: Depends on core and tools for command execution
- **API**: Depends on core and tools for service implementation
- **Utils**: Minimal dependencies, focuses on reusability

## Extension Points

The repository structure provides several extension points:

1. **New Tools**: Add to `src/tools/` following the base tool pattern
2. **New Commands**: Add to `src/cli/commands/`
3. **New API Endpoints**: Add to `src/api/routes/`
4. **New Utilities**: Add to `src/utils/`
5. **New Configurations**: Add to `configs/`

## Development Workflow

The repository structure supports the following development workflow:

1. **Feature Development**: Work in appropriate `src/` subdirectory
2. **Testing**: Add tests to corresponding `tests/` subdirectory
3. **Documentation**: Update relevant documentation in `docs/`
4. **Configuration**: Add environment-specific configs to `configs/`
5. **Examples**: Provide usage examples in `examples/`

## Conclusion

This repository structure provides a solid foundation for the stress-test-suite project, promoting maintainability, extensibility, and clear separation of concerns. The organization supports both development and deployment workflows while following Python best practices.