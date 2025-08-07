#!/usr/bin/env python3
"""
Simplified OpenAI Deployment System - Self-contained version
"""

import asyncio
import json
import logging
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional

# Add project to path
sys.path.append('/Users/nguythe/AiCan_2.0')

from agent_persistence_system import AgentPersistenceManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class SimpleOpenAIDeployment:
    """Simplified OpenAI deployment without complex dependencies"""
    
    def __init__(self):
        self.persistence_manager = None
        self.deployed_agents = {}
        self.status_file = Path("/Users/nguythe/AiCan_2.0/simple_openai_deployment_status.json")
        self.log_dir = Path("/Users/nguythe/AiCan_2.0/logs/simple_openai_deployment")
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
    async def initialize(self):
        """Initialize the deployment system"""
        logger.info("Initializing Simple OpenAI Deployment System")
        
        # Initialize persistence manager
        self.persistence_manager = AgentPersistenceManager()
        await self.persistence_manager.start()
        
        # Load existing status
        self._load_status()
        
        return True
        
    def _load_status(self):
        """Load existing deployment status"""
        if self.status_file.exists():
            try:
                with open(self.status_file, 'r') as f:
                    data = json.load(f)
                    self.deployed_agents = data.get('deployed_agents', {})
            except Exception as e:
                logger.error(f"Failed to load status: {e}")
                
    def _save_status(self):
        """Save deployment status"""
        try:
            status = {
                'timestamp': datetime.now().isoformat(),
                'deployed_agents': self.deployed_agents,
                'active_count': len([a for a in self.deployed_agents.values() if a.get('status') == 'running']),
                'total_count': len(self.deployed_agents)
            }
            with open(self.status_file, 'w') as f:
                json.dump(status, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save status: {e}")
            
    async def deploy_agent(self, agent_name: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """Deploy a single agent with persistence"""
        logger.info(f"Deploying agent: {agent_name}")
        
        try:
            # Prepare agent configuration
            agent_config = {
                'name': agent_name,
                'script': config.get('script', 'test_agent.py'),
                'type': 'openai_integration',
                'priority': config.get('priority', 5),
                'restart_on_failure': True,
                'max_restarts': 10,
                'args': config.get('args', []),
                'env': {
                    'AGENT_NAME': agent_name
                }
            }
            
            # Deploy with persistence manager
            if self.persistence_manager:
                result = await self.persistence_manager.deploy_agent(agent_config)
                
                # Verify actual deployment
                await asyncio.sleep(2)
                is_running = await self._verify_agent_running(agent_name, result.get('pid'))
                
                if is_running:
                    self.deployed_agents[agent_name] = {
                        'pid': result.get('pid'),
                        'status': 'running',
                        'deployed_at': datetime.now().isoformat(),
                        'config': config
                    }
                    logger.info(f"✅ Successfully deployed {agent_name} with PID {result.get('pid')}")
                else:
                    logger.error(f"❌ Failed to verify {agent_name} deployment")
                    return {'success': False, 'error': 'Verification failed'}
            else:
                logger.error("Persistence manager not initialized")
                return {'success': False, 'error': 'No persistence manager'}
                
            self._save_status()
            return {'success': True, 'pid': result.get('pid')}
            
        except Exception as e:
            logger.error(f"Failed to deploy {agent_name}: {e}")
            return {'success': False, 'error': str(e)}
            
    async def _verify_agent_running(self, agent_name: str, pid: Optional[int]) -> bool:
        """Verify agent is actually running"""
        if not pid:
            return False
            
        try:
            # Check if PID exists
            result = subprocess.run(['ps', '-p', str(pid)], capture_output=True, text=True)
            return result.returncode == 0
        except Exception as e:
            logger.error(f"Failed to verify PID {pid}: {e}")
            return False
            
    async def deploy_all_test_agents(self) -> Dict[str, Any]:
        """Deploy test agents for verification"""
        logger.info("Starting deployment of test agents")
        
        agents_config = {
            'test_agent_1': {
                'script': 'test_agent.py',
                'priority': 10,
                'description': 'Test agent 1'
            },
            'test_agent_2': {
                'script': 'test_agent.py',
                'priority': 8,
                'description': 'Test agent 2'
            },
            'test_agent_3': {
                'script': 'test_agent.py',
                'priority': 7,
                'description': 'Test agent 3'
            }
        }
        
        results = {}
        successful = 0
        failed = 0
        
        for agent_name, config in agents_config.items():
            result = await self.deploy_agent(agent_name, config)
            results[agent_name] = result
            
            if result.get('success'):
                successful += 1
            else:
                failed += 1
                
            # Small delay between deployments
            await asyncio.sleep(1)
            
        # Verify actual running count
        actual_running = await self.verify_all_agents()
        
        summary = {
            'timestamp': datetime.now().isoformat(),
            'attempted': len(agents_config),
            'successful': successful,
            'failed': failed,
            'actual_running': actual_running,
            'results': results
        }
        
        logger.info(f"Deployment complete: {actual_running}/{len(agents_config)} agents running")
        return summary
        
    async def verify_all_agents(self) -> int:
        """Verify all agents are actually running"""
        running_count = 0
        
        for agent_name, agent_data in self.deployed_agents.items():
            pid = agent_data.get('pid')
            if await self._verify_agent_running(agent_name, pid):
                running_count += 1
                agent_data['status'] = 'running'
            else:
                agent_data['status'] = 'stopped'
                
        self._save_status()
        return running_count
        
    async def stop_all_agents(self):
        """Stop all deployed agents"""
        logger.info("Stopping all agents")
        
        for agent_name, agent_data in self.deployed_agents.items():
            pid = agent_data.get('pid')
            if pid:
                try:
                    subprocess.run(['kill', '-TERM', str(pid)])
                    logger.info(f"Stopped {agent_name} (PID: {pid})")
                except Exception as e:
                    logger.error(f"Failed to stop {agent_name}: {e}")
                    
        self.deployed_agents.clear()
        self._save_status()
        
    async def get_status(self) -> Dict[str, Any]:
        """Get current deployment status"""
        actual_running = await self.verify_all_agents()
        
        return {
            'timestamp': datetime.now().isoformat(),
            'total_agents': len(self.deployed_agents),
            'running': actual_running,
            'stopped': len(self.deployed_agents) - actual_running,
            'agents': self.deployed_agents
        }

async def main():
    """Main deployment function"""
    deployment_system = SimpleOpenAIDeployment()
    
    try:
        # Initialize system
        await deployment_system.initialize()
        
        # Deploy all agents
        result = await deployment_system.deploy_all_test_agents()
        
        print("\n" + "="*60)
        print("Simple OpenAI Deployment Results")
        print("="*60)
        print(f"Attempted: {result['attempted']}")
        print(f"Successful: {result['successful']}")
        print(f"Failed: {result['failed']}")
        print(f"Actually Running: {result['actual_running']}")
        print("="*60)
        
        # Monitor for 30 seconds
        for i in range(6):
            await asyncio.sleep(5)
            status = await deployment_system.get_status()
            print(f"Check {i+1}: {status['running']}/{status['total_agents']} agents running")
        
        # Final status
        final_status = await deployment_system.get_status()
        print("\nFinal Status:")
        print(f"Running: {final_status['running']}/{final_status['total_agents']} agents")
        
    except KeyboardInterrupt:
        logger.info("Deployment interrupted")
        await deployment_system.stop_all_agents()
    except Exception as e:
        logger.error(f"Deployment failed: {e}")
        import traceback
        traceback.print_exc()
        
if __name__ == "__main__":
    asyncio.run(main())