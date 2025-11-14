#!/usr/bin/env python3
"""
AiCan System Health Monitor
Monitors all components and sends alerts
"""

import psutil
import json
import logging
from datetime import datetime
from pathlib import Path
import requests
import time

class SystemMonitor:
    def __init__(self):
        """
          init  
        """
        self.base_path = Path(__file__).parent.parent
        self.metrics_file = self.base_path / "data" / "system_metrics.json"
        self.alert_threshold = {
            "cpu_percent": 80,
            "memory_percent": 85,
            "disk_percent": 90
        }
    
    def collect_metrics(self):
        """
        Collect metrics

Returns:
    Result of operation
        """
        metrics = {
            "timestamp": datetime.now().isoformat(),
            "cpu_percent": psutil.cpu_percent(interval=1),
            "memory": psutil.virtual_memory()._asdict(),
            "disk": psutil.disk_usage(str(self.base_path))._asdict(),
            "processes": self.check_processes()
        }
        return metrics
    
    def check_processes(self):
        """
        Check processes

Returns:
    Result of operation
        """
        expected_processes = {
            "code_improver": "deploy_code_improver.py",
            "dashboard": "code_quality_dashboard.py"
        }
        
        running = {}
        for name, pattern in expected_processes.items():
            running[name] = any(
                pattern in proc.info['cmdline'][0] if proc.info['cmdline'] else False
                for proc in psutil.process_iter(['pid', 'name', 'cmdline'])
            )
        return running
    
    def check_alerts(self, metrics):
        """
        Check alerts

Args:
    metrics: Parameter

Returns:
    Result of operation
        """
        alerts = []
        
        if metrics["cpu_percent"] > self.alert_threshold["cpu_percent"]:
            alerts.append(f"High CPU usage: {metrics['cpu_percent']}%")
        
        if metrics["memory"]["percent"] > self.alert_threshold["memory_percent"]:
            alerts.append(f"High memory usage: {metrics['memory']['percent']}%")
        
        if metrics["disk"]["percent"] > self.alert_threshold["disk_percent"]:
            alerts.append(f"High disk usage: {metrics['disk']['percent']}%")
        
        for process, running in metrics["processes"].items():
            if not running:
                alerts.append(f"Process not running: {process}")
        
        return alerts
    
    def run(self):
        """
        Run
        """
        while True:
            try:
                metrics = self.collect_metrics()
                alerts = self.check_alerts(metrics)
                
                # Save metrics
                with open(self.metrics_file, 'w') as f:
                    json.dump(metrics, f, indent=2)
                
                # Log alerts
                if alerts:
                    for alert in alerts:
                        logging.warning(alert)
                
                time.sleep(60)  # Check every minute
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                logging.error(f"Monitor error: {e}")
                time.sleep(60)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    monitor = SystemMonitor()
    monitor.run()
