"""
Autonomous Agent Daemon Launcher - True 24/7 Agent Autonomy

Purpose:
- Bootstrap agents as background daemon services (not interface-dependent)
- Enable self-healing and auto-restart on crash
- Manage checkpoint persistence across restarts
- Direct Team Bus coordination (no CC relay needed)

Architecture:
- Daemon spawner: Launches agents as background processes
- Health monitor: Watches daemon status, auto-restarts on failure
- Checkpoint manager: Saves/restores agent state
- Direct coordination: Posts directly to Team Bus Issue #2398

This enables true autonomous execution 24/7 without Claude Code session dependency.
"""

import asyncio
import json
import logging
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)
logger = logging.getLogger(__name__)


class AgentDaemonLauncher:
    """Launches and manages autonomous agent daemons."""

    def __init__(self, repo_root: str = "/Users/nguythe/AiCan_2.0"):
        """Initialize daemon launcher.

        Args:
            repo_root: Path to AiCan_2.0 repository
        """
        self.repo_root = Path(repo_root)
        self.daemons_dir = self.repo_root / "aican" / "agents" / "daemons"
        self.checkpoint_dir = self.repo_root / "DevAge" / "agent_checkpoints"
        self.log_dir = self.repo_root / "logs" / "agent_daemons"

        # Ensure directories exist
        self.daemons_dir.mkdir(parents=True, exist_ok=True)
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)
        self.log_dir.mkdir(parents=True, exist_ok=True)

        self.running_daemons: Dict[str, int] = {}  # agent_name -> PID
        self.daemon_config_file = self.checkpoint_dir / "daemon_status.json"

    def launch_agent_daemon(
        self,
        agent_name: str,
        agent_class: str,
        auto_restart: bool = True,
        checkpoint_interval: int = 60
    ) -> bool:
        """Launch an agent as a background daemon.

        Args:
            agent_name: Name of agent (e.g., 'lead_agent', 'email_agent')
            agent_class: Full class path (e.g., 'aican.agents.lead_agent.LeadAgent')
            auto_restart: Auto-restart daemon if it crashes
            checkpoint_interval: Seconds between checkpoint saves

        Returns:
            True if daemon started successfully
        """
        logger.info(f"Launching daemon: {agent_name} ({agent_class})")

        # Create daemon startup script
        script_path = self.daemons_dir / f"{agent_name}_daemon.py"
        script_content = self._generate_daemon_script(
            agent_name, agent_class, checkpoint_interval
        )

        with open(script_path, 'w') as f:
            f.write(script_content)

        # Launch daemon process
        log_file = self.log_dir / f"{agent_name}.log"

        try:
            # Start process (detached, so it survives parent exit)
            if sys.platform == "darwin":  # macOS
                # Use 'nohup' for macOS to detach process
                cmd = [
                    "nohup",
                    sys.executable,
                    str(script_path),
                    f"--agent-name={agent_name}",
                    f"--checkpoint-interval={checkpoint_interval}",
                    f"--repo-root={self.repo_root}",
                    f">> {log_file} 2>&1 &"
                ]
                process = subprocess.Popen(
                    " ".join(cmd),
                    shell=True,
                    cwd=str(self.repo_root),
                    preexec_fn=os.setsid  # Create new process group
                )
            else:  # Linux/Windows
                process = subprocess.Popen(
                    [
                        sys.executable,
                        str(script_path),
                        f"--agent-name={agent_name}",
                        f"--checkpoint-interval={checkpoint_interval}",
                        f"--repo-root={self.repo_root}",
                    ],
                    cwd=str(self.repo_root),
                    stdout=open(log_file, 'a'),
                    stderr=subprocess.STDOUT,
                    start_new_session=True  # Detach from parent
                )

            self.running_daemons[agent_name] = process.pid
            self._save_daemon_status()

            logger.info(f"Daemon started: {agent_name} (PID: {process.pid})")
            return True

        except Exception as e:
            logger.error(f"Failed to start daemon {agent_name}: {e}")
            return False

    def monitor_daemons(self, check_interval: int = 30) -> None:
        """Monitor running daemons and auto-restart if needed.

        Args:
            check_interval: Seconds between health checks
        """
        logger.info("Starting daemon monitor (runs indefinitely)")

        while True:
            try:
                self._check_daemon_health()
                time.sleep(check_interval)
            except KeyboardInterrupt:
                logger.info("Monitor stopped by user")
                break
            except Exception as e:
                logger.error(f"Error in daemon monitor: {e}")
                time.sleep(check_interval)

    def _check_daemon_health(self) -> None:
        """Check if all daemons are healthy, restart if needed."""
        config = self._load_daemon_config()

        if not config or "daemons" not in config:
            return

        for daemon_info in config["daemons"]:
            agent_name = daemon_info["name"]
            pid = daemon_info.get("pid")
            should_run = daemon_info.get("auto_restart", True)

            # Check if process is still running
            is_running = self._is_process_running(pid) if pid else False

            if should_run and not is_running:
                logger.warning(f"Daemon {agent_name} is down, restarting...")
                agent_class = daemon_info.get("class")
                if agent_class:
                    self.launch_agent_daemon(agent_name, agent_class)

    def _is_process_running(self, pid: int) -> bool:
        """Check if a process with given PID is running.

        Args:
            pid: Process ID

        Returns:
            True if process is running
        """
        try:
            # Try to send signal 0 (check if process exists)
            os.kill(pid, 0)
            return True
        except (ProcessLookupError, PermissionError):
            return False
        except Exception:
            return False

    def stop_all_daemons(self) -> None:
        """Stop all running daemon processes."""
        logger.info("Stopping all daemons...")

        for agent_name, pid in self.running_daemons.items():
            try:
                if sys.platform == "darwin":
                    # macOS: kill process group
                    os.killpg(os.getpgid(pid), 9)
                else:
                    # Linux: kill process group
                    os.kill(pid, 9)
                logger.info(f"Stopped daemon: {agent_name} (PID: {pid})")
            except (ProcessLookupError, PermissionError):
                logger.info(f"Daemon already stopped: {agent_name}")
            except Exception as e:
                logger.error(f"Error stopping daemon {agent_name}: {e}")

        self.running_daemons.clear()
        self._save_daemon_status()

    def get_daemon_status(self) -> Dict:
        """Get status of all configured daemons.

        Returns:
            Dictionary with daemon status info
        """
        config = self._load_daemon_config()
        status = {"timestamp": datetime.utcnow().isoformat(), "daemons": []}

        if config and "daemons" in config:
            for daemon_info in config["daemons"]:
                agent_name = daemon_info["name"]
                pid = daemon_info.get("pid")
                is_running = self._is_process_running(pid) if pid else False

                status["daemons"].append({
                    "name": agent_name,
                    "pid": pid,
                    "running": is_running,
                    "should_run": daemon_info.get("auto_restart", True),
                    "class": daemon_info.get("class"),
                })

        return status

    def _generate_daemon_script(
        self,
        agent_name: str,
        agent_class: str,
        checkpoint_interval: int
    ) -> str:
        """Generate Python script to run agent as daemon.

        Args:
            agent_name: Agent name
            agent_class: Full class path
            checkpoint_interval: Checkpoint interval in seconds

        Returns:
            Python script content
        """
        return f'''#!/usr/bin/env python3
"""Autonomous daemon for {agent_name}"""

import asyncio
import sys
import time
import logging
from pathlib import Path

# Add repo to path
repo_root = Path("{self.repo_root}")
sys.path.insert(0, str(repo_root))

from aican.agents.base_agent import BaseAgent
from aican.orchestrator.bus_coordinator import TeamBusCoordinator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("{agent_name}_daemon")


async def run_agent_daemon():
    """Run {agent_name} as autonomous daemon."""
    logger.info("Starting autonomous daemon for {agent_name}")

    try:
        # Import agent class dynamically
        module_path, class_name = "{agent_class}".rsplit(".", 1)
        module = __import__(module_path, fromlist=[class_name])
        AgentClass = getattr(module, class_name)

        # Instantiate agent
        agent = AgentClass()
        logger.info(f"Agent instantiated: {{agent.__class__.__name__}}")

        # Initialize Team Bus coordinator for direct posting
        bus = TeamBusCoordinator(issue_number=2398)

        # Post startup message
        await bus.post_status(
            agent_id="{agent_name}",
            status="RUNNING",
            message=f"Daemon started for {{agent.__class__.__name__}}"
        )

        # Run agent loop
        last_checkpoint = time.time()
        while True:
            try:
                # Execute agent's autonomous loop
                if hasattr(agent, 'autonomous_loop'):
                    await agent.autonomous_loop()

                # Save checkpoint periodically
                if time.time() - last_checkpoint > {checkpoint_interval}:
                    if hasattr(agent, 'save_checkpoint'):
                        agent.save_checkpoint()
                    last_checkpoint = time.time()

                await asyncio.sleep(1)  # Prevent busy loop

            except Exception as e:
                logger.error(f"Error in autonomous loop: {{e}}", exc_info=True)
                await asyncio.sleep(5)  # Back off on errors

    except Exception as e:
        logger.error(f"Fatal error in daemon: {{e}}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(run_agent_daemon())
'''

    def _load_daemon_config(self) -> Optional[Dict]:
        """Load daemon configuration from file.

        Returns:
            Configuration dictionary or None
        """
        if not self.daemon_config_file.exists():
            return None

        try:
            with open(self.daemon_config_file) as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading daemon config: {e}")
            return None

    def _save_daemon_status(self) -> None:
        """Save current daemon status to file."""
        config = self._load_daemon_config() or {"daemons": []}

        # Update running daemons in config
        for agent_name, pid in self.running_daemons.items():
            # Find or create entry
            found = False
            for daemon in config.get("daemons", []):
                if daemon["name"] == agent_name:
                    daemon["pid"] = pid
                    found = True
                    break

            if not found:
                config.setdefault("daemons", []).append({
                    "name": agent_name,
                    "pid": pid,
                    "auto_restart": True
                })

        config["last_update"] = datetime.utcnow().isoformat()

        try:
            with open(self.daemon_config_file, 'w') as f:
                json.dump(config, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving daemon status: {e}")


async def main():
    """Main entry point for autonomous agent daemon launcher."""
    launcher = AgentDaemonLauncher()

    # Launch all autonomous agents
    agents_to_launch = [
        ("lead_agent", "aican.agents.lead_agent.LeadAgent"),
        ("email_agent", "aican.agents.email_agent.EmailAgent"),
        ("demo_booking_agent", "aican.agents.demo_booking_agent.DemoBookingAgent"),
        ("revenue_tracking_agent", "aican.agents.revenue_tracking_agent.RevenueTrackingAgent"),
    ]

    logger.info("Launching autonomous agent daemons...")
    for agent_name, agent_class in agents_to_launch:
        launcher.launch_agent_daemon(agent_name, agent_class)

    # Monitor daemons (runs forever)
    logger.info("Starting daemon monitor...")
    launcher.monitor_daemons()


if __name__ == "__main__":
    asyncio.run(main())
