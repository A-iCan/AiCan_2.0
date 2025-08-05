#!/usr/bin/env python3
"""
Tu Enhanced Orchestrator - Production Monitoring Script
"""

import json
import time
import psutil
from datetime import datetime
from pathlib import Path

def collect_metrics():
    """Collect system metrics"""
    return {
        "timestamp": datetime.now().isoformat(),
        "cpu_percent": psutil.cpu_percent(interval=1),
        "memory": {
            "percent": psutil.virtual_memory().percent,
            "available_gb": psutil.virtual_memory().available / (1024**3)
        },
        "disk": {
            "percent": psutil.disk_usage('/').percent,
            "free_gb": psutil.disk_usage('/').free / (1024**3)
        },
        "processes": len(psutil.pids())
    }

def main():
    """Main monitoring loop"""
    metrics_file = Path("/Users/nguythe/AiCan_2.0/deployment/enhanced/metrics.json")
    
    while True:
        try:
            metrics = collect_metrics()
            with open(metrics_file, 'w') as f:
                json.dump(metrics, f, indent=2)
            time.sleep(60)  # Collect every minute
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Monitoring error: {e}")
            time.sleep(60)

if __name__ == "__main__":
    main()
