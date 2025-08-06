#!/usr/bin/env python3
"""
Automated Verification Agents System
Implements specialized agents for continuous deployment verification and monitoring.
"""

import asyncio
import json
import logging
import subprocess
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable
import traceback

@dataclass
class VerificationAlert:
    """Represents a verification alert."""
    severity: str  # critical, high, medium, low
    component: str
    issue: str
    timestamp: datetime
    details: str
    suggested_action: str
    correlation_id: str

@dataclass
class VerificationMetrics:
    """Metrics for verification performance."""
    total_checks: int
    passed_checks: int
    failed_checks: int
    success_rate: float
    avg_check_duration: float
    last_check_time: datetime

class BaseVerificationAgent(ABC):
    """Base class for all verification agents."""
    
    def __init__(self, name: str, check_interval: int = 300):
        self.name = name
        self.check_interval = check_interval
        self.logger = self._setup_logging()
        self.running = False
        self.metrics = VerificationMetrics(0, 0, 0, 0.0, 0.0, datetime.now())
        self.alerts: List[VerificationAlert] = []
        
    def _setup_logging(self) -> logging.Logger:
        """Setup logging for the agent."""
        logger = logging.getLogger(f"VerificationAgent.{self.name}")
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                f'%(asctime)s - {self.name} - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            
        return logger
    
    @abstractmethod
    async def perform_check(self) -> Dict[str, Any]:
        """Perform the verification check."""
        pass
    
    async def create_alert(self, severity: str, component: str, issue: str, 
                          details: str, suggested_action: str) -> VerificationAlert:
        """Create a verification alert."""
        alert = VerificationAlert(
            severity=severity,
            component=component,
            issue=issue,
            timestamp=datetime.now(),
            details=details,
            suggested_action=suggested_action,
            correlation_id=f"{self.name}_{int(time.time())}"
        )
        
        self.alerts.append(alert)
        self.logger.warning(f"ALERT [{severity}] {component}: {issue}")
        
        return alert
    
    async def run_continuous_monitoring(self):
        """Run continuous monitoring."""
        self.running = True
        self.logger.info(f"Starting continuous monitoring (interval: {self.check_interval}s)")
        
        while self.running:
            try:
                start_time = time.time()
                result = await self.perform_check()
                duration = time.time() - start_time
                
                # Update metrics
                self.metrics.total_checks += 1
                if result.get('success', False):
                    self.metrics.passed_checks += 1
                else:
                    self.metrics.failed_checks += 1
                
                self.metrics.success_rate = (self.metrics.passed_checks / self.metrics.total_checks) * 100
                self.metrics.avg_check_duration = (
                    (self.metrics.avg_check_duration * (self.metrics.total_checks - 1) + duration) / 
                    self.metrics.total_checks
                )
                self.metrics.last_check_time = datetime.now()
                
                # Wait for next check
                await asyncio.sleep(self.check_interval)
                
            except Exception as e:
                self.logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute before retrying
    
    def stop_monitoring(self):
        """Stop continuous monitoring."""
        self.running = False
        self.logger.info("Stopping continuous monitoring")

