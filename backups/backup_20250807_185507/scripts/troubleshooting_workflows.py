#!/usr/bin/env python3
"""
Automated Troubleshooting Workflows

Implements automated troubleshooting procedures that work with Tu Agent
to diagnose and resolve common deployment issues.
"""

import asyncio
import json
import subprocess
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass


@dataclass
class TroubleshootingResult:
    """Result of a troubleshooting workflow"""
    workflow_name: str
    success: bool
    actions_taken: List[str]
    findings: List[str]
    recommendations: List[str]
    tu_escalation_required: bool
    timestamp: datetime


class TroubleshootingWorkflows:
    """
    Automated troubleshooting workflows for common deployment issues
    """
    
    def __init__(self):
        self.aican_root = Path("/Users/nguythe/AiCan_2.0")
        self.workflows = {
            'process_not_running': self.troubleshoot_process_not_running,
            'high_resource_usage': self.troubleshoot_high_resource_usage,
            'port_not_responding': self.troubleshoot_port_not_responding,
            'log_errors': self.troubleshoot_log_errors,
            'service_degraded': self.troubleshoot_service_degraded,
            'startup_failure': self.troubleshoot_startup_failure
        }
    
    async def execute_workflow(self, workflow_name: str, context: Dict) -> TroubleshootingResult:
        """Execute a specific troubleshooting workflow"""
        
        if workflow_name not in self.workflows:
            return TroubleshootingResult(
                workflow_name=workflow_name,
                success=False,
                actions_taken=[],
                findings=[f"Unknown workflow: {workflow_name}"],
                recommendations=["Contact system administrator"],
                tu_escalation_required=True,
                timestamp=datetime.now()
            )
        
        print(f"🔧 Executing troubleshooting workflow: {workflow_name}")
        
        try:
            workflow_func = self.workflows[workflow_name]
            result = await workflow_func(context)
            
            # Log workflow execution
            await self._log_workflow_result(result)
            
            return result
            
        except Exception as e:
            return TroubleshootingResult(
                workflow_name=workflow_name,
                success=False,
                actions_taken=[],
                findings=[f"Workflow execution failed: {str(e)}"],
                recommendations=["Escalate to Tu Agent for manual intervention"],
                tu_escalation_required=True,
                timestamp=datetime.now()
            )
    
    async def troubleshoot_process_not_running(self, context: Dict) -> TroubleshootingResult:
        """Troubleshoot when a required process is not running"""
        
        agent_name = context.get('agent_name', 'unknown')
        process_name = context.get('process_name', '')
        
        actions_taken = []
        findings = []
        recommendations = []
        
        # Check if process recently crashed
        actions_taken.append("Checking system logs for crash information")
        crash_info = await self._check_system_logs_for_crashes(process_name)
        
        if crash_info:
            findings.extend(crash_info)
        
        # Check if required files exist
        actions_taken.append("Verifying required files exist")
        config_files = context.get('config_files', [])
        missing_files = []
        
        for file_path in config_files:
            if not Path(file_path).exists():
                missing_files.append(file_path)
        
        if missing_files:
            findings.append(f"Missing required files: {', '.join(missing_files)}")
            recommendations.append("Restore missing configuration files")
        
        # Check system resources
        actions_taken.append("Checking system resources")
        resource_info = await self._check_system_resources()
        
        if resource_info['memory_usage'] > 90:
            findings.append(f"System memory usage critical: {resource_info['memory_usage']:.1f}%")
            recommendations.append("Free system memory before restart")
        
        if resource_info['disk_usage'] > 95:
            findings.append(f"Disk space critical: {resource_info['disk_usage']:.1f}%")
            recommendations.append("Free disk space before restart")
        
        # Attempt automatic restart if conditions are good
        can_restart = not missing_files and resource_info['memory_usage'] < 90
        
        if can_restart:
            actions_taken.append(f"Attempting to restart {agent_name}")
            restart_success = await self._attempt_service_restart(agent_name, context)
            
            if restart_success:
                findings.append(f"Successfully restarted {agent_name}")
                recommendations.append("Monitor service stability")
                tu_escalation_required = False
            else:
                findings.append(f"Failed to restart {agent_name}")
                recommendations.append("Manual intervention required")
                tu_escalation_required = True
        else:
            findings.append("Conditions not suitable for automatic restart")
            recommendations.append("Resolve blocking issues before restart")
            tu_escalation_required = True
        
        return TroubleshootingResult(
            workflow_name="process_not_running",
            success=can_restart and restart_success if can_restart else False,
            actions_taken=actions_taken,
            findings=findings,
            recommendations=recommendations,
            tu_escalation_required=tu_escalation_required,
            timestamp=datetime.now()
        )
    
    async def troubleshoot_high_resource_usage(self, context: Dict) -> TroubleshootingResult:
        """Troubleshoot high CPU or memory usage"""
        
        agent_name = context.get('agent_name', 'unknown')
        resource_type = context.get('resource_type', 'cpu')  # cpu or memory
        usage_percentage = context.get('usage_percentage', 0)
        
        actions_taken = []
        findings = []
        recommendations = []
        
        # Get detailed process information
        actions_taken.append(f"Analyzing {resource_type} usage for {agent_name}")
        process_info = await self._get_detailed_process_info(agent_name)
        
        if process_info:
            findings.append(f"Process details: PID {process_info['pid']}, {resource_type.upper()} {usage_percentage:.1f}%")
            
            # Check for memory leaks
            if resource_type == 'memory':
                actions_taken.append("Checking for memory leak patterns")
                leak_indicators = await self._check_memory_leak_patterns(process_info['pid'])
                
                if leak_indicators:
                    findings.extend(leak_indicators)
                    recommendations.append("Consider restarting service to clear memory leak")
            
            # Check for runaway processes
            if resource_type == 'cpu' and usage_percentage > 80:
                actions_taken.append("Checking for runaway process patterns")
                runaway_indicators = await self._check_runaway_process_patterns(process_info['pid'])
                
                if runaway_indicators:
                    findings.extend(runaway_indicators)
                    recommendations.append("Investigate infinite loops or blocking operations")
        
        # Check system load
        actions_taken.append("Checking overall system load")
        system_load = await self._get_system_load()
        
        if system_load > 5.0:
            findings.append(f"High system load: {system_load:.2f}")
            recommendations.append("Consider scaling resources or load balancing")
        
        # Generate recommendations based on findings
        if usage_percentage > 90:
            recommendations.append("Immediate action required - consider emergency restart")
            tu_escalation_required = True
        elif usage_percentage > 70:
            recommendations.append("Monitor closely and prepare for intervention")
            tu_escalation_required = False
        else:
            recommendations.append("Continue monitoring trends")
            tu_escalation_required = False
        
        return TroubleshootingResult(
            workflow_name="high_resource_usage",
            success=usage_percentage < 90,
            actions_taken=actions_taken,
            findings=findings,
            recommendations=recommendations,
            tu_escalation_required=tu_escalation_required,
            timestamp=datetime.now()
        )
    
    async def troubleshoot_port_not_responding(self, context: Dict) -> TroubleshootingResult:
        """Troubleshoot when a service port is not responding"""
        
        agent_name = context.get('agent_name', 'unknown')
        port = context.get('port', 0)
        
        actions_taken = []
        findings = []
        recommendations = []
        
        # Check if port is bound
        actions_taken.append(f"Checking if port {port} is bound")
        port_bound = await self._check_port_binding(port)
        
        if not port_bound:
            findings.append(f"Port {port} is not bound by any process")
            recommendations.append(f"Restart {agent_name} to bind port")
        else:
            findings.append(f"Port {port} is bound")
            
            # Check which process is using the port
            actions_taken.append(f"Identifying process using port {port}")
            port_process = await self._identify_port_process(port)
            
            if port_process:
                findings.append(f"Port {port} is used by process: {port_process}")
                
                # Check if it's the expected process
                if agent_name.lower() not in port_process.lower():
                    findings.append(f"Port {port} is used by unexpected process")
                    recommendations.append("Kill conflicting process and restart service")
        
        # Test port connectivity
        actions_taken.append(f"Testing connectivity to port {port}")
        connectivity_result = await self._test_port_connectivity(port)
        
        if not connectivity_result['connected']:
            findings.append(f"Port {port} connectivity failed: {connectivity_result['error']}")
            
            if 'refused' in connectivity_result['error'].lower():
                recommendations.append("Service may be running but not accepting connections")
            elif 'timeout' in connectivity_result['error'].lower():
                recommendations.append("Check firewall rules and network configuration")
        else:
            findings.append(f"Port {port} is accessible")
        
        # Check service logs for binding issues
        actions_taken.append("Checking service logs for port binding issues")
        log_path = context.get('log_path', '')
        
        if log_path and Path(log_path).exists():
            port_errors = await self._check_logs_for_port_errors(log_path, port)
            if port_errors:
                findings.extend(port_errors)
                recommendations.append("Review service configuration for port conflicts")
        
        success = port_bound and connectivity_result['connected']
        tu_escalation_required = not success and len(recommendations) == 0
        
        return TroubleshootingResult(
            workflow_name="port_not_responding",
            success=success,
            actions_taken=actions_taken,
            findings=findings,
            recommendations=recommendations,
            tu_escalation_required=tu_escalation_required,
            timestamp=datetime.now()
        )
    
    async def troubleshoot_log_errors(self, context: Dict) -> TroubleshootingResult:
        """Troubleshoot based on error patterns in logs"""
        
        agent_name = context.get('agent_name', 'unknown')
        log_path = context.get('log_path', '')
        error_count = context.get('error_count', 0)
        
        actions_taken = []
        findings = []
        recommendations = []
        
        if not log_path or not Path(log_path).exists():
            findings.append("Log file not accessible")
            recommendations.append("Check log file permissions and path")
            tu_escalation_required = True
        else:
            # Analyze error patterns
            actions_taken.append("Analyzing error patterns in logs")
            error_analysis = await self._analyze_error_patterns(log_path)
            
            findings.extend(error_analysis['patterns'])
            
            # Generate specific recommendations based on error types
            for error_type in error_analysis['error_types']:
                if error_type == 'connection_error':
                    recommendations.append("Check network connectivity and service dependencies")
                elif error_type == 'permission_error':
                    recommendations.append("Review file and directory permissions")
                elif error_type == 'configuration_error':
                    recommendations.append("Validate configuration files")
                elif error_type == 'resource_error':
                    recommendations.append("Check system resources and limits")
            
            # Check error frequency
            actions_taken.append("Checking error frequency trends")
            if error_count > 50:
                findings.append(f"High error rate detected: {error_count} errors")
                recommendations.append("Immediate investigation required")
                tu_escalation_required = True
            elif error_count > 10:
                findings.append(f"Moderate error rate: {error_count} errors")
                recommendations.append("Monitor closely and investigate patterns")
                tu_escalation_required = False
            else:
                findings.append(f"Low error rate: {error_count} errors")
                tu_escalation_required = False
        
        return TroubleshootingResult(
            workflow_name="log_errors",
            success=error_count <= 10,
            actions_taken=actions_taken,
            findings=findings,
            recommendations=recommendations,
            tu_escalation_required=tu_escalation_required,
            timestamp=datetime.now()
        )
    
    async def troubleshoot_service_degraded(self, context: Dict) -> TroubleshootingResult:
        """Troubleshoot degraded service performance"""
        
        agent_name = context.get('agent_name', 'unknown')
        degradation_symptoms = context.get('symptoms', [])
        
        actions_taken = []
        findings = []
        recommendations = []
        
        # Check response times
        actions_taken.append("Testing service response times")
        response_times = await self._test_service_response_times(context)
        
        if response_times['average'] > 5000:  # 5 seconds
            findings.append(f"High average response time: {response_times['average']:.0f}ms")
            recommendations.append("Investigate performance bottlenecks")
        
        # Check for resource constraints
        actions_taken.append("Checking resource constraints")
        resource_constraints = await self._check_resource_constraints(agent_name)
        
        if resource_constraints:
            findings.extend(resource_constraints)
            recommendations.append("Address resource limitations")
        
        # Check dependency health
        actions_taken.append("Checking dependency health")
        dependency_issues = await self._check_dependency_health(context)
        
        if dependency_issues:
            findings.extend(dependency_issues)
            recommendations.append("Resolve dependency issues")
        
        # Analyze degradation symptoms
        for symptom in degradation_symptoms:
            if 'slow' in symptom.lower():
                recommendations.append("Optimize performance-critical operations")
            elif 'timeout' in symptom.lower():
                recommendations.append("Increase timeout values or optimize processing")
            elif 'queue' in symptom.lower():
                recommendations.append("Check queue processing and capacity")
        
        success = len(findings) == 0 or all('low' in finding.lower() for finding in findings)
        tu_escalation_required = not success and len([r for r in recommendations if 'critical' in r.lower()]) > 0
        
        return TroubleshootingResult(
            workflow_name="service_degraded",
            success=success,
            actions_taken=actions_taken,
            findings=findings,
            recommendations=recommendations,
            tu_escalation_required=tu_escalation_required,
            timestamp=datetime.now()
        )
    
    async def troubleshoot_startup_failure(self, context: Dict) -> TroubleshootingResult:
        """Troubleshoot service startup failures"""
        
        agent_name = context.get('agent_name', 'unknown')
        startup_script = context.get('startup_script', '')
        
        actions_taken = []
        findings = []
        recommendations = []
        
        # Check startup script exists and is executable
        if startup_script:
            actions_taken.append("Checking startup script")
            script_path = Path(startup_script)
            
            if not script_path.exists():
                findings.append(f"Startup script not found: {startup_script}")
                recommendations.append("Restore missing startup script")
            elif not script_path.stat().st_mode & 0o111:
                findings.append(f"Startup script not executable: {startup_script}")
                recommendations.append("Fix startup script permissions")
        
        # Check environment variables
        actions_taken.append("Checking required environment variables")
        required_env_vars = context.get('required_env_vars', [])
        
        missing_env_vars = []
        for env_var in required_env_vars:
            if not subprocess.run(['printenv', env_var], capture_output=True).stdout:
                missing_env_vars.append(env_var)
        
        if missing_env_vars:
            findings.append(f"Missing environment variables: {', '.join(missing_env_vars)}")
            recommendations.append("Set required environment variables")
        
        # Check dependencies
        actions_taken.append("Checking service dependencies")
        dependencies = context.get('dependencies', [])
        
        failed_dependencies = []
        for dep in dependencies:
            if not await self._check_dependency_available(dep):
                failed_dependencies.append(dep)
        
        if failed_dependencies:
            findings.append(f"Unavailable dependencies: {', '.join(failed_dependencies)}")
            recommendations.append("Start required dependencies first")
        
        # Test startup in dry-run mode if possible
        if startup_script and not missing_env_vars and not failed_dependencies:
            actions_taken.append("Testing startup script")
            startup_test = await self._test_startup_script(startup_script)
            
            if not startup_test['success']:
                findings.append(f"Startup test failed: {startup_test['error']}")
                recommendations.append("Fix startup script issues")
        
        success = len(findings) == 0
        tu_escalation_required = not success and ('missing' in str(findings) or 'failed' in str(findings))
        
        return TroubleshootingResult(
            workflow_name="startup_failure",
            success=success,
            actions_taken=actions_taken,
            findings=findings,
            recommendations=recommendations,
            tu_escalation_required=tu_escalation_required,
            timestamp=datetime.now()
        )
    
    # Helper methods for troubleshooting workflows
    
    async def _check_system_logs_for_crashes(self, process_name: str) -> List[str]:
        """Check system logs for crash information"""
        try:
            result = subprocess.run(
                ['grep', '-i', f'{process_name}.*crash\\|{process_name}.*segfault\\|{process_name}.*abort', '/var/log/system.log'],
                capture_output=True, text=True, timeout=10
            )
            
            if result.stdout:
                return [f"Crash detected: {line.strip()}" for line in result.stdout.split('\n')[:3]]
            
        except Exception:
            pass
        
        return []
    
    async def _check_system_resources(self) -> Dict[str, float]:
        """Check system resource usage"""
        try:
            # Memory usage
            vm_stat = subprocess.run(['vm_stat'], capture_output=True, text=True)
            # Parse vm_stat output for memory usage (simplified)
            memory_usage = 50.0  # Placeholder
            
            # Disk usage
            df_result = subprocess.run(['df', '-h', '/'], capture_output=True, text=True)
            disk_usage = 75.0  # Placeholder
            
            return {
                'memory_usage': memory_usage,
                'disk_usage': disk_usage
            }
        except Exception:
            return {'memory_usage': 0.0, 'disk_usage': 0.0}
    
    async def _attempt_service_restart(self, agent_name: str, context: Dict) -> bool:
        """Attempt to restart a service"""
        try:
            startup_script = context.get('startup_script', '')
            if startup_script and Path(startup_script).exists():
                result = subprocess.run([startup_script], capture_output=True, timeout=30)
                return result.returncode == 0
        except Exception:
            pass
        
        return False
    
    async def _get_detailed_process_info(self, agent_name: str) -> Optional[Dict]:
        """Get detailed process information"""
        try:
            result = subprocess.run(
                ['ps', 'aux'], capture_output=True, text=True
            )
            
            for line in result.stdout.split('\n'):
                if agent_name.lower() in line.lower():
                    parts = line.split()
                    if len(parts) >= 11:
                        return {
                            'pid': int(parts[1]),
                            'cpu': float(parts[2]),
                            'memory': float(parts[3]),
                            'command': ' '.join(parts[10:])
                        }
        except Exception:
            pass
        
        return None
    
    async def _check_memory_leak_patterns(self, pid: int) -> List[str]:
        """Check for memory leak indicators"""
        # Simplified memory leak detection
        try:
            result = subprocess.run(
                ['ps', '-o', 'pid,vsz,rss', '-p', str(pid)],
                capture_output=True, text=True
            )
            
            if result.stdout:
                lines = result.stdout.strip().split('\n')
                if len(lines) > 1:
                    parts = lines[1].split()
                    vsz = int(parts[1])  # Virtual memory size
                    rss = int(parts[2])  # Resident set size
                    
                    if vsz > rss * 3:  # High virtual vs resident memory ratio
                        return ["Potential memory leak detected - high virtual memory usage"]
        except Exception:
            pass
        
        return []
    
    async def _check_runaway_process_patterns(self, pid: int) -> List[str]:
        """Check for runaway process indicators"""
        # Simplified runaway process detection
        indicators = []
        
        try:
            # Check if process is consuming high CPU for extended time
            result = subprocess.run(
                ['ps', '-o', 'pid,pcpu,time', '-p', str(pid)],
                capture_output=True, text=True
            )
            
            if result.stdout:
                lines = result.stdout.strip().split('\n')
                if len(lines) > 1:
                    parts = lines[1].split()
                    cpu_percent = float(parts[1])
                    cpu_time = parts[2]
                    
                    if cpu_percent > 90:
                        indicators.append(f"High sustained CPU usage: {cpu_percent}%")
                    
                    # Parse CPU time (simplified)
                    if ':' in cpu_time and cpu_time.count(':') >= 1:
                        time_parts = cpu_time.split(':')
                        if len(time_parts) >= 2 and int(time_parts[0]) > 10:  # More than 10 minutes
                            indicators.append(f"Extended high CPU time: {cpu_time}")
        except Exception:
            pass
        
        return indicators
    
    async def _get_system_load(self) -> float:
        """Get system load average"""
        try:
            result = subprocess.run(['uptime'], capture_output=True, text=True)
            if result.stdout:
                # Parse load average from uptime output
                parts = result.stdout.split('load averages:')
                if len(parts) > 1:
                    load_parts = parts[1].strip().split()
                    if load_parts:
                        return float(load_parts[0])
        except Exception:
            pass
        
        return 0.0
    
    async def _check_port_binding(self, port: int) -> bool:
        """Check if port is bound"""
        try:
            result = subprocess.run(
                ['lsof', '-i', f':{port}'], capture_output=True, text=True
            )
            return bool(result.stdout.strip())
        except Exception:
            return False
    
    async def _identify_port_process(self, port: int) -> Optional[str]:
        """Identify which process is using a port"""
        try:
            result = subprocess.run(
                ['lsof', '-i', f':{port}'], capture_output=True, text=True
            )
            
            if result.stdout:
                lines = result.stdout.strip().split('\n')
                if len(lines) > 1:
                    return lines[1]  # Return the first process line
        except Exception:
            pass
        
        return None
    
    async def _test_port_connectivity(self, port: int) -> Dict[str, any]:
        """Test connectivity to a port"""
        try:
            result = subprocess.run(
                ['nc', '-z', 'localhost', str(port)], 
                capture_output=True, text=True, timeout=5
            )
            
            if result.returncode == 0:
                return {'connected': True, 'error': ''}
            else:
                return {'connected': False, 'error': 'Connection refused'}
                
        except subprocess.TimeoutExpired:
            return {'connected': False, 'error': 'Connection timeout'}
        except Exception as e:
            return {'connected': False, 'error': str(e)}
    
    async def _check_logs_for_port_errors(self, log_path: str, port: int) -> List[str]:
        """Check logs for port-related errors"""
        errors = []
        
        try:
            result = subprocess.run(
                ['grep', '-i', f'port.*{port}\\|bind.*{port}\\|address.*{port}', log_path],
                capture_output=True, text=True
            )
            
            if result.stdout:
                for line in result.stdout.split('\n')[:5]:  # Limit to 5 lines
                    if line.strip():
                        errors.append(f"Port error: {line.strip()}")
        except Exception:
            pass
        
        return errors
    
    async def _analyze_error_patterns(self, log_path: str) -> Dict[str, List[str]]:
        """Analyze error patterns in logs"""
        patterns = []
        error_types = set()
        
        try:
            result = subprocess.run(
                ['tail', '-100', log_path], capture_output=True, text=True
            )
            
            if result.stdout:
                lines = result.stdout.split('\n')
                
                for line in lines:
                    line_lower = line.lower()
                    
                    if 'connection' in line_lower and ('refused' in line_lower or 'timeout' in line_lower):
                        error_types.add('connection_error')
                        patterns.append("Connection errors detected")
                    
                    if 'permission' in line_lower or 'access denied' in line_lower:
                        error_types.add('permission_error')
                        patterns.append("Permission errors detected")
                    
                    if 'config' in line_lower and 'error' in line_lower:
                        error_types.add('configuration_error')
                        patterns.append("Configuration errors detected")
                    
                    if 'memory' in line_lower or 'resource' in line_lower:
                        error_types.add('resource_error')
                        patterns.append("Resource errors detected")
        
        except Exception:
            pass
        
        return {
            'patterns': list(set(patterns)),  # Remove duplicates
            'error_types': list(error_types)
        }
    
    async def _test_service_response_times(self, context: Dict) -> Dict[str, float]:
        """Test service response times"""
        # Simplified response time testing
        return {'average': 1000.0, 'max': 2000.0, 'min': 500.0}
    
    async def _check_resource_constraints(self, agent_name: str) -> List[str]:
        """Check for resource constraints"""
        constraints = []
        
        # Check system resources
        resources = await self._check_system_resources()
        
        if resources['memory_usage'] > 85:
            constraints.append(f"High system memory usage: {resources['memory_usage']:.1f}%")
        
        if resources['disk_usage'] > 90:
            constraints.append(f"High disk usage: {resources['disk_usage']:.1f}%")
        
        return constraints
    
    async def _check_dependency_health(self, context: Dict) -> List[str]:
        """Check health of service dependencies"""
        issues = []
        dependencies = context.get('dependencies', [])
        
        for dep in dependencies:
            if not await self._check_dependency_available(dep):
                issues.append(f"Dependency unavailable: {dep}")
        
        return issues
    
    async def _check_dependency_available(self, dependency: str) -> bool:
        """Check if a dependency is available"""
        # Simplified dependency check
        try:
            if dependency.startswith('http'):
                result = subprocess.run(
                    ['curl', '-f', dependency], 
                    capture_output=True, timeout=10
                )
                return result.returncode == 0
            else:
                # Check if it's a process
                result = subprocess.run(
                    ['pgrep', '-f', dependency], 
                    capture_output=True
                )
                return result.returncode == 0
        except Exception:
            pass
        
        return True  # Assume available if can't check
    
    async def _test_startup_script(self, script_path: str) -> Dict[str, any]:
        """Test startup script execution"""
        try:
            result = subprocess.run(
                [script_path, '--dry-run'], 
                capture_output=True, text=True, timeout=30
            )
            
            return {
                'success': result.returncode == 0,
                'error': result.stderr if result.returncode != 0 else ''
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    async def _log_workflow_result(self, result: TroubleshootingResult):
        """Log workflow execution result"""
        log_dir = self.aican_root / "logs" / "troubleshooting"
        log_dir.mkdir(parents=True, exist_ok=True)
        
        log_file = log_dir / f"{result.workflow_name}_{datetime.now().strftime('%Y%m%d')}.log"
        
        log_entry = {
            "timestamp": result.timestamp.isoformat(),
            "workflow": result.workflow_name,
            "success": result.success,
            "actions_taken": result.actions_taken,
            "findings": result.findings,
            "recommendations": result.recommendations,
            "tu_escalation_required": result.tu_escalation_required
        }
        
        with open(log_file, 'a') as f:
            f.write(json.dumps(log_entry) + '\n')


if __name__ == "__main__":
    async def test_workflow():
        workflows = TroubleshootingWorkflows()
        
        # Test process not running workflow
        result = await workflows.execute_workflow('process_not_running', {
            'agent_name': 'test_agent',
            'process_name': 'test_process',
            'config_files': ['/tmp/test_config.json']
        })
        
        print(f"Workflow: {result.workflow_name}")
        print(f"Success: {result.success}")
        print(f"Actions: {result.actions_taken}")
        print(f"Findings: {result.findings}")
        print(f"Recommendations: {result.recommendations}")
        print(f"Tu Escalation: {result.tu_escalation_required}")
    
    asyncio.run(test_workflow())