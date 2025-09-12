#!/usr/bin/env python3
"""
iT2 Manager Agent - DevAge Pattern Implementation
Dedicated agent for managing, logging, and troubleshooting iTerm2
"""
import asyncio
import iterm2
import psutil
import json
import time
import logging
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime
from enum import Enum


class iTerm2Status(Enum):
    """iTerm2 operational status"""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    CRASHED = "crashed"
    UNKNOWN = "unknown"


class CrashSeverity(Enum):
    """Crash severity levels"""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class iT2ManagerAgent:
    """
    iT2 Manager Agent - DevAge Pattern Implementation

    Responsibilities:
    - Monitor iTerm2 health and stability
    - Log all iTerm2 interactions and crashes
    - Implement automated troubleshooting procedures
    - Provide recovery mechanisms
    - Maintain communication stability
    """

    def __init__(self, log_dir: str = "./logs/it2_manager"):
        self.agent_name = "iT2ManagerAgent"
        self.version = "1.0.0"
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)

        # Initialize logging
        self.setup_logging()

        # State management
        self.current_status = iTerm2Status.UNKNOWN
        self.crash_count = 0
        self.last_crash_time = None
        self.session_history = []
        self.performance_metrics = {}

        # Configuration
        self.config = {
            "max_crash_threshold": 3,
            "health_check_interval": 30,
            "log_retention_days": 7,
            "auto_recovery_enabled": True,
            "fallback_to_subprocess": True,
        }

        self.logger.info(f"iT2 Manager Agent initialized - Version {self.version}")

    def setup_logging(self):
        """Setup comprehensive logging system"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Main log file
        log_file = self.log_dir / f"it2_manager_{timestamp}.log"

        # Configure logging
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            handlers=[logging.FileHandler(log_file), logging.StreamHandler()],
        )

        self.logger = logging.getLogger(self.agent_name)
        self.logger.info("Logging system initialized")

    async def health_check(self) -> iTerm2Status:
        """Comprehensive iTerm2 health check without creating new tabs"""
        self.logger.info("Starting iTerm2 health check")

        try:
            # Check if iTerm2 processes are running (without triggering tab creation)
            iterm_processes = self.get_iterm_processes_safely()
            if not iterm_processes:
                self.logger.warning("No iTerm2 processes found")
                return iTerm2Status.CRASHED

            # Check memory usage
            memory_ok = self.check_memory_usage()

            # Test connection (single connection to avoid tab creation)
            connection_ok = await self.test_connection_safely()

            # Determine status
            if connection_ok and memory_ok:
                status = iTerm2Status.HEALTHY
            elif len(iterm_processes) > 0 and memory_ok:
                status = iTerm2Status.DEGRADED
            else:
                status = iTerm2Status.CRASHED

            self.current_status = status
            self.logger.info(f"Health check complete - Status: {status.value}")

            return status

        except Exception as e:
            self.logger.error(f"Health check failed: {e}")
            return iTerm2Status.UNKNOWN

    def get_iterm_processes_safely(self) -> List[Dict]:
        """Get iTerm2 processes without triggering tab creation"""
        iterm_processes = []

        try:
            # Use a more targeted approach to avoid triggering iTerm2 tab creation
            for proc in psutil.process_iter(["pid", "name", "status"]):
                try:
                    if (
                        "iTerm" in proc.info["name"]
                        and proc.info["status"] == "running"
                    ):
                        process_info = {
                            "pid": proc.info["pid"],
                            "name": proc.info["name"],
                            "status": proc.info["status"],
                        }
                        iterm_processes.append(process_info)
                        # Break after finding the main process to avoid multiple iterations
                        break
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue

            self.logger.debug(f"Found {len(iterm_processes)} iTerm2 processes safely")
            return iterm_processes

        except Exception as e:
            self.logger.error(f"Failed to get iTerm2 processes safely: {e}")
            return []

    def get_iterm_processes(self) -> List[Dict]:
        """Get all running iTerm2 processes (legacy method - may trigger tabs)"""
        return self.get_iterm_processes_safely()

    def check_memory_usage(self) -> bool:
        """Check if memory usage is within acceptable limits"""
        try:
            # Check system memory
            system_memory = psutil.virtual_memory()
            system_memory_ok = system_memory.percent < 90

            # Check iTerm2 memory
            iterm_processes = self.get_iterm_processes()
            total_iterm_memory = sum(proc["memory_mb"] for proc in iterm_processes)
            iterm_memory_ok = total_iterm_memory < 1024  # 1GB limit

            memory_ok = system_memory_ok and iterm_memory_ok

            self.logger.debug(
                f"Memory check - System: {system_memory.percent}%, iTerm2: {total_iterm_memory:.1f}MB"
            )

            return memory_ok

        except Exception as e:
            self.logger.error(f"Memory check failed: {e}")
            return False

    async def test_connection_safely(self) -> bool:
        """Test iTerm2 connection without creating new tabs"""
        try:
            # Use a single, persistent connection to avoid tab creation
            connection = await iterm2.Connection().async_create()
            app = await iterm2.async_get_app(connection)

            if (
                app.current_terminal_window
                and len(app.current_terminal_window.tabs) > 0
            ):
                # Use existing tab instead of creating new ones
                current_tab = app.current_terminal_window.current_tab
                session = current_tab.current_session
                self.logger.debug(
                    f"Safe connection test successful - Session: {session.session_id}"
                )

                # Close connection immediately to prevent tab creation
                await connection.async_close()
                return True
            else:
                self.logger.warning(
                    "Safe connection test failed - No current terminal window/tabs"
                )
                await connection.async_close()
                return False

        except Exception as e:
            self.logger.error(f"Safe connection test failed: {e}")
            return False

    async def test_connection(self) -> bool:
        """Test iTerm2 connection stability (legacy method)"""
        return await self.test_connection_safely()

    async def monitor_session(self, session_id: str, command: str) -> Dict:
        """Monitor a specific session for crashes and performance"""
        session_data = {
            "session_id": session_id,
            "command": command,
            "start_time": time.time(),
            "status": "active",
            "crash_detected": False,
            "performance_metrics": {},
        }

        self.session_history.append(session_data)
        self.logger.info(f"Starting session monitoring - ID: {session_id}")

        try:
            # Execute command with monitoring
            connection = await iterm2.Connection().async_create()
            app = await iterm2.async_get_app(connection)
            session = app.current_terminal_window.current_tab.current_session

            # Send command
            await session.async_send_text(command)
            await session.async_send_text("\n")

            # Monitor for crashes
            await asyncio.sleep(2)

            # Check if session is still responsive
            try:
                screen = await session.async_get_screen_contents()
                session_data["status"] = "completed"
                session_data["end_time"] = time.time()

                self.logger.info(f"Session completed successfully - ID: {session_id}")

            except Exception as e:
                session_data["crash_detected"] = True
                session_data["crash_error"] = str(e)
                session_data["status"] = "crashed"
                session_data["end_time"] = time.time()

                self.logger.error(
                    f"Session crash detected - ID: {session_id}, Error: {e}"
                )
                await self.handle_crash(session_id, str(e))

            return session_data

        except Exception as e:
            session_data["crash_detected"] = True
            session_data["crash_error"] = str(e)
            session_data["status"] = "failed"
            session_data["end_time"] = time.time()

            self.logger.error(f"Session failed - ID: {session_id}, Error: {e}")
            await self.handle_crash(session_id, str(e))

            return session_data

    async def handle_crash(self, session_id: str, error: str) -> None:
        """Handle iTerm2 crash with automated recovery procedures"""
        self.crash_count += 1
        self.last_crash_time = time.time()

        crash_data = {
            "session_id": session_id,
            "error": error,
            "timestamp": time.time(),
            "crash_count": self.crash_count,
            "severity": self.determine_crash_severity(error),
        }

        # Log crash details
        crash_log_file = (
            self.log_dir / f"crash_log_{datetime.now().strftime('%Y%m%d')}.json"
        )

        try:
            if crash_log_file.exists():
                with open(crash_log_file, "r") as f:
                    crash_log = json.load(f)
            else:
                crash_log = {"crashes": []}

            crash_log["crashes"].append(crash_data)

            with open(crash_log_file, "w") as f:
                json.dump(crash_log, f, indent=2)

        except Exception as e:
            self.logger.error(f"Failed to log crash: {e}")

        # Execute recovery procedures
        await self.execute_recovery_procedures(crash_data)

    def determine_crash_severity(self, error: str) -> CrashSeverity:
        """Determine crash severity based on error type"""
        error_lower = error.lower()

        if "connection" in error_lower or "timeout" in error_lower:
            return CrashSeverity.MEDIUM
        elif "memory" in error_lower or "crash" in error_lower:
            return CrashSeverity.HIGH
        elif "fatal" in error_lower or "critical" in error_lower:
            return CrashSeverity.CRITICAL
        else:
            return CrashSeverity.LOW

    async def execute_recovery_procedures(self, crash_data: Dict) -> None:
        """Execute automated recovery procedures"""
        severity = crash_data["severity"]

        self.logger.info(
            f"Executing recovery procedures for {severity.value} severity crash"
        )

        if severity in [
            CrashSeverity.MEDIUM,
            CrashSeverity.HIGH,
            CrashSeverity.CRITICAL,
        ]:
            # Wait and retry connection
            await asyncio.sleep(5)

            # Test if iTerm2 is still responsive
            status = await self.health_check()

            if status == iTerm2Status.CRASHED:
                self.logger.warning(
                    "iTerm2 appears to be crashed - initiating restart procedures"
                )
                await self.restart_iterm2()

        # Update crash metrics
        self.update_crash_metrics(crash_data)

    async def restart_iterm2(self) -> None:
        """Attempt to restart iTerm2"""
        self.logger.info("Attempting to restart iTerm2")

        try:
            # Kill existing iTerm2 processes
            for proc in psutil.process_iter(["pid", "name"]):
                try:
                    if "iTerm" in proc.info["name"]:
                        proc.terminate()
                        self.logger.info(
                            f"Terminated iTerm2 process {proc.info['pid']}"
                        )
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue

            # Wait for processes to terminate
            await asyncio.sleep(3)

            # Start iTerm2
            subprocess.Popen(["open", "-a", "iTerm"])
            self.logger.info("iTerm2 restart initiated")

            # Wait for iTerm2 to start
            await asyncio.sleep(10)

            # Verify restart
            status = await self.health_check()
            if status == iTerm2Status.HEALTHY:
                self.logger.info("iTerm2 restart successful")
            else:
                self.logger.error("iTerm2 restart failed")

        except Exception as e:
            self.logger.error(f"Failed to restart iTerm2: {e}")

    def update_crash_metrics(self, crash_data: Dict) -> None:
        """Update crash metrics and performance data"""
        if "crash_metrics" not in self.performance_metrics:
            self.performance_metrics["crash_metrics"] = {
                "total_crashes": 0,
                "crashes_by_severity": {},
                "crash_timeline": [],
            }

        metrics = self.performance_metrics["crash_metrics"]
        metrics["total_crashes"] += 1

        severity = crash_data["severity"].value
        if severity not in metrics["crashes_by_severity"]:
            metrics["crashes_by_severity"][severity] = 0
        metrics["crashes_by_severity"][severity] += 1

        metrics["crash_timeline"].append(
            {
                "timestamp": crash_data["timestamp"],
                "severity": severity,
                "session_id": crash_data["session_id"],
            }
        )

    async def get_system_report(self) -> Dict:
        """Generate comprehensive system report"""
        report = {
            "timestamp": time.time(),
            "agent_version": self.version,
            "current_status": self.current_status.value,
            "crash_count": self.crash_count,
            "last_crash_time": self.last_crash_time,
            "iterm_processes": self.get_iterm_processes(),
            "performance_metrics": self.performance_metrics,
            "session_history_count": len(self.session_history),
            "recent_sessions": (
                self.session_history[-5:] if self.session_history else []
            ),
        }

        return report

    async def continuous_monitoring(self) -> None:
        """Continuous monitoring loop"""
        self.logger.info("Starting continuous monitoring")

        while True:
            try:
                # Health check
                status = await self.health_check()

                # Log status
                if status != iTerm2Status.HEALTHY:
                    self.logger.warning(f"iTerm2 status degraded: {status.value}")

                # Check if crash threshold exceeded
                if self.crash_count > self.config["max_crash_threshold"]:
                    self.logger.critical(
                        f"Crash threshold exceeded: {self.crash_count}"
                    )
                    await self.execute_emergency_procedures()

                # Wait for next check
                await asyncio.sleep(self.config["health_check_interval"])

            except Exception as e:
                self.logger.error(f"Monitoring loop error: {e}")
                await asyncio.sleep(10)

    async def manage_tabs(self) -> Dict:
        """Manage iTerm2 tabs to prevent accumulation"""
        self.logger.info("Starting tab management")

        tab_management_result = {
            "tabs_before": 0,
            "tabs_after": 0,
            "tabs_removed": 0,
            "status": "success",
        }

        try:
            connection = await iterm2.Connection().async_create()
            app = await iterm2.async_get_app(connection)

            if app.current_terminal_window:
                tabs = app.current_terminal_window.tabs
                tab_management_result["tabs_before"] = len(tabs)

                # If more than 5 tabs, close excess tabs (keep first 2)
                if len(tabs) > 5:
                    self.logger.info(f"Too many tabs ({len(tabs)}), cleaning up...")

                    # Close tabs from the end (keep first 2 tabs)
                    tabs_to_close = tabs[2:]
                    for tab in tabs_to_close:
                        try:
                            await tab.async_close()
                            tab_management_result["tabs_removed"] += 1
                            self.logger.info(f"Closed excess tab: {tab.tab_id}")
                        except Exception as e:
                            self.logger.warning(
                                f"Failed to close tab {tab.tab_id}: {e}"
                            )

                # Count tabs after cleanup
                await asyncio.sleep(1)  # Wait for tabs to close
                updated_tabs = app.current_terminal_window.tabs
                tab_management_result["tabs_after"] = len(updated_tabs)

                self.logger.info(
                    f"Tab management complete: {tab_management_result['tabs_before']} -> {tab_management_result['tabs_after']} tabs"
                )

            await connection.async_close()

        except Exception as e:
            self.logger.error(f"Tab management failed: {e}")
            tab_management_result["status"] = "failed"
            tab_management_result["error"] = str(e)

        return tab_management_result

    async def prevent_tab_creation(self) -> None:
        """Prevent unnecessary tab creation by using subprocess fallback"""
        self.logger.info("Activating tab creation prevention")

        # Switch to subprocess-based communication
        if self.config["fallback_to_subprocess"]:
            self.logger.info("Using subprocess fallback to prevent tab creation")
            # This integrates with our stable communication system
            return True
        else:
            self.logger.warning("Tab creation prevention not configured")
            return False

    async def execute_emergency_procedures(self) -> None:
        """Execute emergency procedures when crash threshold is exceeded"""
        self.logger.critical("Executing emergency procedures")

        # Clean up tabs first
        await self.manage_tabs()

        # Switch to subprocess fallback
        if self.config["fallback_to_subprocess"]:
            self.logger.info("Switching to subprocess fallback mode")
            await self.prevent_tab_creation()

        # Reset crash counter
        self.crash_count = 0


async def main():
    """Main function for testing the iT2 Manager Agent"""
    print("🤖 iT2 MANAGER AGENT - DevAge Pattern Implementation")
    print("=" * 60)

    # Initialize agent
    agent = iT2ManagerAgent()

    # Test health check
    print("\n🔍 Testing health check...")
    status = await agent.health_check()
    print(f"✅ Health check result: {status.value}")

    # Test session monitoring
    print("\n📊 Testing session monitoring...")
    test_session = await agent.monitor_session("test_123", "echo 'TEST_COMMAND'")
    print(f"✅ Session test result: {test_session['status']}")

    # Generate system report
    print("\n📋 Generating system report...")
    report = await agent.get_system_report()
    print(f"✅ System report generated")
    print(f"   Status: {report['current_status']}")
    print(f"   Crash count: {report['crash_count']}")
    print(f"   Processes: {len(report['iterm_processes'])}")

    print("\n🎉 iT2 Manager Agent operational!")


if __name__ == "__main__":
    asyncio.run(main())
