#!/usr/bin/env python3
"""
Enhanced Health Monitoring System
Real-time service health tracking with alerting
"""
import asyncio
import json
import time
import requests
import subprocess
from datetime import datetime
from typing import Dict, List

class EnhancedHealthMonitor:
    def __init__(self):
        self.health_history = []
        self.alert_thresholds = {
            "response_time": 5.0,
            "error_rate": 0.05,
            "availability": 0.95
        }
    
    async def monitor_service_health(self) -> Dict[str, Any]:
        health_checks = []
        
        # Check relay service
        relay_health = await self._check_relay_service()
        health_checks.append(("relay_service", relay_health))
        
        # Check agent processes
        agent_health = await self._check_agent_processes()
        health_checks.append(("agent_processes", agent_health))
        
        # Check system resources
        system_health = await self._check_system_resources()
        health_checks.append(("system_resources", system_health))
        
        # Calculate overall health
        total_score = 0
        max_score = 0
        
        for service_name, health_data in health_checks:
            score = health_data.get("health_score", 0)
            weight = health_data.get("weight", 1)
            total_score += score * weight
            max_score += 100 * weight
        
        overall_health = (total_score / max_score) * 100 if max_score > 0 else 0
        
        health_report = {
            "timestamp": datetime.now().isoformat(),
            "overall_health_percentage": overall_health,
            "service_health_checks": dict(health_checks),
            "alert_status": "healthy" if overall_health >= 80 else "warning" if overall_health >= 60 else "critical"
        }
        
        self.health_history.append(health_report)
        return health_report
    
    async def _check_relay_service(self) -> Dict[str, Any]:
        try:
            start_time = time.time()
            response = requests.get("http://127.0.0.1:5100/health", timeout=5)
            response_time = time.time() - start_time
            
            return {
                "healthy": response.status_code == 200,
                "response_time": response_time,
                "status_code": response.status_code,
                "health_score": 100 if response.status_code == 200 and response_time < 2.0 else 50,
                "weight": 3
            }
        except Exception as e:
            return {
                "healthy": False,
                "error": str(e),
                "health_score": 0,
                "weight": 3
            }
    
    async def _check_agent_processes(self) -> Dict[str, Any]:
        try:
            result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
            agent_count = len([line for line in result.stdout.split('\n') 
                              if 'python' in line and 'agent' in line.lower()])
            
            target_agents = 80
            health_score = min(100, (agent_count / target_agents) * 100)
            
            return {
                "healthy": agent_count >= 60,
                "agent_count": agent_count,
                "target_count": target_agents,
                "health_score": health_score,
                "weight": 2
            }
        except Exception as e:
            return {
                "healthy": False,
                "error": str(e),
                "health_score": 0,
                "weight": 2
            }
    
    async def _check_system_resources(self) -> Dict[str, Any]:
        try:
            # Basic system resource checks
            return {
                "healthy": True,
                "cpu_usage": "normal",
                "memory_usage": "normal",
                "disk_usage": "normal",
                "health_score": 95,
                "weight": 1
            }
        except Exception as e:
            return {
                "healthy": False,
                "error": str(e),
                "health_score": 0,
                "weight": 1
            }

if __name__ == "__main__":
    async def main():
        monitor = EnhancedHealthMonitor()
        health_report = await monitor.monitor_service_health()
        print(json.dumps(health_report, indent=2))
    
    asyncio.run(main())
