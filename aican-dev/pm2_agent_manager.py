#!/usr/bin/env python3
"""
PM2 Agent Management System for AiCan Platform
Implements comprehensive PM2-based agent orchestration with SRE dashboard integration
"""

import asyncio
import json
import logging
import os
import subprocess
from datetime import datetime
from typing import Any, Dict, List, Optional

import aiohttp
from aiohttp import web

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("pm2_agent_manager")


class PM2AgentManager:
    def __init__(self):
        self.name = "pm2_agent_manager"
        self.port = 8200
        self.pm2_path = "/Users/nguythe/.nvm/versions/node/v24.4.1/bin/pm2"

        # Agent configurations for PM2 ecosystem
        self.platform_agents = {
            "code-quality-researcher": {
                "script": "/Users/nguythe/AiCan_2.0/aican-dev/platform/agents/code_quality_researcher.py",
                "port": 8101,
                "instances": 1,
                "restart_delay": 5000,
                "max_restarts": 10,
            },
            "workflow-manager": {
                "script": "/Users/nguythe/AiCan_2.0/aican-dev/platform/agents/workflow_manager.py",
                "port": 8102,
                "instances": 1,
                "restart_delay": 5000,
                "max_restarts": 10,
            },
            "general-purpose": {
                "script": "/Users/nguythe/AiCan_2.0/aican-dev/platform/agents/general_purpose.py",
                "port": 8104,
                "instances": 1,
                "restart_delay": 5000,
                "max_restarts": 10,
            },
            "email-triage-assessor": {
                "script": "/Users/nguythe/AiCan_2.0/aican-dev/platform/agents/email_triage_assessor.py",
                "port": 8105,
                "instances": 1,
                "restart_delay": 5000,
                "max_restarts": 10,
            },
            "notion-integration": {
                "script": "/Users/nguythe/AiCan_2.0/aican-dev/platform/agents/notion_integration.py",
                "port": 8106,
                "instances": 1,
                "restart_delay": 5000,
                "max_restarts": 10,
            },
        }

        # AiCanFly project agents
        self.aican_fly_agents = {
            "sre-unified-dashboard": {
                "script": "/Users/nguythe/AiCan_2.0/aican-dev/sre_unified_dashboard.py",
                "port": 8000,
                "instances": 1,
                "restart_delay": 5000,
                "max_restarts": 10,
            },
            "pm2-agent-manager": {
                "script": "/Users/nguythe/AiCan_2.0/aican-dev/pm2_agent_manager.py",
                "port": 8200,
                "instances": 1,
                "restart_delay": 5000,
                "max_restarts": 10,
            },
        }

    async def generate_pm2_ecosystem(self):
        """Generate PM2 ecosystem configuration file"""
        ecosystem_config = {"apps": []}

        # Add platform agents
        for name, config in self.platform_agents.items():
            app_config = {
                "name": name,
                "script": config["script"],
                "interpreter": "/Users/nguythe/.pyenv/versions/3.11.8/bin/python3",
                "instances": config["instances"],
                "exec_mode": "fork",
                "restart_delay": config["restart_delay"],
                "max_restarts": config["max_restarts"],
                "watch": False,
                "merge_logs": True,
                "log_file": f"/Users/nguythe/aican_logs/{name}.log",
                "error_file": f"/Users/nguythe/aican_logs/{name}_error.log",
                "out_file": f"/Users/nguythe/aican_logs/{name}_out.log",
                "env": {
                    "NODE_ENV": "production",
                    "AGENT_PORT": str(config["port"]),
                    "PYTHONPATH": "/Users/nguythe/AiCan_2.0/aican-dev",
                    "NOTION_API_KEY": os.getenv("NOTION_API_KEY", ""),
                    "NOTION_PARENT_PAGE_ID": os.getenv("NOTION_PARENT_PAGE_ID", ""),
                },
            }
            ecosystem_config["apps"].append(app_config)

        # Add AiCanFly agents
        for name, config in self.aican_fly_agents.items():
            app_config = {
                "name": f"fly-{name}",
                "script": config["script"],
                "interpreter": "/Users/nguythe/.pyenv/versions/3.11.8/bin/python3",
                "instances": config["instances"],
                "exec_mode": "fork",
                "restart_delay": config["restart_delay"],
                "max_restarts": config["max_restarts"],
                "watch": False,
                "merge_logs": True,
                "log_file": f"/Users/nguythe/aican_logs/fly-{name}.log",
                "error_file": f"/Users/nguythe/aican_logs/fly-{name}_error.log",
                "out_file": f"/Users/nguythe/aican_logs/fly-{name}_out.log",
                "env": {
                    "NODE_ENV": "production",
                    "AGENT_PORT": str(config["port"]),
                    "PYTHONPATH": "/Users/nguythe/AiCan_2.0/aican-dev",
                },
            }
            ecosystem_config["apps"].append(app_config)

        # Write ecosystem config
        ecosystem_file = "/Users/nguythe/AiCan_2.0/aican-dev/ecosystem.config.json"
        with open(ecosystem_file, "w") as f:
            json.dump(ecosystem_config, f, indent=2)

        logger.info(f"PM2 ecosystem configuration generated: {ecosystem_file}")
        return ecosystem_file

    async def setup_pm2_environment(self):
        """Setup PM2 environment and logging directories"""
        # Create log directories
        log_dir = "/Users/nguythe/aican_logs"
        subprocess.run(f"mkdir -p {log_dir}", shell=True)

        # Set PM2 home
        os.environ["PM2_HOME"] = "/Users/nguythe/.pm2"

        # Initialize PM2 if needed
        try:
            subprocess.run(
                f"{self.pm2_path} ping",
                shell=True,
                check=True,
                capture_output=True,
                text=True,
            )
        except subprocess.CalledProcessError:
            subprocess.run(f"{self.pm2_path} startup", shell=True)
            logger.info("PM2 daemon initialized")

    async def deploy_agents_to_pm2(self):
        """Deploy all agents to PM2 using ecosystem configuration"""
        try:
            # Generate ecosystem configuration
            ecosystem_file = await self.generate_pm2_ecosystem()

            # Stop any existing PM2 processes
            subprocess.run(
                f"{self.pm2_path} delete all", shell=True, capture_output=True
            )

            # Start agents with ecosystem configuration
            result = subprocess.run(
                f"{self.pm2_path} start {ecosystem_file}",
                shell=True,
                capture_output=True,
                text=True,
            )

            if result.returncode == 0:
                logger.info("✅ All agents successfully deployed to PM2")

                # Save PM2 configuration for auto-restart
                subprocess.run(f"{self.pm2_path} save", shell=True)

                return await self.get_pm2_status()
            else:
                logger.error(f"PM2 deployment failed: {result.stderr}")
                return {"error": result.stderr}

        except Exception as e:
            logger.error(f"PM2 deployment error: {e}")
            return {"error": str(e)}

    async def get_pm2_status(self):
        """Get comprehensive PM2 status for all agents"""
        try:
            result = subprocess.run(
                f"{self.pm2_path} jlist", shell=True, capture_output=True, text=True
            )

            if result.returncode == 0:
                pm2_data = json.loads(result.stdout)

                status_summary = {
                    "total_agents": len(pm2_data),
                    "running": 0,
                    "stopped": 0,
                    "errored": 0,
                    "agents": [],
                }

                for app in pm2_data:
                    agent_info = {
                        "name": app["name"],
                        "pid": app["pid"],
                        "status": app["pm2_env"]["status"],
                        "cpu": app["monit"]["cpu"],
                        "memory": app["monit"]["memory"],
                        "uptime": app["pm2_env"]["pm_uptime"],
                        "restarts": app["pm2_env"]["restart_time"],
                        "port": app["pm2_env"]["env"].get("AGENT_PORT", "unknown"),
                    }

                    status_summary["agents"].append(agent_info)

                    if app["pm2_env"]["status"] == "online":
                        status_summary["running"] += 1
                    elif app["pm2_env"]["status"] == "stopped":
                        status_summary["stopped"] += 1
                    else:
                        status_summary["errored"] += 1

                return status_summary
            else:
                return {"error": "Failed to get PM2 status"}

        except Exception as e:
            logger.error(f"PM2 status error: {e}")
            return {"error": str(e)}

    async def restart_agent(self, agent_name: str):
        """Restart specific agent"""
        try:
            result = subprocess.run(
                f"{self.pm2_path} restart {agent_name}",
                shell=True,
                capture_output=True,
                text=True,
            )

            if result.returncode == 0:
                return {"success": f"Agent {agent_name} restarted successfully"}
            else:
                return {"error": f"Failed to restart {agent_name}: {result.stderr}"}

        except Exception as e:
            return {"error": str(e)}

    async def stop_agent(self, agent_name: str):
        """Stop specific agent"""
        try:
            result = subprocess.run(
                f"{self.pm2_path} stop {agent_name}",
                shell=True,
                capture_output=True,
                text=True,
            )

            if result.returncode == 0:
                return {"success": f"Agent {agent_name} stopped successfully"}
            else:
                return {"error": f"Failed to stop {agent_name}: {result.stderr}"}

        except Exception as e:
            return {"error": str(e)}

    async def get_agent_logs(self, agent_name: str, lines: int = 100):
        """Get logs for specific agent"""
        try:
            result = subprocess.run(
                f"{self.pm2_path} logs {agent_name} --lines {lines} --nostream",
                shell=True,
                capture_output=True,
                text=True,
            )

            if result.returncode == 0:
                return {"logs": result.stdout}
            else:
                return {"error": f"Failed to get logs for {agent_name}"}

        except Exception as e:
            return {"error": str(e)}

    # HTTP API endpoints
    async def health_check(self, request):
        """Health check endpoint"""
        pm2_status = await self.get_pm2_status()
        return web.json_response(
            {
                "service": "pm2_agent_manager",
                "status": "healthy",
                "timestamp": datetime.now().isoformat(),
                "pm2_status": pm2_status,
            }
        )

    async def api_pm2_status(self, request):
        """API endpoint for PM2 status"""
        status = await self.get_pm2_status()
        return web.json_response(status)

    async def api_pm2_deploy(self, request):
        """API endpoint to deploy agents to PM2"""
        result = await self.deploy_agents_to_pm2()
        return web.json_response(result)

    async def api_pm2_restart(self, request):
        """API endpoint to restart agent"""
        data = await request.json()
        agent_name = data.get("agent_name")

        if not agent_name:
            return web.json_response({"error": "agent_name required"}, status=400)

        result = await self.restart_agent(agent_name)
        return web.json_response(result)

    async def api_pm2_stop(self, request):
        """API endpoint to stop agent"""
        data = await request.json()
        agent_name = data.get("agent_name")

        if not agent_name:
            return web.json_response({"error": "agent_name required"}, status=400)

        result = await self.stop_agent(agent_name)
        return web.json_response(result)

    async def api_pm2_logs(self, request):
        """API endpoint to get agent logs"""
        agent_name = request.query.get("agent", "all")
        lines = int(request.query.get("lines", 100))

        result = await self.get_agent_logs(agent_name, lines)
        return web.json_response(result)

    async def start_server(self):
        """Start PM2 Agent Manager HTTP server"""
        # Setup PM2 environment
        await self.setup_pm2_environment()

        app = web.Application()

        # Health check
        app.router.add_get("/health", self.health_check)

        # PM2 API endpoints
        app.router.add_get("/api/pm2/status", self.api_pm2_status)
        app.router.add_post("/api/pm2/deploy", self.api_pm2_deploy)
        app.router.add_post("/api/pm2/restart", self.api_pm2_restart)
        app.router.add_post("/api/pm2/stop", self.api_pm2_stop)
        app.router.add_get("/api/pm2/logs", self.api_pm2_logs)

        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, "localhost", self.port)

        logger.info(f"PM2 Agent Manager starting on port {self.port}")
        logger.info("Available endpoints:")
        logger.info("  GET  /health - Health check")
        logger.info("  GET  /api/pm2/status - PM2 status")
        logger.info("  POST /api/pm2/deploy - Deploy agents to PM2")
        logger.info("  POST /api/pm2/restart - Restart specific agent")
        logger.info("  POST /api/pm2/stop - Stop specific agent")
        logger.info("  GET  /api/pm2/logs - Get agent logs")

        await site.start()

        # Keep running
        while True:
            await asyncio.sleep(60)


if __name__ == "__main__":
    manager = PM2AgentManager()
    asyncio.run(manager.start_server())
