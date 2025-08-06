#!/usr/bin/env python3
import time
import json
import psutil
from datetime import datetime
from pathlib import Path

def run_monitoring_agent():
    """Enhanced system monitoring"""
    data_dir = Path("data/agents/monitoring")
    data_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"📊 Monitoring_Agent Started - System Monitoring")
    
    while True:
        try:
            # Comprehensive system metrics
            metrics = {
                "timestamp": datetime.now().isoformat(),
                "cpu_percent": psutil.cpu_percent(interval=1),
                "memory_percent": psutil.virtual_memory().percent,
                "disk_percent": psutil.disk_usage('/').percent,
                "load_average": list(psutil.getloadavg()) if hasattr(psutil, 'getloadavg') else [0, 0, 0],
                "boot_time": psutil.boot_time(),
                "process_count": len(psutil.pids()),
                "agent": "Monitoring_Agent"
            }
            
            # Save metrics
            timestamp = int(time.time())
            with open(data_dir / f"system_metrics_{timestamp}.json", 'w') as f:
                json.dump(metrics, f, indent=2)
            
            print(f"📊 CPU: {metrics['cpu_percent']:.1f}%, Memory: {metrics['memory_percent']:.1f}%, Processes: {metrics['process_count']}")
            time.sleep(30)  # Monitor every 30 seconds
            
        except Exception as e:
            print(f"❌ Monitoring_Agent error: {e}")
            time.sleep(30)

if __name__ == "__main__":
    run_monitoring_agent()
