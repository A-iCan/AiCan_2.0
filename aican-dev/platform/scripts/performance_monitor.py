#!/usr/bin/env python3
import json
import time
from datetime import datetime

import psutil


def collect_metrics():
    return {
        "timestamp": datetime.now().isoformat(),
        "cpu_percent": psutil.cpu_percent(interval=1),
        "memory_percent": psutil.virtual_memory().percent,
        "disk_io": dict(psutil.disk_io_counters()._asdict())
        if psutil.disk_io_counters()
        else {},
        "network_io": dict(psutil.net_io_counters()._asdict())
        if psutil.net_io_counters()
        else {},
        "load_average": psutil.getloadavg()
        if hasattr(psutil, "getloadavg")
        else [0, 0, 0],
        "active_connections": len(psutil.net_connections()),
        "python_processes": len(
            [p for p in psutil.process_iter() if "python" in p.name().lower()]
        ),
    }


def main():
    print("🔄 Starting continuous performance monitoring...")
    print("Press Ctrl+C to stop")

    try:
        while True:
            metrics = collect_metrics()
            print(f"\n[{metrics['timestamp'][:19]}] System Status:")
            print(f"  CPU: {metrics['cpu_percent']:.1f}%")
            print(f"  Memory: {metrics['memory_percent']:.1f}%")
            print(f"  Load Avg: {metrics['load_average'][0]:.2f}")
            print(f"  Python Processes: {metrics['python_processes']}")
            print(f"  Network Connections: {metrics['active_connections']}")

            # Warning thresholds
            if metrics["cpu_percent"] > 80:
                print("  ⚠️  HIGH CPU USAGE!")
            if metrics["memory_percent"] > 85:
                print("  ⚠️  HIGH MEMORY USAGE!")

            time.sleep(5)

    except KeyboardInterrupt:
        print("\n✅ Monitoring stopped")


if __name__ == "__main__":
    main()
