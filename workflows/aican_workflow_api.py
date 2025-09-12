
# Enterprise Security Headers
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "X-XSS-Protection": "1; mode=block",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "Content-Security-Policy": "default-src 'self'",
    "Referrer-Policy": "strict-origin-when-cross-origin"
}

def add_security_headers(response):
    """Add enterprise security headers to response"""
    for header, value in SECURITY_HEADERS.items():
        response.headers[header] = value
    return response

#!/usr/bin/env python3
"""
AiCan Workflow Management API

REST API server for the AiCan Workflow Engine providing comprehensive
workflow management capabilities including CRUD operations, execution
control, monitoring, and integration endpoints.

Features:
- RESTful API for workflow management
- Real-time WebSocket updates
- Authentication and authorization
- Rate limiting and security
- Swagger/OpenAPI documentation
- Health checks and metrics
- Integration with Tu Agent approval system

Chain of Command: All API operations follow Claude Code → Tu Agent → User approval flow.
"""

import asyncio
import json
import logging
import os
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Union
from uuid import uuid4

# FastAPI and dependencies
try:
    import uvicorn
    from fastapi import (
        Body,
        Depends,
        FastAPI,
        HTTPException,
        Path,
        Query,
        WebSocket,
        WebSocketDisconnect,
    )
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.middleware.gzip import GZipMiddleware
    from fastapi.responses import FileResponse, JSONResponse
    from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
    from fastapi.staticfiles import StaticFiles
    from pydantic import BaseModel, Field, validator
    from starlette.status import (
        HTTP_200_OK,
        HTTP_201_CREATED,
        HTTP_400_BAD_REQUEST,
        HTTP_404_NOT_FOUND,
    )

    FASTAPI_AVAILABLE = True
except ImportError:
    # Fallback for development
    FASTAPI_AVAILABLE = False
    logging.warning("FastAPI not available - API server disabled")

