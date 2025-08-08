#!/usr/bin/env python3
"""
Real-Time Production Monitoring Dashboard
Displays live system metrics, health status, and alerts
"""

import asyncio
import json
import subprocess
from datetime import datetime
from pathlib import Path


class ProductionDashboard:
    """Real-time monitoring dashboard for AiCan production system"""
    
    def __init__(self):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
    
    def get_system_health(self):
        """Get overall system health status"""
        health_file = self.base_path / "health_reports/latest_health_report.json"
        
        if health_file.exists():
            with open(health_file) as f:
                return json.load(f)
        
        return {"health_score": 0, "overall": "Unknown"}
    
    def get_monitor_state(self):
        """Get enhanced monitor state"""
        state_file = self.base_path / "data/enhanced_monitor/current_state.json"
        
        if state_file.exists():
            with open(state_file) as f:
                return json.load(f)
        
        return {"circuit_state": "unknown", "confidence_score": 0}
    
    def display_dashboard(self):
        """Display the monitoring dashboard"""
        subprocess.run(["clear"], check=False)
        
        print("=" * 80)
        print("🚀 AiCan 2.0 Production Monitoring Dashboard")
        print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 80)
        
        # System Health
        health = self.get_system_health()
        health_score = health.get("health_score", 0)
        health_status = "🟢" if health_score > 80 else "🟡" if health_score > 60 else "🔴"
        
        print("\n📊 SYSTEM HEALTH")
        print("-" * 40)
        print(f"{health_status} Health Score: {health_score:.1f}%")
        print(f"📈 Status: {health.get('overall', 'Unknown')}")
        
        # Monitor State
        monitor = self.get_monitor_state()
        circuit_icon = "🟢" if monitor.get("circuit_state") == "closed" else "🔴"
        
        print("\n🔄 MONITORING STATE")
        print("-" * 40)
        print(f"{circuit_icon} Circuit: {monitor.get('circuit_state', 'unknown').upper()}")
        print(f"📊 Confidence: {monitor.get('confidence_score', 0):.3f}")
        
        print("\n" + "=" * 80)
        print("📡 Production Dashboard Active")
        print("=" * 80)


def main():
    """Main dashboard execution"""
    dashboard = ProductionDashboard()
    dashboard.display_dashboard()


if __name__ == "__main__":
    main()