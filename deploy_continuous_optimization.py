#!/usr/bin/env python3
"""
Deploy Continuous Optimization Agent System
Deploys and manages the continuous optimization agent with full persistence support
"""

import asyncio
import json
import logging
import subprocess
import time
from pathlib import Path
from typing import Dict, List, Any, Optional
import psutil
import signal
import os

class ContinuousOptimizationDeployer:
    """
    Production deployment system for the Continuous Optimization Agent
    with full integration into the Agent Persistence System
    """
    
    def __init__(self):
        self.base_dir = Path("/Users/nguythe/AiCan_2.0")
        self.data_dir = self.base_dir / "data" / "deployment"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # Setup logging
        self.logger = self._setup_logging()
        
        # Agent configuration
        self.agent_config = {
            'name': 'continuous_optimization_agent',
            'script': 'continuous_optimization_agent.py',
            'priority': 'high',
            'auto_restart': True,
            'max_restarts_per_hour': 10,
            'memory_limit_mb': 512,
            'cpu_limit_percent': 25,
            'health_check_interval': 30,
            'dependencies': ['agent_persistence_system'],
            'environment': {
                'PYTHONPATH': str(self.base_dir),
                'OPTIMIZATION_LOG_LEVEL': 'INFO'
            }
        }
        
        # Deployment status
        self.deployment_status = {
            'optimization_agent': {'status': 'not_deployed', 'pid': None},
            'persistence_system': {'status': 'unknown', 'pid': None}
        }
        
    def _setup_logging(self):
        """Setup deployment logging"""
        log_file = self.data_dir / "optimization_deployment.log"
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        
        logger = logging.getLogger("OptimizationDeployer")
        logger.info("🚀 Continuous Optimization Deployer initialized")
        return logger
    
    async def deploy_optimization_system(self) -> Dict[str, Any]:
        """Deploy the complete continuous optimization system"""
        self.logger.info("🚀 Starting deployment of Continuous Optimization System")
        
        deployment_result = {
            'timestamp': time.time(),
            'success': False,
            'components_deployed': [],
            'errors': [],
            'deployment_time_seconds': 0
        }
        
        start_time = time.time()
        
        try:
            # Step 1: Verify system prerequisites
            prereq_check = await self._verify_prerequisites()
            if not prereq_check['success']:
                deployment_result['errors'].extend(prereq_check['errors'])
                return deployment_result
            
            # Step 2: Ensure Agent Persistence System is running
            persistence_status = await self._ensure_persistence_system()
            if not persistence_status['success']:
                deployment_result['errors'].extend(persistence_status['errors'])
                return deployment_result
            
            deployment_result['components_deployed'].append('persistence_system')
            
            # Step 3: Deploy Continuous Optimization Agent
            optimization_status = await self._deploy_optimization_agent()
            if not optimization_status['success']:
                deployment_result['errors'].extend(optimization_status['errors'])
                return deployment_result
                
            deployment_result['components_deployed'].append('optimization_agent')
            
            # Step 4: Register with persistence system
            registration_status = await self._register_with_persistence()
            if not registration_status['success']:
                deployment_result['errors'].extend(registration_status['errors'])
                return deployment_result
                
            deployment_result['components_deployed'].append('persistence_registration')
            
            # Step 5: Verify deployment success
            verification_status = await self._verify_deployment()
            if not verification_status['success']:
                deployment_result['errors'].extend(verification_status['errors'])
                return deployment_result
            
            deployment_result['components_deployed'].append('verification')
            
            # Step 6: Start optimization monitoring
            monitoring_status = await self._start_optimization_monitoring()
            if monitoring_status['success']:
                deployment_result['components_deployed'].append('monitoring')
            
            deployment_result['success'] = True
            deployment_result['deployment_time_seconds'] = time.time() - start_time
            
            self.logger.info(f"✅ Continuous Optimization System deployed successfully in {deployment_result['deployment_time_seconds']:.2f}s")
            
        except Exception as e:
            self.logger.error(f"❌ Deployment failed: {e}")
            deployment_result['errors'].append(str(e))
            
        finally:
            # Save deployment report
            await self._save_deployment_report(deployment_result)
        
        return deployment_result
    
    async def _verify_prerequisites(self) -> Dict[str, Any]:
        """Verify system prerequisites for deployment"""
        self.logger.info("🔍 Verifying system prerequisites")
        
        result = {'success': True, 'errors': []}
        
        try:
            # Check Python version
            python_version = subprocess.run(
                ['python3', '--version'], 
                capture_output=True, 
                text=True, 
                check=True
            )
            self.logger.info(f"✅ Python version: {python_version.stdout.strip()}")
            
            # Check required modules
            required_modules = ['asyncio', 'psutil', 'numpy', 'logging']
            for module in required_modules:
                try:
                    __import__(module)
                    self.logger.info(f"✅ Module {module} available")
                except ImportError:
                    error = f"Required module {module} not found"
                    result['errors'].append(error)
                    result['success'] = False
            
            # Check system resources
            memory = psutil.virtual_memory()
            cpu_count = psutil.cpu_count()
            
            if memory.available < 1024 * 1024 * 1024:  # Less than 1GB available
                error = f"Insufficient memory: {memory.available / 1024 / 1024 / 1024:.1f}GB available"
                result['errors'].append(error)
                result['success'] = False
            
            if cpu_count < 2:
                error = f"Insufficient CPU cores: {cpu_count} available"
                result['errors'].append(error)
                result['success'] = False
            
            # Check file system permissions
            try:
                test_file = self.data_dir / "test_write.tmp"
                test_file.write_text("test")
                test_file.unlink()
                self.logger.info("✅ File system permissions verified")
            except Exception as e:
                error = f"File system permission error: {e}"
                result['errors'].append(error)
                result['success'] = False
            
        except Exception as e:
            result['errors'].append(f"Prerequisites check failed: {e}")
            result['success'] = False
        
        return result
    
    async def _ensure_persistence_system(self) -> Dict[str, Any]:
        """Ensure the Agent Persistence System is running"""
        self.logger.info("🔧 Ensuring Agent Persistence System is running")
        
        result = {'success': True, 'errors': []}
        
        try:
            # Check if persistence system is already running
            persistence_pid = await self._find_persistence_process()
            
            if persistence_pid:
                self.logger.info(f"✅ Agent Persistence System already running (PID: {persistence_pid})")
                self.deployment_status['persistence_system'] = {
                    'status': 'running',
                    'pid': persistence_pid
                }
                return result
            
            # Start persistence system
            self.logger.info("🚀 Starting Agent Persistence System")
            
            persistence_script = self.base_dir / "agent_persistence_system.py"
            if not persistence_script.exists():
                result['errors'].append(f"Persistence system script not found: {persistence_script}")
                result['success'] = False
                return result
            
            # Start persistence system process
            process = subprocess.Popen(
                ['python3', str(persistence_script), 'deploy'],
                cwd=str(self.base_dir),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env={**os.environ, 'PYTHONPATH': str(self.base_dir)}
            )
            
            # Wait a moment for startup
            await asyncio.sleep(3)
            
            # Verify it started
            if process.poll() is None:  # Process is still running
                self.deployment_status['persistence_system'] = {
                    'status': 'running',
                    'pid': process.pid
                }
                self.logger.info(f"✅ Agent Persistence System started (PID: {process.pid})")
            else:
                stdout, stderr = process.communicate()
                error = f"Persistence system failed to start: {stderr.decode()}"
                result['errors'].append(error)
                result['success'] = False
                
        except Exception as e:
            result['errors'].append(f"Failed to ensure persistence system: {e}")
            result['success'] = False
        
        return result
    
    async def _find_persistence_process(self) -> Optional[int]:
        """Find running persistence system process"""
        try:
            result = subprocess.run(
                ['ps', 'aux'], 
                capture_output=True, 
                text=True, 
                check=True
            )
            
            for line in result.stdout.split('\n'):
                if 'agent_persistence_system.py' in line and 'python' in line:
                    parts = line.split()
                    if len(parts) >= 2:
                        return int(parts[1])  # PID is second column
                        
        except (subprocess.CalledProcessError, ValueError) as e:
            self.logger.warning(f"Could not find persistence process: {e}")
        
        return None
    
    async def _deploy_optimization_agent(self) -> Dict[str, Any]:
        """Deploy the Continuous Optimization Agent"""
        self.logger.info("🚀 Deploying Continuous Optimization Agent")
        
        result = {'success': True, 'errors': []}
        
        try:
            # Check if optimization agent is already running
            existing_pid = await self._find_optimization_process()
            if existing_pid:
                self.logger.info(f"⚠️ Optimization agent already running (PID: {existing_pid}), stopping first")
                await self._stop_optimization_agent(existing_pid)
            
            # Start optimization agent
            optimization_script = self.base_dir / "continuous_optimization_agent.py"
            if not optimization_script.exists():
                result['errors'].append(f"Optimization agent script not found: {optimization_script}")
                result['success'] = False
                return result
            
            # Prepare environment
            env = {**os.environ, **self.agent_config['environment']}
            
            # Start optimization agent process
            process = subprocess.Popen(
                ['python3', str(optimization_script)],
                cwd=str(self.base_dir),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=env
            )
            
            # Wait for startup
            await asyncio.sleep(5)
            
            # Verify it started successfully
            if process.poll() is None:  # Process is still running
                self.deployment_status['optimization_agent'] = {
                    'status': 'running',
                    'pid': process.pid
                }
                self.logger.info(f"✅ Continuous Optimization Agent started (PID: {process.pid})")
            else:
                stdout, stderr = process.communicate()
                error = f"Optimization agent failed to start: {stderr.decode()}"
                result['errors'].append(error)
                result['success'] = False
                
        except Exception as e:
            result['errors'].append(f"Failed to deploy optimization agent: {e}")
            result['success'] = False
        
        return result
    
    async def _find_optimization_process(self) -> Optional[int]:
        """Find running optimization agent process"""
        try:
            result = subprocess.run(
                ['ps', 'aux'], 
                capture_output=True, 
                text=True, 
                check=True
            )
            
            for line in result.stdout.split('\n'):
                if 'continuous_optimization_agent.py' in line and 'python' in line:
                    parts = line.split()
                    if len(parts) >= 2:
                        return int(parts[1])  # PID is second column
                        
        except (subprocess.CalledProcessError, ValueError) as e:
            self.logger.warning(f"Could not find optimization process: {e}")
        
        return None
    
    async def _stop_optimization_agent(self, pid: int):
        """Stop optimization agent gracefully"""
        try:
            # Send SIGTERM for graceful shutdown
            os.kill(pid, signal.SIGTERM)
            await asyncio.sleep(2)
            
            # Check if it's still running
            try:
                os.kill(pid, 0)  # Check if process exists
                # Force kill if still running
                os.kill(pid, signal.SIGKILL)
                self.logger.warning(f"Force killed optimization agent (PID: {pid})")
            except ProcessLookupError:
                self.logger.info(f"Optimization agent (PID: {pid}) stopped gracefully")
                
        except ProcessLookupError:
            self.logger.info(f"Optimization agent (PID: {pid}) already stopped")
        except Exception as e:
            self.logger.error(f"Error stopping optimization agent: {e}")
    
    async def _register_with_persistence(self) -> Dict[str, Any]:
        """Register optimization agent with persistence system"""
        self.logger.info("📝 Registering with Agent Persistence System")
        
        result = {'success': True, 'errors': []}
        
        try:
            # Create registration file for persistence system
            registration_data = {
                'agent_id': self.agent_config['name'],
                'pid': self.deployment_status['optimization_agent']['pid'],
                'script_path': str(self.base_dir / self.agent_config['script']),
                'configuration': self.agent_config,
                'registration_time': time.time(),
                'status': 'active'
            }
            
            # Save to persistence system registry
            registry_file = self.base_dir / "data" / "persistence" / "agent_registry.json"
            
            # Load existing registry
            existing_registry = {}
            if registry_file.exists():
                try:
                    with open(registry_file, 'r') as f:
                        existing_registry = json.load(f)
                except Exception as e:
                    self.logger.warning(f"Could not load existing registry: {e}")
            
            # Add our agent
            existing_registry[self.agent_config['name']] = registration_data
            
            # Save updated registry
            with open(registry_file, 'w') as f:
                json.dump(existing_registry, f, indent=2)
            
            self.logger.info("✅ Successfully registered with persistence system")
            
        except Exception as e:
            result['errors'].append(f"Failed to register with persistence system: {e}")
            result['success'] = False
        
        return result
    
    async def _verify_deployment(self) -> Dict[str, Any]:
        """Verify that deployment was successful"""
        self.logger.info("✅ Verifying deployment success")
        
        result = {'success': True, 'errors': [], 'verification_results': {}}
        
        try:
            # Verify optimization agent is running
            opt_pid = self.deployment_status['optimization_agent'].get('pid')
            if opt_pid:
                try:
                    process = psutil.Process(opt_pid)
                    if process.is_running():
                        result['verification_results']['optimization_agent_running'] = True
                        self.logger.info(f"✅ Optimization agent verified running (PID: {opt_pid})")
                    else:
                        result['errors'].append(f"Optimization agent process {opt_pid} not running")
                        result['success'] = False
                except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
                    result['errors'].append(f"Cannot verify optimization agent: {e}")
                    result['success'] = False
            else:
                result['errors'].append("No optimization agent PID recorded")
                result['success'] = False
            
            # Verify persistence system is running
            pers_pid = self.deployment_status['persistence_system'].get('pid')
            if pers_pid:
                try:
                    process = psutil.Process(pers_pid)
                    if process.is_running():
                        result['verification_results']['persistence_system_running'] = True
                        self.logger.info(f"✅ Persistence system verified running (PID: {pers_pid})")
                    else:
                        result['errors'].append(f"Persistence system process {pers_pid} not running")
                        result['success'] = False
                except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
                    result['errors'].append(f"Cannot verify persistence system: {e}")
                    result['success'] = False
            
            # Verify data directories exist
            required_dirs = [
                self.base_dir / "data" / "optimization",
                self.base_dir / "data" / "persistence"
            ]
            
            for dir_path in required_dirs:
                if dir_path.exists():
                    result['verification_results'][f"directory_{dir_path.name}"] = True
                    self.logger.info(f"✅ Directory verified: {dir_path}")
                else:
                    result['errors'].append(f"Required directory missing: {dir_path}")
                    result['success'] = False
            
            # Check system resources after deployment
            memory = psutil.virtual_memory()
            cpu_percent = psutil.cpu_percent(interval=1)
            
            result['verification_results']['system_resources'] = {
                'memory_percent': memory.percent,
                'memory_available_gb': memory.available / 1024 / 1024 / 1024,
                'cpu_percent': cpu_percent
            }
            
            self.logger.info(f"📊 System resources after deployment: {memory.percent:.1f}% memory, {cpu_percent:.1f}% CPU")
            
        except Exception as e:
            result['errors'].append(f"Verification failed: {e}")
            result['success'] = False
        
        return result
    
    async def _start_optimization_monitoring(self) -> Dict[str, Any]:
        """Start monitoring of the optimization system"""
        self.logger.info("📊 Starting optimization system monitoring")
        
        result = {'success': True, 'errors': []}
        
        try:
            # Create monitoring task (runs in background)
            asyncio.create_task(self._monitoring_loop())
            
            self.logger.info("✅ Optimization monitoring started")
            
        except Exception as e:
            result['errors'].append(f"Failed to start monitoring: {e}")
            result['success'] = False
        
        return result
    
    async def _monitoring_loop(self):
        """Background monitoring loop"""
        while True:
            try:
                # Check if agents are still running
                for agent_name, status in self.deployment_status.items():
                    if status.get('pid'):
                        try:
                            process = psutil.Process(status['pid'])
                            if not process.is_running():
                                self.logger.warning(f"⚠️ Agent {agent_name} (PID: {status['pid']}) is no longer running")
                                status['status'] = 'stopped'
                                status['pid'] = None
                        except (psutil.NoSuchProcess, psutil.AccessDenied):
                            status['status'] = 'stopped'
                            status['pid'] = None
                
                # Save monitoring data
                monitoring_data = {
                    'timestamp': time.time(),
                    'deployment_status': self.deployment_status,
                    'system_resources': {
                        'memory_percent': psutil.virtual_memory().percent,
                        'cpu_percent': psutil.cpu_percent(),
                        'disk_usage': psutil.disk_usage('/').percent
                    }
                }
                
                monitoring_file = self.data_dir / "monitoring_status.json"
                with open(monitoring_file, 'w') as f:
                    json.dump(monitoring_data, f, indent=2)
                
                await asyncio.sleep(60)  # Monitor every minute
                
            except Exception as e:
                self.logger.error(f"Monitoring loop error: {e}")
                await asyncio.sleep(60)
    
    async def _save_deployment_report(self, deployment_result: Dict[str, Any]):
        """Save deployment report"""
        try:
            report_file = self.data_dir / f"deployment_report_{int(time.time())}.json"
            
            full_report = {
                'deployment_result': deployment_result,
                'agent_configuration': self.agent_config,
                'deployment_status': self.deployment_status,
                'system_info': {
                    'platform': os.uname()._asdict(),
                    'python_version': subprocess.run(['python3', '--version'], capture_output=True, text=True).stdout.strip(),
                    'memory_total_gb': psutil.virtual_memory().total / 1024 / 1024 / 1024,
                    'cpu_count': psutil.cpu_count()
                }
            }
            
            with open(report_file, 'w') as f:
                json.dump(full_report, f, indent=2)
            
            self.logger.info(f"📋 Deployment report saved: {report_file}")
            
        except Exception as e:
            self.logger.error(f"Failed to save deployment report: {e}")
    
    async def get_deployment_status(self) -> Dict[str, Any]:
        """Get current deployment status"""
        return {
            'timestamp': time.time(),
            'deployment_status': self.deployment_status,
            'system_resources': {
                'memory_percent': psutil.virtual_memory().percent,
                'cpu_percent': psutil.cpu_percent(),
                'available_memory_gb': psutil.virtual_memory().available / 1024 / 1024 / 1024
            }
        }
    
    async def stop_optimization_system(self) -> Dict[str, Any]:
        """Stop the continuous optimization system"""
        self.logger.info("🛑 Stopping Continuous Optimization System")
        
        result = {'success': True, 'errors': [], 'stopped_components': []}
        
        try:
            # Stop optimization agent
            opt_pid = self.deployment_status['optimization_agent'].get('pid')
            if opt_pid:
                await self._stop_optimization_agent(opt_pid)
                result['stopped_components'].append('optimization_agent')
            
            # Note: We don't stop persistence system as other agents may depend on it
            
            self.logger.info("✅ Continuous Optimization System stopped")
            
        except Exception as e:
            result['errors'].append(f"Failed to stop system: {e}")
            result['success'] = False
        
        return result

