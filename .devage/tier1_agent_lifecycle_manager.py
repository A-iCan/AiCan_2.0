#!/usr/bin/env python3
"""
Tier 1 Agent Lifecycle Manager - Enterprise Implementation
Based on Google Vertex AI + Microsoft Semantic Kernel patterns
Tu-Authorized for immediate deployment
"""

import asyncio
import json
import logging
import os
import psutil
import subprocess
import time
from datetime import datetime, UTC
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum
import signal
import threading
import queue

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - AgentLifecycleManager - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class AgentStatus(Enum):
    SPAWNING = "spawning"
    RUNNING = "running"
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    TERMINATING = "terminating"
    FAILED = "failed"

@dataclass
class AgentSpec:
    """Agent specification based on enterprise patterns"""
    name: str
    category: str
    priority: int
    resource_requirements: Dict[str, Any]
    health_check_interval: int
    restart_policy: str
    max_restarts: int
    command: List[str]
    working_dir: str
    environment: Dict[str, str]

@dataclass
class AgentInstance:
    """Running agent instance tracking"""
    spec: AgentSpec
    pid: Optional[int]
    status: AgentStatus
    started_at: str
    last_heartbeat: str
    restart_count: int
    health_score: float
    resource_usage: Dict[str, float]
    
class ResourceMonitor:
    """Google Vertex AI-inspired resource monitoring"""
    
    def __init__(self):
        self.system_limits = self._detect_system_limits()
        self.monitoring_active = True
        
    def _detect_system_limits(self) -> Dict[str, int]:
        """Detect actual system resource limits"""
        try:
            # Get actual file descriptor limit
            import resource
            fd_soft, fd_hard = resource.getrlimit(resource.RLIMIT_NOFILE)
            
            # Get process limits
            proc_soft, proc_hard = resource.getrlimit(resource.RLIMIT_NPROC)
            
            return {
                "max_file_descriptors": fd_soft,
                "max_processes": proc_soft,
                "cpu_cores": psutil.cpu_count(),
                "total_memory_gb": psutil.virtual_memory().total // (1024**3)
            }
        except Exception as e:
            logger.warning(f"Could not detect system limits: {e}")
            return {
                "max_file_descriptors": 1024,
                "max_processes": 256,
                "cpu_cores": 4,
                "total_memory_gb": 8
            }
    
    def check_resources_available(self, required_resources: Dict[str, Any]) -> bool:
        """Check if resources are available for new agent"""
        try:
            current_memory = psutil.virtual_memory()
            current_processes = len(psutil.pids())
            
            # Check memory availability (keep 20% buffer)
            memory_available = current_memory.available > (
                required_resources.get('memory_mb', 100) * 1024 * 1024 * 1.2
            )
            
            # Check process count (keep 10% buffer)
            process_available = current_processes < (
                self.system_limits['max_processes'] * 0.9
            )
            
            # Check CPU load (don't spawn if >90% sustained load)
            cpu_available = psutil.cpu_percent(interval=1) < 90
            
            return memory_available and process_available and cpu_available
            
        except Exception as e:
            logger.error(f"Resource check failed: {e}")
            return False
    
    def get_system_health(self) -> Dict[str, float]:
        """Get current system health metrics"""
        try:
            memory = psutil.virtual_memory()
            cpu = psutil.cpu_percent(interval=1)
            
            return {
                "cpu_percent": cpu,
                "memory_percent": memory.percent,
                "available_memory_gb": memory.available / (1024**3),
                "process_count": len(psutil.pids()),
                "load_average": os.getloadavg()[0] if hasattr(os, 'getloadavg') else 0.0
            }
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {"error": str(e)}

