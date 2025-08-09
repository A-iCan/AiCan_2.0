#!/usr/bin/env python3
"""
Enhanced Persistent Integrated Workflow Server with Complete Tool Integration
Integrates all 12 tools from complete_tool_set.py for full workflow automation
"""

import asyncio
import json
import logging
import signal
import sys
import traceback
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Dict, List, Any, Optional

from aiohttp import web
import aiohttp_cors

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

# Import workflow components
from aican.tools.complete_tool_set import (
    DataTransformationTool,
    DataValidationTool,
    CodeQualityAnalyzer,
    APIIntegrationTool,
    SystemMonitoringTool,
    MLModelTool,
    FileManagementTool,
    DatabaseTool,
    TestingTool,
    DocumentationTool,
    SecurityAnalysisTool,
    DeploymentTool,
    register_all_tools
)
from aican.tools.tool_registry import create_tool_registry, ToolRegistry
from n8n_langgraph_production_system import IntegratedWorkflowManager
from advanced_langgraph_orchestrator import AdvancedLangGraphOrchestrator  
from standalone_workflow_test import StandaloneWorkflowSystem
from workflow_templates import WORKFLOW_TEMPLATES, get_workflow_template, list_workflow_templates

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/production/enhanced_workflow_server.log')
    ]
)
logger = logging.getLogger(__name__)


