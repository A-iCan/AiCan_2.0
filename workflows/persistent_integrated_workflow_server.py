#!/usr/bin/env python3
"""
Persistent Integrated Workflow Server
Production-ready n8n and LangGraph Integration Server with HTTP API
"""

import asyncio
import signal
import sys
import json
import logging
import time
from datetime import datetime
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, asdict
from enum import Enum
import uuid

from aiohttp import web, ClientSession
import aiohttp_cors
from aiohttp.web_request import Request
from aiohttp.web_response import Response

# Import our integration components
from integrated_workflow_system import IntegratedWorkflowManager
from advanced_langgraph_orchestrator import AdvancedLangGraphOrchestrator
from standalone_workflow_test import StandaloneWorkflowSystem

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def serialize_workflow_result(result: Any) -> Dict[str, Any]:
    """Convert workflow result to JSON-serializable format"""
    if hasattr(result, '__dict__'):
        # Handle dataclass or object
        result_dict = {}
        for key, value in result.__dict__.items():
            if isinstance(value, Enum):
                result_dict[key] = value.value
            elif isinstance(value, datetime):
                result_dict[key] = value.isoformat()
            elif hasattr(value, '__dict__'):
                result_dict[key] = serialize_workflow_result(value)
            elif isinstance(value, (list, tuple)):
                result_dict[key] = [serialize_workflow_result(item) if hasattr(item, '__dict__') else item for item in value]
            elif isinstance(value, dict):
                result_dict[key] = {k: serialize_workflow_result(v) if hasattr(v, '__dict__') else v for k, v in value.items()}
            else:
                result_dict[key] = value
        return result_dict
    elif isinstance(result, Enum):
        return result.value
    elif isinstance(result, datetime):
        return result.isoformat()
    elif isinstance(result, dict):
        return {k: serialize_workflow_result(v) for k, v in result.items()}
    elif isinstance(result, (list, tuple)):
        return [serialize_workflow_result(item) for item in result]
    else:
        return result

@dataclass
class WorkflowRequest:
    """Workflow execution request model"""
    task: str
    workflow_type: str = 'standard'
    parameters: Dict[str, Any] = None
    
@dataclass
class WorkflowResponse:
    """Workflow execution response model"""
    workflow_id: str
    status: str
    result: Dict[str, Any]
    execution_time: float
    timestamp: str

