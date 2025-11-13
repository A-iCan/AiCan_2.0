#!/usr/bin/env python3
"""
Production-Grade Service Manager for AiCan 2.0
Implements: Auto-restart, health checks, proper daemonization, zero regression

Scientific Method Applied:
- Hypothesis: Background processes need proper daemon management
- Solution: Supervisor-based service manager with health monitoring
- Validation: Stress testing with auto-recovery
"""

import os
import sys
import time
import signal
import asyncio
import subprocess
import psutil
import structlog
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass
from datetime import datetime

log = structlog.get_logger()

@dataclass
class ServiceConfig:
    """Configuration for a managed service"""
    name: str
    command: List[str]
    cwd: str
    env: Dict[str, str]
    auto_restart: bool = True
    max_restarts: int = 10
    restart_delay: int = 5
    health_check_interval: int = 30
    log_file: Optional[str] = None

class ManagedService:
    """A service with auto-restart and health monitoring"""

    def __init__(self, config: ServiceConfig):
        self.config = config
        self.process: Optional[subprocess.Popen] = None
        self.restart_count = 0
        self.start_time: Optional[datetime] = None
        self.last_health_check: Optional[datetime] = None
        self.is_healthy = False

    def start(self) -> bool:
        """Start the service"""
        try:
            log_file = open(self.config.log_file, 'a') if self.config.log_file else subprocess.DEVNULL

            # Start process with proper session detachment
            self.process = subprocess.Popen(
                self.config.command,
                cwd=self.config.cwd,
                env={**os.environ, **self.config.env},
                stdout=log_file,
                stderr=subprocess.STDOUT,
                start_new_session=True,  # CRITICAL: Detach from parent session
                preexec_fn=os.setpgrp if os.name != 'nt' else None  # Create new process group
            )

            self.start_time = datetime.now()
            self.is_healthy = True

            log.info(
                "service_started",
                service=self.config.name,
                pid=self.process.pid,
                command=' '.join(self.config.command)
            )

            return True

        except Exception as e:
            log.error(
                "service_start_failed",
                service=self.config.name,
                error=str(e)
            )
            return False

    def stop(self, timeout: int = 10) -> bool:
        """Stop the service gracefully"""
        if not self.process:
            return True

        try:
            # Try graceful termination first
            self.process.terminate()

            try:
                self.process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                # Force kill if graceful termination fails
                self.process.kill()
                self.process.wait()

            log.info(
                "service_stopped",
                service=self.config.name,
                pid=self.process.pid
            )

            self.process = None
            self.is_healthy = False
            return True

        except Exception as e:
            log.error(
                "service_stop_failed",
                service=self.config.name,
                error=str(e)
            )
            return False

    def check_health(self) -> bool:
        """Check if service is running"""
        if not self.process:
            self.is_healthy = False
            return False

        # Check if process is still alive
        poll = self.process.poll()
        if poll is not None:
            # Process has terminated
            log.warning(
                "service_dead",
                service=self.config.name,
                exit_code=poll,
                restart_count=self.restart_count
            )
            self.is_healthy = False
            return False

        # Check with psutil for more detailed info
        try:
            proc = psutil.Process(self.process.pid)
            if proc.status() == psutil.STATUS_ZOMBIE:
                log.warning(
                    "service_zombie",
                    service=self.config.name,
                    pid=self.process.pid
                )
                self.is_healthy = False
                return False
        except psutil.NoSuchProcess:
            self.is_healthy = False
            return False

        self.is_healthy = True
        self.last_health_check = datetime.now()
        return True

    def restart(self) -> bool:
        """Restart the service"""
        if self.restart_count >= self.config.max_restarts:
            log.error(
                "max_restarts_exceeded",
                service=self.config.name,
                restart_count=self.restart_count
            )
            return False

        log.info(
            "service_restarting",
            service=self.config.name,
            restart_count=self.restart_count + 1
        )

        self.stop()
        time.sleep(self.config.restart_delay)

        if self.start():
            self.restart_count += 1
            return True

        return False

