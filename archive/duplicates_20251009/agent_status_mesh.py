#!/usr/bin/env python3
"""
Agent Status Mesh - Centralized Monitoring Dashboard
Reads heartbeat/status JSON from all agents, provides unified view

Protocol: H₀M with Golden Signals
SOP: Agent Coordination with Heartbeat Pattern
Design: CD monitors, does not execute
"""

import os
import json
import time
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional

# Configuration
ROOT = Path.home() / 'DevAge'
OUTCOME_LOCKS = ROOT / 's23g' / 'outcome_locks'
COORDINATION = ROOT / 's23g' / 'coordination'
MONITORING = ROOT / 's23g' / 'monitoring'

# Heartbeat files to monitor
HEARTBEAT_FILES = {
    'audit': OUTCOME_LOCKS / 'AUDIT_HEARTBEAT.json',
    'email_agent': MONITORING / 'email_agent_heartbeat.json',
    'fb_agent': MONITORING / 'fb_agent_heartbeat.json',
    'scientist_agent': MONITORING / 'scientist_agent_heartbeat.json',
    'taa_scientist': MONITORING / 'taa_scientist_heartbeat.json',
}

# Agent registry
AGENT_REGISTRY = ROOT / 's23g' / 'bus' / 'agent_registry.jsonl'


class AgentStatusMesh:
    """Centralized agent monitoring mesh"""

    def __init__(self):
        self.last_update = datetime.now(timezone.utc)

    def read_heartbeat(self, heartbeat_path: Path) -> Optional[Dict[str, Any]]:
        """Read heartbeat JSON from file"""
        if not heartbeat_path.exists():
            return None

        try:
            with open(heartbeat_path) as f:
                data = json.load(f)
            return data
        except Exception as e:
            return {"error": str(e)}

    def read_agent_registry(self) -> List[Dict[str, Any]]:
        """Read agent registry JSONL"""
        if not AGENT_REGISTRY.exists():
            return []

        agents = []
        try:
            with open(AGENT_REGISTRY) as f:
                for line in f:
                    if line.strip():
                        agents.append(json.loads(line))
        except Exception:
            pass

        return agents

    def check_process_alive(self, pid: int) -> bool:
        """Check if process is running"""
        try:
            os.kill(pid, 0)
            return True
        except (OSError, TypeError):
            return False

    def aggregate_status(self) -> Dict[str, Any]:
        """Aggregate status from all monitoring sources"""

        # Read heartbeats
        heartbeats = {}
        for agent_name, heartbeat_path in HEARTBEAT_FILES.items():
            hb = self.read_heartbeat(heartbeat_path)
            if hb:
                heartbeats[agent_name] = hb

        # Read agent registry
        registry_agents = self.read_agent_registry()

        # Check process health
        agent_health = {}
        for agent in registry_agents:
            pid = agent.get('pid')
            agent_id = agent.get('agent_id', 'unknown')

            if pid:
                alive = self.check_process_alive(pid)
                agent_health[agent_id] = {
                    'pid': pid,
                    'alive': alive,
                    'registered_at': agent.get('registered_at'),
                    'status': 'RUNNING' if alive else 'DEAD'
                }

        # Aggregate
        status = {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'summary': {
                'total_agents': len(registry_agents),
                'running_agents': sum(1 for h in agent_health.values() if h['alive']),
                'dead_agents': sum(1 for h in agent_health.values() if not h['alive']),
                'heartbeats_detected': len(heartbeats)
            },
            'heartbeats': heartbeats,
            'agent_health': agent_health,
            'registry_agents': registry_agents[-10:]  # Last 10 registrations
        }

        return status

    def display_status(self, status: Dict[str, Any]):
        """Display status in human-readable format"""
        summary = status['summary']

        print(f"\n{'='*80}")
        print(f"🔍 AGENT STATUS MESH")
        print(f"{'='*80}")
        print(f"Timestamp: {status['timestamp']}")
        print(f"\n📊 Summary:")
        print(f"  Total Agents: {summary['total_agents']}")
        print(f"  Running: {summary['running_agents']} ✅")
        print(f"  Dead: {summary['dead_agents']} ❌")
        print(f"  Heartbeats Active: {summary['heartbeats_detected']}")

        # Display heartbeats
        if status['heartbeats']:
            print(f"\n💓 Heartbeats:")
            for agent_name, hb in status['heartbeats'].items():
                if isinstance(hb, dict):
                    hb_status = hb.get('status', 'UNKNOWN')
                    hb_progress = hb.get('progress', 'N/A')
                    print(f"  {agent_name}: {hb_status} (progress: {hb_progress})")
                else:
                    print(f"  {agent_name}: {hb}")

        # Display agent health
        if status['agent_health']:
            print(f"\n🏥 Agent Health:")
            for agent_id, health in status['agent_health'].items():
                status_emoji = "✅" if health['alive'] else "❌"
                print(f"  {agent_id} (PID {health['pid']}): {health['status']} {status_emoji}")

        print(f"{'='*80}")

    def monitor_loop(self, interval: int = 5, iterations: int = None):
        """
        Continuous monitoring loop

        Args:
            interval: Seconds between checks
            iterations: Number of iterations (None for infinite)
        """
        iteration = 0
        while iterations is None or iteration < iterations:
            status = self.aggregate_status()
            self.display_status(status)

            if iterations is not None:
                iteration += 1
                if iteration < iterations:
                    time.sleep(interval)
            else:
                time.sleep(interval)

    def write_status_snapshot(self, output_path: Path = None):
        """Write status snapshot to JSON file"""
        if output_path is None:
            output_path = OUTCOME_LOCKS / f"AGENT_STATUS_SNAPSHOT_{int(time.time())}.json"

        status = self.aggregate_status()

        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w') as f:
            json.dump(status, f, indent=2)

        print(f"\n📝 Status snapshot written to: {output_path}")


def main():
    """Main entry point"""
    import sys

    mesh = AgentStatusMesh()

    # Command line arguments
    if len(sys.argv) > 1:
        if sys.argv[1] == "snapshot":
            # Write snapshot and exit
            mesh.write_status_snapshot()
        elif sys.argv[1] == "monitor":
            # Continuous monitoring
            interval = int(sys.argv[2]) if len(sys.argv) > 2 else 5
            mesh.monitor_loop(interval=interval)
        else:
            print("Usage: agent_status_mesh.py [snapshot|monitor [interval]]")
            sys.exit(1)
    else:
        # Single status check
        status = mesh.aggregate_status()
        mesh.display_status(status)


if __name__ == '__main__':
    main()
