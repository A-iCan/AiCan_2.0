#!/usr/bin/env python3
"""
Execute comprehensive project inventory via subprocess
NO Bash execution - Python only per P1 protocol
"""

import subprocess
import sys
from pathlib import Path
from datetime import datetime

script_path = Path("/Users/nguythe/DevAge/s23g/tools/comprehensive_project_inventory.py")

print(f"[{datetime.now().isoformat()}] 🚀 Starting inventory analysis")
print(f"Script: {script_path}")
print(f"Method: subprocess.run (NO Bash)")

try:
    result = subprocess.run(
        [sys.executable, str(script_path)],
        capture_output=True,
        text=True,
        timeout=600  # 10 minute timeout
    )

    print(f"\n{'='*60}")
    print("STDOUT:")
    print(result.stdout)

    if result.stderr:
        print(f"\n{'='*60}")
        print("STDERR:")
        print(result.stderr)

    print(f"\n{'='*60}")
    print(f"Exit code: {result.returncode}")
    print(f"[{datetime.now().isoformat()}] ✅ Inventory analysis complete")

except subprocess.TimeoutExpired:
    print(f"[{datetime.now().isoformat()}] ⚠️  Timeout after 10 minutes")
    sys.exit(1)
except Exception as e:
    print(f"[{datetime.now().isoformat()}] ❌ Error: {e}")
    sys.exit(1)
