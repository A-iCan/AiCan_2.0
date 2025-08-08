#!/usr/bin/env python3
"""
Deployment Monitor - Monitors deployment health and performs automated checks.
"""

import asyncio
import json
import logging
import schedule
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Dict, List, Any
import requests
import sys

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

# Import moved to avoid circular dependency

logger = logging.getLogger(__name__)

class DeploymentMonitor:
    """
    Monitors deployment health and performs automated maintenance tasks.
    
    Responsibilities:
    - Weekly log audits
    - Monthly rollback simulations
    - Health checks on deployed services
    - Automated alerts for deployment issues
    """
    
    def __init__(self):
        # Import here to avoid circular dependency
        from aican.agents.deployment_agent import DeploymentAgent
        self.agent = DeploymentAgent()
        self.monitor_log = "/Users/nguythe/AiCan_2.0/logs/deployment/monitor.log"
        
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(self.monitor_log),
                logging.StreamHandler()
            ]
        )
    
    async def health_check_vercel(self, config_name: str = "vercel_web") -> Dict[str, Any]:
        """Check health of Vercel deployments"""
        config = self.agent.configs.get(config_name)
        if not config:
            return {"status": "error", "message": "Config not found"}
            
        try:
            headers = {"Authorization": f"Bearer {config.api_key}"}
            
            # Get latest deployments
            url = f"https://api.vercel.com/v6/deployments?projectId={config.project_id}&limit=5"
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            
            deployments = response.json().get('deployments', [])
            
            if not deployments:
                return {"status": "warning", "message": "No deployments found"}
                
            latest = deployments[0]
            
            return {
                "status": "healthy" if latest.get('state') == 'READY' else "unhealthy",
                "deployment_id": latest.get('uid'),
                "state": latest.get('state'),
                "url": f"https://{latest.get('url', '')}",
                "created": latest.get('createdAt')
            }
            
        except Exception as e:
            return {"status": "error", "message": str(e)}
    
    async def health_check_n8n(self, config_name: str = "n8n_workflows") -> Dict[str, Any]:
        """Check health of n8n workflows"""
        config = self.agent.configs.get(config_name)
        if not config:
            return {"status": "error", "message": "Config not found"}
            
        try:
            # Basic health check - ping the webhook
            response = requests.get(config.endpoint, timeout=30)
            
            return {
                "status": "healthy" if response.status_code < 400 else "unhealthy",
                "status_code": response.status_code,
                "response_time": response.elapsed.total_seconds()
            }
            
        except Exception as e:
            return {"status": "error", "message": str(e)}
    
    async def perform_health_checks(self) -> Dict[str, Any]:
        """Perform health checks on all deployment targets"""
        logger.info("Starting health checks")
        
        results = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "checks": {}
        }
        
        # Check Vercel
        vercel_health = await self.health_check_vercel()
        results["checks"]["vercel"] = vercel_health
        
        # Check n8n
        n8n_health = await self.health_check_n8n()
        results["checks"]["n8n"] = n8n_health
        
        # Save results
        health_file = Path(self.agent.log_path) / "health_check.json"
        with open(health_file, 'w') as f:
            json.dump(results, f, indent=2)
            
        # Check for issues and alert
        issues = []
        for service, health in results["checks"].items():
            if health["status"] in ["unhealthy", "error"]:
                issues.append(f"{service}: {health.get('message', health['status'])}")
        
        if issues:
            await self.send_alert(f"Deployment health issues detected: {', '.join(issues)}")
            
        logger.info(f"Health checks completed: {len(issues)} issues found")
        return results
    
    async def send_alert(self, message: str):
        """Send alert about deployment issues"""
        alert_data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "type": "deployment_alert",
            "message": message,
            "severity": "high"
        }
        
        # Save alert to file for other systems to pick up
        alert_file = Path("/Users/nguythe/AiCan_2.0/logs/alerts/deployment_alert.json")
        alert_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(alert_file, 'w') as f:
            json.dump(alert_data, f, indent=2)
            
        logger.warning(f"ALERT: {message}")
    
    async def weekly_log_audit(self):
        """Perform weekly log audit"""
        logger.info("Starting weekly log audit")
        
        try:
            audit_results = await self.agent.audit_logs()
            
            # Check for concerning patterns
            total_deployments = audit_results.get("total_deployments", 0)
            failed_deployments = audit_results.get("failed_deployments", 0)
            
            if total_deployments > 0:
                failure_rate = failed_deployments / total_deployments
                
                if failure_rate > 0.1:  # More than 10% failure rate
                    await self.send_alert(f"High deployment failure rate: {failure_rate:.1%}")
            
            logger.info("Weekly log audit completed")
            
        except Exception as e:
            logger.error(f"Weekly audit failed: {e}")
            await self.send_alert(f"Weekly audit failed: {e}")
    
    async def monthly_rollback_simulation(self):
        """Perform monthly rollback simulation"""
        logger.info("Starting monthly rollback simulation")
        
        try:
            simulation_results = await self.agent.simulate_rollback()
            
            # Check for failed simulations
            failed_tests = [test for test in simulation_results["tests"] if test["status"] == "failed"]
            
            if failed_tests:
                failed_configs = [test["config"] for test in failed_tests]
                await self.send_alert(f"Rollback simulation failures: {', '.join(failed_configs)}")
            
            logger.info("Monthly rollback simulation completed")
            
        except Exception as e:
            logger.error(f"Rollback simulation failed: {e}")
            await self.send_alert(f"Rollback simulation failed: {e}")
    
    def setup_scheduled_tasks(self):
        """Setup scheduled monitoring tasks"""
        # Health checks every 15 minutes
        schedule.every(15).minutes.do(lambda: asyncio.run(self.perform_health_checks()))
        
        # Weekly log audit (Sundays at 2 AM)
        schedule.every().sunday.at("02:00").do(lambda: asyncio.run(self.weekly_log_audit()))
        
        # Monthly rollback simulation (1st of month at 3 AM)
        schedule.every().month.do(lambda: asyncio.run(self.monthly_rollback_simulation()))
        
        logger.info("Scheduled tasks configured")
    
    async def run_monitor(self):
        """Run the deployment monitor"""
        logger.info("Starting deployment monitor")
        
        self.setup_scheduled_tasks()
        
        # Run initial health check
        await self.perform_health_checks()
        
        # Keep running and execute scheduled tasks
        while True:
            schedule.run_pending()
            await asyncio.sleep(60)  # Check every minute

async def main():
    """Main monitor function"""
    monitor = DeploymentMonitor()
    
    try:
        await monitor.run_monitor()
    except KeyboardInterrupt:
        logger.info("Monitor stopped by user")
    except Exception as e:
        logger.error(f"Monitor failed: {e}")

if __name__ == "__main__":
    asyncio.run(main())
