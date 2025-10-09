#!/usr/bin/env python3
"""System Configuration Validation - CD Endpoint Criteria"""
import sys
import shutil
from pathlib import Path

results = {"passed": [], "failed": [], "warnings": []}

# Test 1: Atomic imports
print("=" * 50)
print("CD ENDPOINT VALIDATION")
print("=" * 50)

try:
    from s23g.tools.safety.atomic_json import atomic_write_json, atomic_read_json
    results["passed"].append("✅ atomic_write_json import")
    results["passed"].append("✅ atomic_read_json import")
except ImportError as e:
    results["failed"].append(f"❌ Atomic imports: {e}")

# Test 2: Disk measurement
try:
    du = shutil.disk_usage("/System/Volumes/Data")
    pct = int(100 * du.used / du.total)
    if 90 <= pct <= 100:
        results["passed"].append(f"✅ Disk measurement: {pct}% (correct Data volume)")
    else:
        results["warnings"].append(f"⚠️  Disk: {pct}% (expected 90-100%)")

    # Check wrong path doesn't show 97%
    du_wrong = shutil.disk_usage("/")
    pct_wrong = int(100 * du_wrong.used / du_wrong.total)
    if pct_wrong < pct:
        results["passed"].append(f"✅ Root volume ignored: {pct_wrong}%")
except Exception as e:
    results["failed"].append(f"❌ Disk measurement: {e}")

# Test 3: Harness V2
v2_path = Path.home() / ".aidsm/state/aican_dsm_h0m_multi_v2_TU_FIXED_V2.py"
v1_path = Path.home() / ".aidsm/state/aican_dsm_h0m_multi_v2_TU_FIXED.py"

if v2_path.exists():
    results["passed"].append(f"✅ Harness V2: {v2_path.stat().st_size} bytes")
else:
    results["failed"].append("❌ Harness V2 missing")

if v1_path.exists():
    results["warnings"].append("⚠️  V1 still present (should disable)")

# Test 4: p1_wrapper.sh
wrapper = Path.home() / "bin/p1_wrapper.sh"
if wrapper.exists():
    content = wrapper.read_text()
    if "AICAN_UNIFIED_MASTER_SOP_V2_0_DRAFT.md" in content:
        results["passed"].append("✅ p1_wrapper.sh: SOP v2.0")
    else:
        results["failed"].append("❌ p1_wrapper.sh: Wrong SOP version")

    if "--max-old-space-size=8192" in content:
        results["passed"].append("✅ p1_wrapper.sh: 8GB Node heap")
    else:
        results["failed"].append("❌ p1_wrapper.sh: Node heap not 8GB")
else:
    results["failed"].append("❌ p1_wrapper.sh missing")

# Test 5: Autonomous agents
import subprocess
ps_out = subprocess.check_output(["ps", "aux"], text=True)
agents = ["agent_monitor", "cc_active_mode"]
for agent in agents:
    if agent in ps_out:
        results["passed"].append(f"✅ {agent} running")
    else:
        results["warnings"].append(f"⚠️  {agent} not found")

# Print results
print("\nPASSED:")
for p in results["passed"]:
    print(f"  {p}")

if results["warnings"]:
    print("\nWARNINGS:")
    for w in results["warnings"]:
        print(f"  {w}")

if results["failed"]:
    print("\nFAILED:")
    for f in results["failed"]:
        print(f"  {f}")
    sys.exit(1)
else:
    print(f"\n{'=' * 50}")
    print(f"VALIDATION: PASS ({len(results['passed'])} checks)")
    print(f"{'=' * 50}")
    sys.exit(0)
