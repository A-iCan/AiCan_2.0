#!/usr/bin/env python3
"""Simple Production Monitoring Dashboard for AiCan 2.0"""

import json
import os
import time
from datetime import datetime
from pathlib import Path

def get_system_status():
    """Get current system status"""
    data_dir = Path("/Users/nguythe/AiCan_2.0/data")
    
    status = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "agents": {},
        "health": {},
        "optimization": {}
    }
    
    # Check production status
    prod_file = data_dir / "production_status.json"
    if prod_file.exists():
        with open(prod_file) as f:
            prod_data = json.load(f)
            status["health"]["score"] = prod_data.get("health_score", 0)
            status["health"]["status"] = prod_data.get("system_status", "unknown")
            status["health"]["uptime_hours"] = prod_data.get("uptime", 0) / 3600
            status["health"]["core_systems"] = prod_data.get("core_systems", {})
    
    # Check Tu Agent
    tu_file = data_dir / "tu_agent/status.json"
    if tu_file.exists():
        with open(tu_file) as f:
            tu_data = json.load(f)
            status["agents"]["tu_agent"] = {
                "status": tu_data.get("status", "unknown"),
                "pid": tu_data.get("pid", "N/A"),
                "last_update": tu_data.get("last_update", "N/A")
            }
    
    # Check Notion Agent
    notion_file = data_dir / "agents/notion_agent_status.json"
    if notion_file.exists():
        with open(notion_file) as f:
            notion_data = json.load(f)
            status["agents"]["notion_agent"] = {
                "status": notion_data.get("status", "unknown"),
                "pid": notion_data.get("pid", "N/A"),
                "capabilities": notion_data.get("capabilities", {})
            }
    
    # Check Notion optimization results
    opt_file = data_dir / "agents/notion_optimization_test_results.json"
    if opt_file.exists():
        with open(opt_file) as f:
            opt_data = json.load(f)
            status["optimization"] = {
                "total_reduction": opt_data.get("total_reduction", 0),
                "test_status": opt_data.get("status", "UNKNOWN"),
                "test_timestamp": opt_data.get("test_timestamp", "N/A")
            }
    
    # Check heartbeats
    heartbeat_dir = data_dir / "persistence/heartbeats"
    if heartbeat_dir.exists():
        active_count = 0
        for hb_file in heartbeat_dir.glob("*.json"):
            try:
                with open(hb_file) as f:
                    hb_data = json.load(f)
                    if hb_data.get("status") == "active":
                        active_count += 1
            except:
                pass
        status["agents"]["active_count"] = active_count
    
    return status

def display_dashboard():
    """Display monitoring dashboard"""
    os.system('clear' if os.name == 'posix' else 'cls')
    
    status = get_system_status()
    
    print("=" * 70)
    print("🎯 AICAN 2.0 PRODUCTION MONITORING DASHBOARD")
    print("=" * 70)
    print(f"📅 {status['timestamp']}")
    
    # Health Status
    health = status.get("health", {})
    score = health.get("score", 0)
    status_text = health.get("status", "unknown").upper()
    uptime = health.get("uptime_hours", 0)
    
    print(f"\n🏥 SYSTEM HEALTH")
    print(f"   Score: {score:.1f}% ({status_text})")
    print(f"   Uptime: {uptime:.1f} hours")
    
    # Core Systems
    print(f"\n💻 CORE SYSTEMS")
    core_systems = health.get("core_systems", {})
    for system, state in core_systems.items():
        print(f"   {system}: {state}")
    
    # Active Agents
    agents = status.get("agents", {})
    active_count = agents.get("active_count", 0)
    print(f"\n🤖 AGENTS ({active_count} active)")
    
    # Tu Agent
    if "tu_agent" in agents:
        tu = agents["tu_agent"]
        print(f"   Tu Agent:")
        print(f"      Status: {tu['status']}")
        print(f"      PID: {tu['pid']}")
    
    # Notion Agent
    if "notion_agent" in agents:
        notion = agents["notion_agent"]
        print(f"   Notion Agent:")
        print(f"      Status: {notion['status']}")
        print(f"      PID: {notion['pid']}")
    
    # Optimization
    opt = status.get("optimization", {})
    if opt:
        print(f"\n📊 NOTION OPTIMIZATION")
        print(f"   Data Reduction: {opt.get('total_reduction', 0):.1f}%")
        print(f"   Test Status: {opt.get('test_status', 'UNKNOWN')}")
        print(f"   Last Test: {opt.get('test_timestamp', 'N/A')}")
    
    # Alerts
    print(f"\n💡 STATUS")
    if score < 50:
        print("   ⚠️  System health degraded - performance issues detected")
    elif score < 80:
        print("   ⚠️  System health warning - monitor closely")
    else:
        print("   ✅ System operating normally")
    
    print("\n" + "=" * 70)
    
    # Save to file
    with open("/Users/nguythe/AiCan_2.0/data/monitoring_dashboard.json", "w") as f:
        json.dump(status, f, indent=2)

if __name__ == "__main__":
    display_dashboard()
    print("\n✅ Dashboard generated successfully!")
    print("📄 Data saved to: data/monitoring_dashboard.json")