async def main():
    """Main deployment function"""
    deployer = ContinuousOptimizationDeployer()
    
    try:
        print("🚀 Starting Continuous Optimization System Deployment...")
        
        # Deploy the system
        result = await deployer.deploy_optimization_system()
        
        if result['success']:
            print(f"✅ Deployment completed successfully in {result['deployment_time_seconds']:.2f}s")
            print(f"📦 Components deployed: {', '.join(result['components_deployed'])}")
            
            # Show status
            status = await deployer.get_deployment_status()
            print(f"📊 System Status:")
            print(f"   Memory: {status['system_resources']['memory_percent']:.1f}%")
            print(f"   CPU: {status['system_resources']['cpu_percent']:.1f}%")
            print(f"   Available Memory: {status['system_resources']['available_memory_gb']:.1f}GB")
            
            print("\n🔄 Continuous Optimization Agent is now running and optimizing your system!")
            print("   Monitor logs at: data/optimization/optimization_agent.log")
            print("   Deployment report: data/deployment/")
            
        else:
            print(f"❌ Deployment failed:")
            for error in result['errors']:
                print(f"   • {error}")
                
    except KeyboardInterrupt:
        print("\n🛑 Deployment interrupted by user")
    except Exception as e:
        print(f"❌ Fatal deployment error: {e}")

if __name__ == "__main__":
    asyncio.run(main())