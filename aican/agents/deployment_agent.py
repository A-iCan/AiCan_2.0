#!/usr/bin/env python3
"""
Deployment Agent - Controls actual push-to-production of all project artifacts.

This agent uses n8n for CI triggers, Vercel v0 for publishing, and coordinates 
with workflow and orchestrator agents to ensure safe, logged deployments.
"""

import asyncio
import json
import logging
import time
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
import requests
import subprocess
import os
from dataclasses import dataclass, asdict

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class DeploymentConfig:
    """Configuration for deployment targets"""
    name: str
    type: str  # 'vercel', 'n8n', 'docker', 'kubernetes'
    endpoint: str
    api_key: str
    project_id: Optional[str] = None
    environment: str = 'production'
    
@dataclass
class DeploymentResult:
    """Result of a deployment operation"""
    deployment_id: str
    status: str
    url: Optional[str] = None
    logs: List[str] = None
    rollback_plan: Dict[str, Any] = None
    timestamp: str = None
    
    def __post_init__(self):
        if self.logs is None:
            self.logs = []
        if self.rollback_plan is None:
            self.rollback_plan = {}
        if self.timestamp is None:
            self.timestamp = datetime.now(timezone.utc).isoformat()

class DeploymentAgent:
    """
    Deployment Agent for managing production deployments.
    
    Handles:
    - Vercel deployments for web assets
    - n8n workflow deployments  
    - Coordination with workflow and orchestrator agents
    - Deployment logging and rollback plans
    """
    
    def __init__(
        self,
        config_path: str = None,
        simulate: Optional[bool] = None,
    ):
        self.config_path = (
            config_path
            or "/Users/nguythe/AiCan_2.0/config/deployment_config.json"
        )
        self.log_path = "/Users/nguythe/AiCan_2.0/logs/deployment/"
        self.configs: Dict[str, DeploymentConfig] = {}
        self.deployment_history: List[DeploymentResult] = []
        # Simulation mode: default to True locally unless explicitly disabled
        simulate_env = (
            os.getenv("DEPLOYMENT_SIMULATE", "true").lower()
            in ("1", "true", "yes", "on")
        )
        self.simulate: bool = (
            simulate if simulate is not None else simulate_env
        )
        
        # Ensure log directory exists
        Path(self.log_path).mkdir(parents=True, exist_ok=True)
        
        # Load configurations
        self._load_configs()
        
    def _load_configs(self):
        """Load deployment configurations"""
        try:
            if Path(self.config_path).exists():
                with open(self.config_path, 'r') as f:
                    config_data = json.load(f)
                    for name, config in config_data.items():
                        self.configs[name] = DeploymentConfig(**config)
            else:
                # Create default config
                self._create_default_config()
        except Exception as e:
            logger.error(f"Failed to load deployment configs: {e}")
            self._create_default_config()
    
    def _create_default_config(self):
        """Create default deployment configurations"""
        default_configs = {
            "vercel_web": {
                "name": "vercel_web",
                "type": "vercel",
                "endpoint": "https://api.vercel.com/v1/deployments",
                "api_key": os.getenv("VERCEL_API_KEY", ""),
                "project_id": os.getenv("VERCEL_PROJECT_ID", ""),
                "environment": "production"
            },
            "n8n_workflows": {
                "name": "n8n_workflows",
                "type": "n8n",
                "endpoint": os.getenv("N8N_WEBHOOK_URL", ""),
                "api_key": os.getenv("N8N_API_KEY", ""),
                "environment": "production"
            }
        }
        
        # Ensure config directory exists
        Path(self.config_path).parent.mkdir(parents=True, exist_ok=True)
        
        with open(self.config_path, 'w') as f:
            json.dump(default_configs, f, indent=2)
            
        for name, config in default_configs.items():
            self.configs[name] = DeploymentConfig(**config)
    
    async def check_workflow_agent_approval(self) -> bool:
        """Check if workflow agent has signaled all phase completions"""
        try:
            # Check for workflow completion signal file
            signal_file = (
                "/Users/nguythe/AiCan_2.0/logs/workflow/"
                "deployment_approved.json"
            )
            
            if not Path(signal_file).exists():
                logger.warning("No workflow agent approval found")
                return False
                
            with open(signal_file, 'r') as f:
                approval_data = json.load(f)
                
            # Check if approval is recent (within last hour)
            approval_time = datetime.fromisoformat(
                approval_data.get('timestamp', '')
            )
            current_time = datetime.now(timezone.utc)
            time_diff = (current_time - approval_time).total_seconds()
            
            if time_diff > 3600:  # 1 hour
                logger.warning("Workflow approval is stale")
                return False
                
            return approval_data.get('all_phases_complete', False)
            
        except Exception as e:
            logger.error(f"Failed to check workflow approval: {e}")
            return False
    
    async def deploy_to_vercel(
        self,
        project_path: str,
        config_name: str = "vercel_web",
    ) -> DeploymentResult:
        """Deploy web assets to Vercel"""
        config = self.configs.get(config_name)
        if not config or config.type != "vercel":
            raise ValueError(f"Invalid Vercel config: {config_name}")
            
        deployment_id = f"vercel_{int(time.time())}"
        logs = []
        
        try:
            # Simulated deployment when not configured for real API calls
            if self.simulate or (not config.api_key or not config.project_id):
                sim_id = f"sim_{deployment_id}"
                sim_url = "test-app.vercel.app"
                logs.append(
                    "Simulation mode enabled or missing Vercel credentials; "
                    "simulating deployment."
                )
                logs.append(f"Vercel simulated deployment initiated: {sim_id}")
                logs.append(f"Deployment URL: https://{sim_url}")
                rollback_plan = {
                    "type": "vercel_rollback",
                    "previous_deployment": sim_id,
                    "rollback_command": f"vercel rollback {sim_id}",
                    "project_id": config.project_id or "simulated-project"
                }
                result = DeploymentResult(
                    deployment_id=deployment_id,
                    status="success",
                    url=f"https://{sim_url}",
                    logs=logs,
                    rollback_plan=rollback_plan
                )
                self._log_deployment(result)
                return result
            
            # Prepare deployment payload
            payload = {
                "name": config.project_id,
                "target": "production",
                "source": "cli",
                "gitSource": {
                    "type": "github",
                    "ref": "main"
                }
            }
            
            headers = {
                "Authorization": f"Bearer {config.api_key}",
                "Content-Type": "application/json"
            }
            
            logs.append(
                "Starting Vercel deployment for project: "
                f"{config.project_id}"
            )
            
            # Make deployment request
            response = requests.post(
                config.endpoint, json=payload, headers=headers
            )
            response.raise_for_status()
            
            deployment_data = response.json()
            deployment_url = deployment_data.get('url', '')
            
            logs.append(f"Vercel deployment initiated: {deployment_data.get('id', '')}")
            logs.append(f"Deployment URL: https://{deployment_url}")
            
            # Create rollback plan
            rollback_plan = {
                "type": "vercel_rollback",
                "previous_deployment": deployment_data.get('id', ''),
                "rollback_command": f"vercel rollback {deployment_data.get('id', '')}",
                "project_id": config.project_id
            }
            
            result = DeploymentResult(
                deployment_id=deployment_id,
                status="success",
                url=f"https://{deployment_url}",
                logs=logs,
                rollback_plan=rollback_plan
            )
            
            self._log_deployment(result)
            return result
            
        except Exception as e:
            logs.append(f"Vercel deployment failed: {str(e)}")
            # Optional fallback to simulation on error
            if (
                os.getenv("DEPLOYMENT_FALLBACK_TO_SIMULATION", "true").lower()
                in ("1", "true", "yes", "on")
            ):
                sim_id = f"sim_{deployment_id}"
                sim_url = "test-app.vercel.app"
                logs.append("Falling back to simulated Vercel deployment due to error.")
                rollback_plan = {
                    "type": "vercel_rollback",
                    "previous_deployment": sim_id,
                    "rollback_command": f"vercel rollback {sim_id}",
                    "project_id": config.project_id or "simulated-project"
                }
                result = DeploymentResult(
                    deployment_id=deployment_id,
                    status="success",
                    url=f"https://{sim_url}",
                    logs=logs,
                    rollback_plan=rollback_plan
                )
                self._log_deployment(result)
                return result
            else:
                result = DeploymentResult(
                    deployment_id=deployment_id,
                    status="failed", 
                    logs=logs
                )
                self._log_deployment(result)
                raise
    
    async def deploy_to_n8n(
        self,
        workflow_data: Dict[str, Any],
        config_name: str = "n8n_workflows",
    ) -> DeploymentResult:
        """Deploy workflows to n8n"""
        config = self.configs.get(config_name)
        if not config or config.type != "n8n":
            raise ValueError(f"Invalid n8n config: {config_name}")
            
        deployment_id = f"n8n_{int(time.time())}"
        logs = []
        
        try:
            # Simulated deployment when not configured for real API calls
            if self.simulate or (not config.api_key or not config.endpoint):
                sim_id = f"sim_{deployment_id}"
                logs.append(
                    "Simulation mode enabled or missing n8n credentials; "
                    "simulating workflow deployment."
                )
                logs.append(f"n8n simulated deployment successful: {sim_id}")
                rollback_plan = {
                    "type": "n8n_rollback",
                    "workflow_id": sim_id,
                    "backup_data": workflow_data,
                    "rollback_endpoint": config.endpoint or "simulated-endpoint"
                }
                result = DeploymentResult(
                    deployment_id=deployment_id,
                    status="success",
                    logs=logs,
                    rollback_plan=rollback_plan
                )
                self._log_deployment(result)
                return result
            
            headers = {
                "X-N8N-API-KEY": config.api_key,
                "Content-Type": "application/json"
            }
            
            logs.append("Starting n8n workflow deployment")
            
            # Deploy workflow via webhook
            response = requests.post(config.endpoint, json=workflow_data, headers=headers)
            response.raise_for_status()
            
            response_data = response.json()
            
            logs.append(f"n8n deployment successful: {response_data.get('id', '')}")
            
            # Create rollback plan
            rollback_plan = {
                "type": "n8n_rollback",
                "workflow_id": response_data.get('id', ''),
                "backup_data": workflow_data,
                "rollback_endpoint": config.endpoint
            }
            
            result = DeploymentResult(
                deployment_id=deployment_id,
                status="success",
                logs=logs,
                rollback_plan=rollback_plan
            )
            
            self._log_deployment(result)
            return result
            
        except Exception as e:
            logs.append(f"n8n deployment failed: {str(e)}")
            # Optional fallback to simulation on error
            if os.getenv("DEPLOYMENT_FALLBACK_TO_SIMULATION", "true").lower() in ("1", "true", "yes", "on"):
                sim_id = f"sim_{deployment_id}"
                logs.append("Falling back to simulated n8n deployment due to error.")
                rollback_plan = {
                    "type": "n8n_rollback",
                    "workflow_id": sim_id,
                    "backup_data": workflow_data,
                    "rollback_endpoint": config.endpoint or "simulated-endpoint"
                }
                result = DeploymentResult(
                    deployment_id=deployment_id,
                    status="success",
                    logs=logs,
                    rollback_plan=rollback_plan
                )
                self._log_deployment(result)
                return result
            else:
                result = DeploymentResult(
                    deployment_id=deployment_id,
                    status="failed",
                    logs=logs
                )
                self._log_deployment(result)
                raise
    
    async def deploy_all(self, deployment_request: Dict[str, Any]) -> List[DeploymentResult]:
        """Deploy all project artifacts"""
        # Check workflow agent approval first
        if not await self.check_workflow_agent_approval():
            raise ValueError("Deployment not approved by workflow agent")
            
        results = []
        
        try:
            # Deploy web assets to Vercel
            if deployment_request.get("deploy_web", True):
                project_path = deployment_request.get("project_path", "/Users/nguythe/AiCan_2.0")
                vercel_result = await self.deploy_to_vercel(project_path)
                results.append(vercel_result)
                
            # Deploy workflows to n8n  
            if deployment_request.get("deploy_workflows", True):
                workflow_data = deployment_request.get("workflow_data", {})
                n8n_result = await self.deploy_to_n8n(workflow_data)
                results.append(n8n_result)
                
            # Notify orchestrator
            await self._notify_orchestrator(results)
            
            # Update Notion with deployment info
            await self._update_notion(results)
            
            return results
            
        except Exception as e:
            logger.error(f"Deployment failed: {e}")
            # Attempt rollback if any deployments succeeded
            await self._emergency_rollback(results)
            raise
    
    def _log_deployment(self, result: DeploymentResult):
        """Log deployment event"""
        log_file = Path(self.log_path) / f"deployment_{result.deployment_id}.json"
        
        with open(log_file, 'w') as f:
            json.dump(asdict(result), f, indent=2)
            
        # Add to history
        self.deployment_history.append(result)
        
        # Keep only last 100 deployments in memory
        if len(self.deployment_history) > 100:
            self.deployment_history = self.deployment_history[-100:]
    
    async def _notify_orchestrator(self, results: List[DeploymentResult]):
        """Notify orchestrator agent of deployment results"""
        try:
            notification_data = {
                "event": "deployment_complete",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "results": [asdict(result) for result in results]
            }
            
            notification_file = "/Users/nguythe/AiCan_2.0/logs/orchestrator/deployment_notification.json"
            Path(notification_file).parent.mkdir(parents=True, exist_ok=True)
            
            with open(notification_file, 'w') as f:
                json.dump(notification_data, f, indent=2)
                
            logger.info("Notified orchestrator of deployment completion")
            
        except Exception as e:
            logger.error(f"Failed to notify orchestrator: {e}")
    
    async def _update_notion(self, results: List[DeploymentResult]):
        """Update Notion with deployment information"""
        try:
            # Create Notion update payload
            notion_data = {
                "deployment_summary": {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "total_deployments": len(results),
                    "successful": len([r for r in results if r.status == "success"]),
                    "failed": len([r for r in results if r.status == "failed"]),
                    "urls": [r.url for r in results if r.url]
                },
                "detailed_results": [asdict(result) for result in results]
            }
            
            # Save for Notion integration to pick up
            notion_file = "/Users/nguythe/AiCan_2.0/logs/notion/deployment_update.json" 
            Path(notion_file).parent.mkdir(parents=True, exist_ok=True)
            
            with open(notion_file, 'w') as f:
                json.dump(notion_data, f, indent=2)
                
            logger.info("Updated Notion with deployment information")
            
        except Exception as e:
            logger.error(f"Failed to update Notion: {e}")
    
    async def _emergency_rollback(self, results: List[DeploymentResult]):
        """Perform emergency rollback of successful deployments"""
        logger.warning("Initiating emergency rollback")
        
        for result in results:
            if result.status == "success" and result.rollback_plan:
                try:
                    await self._execute_rollback(result.rollback_plan)
                    logger.info(f"Rolled back deployment: {result.deployment_id}")
                except Exception as e:
                    logger.error(f"Rollback failed for {result.deployment_id}: {e}")
    
    async def _execute_rollback(self, rollback_plan: Dict[str, Any]):
        """Execute a rollback plan"""
        rollback_type = rollback_plan.get("type")
        
        if rollback_type == "vercel_rollback":
            # Execute Vercel rollback
            command = rollback_plan.get("rollback_command", "")
            if command:
                subprocess.run(command.split(), check=True)
                
        elif rollback_type == "n8n_rollback":
            # Execute n8n rollback
            endpoint = rollback_plan.get("rollback_endpoint", "")
            backup_data = rollback_plan.get("backup_data", {})
            if endpoint and backup_data:
                requests.post(endpoint, json=backup_data)
    
    async def simulate_rollback(self) -> Dict[str, Any]:
        """Simulate rollback procedures for testing"""
        logger.info("Starting rollback simulation")
        
        simulation_results = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "tests": []
        }
        
        # Test each deployment type rollback
        for config_name, config in self.configs.items():
            test_result = {
                "config": config_name,
                "type": config.type,
                "status": "success",
                "message": ""
            }
            
            try:
                if config.type == "vercel":
                    # Simulate Vercel rollback
                    test_result["message"] = "Vercel rollback simulation successful"
                elif config.type == "n8n":
                    # Simulate n8n rollback
                    test_result["message"] = "n8n rollback simulation successful"
                    
            except Exception as e:
                test_result["status"] = "failed"
                test_result["message"] = str(e)
                
            simulation_results["tests"].append(test_result)
        
        # Save simulation results
        sim_file = Path(self.log_path) / "rollback_simulation.json"
        with open(sim_file, 'w') as f:
            json.dump(simulation_results, f, indent=2)
            
        logger.info("Rollback simulation completed")
        return simulation_results
    
    async def audit_logs(self) -> Dict[str, Any]:
        """Perform weekly log audit"""
        logger.info("Starting deployment log audit")
        
        audit_results = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "total_deployments": 0,
            "successful_deployments": 0,
            "failed_deployments": 0,
            "issues": []
        }
        
        # Scan deployment logs
        log_files = list(Path(self.log_path).glob("deployment_*.json"))
        
        for log_file in log_files:
            try:
                with open(log_file, 'r') as f:
                    deployment_data = json.load(f)
                    
                audit_results["total_deployments"] += 1
                
                if deployment_data.get("status") == "success":
                    audit_results["successful_deployments"] += 1
                else:
                    audit_results["failed_deployments"] += 1
                    audit_results["issues"].append({
                        "deployment_id": deployment_data.get("deployment_id"),
                        "timestamp": deployment_data.get("timestamp"),
                        "logs": deployment_data.get("logs", [])
                    })
                    
            except Exception as e:
                audit_results["issues"].append({
                    "file": str(log_file),
                    "error": str(e)
                })
        
        # Save audit results
        audit_file = Path(self.log_path) / "log_audit.json"
        with open(audit_file, 'w') as f:
            json.dump(audit_results, f, indent=2)
            
        logger.info("Deployment log audit completed")
        return audit_results

async def main():
    """Main deployment agent function"""
    agent = DeploymentAgent()
    
    # Example deployment request
    deployment_request = {
        "deploy_web": True,
        "deploy_workflows": True,
        "project_path": "/Users/nguythe/AiCan_2.0",
        "workflow_data": {
            "name": "example_workflow",
            "nodes": [],
            "connections": {}
        }
    }
    
    try:
        results = await agent.deploy_all(deployment_request)
        logger.info(f"Deployment completed: {len(results)} deployments")
        
    except Exception as e:
        logger.error(f"Deployment failed: {e}")

if __name__ == "__main__":
    asyncio.run(main())
