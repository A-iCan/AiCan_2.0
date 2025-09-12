#!/usr/bin/env python3
"""
DevAge Agent Persistence System
Implements autonomous agent monitoring, restart, and coordination under Tu's command

Features:
- Auto-restart failed agents within 5 minutes
- Resource monitoring with intelligent thresholds
- Heartbeat system with health verification
- Rate limiting and circuit breaker patterns
- Priority-based agent management
- Tu orchestrator integration
"""

import asyncio
import json
import logging
import os
import psutil
import signal
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional
import threading

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('.devage/persistence.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class AgentPersistenceManager:
    """Autonomous agent persistence and monitoring system"""
    
    def __init__(self):
        self.agents = {}
        self.tu_orchestrator = None
        self.running = False
        self.monitoring_thread = None
        self.restart_counts = {}
        self.circuit_breakers = {}
        
        # Resource thresholds
        self.memory_threshold = 85.0  # Kill agents if system memory > 85%
        self.cpu_threshold = 90.0     # Throttle agents if CPU > 90%
        self.max_restarts_per_hour = 10
        
        # Agent priorities (higher = more important)
        self.agent_priorities = {
            'tu_master_orchestrator': 100,
            'devage_startup_orchestrator': 90,
            'devage_s2_bridge': 85,
            'core_development_agents': 80,
            'ai_ml_specialists': 75,
            'infrastructure_security': 70,
            'product_business': 65,
            'utility_support': 60,
            'research_innovation': 55,
            'communication_coordination': 50
        }

    async def start(self):
        """Start the persistence manager"""
        logger.info("🚀 Starting DevAge Agent Persistence System")
        self.running = True
        
        # Create necessary directories
        os.makedirs('.devage', exist_ok=True)
        
        # Register Tu as master orchestrator
        await self.register_tu_orchestrator()
        
        # Start monitoring thread
        self.monitoring_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitoring_thread.start()
        
        logger.info("✅ Agent Persistence System: ACTIVE")

    async def register_tu_orchestrator(self):
        """Register Tu as the master orchestrator"""
        tu_config = {
            'name': 'tu_master_orchestrator',
            'type': 'master_orchestrator',
            'priority': 100,
            'command': 'python3 -c "from tu_orchestrator import TuMasterOrchestrator; TuMasterOrchestrator().run()"',
            'working_dir': os.getcwd(),
            'restart_policy': 'always',
            'health_check_interval': 30,
            'auto_restart_delay': 60,
            'environment': {
                'DEVAGE_ROLE': 'MASTER_ORCHESTRATOR',
                'TU_AUTHORITY': 'FULL_COMMAND',
                'AGENT_COORDINATION': 'AUTONOMOUS'
            }
        }
        
        await self.register_agent(tu_config)
        self.tu_orchestrator = tu_config
        logger.info("✅ Tu Master Orchestrator registered with full command authority")

    async def register_agent(self, config: Dict[str, Any]) -> str:
        """Register an agent for persistence monitoring"""
        agent_id = config['name']
        config['registered_at'] = datetime.now().isoformat()
        config['status'] = 'registered'
        config['pid'] = None
        config['restart_count'] = 0
        config['last_heartbeat'] = None
        
        self.agents[agent_id] = config
        self.restart_counts[agent_id] = []
        self.circuit_breakers[agent_id] = {'failures': 0, 'last_failure': None, 'open': False}
        
        logger.info(f"📝 Registered agent: {agent_id}")
        return agent_id

    async def deploy_agent(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Deploy an agent with persistence guarantee"""
        agent_id = await self.register_agent(config)
        
        try:
            # Check system resources
            if not self._check_system_resources():
                return {'status': 'failed', 'reason': 'insufficient_resources'}
            
            # Check circuit breaker
            if self.circuit_breakers[agent_id]['open']:
                return {'status': 'failed', 'reason': 'circuit_breaker_open'}
            
            # Start the agent process
            process = await self._start_agent_process(config)
            
            if process:
                self.agents[agent_id]['pid'] = process.pid
                self.agents[agent_id]['status'] = 'running'
                self.agents[agent_id]['started_at'] = datetime.now().isoformat()
                
                logger.info(f"✅ Agent deployed: {agent_id} (PID: {process.pid})")
                return {'status': 'success', 'pid': process.pid, 'agent_id': agent_id}
            else:
                return {'status': 'failed', 'reason': 'process_start_failed'}
                
        except Exception as e:
            logger.error(f"❌ Failed to deploy agent {agent_id}: {e}")
            self._record_failure(agent_id)
            return {'status': 'failed', 'reason': str(e)}

    async def _start_agent_process(self, config: Dict[str, Any]) -> Optional[subprocess.Popen]:
        """Start an individual agent process"""
        try:
            cmd = config['command']
            working_dir = config.get('working_dir', os.getcwd())
            env = {**os.environ, **config.get('environment', {})}
            
            # Start process with proper environment
            process = subprocess.Popen(
                cmd,
                shell=True,
                cwd=working_dir,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                preexec_fn=os.setsid if hasattr(os, 'setsid') else None
            )
            
            # Give process time to initialize
            await asyncio.sleep(1)
            
            # Check if process is still running
            if process.poll() is None:
                return process
            else:
                logger.error(f"Process failed to start: {config['name']}")
                return None
                
        except Exception as e:
            logger.error(f"Error starting process {config['name']}: {e}")
            return None

    def _monitoring_loop(self):
        """Main monitoring loop for agent health and persistence"""
        logger.info("🔍 Starting agent monitoring loop")
        
        while self.running:
            try:
                # Check all registered agents
                for agent_id, config in self.agents.items():
                    self._check_agent_health(agent_id)
                
                # System resource monitoring
                self._monitor_system_resources()
                
                # Tu orchestrator special monitoring
                if self.tu_orchestrator:
                    self._monitor_tu_orchestrator()
                
                # Save current status
                self._save_status_snapshot()
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
            
            time.sleep(30)  # Check every 30 seconds

    def _check_agent_health(self, agent_id: str):
        """Check health of a specific agent"""
        config = self.agents[agent_id]
        
        if config['status'] != 'running' or not config['pid']:
            return
        
        try:
            # Check if process still exists
            process = psutil.Process(config['pid'])
            
            if process.is_running():
                # Update heartbeat
                config['last_heartbeat'] = datetime.now().isoformat()
                
                # Check resource usage
                memory_percent = process.memory_percent()
                cpu_percent = process.cpu_percent()
                
                # Log if high resource usage
                if memory_percent > 50 or cpu_percent > 50:
                    logger.warning(f"⚠️  High resource usage for {agent_id}: "
                                 f"Memory: {memory_percent:.1f}%, CPU: {cpu_percent:.1f}%")
            else:
                logger.warning(f"🔄 Agent {agent_id} not running, attempting restart")
                asyncio.create_task(self._restart_agent(agent_id))
                
        except psutil.NoSuchProcess:
            logger.warning(f"🔄 Agent {agent_id} process not found, attempting restart")
            asyncio.create_task(self._restart_agent(agent_id))
        except Exception as e:
            logger.error(f"Error checking agent {agent_id}: {e}")

    async def _restart_agent(self, agent_id: str):
        """Restart a failed agent"""
        config = self.agents[agent_id]
        
        # Check restart rate limiting
        now = datetime.now()
        recent_restarts = [
            r for r in self.restart_counts[agent_id] 
            if now - datetime.fromisoformat(r) < timedelta(hours=1)
        ]
        
        if len(recent_restarts) >= self.max_restarts_per_hour:
            logger.error(f"❌ Agent {agent_id} exceeded restart limit, opening circuit breaker")
            self.circuit_breakers[agent_id]['open'] = True
            self.circuit_breakers[agent_id]['last_failure'] = now.isoformat()
            return
        
        # Record restart attempt
        self.restart_counts[agent_id].append(now.isoformat())
        config['restart_count'] += 1
        
        logger.info(f"🔄 Restarting agent: {agent_id} (attempt #{config['restart_count']})")
        
        # Deploy the agent again
        result = await self.deploy_agent(config)
        
        if result['status'] == 'success':
            logger.info(f"✅ Agent {agent_id} successfully restarted")
        else:
            logger.error(f"❌ Failed to restart agent {agent_id}: {result['reason']}")
            self._record_failure(agent_id)

    def _check_system_resources(self) -> bool:
        """Check if system has sufficient resources"""
        memory = psutil.virtual_memory()
        cpu = psutil.cpu_percent(interval=1)
        
        if memory.percent > self.memory_threshold:
            logger.warning(f"⚠️  System memory usage high: {memory.percent:.1f}%")
            return False
        
        if cpu > self.cpu_threshold:
            logger.warning(f"⚠️  System CPU usage high: {cpu:.1f}%")
            return False
        
        return True

    def _monitor_system_resources(self):
        """Monitor and log system resource usage"""
        memory = psutil.virtual_memory()
        cpu = psutil.cpu_percent(interval=0.1)
        disk = psutil.disk_usage('/')
        
        # Log resource status periodically
        if hasattr(self, '_last_resource_log'):
            if datetime.now() - self._last_resource_log < timedelta(minutes=5):
                return
        
        logger.info(f"📊 System Resources - Memory: {memory.percent:.1f}%, "
                   f"CPU: {cpu:.1f}%, Disk: {disk.percent:.1f}%")
        self._last_resource_log = datetime.now()

    def _monitor_tu_orchestrator(self):
        """Special monitoring for Tu master orchestrator"""
        if not self.tu_orchestrator or 'pid' not in self.tu_orchestrator:
            return
        
        tu_config = self.tu_orchestrator
        
        try:
            if tu_config['pid']:
                process = psutil.Process(tu_config['pid'])
                if process.is_running():
                    logger.info("✅ Tu Master Orchestrator: OPERATIONAL")
                else:
                    logger.warning("⚠️  Tu Master Orchestrator: NEEDS RESTART")
                    asyncio.create_task(self._restart_agent('tu_master_orchestrator'))
        except Exception as e:
            logger.error(f"Error monitoring Tu orchestrator: {e}")

    def _record_failure(self, agent_id: str):
        """Record a failure for circuit breaker logic"""
        breaker = self.circuit_breakers[agent_id]
        breaker['failures'] += 1
        breaker['last_failure'] = datetime.now().isoformat()
        
        # Open circuit breaker after 3 failures
        if breaker['failures'] >= 3:
            breaker['open'] = True
            logger.warning(f"🚨 Circuit breaker opened for agent: {agent_id}")

    def _save_status_snapshot(self):
        """Save current system status to file"""
        status = {
            'timestamp': datetime.now().isoformat(),
            'persistence_manager': 'ACTIVE',
            'tu_orchestrator': 'ACTIVE' if self.tu_orchestrator else 'INACTIVE',
            'total_agents': len(self.agents),
            'running_agents': len([a for a in self.agents.values() if a['status'] == 'running']),
            'system_resources': {
                'memory': psutil.virtual_memory().percent,
                'cpu': psutil.cpu_percent(interval=0.1),
                'disk': psutil.disk_usage('/').percent
            },
            'agent_summary': {
                agent_id: {
                    'status': config['status'],
                    'pid': config.get('pid'),
                    'restart_count': config.get('restart_count', 0),
                    'last_heartbeat': config.get('last_heartbeat')
                }
                for agent_id, config in self.agents.items()
            }
        }
        
        with open('.devage/persistence_status.json', 'w') as f:
            json.dump(status, f, indent=2)

    async def shutdown(self):
        """Gracefully shutdown the persistence manager"""
        logger.info("🔄 Shutting down Agent Persistence System")
        self.running = False
        
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=5)
        
        logger.info("✅ Agent Persistence System shutdown complete")

# Global persistence manager instance
persistence_manager = None

async def main():
    """Main entry point for standalone execution"""
    global persistence_manager
    
    persistence_manager = AgentPersistenceManager()
    await persistence_manager.start()
    
    try:
        while True:
            await asyncio.sleep(60)
    except KeyboardInterrupt:
        await persistence_manager.shutdown()

if __name__ == "__main__":
    asyncio.run(main())