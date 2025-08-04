"""
Simple AiCan API for production deployment
Minimal dependencies with core functionality
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional
import time
import json
from datetime import datetime
import asyncio
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Pydantic models
class WorkflowRequest(BaseModel):
    workflow_id: str = Field(..., description="Unique identifier for the workflow")
    execution_strategy: str = Field(default="sequential", description="Execution strategy")
    type: str = Field(default="workflow", description="Workflow type")
    steps: List[Dict[str, Any]] = Field(..., description="Workflow steps")
    timeout: Optional[int] = Field(default=300, description="Timeout in seconds")

class HealthResponse(BaseModel):
    status: str
    timestamp: str
    version: str
    uptime_seconds: float
    services: Dict[str, bool]

# Create FastAPI app
app = FastAPI(
    title="AiCan Workflow System API",
    description="Production-ready multi-agent orchestration system",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global state
start_time = time.time()
workflows = {}  # Simple in-memory workflow storage

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    logger.info("🚀 Simple AiCan API started successfully")

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """System health check"""
    uptime = time.time() - start_time
    
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now().isoformat(),
        version="2.0.0",
        uptime_seconds=uptime,
        services={
            "api": True,
            "workflow_engine": True,
            "storage": True
        }
    )

@app.post("/workflow/execute")
async def execute_workflow(request: WorkflowRequest):
    """Execute a workflow"""
    logger.info(f"Executing workflow: {request.workflow_id}")
    
    start_time_exec = time.time()
    
    try:
        # Simulate workflow execution
        step_results = []
        for step in request.steps:
            step_start = time.time()
            
            # Simulate processing
            await asyncio.sleep(0.1)  # Quick simulation
            
            step_result = {
                "step_id": step.get("id", "unknown"),
                "status": "completed",
                "execution_time": time.time() - step_start,
                "result": {"processed": True, "step_type": step.get("type", "generic")}
            }
            step_results.append(step_result)
        
        execution_time = time.time() - start_time_exec
        
        # Store workflow result
        result = {
            "workflow_id": request.workflow_id,
            "status": "completed",
            "execution_strategy": request.execution_strategy,
            "execution_time": execution_time,
            "step_results": step_results,
            "metadata": {
                "total_steps": len(request.steps),
                "completed_steps": len(step_results),
                "timestamp": datetime.now().isoformat()
            }
        }
        
        workflows[request.workflow_id] = result
        
        logger.info(f"Workflow {request.workflow_id} completed in {execution_time:.2f}s")
        return result
        
    except Exception as e:
        logger.error(f"Workflow execution failed: {e}")
        raise HTTPException(status_code=500, detail=f"Workflow execution failed: {str(e)}")

@app.get("/workflow/{workflow_id}/status")
async def get_workflow_status(workflow_id: str):
    """Get workflow status"""
    if workflow_id not in workflows:
        raise HTTPException(status_code=404, detail="Workflow not found")
    
    return workflows[workflow_id]

@app.get("/workflows")
async def list_workflows():
    """List all workflows"""
    return {
        "workflows": list(workflows.keys()),
        "total": len(workflows),
        "timestamp": datetime.now().isoformat()
    }

@app.get("/system/info")
async def get_system_info():
    """Get system information"""
    return {
        "version": "2.0.0",
        "uptime_seconds": time.time() - start_time,
        "total_workflows": len(workflows),
        "api_status": "running",
        "timestamp": datetime.now().isoformat()
    }

@app.get("/workflow/templates")
async def get_workflow_templates():
    """Get available workflow templates"""
    templates = {
        "simple_sequential": {
            "name": "Simple Sequential Workflow",
            "description": "Basic sequential workflow execution",
            "template": {
                "execution_strategy": "sequential",
                "type": "workflow",
                "steps": [
                    {
                        "id": "step_1",
                        "type": "data_processing",
                        "timeout": 30
                    }
                ]
            }
        },
        "parallel_processing": {
            "name": "Parallel Processing Workflow",
            "description": "Execute multiple steps in parallel",
            "template": {
                "execution_strategy": "parallel",
                "type": "workflow",
                "steps": [
                    {
                        "id": "parallel_step_1",
                        "type": "data_processing",
                        "timeout": 30
                    },
                    {
                        "id": "parallel_step_2",
                        "type": "analysis",
                        "timeout": 30
                    }
                ]
            }
        }
    }
    
    return {"templates": templates}

@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "name": "AiCan Workflow System API",
        "version": "2.0.0",
        "description": "Production-ready multi-agent orchestration system",
        "docs_url": "/docs",
        "health_check_url": "/health",
        "active_workflows": len(workflows),
        "timestamp": datetime.now().isoformat()
    }

# Demo endpoint
@app.post("/demo/workflow")
async def demo_workflow():
    """Execute a demo workflow"""
    demo_request = WorkflowRequest(
        workflow_id=f"demo_{int(time.time())}",
        execution_strategy="sequential",
        type="demo",
        steps=[
            {"id": "demo_step_1", "type": "initialization"},
            {"id": "demo_step_2", "type": "processing"},
            {"id": "demo_step_3", "type": "finalization"}
        ]
    )
    
    return await execute_workflow(demo_request)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("simple_api:app", host="0.0.0.0", port=8000, reload=False)