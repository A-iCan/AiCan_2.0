#!/usr/bin/env python3
"""
Deployment Monitor Agent

Continuously monitors all agent deployments, detects failures, and coordinates
with Agent Tu for troubleshooting and remediation.

Key Responsibilities:
- Health checking all deployed agents
- Process monitoring and resource tracking
- Communication with Tu Agent for issue resolution
- Automated recovery and escalation workflows
"""

import asyncio
import logging
import json
import time
import psutil
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum

from .base_agent import BaseAgent
from ..core.message_types import AgentMessage, MessageType


class AgentStatus(Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    FAILED = "failed"
    UNKNOWN = "unknown"


@dataclass
class AgentHealthCheck:
    """Health check result for a specific agent"""
    agent_name: str
    status: AgentStatus
    pid: Optional[int]
    cpu_usage: float
    memory_usage: float
    uptime: timedelta
    last_activity: datetime
    error_count: int
    warnings: List[str]
    timestamp: datetime


@dataclass
class TroubleshootingRequest:
    """Request sent to Tu Agent for troubleshooting"""
    agent_name: str
    issue_type: str
    severity: str
    symptoms: List[str]
    logs: List[str]
    suggested_actions: List[str]
    timestamp: datetime


class DeploymentMonitorAgent(BaseAgent):
    """
    Agent that monitors deployment health and coordinates with Tu Agent
    for troubleshooting and remediation.
    """
    
    def __init__(self):
        super().__init__("DeploymentMonitor")
        self.check_interval = 30  # seconds
        self.monitored_agents = {}
        self.health_history = {}
        self.tu_agent_endpoint = "http://localhost:8080/tu-agent"
        self.failure_thresholds = {
            'cpu_high': 80.0,
            'memory_high': 85.0,
            'error_rate_high': 10,
            'downtime_critical': 300  # 5 minutes
        }
        
    async def initialize(self) -> bool:
        """Initialize the monitoring agent"""
        try:
            await super().initialize()
            
            # Load agent configurations
            await self._load_agent_configs()
            
            # Initialize health history
            self.health_history = {name: [] for name in self.monitored_agents.keys()}
            
            # Start monitoring loop
            asyncio.create_task(self._monitoring_loop())
            
            self.logger.info("✅ Deployment Monitor Agent initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Failed to initialize Deployment Monitor Agent: {e}")
            return False
    
    async def _load_agent_configs(self):
        """Load configuration for all agents to monitor"""
        config_path = Path("/Users/nguythe/AiCan_2.0/config/agents.json")
        
        # Default monitored agents if config doesn't exist
        default_agents = {
            "tu_orchestration": {
                "process_name": "tu_orchestration",
                "expected_ports": [8080, 8081],
                "log_path": "/Users/nguythe/AiCan_2.0/logs/tu_agent/orchestration.log",
                "critical": True
            },
            "autonomous_agents": {
                "process_name": "python.*autonomous",
                "expected_ports": [8501],
                "log_path": "/Users/nguythe/AiCan_2.0/autonomous_agents.log",
                "critical": True
            },
            "code_improver": {
                "process_name": "python.*code_improver",
                "expected_ports": [8502],
                "log_path": "/Users/nguythe/AiCan_2.0/logs/code-improver.log",
                "critical": False
            },
            "workflow_manager": {
                "process_name": "python.*workflow",
                "expected_ports": [8503],
                "log_path": "/Users/nguythe/AiCan_2.0/logs/agents/workflow_manager.log",
                "critical": False
            }
        }
        
        if config_path.exists():
            with open(config_path, 'r') as f:
                self.monitored_agents = json.load(f)
        else:
            self.monitored_agents = default_agents
            # Create config file for future use
            config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(config_path, 'w') as f:
                json.dump(default_agents, f, indent=2)
    
    async def _monitoring_loop(self):
        """Main monitoring loop"""
        self.logger.info("🔍 Starting continuous deployment monitoring...")
        
        while self.is_active:
            try:
                # Perform health checks on all agents
                health_results = await self._perform_health_checks()
                
                # Analyze results and detect issues
                issues = await self._analyze_health_results(health_results)
                
                # Handle any detected issues
                if issues:
                    await self._handle_issues(issues)
                
                # Update health history
                await self._update_health_history(health_results)
                
                # Sleep until next check
                await asyncio.sleep(self.check_interval)
                
            except Exception as e:
                self.logger.error(f"❌ Error in monitoring loop: {e}")
                await asyncio.sleep(self.check_interval)
    
    async def _perform_health_checks(self) -> List[AgentHealthCheck]:
        """Perform health checks on all monitored agents"""
        health_results = []
        
        for agent_name, config in self.monitored_agents.items():
            try:
                health_check = await self._check_agent_health(agent_name, config)
                health_results.append(health_check)
                
            except Exception as e:
                self.logger.error(f"❌ Failed to check health for {agent_name}: {e}")
                # Create failed health check
                health_results.append(AgentHealthCheck(
                    agent_name=agent_name,
                    status=AgentStatus.FAILED,
                    pid=None,
                    cpu_usage=0.0,
                    memory_usage=0.0,
                    uptime=timedelta(0),
                    last_activity=datetime.now(),
                    error_count=1,
                    warnings=[f"Health check failed: {str(e)}"],
                    timestamp=datetime.now()
                ))
        
        return health_results
    
    async def _check_agent_health(self, agent_name: str, config: Dict) -> AgentHealthCheck:
        """Check health of a specific agent"""
        process_name = config.get("process_name", "")
        expected_ports = config.get("expected_ports", [])
        log_path = config.get("log_path", "")
        
        # Find process
        pid, process = await self._find_process(process_name)
        
        if not process:
            return AgentHealthCheck(
                agent_name=agent_name,
                status=AgentStatus.FAILED,
                pid=None,
                cpu_usage=0.0,
                memory_usage=0.0,
                uptime=timedelta(0),
                last_activity=datetime.now(),
                error_count=0,
                warnings=["Process not found"],
                timestamp=datetime.now()
            )
        
        # Get process metrics
        cpu_usage = process.cpu_percent(interval=1)
        memory_info = process.memory_info()
        memory_usage = (memory_info.rss / (1024 * 1024 * 1024)) * 100  # GB to percentage
        
        # Calculate uptime
        create_time = datetime.fromtimestamp(process.create_time())
        uptime = datetime.now() - create_time
        
        # Check ports
        port_warnings = []
        for port in expected_ports:
            if not await self._check_port(port):
                port_warnings.append(f"Port {port} not responding")
        
        # Check log for errors
        error_count, log_warnings = await self._analyze_logs(log_path)
        
        # Determine status
        warnings = port_warnings + log_warnings
        if error_count > self.failure_thresholds['error_rate_high']:
            status = AgentStatus.FAILED
        elif cpu_usage > self.failure_thresholds['cpu_high'] or warnings:
            status = AgentStatus.DEGRADED
        else:
            status = AgentStatus.HEALTHY
        
        return AgentHealthCheck(
            agent_name=agent_name,
            status=status,
            pid=pid,
            cpu_usage=cpu_usage,
            memory_usage=memory_usage,
            uptime=uptime,
            last_activity=datetime.now(),
            error_count=error_count,
            warnings=warnings,
            timestamp=datetime.now()
        )
    
    async def _find_process(self, process_pattern: str) -> Tuple[Optional[int], Optional[psutil.Process]]:
        """Find process by name pattern"""
        try:
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    cmdline = ' '.join(proc.info['cmdline'] or [])
                    if process_pattern in cmdline or process_pattern in proc.info['name']:
                        return proc.pid, psutil.Process(proc.pid)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
        except Exception as e:
            self.logger.error(f"Error finding process {process_pattern}: {e}")
        
        return None, None
    
    async def _check_port(self, port: int) -> bool:
        """Check if port is responding"""
        try:
            result = subprocess.run(
                ["nc", "-z", "localhost", str(port)],
                capture_output=True,
                timeout=5
            )
            return result.returncode == 0
        except Exception:
            return False
    
    async def _analyze_logs(self, log_path: str) -> Tuple[int, List[str]]:
        """Analyze log file for errors and warnings"""
        if not log_path or not Path(log_path).exists():
            return 0, ["Log file not found"]
        
        try:
            # Read last 100 lines
            result = subprocess.run(
                ["tail", "-100", log_path],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode != 0:
                return 0, ["Could not read log file"]
            
            lines = result.stdout.split('\n')
            error_count = 0
            warnings = []
            
            for line in lines:
                line_lower = line.lower()
                if 'error' in line_lower or 'exception' in line_lower:
                    error_count += 1
                elif 'warning' in line_lower or 'warn' in line_lower:
                    warnings.append(line.strip()[:100])  # Truncate long lines
            
            return error_count, warnings[:5]  # Limit warnings
            
        except Exception as e:
            return 0, [f"Log analysis failed: {str(e)}"]
    
    async def _analyze_health_results(self, health_results: List[AgentHealthCheck]) -> List[Dict]:
        """Analyze health results and identify issues requiring Tu Agent intervention"""
        issues = []
        
        for health in health_results:
            agent_config = self.monitored_agents.get(health.agent_name, {})
            is_critical = agent_config.get("critical", False)
            
            # Critical agent failures
            if health.status == AgentStatus.FAILED and is_critical:
                issues.append({
                    'type': 'critical_failure',
                    'agent': health.agent_name,
                    'severity': 'critical',
                    'health': health,
                    'requires_tu': True
                })
            
            # High resource usage
            elif health.cpu_usage > self.failure_thresholds['cpu_high']:
                issues.append({
                    'type': 'high_resource_usage',
                    'agent': health.agent_name,
                    'severity': 'warning',
                    'health': health,
                    'requires_tu': False
                })
            
            # Multiple warnings
            elif len(health.warnings) > 3:
                issues.append({
                    'type': 'multiple_warnings',
                    'agent': health.agent_name,
                    'severity': 'warning',
                    'health': health,
                    'requires_tu': True
                })
        
        return issues
    
    async def _handle_issues(self, issues: List[Dict]):
        """Handle detected issues"""
        for issue in issues:
            if issue['requires_tu']:
                await self._escalate_to_tu_agent(issue)
            else:
                await self._handle_issue_locally(issue)
    
    async def _escalate_to_tu_agent(self, issue: Dict):
        """Escalate issue to Tu Agent for troubleshooting"""
        health = issue['health']
        
        # Prepare troubleshooting request
        request = TroubleshootingRequest(
            agent_name=health.agent_name,
            issue_type=issue['type'],
            severity=issue['severity'],
            symptoms=[
                f"Status: {health.status.value}",
                f"CPU: {health.cpu_usage:.1f}%",
                f"Memory: {health.memory_usage:.1f}%",
                f"Errors: {health.error_count}",
                f"Uptime: {health.uptime}"
            ],
            logs=health.warnings,
            suggested_actions=await self._generate_suggested_actions(issue),
            timestamp=datetime.now()
        )
        
        # Send to Tu Agent
        await self._send_to_tu_agent(request)
        
        self.logger.warning(f"🚨 Escalated {issue['type']} for {health.agent_name} to Tu Agent")
    
    async def _generate_suggested_actions(self, issue: Dict) -> List[str]:
        """Generate suggested troubleshooting actions"""
        issue_type = issue['type']
        agent_name = issue['agent']
        
        if issue_type == 'critical_failure':
            return [
                f"Restart {agent_name} service",
                "Check system resources",
                "Review recent logs for root cause",
                "Verify configuration files"
            ]
        elif issue_type == 'high_resource_usage':
            return [
                "Monitor resource trends",
                "Check for memory leaks",
                "Consider scaling resources",
                "Review workload patterns"
            ]
        elif issue_type == 'multiple_warnings':
            return [
                "Investigate warning patterns",
                "Check configuration issues",
                "Review recent changes",
                "Update monitoring thresholds"
            ]
        
        return ["Standard diagnostic procedures"]
    
    async def _send_to_tu_agent(self, request: TroubleshootingRequest):
        """Send troubleshooting request to Tu Agent"""
        try:
            # Create message for Tu Agent
            message = AgentMessage(
                type=MessageType.TROUBLESHOOTING_REQUEST,
                sender="DeploymentMonitor",
                recipient="TuAgent",
                content={
                    "request": asdict(request),
                    "priority": "high" if request.severity == "critical" else "medium"
                },
                timestamp=datetime.now()
            )
            
            # Send via Tu Agent communication channel
            await self._communicate_with_tu_agent(message)
            
        except Exception as e:
            self.logger.error(f"❌ Failed to send request to Tu Agent: {e}")
    
    async def _communicate_with_tu_agent(self, message: AgentMessage):
        """Communicate with Tu Agent through established channel"""
        # Implementation depends on Tu Agent communication protocol
        # For now, log the request and save to file for Tu Agent pickup
        
        tu_inbox = Path("/Users/nguythe/AiCan_2.0/data/tu_agent/inbox")
        tu_inbox.mkdir(parents=True, exist_ok=True)
        
        request_file = tu_inbox / f"monitor_request_{int(time.time())}.json"
        
        with open(request_file, 'w') as f:
            json.dump(asdict(message), f, indent=2, default=str)
        
        self.logger.info(f"📨 Sent troubleshooting request to Tu Agent: {request_file}")
    
    async def _handle_issue_locally(self, issue: Dict):
        """Handle non-critical issues locally"""
        issue_type = issue['type']
        agent_name = issue['agent']
        
        if issue_type == 'high_resource_usage':
            self.logger.warning(f"⚠️ High resource usage detected for {agent_name}")
            # Could implement local mitigation strategies here
        
        # Log for monitoring dashboard
        await self._log_issue_for_dashboard(issue)
    
    async def _log_issue_for_dashboard(self, issue: Dict):
        """Log issue for monitoring dashboard"""
        dashboard_log = Path("/Users/nguythe/AiCan_2.0/logs/monitoring/issues.log")
        dashboard_log.parent.mkdir(parents=True, exist_ok=True)
        
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "type": issue['type'],
            "agent": issue['agent'],
            "severity": issue['severity'],
            "status": issue['health'].status.value
        }
        
        with open(dashboard_log, 'a') as f:
            f.write(json.dumps(log_entry) + '\n')
    
    async def _update_health_history(self, health_results: List[AgentHealthCheck]):
        """Update health history for trend analysis"""
        for health in health_results:
            if health.agent_name not in self.health_history:
                self.health_history[health.agent_name] = []
            
            self.health_history[health.agent_name].append(health)
            
            # Keep only last 100 entries
            if len(self.health_history[health.agent_name]) > 100:
                self.health_history[health.agent_name] = self.health_history[health.agent_name][-100:]
    
    async def get_health_status(self) -> Dict:
        """Get current health status of all agents"""
        if not hasattr(self, '_last_health_results'):
            return {"status": "monitoring_not_started"}
        
        return {
            "timestamp": datetime.now().isoformat(),
            "agents": {
                health.agent_name: {
                    "status": health.status.value,
                    "cpu": health.cpu_usage,
                    "memory": health.memory_usage,
                    "uptime": str(health.uptime),
                    "warnings": len(health.warnings)
                }
                for health in getattr(self, '_last_health_results', [])
            }
        }
    
    async def execute(self, task: str) -> str:
        """Execute monitoring commands"""
        if task.startswith("status"):
            status = await self.get_health_status()
            return json.dumps(status, indent=2)
        
        elif task.startswith("check"):
            health_results = await self._perform_health_checks()
            self._last_health_results = health_results
            return f"Health check completed for {len(health_results)} agents"
        
        elif task.startswith("escalate"):
            # Manual escalation to Tu Agent
            agent_name = task.split()[-1] if len(task.split()) > 1 else "unknown"
            await self._escalate_to_tu_agent({
                'type': 'manual_escalation',
                'agent': agent_name,
                'severity': 'medium',
                'health': AgentHealthCheck(
                    agent_name=agent_name,
                    status=AgentStatus.UNKNOWN,
                    pid=None,
                    cpu_usage=0.0,
                    memory_usage=0.0,
                    uptime=timedelta(0),
                    last_activity=datetime.now(),
                    error_count=0,
                    warnings=["Manual escalation requested"],
                    timestamp=datetime.now()
                ),
                'requires_tu': True
            })
            return f"Manual escalation sent to Tu Agent for {agent_name}"
        
        return f"Unknown monitoring command: {task}"


if __name__ == "__main__":
    async def main():
        monitor = DeploymentMonitorAgent()
        await monitor.initialize()
        
        # Keep running
        try:
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            print("\n🛑 Shutting down Deployment Monitor Agent...")
            await monitor.shutdown()
    
    asyncio.run(main())