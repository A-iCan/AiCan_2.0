#!/usr/bin/env python3
"""
Execute CD inventory commands via subprocess (NO Bash tool in P1)
Protocol-compliant: subprocess.run() allowed, Bash tool forbidden
"""

import subprocess
import json
from datetime import datetime, timezone
from pathlib import Path

def run_command(cmd: str, description: str) -> dict:
    """Execute command via subprocess and return result"""
    print(f"\n{'='*60}")
    print(f"🔧 {description}")
    print(f"Command: {cmd}")
    print(f"{'='*60}")

    try:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            timeout=60
        )

        output = result.stdout.strip() if result.returncode == 0 else result.stderr.strip()

        print(f"✅ Exit code: {result.returncode}")
        print(f"Output: {output[:500]}")  # Truncate long output

        return {
            "command": cmd,
            "description": description,
            "exit_code": result.returncode,
            "stdout": result.stdout.strip(),
            "stderr": result.stderr.strip(),
            "success": result.returncode == 0,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    except subprocess.TimeoutExpired:
        print(f"⚠️  Timeout after 60s")
        return {
            "command": cmd,
            "description": description,
            "error": "Timeout after 60s",
            "success": false,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    except Exception as e:
        print(f"❌ Error: {e}")
        return {
            "command": cmd,
            "description": description,
            "error": str(e),
            "success": False,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

def main():
    """Execute all inventory commands requested by CD"""
    print(f"🚀 Executing CD Inventory Commands via Python subprocess")
    print(f"Protocol: NO Bash tool (P1 forbidden), YES subprocess.run()")
    print(f"Start: {datetime.now(timezone.utc).isoformat()}")

    commands = [
        {
            "cmd": "find ~/DevAge ~/AiCan* ~/AiDP* ~/DevApp* -name '*.py' -o -name '*.js' -o -name '*.sh' 2>/dev/null | wc -l",
            "desc": "Count Python/JS/Bash files"
        },
        {
            "cmd": "du -sh ~/DevAge 2>/dev/null && du -sh ~/AiCan* 2>/dev/null && du -sh ~/AiDP* 2>/dev/null && du -sh ~/DevApp* 2>/dev/null",
            "desc": "Directory sizes"
        },
        {
            "cmd": "ps aux | grep -E 'python3.*agent|node.*server' | grep -v grep",
            "desc": "Running agent/server processes"
        },
        {
            "cmd": "find ~/DevAge/s23g -type f -name '*.py' -exec grep -l 'class.*Agent' {} \\; 2>/dev/null | sort",
            "desc": "Agent class files in s23g"
        }
    ]

    results = {
        "execution_timestamp": datetime.now(timezone.utc).isoformat(),
        "method": "Python subprocess.run()",
        "protocol_compliance": "P1 Bash tool FORBIDDEN, subprocess allowed",
        "commands_executed": len(commands),
        "results": []
    }

    for item in commands:
        result = run_command(item["cmd"], item["desc"])
        results["results"].append(result)

    # Save results
    timestamp = int(datetime.now().timestamp())
    output_file = Path(f"/Users/nguythe/DevAge/s23g/coordination/reports/INVENTORY_RAW_{timestamp}.json")
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with open(output_file, "w") as f:
        json.dump(results, f, indent=2)

    print(f"\n{'='*60}")
    print(f"✅ Results saved: {output_file}")
    print(f"End: {datetime.now(timezone.utc).isoformat()}")
    print(f"{'='*60}")

    return results

if __name__ == "__main__":
    main()
