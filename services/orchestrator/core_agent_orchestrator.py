"""
Core Agent Orchestrator - Persistence Control Plane

This module implements the single control plane responsible for running the 4 designated
persistent agents (Monitor, Control Plane, Deployment, Cleanup) as defined in agent_runtime_v3.json.

This replaces the brittle PID-based orchestration with a robust, config-driven approach.

Architecture:
- Reads agent_runtime_v3.json for configuration
- Launches only persistent agents in supervised processes/threads
- Provides health monitoring and restart capabilities
- Designed to be managed by systemd/Supervisor in production

Author: GG (Lead Strategist & Researcher)
Date: 2025-11-16
Priority: P1 - Autonomous Platform Implementation
"""

import json
import signal
import sys
import time
from pathlib import Path
from threading import Thread, Event
from typing import Dict, Any, List, Optional

# --- CONFIGURATION CONSTANTS (Derived from GG's Analysis) ---
RUNTIME_CONFIG_PATH = "config/agent_runtime_v3.json"
PERSISTENT_AGENT_NAMES = {
    "WorkflowConfigurationAgent",  # Control Plane
    "AgentMonitor",                # Monitoring Plane
    "RefinedAgentCleanup",         # Janitor / Garbage Collector
    "Deployment",                  # Deployment Controller (TuDeploymentManager)
}

# Global shutdown event
shutdown_event = Event()


