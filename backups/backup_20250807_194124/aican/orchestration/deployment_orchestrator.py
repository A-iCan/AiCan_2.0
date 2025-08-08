#!/usr/bin/env python3
"""
Deployment Orchestrator Integration

Integrates the deployment agent with the main orchestrator system
to provide centralized coordination and monitoring.
"""

import asyncio
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)

class DeploymentOrchestrator:
    """
    Orchestrates deployment operations across the entire system.
    
    Responsibilities:
    - Coordinate with workflow agents
    - Manage deployment sequences
    - Monitor deployment health
    - Handle rollback coordination
    - Report to Notion and other systems
    """
    
    def __init__(self):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.logs_path = self.base_path / "logs"
        self.deployment_path = self.logs_path / "deployment"
        self.orchestrator_path = self.logs_path / "orchestrator"
        self.notion_path = self.logs_path / "notion"
        
        # Ensure directories exist
        for path in [self.deployment_path, self.orchestrator_path, self.notion_path]:
            path.mkdir(parents=True, exist_ok=True)
        
        self.active_deployments: Dict[str, Dict[str, Any]] = {}
        self.deployment_queue: List[Dict[str, Any]] = []
    
    async def orchestrate_deployment(self, 
                                   deployment_request: Dict[str, Any]) -> Dict[str, Any]:
        """
        Orchestrate a complete deployment process.
        
        Args:
            deployment_request: Complete deployment specification
            
        Returns:
            Orchestration result with deployment details
        """
        orchestration_id = f"orch_{int(datetime.now().timestamp())}"
        
        logger.info(f"Starting deployment orchestration: {orchestration_id}")
        
        try:
            # Step 1: Validate prerequisites
            validation_result = await self._validate_deployment_prerequisites(deployment_request)
            if not validation_result["valid"]:
                raise Exception(f"Prerequisites validation failed: {validation_result['errors']}")
            
            # Step 2: Create deployment plan
            deployment_plan = await self._create_deployment_plan(deployment_request)
            
            # Step 3: Execute deployment phases
            execution_result = await self._execute_deployment_phases(deployment_plan)
            
            # Step 4: Verify deployment success
            verification_result = await self._verify_deployment_success(execution_result)
            
            # Step 5: Update tracking systems
            await self._update_tracking_systems(orchestration_id, execution_result)
            
            result = {
                "orchestration_id": orchestration_id,
                "status": "success",
                "deployment_plan": deployment_plan,
                "execution_result": execution_result,
                "verification_result": verification_result,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            
            await self._save_orchestration_result(result)
            
            logger.info(f"Deployment orchestration completed successfully: {orchestration_id}")
            return result
            
        except Exception as e:
            error_result = {
                "orchestration_id": orchestration_id,
                "status": "failed",
                "error": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            
            await self._save_orchestration_result(error_result)
            await self._handle_orchestration_failure(orchestration_id, str(e))
            
            logger.error(f"Deployment orchestration failed: {orchestration_id} - {e}")
            raise
    
    async def _validate_deployment_prerequisites(self, 
                                               request: Dict[str, Any]) -> Dict[str, Any]:
        """Validate all deployment prerequisites"""
        validation_result = {
            "valid": True,
            "errors": [],
            "checks": []
        }
        
        # Check workflow agent approval
        workflow_check = await self._check_workflow_approval()
        validation_result["checks"].append({
            "name": "workflow_approval",
            "status": "passed" if workflow_check else "failed",
            "message": "Workflow agent approval" if workflow_check else "No workflow approval found"
        })
        
        if not workflow_check:
            validation_result["valid"] = False
            validation_result["errors"].append("Workflow agent has not approved deployment")
        
        # Check deployment targets availability
        targets_check = await self._check_deployment_targets(request)
        validation_result["checks"].append({
            "name": "deployment_targets",
            "status": "passed" if targets_check["available"] else "failed",
            "message": targets_check["message"]
        })
        
        if not targets_check["available"]:
            validation_result["valid"] = False
            validation_result["errors"].append("Deployment targets not available")
        
        # Check for conflicting deployments
        conflicts_check = await self._check_deployment_conflicts()
        validation_result["checks"].append({
            "name": "deployment_conflicts",
            "status": "passed" if not conflicts_check["has_conflicts"] else "failed",
            "message": conflicts_check["message"]
        })
        
        if conflicts_check["has_conflicts"]:
            validation_result["valid"] = False
            validation_result["errors"].append("Conflicting deployments detected")
        
        return validation_result
    
    async def _check_workflow_approval(self) -> bool:
        """Check if workflow agent has approved deployment"""
        approval_file = self.logs_path / "workflow" / "deployment_approved.json"
        
        if not approval_file.exists():
            return False
        
        try:
            with open(approval_file, 'r') as f:
                approval_data = json.load(f)
            
            # Check if approval is recent and valid
            approval_time = datetime.fromisoformat(approval_data.get('timestamp', ''))
            current_time = datetime.now(timezone.utc)
            time_diff = (current_time - approval_time).total_seconds()
            
            return (time_diff < 3600 and  # Within last hour
                   approval_data.get('all_phases_complete', False) and
                   not approval_data.get('processed', False))
        
        except Exception as e:
            logger.error(f"Error checking workflow approval: {e}")
            return False
    
    async def _check_deployment_targets(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Check if deployment targets are available"""
        result = {
            "available": True,
            "message": "All deployment targets available",
            "target_status": {}
        }
        
        # Check Vercel availability
        if request.get("deploy_web", False):
            vercel_status = await self._check_vercel_status()
            result["target_status"]["vercel"] = vercel_status
            if not vercel_status["available"]:
                result["available"] = False
                result["message"] = "Vercel deployment target unavailable"
        
        # Check n8n availability
        if request.get("deploy_workflows", False):
            n8n_status = await self._check_n8n_status()
            result["target_status"]["n8n"] = n8n_status
            if not n8n_status["available"]:
                result["available"] = False
                result["message"] = "n8n deployment target unavailable"
        
        return result
    
    async def _check_vercel_status(self) -> Dict[str, Any]:
        """Check Vercel API availability"""
        try:
            # Simulate Vercel API check
            return {
                "available": True,
                "status": "healthy",
                "response_time": 150
            }
        except Exception as e:
            return {
                "available": False,
                "status": "error",
                "error": str(e)
            }
    
    async def _check_n8n_status(self) -> Dict[str, Any]:
        """Check n8n API availability"""
        try:
            # Simulate n8n API check
            return {
                "available": True,
                "status": "healthy",
                "response_time": 200
            }
        except Exception as e:
            return {
                "available": False,
                "status": "error",
                "error": str(e)
            }
    
    async def _check_deployment_conflicts(self) -> Dict[str, Any]:
        """Check for conflicting active deployments"""
        result = {
            "has_conflicts": False,
            "message": "No deployment conflicts",
            "active_deployments": []
        }
        
        # Check for active deployment files
        active_files = list(self.deployment_path.glob("deployment_*.json"))
        
        for file_path in active_files:
            try:
                with open(file_path, 'r') as f:
                    deployment_data = json.load(f)
                
                if deployment_data.get("status") == "pending":
                    result["active_deployments"].append({
                        "deployment_id": deployment_data.get("deployment_id"),
                        "timestamp": deployment_data.get("timestamp")
                    })
            except Exception as e:
                logger.warning(f"Error reading deployment file {file_path}: {e}")
        
        if result["active_deployments"]:
            result["has_conflicts"] = True
            result["message"] = f"Found {len(result['active_deployments'])} active deployments"
        
        return result
    
    async def _create_deployment_plan(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Create detailed deployment execution plan"""
        plan = {
            "plan_id": f"plan_{int(datetime.now().timestamp())}",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "phases": [],
            "rollback_strategy": {},
            "estimated_duration": 0
        }
        
        # Phase 1: Pre-deployment validation
        plan["phases"].append({
            "phase": "pre_deployment",
            "name": "Pre-deployment Validation",
            "tasks": [
                "Verify source code integrity",
                "Run pre-deployment tests",
                "Create deployment artifacts"
            ],
            "estimated_duration": 120  # 2 minutes
        })
        
        # Phase 2: Web deployment (if requested)
        if request.get("deploy_web", False):
            plan["phases"].append({
                "phase": "web_deployment",
                "name": "Web Assets Deployment",
                "tasks": [
                    "Deploy to Vercel",
                    "Verify deployment URL",
                    "Run smoke tests"
                ],
                "estimated_duration": 300  # 5 minutes
            })
        
        # Phase 3: Workflow deployment (if requested)
        if request.get("deploy_workflows", False):
            plan["phases"].append({
                "phase": "workflow_deployment",
                "name": "Workflow Deployment",
                "tasks": [
                    "Deploy to n8n",
                    "Activate workflows",
                    "Verify workflow execution"
                ],
                "estimated_duration": 180  # 3 minutes
            })
        
        # Phase 4: Post-deployment verification
        plan["phases"].append({
            "phase": "post_deployment",
            "name": "Post-deployment Verification",
            "tasks": [
                "Run integration tests",
                "Verify system health",
                "Update documentation"
            ],
            "estimated_duration": 240  # 4 minutes
        })
        
        # Calculate total estimated duration
        plan["estimated_duration"] = sum(phase["estimated_duration"] for phase in plan["phases"])
        
        # Create rollback strategy
        plan["rollback_strategy"] = {
            "automatic_rollback_triggers": [
                "Deployment failure",
                "Health check failure",
                "Critical error threshold exceeded"
            ],
            "rollback_steps": [
                "Stop new deployments",
                "Revert to previous version",
                "Verify rollback success",
                "Notify stakeholders"
            ],
            "rollback_timeout": 600  # 10 minutes
        }
        
        return plan
    
    async def _execute_deployment_phases(self, plan: Dict[str, Any]) -> Dict[str, Any]:
        """Execute deployment phases according to plan"""
        execution_result = {
            "plan_id": plan["plan_id"],
            "started_at": datetime.now(timezone.utc).isoformat(),
            "phases": [],
            "overall_status": "in_progress"
        }
        
        try:
            for phase in plan["phases"]:
                phase_result = await self._execute_deployment_phase(phase)
                execution_result["phases"].append(phase_result)
                
                if phase_result["status"] != "success":
                    execution_result["overall_status"] = "failed"
                    break
            
            if execution_result["overall_status"] == "in_progress":
                execution_result["overall_status"] = "success"
            
            execution_result["completed_at"] = datetime.now(timezone.utc).isoformat()
            
        except Exception as e:
            execution_result["overall_status"] = "failed"
            execution_result["error"] = str(e)
            execution_result["completed_at"] = datetime.now(timezone.utc).isoformat()
        
        return execution_result
    
    async def _execute_deployment_phase(self, phase: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a single deployment phase"""
        phase_result = {
            "phase": phase["phase"],
            "name": phase["name"],
            "started_at": datetime.now(timezone.utc).isoformat(),
            "status": "in_progress",
            "tasks": []
        }
        
        try:
            for task in phase["tasks"]:
                task_result = await self._execute_deployment_task(task, phase["phase"])
                phase_result["tasks"].append(task_result)
                
                if task_result["status"] != "success":
                    phase_result["status"] = "failed"
                    break
            
            if phase_result["status"] == "in_progress":
                phase_result["status"] = "success"
            
            phase_result["completed_at"] = datetime.now(timezone.utc).isoformat()
            
        except Exception as e:
            phase_result["status"] = "failed"
            phase_result["error"] = str(e)
            phase_result["completed_at"] = datetime.now(timezone.utc).isoformat()
        
        return phase_result
    
    async def _execute_deployment_task(self, task: str, phase: str) -> Dict[str, Any]:
        """Execute a single deployment task"""
        task_result = {
            "task": task,
            "started_at": datetime.now(timezone.utc).isoformat(),
            "status": "success",
            "output": f"Task '{task}' completed successfully"
        }
        
        # Simulate task execution with appropriate delay
        await asyncio.sleep(1)
        
        task_result["completed_at"] = datetime.now(timezone.utc).isoformat()
        return task_result
    
    async def _verify_deployment_success(self, execution_result: Dict[str, Any]) -> Dict[str, Any]:
        """Verify deployment was successful"""
        verification_result = {
            "overall_status": "passed",
            "checks": [],
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        # Check if all phases completed successfully
        for phase in execution_result["phases"]:
            check_result = {
                "check": f"Phase {phase['phase']} completion",
                "status": "passed" if phase["status"] == "success" else "failed",
                "details": phase.get("error", "Phase completed successfully")
            }
            verification_result["checks"].append(check_result)
            
            if phase["status"] != "success":
                verification_result["overall_status"] = "failed"
        
        return verification_result
    
    async def _update_tracking_systems(self, 
                                     orchestration_id: str,
                                     execution_result: Dict[str, Any]):
        """Update external tracking systems with deployment results"""
        # Update Notion
        await self._update_notion_tracking(orchestration_id, execution_result)
        
        # Update other monitoring systems
        await self._update_monitoring_systems(orchestration_id, execution_result)
    
    async def _update_notion_tracking(self, 
                                    orchestration_id: str,
                                    execution_result: Dict[str, Any]):
        """Update Notion with deployment tracking information"""
        notion_update = {
            "event": "deployment_orchestration_completed",
            "orchestration_id": orchestration_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "status": execution_result["overall_status"],
            "summary": {
                "total_phases": len(execution_result["phases"]),
                "successful_phases": len([p for p in execution_result["phases"] if p["status"] == "success"]),
                "failed_phases": len([p for p in execution_result["phases"] if p["status"] == "failed"])
            },
            "execution_details": execution_result
        }
        
        notion_file = self.notion_path / "deployment_tracking.json"
        with open(notion_file, 'w') as f:
            json.dump(notion_update, f, indent=2)
        
        logger.info(f"Updated Notion tracking for orchestration: {orchestration_id}")
    
    async def _update_monitoring_systems(self, 
                                       orchestration_id: str,
                                       execution_result: Dict[str, Any]):
        """Update monitoring systems with deployment metrics"""
        monitoring_data = {
            "orchestration_id": orchestration_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "metrics": {
                "deployment_duration": self._calculate_deployment_duration(execution_result),
                "phase_count": len(execution_result["phases"]),
                "success_rate": self._calculate_success_rate(execution_result),
                "status": execution_result["overall_status"]
            }
        }
        
        monitoring_file = self.orchestrator_path / "deployment_metrics.json"
        with open(monitoring_file, 'w') as f:
            json.dump(monitoring_data, f, indent=2)
        
        logger.info(f"Updated monitoring systems for orchestration: {orchestration_id}")
    
    def _calculate_deployment_duration(self, execution_result: Dict[str, Any]) -> float:
        """Calculate total deployment duration in seconds"""
        try:
            started = datetime.fromisoformat(execution_result["started_at"])
            completed = datetime.fromisoformat(execution_result["completed_at"])
            return (completed - started).total_seconds()
        except Exception:
            return 0.0
    
    def _calculate_success_rate(self, execution_result: Dict[str, Any]) -> float:
        """Calculate deployment success rate"""
        total_phases = len(execution_result["phases"])
        if total_phases == 0:
            return 0.0
        
        successful_phases = len([p for p in execution_result["phases"] if p["status"] == "success"])
        return (successful_phases / total_phases) * 100
    
    async def _save_orchestration_result(self, result: Dict[str, Any]):
        """Save orchestration result to file"""
        result_file = self.orchestrator_path / f"orchestration_{result['orchestration_id']}.json"
        with open(result_file, 'w') as f:
            json.dump(result, f, indent=2)
    
    async def _handle_orchestration_failure(self, orchestration_id: str, error: str):
        """Handle orchestration failure"""
        failure_data = {
            "orchestration_id": orchestration_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "error": error,
            "recovery_actions": [
                "Investigate failure cause",
                "Check system health",
                "Review logs",
                "Consider rollback if needed"
            ]
        }
        
        failure_file = self.orchestrator_path / f"orchestration_failure_{orchestration_id}.json"
        with open(failure_file, 'w') as f:
            json.dump(failure_data, f, indent=2)
        
        logger.error(f"Orchestration failure handled: {orchestration_id}")

async def main():
    """Main orchestrator function"""
    orchestrator = DeploymentOrchestrator()
    
    # Example orchestration request
    deployment_request = {
        "deploy_web": True,
        "deploy_workflows": True,
        "project_path": "/Users/nguythe/AiCan_2.0",
        "workflow_data": {
            "name": "production_workflows",
            "nodes": [],
            "connections": {}
        }
    }
    
    try:
        result = await orchestrator.orchestrate_deployment(deployment_request)
        logger.info(f"Orchestration completed: {result['orchestration_id']}")
        
    except Exception as e:
        logger.error(f"Orchestration failed: {e}")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
