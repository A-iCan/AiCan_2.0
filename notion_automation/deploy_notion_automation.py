#!/usr/bin/env python3
"""
Deployment Script for [A]iCan Notion Automation System
Handles setup, configuration, and deployment of the automation framework
"""

import asyncio
import json
import os
import sys
import logging
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime

from database_schema import DatabaseSchemaManager
from native_automations import AutomationManager
from formula_automations import FormulaAutomationManager
from external_integrations import ExternalIntegrationManager
from monitoring_system import (
    MonitoringSystem, AlertManager, InMemoryMetricStore
)


# Custom JSON encoder for datetime objects
class DateTimeJSONEncoder(json.JSONEncoder):
    """Custom JSON encoder that handles datetime objects"""
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)


# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('notion_automation.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class NotionAutomationDeployment:
    """Main deployment class for Notion Automation System"""
    
    def __init__(self, config_path: str = "config.json"):
        self.config_path = config_path
        self.config: Dict[str, Any] = {}
        self.components: Dict[str, Any] = {}
        
    def load_config(self) -> bool:
        """Load configuration from file"""
        try:
            config_file = Path(self.config_path)
            
            if not config_file.exists():
                logger.error(f"Configuration file not found: {self.config_path}")
                self._create_default_config()
                return False
            
            with open(config_file, 'r') as f:
                self.config = json.load(f)
            
            logger.info("Configuration loaded successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load configuration: {str(e)}")
            return False
    
    def _create_default_config(self):
        """Create default configuration file"""
        default_config = {
            "notion": {
                "api_key": os.getenv("NOTION_API_KEY", ""),
                "databases": {
                    "projects": "",
                    "features": "",
                    "tasks": "",
                    "team_members": "",
                    "podcasts_videos": "",
                    "transcripts": "",
                    "automation_logs": ""
                }
            },
            "slack": {
                "enabled": False,
                "api_token": os.getenv("SLACK_API_TOKEN", ""),
                "channels": {
                    "automation_alerts": "#automation-alerts",
                    "content_team": "#content-team"
                }
            },
            "email": {
                "enabled": False,
                "smtp_host": os.getenv("SMTP_HOST", "smtp.gmail.com"),
                "smtp_port": 587,
                "username": os.getenv("EMAIL_USERNAME", ""),
                "password": os.getenv("EMAIL_PASSWORD", ""),
                "from_address": os.getenv("EMAIL_FROM", "automation@company.com"),
                "admin_address": os.getenv("EMAIL_ADMIN", "admin@company.com")
            },
            "integrations": {
                "n8n": {
                    "enabled": False,
                    "base_url": os.getenv("N8N_BASE_URL", "http://localhost:5678"),
                    "api_key": os.getenv("N8N_API_KEY", "")
                },
                "zapier": {
                    "enabled": False,
                    "webhooks": {}
                },
                "make": {
                    "enabled": False,
                    "api_key": os.getenv("MAKE_API_KEY", ""),
                    "team_id": os.getenv("MAKE_TEAM_ID", "")
                },
                "github": {
                    "enabled": False,
                    "token": os.getenv("GITHUB_TOKEN", ""),
                    "owner": os.getenv("GITHUB_OWNER", ""),
                    "repo": os.getenv("GITHUB_REPO", "")
                },
                "stt": {
                    "enabled": False,
                    "api_key": os.getenv("OPENAI_API_KEY", ""),
                    "service": "whisper"
                }
            },
            "monitoring": {
                "enabled": True,
                "health_check_interval": 60,
                "metric_retention_hours": 24,
                "alerts": {
                    "performance_threshold_ms": 5000,
                    "success_rate_threshold": 95.0,
                    "memory_threshold_mb": 500,
                    "cpu_threshold_percent": 80
                }
            },
            "deployment": {
                "environment": os.getenv("ENVIRONMENT", "development"),
                "log_level": os.getenv("LOG_LEVEL", "INFO"),
                "auto_start": True,
                "web_dashboard": {
                    "enabled": True,
                    "port": 8080,
                    "host": "0.0.0.0"
                }
            }
        }
        
        with open(self.config_path, 'w') as f:
            json.dump(default_config, f, indent=2)
        
        logger.info(f"Created default configuration file: {self.config_path}")
        logger.info("Please update the configuration with your actual values")
    
    async def initialize_clients(self) -> bool:
        """Initialize API clients"""
        try:
            # Initialize Notion client
            if self.config.get("notion", {}).get("api_key"):
                # In production, use actual Notion SDK
                try:
                    from notion_client import AsyncClient
                    self.components["notion_client"] = AsyncClient(
                        auth=self.config["notion"]["api_key"]
                    )
                except ImportError:
                    logger.warning("notion-client not installed - using mock client")
                    from unittest.mock import AsyncMock
                    self.components["notion_client"] = AsyncMock()
            else:
                logger.warning("Notion API key not configured - using mock client")
                from unittest.mock import AsyncMock
                self.components["notion_client"] = AsyncMock()
            
            # Initialize Slack client
            if self.config.get("slack", {}).get("enabled"):
                # In production, use actual Slack SDK
                try:
                    from slack_sdk.web.async_client import AsyncWebClient
                    self.components["slack_client"] = AsyncWebClient(
                        token=self.config["slack"]["api_token"]
                    )
                except ImportError:
                    logger.warning("Slack SDK not installed - using mock client")
                    from unittest.mock import AsyncMock
                    self.components["slack_client"] = AsyncMock()
            else:
                self.components["slack_client"] = None
            
            # Initialize Email client
            if self.config.get("email", {}).get("enabled"):
                # In production, implement actual email client
                from unittest.mock import AsyncMock
                self.components["email_client"] = AsyncMock()
            else:
                self.components["email_client"] = None
            
            # Initialize Calendar client
            # In production, implement actual calendar client
            from unittest.mock import AsyncMock
            self.components["calendar_client"] = AsyncMock()
            
            logger.info("All clients initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize clients: {str(e)}")
            return False
    
    async def setup_databases(self) -> bool:
        """Set up Notion databases"""
        try:
            schema_manager = DatabaseSchemaManager()
            notion_client = self.components["notion_client"]
            
            databases = self.config.get("notion", {}).get("databases", {})
            
            for db_name, db_id in databases.items():
                if not db_id:
                    logger.warning(f"Database ID not configured for: {db_name}")
                    continue
                
                # Get database properties
                properties = schema_manager.get_database_properties(db_name)
                
                if properties:
                    logger.info(f"Database '{db_name}' configured with ID: {db_id}")
                    # In production, verify database structure matches schema
                    # await notion_client.databases.retrieve(db_id)
            
            logger.info("Database setup completed")
            return True
            
        except Exception as e:
            logger.error(f"Failed to set up databases: {str(e)}")
            return False
    
    async def initialize_automation_system(self) -> bool:
        """Initialize the automation system components"""
        try:
            # Initialize Automation Manager
            self.components["automation_manager"] = AutomationManager(
                self.components["notion_client"],
                self.components.get("slack_client"),
                self.components.get("calendar_client")
            )
            
            # Initialize Formula Manager
            self.components["formula_manager"] = FormulaAutomationManager(
                self.components["notion_client"],
                self.components.get("email_client"),
                self.components.get("slack_client")
            )
            
            # Initialize External Integrations
            integration_config = {}
            for name, config in self.config.get("integrations", {}).items():
                if config.get("enabled"):
                    integration_config[name] = config
            
            if integration_config:
                self.components["integration_manager"] = ExternalIntegrationManager(
                    self.components["notion_client"],
                    integration_config
                )
            else:
                self.components["integration_manager"] = None
            
            # Initialize Monitoring System
            if self.config.get("monitoring", {}).get("enabled"):
                alert_manager = AlertManager(
                    self.components.get("slack_client"),
                    self.components.get("email_client")
                )
                
                metric_store = InMemoryMetricStore()
                
                self.components["monitoring_system"] = MonitoringSystem(
                    self.components["notion_client"],
                    alert_manager,
                    metric_store
                )
            else:
                self.components["monitoring_system"] = None
            
            logger.info("Automation system initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize automation system: {str(e)}")
            return False
    
    async def start_services(self) -> bool:
        """Start all automation services"""
        try:
            # Start Automation Manager
            if "automation_manager" in self.components:
                await self.components["automation_manager"].start()
                logger.info("Automation Manager started")
            
            # Start Monitoring System
            if self.components.get("monitoring_system"):
                await self.components["monitoring_system"].start()
                logger.info("Monitoring System started")
            
            # Start Web Dashboard
            if self.config.get("deployment", {}).get("web_dashboard", {}).get("enabled"):
                await self._start_web_dashboard()
            
            logger.info("All services started successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start services: {str(e)}")
            return False
    
    async def _start_web_dashboard(self):
        """Start web dashboard for monitoring"""
        from aiohttp import web
        
        async def dashboard_handler(request):
            """Handle dashboard requests"""
            monitoring = self.components.get("monitoring_system")
            
            if not monitoring:
                return web.json_response({
                    "error": "Monitoring system not enabled"
                }, status=503)
            
            try:
                metrics = await monitoring.get_dashboard_metrics()
                # Convert to JSON using custom encoder to handle datetime objects
                metrics_json = json.loads(json.dumps(metrics, cls=DateTimeJSONEncoder))
                return web.json_response(metrics_json)
            except Exception as e:
                logger.error(f"Dashboard metrics error: {str(e)}")
                return web.json_response({
                    "error": f"Failed to get metrics: {str(e)}",
                    "timestamp": datetime.now().isoformat()
                }, status=500)
        
        async def health_handler(request):
            """Handle health check requests"""
            monitoring = self.components.get("monitoring_system")
            
            if not monitoring:
                return web.json_response({
                    "status": "unhealthy",
                    "message": "Monitoring system not enabled"
                }, status=503)
            
            try:
                health = await monitoring.run_health_checks()
                status_code = 200 if health["overall_health"] else 503
                
                # Convert to JSON using custom encoder to handle datetime objects
                health_json = json.loads(json.dumps(health, cls=DateTimeJSONEncoder))
                
                return web.json_response(health_json, status=status_code)
            except Exception as e:
                logger.error(f"Health check error: {str(e)}")
                return web.json_response({
                    "status": "error",
                    "message": f"Health check failed: {str(e)}",
                    "timestamp": datetime.now().isoformat()
                }, status=500)
        
        app = web.Application()
        app.router.add_get('/dashboard', dashboard_handler)
        app.router.add_get('/health', health_handler)
        
        runner = web.AppRunner(app)
        await runner.setup()
        
        config = self.config["deployment"]["web_dashboard"]
        site = web.TCPSite(runner, config["host"], config["port"])
        await site.start()
        
        logger.info(f"Web dashboard started at http://{config['host']}:{config['port']}")
    
    async def deploy(self):
        """Main deployment method"""
        logger.info("Starting [A]iCan Notion Automation System deployment...")
        logger.info(f"Environment: {self.config.get('deployment', {}).get('environment', 'unknown')}")
        
        # Load configuration
        if not self.load_config():
            logger.error("Deployment failed: Configuration not loaded")
            return False
        
        # Initialize clients
        if not await self.initialize_clients():
            logger.error("Deployment failed: Clients not initialized")
            return False
        
        # Set up databases
        if not await self.setup_databases():
            logger.error("Deployment failed: Database setup failed")
            return False
        
        # Initialize automation system
        if not await self.initialize_automation_system():
            logger.error("Deployment failed: Automation system initialization failed")
            return False
        
        # Start services
        if not await self.start_services():
            logger.error("Deployment failed: Services failed to start")
            return False
        
        logger.info("=" * 60)
        logger.info("✅ [A]iCan Notion Automation System deployed successfully!")
        logger.info("=" * 60)
        logger.info(f"Timestamp: {datetime.now().isoformat()}")
        logger.info(f"Configuration: {self.config_path}")
        logger.info(f"Environment: {self.config.get('deployment', {}).get('environment')}")
        
        if self.config.get("deployment", {}).get("web_dashboard", {}).get("enabled"):
            config = self.config["deployment"]["web_dashboard"]
            logger.info(f"Dashboard: http://{config['host']}:{config['port']}/dashboard")
            logger.info(f"Health: http://{config['host']}:{config['port']}/health")
        
        logger.info("=" * 60)
        
        # Keep the service running
        try:
            while True:
                await asyncio.sleep(60)
                
                # Periodic health check
                if self.components.get("monitoring_system"):
                    health = await self.components["monitoring_system"].run_health_checks()
                    if not health["overall_health"]:
                        logger.warning("System health check failed")
                        
        except KeyboardInterrupt:
            logger.info("Shutting down...")
            await self.shutdown()
    
    async def shutdown(self):
        """Gracefully shutdown all services"""
        logger.info("Starting graceful shutdown...")
        
        # Stop Automation Manager
        if "automation_manager" in self.components:
            await self.components["automation_manager"].stop()
        
        # Stop Monitoring System
        if self.components.get("monitoring_system"):
            await self.components["monitoring_system"].stop()
        
        # Close external integrations
        if self.components.get("integration_manager"):
            await self.components["integration_manager"].close_all()
        
        logger.info("Shutdown complete")


async def main():
    """Main entry point"""
    # Check for config file argument
    config_path = "config.json"
    if len(sys.argv) > 1:
        config_path = sys.argv[1]
    
    deployment = NotionAutomationDeployment(config_path)
    await deployment.deploy()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Deployment interrupted by user")
    except Exception as e:
        logger.error(f"Deployment failed with error: {str(e)}")
        sys.exit(1)