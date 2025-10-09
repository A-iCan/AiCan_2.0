#!/usr/bin/env python3
"""
Relay Metrics Validator - Extract and analyze current relay performance
Used for establishing H₀M baseline before CD→P2 direct execution experiment
"""

import json
from pathlib import Path
from datetime import datetime, timezone
import statistics

ROOT = Path.home() / 'DevAge' / 's23g'
TRUTH_BUS = ROOT / 'truth_bus.jsonl'
OUTCOMES = ROOT / 'outcome_locks'


def parse_truth_bus():
    """Extract outcome lock metrics from truth bus"""
    metrics = []

    if not TRUTH_BUS.exists():
        print(f"❌ Truth bus not found: {TRUTH_BUS}")
        return metrics

    with open(TRUTH_BUS) as f:
        for line in f:
            try:
                event = json.loads(line.strip())
                if event.get('type') == 'outcome_lock' and 'metrics' in event:
                    m = event['metrics']
                    if isinstance(m.get('latency_p95_ms'), (int, float)):
                        metrics.append({
                            'ts': event.get('ts'),
                            'latency_ms': m['latency_p95_ms'],
                            'error_rate': m.get('error_rate_pct', 0),
                            'throughput': m.get('throughput', 0)
                        })
            except (json.JSONDecodeError, KeyError):
                continue

    return metrics


def analyze_metrics(metrics):
    """Statistical analysis of relay performance"""
    if not metrics:
        print("❌ No metrics found")
        return

    latencies = [m['latency_ms'] for m in metrics if m['latency_ms'] is not None]
    error_rates = [m['error_rate'] for m in metrics]
    throughputs = [m['throughput'] for m in metrics if m['throughput'] > 0]

    print("=" * 80)
    print("RELAY PERFORMANCE BASELINE (Current Architecture: CD→CC→Relay→P2)")
    print("=" * 80)
    print(f"Sample Size: {len(metrics)} outcome locks")
    print(f"Time Range: {metrics[0]['ts']} → {metrics[-1]['ts']}")
    print()

    print("📊 LATENCY METRICS")
    print(f"  Mean:   {statistics.mean(latencies):.2f} ms")
    print(f"  Median: {statistics.median(latencies):.2f} ms")
    print(f"  P95:    {sorted(latencies)[int(len(latencies)*0.95)]:.2f} ms")
    print(f"  P99:    {sorted(latencies)[int(len(latencies)*0.99)]:.2f} ms")
    print(f"  Min:    {min(latencies):.2f} ms")
    print(f"  Max:    {max(latencies):.2f} ms")
    print(f"  StdDev: {statistics.stdev(latencies) if len(latencies) > 1 else 0:.2f} ms")
    print()

    print("📊 ERROR RATE")
    print(f"  Total Events: {len(error_rates)}")
    print(f"  Errors: {sum(1 for e in error_rates if e > 0)}")
    print(f"  Error Rate: {statistics.mean(error_rates):.2f}%")
    print()

    print("📊 THROUGHPUT")
    if throughputs:
        print(f"  Mean: {statistics.mean(throughputs):.2f} tasks/sec")
        print(f"  Max:  {max(throughputs):.2f} tasks/sec")
    else:
        print("  No throughput data")
    print()

    print("=" * 80)
    print("H₀M BASELINE SUMMARY")
    print("=" * 80)
    print(f"✅ Control Latency P95: {sorted(latencies)[int(len(latencies)*0.95)]:.2f} ms")
    print(f"✅ Control Error Rate: {statistics.mean(error_rates):.2f}%")
    print(f"✅ Control Throughput: {statistics.mean(throughputs) if throughputs else 0:.2f} tasks/sec")
    print()
    print("TREATMENT TARGET (CD→P2 Direct):")
    p95_baseline = sorted(latencies)[int(len(latencies)*0.95)]
    print(f"  Latency P95: <{p95_baseline * 0.5:.2f} ms (50% reduction)")
    print(f"  Error Rate: 0.0% (no regression)")
    print(f"  Throughput: ≥{(statistics.mean(throughputs) if throughputs else 24) * 3:.2f} tasks/sec (3x increase)")
    print()
    print("PASS CRITERIA:")
    print(f"  ✅ Latency < {p95_baseline * 0.5:.2f} ms")
    print(f"  ✅ Error Rate = 0.0%")
    print(f"  ✅ Throughput ≥ {(statistics.mean(throughputs) if throughputs else 24) * 2:.2f} tasks/sec")
    print("=" * 80)


def check_relay_status():
    """Check current relay health"""
    heartbeat_file = ROOT / 'heartbeats' / 'cc_command_relay_v2.json'

    if not heartbeat_file.exists():
        print("⚠️  No relay heartbeat found")
        return

    with open(heartbeat_file) as f:
        hb = json.load(f)

    print()
    print("🔍 CURRENT RELAY STATUS")
    print(f"  Queue Depth: {hb.get('files_queued', 'unknown')}")
    print(f"  Last Status: {hb.get('last_status', 'unknown')}")
    print(f"  Last Update: {hb.get('ts', 'unknown')}")

    # Check if heartbeat is recent (within 1 minute)
    try:
        ts = datetime.fromisoformat(hb['ts'].replace('+00:00', '+00:00'))
        age = (datetime.now(timezone.utc) - ts).total_seconds()
        if age < 60:
            print(f"  ✅ Relay is alive (heartbeat {age:.0f}s ago)")
        else:
            print(f"  ⚠️  Relay may be stale (heartbeat {age:.0f}s ago)")
    except:
        print("  ⚠️  Cannot verify heartbeat timestamp")


def main():
    print("\n🔬 TAA RESEARCH: Relay Baseline Metrics Validation\n")

    metrics = parse_truth_bus()

    if not metrics:
        print("❌ No outcome lock metrics found in truth bus")
        print(f"   Check: {TRUTH_BUS}")
        return

    analyze_metrics(metrics)
    check_relay_status()

    print("\n📄 Full Analysis: ~/DevAge/s23g/research/TAA_CD_P2_DIRECT_EXECUTION_ANALYSIS.md")
    print("📄 Executive Summary: ~/DevAge/s23g/research/TAA_EXECUTIVE_SUMMARY_CD_P2.md")
    print()


if __name__ == '__main__':
    main()
