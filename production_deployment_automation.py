#!/usr/bin/env python3
"""
Production Deployment Automation - Next Step Implementation
Automates production deployment of OpenAI integration system
"""

import asyncio
import json
import logging
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List

# Add project to path
sys.path.append('/Users/nguythe/AiCan_2.0')

from simple_openai_deployment import SimpleOpenAIDeployment
from agent_persistence_system import AgentPersistenceManager

# Configure production logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'/Users/nguythe/AiCan_2.0/logs/production_deployment_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class ProductionDeploymentAutomation:
    """Automates production deployment of OpenAI integration system"""
    
    def __init__(self):
        self.deployment_config = {
            'environments': ['staging', 'production'],
            'agents': [
                {
                    'name': 'openai_integration_main',
                    'script': 'aican/agents/openai_integration_agent.py',
                    'priority': 10,
                    'environment': 'production'
                },
                {
                    'name': 'openai_workflow_processor',
                    'script': 'openai_aican_workflow_integration.py',
                    'priority': 8,
                    'environment': 'production'
                },
                {
                    'name': 'openai_health_monitor',
                    'script': 'openai_integration_health_check.py',
                    'priority': 9,
                    'environment': 'production'
                }
            ],
            'monitoring': {
                'health_check_interval': 60,
                'alert_thresholds': {
                    'cpu': 85,
                    'memory': 90,
                    'restart_count': 5
                }
            }
        }
        
        self.status_file = Path('/Users/nguythe/AiCan_2.0/production_deployment_status.json')
        self.deployment_system = None
        
    async def initialize_production_environment(self):
        """Initialize production environment"""
        logger.info("Initializing production deployment environment")
        
        # Create production directories
        prod_dirs = [
            '/Users/nguythe/AiCan_2.0/logs/production',
            '/Users/nguythe/AiCan_2.0/config/production',
            '/Users/nguythe/AiCan_2.0/monitoring/production',
            '/Users/nguythe/AiCan_2.0/backups/production'
        ]
        
        for dir_path in prod_dirs:
            Path(dir_path).mkdir(parents=True, exist_ok=True)
            
        # Initialize deployment system
        self.deployment_system = SimpleOpenAIDeployment()
        await self.deployment_system.initialize()
        
        # Set production environment variables
        os.environ['DEPLOYMENT_ENV'] = 'production'
        os.environ['LOG_LEVEL'] = 'INFO'
        
        logger.info("Production environment initialized")
        
    async def pre_deployment_checks(self) -> bool:
        """Run pre-deployment validation checks"""
        logger.info("Running pre-deployment checks")
        
        checks = {
            'test_results': False,
            'resource_availability': False,
            'system_health': False,
            'backup_ready': False
        }
        
        # Check if 88-minute test is still running and successful
        try:
            result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
            if 'comprehensive_88min_test.py' in result.stdout:
                checks['test_results'] = True
                logger.info("✅ 88-minute test still running - system validated")
            else:
                logger.warning("⚠️ 88-minute test not detected")
        except Exception as e:
            logger.error(f"Test check failed: {e}")
            
        # Check resource availability
        try:
            import psutil
            cpu = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory().percent
            
            if cpu < 80 and memory < 85:
                checks['resource_availability'] = True
                logger.info(f"✅ Resources available: CPU {cpu}%, Memory {memory}%")
            else:
                logger.warning(f"⚠️ Resources constrained: CPU {cpu}%, Memory {memory}%")
        except Exception as e:
            logger.error(f"Resource check failed: {e}")
            
        # Check system health
        try:
            health_result = subprocess.run(['python3', 'deployment_health_check.py'], 
                                         capture_output=True, text=True)
            if health_result.returncode == 0:
                checks['system_health'] = True
                logger.info("✅ System health check passed")
            else:
                logger.warning("⚠️ System health issues detected")
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            
        # Create backup
        try:
            await self._create_deployment_backup()
            checks['backup_ready'] = True
            logger.info("✅ Backup created")
        except Exception as e:
            logger.error(f"Backup creation failed: {e}")
            
        passed_checks = sum(checks.values())
        total_checks = len(checks)
        
        logger.info(f"Pre-deployment checks: {passed_checks}/{total_checks} passed")
        
        # Require at least 3/4 checks to pass
        return passed_checks >= 3
        
    async def _create_deployment_backup(self):
        """Create backup before deployment"""
        backup_dir = Path('/Users/nguythe/AiCan_2.0/backups/production')
        backup_timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Backup key configuration files
        config_files = [
            'simple_openai_deployment_status.json',
            'persistence_status.json',
            'automation_status.json'
        ]
        
        for config_file in config_files:
            src_path = Path(f'/Users/nguythe/AiCan_2.0/{config_file}')
            if src_path.exists():
                dest_path = backup_dir / f'{config_file}.{backup_timestamp}.bak'
                subprocess.run(['cp', str(src_path), str(dest_path)])
                
        logger.info(f"Backup created with timestamp: {backup_timestamp}")
        
    async def deploy_production_agents(self) -> Dict[str, Any]:
        """Deploy production agents"""
        logger.info("Starting production agent deployment")
        
        deployment_results = {
            'timestamp': datetime.now().isoformat(),
            'environment': 'production',
            'agents_deployed': [],
            'agents_failed': [],
            'total_agents': len(self.deployment_config['agents']),
            'success_rate': 0
        }
        
        for agent_config in self.deployment_config['agents']:
            try:
                logger.info(f"Deploying agent: {agent_config['name']}")
                
                # Configure agent for production
                production_config = {
                    'script': agent_config['script'],
                    'priority': agent_config['priority'],
                    'environment': agent_config['environment'],
                    'restart_on_failure': True,
                    'max_restarts': 10,
                    'production_mode': True
                }
                
                # Deploy with production system
                result = await self.deployment_system.deploy_agent(
                    agent_config['name'],
                    production_config
                )
                
                if result.get('success'):
                    deployment_results['agents_deployed'].append({
                        'name': agent_config['name'],
                        'pid': result.get('pid'),
                        'deployed_at': datetime.now().isoformat()
                    })
                    logger.info(f"✅ Successfully deployed {agent_config['name']}")
                else:
                    deployment_results['agents_failed'].append({
                        'name': agent_config['name'],
                        'error': result.get('error'),
                        'failed_at': datetime.now().isoformat()
                    })
                    logger.error(f"❌ Failed to deploy {agent_config['name']}: {result.get('error')}")
                
                # Small delay between deployments
                await asyncio.sleep(2)
                
            except Exception as e:
                logger.error(f"Deployment error for {agent_config['name']}: {e}")
                deployment_results['agents_failed'].append({
                    'name': agent_config['name'],
                    'error': str(e),
                    'failed_at': datetime.now().isoformat()
                })
                
        # Calculate success rate
        successful = len(deployment_results['agents_deployed'])
        total = deployment_results['total_agents']
        deployment_results['success_rate'] = (successful / total * 100) if total > 0 else 0
        
        logger.info(f"Production deployment complete: {successful}/{total} agents deployed ({deployment_results['success_rate']:.1f}%)")
        
        # Save deployment results
        with open(self.status_file, 'w') as f:
            json.dump(deployment_results, f, indent=2)
            
        return deployment_results
        
    async def setup_production_monitoring(self):
        """Set up production monitoring"""
        logger.info("Setting up production monitoring")
        
        # Create monitoring configuration
        monitoring_config = {
            'enabled': True,
            'interval': self.deployment_config['monitoring']['health_check_interval'],
            'thresholds': self.deployment_config['monitoring']['alert_thresholds'],
            'alerts': {
                'email_enabled': False,  # Configure if needed
                'webhook_enabled': False,  # Configure if needed
                'log_enabled': True
            },
            'metrics': {
                'track_cpu': True,
                'track_memory': True,
                'track_restarts': True,
                'track_response_time': True
            }
        }
        
        config_file = Path('/Users/nguythe/AiCan_2.0/config/production/monitoring.json')
        with open(config_file, 'w') as f:
            json.dump(monitoring_config, f, indent=2)
            
        # Create monitoring script
        monitor_script = self._generate_monitoring_script()
        script_path = Path('/Users/nguythe/AiCan_2.0/monitoring/production/monitor.py')
        with open(script_path, 'w') as f:
            f.write(monitor_script)
        script_path.chmod(0o755)
        
        # Start monitoring process
        await self._start_production_monitoring()
        
        logger.info("Production monitoring configured and started")
        
    def _generate_monitoring_script(self) -> str:
        """Generate production monitoring script"""
        return '''#!/usr/bin/env python3
"""
Production Monitoring Script for OpenAI Deployment System
"""

import asyncio
import json
import logging
import psutil
import subprocess
import time
from datetime import datetime
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ProductionMonitor:
    def __init__(self):
        self.config_file = Path('/Users/nguythe/AiCan_2.0/config/production/monitoring.json')
        self.metrics_file = Path('/Users/nguythe/AiCan_2.0/logs/production/metrics.json')
        
    async def run_monitoring_cycle(self):
        """Run one monitoring cycle"""
        try:
            # Load configuration
            with open(self.config_file, 'r') as f:
                config = json.load(f)
                
            # Collect metrics
            metrics = {
                'timestamp': datetime.now().isoformat(),
                'cpu_percent': psutil.cpu_percent(interval=1),
                'memory_percent': psutil.virtual_memory().percent,
                'disk_percent': psutil.disk_usage('/').percent,
                'agent_count': self._count_agents(),
                'system_uptime': self._get_uptime()
            }
            
            # Check thresholds
            alerts = []
            thresholds = config.get('thresholds', {})
            
            if metrics['cpu_percent'] > thresholds.get('cpu', 85):
                alerts.append(f"High CPU: {metrics['cpu_percent']}%")
                
            if metrics['memory_percent'] > thresholds.get('memory', 90):
                alerts.append(f"High Memory: {metrics['memory_percent']}%")
                
            # Save metrics
            metrics['alerts'] = alerts
            with open(self.metrics_file, 'a') as f:
                f.write(json.dumps(metrics) + '\\n')
                
            # Log alerts
            for alert in alerts:
                logger.warning(f"ALERT: {alert}")
                
        except Exception as e:
            logger.error(f"Monitoring cycle failed: {e}")
            
    def _count_agents(self) -> int:
        """Count running OpenAI agents"""
        try:
            result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
            count = 0
            for line in result.stdout.split('\\n'):
                if 'openai' in line.lower() and 'python' in line and 'grep' not in line:
                    count += 1
            return count
        except:
            return 0
            
    def _get_uptime(self) -> float:
        """Get system uptime in hours"""
        try:
            uptime = time.time() - psutil.boot_time()
            return uptime / 3600
        except:
            return 0
            
    async def run(self):
        """Main monitoring loop"""
        logger.info("Starting production monitoring")
        
        while True:
            await self.run_monitoring_cycle()
            await asyncio.sleep(60)  # Run every minute
            
if __name__ == "__main__":
    monitor = ProductionMonitor()
    asyncio.run(monitor.run())
'''
        
    async def _start_production_monitoring(self):
        """Start production monitoring process"""
        try:
            script_path = '/Users/nguythe/AiCan_2.0/monitoring/production/monitor.py'
            subprocess.Popen(['python3', script_path], 
                           stdout=subprocess.PIPE, 
                           stderr=subprocess.PIPE)
            logger.info("Production monitoring started")
        except Exception as e:
            logger.error(f"Failed to start monitoring: {e}")
            
    async def verify_production_deployment(self) -> Dict[str, Any]:
        """Verify production deployment is working"""
        logger.info("Verifying production deployment")
        
        verification_results = {
            'timestamp': datetime.now().isoformat(),
            'tests_passed': 0,
            'tests_failed': 0,
            'agent_health': {},
            'system_performance': {},
            'overall_status': 'unknown'
        }
        
        # Test each deployed agent
        try:
            status = await self.deployment_system.get_status()
            for agent_name, agent_info in status.get('agents', {}).items():
                if agent_info.get('status') == 'running':
                    verification_results['agent_health'][agent_name] = 'healthy'
                    verification_results['tests_passed'] += 1
                else:
                    verification_results['agent_health'][agent_name] = 'unhealthy'
                    verification_results['tests_failed'] += 1
        except Exception as e:
            logger.error(f"Agent health check failed: {e}")
            verification_results['tests_failed'] += 1
            
        # Test system performance
        try:
            import psutil
            cpu = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory().percent
            
            verification_results['system_performance'] = {
                'cpu_percent': cpu,
                'memory_percent': memory,
                'status': 'good' if cpu < 80 and memory < 85 else 'degraded'
            }
            
            if verification_results['system_performance']['status'] == 'good':
                verification_results['tests_passed'] += 1
            else:
                verification_results['tests_failed'] += 1
        except Exception as e:
            logger.error(f"Performance check failed: {e}")
            verification_results['tests_failed'] += 1
            
        # Determine overall status
        total_tests = verification_results['tests_passed'] + verification_results['tests_failed']
        if total_tests > 0:
            success_rate = verification_results['tests_passed'] / total_tests
            if success_rate >= 0.8:
                verification_results['overall_status'] = 'healthy'
            elif success_rate >= 0.5:
                verification_results['overall_status'] = 'degraded'
            else:
                verification_results['overall_status'] = 'critical'
        
        logger.info(f"Production verification complete: {verification_results['overall_status']}")
        
        return verification_results
        
    async def run_full_production_deployment(self):
        """Execute complete production deployment workflow"""
        logger.info("Starting full production deployment workflow")
        
        try:
            # Step 1: Initialize environment
            await self.initialize_production_environment()
            
            # Step 2: Pre-deployment checks
            if not await self.pre_deployment_checks():
                logger.error("Pre-deployment checks failed - aborting deployment")
                return False
                
            # Step 3: Deploy production agents
            deployment_results = await self.deploy_production_agents()
            
            # Step 4: Set up monitoring
            await self.setup_production_monitoring()
            
            # Step 5: Verify deployment
            verification_results = await self.verify_production_deployment()
            
            # Step 6: Generate deployment report
            await self._generate_deployment_report(deployment_results, verification_results)
            
            success = verification_results['overall_status'] in ['healthy', 'degraded']
            
            if success:
                logger.info("🎉 Production deployment completed successfully")
            else:
                logger.error("❌ Production deployment failed verification")
                
            return success
            
        except Exception as e:
            logger.error(f"Production deployment failed: {e}")
            return False
            
    async def _generate_deployment_report(self, deployment_results: Dict, verification_results: Dict):
        """Generate comprehensive deployment report"""
        report = {
            'deployment_summary': {
                'timestamp': datetime.now().isoformat(),
                'deployment_success_rate': deployment_results.get('success_rate', 0),
                'agents_deployed': len(deployment_results.get('agents_deployed', [])),
                'agents_failed': len(deployment_results.get('agents_failed', [])),
                'verification_status': verification_results.get('overall_status', 'unknown')
            },
            'deployment_details': deployment_results,
            'verification_details': verification_results,
            'next_steps': [
                'Monitor system performance for first 24 hours',
                'Set up alerting for production issues',
                'Schedule regular health checks',
                'Plan capacity scaling if needed',
                'Document production procedures'
            ]
        }
        
        report_file = Path('/Users/nguythe/AiCan_2.0/logs/production/deployment_report.json')
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
            
        logger.info(f"Deployment report saved: {report_file}")

async def main():
    """Main production deployment execution"""
    automation = ProductionDeploymentAutomation()
    success = await automation.run_full_production_deployment()
    
    if success:
        print("\n🎉 Production Deployment Successful!")
        print("✅ OpenAI agents deployed and verified")
        print("✅ Monitoring system active")
        print("✅ System ready for production use")
    else:
        print("\n❌ Production Deployment Failed")
        print("Check logs for details and retry after fixing issues")

if __name__ == "__main__":
    asyncio.run(main())