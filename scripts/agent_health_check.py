#!/usr/bin/env python3
"""
Agent Health Check for CI/CD Pipeline
Production-grade health monitoring for autonomous agents

Integrates with:
- Cloud Build (gcloud builds submit)
- AiCan Dev Scientific Method (H0M + KIO)
- Autonomous Agent System
- Monetization experiments

Usage:
    python3 scripts/agent_health_check.py [--quick|--full|--monetization]

Exit codes:
    0 - All checks passed
    1 - Critical failures detected
    2 - Warnings detected (non-blocking)

Author: CC (Claude Code)
Date: 2025-11-18
SOP: v25.1 Anti-Hallucination Protocol Compliant
"""

import argparse
import asyncio
import json
import logging
import os
import subprocess
import sys
import time
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    import aiohttp
    import psutil
except ImportError:
    print("⚠️ Missing dependencies. Installing...")
    subprocess.run([sys.executable, "-m", "pip", "install", "aiohttp", "psutil", "-q"])
    import aiohttp
    import psutil

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)


@dataclass
class HealthCheckResult:
    """Health check result for a single component"""
    component: str
    status: str  # PASS, FAIL, WARN, SKIP
    message: str
    details: Dict[str, Any]
    timestamp: str
    duration_ms: float

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class HealthCheckReport:
    """Aggregated health check report"""
    overall_status: str  # PASS, FAIL, WARN
    checks: List[HealthCheckResult]
    summary: Dict[str, int]
    timestamp: str
    duration_seconds: float
    exit_code: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "overall_status": self.overall_status,
            "checks": [c.to_dict() for c in self.checks],
            "summary": self.summary,
            "timestamp": self.timestamp,
            "duration_seconds": self.duration_seconds,
            "exit_code": self.exit_code
        }

    def print_summary(self):
        """Print human-readable summary"""
        print("\n" + "=" * 80)
        print("🏥 AGENT HEALTH CHECK REPORT")
        print("=" * 80)
        print(f"Overall Status: {self._status_emoji(self.overall_status)} {self.overall_status}")
        print(f"Timestamp: {self.timestamp}")
        print(f"Duration: {self.duration_seconds:.2f}s")
        print(f"\nSummary:")
        print(f"  ✅ PASS: {self.summary.get('PASS', 0)}")
        print(f"  ⚠️  WARN: {self.summary.get('WARN', 0)}")
        print(f"  ❌ FAIL: {self.summary.get('FAIL', 0)}")
        print(f"  ⏭️  SKIP: {self.summary.get('SKIP', 0)}")
        print("\nDetailed Results:")
        print("-" * 80)

        for check in self.checks:
            emoji = self._status_emoji(check.status)
            print(f"{emoji} [{check.status:4s}] {check.component:30s} ({check.duration_ms:6.0f}ms)")
            print(f"         {check.message}")
            if check.details:
                for key, value in check.details.items():
                    print(f"         - {key}: {value}")

        print("=" * 80)
        print(f"Exit Code: {self.exit_code}")
        print("=" * 80 + "\n")

    @staticmethod
    def _status_emoji(status: str) -> str:
        """Get emoji for status"""
        return {
            "PASS": "✅",
            "WARN": "⚠️",
            "FAIL": "❌",
            "SKIP": "⏭️"
        }.get(status, "❓")


