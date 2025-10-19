"""
Chaos Monkey module for chaos engineering experiments.

This module provides the ChaosMonkey class which is responsible for introducing
controlled failures to test system resilience and recovery capabilities.
"""

import asyncio
import logging
import random
import time
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass
from enum import Enum
import subprocess
import psutil

logger = logging.getLogger(__name__)


class ChaosExperimentType(Enum):
    """Enumeration of supported chaos experiment types."""
    CPU_STRESS = "cpu_stress"
    MEMORY_STRESS = "memory_stress"
    NETWORK_LATENCY = "network_latency"
    PACKET_LOSS = "packet_loss"
    DISK_IO_STRESS = "disk_io_stress"
    PROCESS_KILL = "process_kill"
    PORT_BLOCK = "port_block"


@dataclass
class ChaosExperimentConfig:
    """Configuration for chaos experiments."""
    experiment_type: ChaosExperimentType
    target_service: Optional[str] = None
    target_process: Optional[str] = None
    target_port: Optional[int] = None
    intensity: float = 0.5  # 0.0 to 1.0
    duration: int = 60  # seconds
    blast_radius: str = "limited"  # limited, medium, wide
    recovery_time: int = 30  # seconds


@dataclass
class ChaosExperimentMetrics:
    """Metrics collected during chaos experiments."""
    experiment_id: str
    experiment_type: ChaosExperimentType
    start_time: float
    end_time: Optional[float]
    status: str
    target_impacted: bool
    system_impact_score: float
    recovery_time: Optional[float]
    errors: List[str]