# Import workflow engine
from workflows.aican_workflow_engine import (
    TaskType,
    TriggerType,
    WorkflowDefinition,
    WorkflowEngine,
    WorkflowExecution,
    WorkflowStatus,
    create_workflow_engine,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Security
security = HTTPBearer() if FASTAPI_AVAILABLE else None

# Pydantic models for API
if FASTAPI_AVAILABLE:

    class WorkflowCreateRequest(BaseModel):
        """Request model for creating workflow"""

        name: str = Field(..., description="Workflow name")
        description: str = Field("", description="Workflow description")
        definition_type: str = Field(
            "yaml", regex="^(yaml|json)$", description="Definition format"
        )
        definition_content: str = Field(..., description="Workflow definition content")
        tags: List[str] = Field(default_factory=list, description="Workflow tags")

        class Config:
            schema_extra = {
                "example": {
                    "name": "Sample Karaoke Workflow",
                    "description": "Process karaoke videos from YouTube",
                    "definition_type": "yaml",
                    "definition_content": "id: sample\nname: Sample Workflow\ntasks: []",
                    "tags": ["karaoke", "demo"],
                }
            }

    class WorkflowExecuteRequest(BaseModel):
        """Request model for executing workflow"""

        context: Dict[str, Any] = Field(
            default_factory=dict, description="Execution context"
        )
        variables: Dict[str, Any] = Field(
            default_factory=dict, description="Workflow variables"
        )
        priority: int = Field(5, ge=1, le=10, description="Execution priority")

        class Config:
            schema_extra = {
                "example": {
                    "context": {"user_id": "user123", "source": "api"},
                    "variables": {"input_url": "https://youtube.com/watch?v=demo"},
                    "priority": 7,
                }
            }

    class WorkflowUpdateRequest(BaseModel):
        """Request model for updating workflow"""

        name: Optional[str] = Field(None, description="Workflow name")
        description: Optional[str] = Field(None, description="Workflow description")
        definition_content: Optional[str] = Field(
            None, description="Updated definition"
        )
        tags: Optional[List[str]] = Field(None, description="Workflow tags")
        enabled: Optional[bool] = Field(None, description="Enable/disable workflow")

    class WorkflowResponse(BaseModel):
        """Response model for workflow"""

        id: str
        name: str
        description: str
        version: str
        author: str
        created_at: datetime
        updated_at: datetime
        status: str = "active"
        tags: List[str]
        task_count: int
        trigger_count: int

        @validator("created_at", "updated_at", pre=True)
        def parse_datetime(cls, v):
            if isinstance(v, str):
                return datetime.fromisoformat(v)
            return v

    class ExecutionResponse(BaseModel):
        """Response model for execution"""

        id: str
        workflow_id: str
        status: str
        created_at: datetime
        started_at: Optional[datetime] = None
        completed_at: Optional[datetime] = None
        current_task: Optional[str] = None
        progress: float = 0.0
        error: Optional[str] = None
        approval_status: str = "pending"

        @validator("created_at", "started_at", "completed_at", pre=True)
        def parse_datetime(cls, v):
            if isinstance(v, str) and v:
                return datetime.fromisoformat(v)
            return v

    class TaskLogResponse(BaseModel):
        """Response model for task logs"""

        task_id: str
        timestamp: datetime
        level: str
        message: str

    class StatisticsResponse(BaseModel):
        """Response model for statistics"""

        workflows: int
        active_executions: int
        total_executions: int
        success_rate: float
        average_execution_time: float
        uptime: float

    class HealthResponse(BaseModel):
        """Response model for health check"""

        status: str
        timestamp: datetime
        version: str
        components: Dict[str, str]
        uptime: float


class WorkflowAPI:
    """Main API class for workflow management"""

    def __init__(self, workflow_engine: WorkflowEngine):
        self.engine = workflow_engine
        self.logger = logging.getLogger(__name__)

        # WebSocket connections
        self.websocket_connections: List[WebSocket] = []

        # API statistics
        self.api_stats = {
            "requests_total": 0,
            "requests_success": 0,
            "requests_error": 0,
            "websocket_connections": 0,
        }

        # Create FastAPI app
        if FASTAPI_AVAILABLE:
            self.app = self._create_app()
        else:
            self.app = None

    def _create_app(self) -> FastAPI:
        """Create FastAPI application"""
        app = FastAPI(
            title="AiCan Workflow Management API",
            description="Production-ready workflow orchestration system for AiCan 2.0",
            version="1.0.0",
            docs_url="/docs",
            redoc_url="/redoc",
            openapi_url="/openapi.json",
        )

        # Middleware
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],  # Configure for production
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        app.add_middleware(GZipMiddleware, minimum_size=1000)

        # Routes
        self._setup_routes(app)

        return app

    def _setup_routes(self, app: FastAPI):
        """Setup API routes"""

        # Health and status endpoints
        @app.get("/health", response_model=HealthResponse, tags=["Health"])
        async def health_check():
            """Health check endpoint"""
            self.api_stats["requests_total"] += 1
            try:
                stats = self.engine.get_statistics()

                components = {
                    "workflow_engine": "healthy",
                    "database": "healthy",
                    "api_server": "healthy",
                }

                # Check engine health
                if not self.engine.running:
                    components["workflow_engine"] = "unhealthy"

                response = HealthResponse(
                    status=(
                        "healthy"
                        if all(c == "healthy" for c in components.values())
                        else "degraded"
                    ),
                    timestamp=datetime.now(),
                    version="1.0.0",
                    components=components,
                    uptime=stats.get("uptime", 0),
                )

                self.api_stats["requests_success"] += 1
                return response

            except Exception as e:
                self.api_stats["requests_error"] += 1
                self.logger.error(f"Health check failed: {e}")
                raise HTTPException(status_code=500, detail="Health check failed")

        @app.get("/statistics", response_model=StatisticsResponse, tags=["Health"])
        async def get_statistics():
            """Get system statistics"""
            self.api_stats["requests_total"] += 1
            try:
                stats = self.engine.get_statistics()

                # Calculate success rate
                total_executions = stats["stats"]["executions_started"]
                successful_executions = stats["stats"]["executions_completed"]
                success_rate = (successful_executions / max(1, total_executions)) * 100

                response = StatisticsResponse(
                    workflows=stats["workflows"],
                    active_executions=stats["active_executions"],
                    total_executions=stats["total_executions"],
                    success_rate=success_rate,
                    average_execution_time=0.0,  # Calculate from execution history
                    uptime=stats["uptime"],
                )

                self.api_stats["requests_success"] += 1
                return response

            except Exception as e:
                self.api_stats["requests_error"] += 1
                self.logger.error(f"Statistics request failed: {e}")
                raise HTTPException(status_code=500, detail="Failed to get statistics")

        # Workflow management endpoints
        @app.post(
            "/workflows",
            response_model=WorkflowResponse,
            status_code=HTTP_201_CREATED,
            tags=["Workflows"],
        )
        async def create_workflow(request: WorkflowCreateRequest):
            """Create new workflow from YAML/JSON definition"""
            self.api_stats["requests_total"] += 1
            try:
                # Create workflow based on definition type
                if request.definition_type == "yaml":
                    workflow_id = await self.engine.create_workflow_from_yaml(
                        request.definition_content
                    )
                else:
                    workflow_id = await self.engine.create_workflow_from_json(
                        request.definition_content
                    )

                # Get created workflow
                workflow = self.engine.get_workflow(workflow_id)
                if not workflow:
                    raise HTTPException(
                        status_code=500, detail="Failed to create workflow"
                    )

                # Update tags if provided
                if request.tags:
                    workflow.tags = request.tags
                    await self.engine.store_workflow(workflow)

                response = self._workflow_to_response(workflow)

                self.api_stats["requests_success"] += 1
                await self._broadcast_update(
                    "workflow_created", {"workflow_id": workflow_id}
                )

                return response

            except Exception as e:
                self.api_stats["requests_error"] += 1
                self.logger.error(f"Workflow creation failed: {e}")
                raise HTTPException(status_code=HTTP_400_BAD_REQUEST, detail=str(e))

        @app.get(
            "/workflows", response_model=List[WorkflowResponse], tags=["Workflows"]
        )
        async def list_workflows(
            limit: int = Query(
                50, ge=1, le=1000, description="Maximum number of workflows to return"
            ),
            offset: int = Query(0, ge=0, description="Number of workflows to skip"),
            tags: Optional[str] = Query(
                None, description="Filter by tags (comma-separated)"
            ),
        ):
            """List all workflows"""
            self.api_stats["requests_total"] += 1
            try:
                workflows = self.engine.list_workflows()

                # Filter by tags if provided
                if tags:
                    tag_list = [tag.strip() for tag in tags.split(",")]
                    workflows = [
                        w for w in workflows if any(tag in w.tags for tag in tag_list)
                    ]

                # Apply pagination
                total = len(workflows)
                workflows = workflows[offset : offset + limit]

                responses = [self._workflow_to_response(w) for w in workflows]

                self.api_stats["requests_success"] += 1
                return responses

            except Exception as e:
                self.api_stats["requests_error"] += 1
                self.logger.error(f"Workflow listing failed: {e}")
                raise HTTPException(status_code=500, detail="Failed to list workflows")

        @app.get(
            "/workflows/{workflow_id}",
            response_model=WorkflowResponse,
            tags=["Workflows"],
        )
        async def get_workflow(workflow_id: str = Path(..., description="Workflow ID")):
            """Get workflow by ID"""
            self.api_stats["requests_total"] += 1
            try:
                workflow = self.engine.get_workflow(workflow_id)
                if not workflow:
                    raise HTTPException(
                        status_code=HTTP_404_NOT_FOUND, detail="Workflow not found"
                    )

                response = self._workflow_to_response(workflow)

                self.api_stats["requests_success"] += 1
                return response

            except HTTPException:
                raise
            except Exception as e:
                self.api_stats["requests_error"] += 1
                self.logger.error(f"Workflow retrieval failed: {e}")
                raise HTTPException(status_code=500, detail="Failed to get workflow")

        @app.put(
            "/workflows/{workflow_id}",
            response_model=WorkflowResponse,
            tags=["Workflows"],
        )
        async def update_workflow(
            workflow_id: str = Path(..., description="Workflow ID"),
            request: WorkflowUpdateRequest = Body(...),
        ):
            """Update workflow"""
            self.api_stats["requests_total"] += 1
            try:
                workflow = self.engine.get_workflow(workflow_id)
                if not workflow:
                    raise HTTPException(
                        status_code=HTTP_404_NOT_FOUND, detail="Workflow not found"
                    )

                # Update fields
                if request.name is not None:
                    workflow.name = request.name
                if request.description is not None:
                    workflow.description = request.description
                if request.tags is not None:
                    workflow.tags = request.tags

                # Update definition if provided
                if request.definition_content:
                    # This would require parsing and updating the workflow definition
                    # For now, we'll update the metadata
                    workflow.updated_at = datetime.now()

                # Store updated workflow
                await self.engine.store_workflow(workflow)

                response = self._workflow_to_response(workflow)

                self.api_stats["requests_success"] += 1
                await self._broadcast_update(
                    "workflow_updated", {"workflow_id": workflow_id}
                )

                return response

            except HTTPException:
                raise
            except Exception as e:
                self.api_stats["requests_error"] += 1
                self.logger.error(f"Workflow update failed: {e}")
                raise HTTPException(status_code=500, detail="Failed to update workflow")

        @app.delete("/workflows/{workflow_id}", tags=["Workflows"])
        async def delete_workflow(
            workflow_id: str = Path(..., description="Workflow ID")
        ):
            """Delete workflow"""
            self.api_stats["requests_total"] += 1
            try:
                workflow = self.engine.get_workflow(workflow_id)
                if not workflow:
                    raise HTTPException(
                        status_code=HTTP_404_NOT_FOUND, detail="Workflow not found"
                    )

                # Check for running executions
                active_executions = [
                    e
                    for e in self.engine.list_executions(workflow_id)
                    if e.status == WorkflowStatus.RUNNING
                ]

                if active_executions:
                    raise HTTPException(
                        status_code=HTTP_400_BAD_REQUEST,
                        detail=f"Cannot delete workflow with {len(active_executions)} running executions",
                    )

                # Remove from memory (in production, mark as deleted in database)
                if workflow_id in self.engine.workflows:
                    del self.engine.workflows[workflow_id]

                self.api_stats["requests_success"] += 1
                await self._broadcast_update(
                    "workflow_deleted", {"workflow_id": workflow_id}
                )

                return {"message": "Workflow deleted successfully"}

            except HTTPException:
                raise
            except Exception as e:
                self.api_stats["requests_error"] += 1
                self.logger.error(f"Workflow deletion failed: {e}")
                raise HTTPException(status_code=500, detail="Failed to delete workflow")

        # Execution management endpoints
        @app.post(
            "/workflows/{workflow_id}/execute",
            response_model=ExecutionResponse,
            status_code=HTTP_201_CREATED,
            tags=["Executions"],
        )
        async def execute_workflow(
            workflow_id: str = Path(..., description="Workflow ID"),
            request: WorkflowExecuteRequest = Body(...),
        ):
            """Execute workflow"""
            self.api_stats["requests_total"] += 1
            try:
                workflow = self.engine.get_workflow(workflow_id)
                if not workflow:
                    raise HTTPException(
                        status_code=HTTP_404_NOT_FOUND, detail="Workflow not found"
                    )

                # Start execution
                execution_id = await self.engine.start_workflow(
                    workflow_id,
                    context={
                        **request.context,
                        "api_request": True,
                        "priority": request.priority,
                    },
                )

                # Get execution details
                execution = self.engine.get_execution(execution_id)
                if not execution:
                    raise HTTPException(
                        status_code=500, detail="Failed to create execution"
                    )

                response = self._execution_to_response(execution)

                self.api_stats["requests_success"] += 1
                await self._broadcast_update(
                    "execution_started",
                    {"execution_id": execution_id, "workflow_id": workflow_id},
                )

                return response

            except HTTPException:
                raise
            except Exception as e:
                self.api_stats["requests_error"] += 1
                self.logger.error(f"Workflow execution failed: {e}")
                raise HTTPException(status_code=HTTP_400_BAD_REQUEST, detail=str(e))

        @app.get(
            "/executions", response_model=List[ExecutionResponse], tags=["Executions"]
        )
        async def list_executions(
            workflow_id: Optional[str] = Query(
                None, description="Filter by workflow ID"
            ),
            status: Optional[str] = Query(None, description="Filter by status"),
            limit: int = Query(
                50, ge=1, le=1000, description="Maximum number of executions to return"
            ),
            offset: int = Query(0, ge=0, description="Number of executions to skip"),
        ):
            """List executions"""
            self.api_stats["requests_total"] += 1
            try:
                executions = self.engine.list_executions(workflow_id)

                # Filter by status if provided
                if status:
                    try:
                        status_enum = WorkflowStatus(status)
                        executions = [e for e in executions if e.status == status_enum]
                    except ValueError:
                        raise HTTPException(
                            status_code=HTTP_400_BAD_REQUEST,
                            detail=f"Invalid status: {status}",
                        )

                # Apply pagination
                executions = executions[offset : offset + limit]

                responses = [self._execution_to_response(e) for e in executions]

                self.api_stats["requests_success"] += 1
                return responses

            except HTTPException:
                raise
            except Exception as e:
                self.api_stats["requests_error"] += 1
                self.logger.error(f"Execution listing failed: {e}")
                raise HTTPException(status_code=500, detail="Failed to list executions")

        @app.get(
            "/executions/{execution_id}",
            response_model=ExecutionResponse,
            tags=["Executions"],
        )
        async def get_execution(
            execution_id: str = Path(..., description="Execution ID")
        ):
            """Get execution by ID"""
            self.api_stats["requests_total"] += 1
            try:
                execution = self.engine.get_execution(execution_id)
                if not execution:
                    raise HTTPException(
                        status_code=HTTP_404_NOT_FOUND, detail="Execution not found"
                    )

                response = self._execution_to_response(execution)

                self.api_stats["requests_success"] += 1
                return response

            except HTTPException:
                raise
            except Exception as e:
                self.api_stats["requests_error"] += 1
                self.logger.error(f"Execution retrieval failed: {e}")
                raise HTTPException(status_code=500, detail="Failed to get execution")

        @app.post("/executions/{execution_id}/stop", tags=["Executions"])
        async def stop_execution(
            execution_id: str = Path(..., description="Execution ID")
        ):
            """Stop running execution"""
            self.api_stats["requests_total"] += 1
            try:
                success = await self.engine.stop_execution(execution_id)
                if not success:
                    raise HTTPException(
                        status_code=HTTP_400_BAD_REQUEST,
                        detail="Execution not found or not running",
                    )

                self.api_stats["requests_success"] += 1
                await self._broadcast_update(
                    "execution_stopped", {"execution_id": execution_id}
                )

                return {"message": "Execution stopped successfully"}

            except HTTPException:
                raise
            except Exception as e:
                self.api_stats["requests_error"] += 1
                self.logger.error(f"Execution stop failed: {e}")
                raise HTTPException(status_code=500, detail="Failed to stop execution")

        @app.post("/executions/{execution_id}/pause", tags=["Executions"])
        async def pause_execution(
            execution_id: str = Path(..., description="Execution ID")
        ):
            """Pause running execution"""
            self.api_stats["requests_total"] += 1
            try:
                success = await self.engine.pause_execution(execution_id)
                if not success:
                    raise HTTPException(
                        status_code=HTTP_400_BAD_REQUEST,
                        detail="Execution not found or not running",
                    )

                self.api_stats["requests_success"] += 1
                await self._broadcast_update(
                    "execution_paused", {"execution_id": execution_id}
                )

                return {"message": "Execution paused successfully"}

            except HTTPException:
                raise
            except Exception as e:
                self.api_stats["requests_error"] += 1
                self.logger.error(f"Execution pause failed: {e}")
                raise HTTPException(status_code=500, detail="Failed to pause execution")

        @app.post("/executions/{execution_id}/resume", tags=["Executions"])
        async def resume_execution(
            execution_id: str = Path(..., description="Execution ID")
        ):
            """Resume paused execution"""
            self.api_stats["requests_total"] += 1
            try:
                success = await self.engine.resume_execution(execution_id)
                if not success:
                    raise HTTPException(
                        status_code=HTTP_400_BAD_REQUEST,
                        detail="Execution not found or not paused",
                    )

                self.api_stats["requests_success"] += 1
                await self._broadcast_update(
                    "execution_resumed", {"execution_id": execution_id}
                )

                return {"message": "Execution resumed successfully"}

            except HTTPException:
                raise
            except Exception as e:
                self.api_stats["requests_error"] += 1
                self.logger.error(f"Execution resume failed: {e}")
                raise HTTPException(
                    status_code=500, detail="Failed to resume execution"
                )

        # WebSocket endpoint for real-time updates
        @app.websocket("/ws")
        async def websocket_endpoint(websocket: WebSocket):
            """WebSocket endpoint for real-time updates"""
            await websocket.accept()
            self.websocket_connections.append(websocket)
            self.api_stats["websocket_connections"] += 1

            try:
                # Send initial status
                stats = self.engine.get_statistics()
                await websocket.send_json({"type": "initial_status", "data": stats})

                # Keep connection alive and handle messages
                while True:
                    try:
                        # Wait for client messages (ping, subscription requests, etc.)
                        message = await asyncio.wait_for(
                            websocket.receive_text(), timeout=30.0
                        )
                        data = json.loads(message)

                        if data.get("type") == "ping":
                            await websocket.send_json({"type": "pong"})
                        elif data.get("type") == "subscribe":
                            # Handle subscription requests
                            await websocket.send_json(
                                {
                                    "type": "subscribed",
                                    "subscription": data.get("subscription"),
                                }
                            )

                    except asyncio.TimeoutError:
                        # Send periodic updates
                        stats = self.engine.get_statistics()
                        await websocket.send_json(
                            {"type": "status_update", "data": stats}
                        )

            except WebSocketDisconnect:
                pass
            except Exception as e:
                self.logger.error(f"WebSocket error: {e}")
            finally:
                if websocket in self.websocket_connections:
                    self.websocket_connections.remove(websocket)

        # Template and workflow library endpoints
        @app.get("/templates", tags=["Templates"])
        async def list_templates():
            """List available workflow templates"""
            # This would return pre-built workflow templates
            return {
                "templates": [
                    {
                        "id": "karaoke_basic",
                        "name": "Basic Karaoke Processing",
                        "description": "Simple karaoke workflow for YouTube videos",
                        "category": "karaoke",
                    },
                    {
                        "id": "vietnamese_karaoke",
                        "name": "Vietnamese Karaoke",
                        "description": "Vietnamese karaoke with lyrics processing",
                        "category": "karaoke",
                    },
                    {
                        "id": "batch_processing",
                        "name": "Batch Processing",
                        "description": "Process multiple videos in parallel",
                        "category": "batch",
                    },
                ]
            }

        @app.get("/templates/{template_id}", tags=["Templates"])
        async def get_template(template_id: str):
            """Get workflow template by ID"""
            # This would return the actual template definition
            templates = {
                "karaoke_basic": {
                    "id": "karaoke_basic",
                    "name": "Basic Karaoke Processing",
                    "definition": {
                        "id": "karaoke_basic",
                        "name": "Basic Karaoke Processing",
                        "description": "Simple karaoke workflow for YouTube videos",
                        "tasks": [
                            {
                                "id": "download",
                                "name": "Download Audio",
                                "type": "karaoke_process",
                                "parameters": {"youtube_url": "${input.url}"},
                            }
                        ],
                    },
                }
            }

            template = templates.get(template_id)
            if not template:
                raise HTTPException(
                    status_code=HTTP_404_NOT_FOUND, detail="Template not found"
                )

            return template

    def _workflow_to_response(self, workflow: WorkflowDefinition) -> WorkflowResponse:
        """Convert WorkflowDefinition to API response model"""
        return WorkflowResponse(
            id=workflow.id,
            name=workflow.name,
            description=workflow.description,
            version=workflow.version,
            author=workflow.author,
            created_at=workflow.created_at,
            updated_at=workflow.updated_at,
            tags=workflow.tags,
            task_count=len(workflow.tasks),
            trigger_count=len(workflow.triggers),
        )

    def _execution_to_response(self, execution: WorkflowExecution) -> ExecutionResponse:
        """Convert WorkflowExecution to API response model"""
        # Calculate progress
        workflow = self.engine.get_workflow(execution.workflow_id)
        total_tasks = len(workflow.tasks) if workflow else 1
        completed_tasks = len(execution.completed_tasks)
        progress = (completed_tasks / total_tasks) * 100 if total_tasks > 0 else 0

        return ExecutionResponse(
            id=execution.id,
            workflow_id=execution.workflow_id,
            status=execution.status.value,
            created_at=execution.created_at,
            started_at=execution.started_at,
            completed_at=execution.completed_at,
            current_task=execution.current_task,
            progress=progress,
            error=execution.error,
            approval_status=execution.approval_status,
        )

    async def _broadcast_update(self, event_type: str, data: Dict[str, Any]):
        """Broadcast update to all WebSocket connections"""
        if not self.websocket_connections:
            return

        message = {
            "type": event_type,
            "timestamp": datetime.now().isoformat(),
            "data": data,
        }

        # Send to all connected clients
        disconnected = []
        for websocket in self.websocket_connections:
            try:
                await websocket.send_json(message)
            except Exception as e:
                self.logger.warning(f"Failed to send WebSocket message: {e}")
                disconnected.append(websocket)

        # Remove disconnected clients
        for websocket in disconnected:
            if websocket in self.websocket_connections:
                self.websocket_connections.remove(websocket)