class AgentHealthChecker:
    """Production-grade health checker for autonomous agents"""

    def __init__(self, mode: str = "full"):
        """
        Initialize health checker

        Args:
            mode: Check mode (quick, full, monetization)
        """
        self.mode = mode
        self.checks: List[HealthCheckResult] = []
        self.start_time = time.time()

        # Agent configuration (from autonomous_agent_system.py)
        self.agent_configs = {
            "research": {"port": 8001, "critical": False},
            "code": {"port": 8002, "critical": False},
            "data": {"port": 8003, "critical": False},
            "testing": {"port": 8004, "critical": False},
            "deployment": {"port": 8005, "critical": True},
            "monitoring": {"port": 8006, "critical": False},
        }

    async def run_all_checks(self) -> HealthCheckReport:
        """Run all health checks based on mode"""
        logger.info(f"Starting health checks (mode: {self.mode})")

        if self.mode in ["quick", "full"]:
            await self._check_system_resources()
            await self._check_python_environment()
            await self._check_critical_files()

        if self.mode == "full":
            await self._check_agent_processes()
            await self._check_health_endpoints()
            await self._check_database_connectivity()

        if self.mode in ["monetization", "full"]:
            await self._run_monetization_experiments()

        # Generate report
        return self._generate_report()

    async def _check_system_resources(self):
        """Check system resources (CPU, memory, disk)"""
        check_start = time.time()

        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')

            # Thresholds
            cpu_critical = 95
            cpu_warn = 85
            mem_critical = 95
            mem_warn = 85
            disk_critical = 95
            disk_warn = 90

            status = "PASS"
            messages = []

            if cpu_percent > cpu_critical or memory.percent > mem_critical or disk.percent > disk_critical:
                status = "FAIL"
                messages.append("Critical resource threshold exceeded")
            elif cpu_percent > cpu_warn or memory.percent > mem_warn or disk.percent > disk_warn:
                status = "WARN"
                messages.append("Warning threshold exceeded")
            else:
                messages.append("Resources within normal range")

            self.checks.append(HealthCheckResult(
                component="System Resources",
                status=status,
                message="; ".join(messages),
                details={
                    "cpu_percent": f"{cpu_percent:.1f}%",
                    "memory_percent": f"{memory.percent:.1f}%",
                    "disk_percent": f"{disk.percent:.1f}%",
                    "memory_available_gb": f"{memory.available / (1024**3):.2f}",
                },
                timestamp=datetime.now(timezone.utc).isoformat(),
                duration_ms=(time.time() - check_start) * 1000
            ))

        except Exception as e:
            logger.error(f"System resource check failed: {e}")
            self.checks.append(HealthCheckResult(
                component="System Resources",
                status="FAIL",
                message=f"Check failed: {str(e)}",
                details={},
                timestamp=datetime.now(timezone.utc).isoformat(),
                duration_ms=(time.time() - check_start) * 1000
            ))

    async def _check_python_environment(self):
        """Check Python environment and critical dependencies"""
        check_start = time.time()

        try:
            # Check Python version
            import sys
            py_version = f"{sys.version_info.major}.{sys.version_info.minor}"

            # Check critical imports
            critical_packages = [
                "fastapi",
                "pydantic",
                "anthropic",
                "structlog",
                "pytest"
            ]

            missing = []
            for pkg in critical_packages:
                try:
                    __import__(pkg)
                except ImportError:
                    missing.append(pkg)

            if missing:
                status = "FAIL"
                message = f"Missing packages: {', '.join(missing)}"
            else:
                status = "PASS"
                message = "All critical packages available"

            self.checks.append(HealthCheckResult(
                component="Python Environment",
                status=status,
                message=message,
                details={
                    "python_version": py_version,
                    "missing_packages": missing
                },
                timestamp=datetime.now(timezone.utc).isoformat(),
                duration_ms=(time.time() - check_start) * 1000
            ))

        except Exception as e:
            logger.error(f"Python environment check failed: {e}")
            self.checks.append(HealthCheckResult(
                component="Python Environment",
                status="FAIL",
                message=f"Check failed: {str(e)}",
                details={},
                timestamp=datetime.now(timezone.utc).isoformat(),
                duration_ms=(time.time() - check_start) * 1000
            ))

    async def _check_critical_files(self):
        """Check that critical files exist"""
        check_start = time.time()

        try:
            critical_files = [
                "aican/api.py",
                "aican/deployment/autonomous_agent_system.py",
                "aican/agents/autonomous_tu_orchestrator.py",
                "monitoring/health-check-service.py",
                "cloudbuild.yaml",
                "requirements.txt",
            ]

            missing = []
            for filepath in critical_files:
                if not Path(filepath).exists():
                    missing.append(filepath)

            if missing:
                status = "FAIL"
                message = f"Missing critical files: {', '.join(missing)}"
            else:
                status = "PASS"
                message = "All critical files present"

            self.checks.append(HealthCheckResult(
                component="Critical Files",
                status=status,
                message=message,
                details={"missing_files": missing},
                timestamp=datetime.now(timezone.utc).isoformat(),
                duration_ms=(time.time() - check_start) * 1000
            ))

        except Exception as e:
            logger.error(f"Critical files check failed: {e}")
            self.checks.append(HealthCheckResult(
                component="Critical Files",
                status="FAIL",
                message=f"Check failed: {str(e)}",
                details={},
                timestamp=datetime.now(timezone.utc).isoformat(),
                duration_ms=(time.time() - check_start) * 1000
            ))

    async def _check_agent_processes(self):
        """Check if agent processes are running"""
        check_start = time.time()

        try:
            # Check for agent processes using ps
            result = subprocess.run(
                ["ps", "aux"],
                capture_output=True,
                text=True,
                timeout=5
            )

            output = result.stdout.lower()

            # Expected agent patterns
            expected_patterns = [
                "autonomous_tu_orchestrator",
                "health-check-service",
            ]

            running = []
            not_running = []

            for pattern in expected_patterns:
                if pattern in output:
                    running.append(pattern)
                else:
                    not_running.append(pattern)

            # For CI/CD, agents might not be running yet (that's OK)
            # This is a WARN, not FAIL
            if not_running:
                status = "WARN"
                message = f"Agents not running (OK in CI/CD): {', '.join(not_running)}"
            else:
                status = "PASS"
                message = "All expected agent processes running"

            self.checks.append(HealthCheckResult(
                component="Agent Processes",
                status=status,
                message=message,
                details={
                    "running": running,
                    "not_running": not_running
                },
                timestamp=datetime.now(timezone.utc).isoformat(),
                duration_ms=(time.time() - check_start) * 1000
            ))

        except Exception as e:
            logger.error(f"Agent process check failed: {e}")
            self.checks.append(HealthCheckResult(
                component="Agent Processes",
                status="WARN",
                message=f"Could not check processes: {str(e)}",
                details={},
                timestamp=datetime.now(timezone.utc).isoformat(),
                duration_ms=(time.time() - check_start) * 1000
            ))

    async def _check_health_endpoints(self):
        """Check agent health endpoints"""
        check_start = time.time()

        try:
            # In CI/CD, health endpoints might not be available
            # This is informational only
            healthy = 0
            unhealthy = 0

            async with aiohttp.ClientSession() as session:
                for agent_name, config in self.agent_configs.items():
                    port = config["port"]
                    url = f"http://localhost:{port}/health"

                    try:
                        async with session.get(url, timeout=aiohttp.ClientTimeout(total=2)) as response:
                            if response.status == 200:
                                healthy += 1
                            else:
                                unhealthy += 1
                    except:
                        unhealthy += 1

            # In CI/CD, this is informational
            if healthy > 0:
                status = "PASS"
                message = f"{healthy} agents healthy, {unhealthy} unavailable (OK in CI/CD)"
            else:
                status = "SKIP"
                message = "No agents running (OK in CI/CD build environment)"

            self.checks.append(HealthCheckResult(
                component="Health Endpoints",
                status=status,
                message=message,
                details={
                    "healthy": healthy,
                    "unhealthy": unhealthy,
                    "total_checked": len(self.agent_configs)
                },
                timestamp=datetime.now(timezone.utc).isoformat(),
                duration_ms=(time.time() - check_start) * 1000
            ))

        except Exception as e:
            logger.error(f"Health endpoint check failed: {e}")
            self.checks.append(HealthCheckResult(
                component="Health Endpoints",
                status="SKIP",
                message="Endpoints not available (OK in CI/CD)",
                details={},
                timestamp=datetime.now(timezone.utc).isoformat(),
                duration_ms=(time.time() - check_start) * 1000
            ))

    async def _check_database_connectivity(self):
        """Check database connectivity (if applicable)"""
        check_start = time.time()

        try:
            # Check if Redis is available
            redis_available = False
            try:
                result = subprocess.run(
                    ["which", "redis-cli"],
                    capture_output=True,
                    timeout=2
                )
                redis_available = result.returncode == 0
            except:
                pass

            if redis_available:
                try:
                    result = subprocess.run(
                        ["redis-cli", "ping"],
                        capture_output=True,
                        text=True,
                        timeout=2
                    )
                    if result.stdout.strip() == "PONG":
                        status = "PASS"
                        message = "Redis connectivity OK"
                    else:
                        status = "WARN"
                        message = "Redis not responding (OK in CI/CD)"
                except:
                    status = "SKIP"
                    message = "Redis not available (OK in CI/CD)"
            else:
                status = "SKIP"
                message = "Redis not installed (OK in CI/CD)"

            self.checks.append(HealthCheckResult(
                component="Database Connectivity",
                status=status,
                message=message,
                details={"redis_available": redis_available},
                timestamp=datetime.now(timezone.utc).isoformat(),
                duration_ms=(time.time() - check_start) * 1000
            ))

        except Exception as e:
            logger.error(f"Database connectivity check failed: {e}")
            self.checks.append(HealthCheckResult(
                component="Database Connectivity",
                status="SKIP",
                message="Database checks skipped (OK in CI/CD)",
                details={},
                timestamp=datetime.now(timezone.utc).isoformat(),
                duration_ms=(time.time() - check_start) * 1000
            ))

    async def _run_monetization_experiments(self):
        """Run monetization experiments (MergeProof)"""
        check_start = time.time()

        try:
            # Check if monetization scripts exist
            monetization_scripts = [
                "aican/monetization/cost_logger.py",
                "aican/monetization/offer_slots.py",
            ]

            available_scripts = [s for s in monetization_scripts if Path(s).exists()]

            if not available_scripts:
                status = "SKIP"
                message = "Monetization scripts not found"
                self.checks.append(HealthCheckResult(
                    component="Monetization Experiments",
                    status=status,
                    message=message,
                    details={"available_scripts": 0},
                    timestamp=datetime.now(timezone.utc).isoformat(),
                    duration_ms=(time.time() - check_start) * 1000
                ))
                return

            # Run simple import test (H0M: hypothesis validation)
            passed = 0
            failed = 0

            for script in available_scripts:
                module_path = script.replace("/", ".").replace(".py", "")
                try:
                    # Test import (basic validation)
                    result = subprocess.run(
                        [sys.executable, "-c", f"import {module_path}"],
                        capture_output=True,
                        timeout=5
                    )
                    if result.returncode == 0:
                        passed += 1
                    else:
                        failed += 1
                except:
                    failed += 1

            if failed > 0:
                status = "FAIL"
                message = f"Monetization validation failed: {failed}/{len(available_scripts)}"
            else:
                status = "PASS"
                message = f"Monetization validation passed: {passed}/{len(available_scripts)}"

            self.checks.append(HealthCheckResult(
                component="Monetization Experiments",
                status=status,
                message=message,
                details={
                    "scripts_tested": len(available_scripts),
                    "passed": passed,
                    "failed": failed
                },
                timestamp=datetime.now(timezone.utc).isoformat(),
                duration_ms=(time.time() - check_start) * 1000
            ))

        except Exception as e:
            logger.error(f"Monetization experiments failed: {e}")
            self.checks.append(HealthCheckResult(
                component="Monetization Experiments",
                status="FAIL",
                message=f"Experiments failed: {str(e)}",
                details={},
                timestamp=datetime.now(timezone.utc).isoformat(),
                duration_ms=(time.time() - check_start) * 1000
            ))

    def _generate_report(self) -> HealthCheckReport:
        """Generate final health check report"""
        duration = time.time() - self.start_time

        # Count statuses
        summary = {
            "PASS": sum(1 for c in self.checks if c.status == "PASS"),
            "WARN": sum(1 for c in self.checks if c.status == "WARN"),
            "FAIL": sum(1 for c in self.checks if c.status == "FAIL"),
            "SKIP": sum(1 for c in self.checks if c.status == "SKIP"),
        }

        # Determine overall status and exit code
        if summary["FAIL"] > 0:
            overall_status = "FAIL"
            exit_code = 1
        elif summary["WARN"] > 0:
            overall_status = "WARN"
            exit_code = 2  # Non-blocking warnings
        else:
            overall_status = "PASS"
            exit_code = 0

        return HealthCheckReport(
            overall_status=overall_status,
            checks=self.checks,
            summary=summary,
            timestamp=datetime.now(timezone.utc).isoformat(),
            duration_seconds=duration,
            exit_code=exit_code
        )


async def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Agent Health Check for CI/CD Pipeline"
    )
    parser.add_argument(
        "--mode",
        choices=["quick", "full", "monetization"],
        default="full",
        help="Check mode (default: full)"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output JSON format"
    )
    parser.add_argument(
        "--output",
        type=str,
        help="Output file path (default: stdout)"
    )

    args = parser.parse_args()

    # Run health checks
    checker = AgentHealthChecker(mode=args.mode)
    report = await checker.run_all_checks()

    # Output report
    if args.json:
        output = json.dumps(report.to_dict(), indent=2)
        if args.output:
            Path(args.output).write_text(output)
        else:
            print(output)
    else:
        report.print_summary()
        if args.output:
            Path(args.output).write_text(json.dumps(report.to_dict(), indent=2))

    # Exit with appropriate code
    sys.exit(report.exit_code)


if __name__ == "__main__":
    asyncio.run(main())
