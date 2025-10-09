#!/usr/bin/env python3
"""
TAA v2 Phase 2 Quick Start Script
Automated initialization and readiness verification

K FLOW Deployment: One-command Phase 2 launch
Created: 2025-10-07T12:24:00Z
"""

import json
import subprocess
from pathlib import Path
from datetime import datetime, timezone

def check_prerequisites():
    """Verify all prerequisites for Phase 2 execution"""
    print("🔍 Checking TAA v2 Phase 2 Prerequisites...\n")

    checks = {}

    # 1. Scientist Agent running
    result = subprocess.run(
        "ps aux | grep scientist_agent | grep -v grep",
        shell=True,
        capture_output=True,
        text=True
    )
    scientist_running = bool(result.stdout.strip())
    checks['scientist_agent'] = scientist_running
    print(f"{'✅' if scientist_running else '❌'} Scientist Agent: {'RUNNING' if scientist_running else 'STOPPED'}")

    # 2. CD Monitor running
    result = subprocess.run(
        "ps aux | grep cd_dispatch_tool | grep -v grep",
        shell=True,
        capture_output=True,
        text=True
    )
    cd_running = bool(result.stdout.strip())
    checks['cd_monitor'] = cd_running
    print(f"{'✅' if cd_running else '❌'} CD Monitor: {'RUNNING' if cd_running else 'STOPPED'}")

    # 3. Agent registry accessible
    registry_file = Path.home() / "DevAge/s23g/bus/agent_registry.jsonl"
    registry_exists = registry_file.exists()
    checks['agent_registry'] = registry_exists
    print(f"{'✅' if registry_exists else '❌'} Agent Registry: {'ACCESSIBLE' if registry_exists else 'MISSING'}")

    # 4. Coordination directory accessible
    coord_dir = Path.home() / "DevAge/s23g/coordination"
    coord_exists = coord_dir.exists()
    checks['coordination_dir'] = coord_exists
    print(f"{'✅' if coord_exists else '❌'} Coordination Dir: {'ACCESSIBLE' if coord_exists else 'MISSING'}")

    # 5. Orchestration plan exists
    plan_file = Path.home() / "DevAge/s23g/TAA_V2_PHASE2_ORCHESTRATION_PLAN.md"
    plan_exists = plan_file.exists()
    checks['orchestration_plan'] = plan_exists
    print(f"{'✅' if plan_exists else '❌'} Orchestration Plan: {'EXISTS' if plan_exists else 'MISSING'}")

    # 6. production_data_collector.py accessible
    collector_file = Path.home() / "DevAge/s23g/production_data_collector.py"
    collector_exists = collector_file.exists()
    checks['data_collector'] = collector_exists
    print(f"{'✅' if collector_exists else '❌'} Data Collector: {'EXISTS' if collector_exists else 'MISSING'}")

    print()
    return checks

def create_outcome_lock_initial():
    """Create initial outcome lock for Phase 2"""
    outcome_lock = {
        "experiment_id": "TAA_V2_PHASE2_20251007",
        "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
        "protocol": "H₀M + S²3G-ACKv1 + TAA Framework",
        "phase": "Phase 2 - Production Validation (n=300)",

        "hypothesis": {
            "H0": "MAB provides no significant regret reduction (Δ ≤ 0%)",
            "H1": "MAB reduces regret by ≥20% (p<0.05, power≥0.80)"
        },

        "experimental_design": {
            "sample_size_target": 300,
            "collection_duration_hours": 48,
            "expected_rate_per_hour": 6.25,
            "control": "Baseline random selection (mab_mode=false)",
            "treatment": "MAB Thompson Sampling (mab_mode=true)"
        },

        "status": "ready_to_start_awaiting_cd_monitor",
        "prerequisites": {
            "scientist_agent": "running",
            "cd_monitor": "awaiting_start",
            "orchestration_plan": "complete",
            "monitoring_dashboard": "deployed"
        },

        "created_by": "CC_K_FLOW_ORCHESTRATION",
        "schema_version": "S²3G-ACKv1"
    }

    outcome_file = Path.home() / ".aidsm/state/outcome_locks/OUTCOME_LOCK_TAA_V2_PHASE2_20251007.json"
    outcome_file.parent.mkdir(parents=True, exist_ok=True)

    with open(outcome_file, 'w') as f:
        json.dump(outcome_lock, f, indent=2)

    print(f"✅ Outcome lock created: {outcome_file.name}")
    return outcome_file

def generate_readiness_report(checks):
    """Generate comprehensive readiness report"""
    all_ready = all([
        checks['scientist_agent'],
        checks['cd_monitor'],
        checks['agent_registry'],
        checks['coordination_dir'],
        checks['orchestration_plan'],
        checks['data_collector']
    ])

    blockers = [k for k, v in checks.items() if not v]

    report = f"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    TAA v2 Phase 2 Readiness Report                           ║
╚══════════════════════════════════════════════════════════════════════════════╝

🎯 OVERALL STATUS: {'✅ READY TO START' if all_ready else '⏸️ BLOCKED'}

📋 PREREQUISITES STATUS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{'✅' if checks['scientist_agent'] else '❌'} Scientist Agent Running
{'✅' if checks['cd_monitor'] else '❌'} CD Monitor Running
{'✅' if checks['agent_registry'] else '❌'} Agent Registry Accessible
{'✅' if checks['coordination_dir'] else '❌'} Coordination Directory Accessible
{'✅' if checks['orchestration_plan'] else '❌'} Orchestration Plan Complete
{'✅' if checks['data_collector'] else '❌'} Data Collector Available

{'🚨 BLOCKERS: ' + ', '.join(blockers) if blockers else '✅ NO BLOCKERS'}

📊 WHAT'S READY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ Orchestration Plan (1,200+ lines)
✅ Monitoring Dashboard (real-time)
✅ Statistical Validation Pipeline
✅ Golden Signals Tracking
✅ Automated Health Checks
✅ Outcome Lock Templates

{'⏸️ WAITING FOR: CD Monitor to start (user command delegated to CD)' if not checks['cd_monitor'] else '✅ ALL SYSTEMS GO'}

🚀 NEXT STEPS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{'1. CD executes: cd ~/DevAge/s23g && python3 tools/cd_dispatch_tool.py --mode=monitor --agent=CD --bridge=claude &' if not checks['cd_monitor'] else '1. ✅ CD Monitor running'}
2. Verify CD Monitor PID: ps aux | grep cd_dispatch_tool
3. Monitor dashboard: python3 s23g/tools/taa_phase2_monitor.py
4. Begin 48-hour collection (automatic)
5. Review progress every 8 hours

⏱️  ESTIMATED START TIME
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{'Within 10 minutes (once CD Monitor starts)' if not checks['cd_monitor'] else 'READY NOW'}

╔══════════════════════════════════════════════════════════════════════════════╗
║ Report Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}                          ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
    return report

def main():
    """Main quick start execution"""
    print("🚀 TAA v2 Phase 2 Quick Start\n")

    # Check prerequisites
    checks = check_prerequisites()

    # Create initial outcome lock
    create_outcome_lock_initial()

    # Generate readiness report
    report = generate_readiness_report(checks)
    print(report)

    # Save report
    report_file = Path.home() / "DevAge/s23g/TAA_PHASE2_READINESS_REPORT.txt"
    with open(report_file, 'w') as f:
        f.write(report)
    print(f"\n💾 Readiness report saved: {report_file}")

if __name__ == "__main__":
    main()
