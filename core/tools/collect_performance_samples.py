#!/usr/bin/env python3
"""
Performance Sample Collection for TAA Statistical Analysis
Collects Golden Signals + running processes for correlation analysis
"""

import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

def now_iso():
    return datetime.now(timezone.utc).isoformat()

def collect_sample():
    """Collect single performance sample with process context"""
    sample = {
        "timestamp": now_iso(),
        "golden_signals": {},
        "processes": {},
        "network": {}
    }

    # Read current performance heartbeat
    heartbeat_file = Path.home() / "DevAge" / "s23g" / "heartbeats" / "system_performance_agent.json"
    if heartbeat_file.exists():
        with open(heartbeat_file) as f:
            data = json.load(f)
            sample["golden_signals"] = data.get("golden_signals", {})
            sample["resources"] = data.get("metrics", {}).get("resources", {})
            sample["internet"] = data.get("metrics", {}).get("internet", {})

    # Get running processes (top CPU/Memory consumers)
    try:
        ps_output = subprocess.run(
            ["ps", "aux"],
            capture_output=True,
            text=True,
            timeout=5
        ).stdout

        # Parse ps output for top processes
        lines = ps_output.strip().split('\n')[1:]  # Skip header
        processes = []
        for line in lines[:50]:  # Top 50 processes
            parts = line.split()
            if len(parts) >= 11:
                processes.append({
                    "user": parts[0],
                    "pid": parts[1],
                    "cpu": float(parts[2]),
                    "mem": float(parts[3]),
                    "command": ' '.join(parts[10:])[:100]  # Truncate command
                })

        sample["processes"]["top_50"] = processes
        sample["processes"]["count"] = len(lines)

        # Count specific app types
        app_counts = {
            "chrome": len([p for p in processes if "chrome" in p["command"].lower()]),
            "python": len([p for p in processes if "python" in p["command"].lower()]),
            "node": len([p for p in processes if "node" in p["command"].lower()]),
            "claude": len([p for p in processes if "claude" in p["command"].lower()]),
            "docker": len([p for p in processes if "docker" in p["command"].lower()])
        }
        sample["processes"]["app_counts"] = app_counts

    except Exception as e:
        sample["processes"]["error"] = str(e)

    # Get network connection count
    try:
        netstat_output = subprocess.run(
            ["netstat", "-an"],
            capture_output=True,
            text=True,
            timeout=5
        ).stdout

        lines = netstat_output.strip().split('\n')
        sample["network"]["connection_count"] = len(lines)
        sample["network"]["established"] = len([l for l in lines if "ESTABLISHED" in l])

    except Exception as e:
        sample["network"]["error"] = str(e)

    return sample

def main():
    """Collect samples at regular intervals"""
    import sys

    # Configuration
    interval_sec = 30
    duration_min = 30
    max_samples = int(duration_min * 60 / interval_sec)

    # Allow command line override
    if len(sys.argv) > 1:
        max_samples = int(sys.argv[1])
    if len(sys.argv) > 2:
        interval_sec = int(sys.argv[2])

    # Output file
    output_dir = Path.home() / "DevAge" / "s23g" / "outcomes" / "ml_test_evidence"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f"performance_samples_{now_iso().replace(':', '').split('.')[0]}.jsonl"

    print(f"📊 Collecting {max_samples} samples at {interval_sec}s intervals")
    print(f"📁 Output: {output_file}")

    samples_collected = 0

    with open(output_file, 'w') as f:
        while samples_collected < max_samples:
            sample = collect_sample()
            f.write(json.dumps(sample) + '\n')
            f.flush()

            samples_collected += 1
            print(f"✅ Sample {samples_collected}/{max_samples}: "
                  f"Latency={sample['golden_signals'].get('latency_p95_ms', 'N/A')}ms "
                  f"CPU={sample['golden_signals'].get('saturation_cpu', 'N/A')}% "
                  f"Apps={sample['processes'].get('count', 'N/A')}")

            if samples_collected < max_samples:
                time.sleep(interval_sec)

    print(f"\n✅ Collection complete: {samples_collected} samples in {output_file}")

    # Summary statistics
    with open(output_file) as f:
        samples = [json.loads(line) for line in f]

    latencies = [s['golden_signals'].get('latency_p95_ms', 0) for s in samples]
    cpus = [s['golden_signals'].get('saturation_cpu', 0) for s in samples]

    print(f"\n📈 Summary Statistics:")
    print(f"   Latency: min={min(latencies):.2f}ms, max={max(latencies):.2f}ms, "
          f"mean={sum(latencies)/len(latencies):.2f}ms")
    print(f"   CPU: min={min(cpus):.1f}%, max={max(cpus):.1f}%, "
          f"mean={sum(cpus)/len(cpus):.1f}%")

if __name__ == "__main__":
    main()