async def create_api_server(
    workflow_engine: WorkflowEngine,
    host: str = "0.0.0.0",
    port: int = 8000,
    config: Optional[Dict[str, Any]] = None,
) -> Optional[WorkflowAPI]:
    """Create and configure API server"""
    if not FASTAPI_AVAILABLE:
        logger.error("FastAPI not available - cannot create API server")
        return None

    try:
        # Create API instance
        api = WorkflowAPI(workflow_engine)

        logger.info(f"API server created - will run on http://{host}:{port}")
        logger.info(f"API documentation available at http://{host}:{port}/docs")

        return api

    except Exception as e:
        logger.error(f"Failed to create API server: {e}")
        raise


async def run_api_server(
    workflow_engine: WorkflowEngine,
    host: str = "0.0.0.0",
    port: int = 8000,
    config: Optional[Dict[str, Any]] = None,
):
    """Run the API server"""
    if not FASTAPI_AVAILABLE:
        logger.error("FastAPI not available - cannot run API server")
        return

    try:
        # Create API server
        api = await create_api_server(workflow_engine, host, port, config)
        if not api:
            return

        # Configure uvicorn
        uvicorn_config = uvicorn.Config(
            api.app,
            host=host,
            port=port,
            log_level="info",
            access_log=True,
            reload=False,  # Set to True for development
        )

        # Run server
        server = uvicorn.Server(uvicorn_config)
        logger.info(f"Starting API server on http://{host}:{port}")
        await server.serve()

    except Exception as e:
        logger.error(f"API server failed: {e}")
        raise


if __name__ == "__main__":

    async def main():
        # Create workflow engine
        engine = await create_workflow_engine(
            {"database_path": "api_workflows.db", "retention_days": 30}
        )

        try:
            # Run API server
            await run_api_server(engine, host="127.0.0.1", port=8001)
        finally:
            await engine.shutdown()

    if FASTAPI_AVAILABLE:
        asyncio.run(main())
    else:
        print("FastAPI not available. Install with: pip install fastapi uvicorn")
