#!/usr/bin/env python3
"""
Monitor Adaptive Loop Status
Tracks execution progress and triggers CC Async learning phase

Usage:
    python3 scripts/monitor_adaptive_loop.py --check
    python3 scripts/monitor_adaptive_loop.py --trigger-learn
"""

import argparse
import csv
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

LOG_DIR = Path("DevAge/monetization/_generated")
MIN_SAMPLES = 30


def check_execution_status():
    """Check if CU 1 and CU 2 have logged outcomes."""
    print("=" * 70)
    print("ADAPTIVE LOOP MONITOR")
    print("=" * 70)
    print("")
    
    # Find today's log file
    today = datetime.now().strftime("%Y%m%d")
    log_file = LOG_DIR / f"monetization_log_{today}.csv"
    
    if not log_file.exists():
        print("⚠️  No log file found for today")
        print(f"   Expected: {log_file}")
        print("")
        print("📊 Status:")
        print("   CU 1: NOT LOGGED")
        print("   CU 2: NOT LOGGED")
        print("")
        print("🎯 Action: CU 1 & CU 2 need to execute and log outcomes")
        return False
    
    # Read log entries
    with open(log_file, 'r') as f:
        reader = csv.DictReader(f)
        entries = list(reader)
    
    # Check for CU 1 and CU 2 tasks
    cu1_logged = any(e.get('experiment_id') == 'LINKEDIN_DMS' for e in entries)
    cu2_logged = any(e.get('experiment_id') == 'HN_SHOW_MERGEPROOF' for e in entries)
    
    print("📊 Execution Status:")
    print(f"   CU 1 (LINKEDIN_DMS): {'✅ LOGGED' if cu1_logged else '❌ NOT LOGGED'}")
    print(f"   CU 2 (HN_SHOW_MERGEPROOF): {'✅ LOGGED' if cu2_logged else '❌ NOT LOGGED'}")
    print("")
    
    if cu1_logged and cu2_logged:
        print("✅ Both agents have logged outcomes")
        print("")
        print("📈 Sample Counts:")
        for entry in entries:
            exp_id = entry.get('experiment_id', 'unknown')
            contacted = int(entry.get('leads_contacted', 0) or 0)
            responded = int(entry.get('responses_received', 0) or 0)
            calls = int(entry.get('calls_booked', 0) or 0)
            deals = int(entry.get('deals_closed', 0) or 0)
            
            print(f"   {exp_id}:")
            print(f"     Contacted: {contacted}")
            print(f"     Responded: {responded}")
            print(f"     Calls: {calls}")
            print(f"     Deals: {deals}")
            print(f"     n={contacted} {'✅ (n≥30)' if contacted >= MIN_SAMPLES else f'⚠️  (n<30, need {MIN_SAMPLES - contacted} more)'}")
        print("")
        print("🎯 Ready for LEARN phase")
        return True
    else:
        print("⚠️  Waiting for both agents to log outcomes")
        return False


def trigger_learn_phase():
    """Trigger CC Async to run learning phase."""
    print("=" * 70)
    print("TRIGGERING LEARN PHASE (CC Async)")
    print("=" * 70)
    print("")
    
    # Check if ready
    if not check_execution_status():
        print("❌ Cannot trigger LEARN phase - not all outcomes logged")
        return False
    
    print("🚀 Running measurement tracker...")
    import subprocess
    
    result = subprocess.run(
        ["python3", "scripts/measure_monetization_experiments.py"],
        capture_output=True,
        text=True
    )
    
    print(result.stdout)
    if result.stderr:
        print(result.stderr)
    
    print("")
    print("🚀 Generating Day 3 ranking...")
    result2 = subprocess.run(
        ["python3", "scripts/monetization_sprint.py"],
        capture_output=True,
        text=True
    )
    
    print(result2.stdout)
    if result2.stderr:
        print(result2.stderr)
    
    print("")
    print("✅ LEARN phase complete")
    print("   CC Async should post Day 3 ranking to Team Bus (Issue #2149)")
    
    return True


def main():
    parser = argparse.ArgumentParser(description="Monitor adaptive loop status")
    parser.add_argument("--check", action="store_true", help="Check execution status")
    parser.add_argument("--trigger-learn", action="store_true", help="Trigger CC Async learn phase")
    
    args = parser.parse_args()
    
    if args.check:
        check_execution_status()
    elif args.trigger_learn:
        trigger_learn_phase()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()

