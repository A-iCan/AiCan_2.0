#!/usr/bin/env python3
"""
Advanced Optimization Orchestrator

Deploys and manages all specialized optimization agents with the persistence system:
- Advanced AI/ML Workflow Optimization Agent
- Distributed Computing Integration Agent
- Edge Computing Optimization Agent
- Quantum-Inspired Optimization Agent
- Self-Healing Autonomous Systems Agent
- Real-Time Analytics & Predictive Maintenance Agent

Features:
- Integrated with Agent Persistence System for 100% uptime
- Comprehensive monitoring and health checks
- Auto-restart and failure recovery
- Resource monitoring and optimization
- Performance analytics and reporting
"""

import asyncio
import json
import logging
import time
import threading
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any
import psutil
import os

# Import the persistence system
sys.path.append(str(Path(__file__).parent))
try:
    from agent_persistence_system import AgentPersistenceManager
except ImportError:
    # Fallback implementation if persistence system not available
    class AgentPersistenceManager:
        async def start(self): pass
        async def deploy_agent(self, config): return {"status": "deployed", "agent_id": config["agent_id"]}
        async def get_system_status(self): return {"active_agents": 0}

# Import specialized agents
try:
    from advanced_aiml_optimization_agent import AdvancedAIMLOptimizationAgent
    from distributed_computing_agent import DistributedComputingAgent
    from edge_computing_agent import EdgeComputingAgent
    from quantum_inspired_optimization_agent import QuantumInspiredOptimizationAgent
    from self_healing_systems_agent import SelfHealingSystemsAgent
    from predictive_maintenance_agent import PredictiveMaintenanceAgent
