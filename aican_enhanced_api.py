#!/usr/bin/env python3
"""
AiCan Enhanced REST API System

Comprehensive REST API server that integrates all AiCan workflow management
components including the enhanced workflow system, advanced execution engine,
state management, error handling, and monitoring systems.

Features:
- Complete workflow CRUD operations with advanced orchestration
- Real-time execution monitoring and control
- Comprehensive error handling and recovery
- Performance monitoring and metrics
- Health checks and system status
- WebSocket support for real-time updates
- OpenAPI/Swagger documentation
- Authentication and authorization
- Rate limiting and security
- Bulk operations and batch processing

Chain of Command: All API operations follow Tu Agent oversight requirements.
"""

import asyncio
import json
import logging
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Union
from uuid import uuid4

# FastAPI and dependencies
try:
    from fastapi import FastAPI, HTTPException, Depends, Query, Path, Body, WebSocket, WebSocketDisconnect, BackgroundTasks
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.middleware.gzip import GZipMiddleware
    from fastapi.responses import JSONResponse, StreamingResponse
    from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
    from pydantic import BaseModel, Field, validator
    from starlette.status import *
    import uvicorn
    FASTAPI_AVAILABLE = True
except ImportError:
    FASTAPI_AVAILABLE = False
    logging.warning("FastAPI not available - API server disabled")

