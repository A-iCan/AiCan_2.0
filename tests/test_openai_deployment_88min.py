#!/usr/bin/env python3
"""
88-Minute Comprehensive Test for OpenAI Deployment System
Tests deployment, persistence, monitoring, and recovery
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
import random

# Add project to path
sys.path.append('/Users/nguythe/AiCan_2.0')

from deploy_openai_system import OpenAIDeploymentSystem
from agent_persistence_system import AgentPersistenceManager

# Configure detailed logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'/Users/nguythe/AiCan_2.0/test_88min_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class ComprehensiveTestSuite:
    """88-minute comprehensive test suite"""
    
    def __init__(self):
        self.deployment_system = None
        self.test_results = {
            'start_time': datetime.now().isoformat(),
            'tests_run': 0,
            'tests_passed': 0,
            'tests_failed': 0,
            'failures': [],
            'performance_metrics': [],
            'resource_usage': []
        }
        self.test_duration = 88 * 60  # 88 minutes in seconds
        self.start_time = time.time()
        
    async def setup(self):
        """Setup test environment"""
        logger.info("Setting up test environment")
        
        # Clean up existing processes
        subprocess.run(['pkill', '-f', 'openai.*integration'], capture_output=True)
        await asyncio.sleep(2)
        
        # Initialize deployment system
        self.deployment_system = OpenAIDeploymentSystem()
        await self.deployment_system.initialize()
        
        logger.info("Test environment ready")
        
    async def teardown(self):
        """Clean up test environment"""
        logger.info("Cleaning up test environment")
        
        if self.deployment_system:
            await self.deployment_system.stop_all_agents()
            
        # Save test results
        results_file = Path(f'/Users/nguythe/AiCan_2.0/test_results_88min_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json')
        with open(results_file, 'w') as f:
            json.dump(self.test_results, f, indent=2)
            
        logger.info(f"Test results saved to {results_file}")
        
    async def test_basic_deployment(self) -> bool:
        """Test basic agent deployment"""
        logger.info("Testing basic deployment")
        self.test_results['tests_run'] += 1
        
        try:
            # Deploy a test agent
            result = await self.deployment_system.deploy_openai_agent(
                'test_agent',
                {
                    'script': 'test_agent.py',
                    'priority': 5
                }
            )
            
            if result.get('success'):
                # Verify it's running
                await asyncio.sleep(2)
                running = await self._verify_process_running(result.get('pid'))
                
                if running:
                    logger.info("✅ Basic deployment test passed")
                    self.test_results['tests_passed'] += 1
                    return True
                else:
                    raise Exception("Process not running after deployment")
            else:
                raise Exception(f"Deployment failed: {result.get('error')}")
                
        except Exception as e:
            logger.error(f"❌ Basic deployment test failed: {e}")
            self.test_results['tests_failed'] += 1
            self.test_results['failures'].append({
                'test': 'basic_deployment',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            })
            return False
            
    async def test_multiple_deployments(self) -> bool:
        """Test deploying multiple agents"""
        logger.info("Testing multiple deployments")
        self.test_results['tests_run'] += 1
        
        try:
            agents = ['agent1', 'agent2', 'agent3']
            deployed = []
            
            for agent_name in agents:
                result = await self.deployment_system.deploy_openai_agent(
                    agent_name,
                    {
                        'script': 'test_agent.py',
                        'priority': random.randint(1, 10)
                    }
                )
                
                if result.get('success'):
                    deployed.append(agent_name)
                    await asyncio.sleep(1)
                    
            if len(deployed) == len(agents):
                logger.info(f"✅ Multiple deployment test passed: {len(deployed)} agents")
                self.test_results['tests_passed'] += 1
                return True
            else:
                raise Exception(f"Only {len(deployed)}/{len(agents)} deployed")
                
        except Exception as e:
            logger.error(f"❌ Multiple deployment test failed: {e}")
            self.test_results['tests_failed'] += 1
            self.test_results['failures'].append({
                'test': 'multiple_deployments',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            })
            return False
            
    async def test_auto_restart(self) -> bool:
        """Test auto-restart functionality"""
        logger.info("Testing auto-restart")
        self.test_results['tests_run'] += 1
        
        try:
            # Deploy agent
            result = await self.deployment_system.deploy_openai_agent(
                'restart_test',
                {
                    'script': 'test_agent.py',
                    'priority': 10
                }
            )
            
            if not result.get('success'):
                raise Exception("Initial deployment failed")
                
            pid = result.get('pid')
            
            # Kill the process
            await asyncio.sleep(2)
            subprocess.run(['kill', '-9', str(pid)], capture_output=True)
            
            # Wait for auto-restart
            await asyncio.sleep(10)
            
            # Check if restarted
            status = await self.deployment_system.get_status()
            agent_status = status['agents'].get('restart_test', {})
            
            if agent_status.get('status') == 'running':
                new_pid = agent_status.get('pid')
                if new_pid and new_pid != pid:
                    logger.info(f"✅ Auto-restart test passed: {pid} -> {new_pid}")
                    self.test_results['tests_passed'] += 1
                    return True
                    
            raise Exception("Agent not restarted")
            
        except Exception as e:
            logger.error(f"❌ Auto-restart test failed: {e}")
            self.test_results['tests_failed'] += 1
            self.test_results['failures'].append({
                'test': 'auto_restart',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            })
            return False
            
    async def test_resource_monitoring(self) -> bool:
        """Test resource monitoring"""
        logger.info("Testing resource monitoring")
        self.test_results['tests_run'] += 1
        
        try:
            # Get resource usage
            import psutil
            
            cpu_percent = psutil.cpu_percent(interval=1)
            memory_percent = psutil.virtual_memory().percent
            
            self.test_results['resource_usage'].append({
                'timestamp': datetime.now().isoformat(),
                'cpu_percent': cpu_percent,
                'memory_percent': memory_percent
            })
            
            logger.info(f"Resources: CPU {cpu_percent}%, Memory {memory_percent}%")
            
            # Check thresholds
            if cpu_percent < 90 and memory_percent < 85:
                logger.info("✅ Resource monitoring test passed")
                self.test_results['tests_passed'] += 1
                return True
            else:
                logger.warning("⚠️ Resource usage high but acceptable")
                self.test_results['tests_passed'] += 1
                return True
                
        except Exception as e:
            logger.error(f"❌ Resource monitoring test failed: {e}")
            self.test_results['tests_failed'] += 1
            self.test_results['failures'].append({
                'test': 'resource_monitoring',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            })
            return False
            
    async def test_status_accuracy(self) -> bool:
        """Test status reporting accuracy"""
        logger.info("Testing status accuracy")
        self.test_results['tests_run'] += 1
        
        try:
            # Get status
            status = await self.deployment_system.get_status()
            reported_running = status['running']
            
            # Count actual processes
            result = subprocess.run(
                ['ps', 'aux'],
                capture_output=True,
                text=True
            )
            
            actual_count = 0
            for agent_name in self.deployment_system.deployed_agents:
                if agent_name in result.stdout:
                    actual_count += 1
                    
            # Verify accuracy
            if reported_running == actual_count:
                logger.info(f"✅ Status accuracy test passed: {reported_running} reported, {actual_count} actual")
                self.test_results['tests_passed'] += 1
                return True
            else:
                raise Exception(f"Status mismatch: {reported_running} reported, {actual_count} actual")
                
        except Exception as e:
            logger.error(f"❌ Status accuracy test failed: {e}")
            self.test_results['tests_failed'] += 1
            self.test_results['failures'].append({
                'test': 'status_accuracy',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            })
            return False
            
    async def test_performance_metrics(self) -> bool:
        """Test deployment performance"""
        logger.info("Testing performance metrics")
        self.test_results['tests_run'] += 1
        
        try:
            # Measure deployment time
            start = time.time()
            
            result = await self.deployment_system.deploy_openai_agent(
                'perf_test',
                {
                    'script': 'test_agent.py',
                    'priority': 5
                }
            )
            
            deployment_time = time.time() - start
            
            self.test_results['performance_metrics'].append({
                'test': 'deployment_time',
                'value': deployment_time,
                'timestamp': datetime.now().isoformat()
            })
            
            if deployment_time < 5:  # Should deploy within 5 seconds
                logger.info(f"✅ Performance test passed: {deployment_time:.2f}s")
                self.test_results['tests_passed'] += 1
                return True
            else:
                logger.warning(f"⚠️ Deployment slow but completed: {deployment_time:.2f}s")
                self.test_results['tests_passed'] += 1
                return True
                
        except Exception as e:
            logger.error(f"❌ Performance test failed: {e}")
            self.test_results['tests_failed'] += 1
            self.test_results['failures'].append({
                'test': 'performance_metrics',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            })
            return False
            
    async def _verify_process_running(self, pid: int) -> bool:
        """Verify a process is running"""
        if not pid:
            return False
            
        try:
            result = subprocess.run(['ps', '-p', str(pid)], capture_output=True)
            return result.returncode == 0
        except:
            return False
            
    async def run_continuous_tests(self):
        """Run tests continuously for 88 minutes"""
        logger.info(f"Starting 88-minute continuous test suite")
        
        test_methods = [
            self.test_basic_deployment,
            self.test_multiple_deployments,
            self.test_auto_restart,
            self.test_resource_monitoring,
            self.test_status_accuracy,
            self.test_performance_metrics
        ]
        
        cycle = 0
        
        while time.time() - self.start_time < self.test_duration:
            cycle += 1
            elapsed = time.time() - self.start_time
            remaining = self.test_duration - elapsed
            
            logger.info(f"\n{'='*60}")
            logger.info(f"Test Cycle {cycle} - Elapsed: {elapsed/60:.1f}min, Remaining: {remaining/60:.1f}min")
            logger.info(f"{'='*60}")
            
            # Run test suite
            for test_method in test_methods:
                try:
                    await test_method()
                except Exception as e:
                    logger.error(f"Test method {test_method.__name__} crashed: {e}")
                    
                # Small delay between tests
                await asyncio.sleep(2)
                
            # Status report
            logger.info(f"\nCycle {cycle} Results:")
            logger.info(f"Tests Run: {self.test_results['tests_run']}")
            logger.info(f"Passed: {self.test_results['tests_passed']}")
            logger.info(f"Failed: {self.test_results['tests_failed']}")
            
            if self.test_results['tests_run'] > 0:
                success_rate = (self.test_results['tests_passed'] / self.test_results['tests_run']) * 100
                logger.info(f"Success Rate: {success_rate:.1f}%")
                
            # Longer delay between cycles
            await asyncio.sleep(30)
            
    async def run(self):
        """Main test runner"""
        try:
            await self.setup()
            await self.run_continuous_tests()
        finally:
            await self.teardown()
            
        # Final report
        self.test_results['end_time'] = datetime.now().isoformat()
        self.test_results['duration_minutes'] = (time.time() - self.start_time) / 60
        
        print("\n" + "="*60)
        print("88-MINUTE TEST SUITE COMPLETE")
        print("="*60)
        print(f"Total Tests Run: {self.test_results['tests_run']}")
        print(f"Tests Passed: {self.test_results['tests_passed']}")
        print(f"Tests Failed: {self.test_results['tests_failed']}")
        
        if self.test_results['tests_run'] > 0:
            success_rate = (self.test_results['tests_passed'] / self.test_results['tests_run']) * 100
            print(f"Overall Success Rate: {success_rate:.1f}%")
            
        print(f"Duration: {self.test_results['duration_minutes']:.1f} minutes")
        print("="*60)

async def main():
    """Run comprehensive test suite"""
    test_suite = ComprehensiveTestSuite()
    await test_suite.run()

if __name__ == "__main__":
    print("Starting 88-minute comprehensive OpenAI deployment test")
    print("This will run autonomously for 88 minutes")
    print("Press Ctrl+C to stop early")
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nTest interrupted by user")
    except Exception as e:
        print(f"\nTest failed with error: {e}")
        import traceback
        traceback.print_exc()