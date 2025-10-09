#!/usr/bin/env python3
"""
FAIL FAST: P1 Validation Suite
Tests P1 configuration and generates immediate pass/fail results
NNP Principle: Continuous validation, zero regression tolerance
"""

import json
import os
import sys
import subprocess
from pathlib import Path
from datetime import datetime, timezone

def timestamp_utc():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def test_bash_blocked():
    """Test if Bash tool would be blocked in P1 environment"""
    # Check if hook exists
    hook_path = Path.home() / "DevAge/s23g/hooks/p1_bash_blocker.sh"
    if not hook_path.exists():
        return {"status": "FAIL", "reason": "Hook script missing", "path": str(hook_path)}

    # Check if hook is executable
    if not os.access(hook_path, os.X_OK):
        return {"status": "FAIL", "reason": "Hook not executable", "path": str(hook_path)}

    # Check if .claude.json has hooks configured
    claude_json = Path.home() / ".claude.json"
    if not claude_json.exists():
        return {"status": "FAIL", "reason": ".claude.json missing"}

    try:
        with open(claude_json) as f:
            config = json.load(f)

        if "hooks" not in config:
            return {"status": "FAIL", "reason": "No hooks section in .claude.json", "action": "ADD_HOOKS_CONFIG"}

        if "user-prompt-submit-hook" not in config.get("hooks", {}):
            return {"status": "FAIL", "reason": "user-prompt-submit-hook not configured", "action": "ADD_HOOK_ENTRY"}

        hook_config = config["hooks"]["user-prompt-submit-hook"]
        if not hook_config.get("enabled", False):
            return {"status": "FAIL", "reason": "Hook exists but not enabled", "action": "ENABLE_HOOK"}

        return {"status": "PASS", "reason": "P1 Bash blocking configured correctly"}

    except Exception as e:
        return {"status": "ERROR", "reason": str(e)}

def test_coordination_writable():
    """Test if coordination directory is writable"""
    coord_dir = Path.home() / "DevAge/s23g/coordination"
    try:
        coord_dir.mkdir(parents=True, exist_ok=True)
        test_file = coord_dir / f"_test_{int(datetime.now().timestamp())}.json"
        test_file.write_text('{"test": true}')
        test_file.unlink()
        return {"status": "PASS", "path": str(coord_dir)}
    except Exception as e:
        return {"status": "FAIL", "reason": str(e), "path": str(coord_dir)}

def test_disk_space():
    """Test disk space on Data volume"""
    import shutil
    try:
        usage = shutil.disk_usage("/System/Volumes/Data")
        pct = int(100 * usage.used / usage.total)

        if pct >= 98:
            return {"status": "CRITICAL", "usage_pct": pct, "threshold": 98}
        elif pct >= 95:
            return {"status": "WARNING", "usage_pct": pct, "threshold": 95}
        else:
            return {"status": "PASS", "usage_pct": pct}
    except Exception as e:
        return {"status": "ERROR", "reason": str(e)}

def test_monitoring_agents():
    """Test if monitoring agents are running"""
    try:
        result = subprocess.run(
            ["ps", "aux"],
            capture_output=True,
            text=True,
            timeout=5
        )

        agents = {
            "agent_monitor_30h": "agent_monitor_30h.py" in result.stdout,
            "system_health": "system_health.sh" in result.stdout,
            "dashboard_server": "dashboard_server.py" in result.stdout
        }

        running = sum(agents.values())
        total = len(agents)

        if running == total:
            return {"status": "PASS", "running": running, "total": total, "agents": agents}
        else:
            return {"status": "WARNING", "running": running, "total": total, "agents": agents}

    except Exception as e:
        return {"status": "ERROR", "reason": str(e)}

def test_p1_bootstrap():
    """Test if P1 bootstrap file exists and is valid"""
    bootstrap = Path.home() / "DevAge/s23g/coordination/P1_BOOTSTRAP.json"

    if not bootstrap.exists():
        return {"status": "FAIL", "reason": "P1_BOOTSTRAP.json missing"}

    try:
        with open(bootstrap) as f:
            data = json.load(f)

        required_fields = ["role", "uuid", "tty", "ts"]
        missing = [f for f in required_fields if f not in data]

        if missing:
            return {"status": "FAIL", "reason": f"Missing fields: {missing}"}

        if data.get("role") != "P1":
            return {"status": "FAIL", "reason": f"Wrong role: {data.get('role')}"}

        return {"status": "PASS", "uuid": data.get("uuid")}

    except Exception as e:
        return {"status": "ERROR", "reason": str(e)}

def main():
    print("🚀 FAIL FAST: P1 Validation Suite")
    print("=" * 70)

    tests = {
        "bash_blocked": test_bash_blocked(),
        "coordination_writable": test_coordination_writable(),
        "disk_space": test_disk_space(),
        "monitoring_agents": test_monitoring_agents(),
        "p1_bootstrap": test_p1_bootstrap()
    }

    # Calculate results
    passed = sum(1 for t in tests.values() if t.get("status") == "PASS")
    failed = sum(1 for t in tests.values() if t.get("status") == "FAIL")
    warnings = sum(1 for t in tests.values() if t.get("status") in ["WARNING", "CRITICAL"])
    errors = sum(1 for t in tests.values() if t.get("status") == "ERROR")
    total = len(tests)

    # Print results
    for name, result in tests.items():
        status = result.get("status", "UNKNOWN")
        emoji = {"PASS": "✅", "FAIL": "❌", "WARNING": "⚠️", "CRITICAL": "🚨", "ERROR": "💥"}.get(status, "❓")
        print(f"{emoji} {name}: {status}")
        if result.get("reason"):
            print(f"   Reason: {result['reason']}")
        if result.get("action"):
            print(f"   Action: {result['action']}")

    print("\n" + "=" * 70)
    print(f"📊 Results: {passed}/{total} passed, {failed} failed, {warnings} warnings, {errors} errors")

    # Create outcome lock
    outcome_dir = Path.home() / "DevAge/s23g/outcomes"
    outcome_dir.mkdir(parents=True, exist_ok=True)

    outcome = {
        "experiment_id": f"FAIL_FAST_P1_VALIDATION_{int(datetime.now().timestamp())}",
        "protocol": "FAIL_FAST + NNP",
        "timestamp": timestamp_utc(),
        "tests": tests,
        "summary": {
            "total": total,
            "passed": passed,
            "failed": failed,
            "warnings": warnings,
            "errors": errors,
            "pass_rate": round(passed / total * 100, 1)
        },
        "nnp_compliance": {
            "zero_regression": failed == 0 and errors == 0,
            "continuous_progress": passed > 0,
            "status": "SHIP" if failed == 0 and errors == 0 else "FIX_REQUIRED"
        }
    }

    outcome_file = outcome_dir / f"FAIL_FAST_P1_VALIDATION_{timestamp_utc().replace(':', '')}.json"
    with open(outcome_file, 'w') as f:
        json.dump(outcome, f, indent=2)

    print(f"\n📄 Outcome lock: {outcome_file.name}")

    # Exit code based on NNP compliance
    sys.exit(0 if outcome["nnp_compliance"]["zero_regression"] else 1)

if __name__ == "__main__":
    main()