class PersistentIntegratedWorkflowServer:
    """Production-ready persistent workflow server"""
    
    def __init__(self, host: str = '0.0.0.0', port: int = 8000):
        self.host = host
        self.port = port
        self.app = web.Application()
        self.runner = None
        self.site = None
        self.shutdown_event = asyncio.Event()
        
        # Initialize workflow components
        self.workflow_manager = None
        self.orchestrator = None
        self.standalone_system = None
        
        # Active workflows tracking
        self.active_workflows: Dict[str, Dict[str, Any]] = {}
        
        # Server stats
        self.start_time = datetime.now()
        self.total_requests = 0
        self.successful_workflows = 0
        self.failed_workflows = 0
        
        self.setup_routes()
        self.setup_cors()
        
    def setup_routes(self):
        """Setup HTTP API routes"""
        self.app.router.add_get('/', self.health_check)
        self.app.router.add_get('/health', self.health_check)
        self.app.router.add_get('/status', self.server_status)
        self.app.router.add_post('/workflow/execute', self.execute_workflow)
        self.app.router.add_get('/workflow/{workflow_id}', self.get_workflow_status)
        self.app.router.add_get('/workflows', self.list_workflows)
        self.app.router.add_get('/templates', self.list_templates)
        self.app.router.add_delete('/workflow/{workflow_id}', self.cancel_workflow)
        
    def setup_cors(self):
        """Setup CORS for cross-origin requests"""
        cors = aiohttp_cors.setup(self.app, defaults={
            "*": aiohttp_cors.ResourceOptions(
                allow_credentials=True,
                expose_headers="*",
                allow_headers="*",
                allow_methods="*"
            )
        })
        
        # Add CORS to all routes
        for route in list(self.app.router.routes()):
            cors.add(route)
    
    async def initialize_components(self):
        """Initialize workflow system components"""
        try:
            logger.info("Initializing workflow system components...")
            
            # Initialize IntegratedWorkflowManager (without initialize method)
            self.workflow_manager = IntegratedWorkflowManager()
            logger.info("✅ IntegratedWorkflowManager initialized")
            
            # Initialize AdvancedLangGraphOrchestrator
            self.orchestrator = AdvancedLangGraphOrchestrator()
            logger.info("✅ AdvancedLangGraphOrchestrator initialized")
            
            # Initialize StandaloneWorkflowSystem
            self.standalone_system = StandaloneWorkflowSystem()
            await self.standalone_system.initialize()
            logger.info("✅ StandaloneWorkflowSystem initialized")
            
            logger.info("🎉 All workflow components initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize components: {str(e)}")
            logger.exception("Full error details:")
            return False
    
    async def health_check(self, request: Request) -> Response:
        """Health check endpoint"""
        health_data = {
            "status": "healthy",
            "server": "Persistent Integrated Workflow Server",
            "version": "1.0.0",
            "uptime_seconds": (datetime.now() - self.start_time).total_seconds(),
            "components": {
                "workflow_manager": self.workflow_manager is not None,
                "orchestrator": self.orchestrator is not None,
                "standalone_system": self.standalone_system is not None
            },
            "timestamp": datetime.now().isoformat()
        }
        return web.json_response(health_data)
    
    async def server_status(self, request: Request) -> Response:
        """Server status endpoint"""
        status_data = {
            "server_info": {
                "host": self.host,
                "port": self.port,
                "start_time": self.start_time.isoformat(),
                "uptime_seconds": (datetime.now() - self.start_time).total_seconds()
            },
            "statistics": {
                "total_requests": self.total_requests,
                "successful_workflows": self.successful_workflows,
                "failed_workflows": self.failed_workflows,
                "active_workflows": len(self.active_workflows)
            },
            "active_workflows": list(self.active_workflows.keys()),
            "system_health": {
                "workflow_manager_ready": self.workflow_manager is not None,
                "orchestrator_ready": self.orchestrator is not None,
                "standalone_system_ready": self.standalone_system is not None
            }
        }
        return web.json_response(status_data)
    
    async def execute_workflow(self, request: Request) -> Response:
        """Execute workflow endpoint"""
        try:
            self.total_requests += 1
            
            # Parse request
            data = await request.json()
            workflow_request = WorkflowRequest(
                task=data.get('task', ''),
                workflow_type=data.get('workflow_type', 'standard'),
                parameters=data.get('parameters', {})
            )
            
            if not workflow_request.task:
                return web.json_response(
                    {"error": "Task is required"}, 
                    status=400
                )
            
            # Generate workflow ID
            workflow_id = str(uuid.uuid4())
            start_time = time.time()
            
            # Track workflow
            self.active_workflows[workflow_id] = {
                "status": "executing",
                "start_time": start_time,
                "task": workflow_request.task,
                "workflow_type": workflow_request.workflow_type
            }
            
            logger.info(f"Starting workflow {workflow_id}: {workflow_request.task}")
            
            # Execute workflow
            try:
                if self.workflow_manager:
                    result = await self.workflow_manager.execute_integrated_workflow(
                        workflow_request.task,
                        workflow_request.workflow_type
                    )
                    
                    execution_time = time.time() - start_time
                    
                    # Serialize the result properly
                    serialized_result = serialize_workflow_result(result)
                    
                    # Create response
                    workflow_response = WorkflowResponse(
                        workflow_id=workflow_id,
                        status="completed",
                        result=serialized_result,
                        execution_time=execution_time,
                        timestamp=datetime.now().isoformat()
                    )
                    
                    # Update tracking
                    self.active_workflows[workflow_id]["status"] = "completed"
                    self.active_workflows[workflow_id]["result"] = serialized_result
                    self.active_workflows[workflow_id]["execution_time"] = execution_time
                    self.successful_workflows += 1
                    
                    logger.info(f"✅ Workflow {workflow_id} completed in {execution_time:.2f}s")
                    
                    return web.json_response(asdict(workflow_response))
                
                else:
                    raise Exception("Workflow manager not initialized")
                    
            except Exception as e:
                execution_time = time.time() - start_time
                error_result = {
                    "error": str(e),
                    "execution_time": execution_time
                }
                
                # Update tracking
                self.active_workflows[workflow_id]["status"] = "failed"
                self.active_workflows[workflow_id]["error"] = str(e)
                self.active_workflows[workflow_id]["execution_time"] = execution_time
                self.failed_workflows += 1
                
                logger.error(f"❌ Workflow {workflow_id} failed: {str(e)}")
                
                workflow_response = WorkflowResponse(
                    workflow_id=workflow_id,
                    status="failed",
                    result=error_result,
                    execution_time=execution_time,
                    timestamp=datetime.now().isoformat()
                )
                
                return web.json_response(asdict(workflow_response), status=500)
                
        except Exception as e:
            logger.error(f"Request processing error: {str(e)}")
            return web.json_response(
                {"error": f"Request processing failed: {str(e)}"}, 
                status=500
            )
    
    async def get_workflow_status(self, request: Request) -> Response:
        """Get workflow status endpoint"""
        workflow_id = request.match_info['workflow_id']
        
        if workflow_id not in self.active_workflows:
            return web.json_response(
                {"error": "Workflow not found"}, 
                status=404
            )
        
        workflow_data = self.active_workflows[workflow_id]
        return web.json_response(workflow_data)
    
    async def list_workflows(self, request: Request) -> Response:
        """List all workflows endpoint"""
        return web.json_response({
            "workflows": self.active_workflows,
            "total_count": len(self.active_workflows)
        })
    
    async def list_templates(self, request: Request) -> Response:
        """List available workflow templates"""
        templates = []
        if self.workflow_manager:
            templates = list(self.workflow_manager.templates.keys())
        
        return web.json_response({
            "templates": templates,
            "template_details": {
                "ai_development": "AI-Driven Development Workflow",
                "data_analytics": "Advanced Data Analytics Pipeline",
                "customer_support": "AI-Powered Customer Support"
            }
        })
    
    async def cancel_workflow(self, request: Request) -> Response:
        """Cancel workflow endpoint"""
        workflow_id = request.match_info['workflow_id']
        
        if workflow_id not in self.active_workflows:
            return web.json_response(
                {"error": "Workflow not found"}, 
                status=404
            )
        
        # Mark as cancelled
        self.active_workflows[workflow_id]["status"] = "cancelled"
        self.active_workflows[workflow_id]["cancelled_at"] = datetime.now().isoformat()
        
        return web.json_response({
            "message": f"Workflow {workflow_id} cancelled",
            "workflow_id": workflow_id
        })
    
    def setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown"""
        def signal_handler(signum, frame):
            logger.info(f"Received signal {signum}, initiating graceful shutdown...")
            asyncio.create_task(self.shutdown())
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    async def start(self):
        """Start the server"""
        try:
            logger.info("🚀 Starting Persistent Integrated Workflow Server...")
            
            # Initialize components first
            if not await self.initialize_components():
                logger.error("❌ Failed to initialize components, shutting down")
                return False
            
            # Setup signal handlers
            self.setup_signal_handlers()
            
            # Start web server
            self.runner = web.AppRunner(self.app)
            await self.runner.setup()
            
            self.site = web.TCPSite(self.runner, self.host, self.port)
            await self.site.start()
            
            logger.info(f"🌟 Server started successfully!")
            logger.info(f"🔗 Access Points:")
            logger.info(f"   • Health Check: http://{self.host}:{self.port}/health")
            logger.info(f"   • Server Status: http://{self.host}:{self.port}/status")
            logger.info(f"   • Execute Workflow: POST http://{self.host}:{self.port}/workflow/execute")
            logger.info(f"   • List Templates: http://{self.host}:{self.port}/templates")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to start server: {str(e)}")
            return False
    
    async def run_forever(self):
        """Run server until shutdown signal"""
        try:
            # Wait for shutdown signal
            await self.shutdown_event.wait()
        except Exception as e:
            logger.error(f"Error in main loop: {str(e)}")
        finally:
            await self.shutdown()
    
    async def shutdown(self):
        """Graceful shutdown"""
        logger.info("🛑 Initiating graceful shutdown...")
        
        # Set shutdown event
        self.shutdown_event.set()
        
        # Cleanup resources
        if self.site:
            await self.site.stop()
            logger.info("✅ Web site stopped")
        
        if self.runner:
            await self.runner.cleanup()
            logger.info("✅ Web runner cleaned up")
        
        if self.standalone_system:
            await self.standalone_system.cleanup()
            logger.info("✅ Standalone system cleaned up")
        
        logger.info("✅ Graceful shutdown completed")

async def main():
    """Main entry point"""
    server = PersistentIntegratedWorkflowServer(host='0.0.0.0', port=8000)
    
    if await server.start():
        logger.info("🎯 Server running - press Ctrl+C to stop")
        await server.run_forever()
    else:
        logger.error("❌ Failed to start server")
        sys.exit(1)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("👋 Server stopped by user")
    except Exception as e:
        logger.error(f"💥 Unexpected error: {str(e)}")
        sys.exit(1)