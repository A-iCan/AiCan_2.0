#!/usr/bin/env python3
"""
Deploy Workflow Optimization Agents with Persistence

This script deploys all specialized workflow optimization agents with:
- Automatic persistence and recovery
- Resource monitoring
- Health checks
- Graceful shutdown handling

Chain of Command: All operations follow Claude Code → Tu Agent → User approval flow.
"""

import asyncio
import json
import os
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

# Add project root to path
sys.path.append("/Users/nguythe/AiCan_2.0")

from agent_persistence_system import AgentPersistenceManager

# Agent configurations
WORKFLOW_OPTIMIZATION_AGENTS = [
    {
        "name": "predictive_performance_agent",
        "script": "packages/aican_core/agents/workflow_optimization_agents.py",
        "args": ["predictive"],
        "priority": 5,
        "memory_limit": 768,
        "restart_policy": "always",
        "health_check_interval": 30,
        "description": "Predictive performance analysis and optimization"
    },
    {
        "name": "resource_optimization_agent", 
        "script": "packages/aican_core/agents/workflow_optimization_agents.py",
        "args": ["resource"],
        "priority": 5,
        "memory_limit": 512,
        "restart_policy": "always",
        "health_check_interval": 30,
        "description": "Dynamic resource optimization and allocation"
    },
    {
        "name": "pattern_recognition_agent",
        "script": "packages/aican_core/agents/workflow_optimization_agents.py",
        "args": ["pattern"],
        "priority": 4,
        "memory_limit": 640,
        "restart_policy": "always",
        "health_check_interval": 30,
        "description": "Workflow pattern recognition and learning"
    },
    {
        "name": "self_healing_orchestrator",
        "script": "packages/aican_core/agents/workflow_optimization_agents.py",
        "args": ["healing"],
        "priority": 6,
        "memory_limit": 1024,
        "restart_policy": "always",
        "health_check_interval": 20,
        "description": "Self-healing workflow orchestration"
    },
    {
        "name": "realtime_analytics_agent",
        "script": "packages/aican_core/agents/workflow_optimization_agents.py",
        "args": ["analytics"],
        "priority": 4,
        "memory_limit": 512,
        "restart_policy": "always",
        "health_check_interval": 30,
        "description": "Real-time analytics and monitoring"
    }
]


