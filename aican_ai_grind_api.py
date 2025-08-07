#!/usr/bin/env python3
"""
AiCan 2.0 - 80% AI Grind Unified API
====================================

FastAPI-based unified API endpoint for the complete AI Grind workflow system.
Provides REST endpoints for orchestrating all AI tools and managing workflows.
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
import asyncio
import uvicorn
import logging
import json
import time
from datetime import datetime
from contextlib import asynccontextmanager

# Import our custom modules
try:
    from aican_80_percent_ai_grind_orchestrator import AiGrindOrchestrator, TaskDefinition
    from aican_ai_tools_integration import AIToolsIntegrationHub
except ImportError as e:
    print(f"Import error: {e}")
    print("Please ensure the orchestrator and integration modules are in the same directory")
    exit(1)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global instances
orchestrator: Optional[AiGrindOrchestrator] = None
tools_hub: Optional[AIToolsIntegrationHub] = None

# Pydantic models for API requests/responses
class TaskCreateRequest(BaseModel):
    name: str = Field(..., description="Task name")
    description: str = Field(..., description="Task description")
    required_tools: List[str] = Field(..., description="List of required AI tools")
    input_data: Dict[str, Any] = Field(default={}, description="Task input data")

class WorkflowCreateRequest(BaseModel):
    name: str = Field(..., description="Workflow name")
    description: str = Field(..., description="Workflow description")
    tasks: List[TaskCreateRequest] = Field(..., description="List of tasks in the workflow")

class ToolExecuteRequest(BaseModel):
    tool_name: str = Field(..., description="Name of the AI tool to execute")
    task_data: Dict[str, Any] = Field(..., description="Data to pass to the tool")

class TaskResponse(BaseModel):
    id: str
    name: str
    description: str
    status: str
    required_tools: List[str]
    created_at: str
    completed_at: Optional[str] = None
    error_message: Optional[str] = None

class StatusResponse(BaseModel):
    session_id: str
    workflow_state: str
    uptime: str
    tasks: Dict[str, int]
    tools: Dict[str, str]
    metrics: Dict[str, Any]
    timestamp: str

# Startup and shutdown events
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    global orchestrator, tools_hub
    
    # Startup
    logger.info("Starting AiCan 2.0 AI Grind API...")
    orchestrator = AiGrindOrchestrator()
    tools_hub = AIToolsIntegrationHub()
    logger.info("API startup complete")
    
    yield
    
    # Shutdown
    logger.info("Shutting down AiCan 2.0 AI Grind API...")

# Create FastAPI app
app = FastAPI(
    title="AiCan 2.0 - 80% AI Grind API",
    description="""
    Unified API for the AiCan 2.0 AI Grind workflow automation system.
    
    This API provides endpoints to:
    - Orchestrate multiple AI tools (ChatGPT, Gemini, Grok, VS Code, LangGraph, Streamlit, AutoGen, n8n)
    - Create and execute complex workflows
    - Monitor system status and performance
    - Manage tasks and get real-time updates
    
    Built for the 80% execution phase of the 10/80/10 development model.
    """,
    version="2.0.0",
    lifespan=lifespan
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dependency to get orchestrator instance
async def get_orchestrator() -> AiGrindOrchestrator:
    if orchestrator is None:
        raise HTTPException(status_code=503, detail="Orchestrator not initialized")
    return orchestrator

# Dependency to get tools hub instance
async def get_tools_hub() -> AIToolsIntegrationHub:
    if tools_hub is None:
        raise HTTPException(status_code=503, detail="Tools hub not initialized")
    return tools_hub

# Root endpoint
@app.get("/", response_class=HTMLResponse)
async def root():
    """Root endpoint with API documentation"""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>AiCan 2.0 - 80% AI Grind API</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; background-color: #f5f5f5; }
            .container { max-width: 800px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; }
            h1 { color: #1f77b4; text-align: center; }
            .endpoint { background: #f8f9fa; padding: 15px; margin: 10px 0; border-radius: 5px; border-left: 4px solid #1f77b4; }
            .method { font-weight: bold; color: #28a745; }
            .url { font-family: monospace; background: #e9ecef; padding: 2px 5px; border-radius: 3px; }
            .status { text-align: center; padding: 20px; background: #d4edda; border-radius: 5px; color: #155724; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🤖 AiCan 2.0 - 80% AI Grind API</h1>
            
            <div class="status">
                <h3>✅ API is running successfully!</h3>
                <p>Unified orchestration for: ChatGPT, Gemini, Grok, VS Code+Copilot, LangGraph, Streamlit, AutoGen, n8n</p>
            </div>
            
            <h2>📚 Available Endpoints</h2>
            
            <div class="endpoint">
                <span class="method">GET</span> <span class="url">/docs</span><br>
                Interactive API documentation (Swagger UI)
            </div>
            
            <div class="endpoint">
                <span class="method">GET</span> <span class="url">/status</span><br>
                Get current system status and metrics
            </div>
            
            <div class="endpoint">
                <span class="method">GET</span> <span class="url">/tools</span><br>
                List all available AI tools
            </div>
            
            <div class="endpoint">
                <span class="method">POST</span> <span class="url">/tools/{tool_name}/execute</span><br>
                Execute a specific AI tool
            </div>
            
            <div class="endpoint">
                <span class="method">POST</span> <span class="url">/tasks</span><br>
                Create a new task
            </div>
            
            <div class="endpoint">
                <span class="method">GET</span> <span class="url">/tasks</span><br>
                List all tasks
            </div>
            
            <div class="endpoint">
                <span class="method">POST</span> <span class="url">/tasks/{task_id}/execute</span><br>
                Execute a specific task
            </div>
            
            <div class="endpoint">
                <span class="method">POST</span> <span class="url">/workflows</span><br>
                Create and execute a complete workflow
            </div>
            
            <div class="endpoint">
                <span class="method">GET</span> <span class="url">/health</span><br>
                Health check for all AI tools
            </div>
            
            <p style="text-align: center; margin-top: 30px; color: #666;">
                🚀 <a href="/docs">Go to Interactive API Documentation</a>
            </p>
        </div>
    </body>
    </html>
    """