class PersistentAgent:
    """
    Represents a long-running, persistent agent instance.

    In production, this would be replaced with actual agent class instantiation
    from the entrypoint specified in the configuration.
    """

    def __init__(self, name: str, metadata: Dict[str, Any]):
        self.name = name
        self.metadata = metadata
        self.is_running = False
        self._health_check_interval = metadata.get('health_check_interval_seconds', 30)

    def run_autonomously(self):
        """
        Simulates the persistent execution loop.

        In production, this would:
        1. Initialize the actual agent class from entrypoint
        2. Connect to message bus
        3. Enter event loop processing messages
        4. Perform health checks
        5. Handle graceful shutdown
        """
        self.is_running = True
        entrypoint = self.metadata.get('entrypoint', 'N/A')
        role = self.metadata.get('role', 'N/A')

        print(f"[{self.name}] 🟢 STARTED (Persistent)")
        print(f"  └─ Role: {role}")
        print(f"  └─ Entrypoint: {entrypoint}")
        print(f"  └─ Function: {self.metadata.get('primary_function', 'N/A')}")

        cycle_count = 0
        while self.is_running and not shutdown_event.is_set():
            # P1 Persistence Logic: Check health, process bus events, sleep.
            cycle_count += 1

            # Simulate health check
            if cycle_count % (self._health_check_interval // 5) == 0:
                self._perform_health_check()

            # In production, this would poll the message bus and enforce policy via AgentCoordinationConfig
            time.sleep(5)

        print(f"[{self.name}] 🔴 STOPPED gracefully.")

    def _perform_health_check(self):
        """Perform periodic health check"""
        # In production: check memory usage, response time, error rate
        print(f"[{self.name}] ❤️  Health check OK")

    def stop(self):
        """Signal the agent to stop gracefully"""
        self.is_running = False


def load_agent_runtime(path: str) -> Dict[str, Dict[str, Any]]:
    """
    Loads and flattens the core agents dictionary from the runtime config.

    Args:
        path: Path to agent_runtime_v3.json

    Returns:
        Dictionary of agent configurations

    Raises:
        FileNotFoundError: If config file doesn't exist
        json.JSONDecodeError: If config file is invalid JSON
    """
    config_path = Path(path)

    if not config_path.exists():
        raise FileNotFoundError(
            f"Runtime configuration not found at {path}. "
            "Please ensure agent_runtime_v3.json is present."
        )

    try:
        with open(config_path, 'r') as f:
            runtime_data = json.load(f)
            core_agents = runtime_data.get('core_agents', {})

            if not core_agents:
                raise ValueError("No core_agents found in runtime configuration")

            return core_agents
    except json.JSONDecodeError as e:
        raise json.JSONDecodeError(
            f"Invalid JSON in runtime configuration: {e.msg}",
            e.doc,
            e.pos
        )


def start_persistent_agents() -> List[Thread]:
    """
    Reads the runtime config and launches only the designated persistent agents.

    Returns:
        List of running agent threads
    """
    agents_to_run = load_agent_runtime(RUNTIME_CONFIG_PATH)
    persistent_threads = []
    persistent_agents = []

    print("=" * 60)
    print("CORE AGENT ORCHESTRATOR V3 STARTUP")
    print("=" * 60)
    print(f"Configuration: {RUNTIME_CONFIG_PATH}")
    print(f"Total Agents in Config: {len(agents_to_run)}")
    print(f"Persistent Agents Target: {len(PERSISTENT_AGENT_NAMES)}")
    print("=" * 60)

    # Filter and launch persistent agents
    for name, metadata in agents_to_run.items():
        persistence = metadata.get('persistence', 'on_demand')

        if name in PERSISTENT_AGENT_NAMES or persistence == 'persistent':
            agent_instance = PersistentAgent(name, metadata)
            persistent_agents.append(agent_instance)

            # Use threading to simulate persistent, parallel operation
            thread = Thread(
                target=agent_instance.run_autonomously,
                name=f"Agent-{name}",
                daemon=False  # Not daemon so we can wait for graceful shutdown
            )
            thread.start()
            persistent_threads.append(thread)

            print(f"  [+] Launched: {name}")
        else:
            # Agents not marked persistent (e.g., ResearchAgent) are omitted from the continuous loop.
            print(f"  [-] Skipped: {name} (On-demand execution only)")

    print("=" * 60)
    print(f"✅ Launched {len(persistent_threads)} Persistent Agent Threads")
    print("=" * 60)

    # Store agent instances globally for shutdown handling
    globals()['_persistent_agents'] = persistent_agents

    return persistent_threads


def signal_handler(signum, frame):
    """
    Handle shutdown signals gracefully.

    Args:
        signum: Signal number
        frame: Current stack frame
    """
    signal_name = signal.Signals(signum).name
    print(f"\n\n🛑 Received {signal_name} signal. Initiating graceful shutdown...")

    # Signal all agents to stop
    shutdown_event.set()

    # Stop all agent instances
    persistent_agents = globals().get('_persistent_agents', [])
    for agent in persistent_agents:
        agent.stop()


def main():
    """
    Main entry point for the Core Agent Orchestrator.

    This function:
    1. Loads the runtime configuration
    2. Launches persistent agents
    3. Monitors their health
    4. Handles graceful shutdown
    """
    # Register signal handlers for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)   # Ctrl+C
    signal.signal(signal.SIGTERM, signal_handler)  # systemd stop

    try:
        # Start persistent agents
        persistent_threads = start_persistent_agents()

        if not persistent_threads:
            print("❌ ERROR: No persistent agents were started!")
            sys.exit(1)

        print("\n📊 Orchestrator Status: RUNNING")
        print("   Press Ctrl+C to stop")
        print("\n" + "=" * 60 + "\n")

        # Keep the main process alive to monitor persistent threads
        while not shutdown_event.is_set():
            time.sleep(1)

            # Check if any thread has died unexpectedly
            for thread in persistent_threads:
                if not thread.is_alive():
                    print(f"⚠️  WARNING: Thread {thread.name} has stopped unexpectedly!")
                    # In production: restart the agent or alert monitoring

        # Wait for all threads to complete gracefully
        print("\n⏳ Waiting for agents to shutdown gracefully...")
        for thread in persistent_threads:
            thread.join(timeout=30)

        print("✅ All agents stopped successfully")

    except FileNotFoundError as e:
        print(f"❌ ERROR: {e}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"❌ ERROR: Invalid configuration: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ FATAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