class AgentSpawner:
    """Microsoft Semantic Kernel-inspired agent spawning"""
    
    def __init__(self, resource_monitor: ResourceMonitor):
        self.resource_monitor = resource_monitor
        self.spawning_queue = queue.Queue()
        self.spawner_thread = None
        self.active = False
        
    def start_spawner(self):
        """Start the spawning worker thread"""
        self.active = True
        self.spawner_thread = threading.Thread(target=self._spawner_worker, daemon=True)
        self.spawner_thread.start()
        logger.info("🚀 Agent spawner started")
        
    def stop_spawner(self):
        """Stop the spawning worker thread"""
        self.active = False
        if self.spawner_thread:
            self.spawner_thread.join(timeout=5)
        logger.info("🛑 Agent spawner stopped")
        
    def _spawner_worker(self):
        """Worker thread for agent spawning"""
        while self.active:
            try:
                if not self.spawning_queue.empty():
                    agent_spec = self.spawning_queue.get(timeout=1)
                    self._spawn_agent_process(agent_spec)
                else:
                    time.sleep(0.1)
            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"Spawner worker error: {e}")
                
    def queue_agent_spawn(self, agent_spec: AgentSpec):
        """Queue agent for spawning"""
        self.spawning_queue.put(agent_spec)
        logger.info(f"📋 Queued {agent_spec.name} for spawning")
        
    def _spawn_agent_process(self, agent_spec: AgentSpec) -> Optional[int]:
        """Spawn individual agent process"""
        try:
            # Check resources before spawning
            if not self.resource_monitor.check_resources_available(agent_spec.resource_requirements):
                logger.warning(f"❌ Insufficient resources for {agent_spec.name}")
                return None
                
            # Prepare environment
            env = os.environ.copy()
            env.update(agent_spec.environment)
            
            # Spawn process
            process = subprocess.Popen(
                agent_spec.command,
                cwd=agent_spec.working_dir,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                preexec_fn=os.setsid  # Create new process group
            )
            
            # Brief verification
            time.sleep(0.5)
            if process.poll() is None:  # Still running
                logger.info(f"✅ Spawned {agent_spec.name} (PID: {process.pid})")
                return process.pid
            else:
                logger.error(f"❌ {agent_spec.name} failed to start")
                return None
                
        except Exception as e:
            logger.error(f"❌ Failed to spawn {agent_spec.name}: {e}")
            return None

class HealthChecker:
    """Enterprise-grade health checking system"""
    
    def __init__(self):
        self.health_checks = {}
        self.check_interval = 30  # seconds
        self.checker_active = False
        self.checker_thread = None
        
    def start_health_checker(self):
        """Start health checking worker"""
        self.checker_active = True
        self.checker_thread = threading.Thread(target=self._health_worker, daemon=True)
        self.checker_thread.start()
        logger.info("🏥 Health checker started")
        
    def stop_health_checker(self):
        """Stop health checking worker"""
        self.checker_active = False
        if self.checker_thread:
            self.checker_thread.join(timeout=5)
        logger.info("🏥 Health checker stopped")
        
    def _health_worker(self):
        """Health checking worker thread"""
        while self.checker_active:
            try:
                for agent_id, instance in list(self.health_checks.items()):
                    self._check_agent_health(agent_id, instance)
                time.sleep(self.check_interval)
            except Exception as e:
                logger.error(f"Health checker error: {e}")
                
    def register_agent(self, agent_id: str, instance: AgentInstance):
        """Register agent for health checking"""
        self.health_checks[agent_id] = instance
        logger.info(f"🏥 Registered {agent_id} for health monitoring")
        
    def unregister_agent(self, agent_id: str):
        """Unregister agent from health checking"""
        if agent_id in self.health_checks:
            del self.health_checks[agent_id]
            logger.info(f"🏥 Unregistered {agent_id} from health monitoring")
            
    def _check_agent_health(self, agent_id: str, instance: AgentInstance) -> float:
        """Check individual agent health"""
        try:
            if not instance.pid:
                instance.health_score = 0.0
                instance.status = AgentStatus.FAILED
                return 0.0
                
            # Check if process exists
            if not psutil.pid_exists(instance.pid):
                instance.health_score = 0.0
                instance.status = AgentStatus.FAILED
                logger.warning(f"⚠️ Agent {agent_id} process {instance.pid} not found")
                return 0.0
                
            # Get process info
            process = psutil.Process(instance.pid)
            
            # Check resource usage
            cpu_percent = process.cpu_percent()
            memory_info = process.memory_info()
            memory_mb = memory_info.rss / (1024 * 1024)
            
            # Update resource usage
            instance.resource_usage = {
                "cpu_percent": cpu_percent,
                "memory_mb": memory_mb,
                "num_threads": process.num_threads()
            }
            
            # Calculate health score
            health_score = 1.0
            
            # Reduce score for high resource usage
            if cpu_percent > 80:
                health_score -= 0.3
            if memory_mb > 500:  # 500MB threshold
                health_score -= 0.2
                
            # Update status
            instance.health_score = max(0.0, health_score)
            instance.last_heartbeat = datetime.now(UTC).isoformat()
            
            if health_score > 0.7:
                instance.status = AgentStatus.HEALTHY
            elif health_score > 0.3:
                instance.status = AgentStatus.RUNNING
            else:
                instance.status = AgentStatus.UNHEALTHY
                
            return health_score
            
        except Exception as e:
            logger.error(f"Health check failed for {agent_id}: {e}")
            instance.health_score = 0.0
            instance.status = AgentStatus.FAILED
            return 0.0

