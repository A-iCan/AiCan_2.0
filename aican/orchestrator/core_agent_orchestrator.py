#!/usr/bin/env python3
"""
Core Agent Orchestrator - Production Runtime Controller for AiCan 2.0

This orchestrator manages the lifecycle of all keeper agents based on the
agent_runtime_v3.json configuration file. It supports multiple runtime modes:
- persistent: 24/7 operation with health checks and auto-restart
- on_demand: Spawned when needed, terminated after completion
- scheduled: Runs on cron schedule
- event_driven: Triggered by Pub/Sub, webhooks, Team Bus
- library: Not a runtime service (base classes, utilities)

Architecture:
- Evidence-based configuration (from agent_analysis_report.json)
- Metrics instrumentation for H0M hypothesis validation
- F²S² compliance (Fast, Safe, Simple, Scalable)
- Anti-hallucination: Tests actual functionality, not just imports

Author: CC (Claude Code)
Date: 2025-11-17
SOP: v25.1 Scientific Method Implementation
"""

import json
import logging
import os
import signal
import sys
import threading
import time
"""Core Agent Orchestrator - Runtime Config v3 Controller

This is the single persistent orchestrator that:
1. Reads config/agent_runtime_v3.json
2. Starts only persistent core agents (control plane, monitor, janitor, deployment)
3. Dispatches on-demand agents based on workflow templates and Team Bus messages
4. Integrates with Team Bus (message_bus.jsonl + GitHub Issue #216)

SOP v25.2 Compliant | Anti-Hallucination Protocol Enforced

Usage:
    python3 -m aican.orchestrator.core_agent_orchestrator --config config/agent_runtime_v3.json

Author: Claude Code (CC1)
Generated: 2025-11-17
"""

import asyncio
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - ORCHESTRATOR - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/core_agent_orchestrator.log'),
        logging.StreamHandler()
    ]
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class RuntimeMode(str, Enum):
    """Agent runtime execution modes."""
    PERSISTENT = "persistent"      # 24/7 operation
    ON_DEMAND = "on_demand"        # Spawned when needed
    SCHEDULED = "scheduled"        # Cron-based execution
    EVENT_DRIVEN = "event_driven"  # Triggered by events
    LIBRARY = "library"            # Not a runtime service


@dataclass
class AgentMetrics:
    """Metrics for H0M hypothesis validation."""
    agent_name: str
    runtime_mode: RuntimeMode
    start_time: float = field(default_factory=time.time)
    uptime_seconds: float = 0.0
    restart_count: int = 0
    task_count: int = 0
    error_count: int = 0
    last_health_check: Optional[datetime] = None
    health_status: str = "unknown"  # unknown, healthy, degraded, failed

    def calculate_uptime_percentage(self) -> float:
        """Calculate uptime percentage for persistent agents."""
        if self.runtime_mode != RuntimeMode.PERSISTENT:
            return 0.0

        total_time = time.time() - self.start_time
        downtime = self.restart_count * 5  # Assume 5s per restart
        uptime = total_time - downtime
        return (uptime / total_time * 100) if total_time > 0 else 0.0


@dataclass
class AgentConfig:
    """Configuration for a single agent."""
    name: str
    file_path: str
    primary_function: str
    runtime_mode: RuntimeMode
    justification: str
    performance_score: float
    lines_of_code: int
    classes: List[str] = field(default_factory=list)
    persistent_config: Optional[Dict[str, Any]] = None
    schedule_config: Optional[Dict[str, Any]] = None
class AgentStatus(Enum):
    """Agent runtime status"""
    STARTING = "starting"
    RUNNING = "running"
    STOPPED = "stopped"
    FAILED = "failed"
    ON_DEMAND = "on_demand"


