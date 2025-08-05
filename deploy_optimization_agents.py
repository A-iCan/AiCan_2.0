#!/usr/bin/env python3
"""
Deploy Advanced Optimization Agents

Simple deployment script that integrates with the existing persistence system
to deploy all specialized optimization agents.
"""

import asyncio
import json
import logging
import time
import subprocess
import sys
import os
from datetime import datetime
from pathlib import Path
import psutil
from typing import Dict

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class OptimizationAgentDeployer:
    """Deploy all optimization agents using the existing infrastructure"""
    
    def __init__(self):
        self.data_dir = Path("/Users/nguythe/AiCan_2.0/data/optimization_deployment")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # Agent scripts to deploy
        self.agents = {
            "aiml_optimizer": {
                "script": "advanced_aiml_optimization_agent.py",
                "name": "AI/ML Workflow Optimizer",
                "priority": "high"
            },
            "distributed_computing": {
                "script": "distributed_computing_agent.py", 
                "name": "Distributed Computing Agent",
                "priority": "high"
            },
            "edge_computing": {
                "script": "edge_computing_agent.py",
                "name": "Edge Computing Agent",
                "priority": "medium"
            },
            "quantum_optimization": {
                "script": "quantum_inspired_optimization_agent.py",
                "name": "Quantum Optimization Agent", 
                "priority": "medium"
            },
            "self_healing": {
                "script": "self_healing_systems_agent.py",
                "name": "Self-Healing Systems Agent",
                "priority": "high"
            },
            "predictive_maintenance": {
                "script": "predictive_maintenance_agent.py",
                "name": "Predictive Maintenance Agent",
                "priority": "high"
            }
        }
        
        self.deployed_processes = {}
        self.deployment_status = {}
    
    async def deploy_all_agents(self):
        """Deploy all optimization agents"""
        logger.info("Starting deployment of advanced optimization agents")
        
        deployment_start = time.time()
        successful_deployments = 0
        
        # Deploy in priority order
        priority_order = ["high", "medium", "low"]
        
        for priority in priority_order:
            agents_to_deploy = [(agent_id, config) for agent_id, config in self.agents.items() 
                               if config["priority"] == priority]
            
            if agents_to_deploy:
                logger.info(f"Deploying {len(agents_to_deploy)} {priority} priority agents")
                
                for agent_id, config in agents_to_deploy:
                    try:
                        success = await self._deploy_agent(agent_id, config)
                        if success:
                            successful_deployments += 1
                            logger.info(f"✅ Successfully deployed {config['name']}")
                        else:
                            logger.error(f"❌ Failed to deploy {config['name']}")
                    except Exception as e:
                        logger.error(f"❌ Error deploying {agent_id}: {e}")
                
                # Brief pause between priority levels
                await asyncio.sleep(2)
        
        deployment_time = time.time() - deployment_start
        
        # Save deployment summary
        summary = {
            "timestamp": datetime.utcnow().isoformat(),
            "total_agents": len(self.agents),
            "successful_deployments": successful_deployments,
            "failed_deployments": len(self.agents) - successful_deployments,
            "deployment_time_seconds": deployment_time,
            "success_rate": (successful_deployments / len(self.agents)) * 100,
            "deployment_details": self.deployment_status
        }
        
        # Save to file
        summary_file = self.data_dir / "deployment_summary.json"
        with open(summary_file, 'w') as f:
            json.dump(summary, f, indent=2)
        
        logger.info(f"Deployment completed: {successful_deployments}/{len(self.agents)} agents deployed successfully")
        logger.info(f"Success rate: {summary['success_rate']:.1f}%")
        
        return summary
    
    async def _deploy_agent(self, agent_id: str, config: Dict) -> bool:
        """Deploy a single agent"""
        try:
            script_path = Path(config["script"])
            
            if not script_path.exists():
                logger.error(f"Agent script not found: {script_path}")
                self.deployment_status[agent_id] = {
                    "status": "failed",
                    "error": "Script not found",
                    "timestamp": datetime.utcnow().isoformat()
                }
                return False
            
            # Check if already running
            if agent_id in self.deployed_processes:
                existing_proc = self.deployed_processes[agent_id]
                if existing_proc.poll() is None:  # Still running
                    logger.info(f"Agent {agent_id} already running, skipping deployment")
                    return True
            
            # Start the agent as a background process
            logger.info(f"Starting {config['name']}...")
            
            # Use nohup to run in background
            cmd = f"nohup python {script_path} > {self.data_dir}/{agent_id}.log 2>&1 &"
            
            process = subprocess.Popen(
                cmd,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                preexec_fn=None if sys.platform == "win32" else os.setsid
            )
            
            # Wait a moment to see if process starts successfully
            await asyncio.sleep(1)
            
            if process.poll() is None:  # Process is still running
                self.deployed_processes[agent_id] = process
                self.deployment_status[agent_id] = {
                    "status": "deployed",
                    "pid": process.pid,
                    "timestamp": datetime.utcnow().isoformat(),
                    "log_file": f"{self.data_dir}/{agent_id}.log"
                }
                return True
            else:
                # Process exited immediately, check error
                stdout, stderr = process.communicate()
                error_msg = stderr.decode() if stderr else "Process exited immediately"
                
                self.deployment_status[agent_id] = {
                    "status": "failed",
                    "error": error_msg,
                    "timestamp": datetime.utcnow().isoformat()
                }
                return False
                
        except Exception as e:
            logger.error(f"Exception deploying {agent_id}: {e}")
            self.deployment_status[agent_id] = {
                "status": "failed", 
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
            return False
    
    async def check_agent_health(self):
        """Check health of deployed agents"""
        health_status = {}
        
        for agent_id, process in self.deployed_processes.items():
            try:
                if process.poll() is None:  # Process is running
                    # Get process info
                    try:
                        proc = psutil.Process(process.pid)
                        health_status[agent_id] = {
                            "status": "running",
                            "pid": process.pid,
                            "cpu_percent": proc.cpu_percent(),
                            "memory_mb": proc.memory_info().rss / (1024 * 1024),
                            "uptime_seconds": time.time() - proc.create_time(),
                            "last_check": datetime.utcnow().isoformat()
                        }
                    except psutil.NoSuchProcess:
                        health_status[agent_id] = {
                            "status": "not_found",
                            "last_check": datetime.utcnow().isoformat()
                        }
                else:
                    # Process has exited
                    health_status[agent_id] = {
                        "status": "exited",
                        "exit_code": process.returncode,
                        "last_check": datetime.utcnow().isoformat()
                    }
            except Exception as e:
                health_status[agent_id] = {
                    "status": "error",
                    "error": str(e),
                    "last_check": datetime.utcnow().isoformat()
                }
        
        return health_status
    
    async def get_deployment_summary(self):
        """Get comprehensive deployment summary"""
        health_status = await self.check_agent_health()
        
        # Count statuses
        running_count = sum(1 for status in health_status.values() if status.get("status") == "running")
        total_deployed = len(self.deployed_processes)
        
        # System metrics
        memory = psutil.virtual_memory()
        cpu_percent = psutil.cpu_percent(interval=1)
        
        return {
            "deployment_summary": {
                "total_agents_configured": len(self.agents),
                "total_agents_deployed": total_deployed,
                "agents_currently_running": running_count,
                "deployment_success_rate": (running_count / len(self.agents)) * 100 if self.agents else 0
            },
            "system_resources": {
                "memory_percent": memory.percent,
                "memory_available_gb": memory.available / (1024**3),
                "cpu_percent": cpu_percent
            },
            "agent_health": health_status,
            "last_updated": datetime.utcnow().isoformat()
        }
    
    async def monitor_agents(self, duration_minutes: int = 5):
        """Monitor deployed agents for specified duration"""
        logger.info(f"Starting {duration_minutes}-minute monitoring session")
        
        end_time = time.time() + (duration_minutes * 60)
        
        while time.time() < end_time:
            summary = await self.get_deployment_summary()
            
            running = summary["deployment_summary"]["agents_currently_running"]
            total = summary["deployment_summary"]["total_agents_configured"]
            memory_pct = summary["system_resources"]["memory_percent"]
            cpu_pct = summary["system_resources"]["cpu_percent"]
            
            logger.info(f"Status: {running}/{total} agents running | "
                       f"Memory: {memory_pct:.1f}% | CPU: {cpu_pct:.1f}%")
            
            # Save monitoring data
            monitoring_file = self.data_dir / f"monitoring_{int(time.time())}.json"
            with open(monitoring_file, 'w') as f:
                json.dump(summary, f, indent=2)
            
            await asyncio.sleep(30)  # Check every 30 seconds
        
        logger.info("Monitoring session completed")
        return await self.get_deployment_summary()
    
    def stop_all_agents(self):
        """Stop all deployed agents"""
        logger.info("Stopping all deployed agents")
        
        stopped_count = 0
        for agent_id, process in self.deployed_processes.items():
            try:
                if process.poll() is None:  # Process is running
                    process.terminate()
                    
                    # Wait for graceful shutdown
                    try:
                        process.wait(timeout=10)
                        stopped_count += 1
                        logger.info(f"Stopped {agent_id}")
                    except subprocess.TimeoutExpired:
                        # Force kill if doesn't stop gracefully
                        process.kill()
                        stopped_count += 1
                        logger.warning(f"Force killed {agent_id}")
                        
            except Exception as e:
                logger.error(f"Error stopping {agent_id}: {e}")
        
        logger.info(f"Stopped {stopped_count} agents")
        return stopped_count

async def main():
    """Main deployment function"""
    deployer = OptimizationAgentDeployer()
    
    try:
        logger.info("🚀 Starting Advanced Optimization Agent Deployment")
        
        # Deploy all agents
        deployment_result = await deployer.deploy_all_agents()
        
        if deployment_result["successful_deployments"] > 0:
            logger.info(f"✅ Successfully deployed {deployment_result['successful_deployments']} agents")
            
            # Monitor for 3 minutes
            logger.info("📊 Starting monitoring session...")
            final_summary = await deployer.monitor_agents(duration_minutes=3)
            
            # Display final results
            logger.info("📋 Final Deployment Summary:")
            logger.info(f"  - Total Configured: {final_summary['deployment_summary']['total_agents_configured']}")
            logger.info(f"  - Successfully Running: {final_summary['deployment_summary']['agents_currently_running']}")
            logger.info(f"  - Success Rate: {final_summary['deployment_summary']['deployment_success_rate']:.1f}%")
            
            # Show system impact
            logger.info("💻 System Resources:")
            logger.info(f"  - Memory Usage: {final_summary['system_resources']['memory_percent']:.1f}%")
            logger.info(f"  - CPU Usage: {final_summary['system_resources']['cpu_percent']:.1f}%")
            
        else:
            logger.error("❌ No agents were successfully deployed")
            
    except KeyboardInterrupt:
        logger.info("🛑 Deployment interrupted by user")
    except Exception as e:
        logger.error(f"💥 Deployment failed with error: {e}")
    finally:
        # Cleanup
        logger.info("🧹 Cleaning up...")
        stopped = deployer.stop_all_agents()
        logger.info(f"🏁 Deployment session complete. Stopped {stopped} agents.")

if __name__ == "__main__":
    asyncio.run(main())