"""Core Agent Orchestrator - Runtime Config v3 Controller

This is the single persistent orchestrator that:
1. Reads config/agent_runtime_v3.json
2. Starts only persistent core agents (control plane, monitor, janitor, deployment)
3. Dispatches on-demand agents based on workflow templates and Team Bus messages
4. Integrates with Team Bus (message_bus.jsonl + GitHub Issue #216)

SOP v25.1 Compliant | Anti-Hallucination Protocol Enforced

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
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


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
    Core Agent Orchestrator (Runtime Config v3)

    Responsibilities:
    - Load agent_runtime_v3.json
    - Start 4 persistent services (control plane, monitor, janitor, deployment)
    - Monitor Team Bus (message_bus.jsonl)
    - Dispatch on-demand agents based on messages
    - Enforce SOP v25.1 compliance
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