class ImportVerificationAgent(BaseVerificationAgent):
    """Agent that continuously verifies module imports."""
    
    def __init__(self):
        super().__init__("ImportVerification", check_interval=120)  # Check every 2 minutes
        self.critical_modules = [
            "aican.agents.production_code_agent",
            "aican.agents.production_security_fixer", 
            "aican.agents.production_code_improver",
            "aican.orchestrator.core",
            "deploy_production_core",
            "production_monitor"
        ]
    
    async def perform_check(self) -> Dict[str, Any]:
        """Check if all critical modules can be imported."""
        self.logger.info("Performing import verification check...")
        
        failed_imports = []
        successful_imports = []
        
        for module_name in self.critical_modules:
            try:
                if module_name.startswith("aican."):
                    # Try direct import
                    result = subprocess.run([
                        "python3", "-c", f"import {module_name}; print('SUCCESS')"
                    ], capture_output=True, text=True, timeout=10)
                    
                    if result.returncode == 0:
                        successful_imports.append(module_name)
                    else:
                        failed_imports.append({
                            'module': module_name,
                            'error': result.stderr.strip()
                        })
                else:
                    # Try standalone module import
                    result = subprocess.run([
                        "python3", "-c", f"exec(open('{module_name}.py').read()); print('SUCCESS')"
                    ], capture_output=True, text=True, timeout=10)
                    
                    if result.returncode == 0:
                        successful_imports.append(module_name)
                    else:
                        failed_imports.append({
                            'module': module_name,
                            'error': result.stderr.strip()
                        })
                        
            except Exception as e:
                failed_imports.append({
                    'module': module_name,
                    'error': str(e)
                })
        
        success = len(failed_imports) == 0
        
        if not success:
            for failure in failed_imports:
                await self.create_alert(
                    severity="critical",
                    component=failure['module'],
                    issue="Module import failure",
                    details=failure['error'],
                    suggested_action=f"Fix import issues in {failure['module']}"
                )
        
        return {
            'success': success,
            'successful_imports': successful_imports,
            'failed_imports': failed_imports,
            'total_modules': len(self.critical_modules)
        }

class SyntaxVerificationAgent(BaseVerificationAgent):
    """Agent that continuously verifies Python syntax."""
    
    def __init__(self):
        super().__init__("SyntaxVerification", check_interval=180)  # Check every 3 minutes
        self.critical_files = [
            "aican/agents/execution_agent.py",
            "aican/orchestrator/core.py", 
            "deploy_production_core.py",
            "production_monitor.py",
            "comprehensive_accuracy_test.py"
        ]
    
    async def perform_check(self) -> Dict[str, Any]:
        """Check syntax of critical Python files."""
        self.logger.info("Performing syntax verification check...")
        
        syntax_errors = []
        valid_files = []
        
        for file_path in self.critical_files:
            full_path = Path(file_path)
            
            if not full_path.exists():
                syntax_errors.append({
                    'file': file_path,
                    'error': 'File does not exist'
                })
                continue
            
            try:
                result = subprocess.run([
                    "python3", "-m", "py_compile", str(full_path)
                ], capture_output=True, text=True, timeout=30)
                
                if result.returncode == 0:
                    valid_files.append(file_path)
                else:
                    syntax_errors.append({
                        'file': file_path,
                        'error': result.stderr.strip()
                    })
                    
            except Exception as e:
                syntax_errors.append({
                    'file': file_path,
                    'error': str(e)
                })
        
        success = len(syntax_errors) == 0
        
        if not success:
            for error in syntax_errors:
                await self.create_alert(
                    severity="high",
                    component=error['file'],
                    issue="Python syntax error",
                    details=error['error'],
                    suggested_action=f"Fix syntax errors in {error['file']}"
                )
        
        return {
            'success': success,
            'valid_files': valid_files,
            'syntax_errors': syntax_errors,
            'total_files': len(self.critical_files)
        }

