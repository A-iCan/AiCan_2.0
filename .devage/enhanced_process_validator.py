#!/usr/bin/env python3
"""
Enhanced Process Validation System
Implements Google SRE patterns for comprehensive process health checking
"""

import asyncio
import json
import logging
import psutil
import subprocess
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
import signal
import os

logger = logging.getLogger(__name__)

class ProcessHealthCheck:
    """Individual process health check following Google SRE patterns"""
    
    def __init__(self, process_name: str, pid: Optional[int] = None):
        self.process_name = process_name
        self.pid = pid
        self.last_check = None
        self.check_history = []
        self.health_score = 100.0
        
    async def deep_health_check(self) -> Dict[str, Any]:
        """Perform comprehensive health check beyond simple process existence"""
        try:
            if not self.pid:
                return {"status": "failed", "reason": "no_pid", "health_score": 0.0}
            
            # Check process existence
            try:
                process = psutil.Process(self.pid)
            except psutil.NoSuchProcess:
                return {"status": "failed", "reason": "process_not_found", "health_score": 0.0}
            
            # Comprehensive health metrics
            health_metrics = {
                "timestamp": datetime.now().isoformat(),
                "pid": self.pid,
                "process_name": self.process_name,
                "status": "unknown",
                "health_score": 0.0,
                "metrics": {}
            }
            
            # Memory health check
            memory_info = process.memory_info()
            memory_percent = process.memory_percent()
            health_metrics["metrics"]["memory"] = {
                "rss_mb": memory_info.rss / (1024 * 1024),
                "vms_mb": memory_info.vms / (1024 * 1024),
                "percent": memory_percent,
                "healthy": memory_percent < 80.0  # Threshold from Google SRE practices
            }
            
            # CPU health check
            cpu_percent = process.cpu_percent(interval=0.1)
            health_metrics["metrics"]["cpu"] = {
                "percent": cpu_percent,
                "healthy": cpu_percent < 90.0  # High threshold for short bursts
            }
            
            # File descriptor health
            try:
                fd_count = process.num_fds() if hasattr(process, 'num_fds') else 0
                health_metrics["metrics"]["file_descriptors"] = {
                    "count": fd_count,
                    "healthy": fd_count < 1000  # Conservative threshold
                }
            except Exception:
                health_metrics["metrics"]["file_descriptors"] = {"count": 0, "healthy": True}
            
            # Thread health
            try:
                thread_count = process.num_threads()
                health_metrics["metrics"]["threads"] = {
                    "count": thread_count,
                    "healthy": thread_count < 100  # Reasonable thread limit
                }
            except Exception:
                health_metrics["metrics"]["threads"] = {"count": 1, "healthy": True}
            
            # Process age and stability
            create_time = process.create_time()
            age_seconds = time.time() - create_time
            health_metrics["metrics"]["stability"] = {
                "age_seconds": age_seconds,
                "age_hours": age_seconds / 3600,
                "healthy": age_seconds > 60  # Process should run for at least 1 minute
            }
            
            # Connectivity health (if applicable)
            try:
                connections = process.connections()
                health_metrics["metrics"]["connectivity"] = {
                    "connection_count": len(connections),
                    "healthy": len(connections) < 1000  # Reasonable connection limit
                }
            except Exception:
                health_metrics["metrics"]["connectivity"] = {"connection_count": 0, "healthy": True}
            
            # Calculate overall health score
            health_score = self._calculate_health_score(health_metrics["metrics"])
            health_metrics["health_score"] = health_score
            health_metrics["status"] = "healthy" if health_score >= 80.0 else "degraded" if health_score >= 60.0 else "unhealthy"
            
            # Store in history
            self.check_history.append(health_metrics)
            self.last_check = datetime.now()
            self.health_score = health_score
            
            # Keep only last 10 checks
            if len(self.check_history) > 10:
                self.check_history = self.check_history[-10:]
            
            return health_metrics
            
        except Exception as e:
            error_result = {
                "status": "error",
                "reason": str(e),
                "health_score": 0.0,
                "timestamp": datetime.now().isoformat()
            }
            return error_result
    
    def _calculate_health_score(self, metrics: Dict[str, Any]) -> float:
        """Calculate overall health score based on metrics"""
        score_components = []
        
        # Memory score (30% weight)
        if metrics.get("memory", {}).get("healthy", False):
            memory_score = max(0, 100 - metrics["memory"]["percent"])
        else:
            memory_score = 0
        score_components.append(("memory", memory_score, 0.3))
        
        # CPU score (25% weight)
        if metrics.get("cpu", {}).get("healthy", False):
            cpu_score = max(0, 100 - metrics["cpu"]["percent"])
        else:
            cpu_score = 0
        score_components.append(("cpu", cpu_score, 0.25))
        
        # Stability score (20% weight)
        stability_healthy = metrics.get("stability", {}).get("healthy", False)
        stability_score = 100.0 if stability_healthy else 30.0
        score_components.append(("stability", stability_score, 0.2))
        
        # Resource usage score (15% weight)
        fd_healthy = metrics.get("file_descriptors", {}).get("healthy", True)
        thread_healthy = metrics.get("threads", {}).get("healthy", True)
        resource_score = 100.0 if (fd_healthy and thread_healthy) else 50.0
        score_components.append(("resources", resource_score, 0.15))
        
        # Connectivity score (10% weight)
        conn_healthy = metrics.get("connectivity", {}).get("healthy", True)
        conn_score = 100.0 if conn_healthy else 70.0
        score_components.append(("connectivity", conn_score, 0.1))
        
        # Calculate weighted average
        total_score = sum(score * weight for _, score, weight in score_components)
        return round(total_score, 1)

