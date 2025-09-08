#!/usr/bin/env python3
"""
Quick start script for autonomous agents
Provides a simple Python interface to start agents locally
"""

import asyncio
import json
import logging
import sys
from pathlib import Path
from typing import List, Optional

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from aican.deployment.autonomous_agent_system import AutonomousAgentManager


async def main():
    """Main entry point for starting agents"""
    import argparse

    parser = argparse.ArgumentParser(description="Start AiCan Autonomous Agents")
    parser.add_argument(
        "--agents",
        nargs="+",
        help="Specific agents to start",
        choices=[
            "research",
            "code",
            "data",
            "testing",
            "deployment",
            "monitoring",
            "code_generation",
            "code_analysis",
            "test_generation",
            "documentation",
            "vscode_remote",
            "remote_security",
            "ai_integration",
            "remote_monitoring",
        ],
    )
    parser.add_argument("--config", help="Path to configuration file")
    parser.add_argument(
        "--redis-url", default="redis://localhost:6379", help="Redis URL"
    )
    parser.add_argument(
        "--port-start", type=int, default=8001, help="Starting port number"
    )
    parser.add_argument(
        "--no-monitoring", action="store_true", help="Disable monitoring"
    )
    parser.add_argument(
        "--log-level", default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR"]
    )

    args = parser.parse_args()

    # Configure logging
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    # Create default config if not provided
    if not args.config:
        default_agents = args.agents or [
            "research",
            "code",
            "data",
            "testing",
            "deployment",
            "monitoring",
        ]

        config = {}
        for i, agent_type in enumerate(default_agents):
            config[agent_type] = {
                "port": args.port_start + i,
                "enabled": True,
                "max_concurrent_tasks": (
                    5 if agent_type not in ["research", "testing"] else 10
                ),
                "auto_restart": True,
                "health_check_interval": 30,
                "resource_limits": {"max_memory_mb": 512, "max_cpu_percent": 50},
            }

        # Write temporary config
        config_path = "/tmp/aican_agents_config.json"
        with open(config_path, "w") as f:
            json.dump(config, f, indent=2)

        print(f"Generated config: {config_path}")
        args.config = config_path

    # Create and start agent manager
    manager = AutonomousAgentManager(args.config)

    try:
        await manager.initialize()
        print(f"Starting {len(manager.agents)} autonomous agents...")

        # Print agent info
        for agent_type, agent in manager.agents.items():
            print(f"  - {agent_type}: http://localhost:{agent.config.port}")

        await manager.start_all()

    except KeyboardInterrupt:
        print("\nShutting down agents...")
        await manager.stop_all()
    except Exception as e:
        print(f"Error: {e}")
        await manager.stop_all()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
