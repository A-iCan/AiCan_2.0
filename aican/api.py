"""
FastAPI application for AiCan workflow system
Production-ready API with comprehensive endpoints
"""

import logging
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from aican.monitoring.metrics_collector import MetricsCollector

# Import AiCan components
from aican.orchestrator.core import AiCanOrchestrator, create_orchestrator

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Pydantic models for API
class WorkflowRequest(BaseModel):
    workflow_id: str = Field(..., description="Unique identifier for the workflow")
    execution_strategy: str = Field(default="sequential", description="Execution strategy")
    type: str = Field(default="workflow", description="Workflow type")
    steps: List[Dict[str, Any]] = Field(..., description="Workflow steps")
    timeout: Optional[int] = Field(default=300, description="Timeout in seconds")
    context: Optional[Dict[str, Any]] = Field(default=None, description="Additional context")


class AgentRequest(BaseModel):
    agent_id: str = Field(..., description="Agent identifier")
    task_type: str = Field(..., description="Type of task")
    payload: Dict[str, Any] = Field(..., description="Task payload")
    priority: Optional[str] = Field(default="normal", description="Task priority")


class HealthResponse(BaseModel):
    status: str
    timestamp: str
    version: str
    services: Dict[str, Any]
    uptime_seconds: float


class WorkflowResponse(BaseModel):
    workflow_id: str
    status: str
    execution_time: float
    step_results: List[Dict[str, Any]]
    metadata: Dict[str, Any]


# Global variables
app = FastAPI(
    title="AiCan Workflow System API",
    description="Production-ready multi-agent orchestration system",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global state
orchestrator: Optional[AiCanOrchestrator] = None
metrics_collector: Optional[MetricsCollector] = None
start_time = time.time()


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    global orchestrator, metrics_collector

    logger.info("Starting AiCan API services...")

    try:
        # Initialize orchestrator
        orchestrator = create_orchestrator()
        await orchestrator.initialize()
        logger.info("✓ Orchestrator initialized")

        # Initialize metrics collector
        metrics_collector = MetricsCollector()
        logger.info("✓ Metrics collector initialized")

        logger.info("🚀 AiCan API services started successfully")

    except Exception as e:
        logger.error(f"Failed to initialize services: {e}")
        raise


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    global orchestrator

    logger.info("Shutting down AiCan API services...")

    if orchestrator:
        try:
            await orchestrator.shutdown()
            logger.info("✓ Orchestrator shutdown complete")
        except Exception as e:
            logger.error(f"Error during orchestrator shutdown: {e}")


# Health check endpoint
@app.get("/health", response_model=HealthResponse)
async def health_check():
    """System health check"""
    uptime = time.time() - start_time

    services = {
        "orchestrator": orchestrator is not None and getattr(orchestrator, "is_initialized", True),
        "metrics": metrics_collector is not None,
        "api": True,
    }

    all_healthy = all(services.values())

    return HealthResponse(
        status="healthy" if all_healthy else "degraded",
        timestamp=datetime.now().isoformat(),
        version="2.0.0",
        services=services,
        uptime_seconds=uptime,
    )


# Workflow execution endpoint
@app.post("/workflow/execute", response_model=WorkflowResponse)
async def execute_workflow(request: WorkflowRequest, background_tasks: BackgroundTasks):
    """Execute a workflow"""
    if not orchestrator:
        raise HTTPException(status_code=503, detail="Orchestrator not available")

    try:
        start_time = time.time()

        # Convert request to workflow config
        workflow_config = {
            "workflow_id": request.workflow_id,
            "execution_strategy": request.execution_strategy,
            "type": request.type,
            "steps": request.steps,
            "timeout": request.timeout,
        }

        if request.context:
            workflow_config.update(request.context)

        # Execute workflow
        result = await orchestrator.execute(workflow_config)
        execution_time = time.time() - start_time

        # Collect metrics in background
        if metrics_collector:
            background_tasks.add_task(
                metrics_collector.record_workflow_execution,
                request.workflow_id,
                execution_time,
                result.get("status", "unknown"),
            )

        return WorkflowResponse(
            workflow_id=request.workflow_id,
            status=result.get("status", "completed"),
            execution_time=execution_time,
            step_results=result.get("step_results", []),
            metadata=result.get("metadata", {}),
        )

    except Exception as e:
        logger.error(f"Workflow execution failed: {e}")
        raise HTTPException(status_code=500, detail=f"Workflow execution failed: {str(e)}")


# Workflow status endpoint
@app.get("/workflow/{workflow_id}/status")
async def get_workflow_status(workflow_id: str):
    """Get workflow status"""
    if not orchestrator:
        raise HTTPException(status_code=503, detail="Orchestrator not available")

    try:
        status = orchestrator.get_workflow_status(workflow_id)
        if not status:
            raise HTTPException(status_code=404, detail="Workflow not found")

        return {"workflow_id": workflow_id, **status}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get workflow status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Agent execution endpoint
@app.post("/agent/execute")
async def execute_agent_task(request: AgentRequest, background_tasks: BackgroundTasks):
    """Execute a task through a specific agent"""
    if not orchestrator:
        raise HTTPException(status_code=503, detail="Orchestrator not available")

    try:
        start_time = time.time()

        # Get agent from orchestrator
        agent = orchestrator.get_agent(request.agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail=f"Agent {request.agent_id} not found")

        # Execute task
        result = await agent.execute(request.payload)
        execution_time = time.time() - start_time

        # Collect metrics in background
        if metrics_collector:
            background_tasks.add_task(
                metrics_collector.record_agent_execution,
                request.agent_id,
                request.task_type,
                execution_time,
                result.get("success", False),
            )

        return {
            "agent_id": request.agent_id,
            "task_type": request.task_type,
            "execution_time": execution_time,
            "result": result,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Agent execution failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Metrics endpoint
@app.get("/metrics")
async def get_metrics():
    """Get system metrics"""
    if not metrics_collector:
        raise HTTPException(status_code=503, detail="Metrics collector not available")

    try:
        metrics = await metrics_collector.get_all_metrics()
        return metrics

    except Exception as e:
        logger.error(f"Failed to get metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# System info endpoint
@app.get("/system/info")
async def get_system_info():
    """Get system information"""
    if not orchestrator:
        raise HTTPException(status_code=503, detail="Orchestrator not available")

    try:
        info = {
            "version": "2.0.0",
            "uptime_seconds": time.time() - start_time,
            "orchestrator_status": orchestrator.get_system_health(),
            "available_agents": orchestrator.get_available_agents(),
            "active_workflows": orchestrator.get_active_workflows_count(),
            "timestamp": datetime.now().isoformat(),
        }

        return info

    except Exception as e:
        logger.error(f"Failed to get system info: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Workflow templates endpoint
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
                "steps": [{"id": "step_1", "type": "data_processing", "timeout": 30}],
            },
        },
        "parallel_processing": {
            "name": "Parallel Processing Workflow",
            "description": "Execute multiple steps in parallel",
            "template": {
                "execution_strategy": "parallel",
                "type": "workflow",
                "max_parallel_steps": 3,
                "steps": [
                    {"id": "parallel_step_1", "type": "data_processing", "timeout": 30},
                    {"id": "parallel_step_2", "type": "analysis", "timeout": 30},
                ],
            },
        },
        "conditional_workflow": {
            "name": "Conditional Workflow",
            "description": "Workflow with conditional execution logic",
            "template": {
                "execution_strategy": "conditional",
                "type": "workflow",
                "steps": [
                    {"id": "condition_check", "type": "validation", "timeout": 10},
                    {
                        "id": "conditional_step",
                        "type": "data_processing",
                        "timeout": 30,
                        "dependencies": ["condition_check"],
                        "conditions": [{"type": "step_completed", "step_id": "condition_check"}],
                    },
                ],
            },
        },
    }

    return {"templates": templates}


# Error handlers
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500, content={"detail": "Internal server error", "type": "UnhandledException"}
    )


