#!/usr/bin/env python3
"""
Persistent LangGraph Orchestrator Server
Production-ready LangGraph orchestration service with HTTP API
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
import uuid

from aiohttp import web, ClientSession
import aiohttp_cors
from aiohttp.web_request import Request
from aiohttp.web_response import Response

# Import our orchestrator
from advanced_langgraph_orchestrator import AdvancedLangGraphOrchestrator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class GraphRequest:
    """Graph execution request model"""
    task: str
    graph_type: str = 'default'
    nodes: List[str] = None
    parameters: Dict[str, Any] = None

@dataclass
class GraphResponse:
    """Graph execution response model"""
    graph_id: str
    execution_id: str
    status: str
    result: Dict[str, Any]
    execution_time: float
    nodes_executed: int
    timestamp: str

class PersistentLangGraphOrchestratorServer:
    """Production-ready persistent LangGraph orchestrator server"""
    
    def __init__(self, host: str = '0.0.0.0', port: int = 8001):
        self.host = host
        self.port = port
        self.app = web.Application()
        self.runner = None
        self.site = None
        self.shutdown_event = asyncio.Event()
        
        # Initialize orchestrator
        self.orchestrator = None
        
        # Active graphs tracking
        self.active_graphs: Dict[str, Dict[str, Any]] = {}
        self.graph_templates = {}
        
        # Server stats
        self.start_time = datetime.now()
        self.total_requests = 0
        self.successful_executions = 0
        self.failed_executions = 0
        
        self.setup_routes()
        self.setup_cors()
        self.setup_graph_templates()
        
    def setup_routes(self):
        """Setup HTTP API routes"""
        self.app.router.add_get('/', self.health_check)
        self.app.router.add_get('/health', self.health_check)
        self.app.router.add_get('/status', self.server_status)
        self.app.router.add_post('/graph/create', self.create_graph)
        self.app.router.add_post('/graph/{graph_id}/execute', self.execute_graph)
        self.app.router.add_get('/graph/{graph_id}', self.get_graph_status)
        self.app.router.add_get('/graphs', self.list_graphs)
        self.app.router.add_get('/templates', self.list_templates)
        self.app.router.add_delete('/graph/{graph_id}', self.delete_graph)
        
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
    
    def setup_graph_templates(self):
        """Setup predefined graph templates"""
        self.graph_templates = {
            "ai_development": {
                "name": "AI Development Workflow",
                "nodes": ["requirements_analysis", "architecture_design", "parallel_development", "integration_testing", "deployment_orchestration"],
                "description": "End-to-end AI development workflow"
            },
            "data_analytics": {
                "name": "Data Analytics Pipeline",
                "nodes": ["data_ingestion", "data_preprocessing", "parallel_analytics", "report_generation"],
                "description": "Comprehensive data analytics workflow"
            },
            "customer_support": {
                "name": "Customer Support Workflow",
                "nodes": ["ticket_classification", "automated_response", "escalation_handler"],
                "description": "AI-powered customer support workflow"
            },
            "task_analysis": {
                "name": "Task Analysis Workflow",
                "nodes": ["task_analysis", "agent_selection", "parallel_execution", "result_synthesis"],
                "description": "Generic task analysis and execution workflow"
            }
        }
    
    async def initialize_components(self):
        """Initialize orchestrator components"""
        try:
            logger.info("Initializing LangGraph orchestrator...")
            
            # Initialize AdvancedLangGraphOrchestrator
            self.orchestrator = AdvancedLangGraphOrchestrator()
            logger.info("✅ AdvancedLangGraphOrchestrator initialized")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize components: {str(e)}")
            return False
    
    async def health_check(self, request: Request) -> Response:
        """Health check endpoint"""
        health_data = {
            "status": "healthy",
            "server": "Persistent LangGraph Orchestrator Server",
            "version": "1.0.0",
            "uptime_seconds": (datetime.now() - self.start_time).total_seconds(),
            "components": {
                "orchestrator": self.orchestrator is not None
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
                "successful_executions": self.successful_executions,
                "failed_executions": self.failed_executions,
                "active_graphs": len(self.active_graphs)
            },
            "active_graphs": list(self.active_graphs.keys()),
            "system_health": {
                "orchestrator_ready": self.orchestrator is not None
            }
        }
        return web.json_response(status_data)
    
    async def create_graph(self, request: Request) -> Response:
        """Create new graph endpoint"""
        try:
            data = await request.json()
            graph_request = GraphRequest(
                task=data.get('task', ''),
                graph_type=data.get('graph_type', 'default'),
                nodes=data.get('nodes', []),
                parameters=data.get('parameters', {})
            )
            
            if not graph_request.task:
                return web.json_response(
                    {"error": "Task is required"}, 
                    status=400
                )
            
            # Create graph using orchestrator
            if self.orchestrator:
                if graph_request.graph_type in self.graph_templates:
                    template = self.graph_templates[graph_request.graph_type]
                    nodes = template["nodes"]
                else:
                    nodes = graph_request.nodes or ["task_analysis", "agent_selection", "parallel_execution", "result_synthesis"]
                
                graph_id = self.orchestrator.create_graph(nodes)
                
                # Track graph
                self.active_graphs[graph_id] = {
                    "task": graph_request.task,
                    "graph_type": graph_request.graph_type,
                    "nodes": nodes,
                    "status": "created",
                    "created_at": datetime.now().isoformat(),
                    "executions": []
                }
                
                logger.info(f"Created graph {graph_id} with {len(nodes)} nodes")
                
                return web.json_response({
                    "graph_id": graph_id,
                    "nodes": nodes,
                    "status": "created",
                    "message": f"Graph created successfully with {len(nodes)} nodes"
                })
            
            else:
                return web.json_response(
                    {"error": "Orchestrator not initialized"}, 
                    status=500
                )
                
        except Exception as e:
            logger.error(f"Graph creation error: {str(e)}")
            return web.json_response(
                {"error": f"Graph creation failed: {str(e)}"}, 
                status=500
            )
    
    async def execute_graph(self, request: Request) -> Response:
        """Execute graph endpoint"""
        try:
            self.total_requests += 1
            graph_id = request.match_info['graph_id']
            
            if graph_id not in self.active_graphs:
                return web.json_response(
                    {"error": "Graph not found"}, 
                    status=404
                )
            
            data = await request.json()
            task = data.get('task', self.active_graphs[graph_id]['task'])
            
            # Execute graph
            start_time = time.time()
            execution_id = str(uuid.uuid4())
            
            logger.info(f"Executing graph {graph_id}: {task}")
            
            try:
                if self.orchestrator:
                    result = await self.orchestrator.execute_graph(graph_id, task)
                    
                    execution_time = time.time() - start_time
                    nodes_executed = len(self.active_graphs[graph_id]['nodes'])
                    
                    # Create response
                    graph_response = GraphResponse(
                        graph_id=graph_id,
                        execution_id=execution_id,
                        status="completed",
                        result=result,
                        execution_time=execution_time,
                        nodes_executed=nodes_executed,
                        timestamp=datetime.now().isoformat()
                    )
                    
                    # Update tracking
                    execution_record = {
                        "execution_id": execution_id,
                        "task": task,
                        "result": result,
                        "execution_time": execution_time,
                        "timestamp": datetime.now().isoformat(),
                        "status": "completed"
                    }
                    self.active_graphs[graph_id]["executions"].append(execution_record)
                    self.active_graphs[graph_id]["last_execution"] = execution_record
                    self.successful_executions += 1
                    
                    logger.info(f"✅ Graph {graph_id} executed successfully in {execution_time:.2f}s")
                    
                    return web.json_response(asdict(graph_response))
                
                else:
                    raise Exception("Orchestrator not initialized")
                    
            except Exception as e:
                execution_time = time.time() - start_time
                error_result = {
                    "error": str(e),
                    "execution_time": execution_time
                }
                
                # Update tracking
                execution_record = {
                    "execution_id": execution_id,
                    "task": task,
                    "error": str(e),
                    "execution_time": execution_time,
                    "timestamp": datetime.now().isoformat(),
                    "status": "failed"
                }
                self.active_graphs[graph_id]["executions"].append(execution_record)
                self.active_graphs[graph_id]["last_execution"] = execution_record
                self.failed_executions += 1
                
                logger.error(f"❌ Graph {graph_id} execution failed: {str(e)}")
                
                graph_response = GraphResponse(
                    graph_id=graph_id,
                    execution_id=execution_id,
                    status="failed",
                    result=error_result,
                    execution_time=execution_time,
                    nodes_executed=0,
                    timestamp=datetime.now().isoformat()
                )
                
                return web.json_response(asdict(graph_response), status=500)
                
        except Exception as e:
            logger.error(f"Request processing error: {str(e)}")
            return web.json_response(
                {"error": f"Request processing failed: {str(e)}"}, 
                status=500
            )
    
    async def get_graph_status(self, request: Request) -> Response:
        """Get graph status endpoint"""
        graph_id = request.match_info['graph_id']
        
        if graph_id not in self.active_graphs:
            return web.json_response(
                {"error": "Graph not found"}, 
                status=404
            )
        
        graph_data = self.active_graphs[graph_id]
        return web.json_response(graph_data)
    
    async def list_graphs(self, request: Request) -> Response:
        """List all graphs endpoint"""
        return web.json_response({
            "graphs": self.active_graphs,
            "total_count": len(self.active_graphs)
        })
    
    async def list_templates(self, request: Request) -> Response:
        """List available graph templates"""
        return web.json_response({
            "templates": self.graph_templates
        })
    
    async def delete_graph(self, request: Request) -> Response:
        """Delete graph endpoint"""
        graph_id = request.match_info['graph_id']
        
        if graph_id not in self.active_graphs:
            return web.json_response(
                {"error": "Graph not found"}, 
                status=404
            )
        
        # Remove graph
        del self.active_graphs[graph_id]
        
        return web.json_response({
            "message": f"Graph {graph_id} deleted",
            "graph_id": graph_id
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
            logger.info("🚀 Starting Persistent LangGraph Orchestrator Server...")
            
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
            
            logger.info(f"🌟 LangGraph Orchestrator Server started successfully!")
            logger.info(f"🔗 Access Points:")
            logger.info(f"   • Health Check: http://{self.host}:{self.port}/health")
            logger.info(f"   • Server Status: http://{self.host}:{self.port}/status")
            logger.info(f"   • Create Graph: POST http://{self.host}:{self.port}/graph/create")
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
        
        logger.info("✅ Graceful shutdown completed")

async def main():
    """Main entry point"""
    server = PersistentLangGraphOrchestratorServer(host='0.0.0.0', port=8001)
    
    if await server.start():
        logger.info("🎯 LangGraph Orchestrator Server running - press Ctrl+C to stop")
        await server.run_forever()
    else:
        logger.error("❌ Failed to start server")
        sys.exit(1)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("👋 LangGraph Orchestrator Server stopped by user")
    except Exception as e:
        logger.error(f"💥 Unexpected error: {str(e)}")
        sys.exit(1)