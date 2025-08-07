#!/usr/bin/env python3
"""
Agent Persistence System - Ensures 100% uptime for all agents
Provides auto-restart, resource monitoring, and health checks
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
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List, Optional, Callable
from collections import defaultdict

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class AgentConfig:
    """Configuration for an agent"""
    name: str
    script: str
    type: str = 'generic'
    priority: int = 5
    restart_on_failure: bool = True
    max_restarts: int = 10
    restart_delay: int = 5
    env: Dict[str, str] = None
    args: List[str] = None
    
    def __post_init__(self):
        if self.env is None:
            self.env = {}
        if self.args is None:
            self.args = []

@dataclass 
class AgentStatus:
    """Status of a running agent"""
    name: str
    pid: Optional[int] = None
    status: str = 'stopped'  # stopped, starting, running, failed
    last_heartbeat: Optional[datetime] = None
    restart_count: int = 0
    last_restart: Optional[datetime] = None
    cpu_percent: float = 0.0
    memory_percent: float = 0.0
    
class CircuitBreaker:
    """Circuit breaker for failing agents"""
    
    def __init__(self, failure_threshold: int = 5, reset_timeout: int = 300):
        self.failure_threshold = failure_threshold
        self.reset_timeout = reset_timeout
        self.failures = defaultdict(int)
        self.last_failure_time = {}
        
    def record_failure(self, agent_name: str):
        """Record a failure for an agent"""
        self.failures[agent_name] += 1
        self.last_failure_time[agent_name] = datetime.now()
        
    def is_open(self, agent_name: str) -> bool:
        """Check if circuit is open (too many failures)"""
        if agent_name not in self.failures:
            return False
            
        # Reset if timeout passed
        if agent_name in self.last_failure_time:
            time_since_failure = (datetime.now() - self.last_failure_time[agent_name]).seconds
            if time_since_failure > self.reset_timeout:
                self.reset(agent_name)
                return False
                
        return self.failures[agent_name] >= self.failure_threshold
        
    def reset(self, agent_name: str):
        """Reset circuit breaker for agent"""
        self.failures[agent_name] = 0
        if agent_name in self.last_failure_time:
            del self.last_failure_time[agent_name]

class AgentPersistenceManager:
    """
    Manages agent persistence with auto-restart and monitoring
    """
    
    # Resource thresholds
    MAX_MEMORY_PERCENT = 85
    MAX_CPU_PERCENT = 90
    HEARTBEAT_INTERVAL = 30
    HEALTH_CHECK_INTERVAL = 120
    MAX_RESTARTS_PER_HOUR = 10
    
    def __init__(self, config_file: str = None):
        self.config_file = config_file or "/Users/nguythe/AiCan_2.0/persistence_config.json"
        self.agents: Dict[str, AgentConfig] = {}
        self.statuses: Dict[str, AgentStatus] = {}
        self.processes: Dict[str, subprocess.Popen] = {}
        self.circuit_breaker = CircuitBreaker()
        self.running = False
        self.monitor_task = None
        self.status_file = Path("/Users/nguythe/AiCan_2.0/persistence_status.json")
        self.log_dir = Path("/Users/nguythe/AiCan_2.0/logs/persistence")
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # Load configuration
        self._load_config()
        
    def _load_config(self):
        """Load persistence configuration"""
        if Path(self.config_file).exists():
            try:
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    for agent_data in config.get('agents', []):
                        agent_config = AgentConfig(**agent_data)
                        self.agents[agent_config.name] = agent_config
            except Exception as e:
                logger.error(f"Failed to load config: {e}")
                
    def _save_status(self):
        """Save current status to file"""
        try:
            status = {
                'timestamp': datetime.now().isoformat(),
                'running': self.running,
                'agents': {}
            }
            
            for name, agent_status in self.statuses.items():
                status['agents'][name] = {
                    'pid': agent_status.pid,
                    'status': agent_status.status,
                    'restart_count': agent_status.restart_count,
                    'cpu_percent': agent_status.cpu_percent,
                    'memory_percent': agent_status.memory_percent,
                    'last_heartbeat': agent_status.last_heartbeat.isoformat() if agent_status.last_heartbeat else None
                }
                
            with open(self.status_file, 'w') as f:
                json.dump(status, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save status: {e}")
            
    async def start(self):
        """Start the persistence manager"""
        if self.running:
            logger.warning("Persistence manager already running")
            return
            
        logger.info("Starting Agent Persistence Manager")
        self.running = True
        
        # Start monitoring task
        self.monitor_task = asyncio.create_task(self._monitor_loop())
        
        # Register signal handlers
        signal.signal(signal.SIGTERM, self._handle_shutdown)
        signal.signal(signal.SIGINT, self._handle_shutdown)
        
        logger.info("Agent Persistence Manager started")
        
    def _handle_shutdown(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"Received signal {signum}, shutting down...")
        asyncio.create_task(self.stop())
        
    async def stop(self):
        """Stop the persistence manager"""
        logger.info("Stopping Agent Persistence Manager")
        self.running = False
        
        # Cancel monitor task
        if self.monitor_task:
            self.monitor_task.cancel()
            
        # Stop all agents
        for agent_name in list(self.processes.keys()):
            await self.stop_agent(agent_name)
            
        self._save_status()
        logger.info("Agent Persistence Manager stopped")
        
    async def deploy_agent(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Deploy an agent with persistence"""
        agent_config = AgentConfig(**config)
        agent_name = agent_config.name
        
        # Check circuit breaker
        if self.circuit_breaker.is_open(agent_name):
            logger.error(f"Circuit breaker open for {agent_name}")
            return {'success': False, 'error': 'Circuit breaker open'}
            
        # Add to managed agents
        self.agents[agent_name] = agent_config
        self.statuses[agent_name] = AgentStatus(name=agent_name)
        
        # Start the agent
        result = await self._start_agent(agent_name)
        
        if result['success']:
            logger.info(f"Successfully deployed {agent_name}")
        else:
            logger.error(f"Failed to deploy {agent_name}: {result.get('error')}")
            
        self._save_status()
        return result
        
    async def _start_agent(self, agent_name: str) -> Dict[str, Any]:
        """Start a single agent"""
        if agent_name not in self.agents:
            return {'success': False, 'error': 'Agent not configured'}
            
        agent_config = self.agents[agent_name]
        agent_status = self.statuses[agent_name]
        
        # Check if already running
        if agent_name in self.processes:
            process = self.processes[agent_name]
            if process.poll() is None:
                return {'success': True, 'pid': process.pid, 'message': 'Already running'}
                
        # Check restart limits
        if agent_status.last_restart:
            time_since_restart = (datetime.now() - agent_status.last_restart).seconds
            if time_since_restart < 3600:  # Within last hour
                if agent_status.restart_count >= self.MAX_RESTARTS_PER_HOUR:
                    logger.error(f"Max restarts exceeded for {agent_name}")
                    self.circuit_breaker.record_failure(agent_name)
                    return {'success': False, 'error': 'Max restarts exceeded'}
                    
        # Check system resources
        if not self._check_resources():
            return {'success': False, 'error': 'Insufficient resources'}
            
        try:
            # Prepare environment
            env = os.environ.copy()
            env.update(agent_config.env)
            
            # Start process
            cmd = [sys.executable, agent_config.script] + agent_config.args
            
            logger.info(f"Starting {agent_name}: {' '.join(cmd)}")
            
            process = subprocess.Popen(
                cmd,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd='/Users/nguythe/AiCan_2.0'
            )
            
            # Wait briefly to check if it started
            await asyncio.sleep(1)
            
            if process.poll() is None:
                # Process is running
                self.processes[agent_name] = process
                agent_status.pid = process.pid
                agent_status.status = 'running'
                agent_status.last_heartbeat = datetime.now()
                agent_status.restart_count += 1
                agent_status.last_restart = datetime.now()
                
                logger.info(f"Started {agent_name} with PID {process.pid}")
                return {'success': True, 'pid': process.pid}
            else:
                # Process failed immediately
                logger.error(f"Agent {agent_name} failed to start")
                self.circuit_breaker.record_failure(agent_name)
                return {'success': False, 'error': 'Process failed to start'}
                
        except Exception as e:
            logger.error(f"Failed to start {agent_name}: {e}")
            self.circuit_breaker.record_failure(agent_name)
            return {'success': False, 'error': str(e)}
            
    async def stop_agent(self, agent_name: str):
        """Stop a single agent"""
        if agent_name not in self.processes:
            return
            
        process = self.processes[agent_name]
        if process.poll() is None:
            logger.info(f"Stopping {agent_name} (PID: {process.pid})")
            process.terminate()
            
            # Wait for graceful shutdown
            try:
                await asyncio.wait_for(
                    asyncio.create_task(self._wait_for_process(process)),
                    timeout=5.0
                )
            except asyncio.TimeoutError:
                logger.warning(f"Force killing {agent_name}")
                process.kill()
                
        del self.processes[agent_name]
        if agent_name in self.statuses:
            self.statuses[agent_name].status = 'stopped'
            self.statuses[agent_name].pid = None
            
    async def _wait_for_process(self, process):
        """Wait for process to terminate"""
        while process.poll() is None:
            await asyncio.sleep(0.1)
            
    def _check_resources(self) -> bool:
        """Check system resources"""
        try:
            memory_percent = psutil.virtual_memory().percent
            cpu_percent = psutil.cpu_percent(interval=1)
            
            if memory_percent > self.MAX_MEMORY_PERCENT:
                logger.warning(f"Memory usage too high: {memory_percent}%")
                return False
                
            if cpu_percent > self.MAX_CPU_PERCENT:
                logger.warning(f"CPU usage too high: {cpu_percent}%")
                return False
                
            return True
        except Exception as e:
            logger.error(f"Failed to check resources: {e}")
            return True
            
    async def _monitor_loop(self):
        """Main monitoring loop"""
        logger.info("Starting monitoring loop")
        
        while self.running:
            try:
                # Check each agent
                for agent_name in list(self.agents.keys()):
                    await self._check_agent(agent_name)
                    
                # Update resource usage
                self._update_resource_usage()
                
                # Save status
                self._save_status()
                
                # Wait before next check
                await asyncio.sleep(self.HEARTBEAT_INTERVAL)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Monitor loop error: {e}")
                await asyncio.sleep(5)
                
    async def _check_agent(self, agent_name: str):
        """Check and potentially restart an agent"""
        agent_config = self.agents.get(agent_name)
        agent_status = self.statuses.get(agent_name)
        
        if not agent_config or not agent_status:
            return
            
        # Check if process is running
        if agent_name in self.processes:
            process = self.processes[agent_name]
            
            if process.poll() is not None:
                # Process has terminated
                logger.warning(f"Agent {agent_name} has terminated")
                agent_status.status = 'failed'
                
                # Clean up process
                del self.processes[agent_name]
                
                # Attempt restart if configured
                if agent_config.restart_on_failure and not self.circuit_breaker.is_open(agent_name):
                    logger.info(f"Attempting to restart {agent_name}")
                    await asyncio.sleep(agent_config.restart_delay)
                    await self._start_agent(agent_name)
            else:
                # Process is running, update heartbeat
                agent_status.last_heartbeat = datetime.now()
                agent_status.status = 'running'
        else:
            # No process, attempt to start if should be running
            if agent_status.status != 'stopped' and agent_config.restart_on_failure:
                if not self.circuit_breaker.is_open(agent_name):
                    logger.info(f"Starting missing agent {agent_name}")
                    await self._start_agent(agent_name)
                    
    def _update_resource_usage(self):
        """Update resource usage for all agents"""
        for agent_name, process in self.processes.items():
            if process.poll() is None:
                try:
                    p = psutil.Process(process.pid)
                    agent_status = self.statuses.get(agent_name)
                    if agent_status:
                        agent_status.cpu_percent = p.cpu_percent()
                        agent_status.memory_percent = p.memory_percent()
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
                    
    async def get_status(self) -> Dict[str, Any]:
        """Get current status of all agents"""
        return {
            'timestamp': datetime.now().isoformat(),
            'running': self.running,
            'agents': {
                name: {
                    'status': status.status,
                    'pid': status.pid,
                    'restart_count': status.restart_count,
                    'cpu_percent': status.cpu_percent,
                    'memory_percent': status.memory_percent
                }
                for name, status in self.statuses.items()
            }
        }

# Test function
async def test_persistence():
    """Test the persistence system"""
    manager = AgentPersistenceManager()
    await manager.start()
    
    # Deploy a test agent
    test_config = {
        'name': 'test_agent',
        'script': 'test_agent.py',
        'type': 'test',
        'priority': 5,
        'restart_on_failure': True,
        'max_restarts': 3
    }
    
    result = await manager.deploy_agent(test_config)
    print(f"Deploy result: {result}")
    
    # Monitor for 30 seconds
    for _ in range(6):
        await asyncio.sleep(5)
        status = await manager.get_status()
        print(f"Status: {status}")
        
    await manager.stop()

if __name__ == "__main__":
    asyncio.run(test_persistence())