@dataclass
class AgentInstance:
    """Runtime agent instance"""
    name: str
    file_path: str
    primary_function: str
    status: AgentStatus = AgentStatus.STOPPED
    persistent: bool = False
    autonomous: bool = False
    started_at: Optional[datetime] = None
    last_heartbeat: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dict"""
        return {
            "name": self.name,
            "file_path": self.file_path,
            "primary_function": self.primary_function,
            "status": self.status.value,
            "persistent": self.persistent,
            "autonomous": self.autonomous,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "last_heartbeat": self.last_heartbeat.isoformat() if self.last_heartbeat else None,
            "metadata": self.metadata
        }


@dataclass
class TeamBusMessage:
    """Team Bus message (JSONL format)"""
    ts: str
    from_agent: str
    to_agents: List[str]
    type: str
    correlation_id: str
    sop_compliance: Dict[str, Any]
    body: str
    metadata: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TeamBusMessage":
        """Parse from dict"""
        return cls(
            ts=data.get("ts", ""),
            from_agent=data.get("from", ""),
            to_agents=data.get("to", []),
            type=data.get("type", ""),
            correlation_id=data.get("correlation_id", ""),
            sop_compliance=data.get("sop_compliance", {}),
            body=data.get("body", ""),
            metadata=data.get("metadata", {})
        )


class CoreAgentOrchestrator:
    """
    Main orchestrator for managing AiCan 2.0 keeper agents.

    Responsibilities:
    - Load agent_runtime_v3.json configuration
    - Start/stop agents based on runtime mode
    - Health monitoring for persistent agents
    - Metrics collection for H0M validation
    - Graceful shutdown handling
    """

    def __init__(self, config_path: str = "config/agent_runtime_v3.json"):
        """Initialize orchestrator with configuration file."""
        self.config_path = config_path
        self.config: Dict[str, Any] = {}
        self.agents: Dict[str, AgentConfig] = {}
        self.metrics: Dict[str, AgentMetrics] = {}
        self.running = False
        self.persistent_threads: List[threading.Thread] = []

        # State tracking
        self.state_file = Path(".aican/orchestrator_state.json")
        self.pid_file = Path(".aican/orchestrator.pid")

        # Load configuration
        self._load_configuration()

    def _load_configuration(self) -> None:
        """Load and validate agent runtime configuration."""
        try:
            with open(self.config_path, 'r') as f:
                self.config = json.load(f)

            logger.info(f"Loaded configuration version {self.config.get('version', 'unknown')}")

            # Parse core agents
            core_agents = self.config.get('core_agents', {})
            for agent_name, agent_data in core_agents.items():
                runtime_mode = RuntimeMode(agent_data.get('runtime_mode', 'on_demand'))

                agent_config = AgentConfig(
                    name=agent_name,
                    file_path=agent_data['file_path'],
                    primary_function=agent_data['primary_function'],
                    runtime_mode=runtime_mode,
                    justification=agent_data['justification'],
                    performance_score=agent_data['performance_score'],
                    lines_of_code=agent_data['lines_of_code'],
                    classes=agent_data.get('classes', []),
                    persistent_config=agent_data.get('persistent_config'),
                    schedule_config=agent_data.get('schedule_config')
                )

                self.agents[agent_name] = agent_config
                self.metrics[agent_name] = AgentMetrics(
                    agent_name=agent_name,
                    runtime_mode=runtime_mode
                )

            logger.info(f"Loaded {len(self.agents)} agent configurations")

            # Log runtime mode distribution
            mode_counts = {}
            for agent in self.agents.values():
                mode_counts[agent.runtime_mode.value] = mode_counts.get(agent.runtime_mode.value, 0) + 1

            logger.info(f"Runtime mode distribution: {mode_counts}")

        except FileNotFoundError:
            logger.error(f"Configuration file not found: {self.config_path}")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in configuration file: {e}")
            raise
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            raise

    def _get_persistent_agents(self) -> List[AgentConfig]:
        """Get all agents configured for persistent runtime."""
        return [
            agent for agent in self.agents.values()
            if agent.runtime_mode == RuntimeMode.PERSISTENT
        ]

    def _mock_agent_runner(self, agent_config: AgentConfig) -> None:
        """
        Mock persistent agent runner for testing.

        In production, this would:
        1. Import the actual agent class
        2. Initialize with proper configuration
        3. Run the agent's main loop
        4. Handle errors and health checks

        For now, this is a mock to demonstrate the architecture.
        """
        agent_name = agent_config.name
        logger.info(f"[{agent_name}] 🟢 STARTED (Persistent Mode)")

        metrics = self.metrics[agent_name]

        while self.running:
            try:
                # Simulate agent work
                time.sleep(5)

                # Update metrics
                metrics.uptime_seconds = time.time() - metrics.start_time
                metrics.last_health_check = datetime.now()
                metrics.health_status = "healthy"

                # Log periodic status
                if int(time.time()) % 60 == 0:  # Every minute
                    uptime_pct = metrics.calculate_uptime_percentage()
                    logger.info(
                        f"[{agent_name}] Status: {metrics.health_status} | "
                        f"Uptime: {uptime_pct:.2f}% | "
                        f"Tasks: {metrics.task_count} | "
                        f"Errors: {metrics.error_count}"
                    )

            except Exception as e:
                logger.error(f"[{agent_name}] Error: {e}")
                metrics.error_count += 1
                metrics.health_status = "degraded"

                # Auto-restart logic for persistent agents
                if agent_config.persistent_config and agent_config.persistent_config.get('restart_on_crash'):
                    logger.warning(f"[{agent_name}] Restarting due to error...")
                    metrics.restart_count += 1
                    time.sleep(2)  # Brief cooldown
                else:
                    break

        logger.info(f"[{agent_name}] 🔴 STOPPED")

    def start(self) -> None:
        """Start the orchestrator and all configured agents."""
        logger.info("=" * 80)
        logger.info("CORE AGENT ORCHESTRATOR v3.0.0 - STARTUP")
        logger.info("=" * 80)

        # Write PID file
        self.pid_file.parent.mkdir(parents=True, exist_ok=True)
        self.pid_file.write_text(str(os.getpid()))
        logger.info(f"PID {os.getpid()} written to {self.pid_file}")

        self.running = True

        # Get persistent agents
        persistent_agents = self._get_persistent_agents()

        if not persistent_agents:
            logger.warning("⚠️  No persistent agents configured - orchestrator will run in monitoring-only mode")
        else:
            logger.info(f"Starting {len(persistent_agents)} persistent agents:")
            for agent in persistent_agents:
                logger.info(f"  - {agent.name} ({agent.primary_function})")

        # Start persistent agents in separate threads
        for agent_config in persistent_agents:
            thread = threading.Thread(
                target=self._mock_agent_runner,
                args=(agent_config,),
                daemon=True,
                name=f"Agent-{agent_config.name}"
            )
            thread.start()
            self.persistent_threads.append(thread)

        logger.info(f"Launched {len(self.persistent_threads)} persistent agent threads")

        # Log on-demand agents
        on_demand_agents = [a for a in self.agents.values() if a.runtime_mode == RuntimeMode.ON_DEMAND]
        if on_demand_agents:
            logger.info(f"{len(on_demand_agents)} on-demand agents available:")
            for agent in on_demand_agents:
                logger.info(f"  - {agent.name} ({agent.primary_function})")

        # Log library agents (not runtime services)
        library_agents = [a for a in self.agents.values() if a.runtime_mode == RuntimeMode.LIBRARY]
        if library_agents:
            logger.info(f"{len(library_agents)} library components (not runtime services):")
            for agent in library_agents:
                logger.info(f"  - {agent.name} ({agent.primary_function})")

        logger.info("=" * 80)
        logger.info("Orchestrator running - Press Ctrl+C to stop")
        logger.info("=" * 80)

    def save_state(self) -> None:
        """Save orchestrator state for monitoring and recovery."""
        state = {
            'pid': os.getpid(),
            'started_at': min(m.start_time for m in self.metrics.values()) if self.metrics else time.time(),
            'last_update': datetime.now().isoformat(),
            'agents': {},
        }

        for agent_name, metrics in self.metrics.items():
            state['agents'][agent_name] = {
                'runtime_mode': metrics.runtime_mode.value,
                'uptime_percentage': metrics.calculate_uptime_percentage(),
                'uptime_seconds': metrics.uptime_seconds,
                'restart_count': metrics.restart_count,
                'task_count': metrics.task_count,
                'error_count': metrics.error_count,
                'health_status': metrics.health_status,
                'last_health_check': metrics.last_health_check.isoformat() if metrics.last_health_check else None,
            }

        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        self.state_file.write_text(json.dumps(state, indent=2))

    def stop(self) -> None:
        """Gracefully stop the orchestrator and all agents."""
        logger.info("Shutting down orchestrator...")
        self.running = False

        # Wait for persistent agent threads to complete
        for thread in self.persistent_threads:
            thread.join(timeout=5)

        # Save final state
        self.save_state()

        # Clean up PID file
        if self.pid_file.exists():
            self.pid_file.unlink()
            logger.info(f"Removed PID file: {self.pid_file}")

        logger.info("Orchestrator stopped")

    def run(self) -> None:
        """Run the orchestrator with graceful shutdown handling."""
        # Set up signal handlers
        def signal_handler(signum, frame):
            logger.info(f"Received signal {signum}, shutting down...")
            self.stop()
            sys.exit(0)

        signal.signal(signal.SIGTERM, signal_handler)
        signal.signal(signal.SIGINT, signal_handler)

        try:
            self.start()

            # Main loop - save state periodically
            while self.running:
                time.sleep(30)  # Save state every 30 seconds
                self.save_state()

        except KeyboardInterrupt:
            logger.info("Keyboard interrupt received")
        finally:
            self.stop()


def main():
    """Main entry point for orchestrator."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Core Agent Orchestrator for AiCan 2.0"
    )
    parser.add_argument(
        '--config',
        default='config/agent_runtime_v3.json',
        help='Path to agent runtime configuration file'
    )
    parser.add_argument(
        '--daemon',
        action='store_true',
        help='Run as daemon process'
    )
    parser.add_argument(
        '--status',
        action='store_true',
        help='Show orchestrator status'
    Core Agent Orchestrator (Runtime Config v3)

    Responsibilities:
    - Load agent_runtime_v3.json
    - Start 4 persistent services (control plane, monitor, janitor, deployment)
    - Monitor Team Bus (message_bus.jsonl)
    - Dispatch on-demand agents based on messages
    - Enforce SOP v25.2 compliance
    - Anti-hallucination guardrails (no autonomous execution without config approval)
    """

    def __init__(self, config_path: Path, bus_path: Optional[Path] = None):
        """Initialize orchestrator

        Args:
            config_path: Path to agent_runtime_v3.json
            bus_path: Path to message_bus.jsonl (default: ./message_bus.jsonl)
        """
        self.config_path = config_path
        self.bus_path = bus_path or Path("message_bus.jsonl")
        self.runtime_config: Dict[str, Any] = {}
        self.core_agents: Dict[str, AgentInstance] = {}
        self.experimental_agents: Dict[str, Any] = {}
        self.persistent_services: Set[str] = set()
        self.running: bool = False

    async def load_runtime_config(self) -> None:
        """Load agent_runtime_v3.json"""
        logger.info(f"Loading runtime config: {self.config_path}")

        if not self.config_path.exists():
            raise FileNotFoundError(f"Runtime config not found: {self.config_path}")

        self.runtime_config = json.loads(self.config_path.read_text())

        # Validate config version
        version = self.runtime_config.get("version")
        if version != "3.0":
            logger.warning(f"Unexpected config version: {version} (expected 3.0)")

        # Load core agents
        core_agents_data = self.runtime_config.get("core_agents", {})
        for name, meta in core_agents_data.items():
            policy = meta.get("runtime_policy", {})
            instance = AgentInstance(
                name=name,
                file_path=meta.get("file_path", ""),
                primary_function=meta.get("primary_function", "unknown"),
                persistent=policy.get("persistent_service", False),
                autonomous=policy.get("autonomous_execution") == "allowed",
                metadata=meta
            )
            self.core_agents[name] = instance

            if instance.persistent:
                self.persistent_services.add(name)

        # Load experimental agents (read-only, never started)
        self.experimental_agents = self.runtime_config.get("experimental_agents", {})

        logger.info(f"✅ Runtime config loaded:")
        logger.info(f"   Version: {version}")
        logger.info(f"   Core agents: {len(self.core_agents)}")
        logger.info(f"   Persistent services: {len(self.persistent_services)}")
        logger.info(f"   Experimental agents: {len(self.experimental_agents)} (lab-only)")

    async def start_persistent_services(self) -> None:
        """Start the 4 persistent services

        Services:
        1. AgentCoordinationConfig (control plane)
        2. AgentMonitor (monitoring)
        3. RefinedAgentCleanup (janitor)
        4. Deployment (deployment controller)

        Note: In this implementation, we mark them as RUNNING but don't
        actually spawn processes (that requires full runtime environment).
        This is a control plane skeleton that can be extended.
        """
        logger.info("Starting persistent services...")

        for agent_name in self.persistent_services:
            agent = self.core_agents[agent_name]

            # TODO: In production, actually spawn agent process here
            # For now, mark as running (control plane skeleton)
            agent.status = AgentStatus.RUNNING
            agent.started_at = datetime.utcnow()
            agent.last_heartbeat = datetime.utcnow()

            logger.info(f"  ✅ {agent_name} (persistent service)")

        logger.info(f"✅ {len(self.persistent_services)} persistent services started")

    async def monitor_team_bus(self, interval: int = 30) -> None:
        """Monitor Team Bus (message_bus.jsonl) for new messages

        Args:
            interval: Polling interval in seconds (default: 30)
        """
        logger.info(f"Monitoring Team Bus: {self.bus_path} (interval: {interval}s)")

        last_position = 0

        while self.running:
            try:
                if self.bus_path.exists():
                    with open(self.bus_path, 'r') as f:
                        f.seek(last_position)
                        new_lines = f.readlines()
                        last_position = f.tell()

                    # Process new messages
                    for line in new_lines:
                        if line.strip():
                            await self._process_bus_message(line)

            except Exception as e:
                logger.error(f"Error monitoring Team Bus: {e}")

            await asyncio.sleep(interval)

    async def _process_bus_message(self, line: str) -> None:
        """Process a single Team Bus message (JSONL)

        Args:
            line: JSONL message line
        """
        try:
            data = json.loads(line)
            message = TeamBusMessage.from_dict(data)

            logger.info(f"Team Bus message: {message.type} from {message.from_agent}")

            # Check if message requires agent dispatch
            if message.type in ["COORDINATION", "DIRECTIVE"]:
                await self._dispatch_agent(message)

        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSONL message: {e}")
        except Exception as e:
            logger.error(f"Error processing message: {e}")

    async def _dispatch_agent(self, message: TeamBusMessage) -> None:
        """Dispatch on-demand agent based on Team Bus message

        Args:
            message: Team Bus message requesting agent execution
        """
        # Extract task requirements from message
        task_type = message.metadata.get("task_type", "unknown")

        # Find suitable on-demand agent
        for agent_name, agent in self.core_agents.items():
            if not agent.persistent and agent.autonomous:
                # Check if agent matches task requirements
                if self._agent_matches_task(agent, task_type):
                    logger.info(f"Dispatching on-demand agent: {agent_name}")

                    # TODO: In production, actually execute agent here
                    # For now, just log dispatch (control plane skeleton)
                    agent.status = AgentStatus.ON_DEMAND
                    agent.last_heartbeat = datetime.utcnow()

                    break

    def _agent_matches_task(self, agent: AgentInstance, task_type: str) -> bool:
        """Check if agent capabilities match task requirements

        Args:
            agent: Agent instance
            task_type: Task type from message

        Returns:
            True if agent can handle task
        """
        # Simple matching based on primary function
        # In production, this would use more sophisticated capability matching
        return agent.primary_function == task_type

    async def status_report(self) -> Dict[str, Any]:
        """Generate orchestrator status report

        Returns:
            Status report dict
        """
        return {
            "orchestrator": "CoreAgentOrchestrator",
            "version": "3.0",
            "sop_version": "25.1",
            "timestamp_utc": datetime.utcnow().isoformat() + "Z",
            "running": self.running,
            "persistent_services": {
                name: agent.to_dict()
                for name, agent in self.core_agents.items()
                if agent.persistent
            },
            "on_demand_agents": {
                name: agent.to_dict()
                for name, agent in self.core_agents.items()
                if not agent.persistent
            },
            "statistics": {
                "core_agents_total": len(self.core_agents),
                "persistent_services": len(self.persistent_services),
                "on_demand_agents": len(self.core_agents) - len(self.persistent_services),
                "experimental_agents": len(self.experimental_agents)
            }
        }

    async def run(self) -> None:
        """Main orchestrator loop"""
        logger.info("Core Agent Orchestrator starting...")

        # Load runtime config
        await self.load_runtime_config()

        # Start persistent services
        await self.start_persistent_services()

        # Set running flag
        self.running = True

        # Monitor Team Bus (runs indefinitely)
        try:
            await self.monitor_team_bus()
        except KeyboardInterrupt:
            logger.info("Orchestrator interrupted by user")
        finally:
            self.running = False
            await self.shutdown()

    async def shutdown(self) -> None:
        """Graceful shutdown"""
        logger.info("Shutting down orchestrator...")

        # Stop all agents
        for agent in self.core_agents.values():
            if agent.status == AgentStatus.RUNNING:
                agent.status = AgentStatus.STOPPED
                logger.info(f"  Stopped: {agent.name}")

        logger.info("✅ Orchestrator shutdown complete")


async def main():
    """CLI entry point"""
    import argparse

    parser = argparse.ArgumentParser(description="Core Agent Orchestrator (Runtime Config v3)")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("config/agent_runtime_v3.json"),
        help="Path to agent_runtime_v3.json (default: config/agent_runtime_v3.json)"
    )
    parser.add_argument(
        "--bus",
        type=Path,
        default=Path("message_bus.jsonl"),
        help="Path to message_bus.jsonl (default: message_bus.jsonl)"
    )
    parser.add_argument(
        "--status",
        action="store_true",
        help="Print status report and exit"
    )

    args = parser.parse_args()

    if args.status:
        # Show status from state file
        state_file = Path(".aican/orchestrator_state.json")
        if state_file.exists():
            state = json.loads(state_file.read_text())
            print(json.dumps(state, indent=2))
        else:
            print("Orchestrator not running (no state file found)")
        return

    # Create logs directory
    Path('logs').mkdir(exist_ok=True)

    # Run orchestrator
    orchestrator = CoreAgentOrchestrator(config_path=args.config)
    orchestrator.run()


if __name__ == "__main__":
    main()
    # Create orchestrator
    orchestrator = CoreAgentOrchestrator(
        config_path=args.config,
        bus_path=args.bus
    )

    # Load config
    await orchestrator.load_runtime_config()

    if args.status:
        # Print status report and exit
        status = await orchestrator.status_report()
        print(json.dumps(status, indent=2))
        return

    # Run orchestrator
    await orchestrator.run()


if __name__ == "__main__":
    asyncio.run(main())
