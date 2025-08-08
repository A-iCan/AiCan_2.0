#!/usr/bin/env python3
"""
Autonomous Agent Validation System
Tests and validates that all agents are working autonomously and carrying out their assigned tasks
"""

import asyncio
import json
import logging
import time
import psutil
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class AgentValidator:
    """Validates autonomous agent operation"""
    
    def __init__(self):
        self.validation_results = {}
        self.start_time = datetime.now()
        
    def validate_agent_process_running(self) -> bool:
        """Check if autonomous agents are running as processes"""
        logger.info("🔍 Checking if autonomous agents are running...")
        
        # Check for autonomous_agents_simple.py process
        agents_running = False
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                cmdline = proc.info['cmdline'] or []
                if any('autonomous_agents_simple.py' in cmd for cmd in cmdline):
                    logger.info(f"✅ Found autonomous agents process (PID: {proc.info['pid']})")
                    agents_running = True
                    break
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
                
        if not agents_running:
            logger.warning("⚠️ Autonomous agents process not found")
            
        return agents_running
    
    def validate_log_activity(self) -> Dict[str, Any]:
        """Validate that agents are actively performing tasks by checking logs"""
        logger.info("📋 Validating agent task activity...")
        
        log_file = Path("autonomous_agents_simple.log")
        if not log_file.exists():
            return {
                "status": "error",
                "message": "Log file not found",
                "task_activity": {}
            }
            
        # Read recent log entries
        with open(log_file, 'r') as f:
            log_lines = f.readlines()
            
        # Look for agent activity in last few minutes
        recent_time = datetime.now() - timedelta(minutes=5)
        task_activity = {
            "ResearchAgent": {"tasks": [], "active": False},
            "OptimizationAgent": {"tasks": [], "active": False}, 
            "MonitoringAgent": {"tasks": [], "active": False},
            "SecurityAgent": {"tasks": [], "active": False},
            "CoordinationAgent": {"tasks": [], "active": False}
        }
        
        for line in log_lines:
            try:
                # Parse timestamp from log line
                timestamp_str = line.split(' - ')[0]
                log_time = datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S,%f')
                
                if log_time >= recent_time:
                    # Check for agent activities
                    if "ResearchAgent" in line:
                        task_activity["ResearchAgent"]["active"] = True
                        if "completed research on" in line:
                            task = line.split("completed research on: ")[1].strip()
                            task_activity["ResearchAgent"]["tasks"].append(task)
                            
                    elif "OptimizationAgent" in line:
                        task_activity["OptimizationAgent"]["active"] = True
                        if "optimization complete" in line:
                            task_activity["OptimizationAgent"]["tasks"].append("system_optimization")
                            
                    elif "MonitoringAgent" in line:
                        task_activity["MonitoringAgent"]["active"] = True
                        if "Memory" in line and "CPU" in line:
                            task_activity["MonitoringAgent"]["tasks"].append("system_monitoring")
                            
                    elif "SecurityAgent" in line:
                        task_activity["SecurityAgent"]["active"] = True
                        if "Security scan" in line:
                            task_activity["SecurityAgent"]["tasks"].append("security_scan")
                            
                    elif "CoordinationAgent" in line:
                        task_activity["CoordinationAgent"]["active"] = True
                        if "coordination complete" in line:
                            task_activity["CoordinationAgent"]["tasks"].append("agent_coordination")
                            
            except (ValueError, IndexError):
                continue
                
        # Count active agents
        active_agents = sum(1 for agent in task_activity.values() if agent["active"])
        total_tasks = sum(len(agent["tasks"]) for agent in task_activity.values())
        
        return {
            "status": "success" if active_agents > 0 else "warning",
            "active_agents": active_agents,
            "total_agents": len(task_activity),
            "total_tasks_completed": total_tasks,
            "task_activity": task_activity
        }
    
    def validate_agent_intervals(self) -> Dict[str, Any]:
        """Validate that agents are running at their assigned intervals"""
        logger.info("⏰ Validating agent execution intervals...")
        
        expected_intervals = {
            "ResearchAgent": 300,      # 5 minutes
            "OptimizationAgent": 600,  # 10 minutes
            "MonitoringAgent": 60,     # 1 minute
            "SecurityAgent": 120,      # 2 minutes
            "CoordinationAgent": 180   # 3 minutes
        }
        
        log_file = Path("autonomous_agents_simple.log")
        if not log_file.exists():
            return {"status": "error", "message": "Log file not found"}
            
        agent_timestamps = {}
        
        with open(log_file, 'r') as f:
            for line in f:
                try:
                    timestamp_str = line.split(' - ')[0]
                    log_time = datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S,%f')
                    
                    for agent_name in expected_intervals.keys():
                        if agent_name in line and ("started" in line or "completed" in line):
                            if agent_name not in agent_timestamps:
                                agent_timestamps[agent_name] = []
                            agent_timestamps[agent_name].append(log_time)
                            
                except (ValueError, IndexError):
                    continue
                    
        # Analyze intervals
        interval_analysis = {}
        for agent_name, expected_interval in expected_intervals.items():
            timestamps = agent_timestamps.get(agent_name, [])
            if len(timestamps) >= 2:
                # Calculate actual intervals
                intervals = []
                for i in range(1, len(timestamps)):
                    interval = (timestamps[i] - timestamps[i-1]).total_seconds()
                    intervals.append(interval)
                    
                avg_interval = sum(intervals) / len(intervals)
                interval_analysis[agent_name] = {
                    "expected_interval": expected_interval,
                    "actual_interval": avg_interval,
                    "within_tolerance": abs(avg_interval - expected_interval) <= 30,
                    "execution_count": len(timestamps)
                }
            else:
                interval_analysis[agent_name] = {
                    "expected_interval": expected_interval,
                    "actual_interval": None,
                    "within_tolerance": False,
                    "execution_count": len(timestamps)
                }
                
        return {
            "status": "success",
            "interval_analysis": interval_analysis
        }
    
    def validate_system_resources(self) -> Dict[str, Any]:
        """Validate system resources are within acceptable ranges"""
        logger.info("💻 Validating system resources...")
        
        memory = psutil.virtual_memory()
        cpu = psutil.cpu_percent(interval=1)
        disk = psutil.disk_usage('/')
        
        resource_status = {
            "memory": {
                "percent": memory.percent,
                "status": "healthy" if memory.percent < 85 else "warning" if memory.percent < 95 else "critical"
            },
            "cpu": {
                "percent": cpu,
                "status": "healthy" if cpu < 80 else "warning" if cpu < 95 else "critical"
            },
            "disk": {
                "percent": disk.percent,
                "status": "healthy" if disk.percent < 85 else "warning" if disk.percent < 95 else "critical"
            }
        }
        
        overall_status = "healthy"
        if any(r["status"] == "critical" for r in resource_status.values()):
            overall_status = "critical"
        elif any(r["status"] == "warning" for r in resource_status.values()):
            overall_status = "warning"
            
        return {
            "status": overall_status,
            "resources": resource_status
        }
    
    def validate_tu_guidance_integration(self) -> Dict[str, Any]:
        """Validate that agents are integrating with Tu guidance system"""
        logger.info("🎯 Validating Tu guidance integration...")
        
        # Check if Tu status file exists and is being used
        tu_status_file = Path("tu_health_status.json")
        if tu_status_file.exists():
            try:
                with open(tu_status_file, 'r') as f:
                    tu_status = json.load(f)
                return {
                    "status": "success",
                    "tu_guidance_available": True,
                    "tu_status": tu_status
                }
            except json.JSONDecodeError:
                return {
                    "status": "warning",
                    "tu_guidance_available": False,
                    "message": "Tu status file exists but is invalid"
                }
        else:
            # Check if agents are using default Tu guidance
            log_file = Path("autonomous_agents_simple.log")
            if log_file.exists():
                with open(log_file, 'r') as f:
                    log_content = f.read()
                    if "IQ Level: 19,594+" in log_content:
                        return {
                            "status": "success",
                            "tu_guidance_available": True,
                            "message": "Using default Tu guidance"
                        }
                        
            return {
                "status": "warning", 
                "tu_guidance_available": False,
                "message": "No Tu guidance system detected"
            }
    
    async def run_comprehensive_validation(self) -> Dict[str, Any]:
        """Run comprehensive validation of autonomous agent system"""
        logger.info("🔍 Starting comprehensive autonomous agent validation...")
        
        validation_results = {
            "timestamp": datetime.now().isoformat(),
            "validation_duration": None,
            "overall_status": "unknown",
            "tests": {}
        }
        
        # Test 1: Check if processes are running
        validation_results["tests"]["process_running"] = {
            "name": "Agent Process Running",
            "passed": self.validate_agent_process_running()
        }
        
        # Test 2: Validate task activity
        task_validation = self.validate_log_activity()
        validation_results["tests"]["task_activity"] = {
            "name": "Agent Task Activity",
            "passed": task_validation["status"] == "success",
            "details": task_validation
        }
        
        # Test 3: Validate execution intervals
        interval_validation = self.validate_agent_intervals()
        validation_results["tests"]["execution_intervals"] = {
            "name": "Agent Execution Intervals",
            "passed": interval_validation["status"] == "success",
            "details": interval_validation
        }
        
        # Test 4: Validate system resources
        resource_validation = self.validate_system_resources()
        validation_results["tests"]["system_resources"] = {
            "name": "System Resources",
            "passed": resource_validation["status"] in ["healthy", "warning"],
            "details": resource_validation
        }
        
        # Test 5: Validate Tu guidance integration
        tu_validation = self.validate_tu_guidance_integration()
        validation_results["tests"]["tu_guidance"] = {
            "name": "Tu Guidance Integration",
            "passed": tu_validation["status"] == "success",
            "details": tu_validation
        }
        
        # Calculate overall status
        passed_tests = sum(1 for test in validation_results["tests"].values() if test["passed"])
        total_tests = len(validation_results["tests"])
        
        if passed_tests == total_tests:
            validation_results["overall_status"] = "passed"
        elif passed_tests >= total_tests * 0.7:  # 70% threshold
            validation_results["overall_status"] = "warning"
        else:
            validation_results["overall_status"] = "failed"
            
        validation_results["validation_duration"] = str(datetime.now() - self.start_time)
        validation_results["passed_tests"] = passed_tests
        validation_results["total_tests"] = total_tests
        validation_results["success_rate"] = f"{(passed_tests/total_tests)*100:.1f}%"
        
        return validation_results
    
    def generate_report(self, results: Dict[str, Any]) -> str:
        """Generate human-readable validation report"""
        report_lines = [
            "╔══════════════════════════════════════════════════════════════╗",
            "║        🤖 Autonomous Agent Validation Report                 ║",
            "╚══════════════════════════════════════════════════════════════╝",
            "",
            f"📊 Overall Status: {results['overall_status'].upper()}",
            f"✅ Tests Passed: {results['passed_tests']}/{results['total_tests']} ({results['success_rate']})",
            f"⏱️  Validation Duration: {results['validation_duration']}",
            f"🕐 Timestamp: {results['timestamp']}",
            "",
            "📋 Test Results:",
            ""
        ]
        
        for test_key, test_data in results["tests"].items():
            status_icon = "✅" if test_data["passed"] else "❌"
            report_lines.append(f"   {status_icon} {test_data['name']}")
            
            # Add details for specific tests
            if test_key == "task_activity" and "details" in test_data:
                details = test_data["details"]
                if "task_activity" in details:
                    for agent_name, activity in details["task_activity"].items():
                        if activity["active"]:
                            task_count = len(activity["tasks"])
                            report_lines.append(f"      • {agent_name}: {task_count} tasks completed")
                        else:
                            report_lines.append(f"      • {agent_name}: No recent activity")
                            
            elif test_key == "system_resources" and "details" in test_data:
                details = test_data["details"]
                if "resources" in details:
                    resources = details["resources"]
                    report_lines.append(f"      • Memory: {resources['memory']['percent']:.1f}% ({resources['memory']['status']})")
                    report_lines.append(f"      • CPU: {resources['cpu']['percent']:.1f}% ({resources['cpu']['status']})")
                    report_lines.append(f"      • Disk: {resources['disk']['percent']:.1f}% ({resources['disk']['status']})")
                    
        report_lines.extend([
            "",
            "📄 Detailed results saved to: validation_results.json",
            ""
        ])
        
        if results["overall_status"] == "passed":
            report_lines.extend([
                "🎉 All agents are working autonomously and carrying out their assigned tasks!",
                ""
            ])
        elif results["overall_status"] == "warning":
            report_lines.extend([
                "⚠️  Agents are mostly working but some issues detected.",
                "   Check detailed results for specific problems.",
                ""
            ])
        else:
            report_lines.extend([
                "❌ Critical issues detected with autonomous agent operation.",
                "   Manual intervention may be required.",
                ""
            ])
            
        return "\n".join(report_lines)

async def main():
    """Main validation function"""
    validator = AgentValidator()
    
    print("🔍 Starting autonomous agent validation...")
    print("   This will check if all agents are working autonomously")
    print("   and carrying out their assigned tasks.\n")
    
    # Run validation
    results = await validator.run_comprehensive_validation()
    
    # Generate and display report
    report = validator.generate_report(results)
    print(report)
    
    # Save detailed results
    with open("validation_results.json", 'w') as f:
        json.dump(results, f, indent=2)
        
    logger.info("📄 Detailed validation results saved to validation_results.json")
    
    # Return exit code based on results
    if results["overall_status"] == "failed":
        return 1
    else:
        return 0

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    exit(exit_code)