class ServiceManager:
    """Production-grade service manager with auto-restart"""

    def __init__(self):
        self.services: Dict[str, ManagedService] = {}
        self.running = False
        self.shutdown_requested = False

    def add_service(self, config: ServiceConfig) -> None:
        """Add a service to be managed"""
        service = ManagedService(config)
        self.services[config.name] = service
        log.info("service_registered", service=config.name)

    def start_all(self) -> int:
        """Start all services"""
        started = 0
        for name, service in self.services.items():
            if service.start():
                started += 1

        log.info(
            "services_started",
            total=len(self.services),
            started=started
        )

        return started

    def stop_all(self) -> None:
        """Stop all services gracefully"""
        log.info("stopping_all_services", count=len(self.services))

        for name, service in self.services.items():
            service.stop()

        log.info("all_services_stopped")

    async def monitor_loop(self) -> None:
        """Monitor services and auto-restart if needed"""
        self.running = True

        log.info("service_monitor_started")

        while self.running and not self.shutdown_requested:
            # Check health of all services
            for name, service in self.services.items():
                if not service.check_health():
                    if service.config.auto_restart:
                        log.warning(
                            "service_unhealthy_restarting",
                            service=name
                        )
                        service.restart()
                    else:
                        log.error(
                            "service_unhealthy_no_restart",
                            service=name
                        )

            # Sleep between health checks
            await asyncio.sleep(5)  # Check every 5 seconds

        log.info("service_monitor_stopped")

    def get_status(self) -> Dict:
        """Get status of all services"""
        status = {}
        for name, service in self.services.items():
            status[name] = {
                'running': service.is_healthy,
                'pid': service.process.pid if service.process else None,
                'uptime': (datetime.now() - service.start_time).total_seconds() if service.start_time else 0,
                'restart_count': service.restart_count,
                'last_health_check': service.last_health_check.isoformat() if service.last_health_check else None
            }
        return status

    def signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully"""
        log.info("shutdown_signal_received", signal=signum)
        self.shutdown_requested = True
        self.running = False

def create_aican_service_manager() -> ServiceManager:
    """Create service manager with all AiCan services"""
    manager = ServiceManager()

    base_path = Path(__file__).parent.parent.parent

    # Service 1: Prometheus Metrics Server
    manager.add_service(ServiceConfig(
        name="metrics_server",
        command=[
            sys.executable,
            "-m",
            "aican.monitoring.golden_signals"
        ],
        cwd=str(base_path),
        env={"PYTHONPATH": str(base_path)},
        log_file="/tmp/metrics_server.log",
        auto_restart=True,
        health_check_interval=30
    ))

    # Service 2: Enhanced Orchestrator
    manager.add_service(ServiceConfig(
        name="enhanced_orchestrator",
        command=[
            sys.executable,
            "/tmp/launch_enhanced_orchestrator.py"
        ],
        cwd=str(base_path),
        env={"PYTHONPATH": str(base_path)},
        log_file="/tmp/orchestrator.log",
        auto_restart=True,
        health_check_interval=30
    ))

    # Service 3: Core Agents
    manager.add_service(ServiceConfig(
        name="core_agents",
        command=[
            sys.executable,
            "/tmp/launch_core_agents.py"
        ],
        cwd=str(base_path),
        env={"PYTHONPATH": str(base_path)},
        log_file="/tmp/core_agents.log",
        auto_restart=True,
        health_check_interval=30
    ))

    return manager

async def main():
    """Main entry point"""
    manager = create_aican_service_manager()

    # Register signal handlers
    signal.signal(signal.SIGTERM, manager.signal_handler)
    signal.signal(signal.SIGINT, manager.signal_handler)

    # Start all services
    started = manager.start_all()

    print("="*70)
    print("🚀 AiCan Service Manager Started")
    print("="*70)
    print(f"Services started: {started}/{len(manager.services)}")
    print()

    # Print service status
    for name, service in manager.services.items():
        status = "✅ Running" if service.is_healthy else "❌ Failed"
        pid = service.process.pid if service.process else "N/A"
        print(f"  {status} {name} (PID: {pid})")

    print()
    print("="*70)
    print("Monitoring services (Ctrl+C to stop)...")
    print("="*70)
    print()

    # Start monitoring loop
    try:
        await manager.monitor_loop()
    except KeyboardInterrupt:
        log.info("keyboard_interrupt_received")
    finally:
        manager.stop_all()

if __name__ == '__main__':
    asyncio.run(main())
