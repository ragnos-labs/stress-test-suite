"""
Main CLI entry point for the stress-test-suite framework.

This module provides the command-line interface for interacting with the
stress testing tools and orchestrating test execution.
"""

import asyncio
import click
import logging
import sys
from typing import Dict, Any, Optional
import json
import yaml

from ..core.orchestrator import TestOrchestrator
from ..core.config import Configuration
from ..utils.logging import setup_logging

logger = logging.getLogger(__name__)


@click.group()
@click.option('--config', '-c', type=click.Path(exists=True), 
              help='Configuration file path')
@click.option('--log-level', default='INFO', 
              type=click.Choice(['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']),
              help='Set the logging level')
@click.option('--output', '-o', type=click.Path(), 
              help='Output file for results')
@click.pass_context
def cli(ctx, config, log_level, output):
    """Stress Test Suite - A comprehensive stress testing framework."""
    # Ensure context object exists
    ctx.ensure_object(dict)
    
    # Setup logging
    setup_logging(level=log_level)
    
    # Load configuration
    try:
        if config:
            with open(config, 'r') as f:
                if config.endswith('.yaml') or config.endswith('.yml'):
                    config_data = yaml.safe_load(f)
                else:
                    config_data = json.load(f)
        else:
            config_data = {}
        
        ctx.obj['config'] = Configuration(config_data)
        ctx.obj['output'] = output
        
    except Exception as e:
        click.echo(f"Error loading configuration: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option('--target', '-t', required=True, help='Target URL to test')
@click.option('--users', '-u', default=10, help='Number of concurrent users')
@click.option('--duration', '-d', default=60, help='Test duration in seconds')
@click.option('--ramp-up', default=10, help='Ramp-up time in seconds')
@click.option('--rate', '-r', default=1, help='Request rate per second')
@click.option('--method', default='GET', help='HTTP method')
@click.option('--headers', help='Headers as JSON string')
@click.option('--body', help='Request body')
@click.pass_context
def load_test(ctx, target, users, duration, ramp_up, rate, method, headers, body):
    """Run a load test against a target URL."""
    config = ctx.obj['config']
    
    # Parse headers if provided
    headers_dict = {}
    if headers:
        try:
            headers_dict = json.loads(headers)
        except json.JSONDecodeError:
            click.echo("Invalid JSON in headers parameter", err=True)
            sys.exit(1)
    
    # Prepare test configuration
    test_config = {
        "target_url": target,
        "concurrent_users": users,
        "duration": duration,
        "ramp_up_time": ramp_up,
        "request_rate": rate,
        "method": method,
        "headers": headers_dict,
        "body": body
    }
    
    # Run the test
    asyncio.run(_run_test(config, "load_blaster", test_config, ctx.obj['output']))


@cli.command()
@click.option('--base-url', '-b', required=True, help='Base URL to test')
@click.option('--endpoints', '-e', required=True, help='Comma-separated list of endpoints')
@click.option('--requests', '-n', default=1000, help='Total number of requests')
@click.option('--concurrent', '-c', default=10, help='Number of concurrent requests')
@click.option('--method', default='GET', help='HTTP method')
@click.option('--headers', help='Headers as JSON string')
@click.option('--body', help='Request body')
@click.option('--auth', help='Authentication as JSON string')
@click.pass_context
def api_test(ctx, base_url, endpoints, requests, concurrent, method, headers, body, auth):
    """Run an API stress test against multiple endpoints."""
    config = ctx.obj['config']
    
    # Parse endpoints
    endpoint_list = [e.strip() for e in endpoints.split(',')]
    
    # Parse headers if provided
    headers_dict = {}
    if headers:
        try:
            headers_dict = json.loads(headers)
        except json.JSONDecodeError:
            click.echo("Invalid JSON in headers parameter", err=True)
            sys.exit(1)
    
    # Parse auth if provided
    auth_dict = {}
    if auth:
        try:
            auth_dict = json.loads(auth)
        except json.JSONDecodeError:
            click.echo("Invalid JSON in auth parameter", err=True)
            sys.exit(1)
    
    # Prepare test configuration
    test_config = {
        "base_url": base_url,
        "endpoints": endpoint_list,
        "method": method,
        "total_requests": requests,
        "concurrent_requests": concurrent,
        "headers": headers_dict,
        "body": body,
        "auth": auth_dict
    }
    
    # Run the test
    asyncio.run(_run_test(config, "api_hammer", test_config, ctx.obj['output']))


@cli.command()
@click.option('--experiment', '-e', required=True, 
              type=click.Choice(['cpu_stress', 'memory_stress', 'network_latency', 
                                'packet_loss', 'disk_io_stress', 'process_kill', 'port_block']),
              help='Type of chaos experiment')
@click.option('--target-service', help='Target service name')
@click.option('--target-process', help='Target process name')
@click.option('--target-port', type=int, help='Target port number')
@click.option('--intensity', default=0.5, type=float, help='Experiment intensity (0.0-1.0)')
@click.option('--duration', default=60, help='Experiment duration in seconds')
@click.option('--blast-radius', default='limited', 
              type=click.Choice(['limited', 'medium', 'wide']),
              help='Blast radius of the experiment')
@click.pass_context
def chaos_test(ctx, experiment, target_service, target_process, target_port, 
              intensity, duration, blast_radius):
    """Run a chaos engineering experiment."""
    config = ctx.obj['config']
    
    # Prepare test configuration
    test_config = {
        "experiment_type": experiment,
        "target_service": target_service,
        "target_process": target_process,
        "target_port": target_port,
        "intensity": intensity,
        "duration": duration,
        "blast_radius": blast_radius
    }
    
    # Run the test
    asyncio.run(_run_test(config, "chaos_monkey", test_config, ctx.obj['output']))


@cli.command()
@click.option('--test-id', help='Test ID to check status')
@click.pass_context
def status(ctx, test_id):
    """Check the status of running or completed tests."""
    # This would typically connect to a running orchestrator instance
    # For now, we'll just show a placeholder implementation
    if test_id:
        click.echo(f"Status for test {test_id}: Not implemented")
    else:
        click.echo("No test ID provided. Use --test-id to check a specific test.")


async def _run_test(config, test_type, test_config, output_file):
    """Run a test using the orchestrator."""
    orchestrator = TestOrchestrator(config)
    
    try:
        # Schedule and execute the test
        test_id = await orchestrator.schedule_test(test_type, test_config)
        click.echo(f"Test scheduled with ID: {test_id}")
        
        click.echo("Executing test...")
        result = await orchestrator.execute_test(test_id)
        
        # Display results
        click.echo("\nTest Results:")
        click.echo(f"Test ID: {result.test_id}")
        click.echo(f"Tool Type: {result.tool_type}")
        click.echo(f"Status: {result.status.value}")
        
        if result.metrics:
            click.echo("\nMetrics:")
            for key, value in result.metrics.items():
                if isinstance(value, float):
                    click.echo(f"  {key}: {value:.2f}")
                else:
                    click.echo(f"  {key}: {value}")
        
        if result.errors:
            click.echo("\nErrors:")
            for error in result.errors:
                click.echo(f"  - {error}")
        
        # Save results to file if specified
        if output_file:
            await _save_results(result, output_file)
            click.echo(f"\nResults saved to: {output_file}")
    
    except Exception as e:
        logger.error(f"Test execution failed: {e}")
        click.echo(f"Test execution failed: {e}", err=True)
        sys.exit(1)
    
    finally:
        await orchestrator.cleanup()


async def _save_results(result, output_file):
    """Save test results to a file."""
    results_data = {
        "test_id": result.test_id,
        "tool_type": result.tool_type,
        "status": result.status.value,
        "start_time": result.start_time,
        "end_time": result.end_time,
        "metrics": result.metrics,
        "errors": result.errors
    }
    
    # Determine file format based on extension
    if output_file.endswith('.json'):
        with open(output_file, 'w') as f:
            json.dump(results_data, f, indent=2)
    elif output_file.endswith(('.yaml', '.yml')):
        with open(output_file, 'w') as f:
            yaml.dump(results_data, f, default_flow_style=False)
    else:
        # Default to JSON
        with open(output_file, 'w') as f:
            json.dump(results_data, f, indent=2)


def main():
    """Main entry point for the CLI."""
    cli()


if __name__ == '__main__':
    main()