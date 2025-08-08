#!/usr/bin/env python3
"""
Deployment Integration - Integrates deployment agent with workflow and orchestrator agents.
"""

import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import Dict, Any, List
from pathlib import Path
import sys

# Add parent directory to path for imports  
sys.path.append(str(Path(__file__).parent.parent))

# Import moved to avoid circular dependency

logger = logging.getLogger(__name__)

class DeploymentIntegration:
    """
    Handles integration between deployment agent and other system components.
    
    Responsibilities:
    - Workflow agent coordination
    - Orchestrator notifications
    - Notion updates
    - Status synchronization
    """
    
    def __init__(self):
        from aican.agents.deployment_agent import DeploymentAgent
        self.deployment_agent = DeploymentAgent()
        self.integration_log = "/Users/nguythe/AiCan_2.0/logs/deployment/integration.log"
        
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(self.integration_log),
                logging.StreamHandler()
            ]
        )
    
    async def notify_workflow_agent(self, event: str, data: Dict[str, Any]):
        """Notify workflow agent of deployment events"""
        try:
            notification = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "event": event,
                "source": "deployment_agent",
                "data": data
            }
            
            # Write notification file for workflow agent to pick up
            workflow_notification_file = "/Users/nguythe/AiCan_2.0/logs/workflow/deployment_events.json"
            Path(workflow_notification_file).parent.mkdir(parents=True, exist_ok=True)
            
            # Load existing notifications
            existing_notifications = []
            if Path(workflow_notification_file).exists():
                with open(workflow_notification_file, 'r') as f:
                    existing_notifications = json.load(f)
            
            # Add new notification
            existing_notifications.append(notification)
            
            # Keep only last 100 notifications
            if len(existing_notifications) > 100:
                existing_notifications = existing_notifications[-100:]
            
            # Save updated notifications
            with open(workflow_notification_file, 'w') as f:
                json.dump(existing_notifications, f, indent=2)
            
            logger.info(f"Notified workflow agent: {event}")
            
        except Exception as e:
            logger.error(f"Failed to notify workflow agent: {e}")
    
    async def notify_orchestrator(self, event: str, data: Dict[str, Any]):
        """Notify orchestrator agent of deployment events"""
        try:
            notification = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "event": event,
                "source": "deployment_agent",
                "data": data
            }
            
            # Write notification file for orchestrator to pick up
            orchestrator_notification_file = "/Users/nguythe/AiCan_2.0/logs/orchestrator/deployment_events.json"
            Path(orchestrator_notification_file).parent.mkdir(parents=True, exist_ok=True)
            
            # Load existing notifications
            existing_notifications = []
            if Path(orchestrator_notification_file).exists():
                with open(orchestrator_notification_file, 'r') as f:
                    existing_notifications = json.load(f)
            
            # Add new notification
            existing_notifications.append(notification)
            
            # Keep only last 100 notifications
            if len(existing_notifications) > 100:
                existing_notifications = existing_notifications[-100:]
            
            # Save updated notifications
            with open(orchestrator_notification_file, 'w') as f:
                json.dump(existing_notifications, f, indent=2)
            
            logger.info(f"Notified orchestrator: {event}")
            
        except Exception as e:
            logger.error(f"Failed to notify orchestrator: {e}")
    
    async def update_notion_deployment_status(self, deployment_data: Dict[str, Any]):
        """Update Notion with deployment status"""
        try:
            notion_update = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "type": "deployment_status_update",
                "data": deployment_data
            }
            
            # Write update file for Notion integration to pick up
            notion_update_file = "/Users/nguythe/AiCan_2.0/logs/notion/deployment_status.json"
            Path(notion_update_file).parent.mkdir(parents=True, exist_ok=True)
            
            with open(notion_update_file, 'w') as f:
                json.dump(notion_update, f, indent=2)
            
            logger.info("Updated Notion with deployment status")
            
        except Exception as e:
            logger.error(f"Failed to update Notion: {e}")
    
    async def sync_deployment_state(self):
        """Synchronize deployment state across all agents"""
        try:
            # Get deployment status
            deployment_status = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "agent_status": "active",
                "recent_deployments": len(self.deployment_agent.deployment_history),
                "configurations": list(self.deployment_agent.configs.keys()),
                "last_audit": self._get_last_audit_time(),
                "last_rollback_simulation": self._get_last_rollback_simulation_time()
            }
            
            # Notify all components
            await self.notify_workflow_agent("deployment_state_sync", deployment_status)
            await self.notify_orchestrator("deployment_state_sync", deployment_status)
            await self.update_notion_deployment_status(deployment_status)
            
            logger.info("Deployment state synchronized")
            
        except Exception as e:
            logger.error(f"Failed to sync deployment state: {e}")
    
    def _get_last_audit_time(self) -> str:
        """Get timestamp of last log audit"""
        audit_file = Path(self.deployment_agent.log_path) / "log_audit.json"
        
        if audit_file.exists():
            try:
                with open(audit_file, 'r') as f:
                    audit_data = json.load(f)
                return audit_data.get("timestamp", "unknown")
            except:
                return "unknown"
        return "never"
    
    def _get_last_rollback_simulation_time(self) -> str:
        """Get timestamp of last rollback simulation"""
        simulation_file = Path(self.deployment_agent.log_path) / "rollback_simulation.json"
        
        if simulation_file.exists():
            try:
                with open(simulation_file, 'r') as f:
                    simulation_data = json.load(f)
                return simulation_data.get("timestamp", "unknown")
            except:
                return "unknown"
        return "never"
    
    async def handle_deployment_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Handle deployment request with full integration"""
        try:
            # Notify start of deployment
            await self.notify_workflow_agent("deployment_started", request)
            await self.notify_orchestrator("deployment_started", request)
            
            # Execute deployment
            results = await self.deployment_agent.deploy_all(request)
            
            # Process results
            deployment_summary = {
                "total_deployments": len(results),
                "successful": len([r for r in results if r.status == "success"]),
                "failed": len([r for r in results if r.status == "failed"]),
                "urls": [r.url for r in results if r.url],
                "deployment_ids": [r.deployment_id for r in results]
            }
            
            # Notify completion
            await self.notify_workflow_agent("deployment_completed", deployment_summary)
            await self.notify_orchestrator("deployment_completed", deployment_summary)
            await self.update_notion_deployment_status(deployment_summary)
            
            return deployment_summary
            
        except Exception as e:
            # Notify failure
            failure_data = {"error": str(e), "request": request}
            await self.notify_workflow_agent("deployment_failed", failure_data)
            await self.notify_orchestrator("deployment_failed", failure_data)
            
            raise
    
    async def handle_rollback_request(self, rollback_request: Dict[str, Any]) -> Dict[str, Any]:
        """Handle rollback request with full integration"""
        try:
            deployment_id = rollback_request.get("deployment_id")
            
            # Notify start of rollback
            await self.notify_workflow_agent("rollback_started", rollback_request)
            await self.notify_orchestrator("rollback_started", rollback_request)
            
            # Find deployment log
            log_file = Path(self.deployment_agent.log_path) / f"deployment_{deployment_id}.json"
            
            if not log_file.exists():
                raise ValueError(f"Deployment {deployment_id} not found")
            
            with open(log_file, 'r') as f:
                deployment_data = json.load(f)
            
            rollback_plan = deployment_data.get('rollback_plan', {})
            
            if not rollback_plan:
                raise ValueError(f"No rollback plan for {deployment_id}")
            
            # Execute rollback
            await self.deployment_agent._execute_rollback(rollback_plan)
            
            rollback_summary = {
                "deployment_id": deployment_id,
                "rollback_type": rollback_plan.get("type", "unknown"),
                "status": "completed"
            }
            
            # Notify completion
            await self.notify_workflow_agent("rollback_completed", rollback_summary)
            await self.notify_orchestrator("rollback_completed", rollback_summary)
            await self.update_notion_deployment_status(rollback_summary)
            
            return rollback_summary
            
        except Exception as e:
            # Notify failure
            failure_data = {"error": str(e), "request": rollback_request}
            await self.notify_workflow_agent("rollback_failed", failure_data)
            await self.notify_orchestrator("rollback_failed", failure_data)
            
            raise
    
    async def run_integration_monitor(self):
        """Run integration monitor to sync state periodically"""
        logger.info("Starting deployment integration monitor")
        
        while True:
            try:
                # Sync state every 30 minutes
                await self.sync_deployment_state()
                await asyncio.sleep(1800)  # 30 minutes
                
            except Exception as e:
                logger.error(f"Integration monitor error: {e}")
                await asyncio.sleep(300)  # 5 minutes on error

async def main():
    """Main integration function"""
    integration = DeploymentIntegration()
    
    try:
        await integration.run_integration_monitor()
    except KeyboardInterrupt:
        logger.info("Integration monitor stopped by user")

if __name__ == "__main__":
    asyncio.run(main())
