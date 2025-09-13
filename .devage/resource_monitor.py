
import psutil
import json
import time
from datetime import datetime

def monitor_resources():
    """Continuous resource monitoring"""
    while True:
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            status = {
                "timestamp": datetime.now().isoformat(),
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "disk_percent": disk.percent,
                "status": "optimal" if all([
                    cpu_percent < 80,
                    memory.percent < 85,
                    disk.percent < 90
                ]) else "warning"
            }
            
            with open('.devage/resource_status.json', 'w') as f:
                json.dump(status, f, indent=2)
                
        except Exception as e:
            print(f"Resource monitoring error: {e}")
            
        time.sleep(30)

if __name__ == "__main__":
    monitor_resources()