class AgentLifecycleManager:
    """
    Enterprise Agent Lifecycle Manager
    Based on Google Vertex AI Agent Mesh + Microsoft Semantic Kernel patterns
    """
    
    def __init__(self):
        self.repo_root = Path(os.environ.get('REPO_ROOT', Path.home() / 'AiCan_2.0'))
        self.agent_registry = {}  # agent_id -> AgentInstance
        self.agent_specs = {}     # agent_id -> AgentSpec
        
        # Components
        self.resource_monitor = ResourceMonitor()
        self.agent_spawner = AgentSpawner(self.resource_monitor)
        self.health_checker = HealthChecker()
        
        # State
        self.target_agent_count = 80
        self.manager_active = False
        self.management_thread = None
        
        # Directories
        self.agent_dir = self.repo_root / '.devage' / 'agents'
        self.agent_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"🏭 Agent Lifecycle Manager initialized")
        logger.info(f"📊 System limits: {self.resource_monitor.system_limits}")
        
    def load_agent_specifications(self):
        """Load agent specifications from enterprise catalog"""
        # Define standard agent specifications
        agent_specs = {
            "core_development": {
                "name": "core_dev_agent",
                "category": "core_development", 
                "priority": 1,
                "resource_requirements": {"memory_mb": 100, "cpu_percent": 10},
                "health_check_interval": 60,
                "restart_policy": "always",
                "max_restarts": 5,
                "command": ["python3", str(self.repo_root / '.devage' / 'autonomous_agents' / 'core_dev_agent_runner.py')],
                "working_dir": str(self.repo_root),
                "environment": {"AGENT_TYPE": "core_development", "REPO_ROOT": str(self.repo_root)}
            },
            "ai_ml_specialist": {
                "name": "ai_ml_agent",
                "category": "ai_ml_specialist",
                "priority": 2,
                "resource_requirements": {"memory_mb": 150, "cpu_percent": 15},
                "health_check_interval": 60,
                "restart_policy": "always", 
                "max_restarts": 5,
                "command": ["python3", str(self.repo_root / '.devage' / 'autonomous_agents' / 'ai_ml_agent_runner.py')],
                "working_dir": str(self.repo_root),
                "environment": {"AGENT_TYPE": "ai_ml_specialist", "REPO_ROOT": str(self.repo_root)}
            },
            "infrastructure_security": {
                "name": "infra_sec_agent", 
                "category": "infrastructure_security",
                "priority": 2,
                "resource_requirements": {"memory_mb": 120, "cpu_percent": 12},
                "health_check_interval": 60,
                "restart_policy": "always",
                "max_restarts": 5,
                "command": ["python3", str(self.repo_root / '.devage' / 'autonomous_agents' / 'infra_sec_agent_runner.py')],
                "working_dir": str(self.repo_root),
                "environment": {"AGENT_TYPE": "infrastructure_security", "REPO_ROOT": str(self.repo_root)}
            }
        }
        
        # Convert to AgentSpec objects
        for agent_id, spec_data in agent_specs.items():
            self.agent_specs[agent_id] = AgentSpec(**spec_data)
            
        logger.info(f"📋 Loaded {len(self.agent_specs)} agent specifications")
        
    async def start_lifecycle_management(self):
        """Start the complete lifecycle management system"""
        logger.info("🚀 Starting Enterprise Agent Lifecycle Management")
        
        # Load specifications
        self.load_agent_specifications()
        
        # Start components
        self.agent_spawner.start_spawner()
        self.health_checker.start_health_checker()
        
        # Start management loop
        self.manager_active = True
        self.management_thread = threading.Thread(target=self._management_worker, daemon=True)
        self.management_thread.start()
        
        logger.info("✅ Agent Lifecycle Manager fully operational")
        
    def stop_lifecycle_management(self):
        """Stop lifecycle management system"""
        logger.info("🛑 Stopping Agent Lifecycle Management")
        
        self.manager_active = False
        self.agent_spawner.stop_spawner()
        self.health_checker.stop_health_checker()
        
        if self.management_thread:
            self.management_thread.join(timeout=10)
            
        logger.info("✅ Agent Lifecycle Manager stopped")
        
    def _management_worker(self):
        """Main management worker thread"""
        while self.manager_active:
            try:
                self._management_cycle()
                time.sleep(30)  # Management cycle every 30 seconds
            except Exception as e:
                logger.error(f"Management cycle error: {e}")
                
    def _management_cycle(self):
        """Execute one management cycle"""
        # Count current agents
        running_agents = self._count_running_agents()
        
        # Check if we need to scale up
        if running_agents < self.target_agent_count:
            agents_needed = min(10, self.target_agent_count - running_agents)  # Scale gradually
            self._scale_up_agents(agents_needed)
            
        # Clean up failed agents
        self._cleanup_failed_agents()
        
        # Update registry status
        self._update_agent_registry()
        
        # Log management status
        healthy_count = len([a for a in self.agent_registry.values() 
                           if a.status == AgentStatus.HEALTHY])
        logger.info(f"📊 Management cycle: {running_agents} running, {healthy_count} healthy, target: {self.target_agent_count}")
        
    def _count_running_agents(self) -> int:
        """Count currently running agents"""
        try:
            result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
            agent_count = 0
            for line in result.stdout.split('\n'):
                if 'agent' in line.lower() and 'python' in line and 'grep' not in line:
                    agent_count += 1
            return agent_count
        except Exception as e:
            logger.error(f"Failed to count agents: {e}")
            return 0
            
    def _scale_up_agents(self, count: int):
        """Scale up agents by spawning new instances"""
        logger.info(f"📈 Scaling up {count} agents")
        
        for i in range(count):
            # Rotate through agent types
            agent_types = list(self.agent_specs.keys())
            agent_type = agent_types[i % len(agent_types)]
            
            # Generate unique agent ID
            agent_id = f"{agent_type}_{int(time.time())}_{i}"
            
            # Queue for spawning
            self.agent_spawner.queue_agent_spawn(self.agent_specs[agent_type])
            
            # Create registry entry
            instance = AgentInstance(
                spec=self.agent_specs[agent_type],
                pid=None,  # Will be set after spawning
                status=AgentStatus.SPAWNING,
                started_at=datetime.now(UTC).isoformat(),
                last_heartbeat=datetime.now(UTC).isoformat(),
                restart_count=0,
                health_score=1.0,
                resource_usage={}
            )
            
            self.agent_registry[agent_id] = instance
            self.health_checker.register_agent(agent_id, instance)
            
    def _cleanup_failed_agents(self):
        """Clean up failed agent entries"""
        failed_agents = [
            agent_id for agent_id, instance in self.agent_registry.items()
            if instance.status == AgentStatus.FAILED
        ]
        
        for agent_id in failed_agents:
            logger.info(f"🧹 Cleaning up failed agent {agent_id}")
            self.health_checker.unregister_agent(agent_id)
            del self.agent_registry[agent_id]
            
    def _update_agent_registry(self):
        """Update agent registry with current status"""
        registry_file = self.agent_dir / 'lifecycle_registry.json'
        
        registry_data = {
            "timestamp": datetime.now(UTC).isoformat(),
            "target_count": self.target_agent_count,
            "running_count": self._count_running_agents(),
            "registry_count": len(self.agent_registry),
            "system_health": self.resource_monitor.get_system_health(),
            "agents": {}
        }
        
        # Add agent data (serializable format)
        for agent_id, instance in self.agent_registry.items():
            registry_data["agents"][agent_id] = {
                "status": instance.status.value,
                "pid": instance.pid,
                "started_at": instance.started_at,
                "last_heartbeat": instance.last_heartbeat,
                "health_score": instance.health_score,
                "resource_usage": instance.resource_usage,
                "restart_count": instance.restart_count
            }
            
        # Save registry
        with open(registry_file, 'w') as f:
            json.dump(registry_data, f, indent=2)
            
    def get_management_status(self) -> Dict[str, Any]:
        """Get current management status"""
        return {
            "timestamp": datetime.now(UTC).isoformat(),
            "target_agent_count": self.target_agent_count,
            "running_agent_count": self._count_running_agents(),
            "registered_agent_count": len(self.agent_registry),
            "healthy_agent_count": len([a for a in self.agent_registry.values() 
                                       if a.status == AgentStatus.HEALTHY]),
            "system_health": self.resource_monitor.get_system_health(),
            "lifecycle_active": self.manager_active
        }

async def main():
    """Main entry point for Agent Lifecycle Manager"""
    manager = AgentLifecycleManager()
    
    try:
        await manager.start_lifecycle_management()
        
        logger.info("🎯 Agent Lifecycle Manager running - targeting 80+ agents")
        logger.info("📊 Monitoring system health and scaling automatically")
        logger.info("🔄 Management cycles every 30 seconds")
        logger.info("Press Ctrl+C to stop...")
        
        # Run management status reporting
        while True:
            await asyncio.sleep(60)  # Report every minute
            status = manager.get_management_status()
            logger.info(f"📈 Status: {status['running_agent_count']}/{status['target_agent_count']} agents, "
                       f"{status['healthy_agent_count']} healthy")
            
    except KeyboardInterrupt:
        logger.info("🛑 Shutdown requested")
    finally:
        manager.stop_lifecycle_management()
        logger.info("✅ Agent Lifecycle Manager shutdown complete")

if __name__ == "__main__":
    asyncio.run(main())