class RuntimeVerificationAgent(BaseVerificationAgent):
    """Agent that continuously verifies runtime functionality."""
    
    def __init__(self):
        super().__init__("RuntimeVerification", check_interval=240)  # Check every 4 minutes
    
    async def perform_check(self) -> Dict[str, Any]:
        """Check runtime functionality of critical components."""
        self.logger.info("Performing runtime verification check...")
        
        runtime_tests = [
            {
                'name': 'aican_basic_import',
                'command': 'python3 -c "import aican; print(\'AICAN_OK\')"',
                'expected_output': 'AICAN_OK'
            },
            {
                'name': 'orchestrator_creation',
                'command': 'python3 -c "from aican.orchestrator.core import AiCanOrchestrator; o = AiCanOrchestrator(); print(\'ORCHESTRATOR_OK\')"',
                'expected_output': 'ORCHESTRATOR_OK'
            }
        ]
        
        passed_tests = []
        failed_tests = []
        
        for test in runtime_tests:
            try:
                result = subprocess.run(
                    test['command'], 
                    shell=True, 
                    capture_output=True, 
                    text=True, 
                    timeout=30
                )
                
                if result.returncode == 0 and test['expected_output'] in result.stdout:
                    passed_tests.append(test['name'])
                else:
                    failed_tests.append({
                        'test': test['name'],
                        'error': result.stderr.strip() or result.stdout.strip(),
                        'return_code': result.returncode
                    })
                    
            except Exception as e:
                failed_tests.append({
                    'test': test['name'],
                    'error': str(e),
                    'return_code': -1
                })
        
        success = len(failed_tests) == 0
        
        if not success:
            for failure in failed_tests:
                await self.create_alert(
                    severity="critical",
                    component=failure['test'],
                    issue="Runtime execution failure",
                    details=failure['error'],
                    suggested_action=f"Debug runtime issues in {failure['test']}"
                )
        
        return {
            'success': success,
            'passed_tests': passed_tests,
            'failed_tests': failed_tests,
            'total_tests': len(runtime_tests)
        }

class DeploymentStatusAgent(BaseVerificationAgent):
    """Agent that monitors and corrects deployment status reporting."""
    
    def __init__(self):
        super().__init__("DeploymentStatus", check_interval=60)  # Check every minute
        self.status_files = [
            "data/production_status.json",
            "ground_truth_deployment_status.json"
        ]
    
    async def perform_check(self) -> Dict[str, Any]:
        """Check and correct deployment status."""
        self.logger.info("Performing deployment status verification...")
        
        # Run quick ground truth check
        try:
            result = subprocess.run([
                "python3", "-c", 
                """
import importlib.util
critical_modules = ['aican.agents.production_code_agent', 'aican.orchestrator.core']
failures = 0
for module in critical_modules:
    try:
        spec = importlib.util.find_spec(module)
        if spec is None:
            failures += 1
    except:
        failures += 1
print(f'FAILURES:{failures}')
                """
            ], capture_output=True, text=True, timeout=15)
            
            failures = 0
            if result.returncode == 0 and 'FAILURES:' in result.stdout:
                failures = int(result.stdout.split('FAILURES:')[1].strip())
            else:
                failures = 999  # Assume failure if can't determine
                
        except Exception as e:
            failures = 999
            self.logger.error(f"Error in status check: {e}")
        
        # Determine correct status
        if failures == 0:
            correct_status = {
                "deployment_status": "VERIFIED_OPERATIONAL",
                "system_status": "operational",
                "ground_truth_validated": True,
                "last_verification": datetime.now().isoformat()
            }
            success = True
        else:
            correct_status = {
                "deployment_status": "FAILED_VERIFICATION", 
                "system_status": "non_operational",
                "ground_truth_validated": False,
                "critical_failures": failures,
                "last_verification": datetime.now().isoformat()
            }
            success = False
        
        # Update status files
        try:
            status_file = Path("ground_truth_deployment_status.json")
            with open(status_file, 'w') as f:
                json.dump(correct_status, f, indent=2)
        except Exception as e:
            self.logger.error(f"Failed to update status file: {e}")
        
        if not success:
            await self.create_alert(
                severity="critical",
                component="deployment_status",
                issue=f"Deployment verification failed with {failures} critical failures",
                details="Ground truth verification detected non-operational system",
                suggested_action="Run full verification and fix critical module issues"
            )
        
        return {
            'success': success,
            'correct_status': correct_status,
            'critical_failures': failures
        }

