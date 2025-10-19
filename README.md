# Stress Test Suite

A comprehensive stress testing framework for evaluating system performance under various load conditions.

## Overview

The Stress Test Suite is a powerful tool designed to test system resilience and performance under extreme conditions. It provides multiple testing tools including Load Blaster, API Hammer, and Chaos Monkey to simulate different types of stress scenarios.

## Features

- **Load Blaster**: Generate high-volume traffic to test system capacity
- **API Hammer**: Stress test REST APIs with configurable request patterns
- **Chaos Monkey**: Introduce controlled failures to test system resilience
- **Orchestrator**: Coordinate multiple stress tests and aggregate results
- **CLI Interface**: Command-line tools for easy test execution
- **REST API**: Programmatic interface for test management
- **Docker Support**: Containerized deployment for consistent environments

## Quick Start

### Prerequisites

- Python 3.8 or higher
- Docker and Docker Compose (optional)

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd stress-test-suite
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Run tests:
```bash
python -m src.cli.main --help
```

### Docker Setup

```bash
# Build the Docker image
docker build -t stress-test-suite .

# Run with Docker Compose
docker-compose up
```

## Project Structure

```
stress-test-suite/
├── src/
│   ├── core/           # Orchestrator, tool selection, config management
│   ├── tools/          # Load Blaster, API Hammer, Chaos Monkey
│   ├── cli/            # Command-line interface
│   ├── api/            # REST API server
│   └── utils/          # Shared utilities
├── tests/              # Unit, integration, and fixture tests
├── docker/             # Docker configuration
├── docs/               # Documentation
├── configs/            # Environment configurations
└── examples/           # Usage examples
```

## Usage

### Command Line Interface

```bash
# Run a load test
python -m src.cli.main load-test --target http://example.com --users 1000 --duration 60s

# Run an API stress test
python -m src.cli.main api-hammer --endpoint http://api.example.com --requests 10000

# Run chaos testing
python -m src.cli.main chaos-monkey --target-service web-server --failure-rate 0.1
```

### REST API

```bash
# Start the API server
python -m src.api.server

# Submit a test job
curl -X POST http://localhost:8000/api/v1/tests \
  -H "Content-Type: application/json" \
  -d '{"type": "load", "target": "http://example.com", "config": {...}}'
```

## Configuration

Configuration files are located in the `configs/` directory:

- `default.yaml`: Default configuration settings
- `development.yaml`: Development environment settings
- `production.yaml`: Production environment settings

## Documentation

- [Migration Strategy](docs/MIGRATION_STRATEGY.md)
- [Refactoring Recommendations](docs/REFACTORING_RECOMMENDATIONS.md)
- [Repository Structure](docs/REPOSITORY_STRUCTURE.md)
- [Development Workflow](docs/DEVELOPMENT_WORKFLOW.md)
- [Risk Mitigation](docs/RISK_MITIGATION.md)

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Run the test suite
6. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.