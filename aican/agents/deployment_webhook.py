#!/usr/bin/env python3
"""
Deployment Webhook Server - Handles incoming deployment triggers and webhooks.
"""

import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import Dict, Any
from pathlib import Path
from aiohttp import web, ClientSession
import ssl
import sys

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

# Import moved to avoid circular dependency

logger = logging.getLogger(__name__)

class DeploymentWebhookServer:
    """
    Webhook server for handling deployment triggers.
    
    Endpoints:
    - POST /deploy - Trigger deployment
    - POST /rollback - Trigger rollback  
    - POST /health - Health check
    - POST /webhook/github - GitHub webhook
    - POST /webhook/n8n - n8n webhook
    """
    
    def __init__(self, port: int = 8080):
        self.port = port
        # Import here to avoid circular dependency
        from aican.agents.deployment_agent import DeploymentAgent
        self.agent = DeploymentAgent()
        self.app = web.Application()
        self.setup_routes()
        
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
    
    def setup_routes(self):
        """Setup webhook routes"""
        self.app.router.add_post('/deploy', self.handle_deploy)
        self.app.router.add_post('/rollback', self.handle_rollback)
        self.app.router.add_get('/health', self.handle_health)
        self.app.router.add_post('/webhook/github', self.handle_github_webhook)
        self.app.router.add_post('/webhook/n8n', self.handle_n8n_webhook)
        self.app.router.add_get('/', self.handle_root)
    
    async def handle_deploy(self, request: web.Request) -> web.Response:
        """Handle deployment request"""
        try:
            data = await request.json()
            
            # Validate request
            if not data.get('approved', False):
                return web.json_response(
                    {"error": "Deployment not approved"}, 
                    status=400
                )
            
            # Create deployment request
            deployment_request = {
                "deploy_web": data.get("deploy_web", True),
                "deploy_workflows": data.get("deploy_workflows", True),
                "project_path": data.get("project_path", "/Users/nguythe/AiCan_2.0"),
                "workflow_data": data.get("workflow_data", {})
            }
            
            # Execute deployment
            results = await self.agent.deploy_all(deployment_request)
            
            response_data = {
                "status": "success",
                "message": "Deployment completed",
                "deployments": len(results),
                "results": [
                    {
                        "deployment_id": r.deployment_id,
                        "status": r.status,
                        "url": r.url
                    } for r in results
                ]
            }
            
            return web.json_response(response_data)
            
        except Exception as e:
            logger.error(f"Deployment failed: {e}")
            return web.json_response(
                {"error": str(e)}, 
                status=500
            )
    
    async def handle_rollback(self, request: web.Request) -> web.Response:
        """Handle rollback request"""
        try:
            data = await request.json()
            deployment_id = data.get('deployment_id')
            
            if not deployment_id:
                return web.json_response(
                    {"error": "deployment_id required"}, 
                    status=400
                )
            
            # Find deployment log
            log_file = Path(self.agent.log_path) / f"deployment_{deployment_id}.json"
            
            if not log_file.exists():
                return web.json_response(
                    {"error": "Deployment not found"}, 
                    status=404
                )
            
            with open(log_file, 'r') as f:
                deployment_data = json.load(f)
            
            rollback_plan = deployment_data.get('rollback_plan', {})
            
            if not rollback_plan:
                return web.json_response(
                    {"error": "No rollback plan available"}, 
                    status=400
                )
            
            # Execute rollback
            await self.agent._execute_rollback(rollback_plan)
            
            return web.json_response({
                "status": "success",
                "message": f"Rollback completed for {deployment_id}"
            })
            
        except Exception as e:
            logger.error(f"Rollback failed: {e}")
            return web.json_response(
                {"error": str(e)}, 
                status=500
            )
    
    async def handle_health(self, request: web.Request) -> web.Response:
        """Handle health check"""
        return web.json_response({
            "status": "healthy",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "service": "deployment_webhook_server",
            "version": "1.0.0"
        })
    
    async def handle_github_webhook(self, request: web.Request) -> web.Response:
        """Handle GitHub webhook"""
        try:
            headers = request.headers
            event_type = headers.get('X-GitHub-Event', '')
            
            if event_type not in ['push', 'pull_request']:
                return web.json_response({"message": "Event ignored"})
            
            data = await request.json()
            
            # Check if this is a push to main branch
            if event_type == 'push':
                ref = data.get('ref', '')
                if ref == 'refs/heads/main':
                    # Trigger deployment for main branch pushes
                    deployment_request = {
                        "deploy_web": True,
                        "deploy_workflows": False,
                        "project_path": "/Users/nguythe/AiCan_2.0"
                    }
                    
                    # Check workflow agent approval first
                    if await self.agent.check_workflow_agent_approval():
                        results = await self.agent.deploy_all(deployment_request)
                        
                        return web.json_response({
                            "message": "Deployment triggered by GitHub push",
                            "deployments": len(results)
                        })
                    else:
                        return web.json_response({
                            "message": "Deployment skipped - no workflow approval"
                        })
            
            return web.json_response({"message": "Webhook processed"})
            
        except Exception as e:
            logger.error(f"GitHub webhook failed: {e}")
            return web.json_response(
                {"error": str(e)}, 
                status=500
            )
    
    async def handle_n8n_webhook(self, request: web.Request) -> web.Response:
        """Handle n8n webhook"""
        try:
            data = await request.json()
            
            # Check webhook type
            webhook_type = data.get('type', 'workflow_trigger')
            
            if webhook_type == 'deploy_request':
                # Handle deployment request from n8n
                deployment_request = {
                    "deploy_web": data.get("deploy_web", False),
                    "deploy_workflows": data.get("deploy_workflows", True),
                    "workflow_data": data.get("workflow_data", {})
                }
                
                results = await self.agent.deploy_all(deployment_request)
                
                return web.json_response({
                    "status": "success",
                    "deployments": len(results),
                    "results": [r.deployment_id for r in results]
                })
            
            return web.json_response({"message": "n8n webhook processed"})
            
        except Exception as e:
            logger.error(f"n8n webhook failed: {e}")
            return web.json_response(
                {"error": str(e)}, 
                status=500
            )
    
    async def handle_root(self, request: web.Request) -> web.Response:
        """Handle root endpoint"""
        return web.json_response({
            "service": "Deployment Webhook Server",
            "status": "running",
            "endpoints": [
                "POST /deploy",
                "POST /rollback", 
                "GET /health",
                "POST /webhook/github",
                "POST /webhook/n8n"
            ]
        })
    
    async def start_server(self):
        """Start the webhook server"""
        runner = web.AppRunner(self.app)
        await runner.setup()
        
        site = web.TCPSite(runner, '0.0.0.0', self.port)
        await site.start()
        
        logger.info(f"Deployment webhook server started on port {self.port}")
        
        # Keep server running
        try:
            while True:
                await asyncio.sleep(3600)  # Sleep for 1 hour
        except KeyboardInterrupt:
            logger.info("Server stopped by user")
        finally:
            await runner.cleanup()

async def main():
    """Main webhook server function"""
    server = DeploymentWebhookServer(port=8080)
    await server.start_server()

if __name__ == "__main__":
    asyncio.run(main())
