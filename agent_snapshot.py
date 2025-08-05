#!/usr/bin/env python3
"""
Agent Activity Snapshot - Current State Visualization
"""

import json
import os
from datetime import datetime
from collections import defaultdict

def create_agent_snapshot():
    """Create a snapshot of current agent activities"""
    
    print("🤖 AiCan 2.0 - Agent Activity Snapshot")
    print("=" * 60)
    print(f"📅 Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Collect agent data
    heartbeat_dir = "data/persistence/heartbeats"
    agents = {}
    
    if os.path.exists(heartbeat_dir):
        for filename in os.listdir(heartbeat_dir):
            if filename.endswith('.json'):
                agent_name = filename.replace('.json', '')
                filepath = os.path.join(heartbeat_dir, filename)
                
                try:
                    with open(filepath, 'r') as f:
                        data = json.load(f)
                    
                    timestamp = datetime.fromisoformat(data['timestamp'].replace('Z', ''))
                    agents[agent_name] = {
                        'pid': data.get('pid', 0),
                        'memory_mb': data.get('memory_mb', 0),
                        'status': data.get('status', 'unknown'),
                        'last_seen': timestamp,
                        'time_ago': (datetime.now() - timestamp).total_seconds()
                    }
                except:
                    continue
    
    # Display agent table
    print("🔄 ACTIVE AGENTS")
    print("-" * 60)
    print(f"{'Agent':<20} {'PID':<8} {'Memory':<10} {'Status':<10} {'Last Seen':<12}")
    print("-" * 60)
    
    active_count = 0
    total_memory = 0
    
    for agent_name, data in sorted(agents.items()):
        status_icon = "🟢" if data['time_ago'] < 30 else "🟡" if data['time_ago'] < 60 else "🔴"
        
        if data['time_ago'] < 30:
            active_count += 1
            
        total_memory += data['memory_mb']
        
        time_str = f"{int(data['time_ago'])}s" if data['time_ago'] < 60 else f"{int(data['time_ago']/60)}m"
        
        print(f"{agent_name.replace('_', ' ').title():<20} {data['pid']:<8} {data['memory_mb']:<10.1f} {status_icon} {data['status']:<8} {time_str:<12}")
    
    print("-" * 60)
    print(f"📊 Summary: {active_count} active agents, {total_memory:.1f} MB total memory")
    print()
    
    # System metrics
    try:
        with open("data/persistence/system_health.json", 'r') as f:
            health = json.load(f)
        
        with open("data/production_status.json", 'r') as f:
            production = json.load(f)
        
        print("💻 SYSTEM METRICS")
        print("-" * 30)
        print(f"Memory Usage:    {health['memory_percent']:.1f}%")
        print(f"CPU Usage:       {health['cpu_percent']:.1f}%")
        print(f"Available RAM:   {health['available_memory_gb']:.2f} GB")
        print(f"Health Score:    {production.get('health_score', 0):.1f}")
        print(f"System Status:   {production.get('system_status', 'unknown').upper()}")
        print(f"Uptime:          {production.get('uptime', 0)} seconds")
        print()
        
    except Exception as e:
        print("⚠️  System metrics unavailable")
        print()
    
    # Recent activity
    try:
        with open("data/enhanced_monitor/events.jsonl", 'r') as f:
            lines = f.readlines()
            recent_events = lines[-5:]  # Last 5 events
        
        print("📈 RECENT ACTIVITY")
        print("-" * 40)
        
        for line in recent_events:
            try:
                event = json.loads(line.strip())
                timestamp = event['timestamp']
                event_type = event['event_type']
                response_time = event['data'].get('response_time', 0)
                
                time_obj = datetime.fromisoformat(timestamp.replace(' ', 'T'))
                time_str = time_obj.strftime("%H:%M:%S")
                
                print(f"{time_str} - {event_type} ({response_time:.3f}s)")
            except:
                continue
                
    except Exception:
        print("📈 RECENT ACTIVITY")
        print("-" * 40)
        print("No recent activity data available")
    
    print()
    print("🎯 Real-time Dashboard Available:")
    print("   Run: python3 real_time_agent_dashboard.py")
    print("   Features: Live updates, sparklines, interactive display")

if __name__ == "__main__":
    create_agent_snapshot()