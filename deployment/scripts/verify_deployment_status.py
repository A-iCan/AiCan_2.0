#!/usr/bin/env python3
"""
Verify AiCan deployment status and generate report
"""

import subprocess
import psutil
import json
import requests
from pathlib import Path
from datetime import datetime
import time

def check_process_running(pattern):
    """Check if a process matching pattern is running"""
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            if proc.info['cmdline'] and any(pattern in ' '.join(proc.info['cmdline']) for p in pattern.split('|')):
                return True, proc.info['pid']
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return False, None

def check_port_listening(port):
    """Check if a port is listening"""
    try:
        # Try to connect to the port instead of checking connections
        import socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        result = sock.connect_ex(('localhost', port))
        sock.close()
        return result == 0
    except:
        return False

def test_dashboard_api():
    """Test dashboard API endpoints"""
    try:
        response = requests.get('http://localhost:5555/api/status', timeout=5)
        return response.status_code == 200, response.json() if response.status_code == 200 else None
    except:
        return False, None

def main():
    print("🔍 AiCan Deployment Verification")
    print("=" * 50)
    
    results = {
        "timestamp": datetime.now().isoformat(),
        "components": {},
        "summary": {
            "total": 0,
            "running": 0,
            "issues": []
        }
    }
    
    # Check Tu Agent
    print("\n1. Tu Agent Supervisor:")
    running, pid = check_process_running("tu_agent_supervisor")
    results["components"]["tu_agent"] = {
        "running": running,
        "pid": pid
    }
    results["summary"]["total"] += 1
    if running:
        print(f"   ✅ Running (PID: {pid})")
        results["summary"]["running"] += 1
    else:
        print("   ❌ Not running")
        results["summary"]["issues"].append("Tu Agent not running")
    
    # Check Code Improver
    print("\n2. Autonomous Code Improver:")
    running, pid = check_process_running("deploy_code_improver")
    results["components"]["code_improver"] = {
        "running": running,
        "pid": pid
    }
    results["summary"]["total"] += 1
    if running:
        print(f"   ✅ Running (PID: {pid})")
        results["summary"]["running"] += 1
    else:
        print("   ❌ Not running")
        results["summary"]["issues"].append("Code Improver not running")
    
    # Check Dashboard
    print("\n3. Code Quality Dashboard:")
    running, pid = check_process_running("code_quality_dashboard")
    port_open = check_port_listening(5555)
    api_working, api_data = test_dashboard_api()
    
    results["components"]["dashboard"] = {
        "process_running": running,
        "pid": pid,
        "port_listening": port_open,
        "api_responding": api_working
    }
    results["summary"]["total"] += 1
    
    if running:
        print(f"   ✅ Process running (PID: {pid})")
        if port_open:
            print("   ✅ Port 5555 is listening")
        else:
            print("   ❌ Port 5555 not listening")
            results["summary"]["issues"].append("Dashboard port not listening")
        
        if api_working:
            print("   ✅ API is responding")
            if api_data:
                files_analyzed = api_data.get("statistics", {}).get("files_analyzed", 0)
                print(f"   📊 Files analyzed: {files_analyzed}")
        else:
            print("   ❌ API not responding")
            results["summary"]["issues"].append("Dashboard API not responding")
        
        if running and port_open and api_working:
            results["summary"]["running"] += 1
    else:
        print("   ❌ Not running")
        results["summary"]["issues"].append("Dashboard not running")
    
    # Check System Monitor
    print("\n4. System Monitor:")
    running, pid = check_process_running("system_monitor")
    results["components"]["system_monitor"] = {
        "running": running,
        "pid": pid
    }
    results["summary"]["total"] += 1
    if running:
        print(f"   ✅ Running (PID: {pid})")
        results["summary"]["running"] += 1
    else:
        print("   ❌ Not running")
        results["summary"]["issues"].append("System Monitor not running")
    
    # Check logs
    print("\n5. Log Files:")
    log_dir = Path("/Users/nguythe/AiCan_2.0/logs")
    log_files = {
        "tu-agent": log_dir / "tu-agent" / "supervisor.log",
        "code-improver": log_dir / "code-improver" / "startup.log",
        "dashboard": log_dir / "dashboard" / "startup.log",
        "monitoring": log_dir / "monitoring" / "monitor.log"
    }
    
    for name, path in log_files.items():
        if path.exists():
            size = path.stat().st_size
            print(f"   ✅ {name}: {size} bytes")
            results["components"][f"{name}_log"] = {
                "exists": True,
                "size": size
            }
        else:
            print(f"   ❌ {name}: Not found")
            results["components"][f"{name}_log"] = {
                "exists": False
            }
    
    # Summary
    print("\n" + "=" * 50)
    print("DEPLOYMENT STATUS SUMMARY")
    print("=" * 50)
    print(f"Total components: {results['summary']['total']}")
    print(f"Running: {results['summary']['running']}")
    print(f"Issues: {len(results['summary']['issues'])}")
    
    if results['summary']['issues']:
        print("\nIssues found:")
        for issue in results['summary']['issues']:
            print(f"  - {issue}")
    else:
        print("\n✅ All components are running successfully!")
    
    # Save report
    report_path = Path("/Users/nguythe/AiCan_2.0/deployment/verification_report.json")
    with open(report_path, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"\nDetailed report saved to: {report_path}")
    
    # Return success if all critical components are running
    critical_running = (
        results["components"]["tu_agent"]["running"] and
        results["components"]["code_improver"]["running"] and
        results["components"]["dashboard"]["process_running"]
    )
    
    return critical_running

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)