# V6 BXZ GTO Integration endpoints
try:
    from aican.integrations.bxz_client import BXZClient, create_bxz_client
    BXZ_AVAILABLE = True
    bxz_client: Optional[BXZClient] = None
except ImportError:
    logger.warning("BXZ client not available - V6 endpoints disabled")
    BXZ_AVAILABLE = False
    bxz_client = None


@app.on_event("startup")
async def startup_bxz():
    """Initialize BXZ client on startup"""
    global bxz_client

    if BXZ_AVAILABLE:
        try:
            bxz_client = create_bxz_client()
            health = await bxz_client.health_check()
            logger.info(f"✓ BXZ client initialized: {health}")
        except Exception as e:
            logger.warning(f"BXZ client initialization failed: {e}")
            bxz_client = None


@app.post("/v6/analyze")
async def analyze_hand(cards: list[str], beam: dict = None):
    """
    Analyze a 13-card hand and find optimal arrangement (V6 GTO).

    Args:
        cards: List of 13 cards (e.g., ['2C', 'AH', 'KS', ...])
        beam: Optional beam search params {backTopK: int, middleTopK: int}

    Returns:
        Analysis result with count, best arrangement, and legality
    """
    if not bxz_client:
        raise HTTPException(status_code=503, detail="BXZ service unavailable")

    try:
        result = await bxz_client.analyze(cards, beam)
        return result.model_dump()
    except Exception as e:
        logger.error(f"BXZ analyze failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/v6/score")
async def score_matchup(mine: dict, opp: dict, profile: str = None):
    """
    Score two arrangements head-to-head (V6 GTO).

    Args:
        mine: My arrangement {back: [], middle: [], front: []}
        opp: Opponent arrangement {back: [], middle: [], front: []}
        profile: Optional scoring profile name

    Returns:
        Score result with total, scoop status, and row scores
    """
    if not bxz_client:
        raise HTTPException(status_code=503, detail="BXZ service unavailable")

    try:
        result = await bxz_client.score(mine, opp, profile)
        return result.model_dump()
    except Exception as e:
        logger.error(f"BXZ score failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/v6/ev")
async def estimate_ev(mine: dict, samples: int = 1000, profile: str = None):
    """
    Estimate expected value using Monte Carlo simulation (V6 GTO).

    Args:
        mine: My arrangement {back: [], middle: [], front: []}
        samples: Number of Monte Carlo samples (max 10000)
        profile: Optional scoring profile name

    Returns:
        EV estimate with mean, standard deviation, and scoop probability
    """
    if not bxz_client:
        raise HTTPException(status_code=503, detail="BXZ service unavailable")

    try:
        result = await bxz_client.estimate_ev(mine, samples, profile)
        return result.model_dump()
    except Exception as e:
        logger.error(f"BXZ EV estimation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "name": "AiCan Workflow System API",
        "version": "2.0.0",
        "description": "Production-ready multi-agent orchestration system with V6 GTO integration",
        "docs_url": "/docs",
        "health_check_url": "/health",
        "v6_endpoints": ["/v6/analyze", "/v6/score", "/v6/ev"] if BXZ_AVAILABLE else [],
        "timestamp": datetime.now().isoformat(),
    }


# Initialize app
def create_app() -> FastAPI:
    """Create and configure the FastAPI application"""
    return app


# For uvicorn
if __name__ == "__main__":
    import uvicorn

    uvicorn.run("aican.api:app", host="0.0.0.0", port=8000, reload=False)
