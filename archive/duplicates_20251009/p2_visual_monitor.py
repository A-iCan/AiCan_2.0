#!/usr/bin/env python3
"""
P2 Visual Monitor - Live display in iTerm window
Designed to run in foreground, visible to user in P2
"""

import os
import time
import json
from pathlib import Path
from datetime import datetime

ROOT = Path.home() / 'DevAge'
COORD = ROOT / 's23g' / 'coordination'
OUTCOMES = ROOT / 's23g' / 'outcome_locks'

def format_timestamp(ts_str):
    """Format ISO timestamp to readable format"""
    try:
        dt = datetime.fromisoformat(ts_str.replace('Z', '+00:00'))
        return dt.strftime('%H:%M:%S')
    except:
        return ts_str[:8] if ts_str else '??:??:??'

def monitor_live():
    """Live monitoring loop with visual output"""
    print("=" * 80)
    print("🚀 P2 VISUAL MONITOR - Live Coordination Display")
    print("=" * 80)
    print(f"Watching: {COORD}")
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    print()

    seen_files = set()
    event_count = 0

    while True:
        # Watch coordination files
        for json_file in COORD.glob('*.json'):
            if json_file in seen_files:
                continue

            # Only show files modified in last 60 seconds
            mtime = json_file.stat().st_mtime
            age_seconds = time.time() - mtime
            if age_seconds > 60:
                continue

            try:
                with open(json_file) as f:
                    data = json.load(f)

                event_count += 1
                ts = format_timestamp(data.get('timestamp', ''))
                from_agent = data.get('from_agent', '?')
                to_agent = data.get('to_agent', '?')
                coord_type = data.get('coordination_type', 'UNKNOWN')
                priority = data.get('priority', 'NORMAL')

                # Color coding by priority
                if priority == 'HIGH':
                    marker = '🔴'
                elif priority == 'CRITICAL':
                    marker = '⚠️'
                else:
                    marker = '🟢'

                print(f"{marker} [{ts}] {from_agent} → {to_agent}")
                print(f"   Type: {coord_type}")
                print(f"   File: {json_file.name}")

                # Show executive summary if exists
                if 'executive_summary' in data:
                    summary = data['executive_summary']
                    if isinstance(summary, dict):
                        for key, val in list(summary.items())[:2]:  # First 2 items
                            print(f"   {key}: {val}")

                print()

                seen_files.add(json_file)

            except Exception as e:
                print(f"⚠️  Error reading {json_file.name}: {e}")

        # Watch outcome locks
        for outcome_file in OUTCOMES.glob('outcome_*.json'):
            if outcome_file in seen_files:
                continue

            mtime = outcome_file.stat().st_mtime
            age_seconds = time.time() - mtime
            if age_seconds > 60:
                continue

            try:
                with open(outcome_file) as f:
                    data = json.load(f)

                event_count += 1
                decision = data.get('svc_decision', 'UNKNOWN')
                exp_id = data.get('experiment_id', outcome_file.stem)

                marker = '✅' if decision == 'PASS' else '❌'

                print(f"{marker} OUTCOME: {exp_id}")
                print(f"   Decision: {decision}")

                if 'metrics' in data:
                    metrics = data['metrics']
                    if 'latency_ms' in metrics:
                        print(f"   Latency: {metrics['latency_ms']}ms")
                    if 'error_rate' in metrics:
                        print(f"   Error Rate: {metrics['error_rate']:.1%}")

                print()

                seen_files.add(outcome_file)

            except Exception as e:
                print(f"⚠️  Error reading {outcome_file.name}: {e}")

        # Status update every 30 seconds
        if event_count > 0 and event_count % 10 == 0:
            print(f"--- Monitoring active: {event_count} events processed ---")
            print()

        time.sleep(2)  # Check every 2 seconds

if __name__ == '__main__':
    try:
        monitor_live()
    except KeyboardInterrupt:
        print("\n⏸️  Monitor stopped by user")
    except Exception as e:
        print(f"\n❌ Monitor error: {e}")