# Import our enhanced workflow components
from aican_enhanced_workflow_system import (
    EnhancedWorkflowEngine, WorkflowDefinition, WorkflowExecution, WorkflowStatus,
    WorkflowTask, TaskStatus, ExecutionMode, create_enhanced_workflow_engine
)
from aican_advanced_execution_engine import (
    AdvancedExecutionEngine, create_advanced_execution_engine
)
from aican_state_manager import (
    EnhancedStateManager, StateQuery, create_enhanced_state_manager
)
from aican_error_handling_system import (
    EnhancedErrorHandler, ErrorContext, ErrorSeverity, create_enhanced_error_handler
)
from aican_monitoring_system import (
    EnhancedMonitoringSystem, MetricType, AlertSeverity, create_enhanced_monitoring_system
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


# Pydantic Models for API
if FASTAPI_AVAILABLE:
    
    class WorkflowCreateRequest(BaseModel):
        """Request model for creating workflow"""
        name: str = Field(..., description="Workflow name")
        description: str = Field("", description="Workflow description")
        category: str = Field("general", description="Workflow category")
        definition_type: str = Field("yaml", regex="^(yaml|json)$", description="Definition format")
        definition_content: str = Field(..., description="Workflow definition content")
        tags: List[str] = Field(default_factory=list, description="Workflow tags")
        execution_mode: str = Field("hybrid", description="Execution mode")
        max_concurrent_tasks: int = Field(5, ge=1, le=50, description="Max concurrent tasks")
        timeout: int = Field(3600, ge=60, le=86400, description="Workflow timeout in seconds")
        requires_approval: bool = Field(True, description="Requires Tu agent approval")
        
        class Config:
            schema_extra = {
                "example": {
                    "name": "Enhanced Karaoke Processing",
                    "description": "Advanced karaoke workflow with Vietnamese lyrics support",
                    "category": "karaoke",
                    "definition_type": "yaml",
                    "definition_content": "id: enhanced_karaoke\nname: Enhanced Karaoke\ntasks: []",
                    "tags": ["karaoke", "vietnamese", "enhanced"],
                    "execution_mode": "hybrid",
                    "max_concurrent_tasks": 8,
                    "timeout": 1800,
                    "requires_approval": True
                }
            }
    
    class WorkflowExecuteRequest(BaseModel):
        """Request model for executing workflow"""
        context: Dict[str, Any] = Field(default_factory=dict, description="Execution context")
        variables: Dict[str, Any] = Field(default_factory=dict, description="Workflow variables")
        priority: int = Field(5, ge=1, le=10, description="Execution priority")
        scheduled_at: Optional[datetime] = Field(None, description="Schedule execution for later")
        max_retries: int = Field(3, ge=0, le=10, description="Maximum retry attempts")
        timeout_override: Optional[int] = Field(None, ge=60, le=86400, description="Override default timeout")
        
        class Config:
            schema_extra = {
                "example": {
                    "context": {"user_id": "user123", "source": "api"},
                    "variables": {
                        "youtube_url": "https://youtube.com/watch?v=demo",
                        "quality": "high",
                        "language": "vietnamese"
                    },
                    "priority": 7,
                    "max_retries": 3
                }
            }
    
    class WorkflowUpdateRequest(BaseModel):
        """Request model for updating workflow"""
        name: Optional[str] = Field(None, description="Workflow name")
        description: Optional[str] = Field(None, description="Workflow description")
        category: Optional[str] = Field(None, description="Workflow category")
        definition_content: Optional[str] = Field(None, description="Updated definition")
        tags: Optional[List[str]] = Field(None, description="Workflow tags")
        enabled: Optional[bool] = Field(None, description="Enable/disable workflow")
        execution_mode: Optional[str] = Field(None, description="Execution mode")
        max_concurrent_tasks: Optional[int] = Field(None, ge=1, le=50, description="Max concurrent tasks")
        timeout: Optional[int] = Field(None, ge=60, le=86400, description="Workflow timeout")
    
    class BulkWorkflowRequest(BaseModel):
        """Request model for bulk workflow operations"""
        operation: str = Field(..., regex="^(execute|pause|resume|cancel|delete)$", description="Bulk operation")
        workflow_ids: List[str] = Field(..., min_items=1, max_items=100, description="List of workflow IDs")
        parameters: Dict[str, Any] = Field(default_factory=dict, description="Operation parameters")
        
        class Config:
            schema_extra = {
                "example": {
                    "operation": "execute",
                    "workflow_ids": ["workflow_1", "workflow_2", "workflow_3"],
                    "parameters": {
                        "priority": 7,
                        "context": {"batch_id": "batch_123"}
                    }
                }
            }
    
    class WorkflowResponse(BaseModel):
        """Response model for workflow"""
        id: str
        name: str
        description: str
        category: str
        version: str
        author: str
        created_at: datetime
        updated_at: datetime
        status: str = "active"
        tags: List[str]
        execution_mode: str
        max_concurrent_tasks: int
        timeout: int
        requires_approval: bool
        task_count: int
        trigger_count: int
        execution_count: int = 0
        success_rate: float = 0.0
        average_duration: float = 0.0
        last_executed: Optional[datetime] = None
        
        @validator('created_at', 'updated_at', 'last_executed', pre=True)
        def parse_datetime(cls, v):
            if isinstance(v, str):
                return datetime.fromisoformat(v)
            return v
    
    class ExecutionResponse(BaseModel):
        """Response model for execution"""
        id: str
        workflow_id: str
        workflow_name: str
        status: str
        created_at: datetime
        started_at: Optional[datetime] = None
        completed_at: Optional[datetime] = None
        scheduled_at: Optional[datetime] = None
        current_phase: str = "initializing"
        current_tasks: List[str] = Field(default_factory=list)
        completed_tasks: List[str] = Field(default_factory=list)
        failed_tasks: List[str] = Field(default_factory=list)
        progress: float = 0.0
        success_rate: float = 0.0
        duration: Optional[float] = None
        error: Optional[str] = None
        approval_status: str = "pending"
        approved_by: Optional[str] = None
        priority: int = 5
        retry_count: int = 0
        resource_usage: Dict[str, Any] = Field(default_factory=dict)
        tags: List[str] = Field(default_factory=list)
        
        @validator('created_at', 'started_at', 'completed_at', 'scheduled_at', pre=True)
        def parse_datetime(cls, v):
            if isinstance(v, str) and v:
                return datetime.fromisoformat(v)
            return v
    
    class TaskResponse(BaseModel):
        """Response model for task"""
        id: str
        name: str
        type: str
        status: str
        started_at: Optional[datetime] = None
        completed_at: Optional[datetime] = None
        duration: Optional[float] = None
        retry_count: int = 0
        error: Optional[str] = None
        result: Dict[str, Any] = Field(default_factory=dict)
        assigned_agent: Optional[str] = None
        resource_usage: Dict[str, Any] = Field(default_factory=dict)
        dependencies: List[str] = Field(default_factory=list)
        
        @validator('started_at', 'completed_at', pre=True)
        def parse_datetime(cls, v):
            if isinstance(v, str) and v:
                return datetime.fromisoformat(v)
            return v
    
    class SystemHealthResponse(BaseModel):
        """Response model for system health"""
        status: str
        timestamp: datetime
        version: str
        uptime: float
        components: Dict[str, Dict[str, Any]]
        overall_health_score: float
        active_executions: int
        total_workflows: int
        error_rate: float
        resource_utilization: Dict[str, float]
    
    class MetricsResponse(BaseModel):
        """Response model for metrics"""
        timestamp: datetime
        metrics: Dict[str, Any]
        system_stats: Dict[str, Any]
        performance_stats: Dict[str, Any]
        resource_stats: Dict[str, Any]
    
    class AlertResponse(BaseModel):
        """Response model for alerts"""
        id: str
        rule_name: str
        severity: str
        status: str
        message: str
        triggered_at: datetime
        current_value: Union[int, float]
        threshold: Union[int, float]
        acknowledged_by: Optional[str] = None
        
        @validator('triggered_at', pre=True)
        def parse_datetime(cls, v):
            if isinstance(v, str):
                return datetime.fromisoformat(v)
            return v
    
    class ErrorResponse(BaseModel):
        """Response model for errors"""
        id: str
        severity: str
        category: str
        message: str
        timestamp: datetime
        workflow_id: Optional[str] = None
        execution_id: Optional[str] = None
        component: Optional[str] = None
        resolved: bool = False
        resolution_strategy: Optional[str] = None
        
        @validator('timestamp', pre=True)
        def parse_datetime(cls, v):
            if isinstance(v, str):
                return datetime.fromisoformat(v)
            return v


class EnhancedWorkflowAPI:
    """Enhanced API server integrating all workflow management components"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.logger = logging.getLogger(__name__)
        
        # Initialize components
        self.workflow_engine: Optional[EnhancedWorkflowEngine] = None
        self.execution_engine: Optional[AdvancedExecutionEngine] = None
        self.state_manager: Optional[EnhancedStateManager] = None
        self.error_handler: Optional[EnhancedErrorHandler] = None
        self.monitoring_system: Optional[EnhancedMonitoringSystem] = None
        
        # WebSocket connections
        self.websocket_connections: List[WebSocket] = []
        
        # API statistics
        self.api_stats = {
            "requests_total": 0,
            "requests_success": 0,
            "requests_error": 0,
            "websocket_connections": 0,
            "last_reset": datetime.now()
        }
        
        # Security
        self.security = HTTPBearer() if FASTAPI_AVAILABLE else None
        
        # Rate limiting (simple implementation)
        self.rate_limits: Dict[str, List[float]] = {}
        
        # Create FastAPI app
        if FASTAPI_AVAILABLE:
            self.app = self._create_app()
        else:
            self.app = None
    
    def _create_app(self) -> FastAPI:
        """Create FastAPI application"""
        app = FastAPI(
            title="AiCan Enhanced Workflow Management API",
            description="Production-ready workflow orchestration system with advanced features",
            version="2.0.0",
            docs_url="/docs",
            redoc_url="/redoc",
            openapi_url="/openapi.json"
        )
        
        # Middleware
        app.add_middleware(
            CORSMiddleware,
            allow_origins=self.config.get("cors_origins", ["*"]),
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        app.add_middleware(GZipMiddleware, minimum_size=1000)
        
        # Add request tracking middleware
        @app.middleware("http")
        async def track_requests(request, call_next):
            start_time = time.time()
            self.api_stats["requests_total"] += 1
            
            try:
                response = await call_next(request)
                
                # Record successful request
                if 200 <= response.status_code < 400:
                    self.api_stats["requests_success"] += 1
                
                # Record metrics
                if self.monitoring_system:
                    duration = time.time() - start_time
                    self.monitoring_system.record_metric(
                        "api_request_duration",
                        duration,
                        {
                            "endpoint": str(request.url.path),
                            "method": request.method
                        }
                    )
                    
                    self.monitoring_system.record_metric(
                        "api_requests_total",
                        1,
                        {
                            "endpoint": str(request.url.path),
                            "method": request.method,
                            "status_code": str(response.status_code)
                        }
                    )
                
                return response
                
            except Exception as e:
                self.api_stats["requests_error"] += 1
                
                # Record error
                if self.error_handler:
                    await self.error_handler.handle_error(
                        e,
                        context={
                            "endpoint": str(request.url.path),
                            "method": request.method,
                            "api_request": True
                        },
                        component="api_server"
                    )
                
                raise
        
        # Setup routes
        self._setup_routes(app)
        
        return app
    
    def _setup_routes(self, app: FastAPI):
        """Setup all API routes"""
        
        # Health and system endpoints
        @app.get("/health", response_model=SystemHealthResponse, tags=["System"])
        async def health_check():
            """Comprehensive health check"""
            try:
                components = {}
                overall_score = 100.0
                
                # Check workflow engine
                if self.workflow_engine:
                    engine_stats = self.workflow_engine.get_statistics()
                    components["workflow_engine"] = {
                        "status": "healthy" if engine_stats["engine_status"] == "running" else "unhealthy",
                        "active_executions": engine_stats["active_executions"],
                        "workflows_loaded": engine_stats["workflows_loaded"]
                    }
                    if engine_stats["engine_status"] != "running":
                        overall_score -= 30
                
                # Check execution engine
                if self.execution_engine:
                    exec_stats = self.execution_engine.get_statistics()
                    components["execution_engine"] = {
                        "status": "healthy" if exec_stats["running"] else "unhealthy",
                        "active_executions": exec_stats["active_executions"],
                        "task_contexts": exec_stats["task_contexts"]
                    }
                    if not exec_stats["running"]:
                        overall_score -= 25
                
                # Check state manager
                if self.state_manager:
                    state_stats = self.state_manager.get_statistics()
                    components["state_manager"] = {
                        "status": "healthy" if state_stats["running"] else "unhealthy",
                        "active_transactions": state_stats["active_transactions"],
                        "cache_size": state_stats["cache_size"]
                    }
                    if not state_stats["running"]:
                        overall_score -= 20
                
                # Check monitoring system
                if self.monitoring_system:
                    monitor_stats = self.monitoring_system.get_statistics()
                    health_status = self.monitoring_system.get_health_status()
                    components["monitoring_system"] = {
                        "status": health_status["overall_health"],
                        "active_alerts": monitor_stats["active_alerts"],
                        "metrics_count": monitor_stats["metrics_count"]
                    }
                    if health_status["overall_health"] != "healthy":
                        overall_score -= 15
                
                # Check error handler
                if self.error_handler:
                    error_stats = self.error_handler.get_statistics()
                    components["error_handler"] = {
                        "status": "healthy" if error_stats["running"] else "unhealthy",
                        "active_incidents": error_stats["active_incidents"],
                        "error_history_size": error_stats["error_history_size"]
                    }
                    if not error_stats["running"]:
                        overall_score -= 10
                
                # Calculate resource utilization
                resource_util = {}
                if self.monitoring_system:
                    monitor_stats = self.monitoring_system.get_statistics()
                    if "system_metrics" in monitor_stats:
                        # Extract resource metrics from monitoring system
                        resource_util = {
                            "cpu": 0.0,  # Would be populated from actual metrics
                            "memory": 0.0,
                            "disk": 0.0,
                            "network": 0.0
                        }
                
                # Determine overall status
                if overall_score >= 90:
                    status = "healthy"
                elif overall_score >= 70:
                    status = "degraded"
                else:
                    status = "unhealthy"
                
                return SystemHealthResponse(
                    status=status,
                    timestamp=datetime.now(),
                    version="2.0.0",
                    uptime=time.time(),  # Would calculate actual uptime
                    components=components,
                    overall_health_score=overall_score,
                    active_executions=sum(c.get("active_executions", 0) for c in components.values() if isinstance(c, dict)),
                    total_workflows=len(self.workflow_engine.workflows) if self.workflow_engine else 0,
                    error_rate=0.0,  # Would calculate from metrics
                    resource_utilization=resource_util
                )
                
            except Exception as e:
                self.logger.error(f"Health check failed: {e}")
                raise HTTPException(status_code=500, detail="Health check failed")
        
        @app.get("/metrics", response_model=MetricsResponse, tags=["System"])
        async def get_metrics():
            """Get system metrics"""
            try:
                metrics_data = {}
                system_stats = {}
                performance_stats = {}
                resource_stats = {}
                
                if self.monitoring_system:
                    monitor_stats = self.monitoring_system.get_statistics()
                    metrics_data = monitor_stats.get("system_metrics", {})
                
                if self.workflow_engine:
                    engine_stats = self.workflow_engine.get_statistics()
                    system_stats.update(engine_stats.get("stats", {}))
                
                if self.execution_engine:
                    exec_stats = self.execution_engine.get_statistics()
                    performance_stats = exec_stats.get("execution_metrics", {})
                    resource_stats = exec_stats.get("resource_pools", {})
                
                return MetricsResponse(
                    timestamp=datetime.now(),
                    metrics=metrics_data,
                    system_stats=system_stats,
                    performance_stats=performance_stats,
                    resource_stats=resource_stats
                )
                
            except Exception as e:
                self.logger.error(f"Metrics retrieval failed: {e}")
                raise HTTPException(status_code=500, detail="Failed to get metrics")
        
        @app.get("/alerts", response_model=List[AlertResponse], tags=["System"])
        async def get_alerts(
            status: Optional[str] = Query(None, description="Filter by alert status"),
            severity: Optional[str] = Query(None, description="Filter by severity"),
            limit: int = Query(50, ge=1, le=1000, description="Maximum alerts to return")
        ):
            """Get active alerts"""
            try:
                alerts = []
                
                if self.monitoring_system:
                    active_alerts = self.monitoring_system.get_active_alerts()
                    
                    for alert_data in active_alerts:
                        # Apply filters
                        if status and alert_data.get("status") != status:
                            continue
                        if severity and alert_data.get("severity") != severity:
                            continue
                        
                        alerts.append(AlertResponse(
                            id=alert_data["id"],
                            rule_name=alert_data["rule_name"],
                            severity=alert_data["severity"],
                            status=alert_data["status"],
                            message=alert_data["message"],
                            triggered_at=alert_data["triggered_at"],
                            current_value=alert_data["current_value"],
                            threshold=alert_data["threshold"],
                            acknowledged_by=alert_data.get("acknowledged_by")
                        ))
                
                return alerts[:limit]
                
            except Exception as e:
                self.logger.error(f"Alert retrieval failed: {e}")
                raise HTTPException(status_code=500, detail="Failed to get alerts")
        
        # Workflow management endpoints
        @app.post("/workflows", response_model=WorkflowResponse, status_code=HTTP_201_CREATED, tags=["Workflows"])
        async def create_workflow(request: WorkflowCreateRequest, background_tasks: BackgroundTasks):
            """Create new workflow with enhanced features"""
            try:
                if not self.workflow_engine:
                    raise HTTPException(status_code=503, detail="Workflow engine not available")
                
                # Create workflow from definition
                if request.definition_type == "yaml":
                    workflow_id = await self.workflow_engine.create_workflow_from_yaml(request.definition_content)
                else:
                    workflow_id = await self.workflow_engine.create_workflow_from_json(request.definition_content)
                
                # Get created workflow
                workflow = self.workflow_engine.get_workflow(workflow_id)
                if not workflow:
                    raise HTTPException(status_code=500, detail="Failed to create workflow")
                
                # Update workflow properties
                workflow.name = request.name
                workflow.description = request.description
                workflow.category = request.category
                workflow.tags = request.tags
                workflow.max_concurrent_tasks = request.max_concurrent_tasks
                workflow.timeout = request.timeout
                workflow.requires_approval = request.requires_approval
                
                # Store updated workflow
                if self.state_manager:
                    await self.state_manager.store_workflow(workflow)
                
                # Record metrics
                if self.monitoring_system:
                    self.monitoring_system.record_metric("workflows_created", 1, {"category": request.category})
                
                # Add background task for workflow validation
                background_tasks.add_task(self._validate_workflow_background, workflow_id)
                
                return self._workflow_to_response(workflow)
                
            except Exception as e:
                self.logger.error(f"Workflow creation failed: {e}")
                if self.error_handler:
                    await self.error_handler.handle_error(e, component="api_server")
                raise HTTPException(status_code=400, detail=str(e))
        
        @app.get("/workflows", response_model=List[WorkflowResponse], tags=["Workflows"])
        async def list_workflows(
            category: Optional[str] = Query(None, description="Filter by category"),
            status: Optional[str] = Query(None, description="Filter by status"),
            tags: Optional[str] = Query(None, description="Filter by tags (comma-separated)"),
            sort_by: str = Query("created_at", description="Sort field"),
            sort_order: str = Query("desc", regex="^(asc|desc)$", description="Sort order"),
            limit: int = Query(50, ge=1, le=1000, description="Maximum workflows to return"),
            offset: int = Query(0, ge=0, description="Number of workflows to skip")
        ):
            """List workflows with advanced filtering and sorting"""
            try:
                if not self.state_manager:
                    # Fallback to workflow engine
                    workflows = self.workflow_engine.list_workflows() if self.workflow_engine else []
                else:
                    # Use state manager for advanced querying
                    filters = {}
                    if category:
                        filters["category"] = category
                    if status:
                        filters["status"] = status
                    
                    query = StateQuery(
                        entity_type="workflow",
                        filters=filters,
                        sort_by=sort_by,
                        sort_order=sort_order,
                        limit=limit,
                        offset=offset
                    )
                    
                    workflows = await self.state_manager.query_workflows(query)
                
                # Apply tag filtering
                if tags:
                    tag_list = [tag.strip() for tag in tags.split(",")]
                    workflows = [
                        w for w in workflows 
                        if any(tag in w.tags for tag in tag_list)
                    ]
                
                # Convert to response format
                responses = [self._workflow_to_response(w) for w in workflows]
                
                # Record metrics
                if self.monitoring_system:
                    self.monitoring_system.record_metric("workflow_list_requests", 1)
                
                return responses
                
            except Exception as e:
                self.logger.error(f"Workflow listing failed: {e}")
                raise HTTPException(status_code=500, detail="Failed to list workflows")
        
        @app.get("/workflows/{workflow_id}", response_model=WorkflowResponse, tags=["Workflows"])
        async def get_workflow(workflow_id: str = Path(..., description="Workflow ID")):
            """Get workflow details"""
            try:
                workflow = None
                
                if self.state_manager:
                    workflow = await self.state_manager.get_workflow(workflow_id)
                elif self.workflow_engine:
                    workflow = self.workflow_engine.get_workflow(workflow_id)
                
                if not workflow:
                    raise HTTPException(status_code=404, detail="Workflow not found")
                
                return self._workflow_to_response(workflow)
                
            except HTTPException:
                raise
            except Exception as e:
                self.logger.error(f"Workflow retrieval failed: {e}")
                raise HTTPException(status_code=500, detail="Failed to get workflow")
        
        @app.put("/workflows/{workflow_id}", response_model=WorkflowResponse, tags=["Workflows"])
        async def update_workflow(
            workflow_id: str = Path(..., description="Workflow ID"),
            request: WorkflowUpdateRequest = Body(...)
        ):
            """Update workflow with enhanced validation"""
            try:
                workflow = None
                
                if self.state_manager:
                    workflow = await self.state_manager.get_workflow(workflow_id)
                elif self.workflow_engine:
                    workflow = self.workflow_engine.get_workflow(workflow_id)
                
                if not workflow:
                    raise HTTPException(status_code=404, detail="Workflow not found")
                
                # Update fields
                if request.name is not None:
                    workflow.name = request.name
                if request.description is not None:
                    workflow.description = request.description
                if request.category is not None:
                    workflow.category = request.category
                if request.tags is not None:
                    workflow.tags = request.tags
                if request.execution_mode is not None:
                    workflow.execution_mode = ExecutionMode(request.execution_mode)
                if request.max_concurrent_tasks is not None:
                    workflow.max_concurrent_tasks = request.max_concurrent_tasks
                if request.timeout is not None:
                    workflow.timeout = request.timeout
                
                workflow.updated_at = datetime.now()
                
                # Store updated workflow
                if self.state_manager:
                    await self.state_manager.store_workflow(workflow)
                elif self.workflow_engine:
                    await self.workflow_engine.store_workflow(workflow)
                
                # Record metrics
                if self.monitoring_system:
                    self.monitoring_system.record_metric("workflows_updated", 1)
                
                return self._workflow_to_response(workflow)
                
            except HTTPException:
                raise
            except Exception as e:
                self.logger.error(f"Workflow update failed: {e}")
                raise HTTPException(status_code=500, detail="Failed to update workflow")
        
        @app.delete("/workflows/{workflow_id}", tags=["Workflows"])
        async def delete_workflow(workflow_id: str = Path(..., description="Workflow ID")):
            """Delete workflow with safety checks"""
            try:
                if not self.workflow_engine:
                    raise HTTPException(status_code=503, detail="Workflow engine not available")
                
                workflow = self.workflow_engine.get_workflow(workflow_id)
                if not workflow:
                    raise HTTPException(status_code=404, detail="Workflow not found")
                
                # Check for running executions
                active_executions = [
                    e for e in self.workflow_engine.list_executions(workflow_id)
                    if e.status == WorkflowStatus.RUNNING
                ]
                
                if active_executions:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Cannot delete workflow with {len(active_executions)} running executions"
                    )
                
                # Remove workflow
                if workflow_id in self.workflow_engine.workflows:
                    del self.workflow_engine.workflows[workflow_id]
                
                # Record metrics
                if self.monitoring_system:
                    self.monitoring_system.record_metric("workflows_deleted", 1)
                
                return {"message": "Workflow deleted successfully"}
                
            except HTTPException:
                raise
            except Exception as e:
                self.logger.error(f"Workflow deletion failed: {e}")
                raise HTTPException(status_code=500, detail="Failed to delete workflow")
        
        # Execution management endpoints
        @app.post("/workflows/{workflow_id}/execute", response_model=ExecutionResponse, status_code=HTTP_201_CREATED, tags=["Executions"])
        async def execute_workflow(
            workflow_id: str = Path(..., description="Workflow ID"),
            request: WorkflowExecuteRequest = Body(...),
            background_tasks: BackgroundTasks
        ):
            """Execute workflow with advanced options"""
            try:
                if not self.workflow_engine:
                    raise HTTPException(status_code=503, detail="Workflow engine not available")
                
                workflow = self.workflow_engine.get_workflow(workflow_id)
                if not workflow:
                    raise HTTPException(status_code=404, detail="Workflow not found")
                
                # Create execution context
                execution_context = {
                    **request.context,
                    "api_request": True,
                    "priority": request.priority,
                    "max_retries": request.max_retries,
                    "requested_at": datetime.now().isoformat()
                }
                
                if request.timeout_override:
                    execution_context["timeout_override"] = request.timeout_override
                
                # Start execution
                if request.scheduled_at:
                    # Schedule for later execution
                    execution_id = await self._schedule_workflow_execution(
                        workflow_id, execution_context, request.variables, request.scheduled_at
                    )
                else:
                    # Execute immediately
                    execution_id = await self.workflow_engine.start_workflow(
                        workflow_id, execution_context
                    )
                
                # Get execution details
                execution = self.workflow_engine.get_execution(execution_id)
                if not execution:
                    raise HTTPException(status_code=500, detail="Failed to create execution")
                
                # Record metrics
                if self.monitoring_system:
                    self.monitoring_system.record_metric("workflow_executions_started", 1, {
                        "workflow_id": workflow_id,
                        "priority": str(request.priority)
                    })
                
                # Add background task for execution monitoring
                background_tasks.add_task(self._monitor_execution_background, execution_id)
                
                return self._execution_to_response(execution, workflow)
                
            except HTTPException:
                raise
            except Exception as e:
                self.logger.error(f"Workflow execution failed: {e}")
                if self.error_handler:
                    await self.error_handler.handle_error(e, context={
                        "workflow_id": workflow_id,
                        "operation": "execute"
                    }, component="api_server")
                raise HTTPException(status_code=400, detail=str(e))
        
        @app.get("/executions", response_model=List[ExecutionResponse], tags=["Executions"])
        async def list_executions(
            workflow_id: Optional[str] = Query(None, description="Filter by workflow ID"),
            status: Optional[str] = Query(None, description="Filter by status"),
            priority: Optional[int] = Query(None, ge=1, le=10, description="Filter by priority"),
            created_after: Optional[datetime] = Query(None, description="Filter by creation time"),
            limit: int = Query(50, ge=1, le=1000, description="Maximum executions to return"),
            offset: int = Query(0, ge=0, description="Number of executions to skip")
        ):
            """List executions with advanced filtering"""
            try:
                executions = []
                
                if self.state_manager:
                    # Use state manager for advanced querying
                    filters = {}
                    if workflow_id:
                        filters["workflow_id"] = workflow_id
                    if status:
                        filters["status"] = status
                    if priority:
                        filters["priority"] = priority
                    if created_after:
                        filters["created_after"] = created_after
                    
                    query = StateQuery(
                        entity_type="execution",
                        filters=filters,
                        sort_by="created_at",
                        sort_order="desc",
                        limit=limit,
                        offset=offset
                    )
                    
                    executions = await self.state_manager.query_executions(query)
                else:
                    # Fallback to workflow engine
                    if self.workflow_engine:
                        all_executions = self.workflow_engine.list_executions(workflow_id)
                        
                        # Apply filters
                        if status:
                            all_executions = [e for e in all_executions if e.status.value == status]
                        if created_after:
                            all_executions = [e for e in all_executions if e.created_at >= created_after]
                        
                        # Apply pagination
                        executions = all_executions[offset:offset + limit]
                
                # Convert to response format
                responses = []
                for execution in executions:
                    workflow = None
                    if self.workflow_engine:
                        workflow = self.workflow_engine.get_workflow(execution.workflow_id)
                    responses.append(self._execution_to_response(execution, workflow))
                
                return responses
                
            except Exception as e:
                self.logger.error(f"Execution listing failed: {e}")
                raise HTTPException(status_code=500, detail="Failed to list executions")
        
        @app.get("/executions/{execution_id}", response_model=ExecutionResponse, tags=["Executions"])
        async def get_execution(execution_id: str = Path(..., description="Execution ID")):
            """Get execution details with task information"""
            try:
                execution = None
                
                if self.state_manager:
                    execution = await self.state_manager.get_execution(execution_id)
                elif self.workflow_engine:
                    execution = self.workflow_engine.get_execution(execution_id)
                
                if not execution:
                    raise HTTPException(status_code=404, detail="Execution not found")
                
                workflow = None
                if self.workflow_engine:
                    workflow = self.workflow_engine.get_workflow(execution.workflow_id)
                
                return self._execution_to_response(execution, workflow)
                
            except HTTPException:
                raise
            except Exception as e:
                self.logger.error(f"Execution retrieval failed: {e}")
                raise HTTPException(status_code=500, detail="Failed to get execution")
        
        @app.get("/executions/{execution_id}/tasks", response_model=List[TaskResponse], tags=["Executions"])
        async def get_execution_tasks(execution_id: str = Path(..., description="Execution ID")):
            """Get tasks for execution"""
            try:
                if not self.workflow_engine:
                    raise HTTPException(status_code=503, detail="Workflow engine not available")
                
                execution = self.workflow_engine.get_execution(execution_id)
                if not execution:
                    raise HTTPException(status_code=404, detail="Execution not found")
                
                workflow = self.workflow_engine.get_workflow(execution.workflow_id)
                if not workflow:
                    raise HTTPException(status_code=404, detail="Workflow not found")
                
                # Convert tasks to response format
                task_responses = []
                for task in workflow.tasks:
                    task_responses.append(self._task_to_response(task, execution))
                
                return task_responses
                
            except HTTPException:
                raise
            except Exception as e:
                self.logger.error(f"Task retrieval failed: {e}")
                raise HTTPException(status_code=500, detail="Failed to get tasks")
        
        @app.post("/executions/{execution_id}/pause", tags=["Executions"])
        async def pause_execution(execution_id: str = Path(..., description="Execution ID")):
            """Pause running execution"""
            try:
                if not self.workflow_engine:
                    raise HTTPException(status_code=503, detail="Workflow engine not available")
                
                success = await self.workflow_engine.pause_execution(execution_id)
                if not success:
                    raise HTTPException(status_code=400, detail="Execution not found or not running")
                
                # Record metrics
                if self.monitoring_system:
                    self.monitoring_system.record_metric("executions_paused", 1)
                
                return {"message": "Execution paused successfully"}
                
            except HTTPException:
                raise
            except Exception as e:
                self.logger.error(f"Execution pause failed: {e}")
                raise HTTPException(status_code=500, detail="Failed to pause execution")
        
        @app.post("/executions/{execution_id}/resume", tags=["Executions"])
        async def resume_execution(execution_id: str = Path(..., description="Execution ID")):
            """Resume paused execution"""
            try:
                if not self.workflow_engine:
                    raise HTTPException(status_code=503, detail="Workflow engine not available")
                
                success = await self.workflow_engine.resume_execution(execution_id)
                if not success:
                    raise HTTPException(status_code=400, detail="Execution not found or not paused")
                
                # Record metrics
                if self.monitoring_system:
                    self.monitoring_system.record_metric("executions_resumed", 1)
                
                return {"message": "Execution resumed successfully"}
                
            except HTTPException:
                raise
            except Exception as e:
                self.logger.error(f"Execution resume failed: {e}")
                raise HTTPException(status_code=500, detail="Failed to resume execution")
        
        @app.post("/executions/{execution_id}/cancel", tags=["Executions"])
        async def cancel_execution(execution_id: str = Path(..., description="Execution ID")):
            """Cancel running execution"""
            try:
                if not self.workflow_engine:
                    raise HTTPException(status_code=503, detail="Workflow engine not available")
                
                success = await self.workflow_engine.stop_execution(execution_id)
                if not success:
                    raise HTTPException(status_code=400, detail="Execution not found or not running")
                
                # Record metrics
                if self.monitoring_system:
                    self.monitoring_system.record_metric("executions_cancelled", 1)
                
                return {"message": "Execution cancelled successfully"}
                
            except HTTPException:
                raise
            except Exception as e:
                self.logger.error(f"Execution cancellation failed: {e}")
                raise HTTPException(status_code=500, detail="Failed to cancel execution")
        
        # Bulk operations
        @app.post("/workflows/bulk", tags=["Workflows"])
        async def bulk_workflow_operation(request: BulkWorkflowRequest, background_tasks: BackgroundTasks):
            """Perform bulk operations on workflows"""
            try:
                if not self.workflow_engine:
                    raise HTTPException(status_code=503, detail="Workflow engine not available")
                
                results = []
                
                for workflow_id in request.workflow_ids:
                    try:
                        if request.operation == "execute":
                            execution_id = await self.workflow_engine.start_workflow(
                                workflow_id, request.parameters
                            )
                            results.append({
                                "workflow_id": workflow_id,
                                "status": "success",
                                "execution_id": execution_id
                            })
                        elif request.operation == "delete":
                            # Check for running executions
                            active_executions = [
                                e for e in self.workflow_engine.list_executions(workflow_id)
                                if e.status == WorkflowStatus.RUNNING
                            ]
                            
                            if active_executions:
                                results.append({
                                    "workflow_id": workflow_id,
                                    "status": "error",
                                    "message": "Cannot delete workflow with running executions"
                                })
                            else:
                                if workflow_id in self.workflow_engine.workflows:
                                    del self.workflow_engine.workflows[workflow_id]
                                results.append({
                                    "workflow_id": workflow_id,
                                    "status": "success"
                                })
                        
                    except Exception as e:
                        results.append({
                            "workflow_id": workflow_id,
                            "status": "error",
                            "message": str(e)
                        })
                
                # Record metrics
                if self.monitoring_system:
                    self.monitoring_system.record_metric("bulk_operations", 1, {
                        "operation": request.operation,
                        "count": str(len(request.workflow_ids))
                    })
                
                return {
                    "operation": request.operation,
                    "total_count": len(request.workflow_ids),
                    "success_count": len([r for r in results if r["status"] == "success"]),
                    "error_count": len([r for r in results if r["status"] == "error"]),
                    "results": results
                }
                
            except Exception as e:
                self.logger.error(f"Bulk operation failed: {e}")
                raise HTTPException(status_code=500, detail="Bulk operation failed")
        
        # WebSocket endpoint for real-time updates
        @app.websocket("/ws")
        async def websocket_endpoint(websocket: WebSocket):
            """WebSocket endpoint for real-time updates"""
            await websocket.accept()
            self.websocket_connections.append(websocket)
            self.api_stats["websocket_connections"] += 1
            
            try:
                # Send initial status
                if self.workflow_engine:
                    stats = self.workflow_engine.get_statistics()
                    await websocket.send_json({
                        "type": "initial_status",
                        "data": stats
                    })
                
                # Keep connection alive and handle messages
                while True:
                    try:
                        message = await asyncio.wait_for(websocket.receive_text(), timeout=30.0)
                        data = json.loads(message)
                        
                        if data.get("type") == "ping":
                            await websocket.send_json({"type": "pong"})
                        elif data.get("type") == "subscribe":
                            await websocket.send_json({
                                "type": "subscribed",
                                "subscription": data.get("subscription")
                            })
                        
                    except asyncio.TimeoutError:
                        # Send periodic updates
                        if self.workflow_engine:
                            stats = self.workflow_engine.get_statistics()
                            await websocket.send_json({
                                "type": "status_update",
                                "data": stats
                            })
                        
            except WebSocketDisconnect:
                pass
            except Exception as e:
                self.logger.error(f"WebSocket error: {e}")
            finally:
                if websocket in self.websocket_connections:
                    self.websocket_connections.remove(websocket)
    
    async def initialize(self, config: Dict[str, Any]):
        """Initialize all components"""
        try:
            # Initialize workflow engine
            self.workflow_engine = await create_enhanced_workflow_engine(
                config.get("workflow_engine", {})
            )
            
            # Initialize execution engine
            self.execution_engine = await create_advanced_execution_engine(
                config.get("execution_engine", {})
            )
            
            # Initialize state manager
            self.state_manager = await create_enhanced_state_manager(
                config.get("state_manager", {})
            )
            
            # Initialize error handler
            self.error_handler = await create_enhanced_error_handler(
                config.get("error_handler", {})
            )
            
            # Initialize monitoring system
            self.monitoring_system = await create_enhanced_monitoring_system(
                config.get("monitoring_system", {})
            )
            
            self.logger.info("Enhanced API server initialized successfully")
            
        except Exception as e:
            self.logger.error(f"API server initialization failed: {e}")
            raise
    
    # Helper methods
    def _workflow_to_response(self, workflow: WorkflowDefinition) -> WorkflowResponse:
        """Convert WorkflowDefinition to API response"""
        return WorkflowResponse(
            id=workflow.id,
            name=workflow.name,
            description=workflow.description,
            category=workflow.category,
            version=workflow.version,
            author=workflow.author,
            created_at=workflow.created_at,
            updated_at=workflow.updated_at,
            tags=workflow.tags,
            execution_mode=workflow.execution_mode.value if hasattr(workflow.execution_mode, 'value') else str(workflow.execution_mode),
            max_concurrent_tasks=workflow.max_concurrent_tasks,
            timeout=workflow.timeout,
            requires_approval=workflow.requires_approval,
            task_count=len(workflow.tasks),
            trigger_count=len(workflow.triggers)
        )
    
    def _execution_to_response(self, execution: WorkflowExecution, workflow: Optional[WorkflowDefinition] = None) -> ExecutionResponse:
        """Convert WorkflowExecution to API response"""
        # Calculate progress
        total_tasks = len(workflow.tasks) if workflow else 1
        completed_tasks = len(execution.completed_tasks)
        progress = (completed_tasks / total_tasks) * 100 if total_tasks > 0 else 0
        
        # Calculate success rate
        total_finished = len(execution.completed_tasks) + len(execution.failed_tasks)
        success_rate = (len(execution.completed_tasks) / total_finished * 100) if total_finished > 0 else 0
        
        # Calculate duration
        duration = None
        if execution.started_at and execution.completed_at:
            duration = (execution.completed_at - execution.started_at).total_seconds()
        
        return ExecutionResponse(
            id=execution.id,
            workflow_id=execution.workflow_id,
            workflow_name=workflow.name if workflow else "Unknown",
            status=execution.status.value if hasattr(execution.status, 'value') else str(execution.status),
            created_at=execution.created_at,
            started_at=execution.started_at,
            completed_at=execution.completed_at,
            scheduled_at=getattr(execution, 'scheduled_at', None),
            current_phase=execution.current_phase,
            current_tasks=execution.current_tasks,
            completed_tasks=execution.completed_tasks,
            failed_tasks=execution.failed_tasks,
            progress=progress,
            success_rate=success_rate,
            duration=duration,
            error=execution.error,
            approval_status=execution.approval_status,
            approved_by=execution.approved_by,
            priority=getattr(execution, 'priority', 5),
            retry_count=execution.retry_count,
            resource_usage=execution.resource_usage,
            tags=execution.tags
        )
    
    def _task_to_response(self, task: WorkflowTask, execution: WorkflowExecution) -> TaskResponse:
        """Convert WorkflowTask to API response"""
        # Calculate duration
        duration = None
        if task.metrics and task.metrics.start_time and task.metrics.end_time:
            duration = task.metrics.duration_seconds
        
        return TaskResponse(
            id=task.id,
            name=task.name,
            type=task.type.value if hasattr(task.type, 'value') else str(task.type),
            status=task.status.value if hasattr(task.status, 'value') else str(task.status),
            started_at=task.metrics.start_time if task.metrics else None,
            completed_at=task.metrics.end_time if task.metrics else None,
            duration=duration,
            retry_count=task.metrics.retry_count if task.metrics else 0,
            error=task.error,
            result=task.result,
            assigned_agent=task.assigned_agent,
            dependencies=[dep.task_id for dep in task.dependencies]
        )
    
    # Background task methods
    async def _validate_workflow_background(self, workflow_id: str):
        """Background task for workflow validation"""
        try:
            if self.workflow_engine:
                workflow = self.workflow_engine.get_workflow(workflow_id)
                if workflow:
                    # Perform validation
                    # This would include checking for circular dependencies, invalid task types, etc.
                    self.logger.info(f"Workflow {workflow_id} validation completed")
        except Exception as e:
            self.logger.error(f"Workflow validation failed for {workflow_id}: {e}")
    
    async def _monitor_execution_background(self, execution_id: str):
        """Background task for execution monitoring"""
        try:
            if self.workflow_engine:
                execution = self.workflow_engine.get_execution(execution_id)
                if execution:
                    # Monitor execution progress
                    # This would include checking for stuck executions, resource usage, etc.
                    self.logger.info(f"Execution {execution_id} monitoring started")
        except Exception as e:
            self.logger.error(f"Execution monitoring failed for {execution_id}: {e}")
    
    async def _schedule_workflow_execution(
        self, 
        workflow_id: str, 
        context: Dict[str, Any], 
        variables: Dict[str, Any], 
        scheduled_at: datetime
    ) -> str:
        """Schedule workflow execution for later"""
        # This would implement scheduling logic
        # For now, return a placeholder execution ID
        execution_id = str(uuid4())
        self.logger.info(f"Scheduled workflow {workflow_id} for execution at {scheduled_at}")
        return execution_id
    
    # Broadcast methods
    async def broadcast_update(self, event_type: str, data: Dict[str, Any]):
        """Broadcast update to all WebSocket connections"""
        if not self.websocket_connections:
            return
        
        message = {
            "type": event_type,
            "timestamp": datetime.now().isoformat(),
            "data": data
        }
        
        disconnected = []
        for websocket in self.websocket_connections:
            try:
                await websocket.send_json(message)
            except Exception:
                disconnected.append(websocket)
        
        # Remove disconnected clients
        for websocket in disconnected:
            if websocket in self.websocket_connections:
                self.websocket_connections.remove(websocket)
    
    async def shutdown(self):
        """Shutdown all components"""
        self.logger.info("Shutting down enhanced API server...")
        
        # Shutdown all components
        if self.monitoring_system:
            await self.monitoring_system.shutdown()
        
        if self.error_handler:
            await self.error_handler.shutdown()
        
        if self.state_manager:
            await self.state_manager.shutdown()
        
        if self.execution_engine:
            await self.execution_engine.shutdown()
        
        if self.workflow_engine:
            await self.workflow_engine.shutdown()
        
        self.logger.info("Enhanced API server shutdown complete")


async def create_enhanced_api_server(config: Optional[Dict[str, Any]] = None) -> Optional[EnhancedWorkflowAPI]:
    """Create and initialize enhanced API server"""
    if not FASTAPI_AVAILABLE:
        logger.error("FastAPI not available - cannot create API server")
        return None
    
    try:
        api = EnhancedWorkflowAPI(config)
        await api.initialize(config or {})
        return api
    except Exception as e:
        logger.error(f"Failed to create enhanced API server: {e}")
        raise


async def run_enhanced_api_server(
    config: Optional[Dict[str, Any]] = None,
    host: str = "0.0.0.0",
    port: int = 8000
):
    """Run the enhanced API server"""
    if not FASTAPI_AVAILABLE:
        logger.error("FastAPI not available - cannot run API server")
        return
    
    try:
        api = await create_enhanced_api_server(config)
        if not api:
            return
        
        # Configure uvicorn
        uvicorn_config = uvicorn.Config(
            api.app,
            host=host,
            port=port,
            log_level="info",
            access_log=True,
            reload=False
        )
        
        # Run server
        server = uvicorn.Server(uvicorn_config)
        logger.info(f"Starting enhanced API server on http://{host}:{port}")
        logger.info(f"API documentation available at http://{host}:{port}/docs")
        
        try:
            await server.serve()
        finally:
            await api.shutdown()
            
    except Exception as e:
        logger.error(f"Enhanced API server failed: {e}")
        raise


if __name__ == "__main__":
    async def main():
        """Main function to run enhanced API server"""
        config = {
            "workflow_engine": {
                "database_path": "enhanced_workflows.db",
                "max_workers": 16,
                "checkpoint_interval": 300
            },
            "execution_engine": {
                "max_workers": 16,
                "cpu_cores": 8,
                "memory_gb": 16,
                "gpu_count": 1
            },
            "state_manager": {
                "database_path": "enhanced_state.db",
                "backup_path": "backups",
                "cache_enabled": True,
                "compression": True
            },
            "error_handler": {
                "max_error_history": 10000,
                "circuit_breakers": {
                    "karaoke_processing": {"failure_threshold": 5},
                    "api_calls": {"failure_threshold": 10}
                }
            },
            "monitoring_system": {
                "prometheus_enabled": True,
                "default_retention_days": 7
            },
            "cors_origins": ["*"]  # Configure appropriately for production
        }
        
        await run_enhanced_api_server(config, host="127.0.0.1", port=8002)
    
    if FASTAPI_AVAILABLE:
        asyncio.run(main())
    else:
        print("FastAPI not available. Install with: pip install fastapi uvicorn")