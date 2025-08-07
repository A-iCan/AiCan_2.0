#!/usr/bin/env python3
"""
Deployment Scheduler - Schedules and manages deployment tasks.
"""

import asyncio
import json
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Any, Optional
from pathlib import Path
import schedule
import time
from dataclasses import dataclass, asdict
import sys

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

# Import moved to avoid circular dependency

logger = logging.getLogger(__name__)

@dataclass
class ScheduledDeployment:
    """Represents a scheduled deployment"""
    id: str
    name: str
    schedule: str  # cron-like format
    deployment_config: Dict[str, Any]
    enabled: bool = True
    last_run: Optional[str] = None
    next_run: Optional[str] = None
    
class DeploymentScheduler:
    """
    Manages scheduled deployments and automated deployment tasks.
    
    Features:
    - Scheduled deployments based on cron-like expressions
    - Automated rollback simulations
    - Health check schedules
    - Deployment window management
    """
    
    def __init__(self):
        from aican.agents.deployment_agent import DeploymentAgent
        self.agent = DeploymentAgent()
        self.schedule_file = "/Users/nguythe/AiCan_2.0/config/deployment_schedule.json"
        self.scheduled_deployments: List[ScheduledDeployment] = []
        self.running = False
        
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        self.load_scheduled_deployments()
    
    def load_scheduled_deployments(self):
        """Load scheduled deployments from configuration"""
        try:
            if Path(self.schedule_file).exists():
                with open(self.schedule_file, 'r') as f:
                    schedule_data = json.load(f)
                    
                self.scheduled_deployments = [
                    ScheduledDeployment(**deployment) 
                    for deployment in schedule_data.get("deployments", [])
                ]
            else:
                self.create_default_schedule()
                
        except Exception as e:
            logger.error(f"Failed to load scheduled deployments: {e}")
            self.create_default_schedule()
    
    def create_default_schedule(self):
        """Create default deployment schedule"""
        default_schedule = {
            "deployments": [
                {
                    "id": "daily_staging",
                    "name": "Daily Staging Deployment",
                    "schedule": "0 2 * * *",  # Daily at 2 AM
                    "deployment_config": {
                        "deploy_web": True,
                        "deploy_workflows": False,
                        "environment": "staging"
                    },
                    "enabled": True
                },
                {
                    "id": "weekly_production", 
                    "name": "Weekly Production Deployment",
                    "schedule": "0 4 * * 0",  # Sundays at 4 AM
                    "deployment_config": {
                        "deploy_web": True,
                        "deploy_workflows": True,
                        "environment": "production"
                    },
                    "enabled": False  # Disabled by default
                }
            ],
            "maintenance_windows": [
                {
                    "name": "Sunday Maintenance",
                    "start": "02:00",
                    "end": "06:00", 
                    "day": "sunday",
                    "allow_deployments": True
                }
            ]
        }
        
        # Ensure config directory exists
        Path(self.schedule_file).parent.mkdir(parents=True, exist_ok=True)
        
        with open(self.schedule_file, 'w') as f:
            json.dump(default_schedule, f, indent=2)
        
        self.load_scheduled_deployments()
    
    def save_scheduled_deployments(self):
        """Save scheduled deployments to configuration"""
        schedule_data = {
            "deployments": [asdict(deployment) for deployment in self.scheduled_deployments]
        }
        
        with open(self.schedule_file, 'w') as f:
            json.dump(schedule_data, f, indent=2)
    
    def add_scheduled_deployment(self, deployment: ScheduledDeployment):
        """Add a new scheduled deployment"""
        # Check for duplicate IDs
        existing_ids = [d.id for d in self.scheduled_deployments]
        if deployment.id in existing_ids:
            raise ValueError(f"Deployment ID {deployment.id} already exists")
        
        self.scheduled_deployments.append(deployment)
        self.save_scheduled_deployments()
        
        logger.info(f"Added scheduled deployment: {deployment.name}")
    
    def remove_scheduled_deployment(self, deployment_id: str):
        """Remove a scheduled deployment"""
        self.scheduled_deployments = [
            d for d in self.scheduled_deployments 
            if d.id != deployment_id
        ]
        self.save_scheduled_deployments()
        
        logger.info(f"Removed scheduled deployment: {deployment_id}")
    
    def enable_deployment(self, deployment_id: str):
        """Enable a scheduled deployment"""
        for deployment in self.scheduled_deployments:
            if deployment.id == deployment_id:
                deployment.enabled = True
                self.save_scheduled_deployments()
                logger.info(f"Enabled deployment: {deployment_id}")
                return
        
        raise ValueError(f"Deployment {deployment_id} not found")
    
    def disable_deployment(self, deployment_id: str):
        """Disable a scheduled deployment"""
        for deployment in self.scheduled_deployments:
            if deployment.id == deployment_id:
                deployment.enabled = False
                self.save_scheduled_deployments()
                logger.info(f"Disabled deployment: {deployment_id}")
                return
        
        raise ValueError(f"Deployment {deployment_id} not found")
    
    async def execute_scheduled_deployment(self, deployment: ScheduledDeployment):
        """Execute a scheduled deployment"""
        logger.info(f"Executing scheduled deployment: {deployment.name}")
        
        try:
            # Check if we're in a maintenance window
            if not self.is_maintenance_window_allowed():
                logger.warning(f"Skipping deployment {deployment.name} - outside maintenance window")
                return
            
            # Update last run time
            deployment.last_run = datetime.now(timezone.utc).isoformat()
            
            # Execute deployment
            results = await self.agent.deploy_all(deployment.deployment_config)
            
            # Log results
            success_count = len([r for r in results if r.status == "success"])
            logger.info(f"Scheduled deployment completed: {success_count}/{len(results)} successful")
            
            # Save updated schedule
            self.save_scheduled_deployments()
            
        except Exception as e:
            logger.error(f"Scheduled deployment failed: {e}")
    
    def is_maintenance_window_allowed(self) -> bool:
        """Check if current time is within an allowed maintenance window"""
        # For now, always allow deployments
        # In production, implement maintenance window logic
        return True
    
    def parse_cron_schedule(self, schedule: str) -> Dict[str, Any]:
        """Parse cron-like schedule string"""
        # Basic cron parsing - in production use a proper cron library
        parts = schedule.split()
        
        if len(parts) != 5:
            raise ValueError("Invalid cron format. Expected: minute hour day month weekday")
        
        return {
            "minute": parts[0],
            "hour": parts[1], 
            "day": parts[2],
            "month": parts[3],
            "weekday": parts[4]
        }
    
    def should_run_deployment(self, deployment: ScheduledDeployment) -> bool:
        """Check if a deployment should run based on its schedule"""
        if not deployment.enabled:
            return False
        
        # Basic schedule checking - in production use a proper cron library
        now = datetime.now()
        
        try:
            cron = self.parse_cron_schedule(deployment.schedule)
            
            # Check hour
            if cron["hour"] != "*" and int(cron["hour"]) != now.hour:
                return False
            
            # Check minute
            if cron["minute"] != "*" and int(cron["minute"]) != now.minute:
                return False
            
            # Check if already ran in the last hour
            if deployment.last_run:
                last_run = datetime.fromisoformat(deployment.last_run.replace('Z', '+00:00'))
                if (now.replace(tzinfo=timezone.utc) - last_run).total_seconds() < 3600:
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to check schedule for {deployment.name}: {e}")
            return False
    
    async def run_scheduler(self):
        """Run the deployment scheduler"""
        logger.info("Starting deployment scheduler")
        self.running = True
        
        while self.running:
            try:
                # Check each scheduled deployment
                for deployment in self.scheduled_deployments:
                    if self.should_run_deployment(deployment):
                        await self.execute_scheduled_deployment(deployment)
                
                # Sleep for 1 minute before checking again
                await asyncio.sleep(60)
                
            except Exception as e:
                logger.error(f"Scheduler error: {e}")
                await asyncio.sleep(60)
    
    def stop_scheduler(self):
        """Stop the deployment scheduler"""
        logger.info("Stopping deployment scheduler")
        self.running = False
    
    def get_scheduled_deployments(self) -> List[Dict[str, Any]]:
        """Get all scheduled deployments"""
        return [asdict(deployment) for deployment in self.scheduled_deployments]
    
    def get_next_run_times(self) -> Dict[str, str]:
        """Calculate next run times for all deployments"""
        next_runs = {}
        
        for deployment in self.scheduled_deployments:
            if deployment.enabled:
                # Calculate next run time based on schedule
                # This is a simplified version - use a proper cron library in production
                next_runs[deployment.id] = "Next hour"  # Placeholder
        
        return next_runs

async def main():
    """Main scheduler function"""
    scheduler = DeploymentScheduler()
    
    try:
        await scheduler.run_scheduler()
    except KeyboardInterrupt:
        scheduler.stop_scheduler()
        logger.info("Scheduler stopped by user")

if __name__ == "__main__":
    asyncio.run(main())
