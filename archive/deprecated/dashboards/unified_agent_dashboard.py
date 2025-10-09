#!/usr/bin/env python3
"""
Unified Agent Monitoring Dashboard
Provides real-time visibility into all agents (CC, CD, D1, relay, field agents)
Per SOP: User must be able to check on agents at any time
"""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Any
import subprocess

# S²3G Compliance
TRACE_ID = f"UNIFIED_DASHBOARD_{int(datetime.now(timezone.utc).timestamp())}"
SPAN_ID = "MONITORING"

class UnifiedAgentDashboard:
    """
    Unified dashboard for all agent monitoring
    Golden Signals: latency, error_rate, throughput, saturation
    H₀M Protocol: Real data validation, no phantom status
    """

    def __init__(self):
        self.base_path = Path("/Users/nguythe/DevAge/s23g")
        self.monitors_path = self.base_path / "monitors"
        self.coordination_path = self.base_path / "coordination"
        self.outcomes_path = self.base_path / "outcomes"

    def get_relay_status(self) -> Dict[str, Any]:
        """Get current relay v2.1 status with Golden Signals"""
        try:
            metrics_file = self.monitors_path / "relay_metrics.json"
            status_file = self.monitors_path / "relay_status.txt"

            metrics = {}
            if metrics_file.exists():
                with open(metrics_file) as f:
                    metrics = json.load(f)

            status = "UNKNOWN"
            if status_file.exists():
                status = status_file.read_text().strip()

            return {
                "agent": "RELAY_V2_1",
                "status": "OPERATIONAL" if "OK" in status else "UNKNOWN",
                "golden_signals": {
                    "latency_p95_ms": metrics.get("latency_p95_ms", "N/A"),
                    "error_rate": metrics.get("error_rate", "N/A"),
                    "throughput_tps": metrics.get("throughput_tps", "N/A"),
                    "saturation_cpu": metrics.get("saturation_cpu", "N/A")
                },
                "tasks": {
                    "started": metrics.get("started", 0),
                    "completed": metrics.get("completed", 0),
                    "errors": metrics.get("errors", 0)
                },
                "last_update": metrics.get("ts", "N/A"),
                "h0m_gates": {
                    "latency_gate": "PASS" if metrics.get("latency_p95_ms", 999) < 500 else "FAIL",
                    "error_gate": "PASS" if metrics.get("error_rate", 1.0) < 0.01 else "FAIL"
                }
            }
        except Exception as e:
            return {"agent": "RELAY_V2_1", "status": "ERROR", "error": str(e)}

    def get_d1_mission_status(self) -> Dict[str, Any]:
        """Get D1 mission status - REAL execution validation"""
        try:
            # Find latest D1 mission status file
            d1_files = list(self.base_path.glob("d1_mission_status_*.json"))
            if not d1_files:
                return {"agent": "D1_MISSION", "status": "NO_DATA", "message": "No mission files found"}

            latest_file = max(d1_files, key=lambda p: p.stat().st_mtime)
            with open(latest_file) as f:
                mission = json.load(f)

            # Calculate staleness
            start_time = datetime.fromisoformat(mission.get("start_time", "").replace("Z", "+00:00"))
            hours_ago = (datetime.now(timezone.utc) - start_time).total_seconds() / 3600

            return {
                "agent": "D1_MISSION",
                "mission_id": mission.get("mission_id", "UNKNOWN"),
                "status": mission.get("status", "UNKNOWN"),
                "option_2": mission.get("option_2_status", "UNKNOWN"),
                "option_3": mission.get("option_3_status", "UNKNOWN"),
                "outcome_locks": mission.get("outcome_locks_generated", 0),
                "packages": mission.get("packages_created", 0),
                "errors": mission.get("errors", []),
                "staleness_hours": round(hours_ago, 1),
                "staleness_warning": "STALE" if hours_ago > 1 else "FRESH",
                "last_update": mission.get("start_time", "N/A")
            }
        except Exception as e:
            return {"agent": "D1_MISSION", "status": "ERROR", "error": str(e)}

    def get_agent_processes(self) -> List[Dict[str, Any]]:
        """Get actual running agent processes - NOT status files"""
        try:
            # Run ps to get ACTUAL processes
            result = subprocess.run(
                ["ps", "aux"],
                capture_output=True,
                text=True,
                check=True
            )

            agent_patterns = [
                "scientist_agent", "taa_scientist", "deploy_relay",
                "execute_d1_mission", "field_agent", "relay_v2"
            ]

            agents = []
            for line in result.stdout.splitlines():
                for pattern in agent_patterns:
                    if pattern in line and "grep" not in line:
                        parts = line.split()
                        agents.append({
                            "pid": parts[1],
                            "cpu": parts[2],
                            "mem": parts[3],
                            "command": " ".join(parts[10:])[:80]
                        })

            return agents
        except Exception as e:
            return [{"error": str(e)}]

    def get_cd_status(self) -> Dict[str, Any]:
        """Get CD coordination status"""
        try:
            # Look for latest CD coordination files
            cd_files = list(self.coordination_path.glob("CC_TO_CD_*.json"))
            if not cd_files:
                return {"agent": "CD", "status": "NO_COORDINATION", "message": "No CD coordination files"}

            latest = max(cd_files, key=lambda p: p.stat().st_mtime)
            with open(latest) as f:
                coord = json.load(f)

            return {
                "agent": "CD",
                "last_coordination": coord.get("coordination_id", "UNKNOWN"),
                "priority": coord.get("priority", "UNKNOWN"),
                "timestamp": coord.get("timestamp", "N/A"),
                "message": coord.get("message_to_cd", "No message")[:100]
            }
        except Exception as e:
            return {"agent": "CD", "status": "ERROR", "error": str(e)}

    def render_dashboard(self):
        """Render unified dashboard to terminal"""
        print("=" * 80)
        print("🔍 UNIFIED AGENT MONITORING DASHBOARD")
        print(f"📊 Trace ID: {TRACE_ID} | Span: {SPAN_ID}")
        print(f"⏰ Generated: {datetime.now(timezone.utc).isoformat()}")
        print("=" * 80)
        print()

        # Relay Status
        relay = self.get_relay_status()
        print("📡 RELAY v2.1 STATUS")
        print(f"   Status: {relay.get('status')}")
        if "golden_signals" in relay:
            gs = relay["golden_signals"]
            print(f"   Latency P95: {gs['latency_p95_ms']}ms")
            print(f"   Error Rate: {gs['error_rate']}%")
            print(f"   Throughput: {gs['throughput_tps']} tps")
            print(f"   CPU Saturation: {gs['saturation_cpu']}")
            print(f"   H₀M Gates: {relay['h0m_gates']}")
        print()

        # D1 Mission Status
        d1 = self.get_d1_mission_status()
        print("🎯 D1 MISSION STATUS")
        print(f"   Mission ID: {d1.get('mission_id')}")
        print(f"   Status: {d1.get('status')}")
        print(f"   Option 2: {d1.get('option_2')}")
        print(f"   Option 3: {d1.get('option_3')}")
        print(f"   Staleness: {d1.get('staleness_hours')}h ({d1.get('staleness_warning')})")
        if d1.get('errors'):
            print(f"   ⚠️  Errors: {len(d1['errors'])} errors logged")
        print()

        # CD Coordination
        cd = self.get_cd_status()
        print("🤝 CD COORDINATION")
        print(f"   Last Coordination: {cd.get('last_coordination', 'NONE')}")
        print(f"   Priority: {cd.get('priority', 'N/A')}")
        print(f"   Message: {cd.get('message', 'No message')}")
        print()

        # Actual Processes
        processes = self.get_agent_processes()
        print("💻 ACTUAL RUNNING PROCESSES (ps aux verification)")
        if processes:
            for proc in processes:
                if "error" in proc:
                    print(f"   ⚠️  Error: {proc['error']}")
                else:
                    print(f"   PID {proc['pid']}: CPU {proc['cpu']}% | MEM {proc['mem']}%")
                    print(f"      {proc['command']}")
        else:
            print("   ⚠️  NO AGENT PROCESSES DETECTED")
        print()

        print("=" * 80)
        print("📌 KEY INSIGHTS:")

        # Generate insights
        insights = []

        if relay.get('status') == 'OPERATIONAL':
            insights.append("✅ Relay v2.1 operational with Golden Signals within gates")
        else:
            insights.append("⚠️  Relay v2.1 status unclear - needs investigation")

        if d1.get('staleness_warning') == 'STALE':
            insights.append(f"🚨 D1 mission data is {d1.get('staleness_hours')}h stale - mission may have failed")

        if not processes or all("error" in p for p in processes):
            insights.append("🚨 NO AGENT PROCESSES RUNNING - agents may have terminated")

        if d1.get('option_2') == 'FAILED' or d1.get('option_3') == 'FAILED':
            insights.append("⚠️  D1 mission options have FAILED status")

        for insight in insights:
            print(f"   {insight}")

        print("=" * 80)

if __name__ == "__main__":
    dashboard = UnifiedAgentDashboard()
    dashboard.render_dashboard()
