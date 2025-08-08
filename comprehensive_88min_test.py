#!/usr/bin/env python3
"""
Comprehensive 88-minute test suite with working deployment system
"""

import asyncio
import json
import logging
import os
import subprocess
import sys
import time
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List

# Add project to path
sys.path.append('/Users/nguythe/AiCan_2.0')

from simple_openai_deployment import SimpleOpenAIDeployment

# Configure detailed logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'/Users/nguythe/AiCan_2.0/logs/comprehensive_88min_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class Comprehensive88MinTest:
    """88-minute comprehensive test with real deployments"""
    
    def __init__(self):
        self.deployment_system = None
        self.test_results = {
            'start_time': datetime.now().isoformat(),
            'cycles_completed': 0,
            'total_deployments': 0,
            'successful_deployments': 0,
            'failed_deployments': 0,
            'restarts_tested': 0,
            'performance_metrics': [],
            'resource_monitoring': [],
            'failures': [],
            'issues_found': [],
            'improvements_made': []
        }
        self.test_duration = 88 * 60  # 88 minutes in seconds
        self.start_time = time.time()
        self.cycle_duration = 300  # 5 minutes per cycle
        self.agent_counter = 0
        
    async def setup(self):
        """Setup test environment"""
        logger.info("Setting up comprehensive test environment")
        
        # Clean up any existing processes
        await self._cleanup_processes()
        
        # Initialize deployment system
        self.deployment_system = SimpleOpenAIDeployment()
        await self.deployment_system.initialize()
        
        logger.info("Test environment ready for 88-minute run")
        
    async def _cleanup_processes(self):
        """Clean up any existing test processes"""
        try:
            subprocess.run(['pkill', '-f', 'test_agent'], capture_output=True)
            await asyncio.sleep(2)
        except:
            pass
            
    async def test_basic_deployment_cycle(self) -> Dict[str, Any]:
        """Test basic deployment and cleanup cycle"""
        cycle_results = {
            'test_name': 'basic_deployment_cycle',
            'start_time': datetime.now().isoformat(),
            'success': False,
            'agents_deployed': 0,
            'agents_verified': 0,
            'deployment_time': 0,
            'errors': []
        }
        
        try:
            start_time = time.time()
            
            # Deploy multiple agents
            num_agents = random.randint(2, 5)
            deployed = 0
            
            for i in range(num_agents):
                self.agent_counter += 1
                agent_name = f"test_agent_{self.agent_counter}"
                
                result = await self.deployment_system.deploy_agent(
                    agent_name,
                    {
                        'script': 'test_agent.py',
                        'priority': random.randint(1, 10)
                    }
                )
                
                self.test_results['total_deployments'] += 1
                
                if result.get('success'):
                    deployed += 1
                    self.test_results['successful_deployments'] += 1
                else:
                    self.test_results['failed_deployments'] += 1
                    cycle_results['errors'].append(f"Failed to deploy {agent_name}: {result.get('error')}")
                    
                await asyncio.sleep(1)
                
            cycle_results['agents_deployed'] = deployed
            
            # Verify deployments
            await asyncio.sleep(2)
            verified = await self.deployment_system.verify_all_agents()
            cycle_results['agents_verified'] = verified
            
            deployment_time = time.time() - start_time
            cycle_results['deployment_time'] = deployment_time
            
            # Record performance
            self.test_results['performance_metrics'].append({
                'test': 'deployment_cycle',
                'agents': num_agents,
                'time': deployment_time,
                'success_rate': deployed / num_agents if num_agents > 0 else 0,
                'timestamp': datetime.now().isoformat()
            })
            
            # Success if at least half deployed and verified
            cycle_results['success'] = verified >= (num_agents // 2)
            
            # Clean up
            await self.deployment_system.stop_all_agents()
            
        except Exception as e:
            cycle_results['errors'].append(f"Cycle error: {str(e)}")
            logger.error(f"Deployment cycle error: {e}")
            
        return cycle_results
        
    async def test_restart_resilience(self) -> Dict[str, Any]:
        """Test agent restart functionality"""
        test_results = {
            'test_name': 'restart_resilience',
            'start_time': datetime.now().isoformat(),
            'success': False,
            'restarts_attempted': 0,
            'restarts_successful': 0,
            'errors': []
        }
        
        try:
            # Deploy a test agent
            self.agent_counter += 1
            agent_name = f"restart_test_{self.agent_counter}"
            
            result = await self.deployment_system.deploy_agent(
                agent_name,
                {'script': 'test_agent.py', 'priority': 10}
            )
            
            if not result.get('success'):
                test_results['errors'].append("Initial deployment failed")
                return test_results
                
            original_pid = result.get('pid')
            
            # Kill the agent
            await asyncio.sleep(2)
            try:
                subprocess.run(['kill', '-9', str(original_pid)], capture_output=True)
                self.test_results['restarts_tested'] += 1
                test_results['restarts_attempted'] += 1
            except Exception as e:
                test_results['errors'].append(f"Failed to kill agent: {e}")
                
            # Wait for persistence system to restart it
            await asyncio.sleep(10)
            
            # Check if restarted
            current_status = await self.deployment_system.get_status()
            agent_info = current_status['agents'].get(agent_name, {})
            
            if agent_info.get('status') == 'running':
                new_pid = agent_info.get('pid')
                if new_pid and new_pid != original_pid:
                    test_results['restarts_successful'] += 1
                    test_results['success'] = True
                    logger.info(f"✅ Restart test passed: {original_pid} -> {new_pid}")
                else:
                    test_results['errors'].append("PID not changed after restart")
            else:
                test_results['errors'].append("Agent not running after restart attempt")
                
            # Clean up
            await self.deployment_system.stop_all_agents()
            
        except Exception as e:
            test_results['errors'].append(f"Restart test error: {str(e)}")
            logger.error(f"Restart test error: {e}")
            
        return test_results
        
    async def test_resource_monitoring(self) -> Dict[str, Any]:
        """Monitor system resources during testing"""
        test_results = {
            'test_name': 'resource_monitoring',
            'start_time': datetime.now().isoformat(),
            'success': False,
            'cpu_samples': [],
            'memory_samples': [],
            'process_counts': [],
            'errors': []
        }
        
        try:
            import psutil
            
            # Take resource samples
            for i in range(3):
                cpu_percent = psutil.cpu_percent(interval=1)
                memory_percent = psutil.virtual_memory().percent
                
                # Count test processes
                test_processes = 0
                for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                    try:
                        if 'test_agent.py' in ' '.join(proc.info['cmdline'] or []):
                            test_processes += 1
                    except:
                        pass
                        
                test_results['cpu_samples'].append(cpu_percent)
                test_results['memory_samples'].append(memory_percent)
                test_results['process_counts'].append(test_processes)
                
                self.test_results['resource_monitoring'].append({
                    'timestamp': datetime.now().isoformat(),
                    'cpu_percent': cpu_percent,
                    'memory_percent': memory_percent,
                    'test_processes': test_processes
                })
                
                await asyncio.sleep(2)
                
            # Check thresholds
            max_cpu = max(test_results['cpu_samples'])
            max_memory = max(test_results['memory_samples'])
            
            # Success if resources are within reasonable bounds
            test_results['success'] = max_cpu < 95 and max_memory < 90
            
            if max_cpu >= 95:
                test_results['errors'].append(f"High CPU usage: {max_cpu}%")
            if max_memory >= 90:
                test_results['errors'].append(f"High memory usage: {max_memory}%")
                
            logger.info(f"Resource monitoring: CPU max {max_cpu}%, Memory max {max_memory}%")
            
        except Exception as e:
            test_results['errors'].append(f"Resource monitoring error: {str(e)}")
            logger.error(f"Resource monitoring error: {e}")
            
        return test_results
        
    async def test_status_accuracy(self) -> Dict[str, Any]:
        """Test status reporting accuracy"""
        test_results = {
            'test_name': 'status_accuracy',
            'start_time': datetime.now().isoformat(),
            'success': False,
            'reported_count': 0,
            'actual_count': 0,
            'accuracy_percentage': 0,
            'errors': []
        }
        
        try:
            # Deploy some agents
            agents_to_deploy = random.randint(1, 3)
            
            for i in range(agents_to_deploy):
                self.agent_counter += 1
                agent_name = f"accuracy_test_{self.agent_counter}"
                await self.deployment_system.deploy_agent(
                    agent_name,
                    {'script': 'test_agent.py', 'priority': 5}
                )
                await asyncio.sleep(1)
                
            # Get reported status
            await asyncio.sleep(2)
            status = await self.deployment_system.get_status()
            reported_running = status['running']
            test_results['reported_count'] = reported_running
            
            # Count actual processes
            result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
            actual_count = 0
            for line in result.stdout.split('\n'):
                if 'test_agent.py' in line and 'grep' not in line:
                    actual_count += 1
                    
            test_results['actual_count'] = actual_count
            
            # Calculate accuracy
            if reported_running > 0:
                accuracy = min(actual_count / reported_running, 1.0) * 100
                test_results['accuracy_percentage'] = accuracy
                test_results['success'] = accuracy >= 80  # 80% accuracy threshold
                
                if accuracy < 80:
                    test_results['errors'].append(f"Low accuracy: {accuracy:.1f}%")
                    self.test_results['issues_found'].append({
                        'issue': 'status_accuracy_low',
                        'details': f"Reported: {reported_running}, Actual: {actual_count}",
                        'timestamp': datetime.now().isoformat()
                    })
            else:
                test_results['success'] = actual_count == 0
                
            logger.info(f"Status accuracy: Reported {reported_running}, Actual {actual_count}")
            
            # Clean up
            await self.deployment_system.stop_all_agents()
            
        except Exception as e:
            test_results['errors'].append(f"Status accuracy error: {str(e)}")
            logger.error(f"Status accuracy error: {e}")
            
        return test_results
        
    async def run_test_cycle(self, cycle_number: int) -> Dict[str, Any]:
        """Run a complete test cycle"""
        logger.info(f"Starting test cycle {cycle_number}")
        
        cycle_results = {
            'cycle_number': cycle_number,
            'start_time': datetime.now().isoformat(),
            'tests_run': [],
            'total_tests': 0,
            'passed_tests': 0,
            'failed_tests': 0
        }
        
        # List of test methods to run
        test_methods = [
            self.test_basic_deployment_cycle,
            self.test_restart_resilience,
            self.test_resource_monitoring,
            self.test_status_accuracy
        ]
        
        for test_method in test_methods:
            try:
                test_result = await test_method()
                cycle_results['tests_run'].append(test_result)
                cycle_results['total_tests'] += 1
                
                if test_result.get('success', False):
                    cycle_results['passed_tests'] += 1
                else:
                    cycle_results['failed_tests'] += 1
                    
                # Small delay between tests
                await asyncio.sleep(2)
                
            except Exception as e:
                logger.error(f"Test method {test_method.__name__} crashed: {e}")
                cycle_results['failed_tests'] += 1
                
        cycle_results['end_time'] = datetime.now().isoformat()
        self.test_results['cycles_completed'] += 1
        
        return cycle_results
        
    async def run_88_minute_test(self):
        """Run the full 88-minute test suite"""
        logger.info("Starting 88-minute comprehensive test suite")
        
        cycle = 0
        all_cycle_results = []
        
        while time.time() - self.start_time < self.test_duration:
            cycle += 1
            elapsed = time.time() - self.start_time
            remaining = self.test_duration - elapsed
            
            logger.info(f"\n{'='*70}")
            logger.info(f"CYCLE {cycle} - Elapsed: {elapsed/60:.1f}min, Remaining: {remaining/60:.1f}min")
            logger.info(f"{'='*70}")
            
            try:
                cycle_results = await self.run_test_cycle(cycle)
                all_cycle_results.append(cycle_results)
                
                # Log cycle summary
                logger.info(f"Cycle {cycle} Summary:")
                logger.info(f"  Tests: {cycle_results['passed_tests']}/{cycle_results['total_tests']} passed")
                logger.info(f"  Total Deployments: {self.test_results['successful_deployments']}/{self.test_results['total_deployments']}")
                logger.info(f"  Restart Tests: {self.test_results['restarts_tested']}")
                
                # Save intermediate results
                if cycle % 3 == 0:
                    await self._save_intermediate_results(all_cycle_results)
                    
                # Wait before next cycle (but not on the last cycle)
                if remaining > self.cycle_duration:
                    logger.info(f"Waiting {self.cycle_duration//60} minutes before next cycle...")
                    await asyncio.sleep(self.cycle_duration)
                    
            except Exception as e:
                logger.error(f"Cycle {cycle} failed: {e}")
                
        # Final cleanup
        await self.deployment_system.stop_all_agents()
        
        return all_cycle_results
        
    async def _save_intermediate_results(self, cycle_results: List[Dict]):
        """Save intermediate test results"""
        try:
            results_file = Path(f'/Users/nguythe/AiCan_2.0/logs/intermediate_results_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json')
            
            intermediate_data = {
                'test_metadata': self.test_results,
                'cycle_results': cycle_results,
                'timestamp': datetime.now().isoformat()
            }
            
            with open(results_file, 'w') as f:
                json.dump(intermediate_data, f, indent=2)
                
            logger.info(f"Intermediate results saved to {results_file}")
            
        except Exception as e:
            logger.error(f"Failed to save intermediate results: {e}")
            
    async def run(self):
        """Main test runner"""
        try:
            await self.setup()
            cycle_results = await self.run_88_minute_test()
            
            # Final results
            self.test_results['end_time'] = datetime.now().isoformat()
            self.test_results['duration_minutes'] = (time.time() - self.start_time) / 60
            
            # Calculate final statistics
            total_tests = sum(cycle.get('total_tests', 0) for cycle in cycle_results)
            passed_tests = sum(cycle.get('passed_tests', 0) for cycle in cycle_results)
            
            final_results = {
                'metadata': self.test_results,
                'cycle_results': cycle_results,
                'summary': {
                    'duration_minutes': self.test_results['duration_minutes'],
                    'cycles_completed': len(cycle_results),
                    'total_tests': total_tests,
                    'passed_tests': passed_tests,
                    'success_rate': (passed_tests / total_tests * 100) if total_tests > 0 else 0
                }
            }
            
            # Save final results
            results_file = Path(f'/Users/nguythe/AiCan_2.0/final_88min_results_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json')
            with open(results_file, 'w') as f:
                json.dump(final_results, f, indent=2)
                
            print("\n" + "="*70)
            print("88-MINUTE COMPREHENSIVE TEST COMPLETE")
            print("="*70)
            print(f"Duration: {self.test_results['duration_minutes']:.1f} minutes")
            print(f"Cycles Completed: {len(cycle_results)}")
            print(f"Total Tests: {total_tests}")
            print(f"Tests Passed: {passed_tests}")
            print(f"Success Rate: {(passed_tests / total_tests * 100) if total_tests > 0 else 0:.1f}%")
            print(f"Total Deployments: {self.test_results['successful_deployments']}/{self.test_results['total_deployments']}")
            print(f"Restart Tests: {self.test_results['restarts_tested']}")
            print(f"Results saved to: {results_file}")
            print("="*70)
            
        except Exception as e:
            logger.error(f"Test suite failed: {e}")
            import traceback
            traceback.print_exc()

async def main():
    """Run the comprehensive test suite"""
    test_suite = Comprehensive88MinTest()
    await test_suite.run()

if __name__ == "__main__":
    print("Starting comprehensive 88-minute OpenAI deployment test")
    print("This will run autonomously testing deployment, persistence, and monitoring")
    print("Press Ctrl+C to stop early")
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nTest interrupted by user")
    except Exception as e:
        print(f"\nTest failed with error: {e}")
        import traceback
        traceback.print_exc()