class WorkflowOptimizationDeployer:
    """Deploys and manages workflow optimization agents"""
    
    def __init__(self):
        self.persistence_manager = None
        self.deployment_path = Path("/Users/nguythe/AiCan_2.0")
        self.log_path = self.deployment_path / "logs" / "workflow_optimization"
        self.log_path.mkdir(parents=True, exist_ok=True)
        
        self.deployed_agents = {}
        self.deployment_stats = {
            "total_agents": len(WORKFLOW_OPTIMIZATION_AGENTS),
            "deployed": 0,
            "failed": 0,
            "start_time": datetime.now()
        }
        
    def log(self, message: str, level: str = "INFO"):
        """Log deployment messages"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_message = f"[{timestamp}] [{level}] {message}"
        print(log_message)
        
        # Also write to log file
        log_file = self.log_path / f"deployment_{datetime.now().strftime('%Y%m%d')}.log"
        with open(log_file, 'a') as f:
            f.write(log_message + "\n")
            
    async def initialize(self):
        """Initialize deployment system"""
        self.log("Initializing Workflow Optimization Agent Deployment System")
        
        try:
            # Initialize persistence manager
            self.persistence_manager = AgentPersistenceManager()
            await self.persistence_manager.start()
            
            self.log("✅ Persistence manager initialized")
            
            # Setup signal handlers
            signal.signal(signal.SIGTERM, self._handle_shutdown)
            signal.signal(signal.SIGINT, self._handle_shutdown)
            
            # Create required directories
            data_dirs = [
                "data/agents/predictive_performance_agent",
                "data/agents/resource_optimization_agent",
                "data/agents/pattern_recognition_agent",
                "data/agents/self_healing_orchestrator",
                "data/agents/realtime_analytics_agent",
                "data/models",
                "data/monitoring",
                "data/workflows/checkpoints",
                "data/workflows/escalations"
            ]
            
            for dir_path in data_dirs:
                (self.deployment_path / dir_path).mkdir(parents=True, exist_ok=True)
                
            self.log("✅ Directory structure created")
            
            return True
            
        except Exception as e:
            self.log(f"❌ Initialization failed: {e}", "ERROR")
            return False
            
    def _handle_shutdown(self, signum, frame):
        """Handle graceful shutdown"""
        self.log("Received shutdown signal, stopping agents...")
        asyncio.create_task(self.shutdown())
        
    async def deploy_agents(self) -> Dict[str, any]:
        """Deploy all workflow optimization agents"""
        self.log("=" * 60)
        self.log("🚀 Starting Workflow Optimization Agent Deployment")
        self.log("=" * 60)
        
        deployment_results = {
            "success": True,
            "agents": {},
            "errors": []
        }
        
        for agent_config in WORKFLOW_OPTIMIZATION_AGENTS:
            try:
                self.log(f"\nDeploying {agent_config['name']}...")
                self.log(f"  Description: {agent_config['description']}")
                self.log(f"  Memory limit: {agent_config['memory_limit']}MB")
                self.log(f"  Priority: {agent_config['priority']}")
                
                # Deploy agent with persistence
                result = await self.persistence_manager.deploy_agent({
                    "name": agent_config["name"],
                    "script_path": str(self.deployment_path / agent_config["script"]),
                    "args": agent_config["args"],
                    "working_dir": str(self.deployment_path),
                    "memory_limit_mb": agent_config["memory_limit"],
                    "priority": agent_config["priority"],
                    "restart_policy": agent_config["restart_policy"],
                    "health_check_interval": agent_config["health_check_interval"],
                    "env": {
                        "PYTHONPATH": str(self.deployment_path),
                        "AGENT_NAME": agent_config["name"]
                    }
                })
                
                if result["success"]:
                    self.deployed_agents[agent_config["name"]] = result
                    deployment_results["agents"][agent_config["name"]] = {
                        "status": "deployed",
                        "pid": result.get("pid"),
                        "start_time": datetime.now().isoformat()
                    }
                    self.deployment_stats["deployed"] += 1
                    self.log(f"  ✅ {agent_config['name']} deployed successfully (PID: {result.get('pid')})")
                else:
                    deployment_results["agents"][agent_config["name"]] = {
                        "status": "failed",
                        "error": result.get("error", "Unknown error")
                    }
                    deployment_results["errors"].append(f"{agent_config['name']}: {result.get('error')}")
                    self.deployment_stats["failed"] += 1
                    self.log(f"  ❌ {agent_config['name']} deployment failed: {result.get('error')}", "ERROR")
                    
                # Brief pause between deployments
                await asyncio.sleep(2)
                
            except Exception as e:
                error_msg = f"Exception deploying {agent_config['name']}: {e}"
                self.log(f"  ❌ {error_msg}", "ERROR")
                deployment_results["errors"].append(error_msg)
                deployment_results["agents"][agent_config["name"]] = {
                    "status": "error",
                    "error": str(e)
                }
                self.deployment_stats["failed"] += 1
                
        # Update overall success status
        deployment_results["success"] = self.deployment_stats["failed"] == 0
        
        # Save deployment report
        await self._save_deployment_report(deployment_results)
        
        # Display summary
        self._display_summary()
        
        return deployment_results
        
    async def verify_deployment(self) -> Dict[str, any]:
        """Verify all agents are running correctly"""
        self.log("\n🔍 Verifying agent deployment...")
        
        verification_results = {
            "healthy_agents": 0,
            "unhealthy_agents": 0,
            "agent_status": {}
        }
        
        # Get managed agents from persistence manager
        managed_agents = self.persistence_manager.managed_agents
        
        for agent_name, agent_info in managed_agents.items():
            try:
                # Check if process is running
                is_running = agent_info["process"] and agent_info["process"].poll() is None
                
                # Check heartbeat
                heartbeat_file = Path(f"/Users/nguythe/AiCan_2.0/data/persistence/heartbeats/{agent_name}.json")
                has_recent_heartbeat = False
                
                if heartbeat_file.exists():
                    with open(heartbeat_file, 'r') as f:
                        heartbeat_data = json.load(f)
                        heartbeat_time = datetime.fromisoformat(heartbeat_data["timestamp"])
                        time_since_heartbeat = (datetime.now() - heartbeat_time).total_seconds()
                        has_recent_heartbeat = time_since_heartbeat < 60  # Within last minute
                        
                is_healthy = is_running and has_recent_heartbeat
                
                verification_results["agent_status"][agent_name] = {
                    "running": is_running,
                    "recent_heartbeat": has_recent_heartbeat,
                    "healthy": is_healthy,
                    "pid": agent_info.get("pid")
                }
                
                if is_healthy:
                    verification_results["healthy_agents"] += 1
                    self.log(f"  ✅ {agent_name}: Healthy (PID: {agent_info.get('pid')})")
                else:
                    verification_results["unhealthy_agents"] += 1
                    self.log(f"  ⚠️ {agent_name}: Issues detected - Running: {is_running}, Heartbeat: {has_recent_heartbeat}", "WARNING")
                    
            except Exception as e:
                self.log(f"  ❌ Error verifying {agent_name}: {e}", "ERROR")
                verification_results["agent_status"][agent_name] = {
                    "error": str(e),
                    "healthy": False
                }
                verification_results["unhealthy_agents"] += 1
                
        return verification_results
        
    async def monitor_agents(self, duration_seconds: int = 60):
        """Monitor agents for a specified duration"""
        self.log(f"\n📊 Monitoring agents for {duration_seconds} seconds...")
        
        start_time = time.time()
        monitoring_data = {
            "start_time": datetime.now().isoformat(),
            "metrics": []
        }
        
        while time.time() - start_time < duration_seconds:
            try:
                # Collect metrics
                metrics = {
                    "timestamp": datetime.now().isoformat(),
                    "agents": {}
                }
                
                # Check each agent
                for agent_name in self.deployed_agents:
                    heartbeat_file = Path(f"/Users/nguythe/AiCan_2.0/data/persistence/heartbeats/{agent_name}.json")
                    
                    if heartbeat_file.exists():
                        with open(heartbeat_file, 'r') as f:
                            heartbeat_data = json.load(f)
                            
                        metrics["agents"][agent_name] = {
                            "status": heartbeat_data.get("status", "unknown"),
                            "memory_mb": heartbeat_data.get("memory_mb", 0),
                            "metrics": heartbeat_data.get("metrics", {})
                        }
                        
                monitoring_data["metrics"].append(metrics)
                
                # Display current status
                active_count = sum(1 for a in metrics["agents"].values() if a.get("status") == "active")
                total_memory = sum(a.get("memory_mb", 0) for a in metrics["agents"].values())
                
                self.log(f"  Active agents: {active_count}/{len(self.deployed_agents)}, " +
                        f"Total memory: {total_memory:.1f}MB", level="DEBUG")
                
                await asyncio.sleep(10)  # Check every 10 seconds
                
            except Exception as e:
                self.log(f"  Monitoring error: {e}", "ERROR")
                
        # Save monitoring data
        monitoring_file = self.log_path / f"monitoring_{int(time.time())}.json"
        with open(monitoring_file, 'w') as f:
            json.dump(monitoring_data, f, indent=2)
            
        self.log(f"✅ Monitoring complete. Data saved to {monitoring_file}")
        
    async def _save_deployment_report(self, results: Dict[str, any]):
        """Save deployment report"""
        report = {
            "deployment_time": datetime.now().isoformat(),
            "stats": self.deployment_stats,
            "results": results,
            "system_info": {
                "python_version": sys.version,
                "platform": sys.platform,
                "working_directory": str(self.deployment_path)
            }
        }
        
        report_file = self.log_path / f"deployment_report_{int(time.time())}.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
            
        self.log(f"\n📄 Deployment report saved to {report_file}")
        
    def _display_summary(self):
        """Display deployment summary"""
        self.log("\n" + "=" * 60)
        self.log("📊 DEPLOYMENT SUMMARY")
        self.log("=" * 60)
        self.log(f"Total agents: {self.deployment_stats['total_agents']}")
        self.log(f"Successfully deployed: {self.deployment_stats['deployed']} ✅")
        self.log(f"Failed deployments: {self.deployment_stats['failed']} ❌")
        self.log(f"Deployment duration: {(datetime.now() - self.deployment_stats['start_time']).total_seconds():.1f} seconds")
        
        if self.deployment_stats['deployed'] > 0:
            self.log("\n✅ DEPLOYED AGENTS:")
            for agent_name, info in self.deployed_agents.items():
                if info.get("success"):
                    self.log(f"  • {agent_name} (PID: {info.get('pid')})")
                    
    async def shutdown(self):
        """Shutdown all agents gracefully"""
        self.log("\n🛑 Shutting down workflow optimization agents...")
        
        if self.persistence_manager:
            # Stop all managed agents
            for agent_name in list(self.persistence_manager.managed_agents.keys()):
                self.log(f"  Stopping {agent_name}...")
                await self.persistence_manager.stop_agent(agent_name)
                
            # Stop persistence manager
            await self.persistence_manager.stop()
            
        self.log("✅ All agents stopped successfully")


async def main():
    """Main deployment function"""
    deployer = WorkflowOptimizationDeployer()
    
    try:
        # Initialize
        if not await deployer.initialize():
            deployer.log("Failed to initialize deployment system", "ERROR")
            return 1
            
        # Deploy agents
        deployment_results = await deployer.deploy_agents()
        
        if not deployment_results["success"]:
            deployer.log("\n⚠️ Some agents failed to deploy", "WARNING")
            
        # Verify deployment
        await asyncio.sleep(5)  # Give agents time to start
        verification_results = await deployer.verify_deployment()
        
        # Monitor for a short period
        if verification_results["healthy_agents"] > 0:
            await deployer.monitor_agents(duration_seconds=30)
            
        # Display final status
        deployer.log("\n" + "=" * 60)
        deployer.log("🎯 WORKFLOW OPTIMIZATION AGENTS DEPLOYMENT COMPLETE")
        deployer.log(f"✅ Healthy agents: {verification_results['healthy_agents']}")
        deployer.log(f"⚠️ Unhealthy agents: {verification_results['unhealthy_agents']}")
        deployer.log("=" * 60)
        
        # Keep running if successful
        if verification_results["healthy_agents"] > 0:
            deployer.log("\n💚 Workflow optimization agents are running with persistence enabled")
            deployer.log("Press Ctrl+C to stop all agents")
            
            # Keep the main process running
            while True:
                await asyncio.sleep(60)
                # Periodic health check
                await deployer.verify_deployment()
                
    except KeyboardInterrupt:
        deployer.log("\n⌨️ Keyboard interrupt received")
    except Exception as e:
        deployer.log(f"\n❌ Deployment error: {e}", "ERROR")
        import traceback
        traceback.print_exc()
    finally:
        # Cleanup
        await deployer.shutdown()
        
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))