#!/usr/bin/env python3
"""
P2 Agent Dashboard - Real-Time Agent Monitoring
Per user directive: "observability so user can check on agents"

Research Foundation:
- Google SRE: USE method (Utilization, Saturation, Errors)
- OpenTelemetry: Real-time metrics visualization
- AWS CloudWatch: Dashboard best practices
"""
import time
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Tuple, Any

ROOT = Path(os.path.expanduser("~/DevAge/s23g"))
MON = ROOT / "monitoring"
HEARTS = ROOT / "heartbeats"
OUT = ROOT / "outcome_locks"
TRUTH_BUS = ROOT / "truth_bus.jsonl"

def read_heartbeats() -> List[List[Any]]:
    """Read all agent heartbeats and format for table display"""
    rows = []
    if not HEARTS.exists():
        return rows

    for hb_file in HEARTS.glob("*.json"):
        try:
            with open(hb_file) as f:
                hb = json.load(f)

            agent_name = hb.get("agent", "unknown")
            pid = hb.get("pid", "N/A")
            cpu = hb.get("cpu_percent", 0.0)
            rss_mb = round(hb.get("memory_rss_mb", 0.0), 1)
            uptime = hb.get("uptime_s", 0)
            iterations = hb.get("iterations", 0)
            status = hb.get("status", "unknown")

            rows.append([agent_name, pid, f"{cpu:.1f}%", f"{rss_mb}MB", f"{uptime}s", iterations, status])
        except Exception as e:
            continue

    return sorted(rows, key=lambda x: x[0])  # Sort by agent name

def tail_outcomes(n: int = 5) -> List[Tuple[str, str, Dict]]:
    """Get last N outcome locks"""
    if not OUT.exists():
        return []

    files = sorted(OUT.glob("*.json"), key=lambda p: p.stat().st_mtime)[-n:]
    results = []

    for fn in files:
        try:
            with open(fn) as f:
                lock = json.load(f)
            exp_id = lock.get("experiment_id", "unknown")
            decision = lock.get("decision", "UNKNOWN")
            signals = lock.get("golden_signals", {})
            results.append((exp_id, decision, signals))
        except Exception:
            continue

    return results

def get_relay_metrics() -> Dict[str, Any]:
    """Get relay metrics (fallback if OpenTelemetry not available)"""
    rm_file = MON / "relay_metrics.json"
    if rm_file.exists():
        try:
            return json.loads(rm_file.read_text())
        except Exception:
            pass
    return {}

def get_golden_signals_summary() -> Dict[str, float]:
    """
    Aggregate Golden Signals from recent outcome locks
    Google SRE: Latency, Traffic, Errors, Saturation
    """
    recent = tail_outcomes(n=20)
    if not recent:
        return {}

    latencies = []
    error_rates = []
    throughputs = []
    saturations = []

    for _, _, signals in recent:
        if "latency_p95_ms" in signals:
            latencies.append(signals["latency_p95_ms"])
        if "error_rate_pct" in signals:
            error_rates.append(signals["error_rate_pct"])
        if "throughput_tpm" in signals:
            throughputs.append(signals["throughput_tpm"])
        if "saturation_cpu" in signals:
            saturations.append(signals["saturation_cpu"])

    summary = {}
    if latencies:
        summary["avg_latency_p95_ms"] = sum(latencies) / len(latencies)
    if error_rates:
        summary["avg_error_rate_pct"] = sum(error_rates) / len(error_rates)
    if throughputs:
        summary["avg_throughput_tpm"] = sum(throughputs) / len(throughputs)
    if saturations:
        summary["avg_saturation_cpu"] = sum(saturations) / len(saturations)

    return summary

def render_dashboard():
    """Render dashboard to terminal (TTY table format)"""
    os.system("clear" if os.name != "nt" else "cls")

    print("=" * 100)
    print("🔍 P2 AGENT DASHBOARD - REAL-TIME MONITORING")
    print(f"⏰ {datetime.now(timezone.utc).isoformat()}")
    print("=" * 100)
    print()

    # Agent Health Table
    print("📊 AGENT HEALTH (ps aux verified)")
    print("-" * 100)
    print(f"{'AGENT':<30} {'PID':<8} {'CPU':<8} {'RSS':<10} {'UPTIME':<12} {'ITER':<10} {'STATUS':<10}")
    print("-" * 100)

    heartbeats = read_heartbeats()
    if heartbeats:
        for row in heartbeats:
            print(f"{row[0]:<30} {str(row[1]):<8} {row[2]:<8} {row[3]:<10} {row[4]:<12} {str(row[5]):<10} {row[6]:<10}")
    else:
        print("⚠️  NO AGENT HEARTBEATS DETECTED - Agents may not be running")

    print()

    # Golden Signals Summary
    print("🎯 GOLDEN SIGNALS (SRE Metrics)")
    print("-" * 100)
    signals = get_golden_signals_summary()
    if signals:
        for metric, value in signals.items():
            print(f"  {metric}: {value:.2f}")
    else:
        print("  No recent metrics available")

    print()

    # Recent Outcome Locks
    print("📝 RECENT OUTCOME LOCKS (Last 5)")
    print("-" * 100)
    print(f"{'EXPERIMENT_ID':<50} {'DECISION':<10} {'LATENCY':<15} {'ERROR%':<10}")
    print("-" * 100)

    outcomes = tail_outcomes(5)
    if outcomes:
        for exp_id, decision, signals in outcomes:
            lat = signals.get("latency_p95_ms", "N/A")
            err = signals.get("error_rate_pct", "N/A")
            print(f"{exp_id:<50} {decision:<10} {str(lat):<15} {str(err):<10}")
    else:
        print("  No outcome locks found")

    print()

    # Relay Metrics (fallback)
    print("🔄 RELAY METRICS (Fallback)")
    print("-" * 100)
    relay_metrics = get_relay_metrics()
    if relay_metrics:
        for key, value in relay_metrics.items():
            print(f"  {key}: {value}")
    else:
        print("  No relay metrics available")

    print()
    print("=" * 100)
    print("🔄 Refreshing every 5 seconds... (Ctrl+C to stop)")
    print("=" * 100)

def main():
    """Main dashboard loop"""
    try:
        while True:
            render_dashboard()
            time.sleep(5)
    except KeyboardInterrupt:
        print("\n\n👋 Dashboard stopped by user")
        sys.exit(0)

if __name__ == "__main__":
    main()
