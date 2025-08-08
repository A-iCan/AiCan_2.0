#!/usr/bin/env python3
"""
Master Orchestration System - Fully Automated Next Steps
Coordinates all automated systems and provides central control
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
from typing import Dict, Any, List, Optional

# Configure comprehensive logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'/Users/nguythe/AiCan_2.0/logs/master_orchestration_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class MasterOrchestrationSystem:
    """Central orchestration system for all automated operations"""
    
    def __init__(self):
        self.orchestration_config = {
            'systems': {
                'openai_deployment': {
                    'script': 'simple_openai_deployment.py',
                    'status': 'inactive',
                    'priority': 10
                },
                'persistence_manager': {
                    'script': 'agent_persistence_system.py', 
                    'status': 'active',
                    'priority': 10
                },
                'comprehensive_test': {
                    'script': 'comprehensive_88min_test.py',
                    'status': 'active',
                    'priority': 8,
                    'pid': 16900
                },
                'production_deployment': {
                    'script': 'production_deployment_automation.py',
                    'status': 'standby',
                    'priority': 9
                },
                'cicd_pipeline': {
                    'script': 'cicd_pipeline_automation.py',
                    'status': 'completed',
                    'priority': 7
                },
                'realtime_monitor': {
                    'script': 'realtime_monitor.py',
                    'status': 'standby',
                    'priority': 6
                }
            },
            'automation_schedule': {
                'health_checks': 60,  # Every minute
                'performance_monitoring': 300,  # Every 5 minutes
                'system_optimization': 1800,  # Every 30 minutes
                'backup_creation': 3600,  # Every hour
                'status_reporting': 300  # Every 5 minutes
            }
        }
        
        self.master_status_file = Path('/Users/nguythe/AiCan_2.0/master_orchestration_status.json')
        self.active_tasks = {}
        self.running = False
        
    async def initialize_orchestration(self):
        """Initialize master orchestration system"""
        logger.info("🚀 Initializing Master Orchestration System")
        
        # Create orchestration directories
        orchestration_dirs = [
            '/Users/nguythe/AiCan_2.0/logs/orchestration',
            '/Users/nguythe/AiCan_2.0/orchestration/schedules',
            '/Users/nguythe/AiCan_2.0/orchestration/tasks',
            '/Users/nguythe/AiCan_2.0/orchestration/reports'
        ]
        
        for dir_path in orchestration_dirs:
            Path(dir_path).mkdir(parents=True, exist_ok=True)
            
        # Initialize system status
        await self.update_system_status()
        
        logger.info("✅ Master Orchestration System initialized")
        
    async def analyze_current_systems(self) -> Dict[str, Any]:
        """Analyze current state of all automated systems"""
        logger.info("Analyzing current systems state")
        
        analysis = {
            'timestamp': datetime.now().isoformat(),
            'systems_analysis': {},
            'resource_utilization': {},
            'performance_metrics': {},
            'recommendations': []
        }
        
        # Analyze each system
        for system_name, system_config in self.orchestration_config['systems'].items():
            system_analysis = await self._analyze_system(system_name, system_config)
            analysis['systems_analysis'][system_name] = system_analysis
            
        # Resource utilization analysis
        try:
            import psutil
            analysis['resource_utilization'] = {
                'cpu_percent': psutil.cpu_percent(interval=1),
                'memory_percent': psutil.virtual_memory().percent,
                'disk_percent': psutil.disk_usage('/').percent,
                'network_io': dict(psutil.net_io_counters()._asdict()),
                'process_count': len(psutil.pids())
            }
        except Exception as e:
            logger.error(f"Resource analysis failed: {e}")
            
        # Generate recommendations
        analysis['recommendations'] = await self._generate_optimization_recommendations(analysis)
        
        logger.info("✅ Systems analysis completed")
        return analysis
        
    async def _analyze_system(self, system_name: str, system_config: Dict) -> Dict[str, Any]:
        """Analyze individual system status"""
        analysis = {
            'name': system_name,
            'status': system_config.get('status', 'unknown'),
            'priority': system_config.get('priority', 5),
            'health': 'unknown',
            'performance': {},
            'issues': []
        }
        
        try:
            # Check if script exists
            script_path = Path(system_config.get('script', ''))
            if script_path.exists():
                analysis['script_available'] = True
                
                # Check if system is running
                if 'pid' in system_config:
                    pid = system_config['pid']
                    result = subprocess.run(['ps', '-p', str(pid)], capture_output=True)
                    if result.returncode == 0:
                        analysis['health'] = 'running'
                        analysis['pid'] = pid
                    else:
                        analysis['health'] = 'stopped'
                        analysis['issues'].append(f"Process {pid} not found")
                else:
                    # Check by process name
                    script_name = script_path.name
                    result = subprocess.run(['pgrep', '-f', script_name], capture_output=True, text=True)
                    if result.returncode == 0 and result.stdout.strip():
                        analysis['health'] = 'running'
                        analysis['pids'] = result.stdout.strip().split('\n')
                    else:
                        analysis['health'] = 'stopped'
            else:
                analysis['script_available'] = False
                analysis['issues'].append(f"Script not found: {script_path}")
                
        except Exception as e:
            analysis['issues'].append(f"Analysis error: {str(e)}")
            
        return analysis
        
    async def _generate_optimization_recommendations(self, analysis: Dict) -> List[str]:
        """Generate system optimization recommendations"""
        recommendations = []
        
        # Resource-based recommendations
        resources = analysis.get('resource_utilization', {})
        cpu = resources.get('cpu_percent', 0)
        memory = resources.get('memory_percent', 0)
        
        if cpu > 80:
            recommendations.append("High CPU usage detected - consider scaling horizontally")
        if memory > 85:
            recommendations.append("High memory usage detected - implement memory optimization")
            
        # System-specific recommendations
        systems = analysis.get('systems_analysis', {})
        
        running_systems = [name for name, data in systems.items() if data.get('health') == 'running']
        stopped_systems = [name for name, data in systems.items() if data.get('health') == 'stopped']
        
        if len(stopped_systems) > 0:
            recommendations.append(f"Restart stopped systems: {', '.join(stopped_systems)}")
            
        if len(running_systems) > 10:
            recommendations.append("Consider system consolidation for better resource management")
            
        # Performance recommendations
        if 'comprehensive_test' in systems and systems['comprehensive_test'].get('health') == 'running':
            recommendations.append("88-minute test running - monitor for completion and results")
            
        return recommendations
        
    async def execute_automated_optimizations(self, analysis: Dict):
        """Execute automated system optimizations"""
        logger.info("Executing automated optimizations")
        
        optimizations_applied = []
        
        # Auto-restart stopped critical systems
        critical_systems = ['persistence_manager', 'openai_deployment']
        for system_name in critical_systems:
            system_data = analysis['systems_analysis'].get(system_name, {})
            if system_data.get('health') == 'stopped' and system_data.get('script_available'):
                try:
                    script_path = self.orchestration_config['systems'][system_name]['script']
                    logger.info(f"Auto-restarting critical system: {system_name}")
                    subprocess.Popen(['python3', script_path])
                    optimizations_applied.append(f"Restarted {system_name}")
                except Exception as e:
                    logger.error(f"Failed to restart {system_name}: {e}")
                    
        # Memory cleanup if high usage
        memory_percent = analysis['resource_utilization'].get('memory_percent', 0)
        if memory_percent > 90:
            try:
                subprocess.run(['python3', '-c', 'import gc; gc.collect()'])
                optimizations_applied.append("Performed garbage collection")
            except Exception as e:
                logger.error(f"Garbage collection failed: {e}")
                
        logger.info(f"Applied {len(optimizations_applied)} optimizations")
        return optimizations_applied
        
    async def schedule_automated_tasks(self):
        """Schedule and execute automated tasks"""
        logger.info("Starting automated task scheduler")
        
        self.running = True
        last_health_check = 0
        last_performance_monitor = 0
        last_system_optimization = 0
        last_status_report = 0
        
        while self.running:
            current_time = time.time()
            
            try:
                # Health checks
                if current_time - last_health_check >= self.orchestration_config['automation_schedule']['health_checks']:
                    await self._run_health_check()
                    last_health_check = current_time
                    
                # Performance monitoring
                if current_time - last_performance_monitor >= self.orchestration_config['automation_schedule']['performance_monitoring']:
                    await self._run_performance_monitoring()
                    last_performance_monitor = current_time
                    
                # System optimization
                if current_time - last_system_optimization >= self.orchestration_config['automation_schedule']['system_optimization']:
                    analysis = await self.analyze_current_systems()
                    await self.execute_automated_optimizations(analysis)
                    last_system_optimization = current_time
                    
                # Status reporting
                if current_time - last_status_report >= self.orchestration_config['automation_schedule']['status_reporting']:
                    await self.generate_status_report()
                    last_status_report = current_time
                    
                # Wait before next cycle
                await asyncio.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                logger.error(f"Scheduler error: {e}")
                await asyncio.sleep(60)  # Wait longer on error
                
    async def _run_health_check(self):
        """Run automated health check"""
        try:
            result = subprocess.run(['python3', 'deployment_health_check.py'], 
                                  capture_output=True, text=True, timeout=30)
            if result.returncode == 0:
                logger.info("✅ Automated health check passed")
            else:
                logger.warning("⚠️ Health check issues detected")
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            
    async def _run_performance_monitoring(self):
        """Run performance monitoring"""
        try:
            import psutil
            metrics = {
                'timestamp': datetime.now().isoformat(),
                'cpu': psutil.cpu_percent(interval=1),
                'memory': psutil.virtual_memory().percent,
                'disk': psutil.disk_usage('/').percent,
                'agents': len([p for p in psutil.process_iter(['name']) if 'test_agent' in p.info['name']])
            }
            
            metrics_file = Path('/Users/nguythe/AiCan_2.0/orchestration/metrics.jsonl')
            with open(metrics_file, 'a') as f:
                f.write(json.dumps(metrics) + '\n')
                
            logger.info(f"📊 Performance: CPU {metrics['cpu']}%, Memory {metrics['memory']}%, Agents {metrics['agents']}")
        except Exception as e:
            logger.error(f"Performance monitoring failed: {e}")
            
    async def generate_status_report(self) -> Dict[str, Any]:
        """Generate comprehensive status report"""
        logger.info("Generating status report")
        
        analysis = await self.analyze_current_systems()
        
        report = {
            'report_timestamp': datetime.now().isoformat(),
            'orchestration_status': 'active',
            'systems_summary': {
                'total_systems': len(analysis['systems_analysis']),
                'running_systems': len([s for s in analysis['systems_analysis'].values() if s.get('health') == 'running']),
                'stopped_systems': len([s for s in analysis['systems_analysis'].values() if s.get('health') == 'stopped'])
            },
            'resource_status': analysis['resource_utilization'],
            'active_optimizations': [],
            'next_scheduled_tasks': self._get_next_scheduled_tasks(),
            'system_health': 'healthy' if analysis['resource_utilization'].get('cpu_percent', 0) < 80 else 'degraded',
            'detailed_analysis': analysis
        }
        
        # Save report
        report_file = Path(f"/Users/nguythe/AiCan_2.0/orchestration/reports/status_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
            
        # Update master status
        await self.update_system_status(report)
        
        return report
        
    def _get_next_scheduled_tasks(self) -> List[Dict[str, Any]]:
        """Get list of next scheduled tasks"""
        current_time = time.time()
        schedule = self.orchestration_config['automation_schedule']
        
        next_tasks = []
        for task, interval in schedule.items():
            next_run = current_time + interval
            next_tasks.append({
                'task': task,
                'next_run': datetime.fromtimestamp(next_run).isoformat(),
                'interval_seconds': interval
            })
            
        return sorted(next_tasks, key=lambda x: x['next_run'])
        
    async def update_system_status(self, report: Optional[Dict] = None):
        """Update master system status"""
        status = {
            'orchestration_active': self.running,
            'last_update': datetime.now().isoformat(),
            'systems_count': len(self.orchestration_config['systems']),
            'latest_report': report
        }
        
        with open(self.master_status_file, 'w') as f:
            json.dump(status, f, indent=2)
            
    async def run_full_orchestration(self):
        """Run complete orchestration workflow"""
        logger.info("🎯 Starting Full Orchestration Workflow")
        
        try:
            # Initialize
            await self.initialize_orchestration()
            
            # Initial analysis
            initial_analysis = await self.analyze_current_systems()
            logger.info(f"Initial analysis complete: {len(initial_analysis['systems_analysis'])} systems analyzed")
            
            # Execute initial optimizations
            optimizations = await self.execute_automated_optimizations(initial_analysis)
            logger.info(f"Applied {len(optimizations)} initial optimizations")
            
            # Generate initial report
            initial_report = await self.generate_status_report()
            logger.info("Initial status report generated")
            
            # Start automated scheduling
            logger.info("🔄 Starting continuous automation...")
            await self.schedule_automated_tasks()
            
        except KeyboardInterrupt:
            logger.info("🛑 Orchestration interrupted by user")
            self.running = False
        except Exception as e:
            logger.error(f"❌ Orchestration failed: {e}")
            raise
        finally:
            await self.shutdown()
            
    async def shutdown(self):
        """Graceful shutdown of orchestration system"""
        logger.info("Shutting down Master Orchestration System")
        self.running = False
        
        # Update final status
        await self.update_system_status()
        
        logger.info("✅ Orchestration shutdown complete")

async def main():
    """Main orchestration execution"""
    orchestrator = MasterOrchestrationSystem()
    
    print("🚀 MASTER ORCHESTRATION SYSTEM")
    print("================================")
    print("Fully automated coordination of all systems")
    print("Press Ctrl+C to stop")
    print("")
    
    try:
        await orchestrator.run_full_orchestration()
    except Exception as e:
        logger.error(f"Orchestration failed: {e}")

if __name__ == "__main__":
    asyncio.run(main())