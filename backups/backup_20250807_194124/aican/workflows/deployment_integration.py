#!/usr/bin/env python3
"""
Deployment Workflow Integration

Integrates the deployment agent with the workflow system to ensure
proper coordination and sequencing of deployments.
"""

import asyncio
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List

from aican.agents.deployment_agent import DeploymentAgent, DeploymentResult

logger = logging.getLogger(__name__)

class DeploymentWorkflowIntegration:
    """
    Integrates deployment agent with workflow system.
    
    Responsibilities:
    - Monitor workflow completion signals
    - Coordinate with orchestrator agent
    - Manage deployment sequences
    - Handle rollback coordination
    """
    
    def __init__(self):
        self.deployment_agent = DeploymentAgent()
        self.workflow_signal_path = "/Users/nguythe/AiCan_2.0/logs/workflow/"
        self.orchestrator_path = "/Users/nguythe/AiCan_2.0/logs/orchestrator/"
        
        # Ensure directories exist
        Path(self.workflow_signal_path).mkdir(parents=True, exist_ok=True)
        Path(self.orchestrator_path).mkdir(parents=True, exist_ok=True)
    
    async def monitor_workflow_signals(self):
        """Monitor for workflow completion signals"""
        logger.info("Starting workflow signal monitoring")
        
        while True:
            try:
                # Check for deployment approval signal
                approval_file = Path(self.workflow_signal_path) / "deployment_approved.json"
                
                if approval_file.exists():
                    with open(approval_file, 'r') as f:
                        approval_data = json.load(f)
                    
                    # Check if this is a new approval
                    if not approval_data.get('processed', False):
                        logger.info("New deployment approval received")
                        await self._process_deployment_approval(approval_data)
                        
                        # Mark as processed
                        approval_data['processed'] = True
                        with open(approval_file, 'w') as f:
                            json.dump(approval_data, f, indent=2)
                
                await asyncio.sleep(10)  # Check every 10 seconds
                
            except Exception as e:
                logger.error(f"Error monitoring workflow signals: {e}")
                await asyncio.sleep(30)
    
    async def _process_deployment_approval(self, approval_data: Dict[str, Any]):
        """Process a deployment approval from workflow agent"""
        try:
            deployment_request = approval_data.get('deployment_request', {})
            
            # Validate deployment request
            if not self._validate_deployment_request(deployment_request):
                logger.error("Invalid deployment request")
                return
            
            # Execute deployment
            results = await self.deployment_agent.deploy_all(deployment_request)
            
            # Report results to orchestrator
            await self._report_to_orchestrator(results, approval_data)
            
            logger.info(f"Deployment completed: {len(results)} deployments")
            
        except Exception as e:
            logger.error(f"Deployment processing failed: {e}")
            await self._report_deployment_failure(str(e), approval_data)
    
    def _validate_deployment_request(self, request: Dict[str, Any]) -> bool:
        """Validate deployment request structure"""
        required_fields = ['deploy_web', 'deploy_workflows']
        
        for field in required_fields:
            if field not in request:
                logger.error(f"Missing required field: {field}")
                return False
        
        return True
    
    async def _report_to_orchestrator(self, results: List[DeploymentResult], approval_data: Dict[str, Any]):
        """Report deployment results to orchestrator"""
        report = {
            "event": "deployment_completed",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "approval_id": approval_data.get('approval_id', ''),
            "results": [
                {
                    "deployment_id": result.deployment_id,
                    "status": result.status,
                    "url": result.url,
                    "logs": result.logs
                }
                for result in results
            ],
            "summary": {
                "total": len(results),
                "successful": len([r for r in results if r.status == "success"]),
                "failed": len([r for r in results if r.status == "failed"])
            }
        }
        
        report_file = Path(self.orchestrator_path) / "deployment_report.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        logger.info("Reported deployment results to orchestrator")
    
    async def _report_deployment_failure(self, error: str, approval_data: Dict[str, Any]):
        """Report deployment failure to orchestrator"""
        failure_report = {
            "event": "deployment_failed",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "approval_id": approval_data.get('approval_id', ''),
            "error": error,
            "approval_data": approval_data
        }
        
        failure_file = Path(self.orchestrator_path) / "deployment_failure.json"
        with open(failure_file, 'w') as f:
            json.dump(failure_report, f, indent=2)
        
        logger.error("Reported deployment failure to orchestrator")
    
    async def create_deployment_signal(self, 
                                     deployment_type: str,
                                     config: Dict[str, Any]) -> str:
        """Create a deployment approval signal for workflow agent"""
        approval_id = f"approval_{int(datetime.now().timestamp())}"
        
        approval_data = {
            "approval_id": approval_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "all_phases_complete": True,
            "deployment_request": {
                "deploy_web": deployment_type in ["web", "all"],
                "deploy_workflows": deployment_type in ["workflows", "all"],
                "project_path": config.get("project_path", "/Users/nguythe/AiCan_2.0"),
                "workflow_data": config.get("workflow_data", {}),
                **config
            },
            "processed": False
        }
        
        approval_file = Path(self.workflow_signal_path) / "deployment_approved.json"
        with open(approval_file, 'w') as f:
            json.dump(approval_data, f, indent=2)
        
        logger.info(f"Created deployment approval signal: {approval_id}")
        return approval_id
    
    async def check_deployment_status(self, deployment_id: str) -> Dict[str, Any]:
        """Check status of a specific deployment"""
        # Check active deployments
        status = {
            "deployment_id": deployment_id,
            "found": False,
            "status": "unknown"
        }
        
        # Look in deployment logs
        log_file = Path("/Users/nguythe/AiCan_2.0/logs/deployment/") / f"deployment_{deployment_id}.json"
        
        if log_file.exists():
            with open(log_file, 'r') as f:
                deployment_data = json.load(f)
                status.update({
                    "found": True,
                    "status": deployment_data.get("status", "unknown"),
                    "url": deployment_data.get("url"),
                    "timestamp": deployment_data.get("timestamp"),
                    "logs": deployment_data.get("logs", [])
                })
        
        return status
    
    async def trigger_emergency_rollback(self, deployment_ids: List[str]) -> Dict[str, Any]:
        """Trigger emergency rollback for specified deployments"""
        logger.warning(f"Triggering emergency rollback for deployments: {deployment_ids}")
        
        rollback_results = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "rollbacks": []
        }
        
        for deployment_id in deployment_ids:
            try:
                # Load deployment log to get rollback plan
                log_file = Path("/Users/nguythe/AiCan_2.0/logs/deployment/") / f"deployment_{deployment_id}.json"
                
                if log_file.exists():
                    with open(log_file, 'r') as f:
                        deployment_data = json.load(f)
                    
                    rollback_plan = deployment_data.get("rollback_plan", {})
                    
                    if rollback_plan:
                        await self.deployment_agent._execute_rollback(rollback_plan)
                        rollback_results["rollbacks"].append({
                            "deployment_id": deployment_id,
                            "status": "success"
                        })
                    else:
                        rollback_results["rollbacks"].append({
                            "deployment_id": deployment_id,
                            "status": "failed",
                            "error": "No rollback plan found"
                        })
                else:
                    rollback_results["rollbacks"].append({
                        "deployment_id": deployment_id,
                        "status": "failed",
                        "error": "Deployment log not found"
                    })
                    
            except Exception as e:
                rollback_results["rollbacks"].append({
                    "deployment_id": deployment_id,
                    "status": "failed",
                    "error": str(e)
                })
        
        # Save rollback results
        rollback_file = Path("/Users/nguythe/AiCan_2.0/logs/deployment/") / "emergency_rollback.json"
        with open(rollback_file, 'w') as f:
            json.dump(rollback_results, f, indent=2)
        
        return rollback_results
    
    async def schedule_rollback_simulation(self):
        """Schedule monthly rollback simulation"""
        logger.info("Running scheduled rollback simulation")
        
        try:
            simulation_results = await self.deployment_agent.simulate_rollback()
            
            # Report simulation results to orchestrator
            report = {
                "event": "rollback_simulation_completed",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "results": simulation_results
            }
            
            report_file = Path(self.orchestrator_path) / "rollback_simulation_report.json"
            with open(report_file, 'w') as f:
                json.dump(report, f, indent=2)
            
            logger.info("Rollback simulation completed successfully")
            
        except Exception as e:
            logger.error(f"Rollback simulation failed: {e}")
    
    async def schedule_log_audit(self):
        """Schedule weekly log audit"""
        logger.info("Running scheduled log audit")
        
        try:
            audit_results = await self.deployment_agent.audit_logs()
            
            # Report audit results to orchestrator
            report = {
                "event": "log_audit_completed",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "results": audit_results
            }
            
            report_file = Path(self.orchestrator_path) / "log_audit_report.json"
            with open(report_file, 'w') as f:
                json.dump(report, f, indent=2)
            
            logger.info("Log audit completed successfully")
            
        except Exception as e:
            logger.error(f"Log audit failed: {e}")

async def main():
    """Main workflow integration function"""
    integration = DeploymentWorkflowIntegration()
    
    # Start monitoring workflow signals
    await integration.monitor_workflow_signals()

if __name__ == "__main__":
    asyncio.run(main())