class ChaosMonkey:
    """
    Chaos engineering tool for introducing controlled failures.
    
    The ChaosMonkey is capable of:
    - Executing various types of chaos experiments
    - Controlling blast radius and impact
    - Monitoring system impact during experiments
    - Ensuring automatic recovery after experiments
    """
    
    def __init__(self, config):
        """Initialize the ChaosMonkey with configuration.
        
        Args:
            config: Global configuration object
        """
        self.config = config
        self.is_running = False
        self._stop_event = asyncio.Event()
        self._active_experiments: Dict[str, Dict[str, Any]] = {}
        self._system_monitor = SystemMonitor()
        
    async def execute(self, test_config: Dict[str, Any]) -> ChaosExperimentMetrics:
        """
        Execute a chaos experiment with the given configuration.
        
        Args:
            test_config: Configuration dictionary for the chaos experiment
            
        Returns:
            ChaosExperimentMetrics object containing experiment results
        """
        config = ChaosExperimentConfig(**test_config)
        experiment_id = f"{config.experiment_type.value}_{int(time.time())}"
        
        self.is_running = True
        self._stop_event.clear()
        
        logger.info(f"Starting chaos experiment {experiment_id}")
        logger.info(f"Type: {config.experiment_type.value}, Duration: {config.duration}s")
        
        # Store experiment information
        self._active_experiments[experiment_id] = {
            "config": config,
            "start_time": time.time(),
            "status": "running"
        }
        
        try:
            # Execute the chaos experiment
            metrics = await self._run_chaos_experiment(experiment_id, config)
            logger.info(f"Chaos experiment {experiment_id} completed")
            return metrics
            
        except Exception as e:
            logger.error(f"Chaos experiment {experiment_id} failed: {e}")
            metrics = ChaosExperimentMetrics(
                experiment_id=experiment_id,
                experiment_type=config.experiment_type,
                start_time=self._active_experiments[experiment_id]["start_time"],
                end_time=time.time(),
                status="failed",
                target_impacted=False,
                system_impact_score=0.0,
                recovery_time=None,
                errors=[str(e)]
            )
            return metrics
            
        finally:
            self.is_running = False
            if experiment_id in self._active_experiments:
                del self._active_experiments[experiment_id]
    
    async def _run_chaos_experiment(
        self, 
        experiment_id: str, 
        config: ChaosExperimentConfig
    ) -> ChaosExperimentMetrics:
        """Run the actual chaos experiment with the given configuration."""
        start_time = time.time()
        errors = []
        
        # Start system monitoring
        await self._system_monitor.start_monitoring()
        
        try:
            # Execute the specific chaos experiment
            if config.experiment_type == ChaosExperimentType.CPU_STRESS:
                await self._execute_cpu_stress(config)
            elif config.experiment_type == ChaosExperimentType.MEMORY_STRESS:
                await self._execute_memory_stress(config)
            elif config.experiment_type == ChaosExperimentType.NETWORK_LATENCY:
                await self._execute_network_latency(config)
            elif config.experiment_type == ChaosExperimentType.PACKET_LOSS:
                await self._execute_packet_loss(config)
            elif config.experiment_type == ChaosExperimentType.DISK_IO_STRESS:
                await self._execute_disk_io_stress(config)
            elif config.experiment_type == ChaosExperimentType.PROCESS_KILL:
                await self._execute_process_kill(config)
            elif config.experiment_type == ChaosExperimentType.PORT_BLOCK:
                await self._execute_port_block(config)
            else:
                raise ValueError(f"Unsupported experiment type: {config.experiment_type}")
            
            # Wait for experiment duration or stop event
            await asyncio.wait_for(
                self._stop_event.wait(), 
                timeout=config.duration
            )
            
        except asyncio.TimeoutError:
            # Normal completion after duration
            pass
        except Exception as e:
            errors.append(str(e))
            logger.error(f"Error during chaos experiment: {e}")
        finally:
            # Stop system monitoring and get impact metrics
            system_impact = await self._system_monitor.stop_monitoring()
            
            # Recovery period
            logger.info(f"Starting recovery period of {config.recovery_time}s")
            await asyncio.sleep(config.recovery_time)
            
            end_time = time.time()
            
            # Calculate recovery time
            recovery_time = await self._calculate_recovery_time(
                config, system_impact["baseline_metrics"], system_impact["recovery_metrics"]
            )
            
            return ChaosExperimentMetrics(
                experiment_id=experiment_id,
                experiment_type=config.experiment_type,
                start_time=start_time,
                end_time=end_time,
                status="completed" if not errors else "completed_with_errors",
                target_impacted=system_impact["target_impacted"],
                system_impact_score=system_impact["impact_score"],
                recovery_time=recovery_time,
                errors=errors
            )
    
    async def _execute_cpu_stress(self, config: ChaosExperimentConfig):
        """Execute CPU stress experiment."""
        logger.info(f"Executing CPU stress with intensity {config.intensity}")
        
        # Calculate CPU load based on intensity
        cpu_load = int(config.intensity * 100)
        
        # Start CPU stress process
        process = await asyncio.create_subprocess_exec(
            "stress", "--cpu", "1", "--timeout", f"{config.duration}",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        
        # Monitor the process
        while not self._stop_event.is_set():
            if process.returncode is not None:
                break
            await asyncio.sleep(1)
        
        # Clean up
        if process.returncode is None:
            process.terminate()
            await process.wait()
    
    async def _execute_memory_stress(self, config: ChaosExperimentConfig):
        """Execute memory stress experiment."""
        logger.info(f"Executing memory stress with intensity {config.intensity}")
        
        # Calculate memory to allocate based on intensity and available memory
        available_memory = psutil.virtual_memory().available
        memory_to_allocate = int(available_memory * config.intensity * 0.8)  # Use 80% of intensity
        
        # Start memory stress process
        process = await asyncio.create_subprocess_exec(
            "stress", "--vm", "1", "--vm-bytes", f"{memory_to_allocate}", 
            "--vm-hang", "1", "--timeout", f"{config.duration}",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        
        # Monitor the process
        while not self._stop_event.is_set():
            if process.returncode is not None:
                break
            await asyncio.sleep(1)
        
        # Clean up
        if process.returncode is None:
            process.terminate()
            await process.wait()
    
    async def _execute_network_latency(self, config: ChaosExperimentConfig):
        """Execute network latency experiment."""
        logger.info(f"Executing network latency with intensity {config.intensity}")
        
        # Calculate latency based on intensity (0-500ms)
        latency_ms = int(config.intensity * 500)
        
        # Add network latency using tc (traffic control)
        # Note: This requires root privileges
        cmd = [
            "tc", "qdisc", "add", "dev", "lo", "root", "netem", 
            "delay", f"{latency_ms}ms"
        ]
        
        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            await process.wait()
            
            # Wait for experiment duration
            await asyncio.sleep(config.duration)
            
        except Exception as e:
            logger.error(f"Failed to execute network latency: {e}")
            raise
        finally:
            # Remove the network delay
            try:
                process = await asyncio.create_subprocess_exec(
                    "tc", "qdisc", "del", "dev", "lo", "root",
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                await process.wait()
            except Exception as e:
                logger.error(f"Failed to remove network delay: {e}")
    
    async def _execute_packet_loss(self, config: ChaosExperimentConfig):
        """Execute packet loss experiment."""
        logger.info(f"Executing packet loss with intensity {config.intensity}")
        
        # Calculate packet loss percentage based on intensity
        loss_percent = int(config.intensity * 20)  # Max 20% packet loss
        
        # Add packet loss using tc (traffic control)
        # Note: This requires root privileges
        cmd = [
            "tc", "qdisc", "add", "dev", "lo", "root", "netem", 
            "loss", f"{loss_percent}%"
        ]
        
        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            await process.wait()
            
            # Wait for experiment duration
            await asyncio.sleep(config.duration)
            
        except Exception as e:
            logger.error(f"Failed to execute packet loss: {e}")
            raise
        finally:
            # Remove the packet loss
            try:
                process = await asyncio.create_subprocess_exec(
                    "tc", "qdisc", "del", "dev", "lo", "root",
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                await process.wait()
            except Exception as e:
                logger.error(f"Failed to remove packet loss: {e}")
    
    async def _execute_disk_io_stress(self, config: ChaosExperimentConfig):
        """Execute disk I/O stress experiment."""
        logger.info(f"Executing disk I/O stress with intensity {config.intensity}")
        
        # Start disk I/O stress process
        process = await asyncio.create_subprocess_exec(
            "stress", "--hdd", "1", "--hdd-bytes", "1G", 
            "--timeout", f"{config.duration}",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        
        # Monitor the process
        while not self._stop_event.is_set():
            if process.returncode is not None:
                break
            await asyncio.sleep(1)
        
        # Clean up
        if process.returncode is None:
            process.terminate()
            await process.wait()
    
    async def _execute_process_kill(self, config: ChaosExperimentConfig):
        """Execute process kill experiment."""
        if not config.target_process:
            raise ValueError("Target process must be specified for process kill experiment")
        
        logger.info(f"Executing process kill for {config.target_process}")
        
        # Find the target process
        for proc in psutil.process_iter(['pid', 'name']):
            if config.target_process.lower() in proc.info['name'].lower():
                try:
                    proc.terminate()
                    logger.info(f"Terminated process {proc.info['name']} (PID: {proc.info['pid']})")
                    break
                except psutil.NoSuchProcess:
                    pass
        else:
            logger.warning(f"Process {config.target_process} not found")
    
    async def _execute_port_block(self, config: ChaosExperimentConfig):
        """Execute port block experiment."""
        if not config.target_port:
            raise ValueError("Target port must be specified for port block experiment")
        
        logger.info(f"Executing port block for port {config.target_port}")
        
        # Block the port using iptables
        # Note: This requires root privileges
        cmd = [
            "iptables", "-A", "INPUT", "-p", "tcp", "--dport", 
            str(config.target_port), "-j", "DROP"
        ]
        
        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            await process.wait()
            
            # Wait for experiment duration
            await asyncio.sleep(config.duration)
            
        except Exception as e:
            logger.error(f"Failed to block port: {e}")
            raise
        finally:
            # Unblock the port
            try:
                cmd = [
                    "iptables", "-D", "INPUT", "-p", "tcp", "--dport", 
                    str(config.target_port), "-j", "DROP"
                ]
                process = await asyncio.create_subprocess_exec(
                    *cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                await process.wait()
            except Exception as e:
                logger.error(f"Failed to unblock port: {e}")
    
    async def _calculate_recovery_time(
        self, 
        config: ChaosExperimentConfig,
        baseline_metrics: Dict[str, float],
        recovery_metrics: Dict[str, float]
    ) -> float:
        """Calculate the time it took for the system to recover."""
        # Simple implementation - in a real scenario, this would be more sophisticated
        # For now, just return the configured recovery time
        return float(config.recovery_time)
    
    async def stop(self):
        """Stop the currently running chaos experiment."""
        logger.info("Stopping chaos experiment")
        self._stop_event.set()
        self.is_running = False
    
    async def cleanup(self):
        """Clean up resources used by the ChaosMonkey."""
        logger.info("ChaosMonkey cleanup completed")


class SystemMonitor:
    """System monitoring utility for chaos experiments."""
    
    def __init__(self):
        self.monitoring = False
        self.baseline_metrics = {}
        self.monitoring_task = None
        self.metrics_history = []
    
    async def start_monitoring(self):
        """Start system monitoring."""
        self.monitoring = True
        self.baseline_metrics = self._collect_metrics()
        self.metrics_history = [self.baseline_metrics]
        
        # Start monitoring task
        self.monitoring_task = asyncio.create_task(self._monitor_loop())
    
    async def stop_monitoring(self) -> Dict[str, Any]:
        """Stop system monitoring and return impact metrics."""
        self.monitoring = False
        
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        
        recovery_metrics = self._collect_metrics()
        
        # Calculate impact score
        impact_score = self._calculate_impact_score(
            self.baseline_metrics, recovery_metrics
        )
        
        return {
            "baseline_metrics": self.baseline_metrics,
            "recovery_metrics": recovery_metrics,
            "impact_score": impact_score,
            "target_impacted": impact_score > 0.1,  # Arbitrary threshold
            "metrics_history": self.metrics_history
        }
    
    async def _monitor_loop(self):
        """Monitoring loop for collecting system metrics."""
        while self.monitoring:
            metrics = self._collect_metrics()
            self.metrics_history.append(metrics)
            await asyncio.sleep(1)  # Collect metrics every second
    
    def _collect_metrics(self) -> Dict[str, float]:
        """Collect current system metrics."""
        cpu_percent = psutil.cpu_percent()
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        return {
            "cpu_percent": cpu_percent,
            "memory_percent": memory.percent,
            "disk_percent": disk.percent,
            "load_average": psutil.getloadavg()[0] if hasattr(psutil, 'getloadavg') else 0,
            "timestamp": time.time()
        }
    
    def _calculate_impact_score(
        self, 
        baseline: Dict[str, float], 
        current: Dict[str, float]
    ) -> float:
        """Calculate system impact score based on metric differences."""
        if not baseline or not current:
            return 0.0
        
        # Calculate percentage differences for each metric
        cpu_diff = abs(current["cpu_percent"] - baseline["cpu_percent"]) / 100
        memory_diff = abs(current["memory_percent"] - baseline["memory_percent"]) / 100
        disk_diff = abs(current["disk_percent"] - baseline["disk_percent"]) / 100
        
        # Simple average of differences
        return (cpu_diff + memory_diff + disk_diff) / 3