class EnhancedProcessValidator:
    """Enhanced process validation system following Google SRE patterns"""
    
    def __init__(self):
        self.process_monitors = {}
        self.validation_history = []
        self.slo_targets = {
            "availability": 99.9,  # 99.9% uptime SLO
            "response_time_ms": 100,  # 100ms max response time
            "error_rate": 0.1  # 0.1% error rate
        }
        
    async def validate_system_processes(self) -> Dict[str, Any]:
        """Comprehensive system process validation"""
        validation_start = time.time()
        
        validation_result = {
            "timestamp": datetime.now().isoformat(),
            "validation_id": f"val_{int(time.time())}",
            "overall_status": "unknown",
            "slo_compliance": {},
            "process_details": {},
            "system_metrics": {},
            "recommendations": []
        }
        
        try:
            # System-wide process discovery
            devage_processes = await self._discover_devage_processes()
            validation_result["process_details"]["discovered_count"] = len(devage_processes)
            
            # Individual process health checks
            healthy_count = 0
            total_count = len(devage_processes)
            
            for proc_info in devage_processes:
                proc_name = proc_info.get("name", f"pid_{proc_info['pid']}")
                health_checker = ProcessHealthCheck(proc_name, proc_info["pid"])
                
                health_result = await health_checker.deep_health_check()
                validation_result["process_details"][proc_name] = health_result
                
                if health_result.get("health_score", 0) >= 80.0:
                    healthy_count += 1
                    
                self.process_monitors[proc_name] = health_checker
            
            # Calculate availability SLI
            availability_sli = (healthy_count / total_count * 100) if total_count > 0 else 0
            validation_result["slo_compliance"]["availability"] = {
                "current": availability_sli,
                "target": self.slo_targets["availability"],
                "compliant": availability_sli >= self.slo_targets["availability"]
            }
            
            # Response time SLI
            validation_duration_ms = (time.time() - validation_start) * 1000
            validation_result["slo_compliance"]["response_time"] = {
                "current_ms": validation_duration_ms,
                "target_ms": self.slo_targets["response_time_ms"],
                "compliant": validation_duration_ms <= self.slo_targets["response_time_ms"]
            }
            
            # System metrics
            system_memory = psutil.virtual_memory()
            system_cpu = psutil.cpu_percent(interval=0.1)
            system_disk = psutil.disk_usage("/")
            
            validation_result["system_metrics"] = {
                "memory_percent": system_memory.percent,
                "cpu_percent": system_cpu,
                "disk_percent": system_disk.percent,
                "process_count": len(psutil.pids()),
                "devage_process_count": total_count
            }
            
            # Overall status determination
            all_slos_met = all(
                compliance["compliant"] 
                for compliance in validation_result["slo_compliance"].values()
            )
            
            if all_slos_met and healthy_count == total_count:
                validation_result["overall_status"] = "healthy"
            elif availability_sli >= 90.0:
                validation_result["overall_status"] = "degraded"
            else:
                validation_result["overall_status"] = "unhealthy"
            
            # Generate recommendations
            validation_result["recommendations"] = self._generate_recommendations(validation_result)
            
            # Store in history
            self.validation_history.append(validation_result)
            if len(self.validation_history) > 24:  # Keep 24 hours of history
                self.validation_history = self.validation_history[-24:]
                
        except Exception as e:
            validation_result["overall_status"] = "error"
            validation_result["error"] = str(e)
            logger.error(f"Process validation failed: {e}")
        
        return validation_result
    
    async def _discover_devage_processes(self) -> List[Dict[str, Any]]:
        """Discover all DevAge-related processes using multiple strategies"""
        processes = []
        
        try:
            # Strategy 1: Process name matching
            for proc in psutil.process_iter(['pid', 'name', 'cmdline', 'create_time']):
                try:
                    proc_info = proc.info
                    cmdline_list = proc_info.get('cmdline', [])
                    if not cmdline_list:
                        cmdline_list = []
                    cmdline = ' '.join(str(x) for x in cmdline_list if x is not None)
                    
                    # Check if process is DevAge-related
                    devage_indicators = [
                        '.devage' in cmdline,
                        'devage' in proc_info.get('name', '').lower(),
                        'langgraph_runner' in cmdline,
                        'truth_sentinel' in cmdline,
                        'redis_monitor' in cmdline,
                        'notion_poller' in cmdline,
                        'agent_persistence' in cmdline
                    ]
                    
                    if any(devage_indicators):
                        processes.append({
                            "pid": proc_info['pid'],
                            "name": proc_info.get('name', 'unknown'),
                            "cmdline": cmdline,
                            "create_time": proc_info.get('create_time', 0),
                            "discovery_method": "process_scan"
                        })
                        
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            # Strategy 2: LaunchAgent registry
            launchctl_processes = await self._discover_launchagent_processes()
            processes.extend(launchctl_processes)
            
            # Strategy 3: Persistence system registry
            persistence_processes = await self._discover_persistence_processes()
            processes.extend(persistence_processes)
            
            # Deduplicate by PID
            unique_processes = {}
            for proc in processes:
                pid = proc["pid"]
                if pid not in unique_processes:
                    unique_processes[pid] = proc
            
            return list(unique_processes.values())
            
        except Exception as e:
            logger.error(f"Process discovery failed: {e}")
            return []
    
    async def _discover_launchagent_processes(self) -> List[Dict[str, Any]]:
        """Discover processes managed by LaunchAgents"""
        processes = []
        
        try:
            # Check launchctl list for DevAge services
            result = subprocess.run(['launchctl', 'list'], 
                                  capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0:
                for line in result.stdout.split('\n'):
                    if 'devage' in line.lower():
                        parts = line.split()
                        if len(parts) >= 3:
                            try:
                                pid = int(parts[0])
                                service_name = parts[2]
                                
                                processes.append({
                                    "pid": pid,
                                    "name": service_name,
                                    "cmdline": f"LaunchAgent: {service_name}",
                                    "create_time": time.time(),  # Approximate
                                    "discovery_method": "launchctl"
                                })
                            except ValueError:
                                continue
                                
        except Exception as e:
            logger.debug(f"LaunchAgent discovery failed: {e}")
            
        return processes
    
    async def _discover_persistence_processes(self) -> List[Dict[str, Any]]:
        """Discover processes from persistence system registry"""
        processes = []
        
        try:
            persistence_file = Path(".devage/persistence_status.json")
            if persistence_file.exists():
                with open(persistence_file, 'r') as f:
                    data = json.load(f)
                
                for agent_id, agent_info in data.get("agent_summary", {}).items():
                    pid = agent_info.get("pid")
                    if pid and pid != "null":
                        processes.append({
                            "pid": int(pid),
                            "name": agent_id,
                            "cmdline": f"Persistent Agent: {agent_id}",
                            "create_time": time.time(),  # Approximate
                            "discovery_method": "persistence_registry"
                        })
                        
        except Exception as e:
            logger.debug(f"Persistence discovery failed: {e}")
            
        return processes
    
    def _generate_recommendations(self, validation_result: Dict[str, Any]) -> List[str]:
        """Generate actionable recommendations based on validation results"""
        recommendations = []
        
        # Process health recommendations
        unhealthy_processes = []
        for proc_name, proc_details in validation_result.get("process_details", {}).items():
            if isinstance(proc_details, dict) and proc_details.get("health_score", 100) < 80.0:
                unhealthy_processes.append(proc_name)
        
        if unhealthy_processes:
            recommendations.append(f"Restart unhealthy processes: {', '.join(unhealthy_processes[:3])}")
        
        # SLO compliance recommendations
        slo_compliance = validation_result.get("slo_compliance", {})
        
        availability = slo_compliance.get("availability", {})
        if not availability.get("compliant", True):
            recommendations.append(f"Availability SLO breach: {availability.get('current', 0):.1f}% < {availability.get('target', 99.9)}%")
        
        response_time = slo_compliance.get("response_time", {})
        if not response_time.get("compliant", True):
            recommendations.append(f"Response time SLO breach: {response_time.get('current_ms', 0):.1f}ms > {response_time.get('target_ms', 100)}ms")
        
        # System resource recommendations
        system_metrics = validation_result.get("system_metrics", {})
        
        if system_metrics.get("memory_percent", 0) > 85:
            recommendations.append("High memory usage detected - consider process optimization")
        
        if system_metrics.get("cpu_percent", 0) > 90:
            recommendations.append("High CPU usage detected - check for resource-intensive processes")
        
        if system_metrics.get("disk_percent", 0) > 90:
            recommendations.append("Low disk space - implement cleanup procedures")
        
        # Process count recommendations
        expected_min_processes = 5  # Minimum expected DevAge processes
        actual_count = system_metrics.get("devage_process_count", 0)
        
        if actual_count < expected_min_processes:
            recommendations.append(f"Low process count: {actual_count} < {expected_min_processes} expected")
        
        return recommendations[:5]  # Limit to top 5 recommendations

# Integration with existing test system
async def enhanced_process_validation() -> bool:
    """Enhanced process validation for integration with test suite"""
    try:
        validator = EnhancedProcessValidator()
        result = await validator.validate_system_processes()
        
        # Determine if validation passes
        overall_status = result.get("overall_status", "unknown")
        slo_compliance = result.get("slo_compliance", {})
        
        # Check if all SLOs are met
        all_slos_met = all(
            compliance.get("compliant", False) 
            for compliance in slo_compliance.values()
        )
        
        if overall_status == "healthy" and all_slos_met:
            logger.info("Enhanced process validation: PASSED")
            return True
        else:
            logger.warning(f"Enhanced process validation: FAILED - Status: {overall_status}")
            logger.warning(f"Recommendations: {result.get('recommendations', [])}")
            return False
            
    except Exception as e:
        logger.error(f"Enhanced process validation error: {e}")
        return False

if __name__ == "__main__":
    # Test the enhanced validator
    async def test_validator():
        validator = EnhancedProcessValidator()
        result = await validator.validate_system_processes()
        print(json.dumps(result, indent=2))
    
    asyncio.run(test_validator())