#!/usr/bin/env python3
"""
Unified Supervision System - Enterprise Grade
Integrates continuous verification with Terminal 5 DevAge services
Following Google SRE Golden Signals and AWS Well-Architected patterns
"""

import subprocess
import json
import time
import sys
import os
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass
from enum import Enum

class ServiceStatus(Enum):
    RUNNING = "running"
    STOPPED = "stopped"
    FAILED = "failed"
    STARTING = "starting"

@dataclass
class Service:
    name: str
    process_pattern: str
    port: Optional[int] = None
    health_endpoint: Optional[str] = None
    expected_instances: int = 1
    
class UnifiedSupervisor:
    """Enterprise supervision system with Golden Signal monitoring"""
    
    def __init__(self):
        self.root_path = Path("/Users/nguythe/AiCan_2.0")
        self.services = {
            "continuous_verification": Service(
                name="continuous_verification",
                process_pattern="continuous_verification_agent.py",
                expected_instances=1
            ),
            "agent_persistence": Service(
                name="agent_persistence", 
                process_pattern="agent_persistence_system.py",
                expected_instances=1
            ),
            "devage_bridge": Service(
                name="devage_bridge",
                process_pattern="devage-s2-bridge-simple.js",
                port=9010,
                expected_instances=1
            ),
            "synergy_dashboard": Service(
                name="synergy_dashboard",
                process_pattern="synergy-hub",
                port=9004,
                expected_instances=1
            )
        }
        
    def get_service_status(self, service: Service) -> Dict:
        """Get comprehensive service status with Golden Signals"""
        try:
            # Get process count
            result = subprocess.run(
                ["pgrep", "-f", service.process_pattern],
                capture_output=True, text=True
            )
            running_count = len(result.stdout.strip().split('\n')) if result.stdout.strip() else 0
            
            status = {
                "name": service.name,
                "status": ServiceStatus.RUNNING.value if running_count > 0 else ServiceStatus.STOPPED.value,
                "running_instances": running_count,
                "expected_instances": service.expected_instances,
                "health_ok": True,
                "latency_ms": None,
                "error_rate": 0.0
            }
            
            # Check port if applicable
            if service.port:
                port_check = subprocess.run(
                    ["lsof", "-ti", f":{service.port}"],
                    capture_output=True, text=True
                )
                status["port_listening"] = bool(port_check.stdout.strip())
                
                # Check latency for HTTP services
                if status["port_listening"]:
                    try:
                        latency_result = subprocess.run([
                            "curl", "-o", "/dev/null", "-sf", "-w", "%{time_total}",
                            "--max-time", "3", f"http://localhost:{service.port}/health"
                        ], capture_output=True, text=True, timeout=5)
                        
                        if latency_result.returncode == 0:
                            status["latency_ms"] = float(latency_result.stdout) * 1000
                        else:
                            status["health_ok"] = False
                    except Exception:
                        status["health_ok"] = False
            
            return status
            
        except Exception as e:
            return {
                "name": service.name,
                "status": ServiceStatus.FAILED.value,
                "error": str(e),
                "running_instances": 0,
                "expected_instances": service.expected_instances,
                "health_ok": False
            }
    
    def get_all_services_status(self) -> Dict:
        """Get status of all supervised services"""
        status_report = {
            "timestamp": time.time(),
            "services": {},
            "summary": {
                "total_services": len(self.services),
                "running_services": 0,
                "failed_services": 0,
                "healthy_services": 0
            }
        }
        
        for service_name, service in self.services.items():
            service_status = self.get_service_status(service)
            status_report["services"][service_name] = service_status
            
            if service_status["status"] == ServiceStatus.RUNNING.value:
                status_report["summary"]["running_services"] += 1
                if service_status["health_ok"]:
                    status_report["summary"]["healthy_services"] += 1
            else:
                status_report["summary"]["failed_services"] += 1
        
        return status_report
    
    def start_service(self, service_name: str) -> bool:
        """Start a specific service"""
        if service_name not in self.services:
            print(f"❌ Unknown service: {service_name}")
            return False
            
        service = self.services[service_name]
        
        # Check if already running
        current_status = self.get_service_status(service)
        if current_status["status"] == ServiceStatus.RUNNING.value:
            print(f"⚠️ Service {service_name} already running")
            return True
        
        try:
            if service_name == "continuous_verification":
                cmd = ["python3", ".aican/continuous_verification_agent.py"]
            elif service_name == "agent_persistence":  
                cmd = ["python3", ".devage/agent_persistence_system.py"]
            elif service_name == "devage_bridge":
                cmd = ["node", "devage-s2-bridge-simple.js"]
            elif service_name == "synergy_dashboard":
                cmd = ["npm", "run", "dev"]
            else:
                print(f"❌ No start command defined for {service_name}")
                return False
            
            # Start service in background
            process = subprocess.Popen(
                cmd, 
                cwd=self.root_path,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            
            # Wait and verify start
            time.sleep(3)
            new_status = self.get_service_status(service)
            
            if new_status["status"] == ServiceStatus.RUNNING.value:
                print(f"✅ Started {service_name} successfully")
                return True
            else:
                print(f"❌ Failed to start {service_name}")
                return False
                
        except Exception as e:
            print(f"❌ Error starting {service_name}: {e}")
            return False
    
    def stop_service(self, service_name: str) -> bool:
        """Stop a specific service"""
        if service_name not in self.services:
            print(f"❌ Unknown service: {service_name}")
            return False
            
        service = self.services[service_name]
        
        try:
            # Kill processes matching pattern
            result = subprocess.run(
                ["pkill", "-f", service.process_pattern],
                capture_output=True
            )
            
            time.sleep(2)
            
            # Verify stopped
            new_status = self.get_service_status(service)
            if new_status["status"] == ServiceStatus.STOPPED.value:
                print(f"✅ Stopped {service_name} successfully")
                return True
            else:
                print(f"⚠️ {service_name} may still be running")
                return False
                
        except Exception as e:
            print(f"❌ Error stopping {service_name}: {e}")
            return False
    
    def restart_failed_services(self) -> int:
        """Restart all failed services"""
        status = self.get_all_services_status()
        restarted = 0
        
        for service_name, service_status in status["services"].items():
            if service_status["status"] != ServiceStatus.RUNNING.value:
                print(f"🔄 Restarting failed service: {service_name}")
                if self.start_service(service_name):
                    restarted += 1
        
        return restarted
    
    def enable_autoheal(self, interval_seconds: int = 60):
        """Enable auto-healing supervision"""
        print(f"🤖 Enabling auto-heal supervision (interval: {interval_seconds}s)")
        
        while True:
            try:
                status = self.get_all_services_status()
                failed_count = status["summary"]["failed_services"]
                
                if failed_count > 0:
                    print(f"⚠️ Auto-heal: {failed_count} failed services detected")
                    restarted = self.restart_failed_services()
                    print(f"✅ Auto-heal: Restarted {restarted} services")
                
                time.sleep(interval_seconds)
                
            except KeyboardInterrupt:
                print("\n🚨 Auto-heal supervision stopped by user")
                break
            except Exception as e:
                print(f"❌ Auto-heal error: {e}")
                time.sleep(interval_seconds)

def main():
    """CLI entry point for unified supervisor"""
    supervisor = UnifiedSupervisor()
    
    if len(sys.argv) < 2:
        print("Usage: unified_supervisor.py <command> [service_name]")
        print("Commands: status, start, stop, restart-failed, auto-heal")
        return
    
    command = sys.argv[1]
    
    if command == "status":
        status = supervisor.get_all_services_status()
        print("📊 Unified Supervision System Status")
        print("=" * 40)
        
        for service_name, service_status in status["services"].items():
            emoji = "✅" if service_status["status"] == "running" else "❌"
            print(f"{emoji} {service_name}: {service_status['status'].upper()}")
            
            if service_status.get("running_instances"):
                print(f"   Instances: {service_status['running_instances']}/{service_status['expected_instances']}")
            
            if service_status.get("latency_ms"):
                print(f"   Latency: {service_status['latency_ms']:.1f}ms")
        
        print("=" * 40)
        summary = status["summary"]
        print(f"Total: {summary['total_services']} | Running: {summary['running_services']} | Failed: {summary['failed_services']}")
        
    elif command == "start":
        if len(sys.argv) < 3:
            # Start all critical services
            supervisor.start_service("continuous_verification")
            supervisor.start_service("agent_persistence")
        else:
            service_name = sys.argv[2]
            supervisor.start_service(service_name)
    
    elif command == "stop":
        if len(sys.argv) < 3:
            print("❌ Service name required for stop command")
            return
        service_name = sys.argv[2]
        supervisor.stop_service(service_name)
    
    elif command == "restart-failed":
        restarted = supervisor.restart_failed_services()
        print(f"✅ Restarted {restarted} failed services")
    
    elif command == "auto-heal":
        supervisor.enable_autoheal()
    
    else:
        print(f"❌ Unknown command: {command}")

if __name__ == "__main__":
    main()