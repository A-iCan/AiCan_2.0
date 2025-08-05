#!/usr/bin/env python3
import time
import json
import psutil
from datetime import datetime
from pathlib import Path

def run_monitoring():
    """
    Run monitoring
    """
    data_dir = Path("data/agents/monitoring")
    data_dir.mkdir(parents=True, exist_ok=True)
    
    print("🔍 Monitoring Agent Started")
    
    while True:
        metrics = {
            "timestamp": datetime.now().isoformat(),
            "cpu_percent": psutil.cpu_percent(interval=1),
            "memory_percent": psutil.virtual_memory().percent,
            "disk_percent": psutil.disk_usage('/').percent,
            "agent": "monitoring"
        }
        
        # Save metrics
        with open(data_dir / f"metrics_{int(time.time())}.json", 'w') as f:
            json.dump(metrics, f, indent=2)
        
        print(f"📊 CPU: {metrics['cpu_percent']:.1f}%, Memory: {metrics['memory_percent']:.1f}%")
        time.sleep(60)  # Check every minute

if __name__ == "__main__":
    run_monitoring()