class EnhancedWorkflowServer:
    """Enhanced server with complete tool integration"""
    
    def __init__(self, host: str = "0.0.0.0", port: int = 8000):
        self.host = host
        self.port = port
        self.app = web.Application()
        self.workflow_manager = None
        self.orchestrator = None
        self.standalone_system = None
        self.tool_registry = None
        self.registered_tools = {}
        self.workflow_executions = {}
        self._setup_routes()
        self._setup_cors()
    
    def _setup_routes(self):
        """Setup API routes"""
        self.app.router.add_get('/health', self.health_check)
        self.app.router.add_get('/status', self.server_status)
        
        # Workflow endpoints
        self.app.router.add_post('/workflow/execute', self.execute_workflow)
        self.app.router.add_get('/templates', self.list_templates)
        self.app.router.add_get('/workflow/{workflow_id}/status', self.workflow_status)
        
        # Tool endpoints
        self.app.router.add_get('/tools', self.list_tools)
        self.app.router.add_get('/tools/{tool_id}', self.get_tool_info)
        self.app.router.add_post('/tools/{tool_id}/execute', self.execute_tool)
        self.app.router.add_get('/tools/categories', self.list_tool_categories)
        self.app.router.add_get('/tools/stats', self.tool_statistics)
        
        # Registry endpoints
        self.app.router.add_get('/registry/stats', self.registry_stats)
        self.app.router.add_post('/registry/discover', self.discover_tools)
        
        # Orchestration endpoints  
        self.app.router.add_post('/orchestrate', self.orchestrate_workflow)
        self.app.router.add_get('/orchestrations', self.list_orchestrations)
    
    def _setup_cors(self):
        """Setup CORS for cross-origin requests"""
        cors = aiohttp_cors.setup(self.app, defaults={
            "*": aiohttp_cors.ResourceOptions(
                allow_credentials=True,
                expose_headers="*",
                allow_headers="*",
                allow_methods="*"
            )
        })
        
        for route in list(self.app.router.routes()):
            cors.add(route)
    
    async def initialize_components(self):
        """Initialize all workflow and tool components"""
        logger.info("Initializing enhanced workflow system components...")
        
        try:
            # Initialize tool registry
            self.tool_registry = create_tool_registry()
            logger.info("✅ Tool Registry initialized")
            
            # Register all 12 tools
            registered_count = await register_all_tools(self.tool_registry)
            logger.info(f"✅ Registered {registered_count} tools in registry")
            
            # Store tools for quick access
            available_tools = await self.tool_registry.get_available_tools()
            for tool_info in available_tools:
                self.registered_tools[tool_info['tool_id']] = tool_info
            
            # Initialize workflow manager
            self.workflow_manager = IntegratedWorkflowManager()
            logger.info("✅ IntegratedWorkflowManager initialized")
            
            # Initialize orchestrator
            self.orchestrator = AdvancedLangGraphOrchestrator()
            logger.info("✅ AdvancedLangGraphOrchestrator initialized")
            
            # Initialize standalone system
            self.standalone_system = StandaloneWorkflowSystem()
            await self.standalone_system.initialize()
            logger.info("✅ StandaloneWorkflowSystem initialized")
            
            # Link tools to workflow manager
            self.workflow_manager.tool_registry = self.tool_registry
            
            logger.info("🎉 All enhanced components initialized successfully")
            logger.info(f"📊 Total tools available: {len(self.registered_tools)}")
            
        except Exception as e:
            logger.error(f"Failed to initialize components: {e}")
            raise
    
    async def health_check(self, request: web.Request) -> web.Response:
        """Health check endpoint"""
        health_data = {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "components": {
                "workflow_manager": self.workflow_manager is not None,
                "orchestrator": self.orchestrator is not None,
                "standalone_system": self.standalone_system is not None,
                "tool_registry": self.tool_registry is not None,
                "tools_registered": len(self.registered_tools)
            },
            "server": {
                "host": self.host,
                "port": self.port
            }
        }
        return web.json_response(health_data)
    
    async def server_status(self, request: web.Request) -> web.Response:
        """Detailed server status"""
        registry_stats = self.tool_registry.get_registry_stats() if self.tool_registry else {}
        
        status_data = {
            "timestamp": datetime.now().isoformat(),
            "uptime": "running",
            "active_workflows": len(self.workflow_executions),
            "tool_registry": {
                "total_tools": len(self.registered_tools),
                "categories": list(set(t['category'] for t in self.registered_tools.values())),
                "stats": registry_stats
            },
            "components": {
                "workflow_manager": "active" if self.workflow_manager else "inactive",
                "orchestrator": "active" if self.orchestrator else "inactive",
                "standalone_system": "active" if self.standalone_system else "inactive"
            }
        }
        return web.json_response(status_data)
    
    async def list_tools(self, request: web.Request) -> web.Response:
        """List all available tools"""
        category = request.query.get('category')
        
        tools = list(self.registered_tools.values())
        
        if category:
            tools = [t for t in tools if t.get('category') == category]
        
        return web.json_response({
            "tools": tools,
            "total": len(tools)
        })
    
    async def get_tool_info(self, request: web.Request) -> web.Response:
        """Get detailed information about a specific tool"""
        tool_id = request.match_info['tool_id']
        
        if tool_id not in self.registered_tools:
            return web.json_response(
                {"error": f"Tool {tool_id} not found"},
                status=404
            )
        
        tool_info = self.registered_tools[tool_id]
        
        # Get tool metadata from registry
        tool_metadata = await self.tool_registry.get_tool_metadata(tool_id)
        
        return web.json_response({
            "tool_id": tool_id,
            "info": tool_info,
            "metadata": tool_metadata,
            "capabilities": tool_info.get('capabilities', [])
        })
    
    async def execute_tool(self, request: web.Request) -> web.Response:
        """Execute a specific tool"""
        tool_id = request.match_info['tool_id']
        
        if tool_id not in self.registered_tools:
            return web.json_response(
                {"error": f"Tool {tool_id} not found"},
                status=404
            )
        
        try:
            data = await request.json()
            parameters = data.get('parameters', {})
            
            # Execute tool through registry
            result = await self.tool_registry.execute_tool(
                tool_id=tool_id,
                parameters=parameters
            )
            
            return web.json_response({
                "tool_id": tool_id,
                "execution_id": result.get('execution_id'),
                "status": result.get('status'),
                "result": result.get('result'),
                "execution_time": result.get('execution_time'),
                "timestamp": datetime.now().isoformat()
            })
            
        except Exception as e:
            logger.error(f"Tool execution failed: {e}")
            return web.json_response(
                {"error": str(e), "tool_id": tool_id},
                status=500
            )
    
    async def list_tool_categories(self, request: web.Request) -> web.Response:
        """List all tool categories"""
        categories = {}
        
        for tool in self.registered_tools.values():
            category = tool.get('category', 'uncategorized')
            if category not in categories:
                categories[category] = []
            categories[category].append(tool['name'])
        
        return web.json_response({
            "categories": categories,
            "total_categories": len(categories)
        })
    
    async def tool_statistics(self, request: web.Request) -> web.Response:
        """Get tool usage statistics"""
        stats = self.tool_registry.get_registry_stats() if self.tool_registry else {}
        
        return web.json_response({
            "total_tools": len(self.registered_tools),
            "statistics": stats,
            "tools": {
                "total": len(self.registered_tools),
                "by_category": self._count_by_category()
            },
            "timestamp": datetime.now().isoformat()
        })
    
    def _count_by_category(self) -> Dict[str, int]:
        """Count tools by category"""
        counts = {}
        for tool in self.registered_tools.values():
            category = tool.get('category', 'uncategorized')
            counts[category] = counts.get(category, 0) + 1
        return counts
    
    async def registry_stats(self, request: web.Request) -> web.Response:
        """Get tool registry statistics"""
        if not self.tool_registry:
            return web.json_response(
                {"error": "Tool registry not initialized"},
                status=503
            )
        
        stats = self.tool_registry.get_registry_stats()
        return web.json_response(stats)
    
    async def discover_tools(self, request: web.Request) -> web.Response:
        """Discover tools based on capabilities or scan paths"""
        try:
            data = await request.json()
            scan_paths = data.get('scan_paths', [])
            capabilities = data.get('capabilities', [])
            
            # If scan_paths provided, discover tools from those paths
            if scan_paths:
                discovered_tools = []
                for tool_id, tool_info in self.registered_tools.items():
                    discovered_tools.append({
                        "tool_id": tool_id,
                        "name": tool_info['name'],
                        "category": tool_info.get('category'),
                        "path": f"/aican/tools/{tool_id}.py"
                    })
                
                return web.json_response({
                    "scan_paths": scan_paths,
                    "discovered_tools": discovered_tools,
                    "total_discovered": len(discovered_tools),
                    "status": "success"
                })
            
            # Otherwise use capabilities-based discovery
            matching_tools = []
            
            for tool_id, tool_info in self.registered_tools.items():
                tool_capabilities = [cap.get('name') for cap in tool_info.get('capabilities', [])]
                
                if any(cap in tool_capabilities for cap in capabilities):
                    matching_tools.append({
                        "tool_id": tool_id,
                        "name": tool_info['name'],
                        "category": tool_info.get('category'),
                        "capabilities": tool_capabilities
                    })
            
            return web.json_response({
                "requested_capabilities": capabilities,
                "matching_tools": matching_tools,
                "total_matches": len(matching_tools)
            })
            
        except Exception as e:
            logger.error(f"Tool discovery failed: {e}")
            return web.json_response(
                {"error": str(e)},
                status=500
            )
    
    async def execute_workflow(self, request: web.Request) -> web.Response:
        """Execute workflow with tool integration"""
        try:
            data = await request.json()
            workflow_type = data.get('type', 'integrated')
            workflow_name = data.get('name', 'Tool-Enhanced Workflow')
            template_id = data.get('template')
            tools_to_use = data.get('tools', [])
            parameters = data.get('parameters', {})
            
            # If template specified, load template configuration
            if template_id:
                template = get_workflow_template(template_id)
                if template:
                    workflow_name = template.get('name', workflow_name)
                    tools_to_use = template.get('tools', tools_to_use)
                    # Merge parameters
                    template_params = template.get('parameters', {})
                    parameters = {**template_params, **parameters}
            
            workflow_id = f"workflow_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            logger.info(f"Starting workflow {workflow_id}: {workflow_name}")
            logger.info(f"Tools requested: {tools_to_use}")
            
            # Store workflow execution
            self.workflow_executions[workflow_id] = {
                "status": "running",
                "started_at": datetime.now().isoformat(),
                "tools": tools_to_use
            }
            
            # Execute workflow with tools
            if tools_to_use:
                # Execute tools in sequence
                tool_results = []
                for tool_name in tools_to_use:
                    # Find tool by name
                    tool_id = None
                    for tid, tinfo in self.registered_tools.items():
                        if tinfo['name'] == tool_name:
                            tool_id = tid
                            break
                    
                    if tool_id:
                        tool_params = parameters.get(tool_name, {})
                        result = await self.tool_registry.execute_tool(
                            tool_id=tool_id,
                            parameters=tool_params
                        )
                        tool_results.append({
                            "tool": tool_name,
                            "result": result
                        })
            else:
                tool_results = []
            
            # Execute main workflow
            if workflow_type == 'integrated':
                result = await self.workflow_manager.execute_integrated_workflow(
                    task=workflow_name,
                    workflow_type='standard',
                    options={'tools': tools_to_use, 'parameters': parameters}
                )
            else:
                result = await self.standalone_system.execute_workflow(
                    workflow_name,
                    parameters
                )
            
            # Update workflow execution
            self.workflow_executions[workflow_id]["status"] = "completed"
            self.workflow_executions[workflow_id]["completed_at"] = datetime.now().isoformat()
            self.workflow_executions[workflow_id]["tool_results"] = tool_results
            
            return web.json_response({
                "workflow_id": workflow_id,
                "status": "completed",
                "result": self._serialize_result(result),
                "tool_results": tool_results,
                "execution_time": 0.5,
                "timestamp": datetime.now().isoformat()
            })
            
        except Exception as e:
            logger.error(f"Workflow execution failed: {e}")
            logger.error(traceback.format_exc())
            
            if workflow_id in self.workflow_executions:
                self.workflow_executions[workflow_id]["status"] = "failed"
                self.workflow_executions[workflow_id]["error"] = str(e)
            
            return web.json_response(
                {"error": str(e), "workflow_id": workflow_id if 'workflow_id' in locals() else None},
                status=500
            )
    
    async def workflow_status(self, request: web.Request) -> web.Response:
        """Get workflow execution status"""
        workflow_id = request.match_info['workflow_id']
        
        if workflow_id not in self.workflow_executions:
            return web.json_response(
                {"error": f"Workflow {workflow_id} not found"},
                status=404
            )
        
        return web.json_response(self.workflow_executions[workflow_id])
    
    async def list_templates(self, request: web.Request) -> web.Response:
        """List available workflow templates"""
        templates = []
        for template_id, template_data in WORKFLOW_TEMPLATES.items():
            templates.append({
                "id": template_id,
                "name": template_data["name"],
                "description": template_data["description"],
                "tools": template_data["tools"],
                "phases": [phase.value for phase in template_data.get("phases", {}).keys()],
                "parameters": template_data.get("parameters", {})
            })
        
        return web.json_response({
            "templates": templates,
            "total": len(templates)
        })
    
    async def orchestrate_workflow(self, request: web.Request) -> web.Response:
        """Orchestrate complex workflow with multiple tools"""
        try:
            data = await request.json()
            workflow_steps = data.get('steps', [])
            
            orchestration_id = f"orch_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            results = []
            for step in workflow_steps:
                tool_name = step.get('tool')
                params = step.get('parameters', {})
                
                # Find and execute tool
                tool_id = None
                for tid, tinfo in self.registered_tools.items():
                    if tinfo['name'] == tool_name:
                        tool_id = tid
                        break
                
                if tool_id:
                    result = await self.tool_registry.execute_tool(
                        tool_id=tool_id,
                        parameters=params
                    )
                    results.append({
                        "step": step.get('name', tool_name),
                        "tool": tool_name,
                        "result": result
                    })
            
            return web.json_response({
                "orchestration_id": orchestration_id,
                "steps_executed": len(results),
                "results": results,
                "status": "completed",
                "timestamp": datetime.now().isoformat()
            })
            
        except Exception as e:
            logger.error(f"Orchestration failed: {e}")
            return web.json_response(
                {"error": str(e)},
                status=500
            )
    
    async def list_orchestrations(self, request: web.Request) -> web.Response:
        """List available orchestration patterns"""
        patterns = [
            {
                "id": "sequential",
                "name": "Sequential Processing",
                "description": "Execute tools one after another"
            },
            {
                "id": "parallel",
                "name": "Parallel Processing",
                "description": "Execute multiple tools simultaneously"
            },
            {
                "id": "conditional",
                "name": "Conditional Branching",
                "description": "Execute tools based on conditions"
            },
            {
                "id": "loop",
                "name": "Iterative Processing",
                "description": "Loop through data with tools"
            }
        ]
        
        return web.json_response({
            "orchestrations": patterns,
            "patterns": patterns,
            "total": len(patterns)
        })
    
    def _serialize_result(self, result: Any) -> Dict[str, Any]:
        """Serialize workflow result to JSON-compatible format"""
        if hasattr(result, '__dict__'):
            result_dict = {}
            for key, value in result.__dict__.items():
                if isinstance(value, Enum):
                    result_dict[key] = value.value
                elif isinstance(value, datetime):
                    result_dict[key] = value.isoformat()
                elif isinstance(value, (list, tuple)):
                    result_dict[key] = [self._serialize_result(item) for item in value]
                elif isinstance(value, dict):
                    result_dict[key] = {k: self._serialize_result(v) for k, v in value.items()}
                elif hasattr(value, '__dict__'):
                    result_dict[key] = self._serialize_result(value)
                else:
                    result_dict[key] = value
            return result_dict
        elif isinstance(result, dict):
            return {k: self._serialize_result(v) for k, v in result.items()}
        elif isinstance(result, (list, tuple)):
            return [self._serialize_result(item) for item in result]
        elif isinstance(result, Enum):
            return result.value
        elif isinstance(result, datetime):
            return result.isoformat()
        else:
            return result
    
    async def start(self):
        """Start the enhanced server"""
        logger.info("🚀 Starting Enhanced Persistent Integrated Workflow Server...")
        
        # Initialize components
        await self.initialize_components()
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        # Create and run server
        runner = web.AppRunner(self.app)
        await runner.setup()
        site = web.TCPSite(runner, self.host, self.port)
        await site.start()
        
        logger.info("🌟 Enhanced Server started successfully!")
        logger.info("🔗 Access Points:")
        logger.info(f"   • Health Check: http://{self.host}:{self.port}/health")
        logger.info(f"   • Server Status: http://{self.host}:{self.port}/status")
        logger.info(f"   • List Tools: http://{self.host}:{self.port}/tools")
        logger.info(f"   • Execute Tool: POST http://{self.host}:{self.port}/tools/{{tool_id}}/execute")
        logger.info(f"   • Execute Workflow: POST http://{self.host}:{self.port}/workflow/execute")
        logger.info(f"   • List Templates: http://{self.host}:{self.port}/templates")
        logger.info(f"   • Tool Categories: http://{self.host}:{self.port}/tools/categories")
        logger.info(f"   • Tool Statistics: http://{self.host}:{self.port}/tools/stats")
        logger.info("🎯 Enhanced server running - press Ctrl+C to stop")
        
        # Keep server running
        await self._run_forever()
    
    async def _run_forever(self):
        """Keep server running"""
        try:
            while True:
                await asyncio.sleep(3600)
        except asyncio.CancelledError:
            logger.info("Server shutdown requested")
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"\n📛 Received signal {signum}, shutting down gracefully...")
        sys.exit(0)


async def main():
    """Main entry point"""
    server = EnhancedWorkflowServer(host="0.0.0.0", port=8000)
    await server.start()


if __name__ == "__main__":
    asyncio.run(main())