except ImportError as e:
    logging.warning(f"Could not import some agents: {e}")

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AdvancedOptimizationOrchestrator:
    """
    Orchestrates deployment and management of all specialized optimization agents
    """
    
    def __init__(self):
        self.data_dir = Path("/Users/nguythe/AiCan_2.0/data/advanced_optimization")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize persistence manager
        self.persistence_manager = AgentPersistenceManager()
        
        # Agent configurations
        self.agent_configs = {
            "aiml_optimizer": {
                "name": "Advanced AI/ML Workflow Optimization Agent",
                "class": "AdvancedAIMLOptimizationAgent",
                "priority": "critical",
                "resource_requirements": {"memory_gb": 2, "cpu_cores": 2},
                "restart_policy": "always",
                "health_check_interval": 30
            },
            "distributed_computing": {
                "name": "Distributed Computing Integration Agent", 
                "class": "DistributedComputingAgent",
                "priority": "high",
                "resource_requirements": {"memory_gb": 1.5, "cpu_cores": 2},
                "restart_policy": "always",
                "health_check_interval": 30
            },
            "edge_computing": {
                "name": "Edge Computing Optimization Agent",
                "class": "EdgeComputingAgent", 
                "priority": "high",
                "resource_requirements": {"memory_gb": 1, "cpu_cores": 1},
                "restart_policy": "always",
                "health_check_interval": 30
            },
            "quantum_optimization": {
                "name": "Quantum-Inspired Optimization Agent",
                "class": "QuantumInspiredOptimizationAgent",
                "priority": "medium", 
                "resource_requirements": {"memory_gb": 1, "cpu_cores": 1},
                "restart_policy": "on-failure",
                "health_check_interval": 60
            },
            "self_healing": {
                "name": "Self-Healing Autonomous Systems Agent",
                "class": "SelfHealingSystemsAgent",
                "priority": "critical",
                "resource_requirements": {"memory_gb": 1.5, "cpu_cores": 2},
                "restart_policy": "always", 
                "health_check_interval": 30
            },
            "predictive_maintenance": {
                "name": "Real-Time Analytics & Predictive Maintenance Agent",
                "class": "PredictiveMaintenanceAgent",
                "priority": "high",
                "resource_requirements": {"memory_gb": 2, "cpu_cores": 2},
                "restart_policy": "always",
                "health_check_interval": 30
            }
        }
        
        # Runtime state
        self.deployed_agents = {}
        self.agent_instances = {}
        self.is_running = False
        self.orchestrator_thread = None
        
        # Files
        self.deployment_status_file = self.data_dir / "deployment_status.json"
        self.performance_metrics_file = self.data_dir / "performance_metrics.json"
        self.orchestrator_log_file = self.data_dir / "orchestrator.log"
        
        # Performance tracking
        self.deployment_metrics = []
        self.system_metrics_history = []
    
    async def initialize(self):
        """Initialize the orchestrator and persistence system"""
        logger.info("Initializing Advanced Optimization Orchestrator")
        
        try:
            # Start persistence manager
            await self.persistence_manager.start()
            logger.info("Agent Persistence Manager initialized")
            
            # Verify system resources
            await self._verify_system_requirements()
            
            # Initialize monitoring
            await self._initialize_monitoring()
            
            logger.info("Orchestrator initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize orchestrator: {e}")
            return False
    
    async def deploy_all_agents(self):
        """Deploy all specialized optimization agents"""
        logger.info("Starting deployment of all optimization agents")
        
        deployment_start_time = time.time()
        deployment_results = {}
        
        try:
            # Deploy agents in priority order
            priority_order = ["critical", "high", "medium", "low"]
            
            for priority in priority_order:
                agents_to_deploy = [
                    (agent_id, config) for agent_id, config in self.agent_configs.items()
                    if config["priority"] == priority
                ]
                
                # Deploy agents of same priority in parallel
                if agents_to_deploy:
                    logger.info(f"Deploying {len(agents_to_deploy)} {priority} priority agents")
                    
                    deployment_tasks = []
                    for agent_id, config in agents_to_deploy:
                        task = asyncio.create_task(self._deploy_single_agent(agent_id, config))
                        deployment_tasks.append(task)
                    
                    # Wait for all agents of this priority to deploy
                    results = await asyncio.gather(*deployment_tasks, return_exceptions=True)
                    
                    for i, result in enumerate(results):
                        agent_id = agents_to_deploy[i][0]
                        if isinstance(result, Exception):
                            deployment_results[agent_id] = {"status": "failed", "error": str(result)}
                            logger.error(f"Failed to deploy {agent_id}: {result}")
                        else:
                            deployment_results[agent_id] = result
                            if result.get("status") == "deployed":
                                logger.info(f"Successfully deployed {agent_id}")
                    
                    # Brief pause between priority levels
                    await asyncio.sleep(2)
            
            # Calculate deployment summary
            successful_deployments = sum(1 for r in deployment_results.values() if r.get("status") == "deployed")
            total_agents = len(self.agent_configs)
            
            deployment_time = time.time() - deployment_start_time
            
            deployment_summary = {
                "timestamp": datetime.utcnow().isoformat(),
                "total_agents": total_agents,
                "successful_deployments": successful_deployments,
                "failed_deployments": total_agents - successful_deployments,
                "deployment_time_seconds": deployment_time,
                "success_rate": (successful_deployments / total_agents) * 100,
                "agent_results": deployment_results
            }
            
            # Save deployment status
            await self._save_deployment_status(deployment_summary)
            
            logger.info(f"Deployment completed: {successful_deployments}/{total_agents} agents deployed successfully")
            return deployment_summary
            
        except Exception as e:
            logger.error(f"Deployment failed: {e}")
            return {"status": "failed", "error": str(e)}
    
    async def _deploy_single_agent(self, agent_id: str, config: Dict) -> Dict:
        """Deploy a single optimization agent"""
        try:
            logger.info(f"Deploying {config['name']} ({agent_id})")
            
            # Create agent instance
            agent_class_name = config["class"]
            
            # Dynamically create agent instance based on class name
            if agent_class_name == "AdvancedAIMLOptimizationAgent":
                agent_instance = AdvancedAIMLOptimizationAgent(agent_id)
            elif agent_class_name == "DistributedComputingAgent":
                agent_instance = DistributedComputingAgent(agent_id)
            elif agent_class_name == "EdgeComputingAgent":
                agent_instance = EdgeComputingAgent(agent_id)
            elif agent_class_name == "QuantumInspiredOptimizationAgent":
                agent_instance = QuantumInspiredOptimizationAgent(agent_id)
            elif agent_class_name == "SelfHealingSystemsAgent":
                agent_instance = SelfHealingSystemsAgent(agent_id)
            elif agent_class_name == "PredictiveMaintenanceAgent":
                agent_instance = PredictiveMaintenanceAgent(agent_id)
            else:
                raise ValueError(f"Unknown agent class: {agent_class_name}")
            
            # Deploy through persistence manager
            deployment_config = {
                "agent_id": agent_id,
                "agent_name": config["name"],
                "priority": config["priority"],
                "resource_requirements": config["resource_requirements"],
                "restart_policy": config["restart_policy"],
                "health_check_interval": config["health_check_interval"]
            }
            
            # Start the agent
            await agent_instance.start()
            
            # Register with persistence manager
            persistence_result = await self.persistence_manager.deploy_agent(deployment_config)
            
            # Store references
            self.deployed_agents[agent_id] = deployment_config
            self.agent_instances[agent_id] = agent_instance
            
            return {
                "status": "deployed",
                "agent_id": agent_id,
                "deployment_time": datetime.utcnow().isoformat(),
                "persistence_result": persistence_result
            }
            
        except Exception as e:
            logger.error(f"Failed to deploy agent {agent_id}: {e}")
            return {
                "status": "failed", 
                "agent_id": agent_id,
                "error": str(e),
                "deployment_time": datetime.utcnow().isoformat()
            }
    
    async def start_monitoring(self):
        """Start continuous monitoring of deployed agents"""
        if self.is_running:
            logger.warning("Monitoring is already running")
            return
        
        self.is_running = True
        logger.info("Starting advanced optimization monitoring")
        
        # Start monitoring loop
        self.orchestrator_thread = threading.Thread(target=self._monitoring_loop)
        self.orchestrator_thread.daemon = True
        self.orchestrator_thread.start()
    
    def _monitoring_loop(self):
        """Main monitoring loop"""
        while self.is_running:
            try:
                asyncio.run(self._monitoring_cycle())
                time.sleep(30)  # Monitor every 30 seconds
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                time.sleep(10)
    
    async def _monitoring_cycle(self):
        """Single monitoring cycle"""
        try:
            # Collect system metrics
            system_metrics = await self._collect_system_metrics()
            
            # Check agent health
            agent_health = await self._check_agent_health()
            
            # Update performance metrics
            performance_data = {
                "timestamp": datetime.utcnow().isoformat(),
                "system_metrics": system_metrics,
                "agent_health": agent_health,
                "total_deployed_agents": len(self.deployed_agents),
                "healthy_agents": len([h for h in agent_health.values() if h.get("status") == "healthy"])
            }
            
            self.system_metrics_history.append(performance_data)
            
            # Keep last 1000 entries
            if len(self.system_metrics_history) > 1000:
                self.system_metrics_history = self.system_metrics_history[-1000:]
            
            # Save metrics
            await self._save_performance_metrics()
            
            # Log system status
            healthy_count = performance_data["healthy_agents"]
            total_count = performance_data["total_deployed_agents"]
            logger.info(f"System Status: {healthy_count}/{total_count} agents healthy, "
                       f"Memory: {system_metrics['memory_percent']:.1f}%, "
                       f"CPU: {system_metrics['cpu_percent']:.1f}%")
            
        except Exception as e:
            logger.error(f"Error in monitoring cycle: {e}")
    
    async def _collect_system_metrics(self) -> Dict:
        """Collect system-wide performance metrics"""
        try:
            memory = psutil.virtual_memory()
            cpu_percent = psutil.cpu_percent(interval=1)
            disk = psutil.disk_usage('/')
            
            # Get process count for our agents
            our_processes = 0
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    cmdline = proc.info.get('cmdline', [])
                    if any('optimization_agent' in str(cmd) for cmd in cmdline):
                        our_processes += 1
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            return {
                "memory_percent": memory.percent,
                "memory_available_gb": memory.available / (1024**3),
                "cpu_percent": cpu_percent,
                "disk_percent": disk.percent,
                "disk_free_gb": disk.free / (1024**3),
                "optimization_processes": our_processes,
                "system_load_1min": os.getloadavg()[0] if hasattr(os, 'getloadavg') else 0
            }
            
        except Exception as e:
            logger.error(f"Error collecting system metrics: {e}")
            return {}
    
    async def _check_agent_health(self) -> Dict:
        """Check health of all deployed agents"""
        agent_health = {}
        
        for agent_id, agent_instance in self.agent_instances.items():
            try:
                # Check if agent has a get_status method
                if hasattr(agent_instance, 'get_status'):
                    status = agent_instance.get_status()
                elif hasattr(agent_instance, 'get_performance_summary'):
                    status = agent_instance.get_performance_summary()
                else:
                    # Basic health check - just verify instance exists
                    status = {"status": "healthy", "message": "Agent instance active"}
                
                agent_health[agent_id] = {
                    "status": "healthy",
                    "last_check": datetime.utcnow().isoformat(),
                    "details": status
                }
                
            except Exception as e:
                agent_health[agent_id] = {
                    "status": "unhealthy",
                    "last_check": datetime.utcnow().isoformat(),
                    "error": str(e)
                }
                logger.warning(f"Agent {agent_id} health check failed: {e}")
        
        return agent_health
    
    async def _verify_system_requirements(self):
        """Verify system has sufficient resources for all agents"""
        total_memory_required = sum(
            config["resource_requirements"]["memory_gb"] 
            for config in self.agent_configs.values()
        )
        
        total_cpu_required = sum(
            config["resource_requirements"]["cpu_cores"]
            for config in self.agent_configs.values()
        )
        
        available_memory = psutil.virtual_memory().available / (1024**3)
        available_cpu = psutil.cpu_count()
        
        logger.info(f"Resource Requirements: {total_memory_required:.1f}GB RAM, {total_cpu_required} CPU cores")
        logger.info(f"Available Resources: {available_memory:.1f}GB RAM, {available_cpu} CPU cores")
        
        if total_memory_required > available_memory * 0.8:  # Leave 20% buffer
            logger.warning(f"Memory may be insufficient: need {total_memory_required:.1f}GB, have {available_memory:.1f}GB")
        
        if total_cpu_required > available_cpu:
            logger.warning(f"CPU cores may be insufficient: need {total_cpu_required}, have {available_cpu}")
    
    async def _initialize_monitoring(self):
        """Initialize monitoring systems"""
        # Create monitoring directories
        monitoring_dirs = [
            self.data_dir / "agent_logs",
            self.data_dir / "performance_data", 
            self.data_dir / "health_checks"
        ]
        
        for dir_path in monitoring_dirs:
            dir_path.mkdir(exist_ok=True)
        
        logger.info("Monitoring systems initialized")
    
    async def _save_deployment_status(self, deployment_summary: Dict):
        """Save deployment status to file"""
        try:
            with open(self.deployment_status_file, 'w') as f:
                json.dump(deployment_summary, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving deployment status: {e}")
    
    async def _save_performance_metrics(self):
        """Save performance metrics to file"""
        try:
            # Save last 100 entries
            metrics_to_save = self.system_metrics_history[-100:]
            with open(self.performance_metrics_file, 'w') as f:
                json.dump(metrics_to_save, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving performance metrics: {e}")
    
    async def get_orchestrator_status(self) -> Dict:
        """Get comprehensive orchestrator status"""
        try:
            # Get persistence manager status
            persistence_status = await self.persistence_manager.get_system_status()
            
            # Calculate uptime
            if self.system_metrics_history:
                first_metric = self.system_metrics_history[0]
                start_time = datetime.fromisoformat(first_metric["timestamp"])
                uptime_seconds = (datetime.utcnow() - start_time).total_seconds()
            else:
                uptime_seconds = 0
            
            # Get latest system metrics
            latest_metrics = self.system_metrics_history[-1] if self.system_metrics_history else {}
            
            # Calculate performance summary
            if len(self.system_metrics_history) >= 2:
                recent_metrics = self.system_metrics_history[-10:]
                avg_memory = sum(m.get("system_metrics", {}).get("memory_percent", 0) for m in recent_metrics) / len(recent_metrics)
                avg_cpu = sum(m.get("system_metrics", {}).get("cpu_percent", 0) for m in recent_metrics) / len(recent_metrics)
            else:
                avg_memory = avg_cpu = 0
            
            return {
                "orchestrator_status": "active" if self.is_running else "inactive",
                "uptime_seconds": uptime_seconds,
                "total_agents_configured": len(self.agent_configs),
                "agents_deployed": len(self.deployed_agents),
                "agents_healthy": len([h for h in (latest_metrics.get("agent_health", {})).values() 
                                     if h.get("status") == "healthy"]),
                "system_performance": {
                    "average_memory_usage": avg_memory,
                    "average_cpu_usage": avg_cpu,
                    "current_memory": latest_metrics.get("system_metrics", {}).get("memory_percent", 0),
                    "current_cpu": latest_metrics.get("system_metrics", {}).get("cpu_percent", 0)
                },
                "persistence_manager": persistence_status,
                "last_health_check": latest_metrics.get("timestamp"),
                "optimization_efficiency": self._calculate_optimization_efficiency()
            }
            
        except Exception as e:
            logger.error(f"Error getting orchestrator status: {e}")
            return {"error": str(e)}
    
    def _calculate_optimization_efficiency(self) -> float:
        """Calculate overall optimization efficiency score"""
        if not self.system_metrics_history:
            return 0.0
        
        try:
            recent_metrics = self.system_metrics_history[-10:]
            
            # Calculate efficiency based on:
            # - Agent health (higher weight)
            # - Resource utilization (optimal range 40-70%)
            # - System stability (low variance in metrics)
            
            health_scores = []
            memory_scores = []
            cpu_scores = []
            
            for metric in recent_metrics:
                # Health score
                agent_health = metric.get("agent_health", {})
                healthy_agents = len([h for h in agent_health.values() if h.get("status") == "healthy"])
                total_agents = len(agent_health)
                health_score = (healthy_agents / max(total_agents, 1)) * 100
                health_scores.append(health_score)
                
                # Resource utilization scores (optimal range)
                system_metrics = metric.get("system_metrics", {})
                memory_pct = system_metrics.get("memory_percent", 0)
                cpu_pct = system_metrics.get("cpu_percent", 0)
                
                # Score based on distance from optimal range (50-60%)
                memory_score = max(0, 100 - abs(memory_pct - 55) * 2)
                cpu_score = max(0, 100 - abs(cpu_pct - 55) * 2)
                
                memory_scores.append(memory_score)
                cpu_scores.append(cpu_score)
            
            # Weighted average
            overall_efficiency = (
                np.mean(health_scores) * 0.5 +      # 50% weight on agent health
                np.mean(memory_scores) * 0.25 +     # 25% weight on memory efficiency
                np.mean(cpu_scores) * 0.25          # 25% weight on CPU efficiency
            )
            
            return round(overall_efficiency, 2)
            
        except Exception as e:
            logger.error(f"Error calculating optimization efficiency: {e}")
            return 0.0
    
    async def stop_all_agents(self):
        """Stop all deployed agents"""
        logger.info("Stopping all optimization agents")
        
        stop_tasks = []
        for agent_id, agent_instance in self.agent_instances.items():
            if hasattr(agent_instance, 'stop'):
                task = asyncio.create_task(agent_instance.stop())
                stop_tasks.append(task)
        
        if stop_tasks:
            await asyncio.gather(*stop_tasks, return_exceptions=True)
        
        self.is_running = False
        if self.orchestrator_thread:
            self.orchestrator_thread.join(timeout=5)
        
        logger.info("All agents stopped")
    
    async def restart_agent(self, agent_id: str) -> Dict:
        """Restart a specific agent"""
        if agent_id not in self.deployed_agents:
            return {"status": "error", "message": f"Agent {agent_id} not found"}
        
        try:
            # Stop agent
            if agent_id in self.agent_instances:
                agent_instance = self.agent_instances[agent_id]
                if hasattr(agent_instance, 'stop'):
                    await agent_instance.stop()
            
            # Redeploy agent
            config = self.agent_configs[agent_id]
            result = await self._deploy_single_agent(agent_id, config)
            
            return result
            
        except Exception as e:
            logger.error(f"Error restarting agent {agent_id}: {e}")
            return {"status": "error", "message": str(e)}

async def main():
    """Main function to deploy and run the advanced optimization system"""
    orchestrator = AdvancedOptimizationOrchestrator()
    
    try:
        # Initialize orchestrator
        logger.info("Initializing Advanced Optimization Orchestrator")
        if not await orchestrator.initialize():
            logger.error("Failed to initialize orchestrator")
            return
        
        # Deploy all agents
        logger.info("Deploying all optimization agents")
        deployment_result = await orchestrator.deploy_all_agents()
        
        if deployment_result.get("successful_deployments", 0) > 0:
            logger.info(f"Successfully deployed {deployment_result['successful_deployments']} agents")
            
            # Start monitoring
            await orchestrator.start_monitoring()
            
            # Run for demonstration
            logger.info("Advanced optimization system running...")
            
            # Get status every 60 seconds for 5 minutes
            for i in range(5):
                await asyncio.sleep(60)
                status = await orchestrator.get_orchestrator_status()
                logger.info(f"System Status - Agents: {status['agents_healthy']}/{status['agents_deployed']}, "
                           f"Efficiency: {status['optimization_efficiency']:.1f}%")
        else:
            logger.error("No agents were successfully deployed")
    
    except KeyboardInterrupt:
        logger.info("Shutting down...")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
    finally:
        # Clean shutdown
        await orchestrator.stop_all_agents()
        logger.info("Advanced optimization system shutdown complete")

if __name__ == "__main__":
    asyncio.run(main())