# Health check endpoint
@app.get("/health")
async def health_check(hub: AIToolsIntegrationHub = Depends(get_tools_hub)):
    """Perform health check on all AI tools"""
    try:
        health_status = await hub.health_check()
        
        # Calculate overall health
        total_tools = len(health_status)
        healthy_tools = sum(1 for status in health_status.values() if status.get('status') == 'healthy')
        overall_health = (healthy_tools / total_tools * 100) if total_tools > 0 else 0
        
        return {
            "status": "healthy" if overall_health > 80 else "degraded",
            "overall_health_percentage": overall_health,
            "healthy_tools": healthy_tools,
            "total_tools": total_tools,
            "tools": health_status,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Health check failed: {str(e)}")

# System status endpoint
@app.get("/status", response_model=StatusResponse)
async def get_status(orch: AiGrindOrchestrator = Depends(get_orchestrator)):
    """Get current orchestrator status and metrics"""
    try:
        status = await orch.get_status()
        return StatusResponse(**status)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get status: {str(e)}")

# Tools endpoints
@app.get("/tools")
async def list_tools(hub: AIToolsIntegrationHub = Depends(get_tools_hub)):
    """List all available AI tools"""
    return {
        "tools": hub.get_available_tools(),
        "count": len(hub.get_available_tools()),
        "timestamp": datetime.now().isoformat()
    }

@app.post("/tools/{tool_name}/execute")
async def execute_tool(
    tool_name: str,
    request: ToolExecuteRequest,
    hub: AIToolsIntegrationHub = Depends(get_tools_hub)
):
    """Execute a specific AI tool"""
    try:
        if tool_name not in hub.get_available_tools():
            raise HTTPException(status_code=404, detail=f"Tool '{tool_name}' not found")
        
        result = await hub.execute_tool(tool_name, request.task_data)
        
        if result.get("status") == "error":
            raise HTTPException(status_code=500, detail=result.get("error"))
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Tool execution failed: {str(e)}")

# Task endpoints
@app.post("/tasks", response_model=TaskResponse)
async def create_task(
    request: TaskCreateRequest,
    orch: AiGrindOrchestrator = Depends(get_orchestrator)
):
    """Create a new task"""
    try:
        task = TaskDefinition(
            id=f"task_{int(time.time())}",
            name=request.name,
            description=request.description,
            required_tools=request.required_tools,
            input_data=request.input_data
        )
        
        task_id = await orch.add_task(task)
        
        return TaskResponse(
            id=task.id,
            name=task.name,
            description=task.description,
            status=task.status,
            required_tools=task.required_tools,
            created_at=task.created_at.isoformat()
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create task: {str(e)}")

@app.get("/tasks")
async def list_tasks(orch: AiGrindOrchestrator = Depends(get_orchestrator)):
    """List all tasks"""
    try:
        tasks = []
        for task in orch.tasks.values():
            tasks.append(TaskResponse(
                id=task.id,
                name=task.name,
                description=task.description,
                status=task.status,
                required_tools=task.required_tools,
                created_at=task.created_at.isoformat(),
                completed_at=task.completed_at.isoformat() if task.completed_at else None,
                error_message=task.error_message
            ))
        
        return {
            "tasks": tasks,
            "count": len(tasks),
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list tasks: {str(e)}")

@app.get("/tasks/{task_id}")
async def get_task(task_id: str, orch: AiGrindOrchestrator = Depends(get_orchestrator)):
    """Get a specific task"""
    try:
        if task_id not in orch.tasks:
            raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found")
        
        task = orch.tasks[task_id]
        return TaskResponse(
            id=task.id,
            name=task.name,
            description=task.description,
            status=task.status,
            required_tools=task.required_tools,
            created_at=task.created_at.isoformat(),
            completed_at=task.completed_at.isoformat() if task.completed_at else None,
            error_message=task.error_message
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get task: {str(e)}")

@app.post("/tasks/{task_id}/execute")
async def execute_task(task_id: str, orch: AiGrindOrchestrator = Depends(get_orchestrator)):
    """Execute a specific task"""
    try:
        if task_id not in orch.tasks:
            raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found")
        
        result = await orch.execute_task(task_id)
        return {
            "task_id": task_id,
            "status": "completed",
            "result": result,
            "timestamp": datetime.now().isoformat()
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Task execution failed: {str(e)}")

# Workflow endpoints
@app.post("/workflows")
async def create_workflow(
    request: WorkflowCreateRequest,
    background_tasks: BackgroundTasks,
    orch: AiGrindOrchestrator = Depends(get_orchestrator)
):
    """Create and execute a complete workflow"""
    try:
        # Convert request to workflow definition
        workflow_definition = {
            "name": request.name,
            "description": request.description,
            "tasks": []
        }
        
        for task_req in request.tasks:
            workflow_definition["tasks"].append({
                "name": task_req.name,
                "description": task_req.description,
                "required_tools": task_req.required_tools,
                "input_data": task_req.input_data
            })
        
        # Execute workflow in background
        workflow_id = f"workflow_{int(time.time())}"
        
        async def execute_workflow_background():
            try:
                result = await orch.execute_workflow(workflow_definition)
                logger.info(f"Workflow {workflow_id} completed: {result.get('status')}")
            except Exception as e:
                logger.error(f"Workflow {workflow_id} failed: {e}")
        
        background_tasks.add_task(execute_workflow_background)
        
        return {
            "workflow_id": workflow_id,
            "status": "started",
            "message": "Workflow execution started in background",
            "tasks_count": len(request.tasks),
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create workflow: {str(e)}")

# Demo endpoints
@app.post("/demo/web-development")
async def demo_web_development(
    background_tasks: BackgroundTasks,
    orch: AiGrindOrchestrator = Depends(get_orchestrator)
):
    """Execute a demo web development workflow"""
    workflow_definition = {
        "name": "Demo Web Development Workflow",
        "description": "Complete web development process using AI tools",
        "tasks": [
            {
                "name": "project_planning",
                "description": "Plan the web development project",
                "required_tools": ["chatgpt", "langgraph", "grok"],
                "input_data": {"project_type": "e-commerce", "complexity": "medium"}
            },
            {
                "name": "research",
                "description": "Research technologies and best practices",
                "required_tools": ["gemini", "chatgpt"],
                "input_data": {"domain": "e-commerce", "tech_focus": "modern_stack"}
            },
            {
                "name": "development",
                "description": "Develop the application with AI assistance",
                "required_tools": ["vscode_copilot", "autogen"],
                "input_data": {"tech_stack": "react_fastapi_postgres"}
            },
            {
                "name": "automation_setup",
                "description": "Set up automation and monitoring",
                "required_tools": ["n8n", "streamlit"],
                "input_data": {"monitoring_level": "comprehensive"}
            }
        ]
    }
    
    async def execute_demo():
        try:
            result = await orch.execute_workflow(workflow_definition)
            logger.info(f"Demo web development workflow completed: {result.get('status')}")
        except Exception as e:
            logger.error(f"Demo workflow failed: {e}")
    
    background_tasks.add_task(execute_demo)
    
    return {
        "demo": "web_development",
        "status": "started",
        "message": "Demo web development workflow started",
        "estimated_duration": "5-10 minutes",
        "timestamp": datetime.now().isoformat()
    }

@app.post("/demo/research-analysis")
async def demo_research_analysis(
    background_tasks: BackgroundTasks,
    orch: AiGrindOrchestrator = Depends(get_orchestrator)
):
    """Execute a demo research and analysis workflow"""
    workflow_definition = {
        "name": "Demo Research Analysis Workflow",
        "description": "Comprehensive research and analysis using AI tools",
        "tasks": [
            {
                "name": "initial_research",
                "description": "Conduct initial research",
                "required_tools": ["gemini", "chatgpt"],
                "input_data": {"topic": "AI workflow automation trends", "depth": "comprehensive"}
            },
            {
                "name": "deep_analysis",
                "description": "Perform deep analysis of findings",
                "required_tools": ["grok", "autogen"],
                "input_data": {"analysis_type": "trend_analysis", "timeframe": "2024"}
            },
            {
                "name": "visualization",
                "description": "Create data visualizations",
                "required_tools": ["streamlit"],
                "input_data": {"chart_types": ["trends", "comparisons", "forecasts"]}
            },
            {
                "name": "workflow_setup",
                "description": "Set up automated reporting workflow",
                "required_tools": ["n8n"],
                "input_data": {"report_frequency": "weekly"}
            }
        ]
    }
    
    async def execute_demo():
        try:
            result = await orch.execute_workflow(workflow_definition)
            logger.info(f"Demo research analysis workflow completed: {result.get('status')}")
        except Exception as e:
            logger.error(f"Demo workflow failed: {e}")
    
    background_tasks.add_task(execute_demo)
    
    return {
        "demo": "research_analysis",
        "status": "started",
        "message": "Demo research analysis workflow started",
        "estimated_duration": "3-7 minutes",
        "timestamp": datetime.now().isoformat()
    }

# Metrics endpoint
@app.get("/metrics")
async def get_metrics(orch: AiGrindOrchestrator = Depends(get_orchestrator)):
    """Get detailed system metrics"""
    try:
        status = await orch.get_status()
        metrics = status.get('metrics', {})
        
        # Calculate additional metrics
        total_tasks = metrics.get('tasks_completed', 0) + metrics.get('tasks_failed', 0)
        success_rate = (metrics.get('tasks_completed', 0) / total_tasks * 100) if total_tasks > 0 else 0
        
        return {
            "performance": {
                "total_tasks": total_tasks,
                "success_rate": success_rate,
                "average_execution_time": metrics.get('average_task_time', 0),
                "total_execution_time": metrics.get('total_execution_time', 0)
            },
            "tool_utilization": metrics.get('tool_utilization', {}),
            "error_metrics": {
                "error_rate": metrics.get('error_rate', 0) * 100,
                "failed_tasks": metrics.get('tasks_failed', 0)
            },
            "system_info": {
                "uptime": status.get('uptime'),
                "session_id": status.get('session_id'),
                "workflow_state": status.get('workflow_state')
            },
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get metrics: {str(e)}")

# Main function to run the API
def main():
    """Run the API server"""
    uvicorn.run(
        "aican_ai_grind_api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )

if __name__ == "__main__":
    main()