class VerificationOrchestrator:
    """Orchestrates all verification agents."""
    
    def __init__(self):
        self.agents = [
            ImportVerificationAgent(),
            SyntaxVerificationAgent(), 
            RuntimeVerificationAgent(),
            DeploymentStatusAgent()
        ]
        self.logger = logging.getLogger("VerificationOrchestrator")
        self.running = False
        
    async def start_all_agents(self):
        """Start all verification agents."""
        self.running = True
        self.logger.info("Starting all verification agents...")
        
        tasks = []
        for agent in self.agents:
            task = asyncio.create_task(agent.run_continuous_monitoring())
            tasks.append(task)
            self.logger.info(f"Started {agent.name} agent")
        
        # Start alert monitoring
        alert_task = asyncio.create_task(self.monitor_alerts())
        tasks.append(alert_task)
        
        try:
            await asyncio.gather(*tasks)
        except KeyboardInterrupt:
            self.logger.info("Received shutdown signal")
            await self.stop_all_agents()
    
    async def stop_all_agents(self):
        """Stop all verification agents."""
        self.running = False
        self.logger.info("Stopping all verification agents...")
        
        for agent in self.agents:
            agent.stop_monitoring()
            self.logger.info(f"Stopped {agent.name} agent")
    
    async def monitor_alerts(self):
        """Monitor and report alerts."""
        while self.running:
            try:
                critical_alerts = []
                high_alerts = []
                
                for agent in self.agents:
                    for alert in agent.alerts:
                        if alert.severity == "critical":
                            critical_alerts.append(alert)
                        elif alert.severity == "high":
                            high_alerts.append(alert)
                
                # Report summary every 5 minutes
                if len(critical_alerts) > 0 or len(high_alerts) > 0:
                    self.logger.warning(
                        f"ALERT SUMMARY: {len(critical_alerts)} critical, {len(high_alerts)} high severity alerts"
                    )
                
                # Save alerts to file
                all_alerts = []
                for agent in self.agents:
                    for alert in agent.alerts[-10:]:  # Last 10 alerts per agent
                        alert_dict = asdict(alert)
                        alert_dict['timestamp'] = alert.timestamp.isoformat()
                        alert_dict['agent'] = agent.name
                        all_alerts.append(alert_dict)
                
                with open("verification_alerts.json", "w") as f:
                    json.dump(all_alerts, f, indent=2)
                
                await asyncio.sleep(300)  # Check every 5 minutes
                
            except Exception as e:
                self.logger.error(f"Error in alert monitoring: {e}")
                await asyncio.sleep(60)
    
    def get_system_health_report(self) -> Dict[str, Any]:
        """Get comprehensive system health report."""
        report = {
            "timestamp": datetime.now().isoformat(),
            "overall_health": "healthy",
            "agents": {}
        }
        
        total_success_rate = 0
        agent_count = 0
        
        for agent in self.agents:
            agent_report = {
                "name": agent.name,
                "metrics": asdict(agent.metrics),
                "recent_alerts": len([a for a in agent.alerts if a.timestamp > datetime.now() - timedelta(hours=1)]),
                "status": "healthy" if agent.metrics.success_rate > 90 else "degraded"
            }
            
            # Convert datetime to string
            agent_report["metrics"]["last_check_time"] = agent.metrics.last_check_time.isoformat()
            
            report["agents"][agent.name] = agent_report
            total_success_rate += agent.metrics.success_rate
            agent_count += 1
        
        if agent_count > 0:
            overall_success_rate = total_success_rate / agent_count
            if overall_success_rate < 50:
                report["overall_health"] = "critical"
            elif overall_success_rate < 90:
                report["overall_health"] = "degraded"
        
        return report

async def main():
    """Main function to run verification agents."""
    orchestrator = VerificationOrchestrator()
    
    print("🚀 Starting Automated Verification Agents System")
    print("=" * 60)
    
    try:
        await orchestrator.start_all_agents()
    except KeyboardInterrupt:
        print("\n⏹️  Shutting down verification agents...")
        await orchestrator.stop_all_agents()
        print("✅ All agents stopped successfully")

if __name__ == "__main__":
    asyncio.run(main())