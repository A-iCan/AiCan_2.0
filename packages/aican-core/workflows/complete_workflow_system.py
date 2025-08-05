#!/usr/bin/env python3
"""
Complete Workflow System for AiCan 2.0

This module provides a fully integrated workflow system that combines all
components including tools, agents, execution engine, monitoring, and error handling.

Chain of Command: All operations follow Claude Code → Tu Agent → User approval flow.
"""

import asyncio
import logging
import traceback
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from typing import Any, Callable, Dict, List, Optional, Set, Tuple
from uuid import uuid4

from aican.agents.dynamic_agent_system import DynamicAgentSelectionSystem
from aican.agents.specialized_workflow_agents import (
    WorkflowConfigurationAgent,
    WorkflowExecutionAgent,
    WorkflowMonitoringAgent,
)
from aican.communication.protocol_layer import ProtocolBasedCommunicationLayer
from aican.integration.tu_agent_integration import TuAgentIntegrationOrchestrator
from aican.memory.hybrid_memory_system import HybridMemorySystem
from aican.monitoring.metrics_exporter import MetricsExporter
from aican.optimization.error_recovery import ErrorRecoverySystem
from aican.optimization.intelligent_execution_engine import (
    ExecutionTask,
    IntelligentExecutionEngine,
    TaskPriority,
)
from aican.orchestration.event_driven_engine import EventDrivenOrchestrationEngine
from aican.tools.tool_executor import ExecutionPriority, create_tool_executor
from aican.tools.tool_mapping import create_tool_agent_mapper
from aican.tools.tool_registry import ToolCategory, ToolRegistry, create_tool_registry
from aican.tools.workflow_integration import (
    ToolIntegrationConfig,
    WorkflowToolIntegrator,
    create_workflow_tool_integrator,
)

# Import all workflow components
from aican.workflows.eight_phase_pipeline import EightPhaseWorkflowPipeline

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class WorkflowStatus(Enum):
    """Workflow execution status"""

    INITIALIZING = auto()
    PLANNING = auto()
    EXECUTING = auto()
    MONITORING = auto()
    COMPLETING = auto()
    COMPLETED = auto()
    FAILED = auto()
    CANCELLED = auto()


@dataclass
class WorkflowConfiguration:
    """Complete workflow configuration"""

    workflow_id: str = field(default_factory=lambda: str(uuid4()))
    name: str = "default_workflow"
    description: str = ""
    workflow_type: str = "standard"
    priority: int = 5
    goals: List[str] = field(default_factory=list)
    constraints: Dict[str, Any] = field(default_factory=dict)
    resource_limits: Dict[str, Any] = field(default_factory=dict)
    timeout_seconds: int = 3600
    require_tu_approval: bool = True
    enable_monitoring: bool = True
    enable_error_recovery: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class WorkflowExecutionContext:
    """Context for workflow execution"""

    workflow_id: str
    configuration: WorkflowConfiguration
    status: WorkflowStatus = WorkflowStatus.INITIALIZING
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    phase_results: Dict[str, Any] = field(default_factory=dict)
    tool_assignments: Dict[str, str] = field(default_factory=dict)
    execution_metrics: Dict[str, Any] = field(default_factory=dict)
    errors: List[Dict[str, Any]] = field(default_factory=list)
    tu_agent_approved: bool = False
    approval_timestamp: Optional[datetime] = None


class CompleteWorkflowSystem:
    """Complete integrated workflow system with all components"""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Internal method: __init__
        """
        self.logger = logging.getLogger(__name__)
        self.config = config or {}

        # Core components
        self.workflow_pipeline = None
        self.tool_registry = None
        self.tool_integrator = None
        self.agent_system = None
        self.communication_layer = None
        self.memory_system = None
        self.event_engine = None
        self.execution_engine = None
        self.error_recovery = None
        self.metrics_exporter = None
        self.tu_agent_integration = None

        # Workflow contexts
        self._active_workflows: Dict[str, WorkflowExecutionContext] = {}
        self._workflow_history: List[WorkflowExecutionContext] = []

        # System state
        self._initialized = False
        self._shutdown = False

        # Statistics
        self._stats = {
            "total_workflows": 0,
            "successful_workflows": 0,
            "failed_workflows": 0,
            "cancelled_workflows": 0,
            "average_execution_time": 0.0,
            "tool_executions": 0,
            "error_recoveries": 0,
        }

    async def initialize(self) -> None:
        """Initialize all workflow system components"""
        self.logger.info("Initializing Complete Workflow System...")

        try:
            # Initialize core components
            await self._initialize_communication_layer()
            await self._initialize_memory_system()
            await self._initialize_event_engine()
            await self._initialize_tool_system()
            await self._initialize_agent_system()
            await self._initialize_execution_engine()
            await self._initialize_error_recovery()
            await self._initialize_monitoring()
            await self._initialize_tu_agent_integration()
            await self._initialize_workflow_pipeline()

            # Start background services
            await self._start_background_services()

            self._initialized = True
            self.logger.info("Complete Workflow System initialized successfully")

        except Exception as e:
            self.logger.error(f"Failed to initialize workflow system: {e}")
            raise

    async def _initialize_communication_layer(self) -> None:
        """Initialize communication layer"""
        self.communication_layer = ProtocolBasedCommunicationLayer()
        await self.communication_layer.initialize()
        self.logger.info("Communication layer initialized")

    async def _initialize_memory_system(self) -> None:
        """Initialize memory system"""
        self.memory_system = HybridMemorySystem()
        await self.memory_system.initialize()
        self.logger.info("Memory system initialized")

    async def _initialize_event_engine(self) -> None:
        """Initialize event-driven engine"""
        self.event_engine = EventDrivenOrchestrationEngine()

        # Set dependencies if the engine supports them
        if hasattr(self.event_engine, "set_communication_layer"):
            self.event_engine.set_communication_layer(self.communication_layer)
        if hasattr(self.event_engine, "set_memory_system"):
            self.event_engine.set_memory_system(self.memory_system)

        # Initialize the engine
        if hasattr(self.event_engine, "initialize"):
            await self.event_engine.initialize()

        self.logger.info("Event engine initialized")

    async def _initialize_tool_system(self) -> None:
        """Initialize tool registry and related components"""
        # Create tool registry
        self.tool_registry = create_tool_registry()

        # Load available tools
        await self._load_system_tools()

        self.logger.info(
            f"Tool system initialized with {len(self.tool_registry._tools)} tools"
        )

    async def _initialize_agent_system(self) -> None:
        """Initialize dynamic agent system"""
        self.agent_system = DynamicAgentSelectionSystem()

        # Set dependencies if the system supports them
        if hasattr(self.agent_system, "set_communication_layer"):
            self.agent_system.set_communication_layer(self.communication_layer)
        if hasattr(self.agent_system, "set_memory_system"):
            self.agent_system.set_memory_system(self.memory_system)
        await self.agent_system.initialize()

        # Register specialized workflow agents
        await self._register_workflow_agents()

        self.logger.info("Agent system initialized")

    async def _initialize_execution_engine(self) -> None:
        """Initialize intelligent execution engine"""
        self.execution_engine = IntelligentExecutionEngine(
            max_workers=self.config.get("max_workers", 8)
        )
        self.execution_engine.start()
        self.logger.info("Execution engine initialized")

    async def _initialize_error_recovery(self) -> None:
        """Initialize error recovery system"""
        self.error_recovery = ErrorRecoverySystem()
        await self.error_recovery.initialize()
        self.logger.info("Error recovery system initialized")

    async def _initialize_monitoring(self) -> None:
        """Initialize monitoring and metrics"""
        self.metrics_exporter = MetricsExporter()
        await self.metrics_exporter.initialize()
        self.logger.info("Monitoring system initialized")

    async def _initialize_tu_agent_integration(self) -> None:
        """Initialize Tu Agent integration"""
        self.tu_agent_integration = TuAgentIntegrationOrchestrator()

        # Set dependencies if the orchestrator supports them
        if hasattr(self.tu_agent_integration, "set_workflow_engine"):
            self.tu_agent_integration.set_workflow_engine(self)
        if hasattr(self.tu_agent_integration, "set_execution_engine"):
            self.tu_agent_integration.set_execution_engine(self.execution_engine)
        if hasattr(self.tu_agent_integration, "set_error_recovery"):
            self.tu_agent_integration.set_error_recovery(self.error_recovery)

        # Initialize if method exists
        if hasattr(self.tu_agent_integration, "initialize"):
            await self.tu_agent_integration.initialize()

        self.logger.info("Tu Agent integration initialized")

    async def _initialize_workflow_pipeline(self) -> None:
        """Initialize workflow pipeline with tool integration"""
        # Create workflow pipeline
        self.workflow_pipeline = EightPhaseWorkflowPipeline(
            communication_layer=self.communication_layer,
            memory_system=self.memory_system,
            agent_system=self.agent_system,
        )

        # Create tool integrator
        tool_config = ToolIntegrationConfig(
            auto_discover_tools=True,
            auto_assign_tools=True,
            parallel_execution=True,
            max_parallel_tools=5,
            require_tu_approval=True,
        )

        self.tool_integrator = create_workflow_tool_integrator(
            workflow_pipeline=self.workflow_pipeline,
            agent_system=self.agent_system,
            communication_layer=self.communication_layer,
            memory_system=self.memory_system,
            event_engine=self.event_engine,
            config=tool_config,
        )

        await self.tool_integrator.initialize()
        self.logger.info("Workflow pipeline initialized with tool integration")

    async def _load_system_tools(self) -> None:
        """Load all system tools into registry"""
        # Import and register built-in tools
        from aican.tools.tool_registry import CodeAnalysisTool, DataProcessingTool

        # Register data processing tool
        await self.tool_registry.register_tool(
            DataProcessingTool, auto_instantiate=True
        )

        # Register code analysis tool
        await self.tool_registry.register_tool(CodeAnalysisTool, auto_instantiate=True)

        # Load additional tools from directory if configured
        tools_dir = self.config.get("tools_directory")
        if tools_dir:
            loaded = await self.tool_registry.load_tools_from_directory(tools_dir)
            self.logger.info(f"Loaded {loaded} tools from {tools_dir}")

    async def _register_workflow_agents(self) -> None:
        """Register specialized workflow agents"""
        # Create and register workflow configuration agent
        config_agent = WorkflowConfigurationAgent("workflow_config_agent")
        await self.agent_system.register_agent(config_agent)

        # Create and register workflow execution agent
        exec_agent = WorkflowExecutionAgent("workflow_exec_agent")
        await self.agent_system.register_agent(exec_agent)

        # Create and register workflow monitoring agent
        monitor_agent = WorkflowMonitoringAgent("workflow_monitor_agent")
        await self.agent_system.register_agent(monitor_agent)

        self.logger.info("Registered 3 specialized workflow agents")

    async def _start_background_services(self) -> None:
        """Start background services"""
        # Start periodic cleanup
        asyncio.create_task(self._periodic_cleanup())

        # Start metrics collection
        asyncio.create_task(self._collect_metrics())

        # Start health monitoring
        asyncio.create_task(self._monitor_health())

    async def execute_workflow(
        self, configuration: WorkflowConfiguration
    ) -> Dict[str, Any]:
        """Execute a complete workflow with all integrations"""
        if not self._initialized:
            raise RuntimeError("Workflow system not initialized")

        # Create execution context
        context = WorkflowExecutionContext(
            workflow_id=configuration.workflow_id, configuration=configuration
        )

        self._active_workflows[configuration.workflow_id] = context
        self._stats["total_workflows"] += 1

        try:
            # Phase 1: Request Tu Agent approval if required
            if configuration.require_tu_approval:
                context.status = WorkflowStatus.PLANNING
                approval = await self._request_tu_approval(context)
                if not approval["approved"]:
                    raise RuntimeError(
                        f"Tu Agent approval denied: {approval.get('reason')}"
                    )
                context.tu_agent_approved = True
                context.approval_timestamp = datetime.now()

            # Phase 2: Planning and resource allocation
            context.status = WorkflowStatus.PLANNING
            planning_result = await self._execute_planning_phase(context)
            context.phase_results["planning"] = planning_result

            # Phase 3: Tool discovery and assignment
            tool_assignment_result = await self._execute_tool_assignment_phase(context)
            context.phase_results["tool_assignment"] = tool_assignment_result

            # Phase 4: Main execution phase
            context.status = WorkflowStatus.EXECUTING
            execution_result = await self._execute_main_phase(context)
            context.phase_results["execution"] = execution_result

            # Phase 5: Monitoring and progress tracking
            if configuration.enable_monitoring:
                context.status = WorkflowStatus.MONITORING
                monitoring_result = await self._execute_monitoring_phase(context)
                context.phase_results["monitoring"] = monitoring_result

            # Phase 6: Result synthesis and completion
            context.status = WorkflowStatus.COMPLETING
            synthesis_result = await self._execute_synthesis_phase(context)
            context.phase_results["synthesis"] = synthesis_result

            # Mark as completed
            context.status = WorkflowStatus.COMPLETED
            context.end_time = datetime.now()

            # Update statistics
            self._stats["successful_workflows"] += 1
            self._update_average_execution_time(context)

            # Store in history
            self._workflow_history.append(context)

            # Generate final result
            return self._generate_workflow_result(context)

        except Exception as e:
            # Handle workflow failure
            context.status = WorkflowStatus.FAILED
            context.end_time = datetime.now()
            context.errors.append(
                {
                    "phase": context.status.name,
                    "error": str(e),
                    "traceback": traceback.format_exc(),
                    "timestamp": datetime.now().isoformat(),
                }
            )

            # Attempt error recovery if enabled
            if configuration.enable_error_recovery:
                recovery_result = await self._attempt_error_recovery(context, e)
                if recovery_result["recovered"]:
                    return await self.execute_workflow(configuration)  # Retry

            # Update statistics
            self._stats["failed_workflows"] += 1

            # Store in history
            self._workflow_history.append(context)

            # Raise with context
            raise RuntimeError(
                f"Workflow {configuration.workflow_id} failed: {e}"
            ) from e

        finally:
            # Clean up active workflow
            self._active_workflows.pop(configuration.workflow_id, None)

    async def _request_tu_approval(
        self, context: WorkflowExecutionContext
    ) -> Dict[str, Any]:
        """Request Tu Agent approval for workflow execution"""
        approval_request = {
            "workflow_id": context.workflow_id,
            "workflow_name": context.configuration.name,
            "workflow_type": context.configuration.workflow_type,
            "priority": context.configuration.priority,
            "goals": context.configuration.goals,
            "resource_limits": context.configuration.resource_limits,
            "estimated_duration": context.configuration.timeout_seconds,
        }

        # Use Tu Agent integration for approval
        approval_result = await self.tu_agent_integration.request_approval(
            operation_type="workflow_execution",
            operation_details=approval_request,
            priority=context.configuration.priority,
        )

        return approval_result

    async def _execute_planning_phase(
        self, context: WorkflowExecutionContext
    ) -> Dict[str, Any]:
        """Execute workflow planning phase"""
        # Use workflow pipeline for planning
        planning_data = {
            "workflow_id": context.workflow_id,
            "goals": context.configuration.goals,
            "constraints": context.configuration.constraints,
            "resource_limits": context.configuration.resource_limits,
        }

        # Execute through tool integrator
        result = await self.tool_integrator.process_workflow_phase(
            workflow_id=context.workflow_id, phase="planning", phase_data=planning_data
        )

        return result

    async def _execute_tool_assignment_phase(
        self, context: WorkflowExecutionContext
    ) -> Dict[str, Any]:
        """Execute tool discovery and assignment phase"""
        # Get tool requirements from planning phase
        planning_result = context.phase_results.get("planning", {})
        tool_requirements = planning_result.get("tool_requirements", [])

        assignment_data = {
            "workflow_id": context.workflow_id,
            "tool_requirements": tool_requirements,
            "available_agents": await self.agent_system.get_available_agents(),
        }

        # Execute tool assignment
        result = await self.tool_integrator.process_workflow_phase(
            workflow_id=context.workflow_id,
            phase="tool_assignment",
            phase_data=assignment_data,
        )

        # Store assignments in context
        if "assignments" in result:
            context.tool_assignments = result["assignments"]

        return result

    async def _execute_main_phase(
        self, context: WorkflowExecutionContext
    ) -> Dict[str, Any]:
        """Execute main workflow phase with assigned tools"""
        # Prepare execution parameters
        execution_data = {
            "workflow_id": context.workflow_id,
            "execution_params": {
                "parallel": True,
                "timeout": context.configuration.timeout_seconds,
                "priority": context.configuration.priority,
            },
        }

        # Execute through tool integrator
        result = await self.tool_integrator.process_workflow_phase(
            workflow_id=context.workflow_id,
            phase="execution",
            phase_data=execution_data,
        )

        # Update tool execution statistics
        self._stats["tool_executions"] += result.get("total_executions", 0)

        return result

    async def _execute_monitoring_phase(
        self, context: WorkflowExecutionContext
    ) -> Dict[str, Any]:
        """Execute workflow monitoring phase"""
        # Create monitoring configuration
        monitoring_data = {
            "workflow_id": context.workflow_id,
            "metrics_to_track": ["execution_progress", "resource_usage", "error_rate"],
            "alert_thresholds": {
                "execution_time": context.configuration.timeout_seconds * 0.8,
                "error_rate": 0.1,
                "resource_usage": 0.9,
            },
        }

        # Start monitoring through monitoring agent
        monitoring_agent = await self.agent_system.get_agent("workflow_monitor_agent")
        if monitoring_agent:
            monitoring_result = await monitoring_agent.execute(
                {
                    "action": "monitor_workflow",
                    "workflow_id": context.workflow_id,
                    "monitoring_config": monitoring_data,
                }
            )

            return monitoring_result

        return {
            "status": "monitoring_skipped",
            "reason": "No monitoring agent available",
        }

    async def _execute_synthesis_phase(
        self, context: WorkflowExecutionContext
    ) -> Dict[str, Any]:
        """Execute result synthesis phase"""
        synthesis_data = {
            "workflow_id": context.workflow_id,
            "synthesis_type": "comprehensive",
            "phase_results": context.phase_results,
            "execution_metrics": context.execution_metrics,
        }

        # Execute synthesis through tool integrator
        result = await self.tool_integrator.process_workflow_phase(
            workflow_id=context.workflow_id,
            phase="synthesis",
            phase_data=synthesis_data,
        )

        return result

    async def _attempt_error_recovery(
        self, context: WorkflowExecutionContext, error: Exception
    ) -> Dict[str, Any]:
        """Attempt to recover from workflow error"""
        try:
            # Classify error
            error_classification = await self.error_recovery.classify_error(error)

            # Determine recovery strategy
            recovery_strategy = await self.error_recovery.determine_recovery_strategy(
                error_classification,
                context={
                    "workflow_id": context.workflow_id,
                    "phase": context.status.name,
                    "attempts": len(context.errors),
                },
            )

            # Execute recovery
            recovery_result = await self.error_recovery.execute_recovery(
                strategy=recovery_strategy,
                error=error,
                context={"workflow_context": context},
            )

            # Update statistics
            if recovery_result["success"]:
                self._stats["error_recoveries"] += 1

            return {"recovered": recovery_result["success"], "result": recovery_result}

        except Exception as recovery_error:
            self.logger.error(f"Error recovery failed: {recovery_error}")
            return {"recovered": False, "error": str(recovery_error)}

    def _generate_workflow_result(
        self, context: WorkflowExecutionContext
    ) -> Dict[str, Any]:
        """Generate comprehensive workflow execution result"""
        execution_time = (
            (context.end_time - context.start_time).total_seconds()
            if context.end_time
            else 0
        )

        return {
            "workflow_id": context.workflow_id,
            "status": context.status.name,
            "execution_time_seconds": execution_time,
            "phase_results": context.phase_results,
            "tool_assignments": context.tool_assignments,
            "execution_metrics": {
                "start_time": context.start_time.isoformat(),
                "end_time": context.end_time.isoformat() if context.end_time else None,
                "tu_agent_approved": context.tu_agent_approved,
                "approval_timestamp": (
                    context.approval_timestamp.isoformat()
                    if context.approval_timestamp
                    else None
                ),
                "errors": len(context.errors),
                "tool_executions": context.phase_results.get("execution", {}).get(
                    "total_executions", 0
                ),
            },
            "errors": context.errors,
            "synthesis": context.phase_results.get("synthesis", {}),
        }

    def _update_average_execution_time(self, context: WorkflowExecutionContext) -> None:
        """Update average execution time statistic"""
        if context.end_time:
            execution_time = (context.end_time - context.start_time).total_seconds()

            # Calculate new average
            total_successful = self._stats["successful_workflows"]
            current_avg = self._stats["average_execution_time"]

            new_avg = (
                (current_avg * (total_successful - 1)) + execution_time
            ) / total_successful
            self._stats["average_execution_time"] = new_avg

    async def _periodic_cleanup(self) -> None:
        """Periodic cleanup of old workflow data"""
        while not self._shutdown:
            try:
                # Clean up old workflow history (keep last 1000)
                if len(self._workflow_history) > 1000:
                    self._workflow_history = self._workflow_history[-1000:]

                # Clean up old cache entries
                # This would clean up various caches in the system

                await asyncio.sleep(300)  # Run every 5 minutes

            except Exception as e:
                self.logger.error(f"Cleanup error: {e}")
                await asyncio.sleep(60)

    async def _collect_metrics(self) -> None:
        """Collect and export system metrics"""
        while not self._shutdown:
            try:
                # Collect metrics from all components
                metrics = {
                    "workflow_stats": self._stats,
                    "active_workflows": len(self._active_workflows),
                    "tool_registry_stats": self.tool_registry.get_registry_stats(),
                    "execution_engine_stats": self.execution_engine.get_performance_report(),
                    "agent_system_stats": await self.agent_system.get_system_statistics(),
                    "error_recovery_stats": self.error_recovery.get_statistics(),
                }

                # Export metrics
                await self.metrics_exporter.export_metrics(metrics)

                await asyncio.sleep(10)  # Collect every 10 seconds

            except Exception as e:
                self.logger.error(f"Metrics collection error: {e}")
                await asyncio.sleep(30)

    async def _monitor_health(self) -> None:
        """Monitor system health"""
        while not self._shutdown:
            try:
                # Check component health
                health_status = {
                    "communication_layer": await self._check_component_health(
                        self.communication_layer
                    ),
                    "memory_system": await self._check_component_health(
                        self.memory_system
                    ),
                    "tool_registry": len(self.tool_registry._tools) > 0,
                    "agent_system": await self._check_component_health(
                        self.agent_system
                    ),
                    "execution_engine": not self.execution_engine._shutdown,
                    "workflow_pipeline": self.workflow_pipeline is not None,
                }

                # Log any unhealthy components
                unhealthy = [k for k, v in health_status.items() if not v]
                if unhealthy:
                    self.logger.warning(f"Unhealthy components: {unhealthy}")

                await asyncio.sleep(30)  # Check every 30 seconds

            except Exception as e:
                self.logger.error(f"Health monitoring error: {e}")
                await asyncio.sleep(60)

    async def _check_component_health(self, component: Any) -> bool:
        """Check if a component is healthy"""
        try:
            if hasattr(component, "get_health_status"):
                status = await component.get_health_status()
                return status.get("healthy", False)
            elif hasattr(component, "is_healthy"):
                return await component.is_healthy()
            else:
                # Basic check - component exists and is not None
                return component is not None
        except Exception:
            return False

    async def shutdown(self) -> None:
        """Shutdown the workflow system"""
        self.logger.info("Shutting down Complete Workflow System...")
        self._shutdown = True

        # Shutdown components in reverse order
        if self.tool_integrator:
            await self.tool_integrator.shutdown()

        if self.tu_agent_integration:
            await self.tu_agent_integration.shutdown()

        if self.metrics_exporter:
            await self.metrics_exporter.shutdown()

        if self.error_recovery:
            await self.error_recovery.shutdown()

        if self.execution_engine:
            self.execution_engine.shutdown()

        if self.agent_system:
            await self.agent_system.shutdown()

        if self.event_engine:
            await self.event_engine.shutdown()

        if self.memory_system:
            await self.memory_system.shutdown()

        if self.communication_layer:
            await self.communication_layer.shutdown()

        self.logger.info("Complete Workflow System shutdown complete")

    def get_workflow_status(self, workflow_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a specific workflow"""
        # Check active workflows
        if workflow_id in self._active_workflows:
            context = self._active_workflows[workflow_id]
            return {
                "workflow_id": workflow_id,
                "status": context.status.name,
                "phase": "active",
                "start_time": context.start_time.isoformat(),
                "progress": self._calculate_progress(context),
            }

        # Check history
        for context in reversed(self._workflow_history):
            if context.workflow_id == workflow_id:
                return {
                    "workflow_id": workflow_id,
                    "status": context.status.name,
                    "phase": "completed",
                    "start_time": context.start_time.isoformat(),
                    "end_time": (
                        context.end_time.isoformat() if context.end_time else None
                    ),
                    "execution_time": (
                        (context.end_time - context.start_time).total_seconds()
                        if context.end_time
                        else None
                    ),
                }

        return None

    def _calculate_progress(self, context: WorkflowExecutionContext) -> float:
        """Calculate workflow progress percentage"""
        phase_weights = {
            WorkflowStatus.INITIALIZING: 0.1,
            WorkflowStatus.PLANNING: 0.2,
            WorkflowStatus.EXECUTING: 0.5,
            WorkflowStatus.MONITORING: 0.7,
            WorkflowStatus.COMPLETING: 0.9,
            WorkflowStatus.COMPLETED: 1.0,
        }

        return phase_weights.get(context.status, 0.0) * 100

    def get_system_statistics(self) -> Dict[str, Any]:
        """Get comprehensive system statistics"""
        return {
            "workflow_statistics": self._stats,
            "active_workflows": len(self._active_workflows),
            "historical_workflows": len(self._workflow_history),
            "system_uptime": self._calculate_uptime(),
            "component_status": {
                "initialized": self._initialized,
                "shutting_down": self._shutdown,
                "total_tools": (
                    len(self.tool_registry._tools) if self.tool_registry else 0
                ),
                "total_agents": (
                    len(self.agent_system._agents) if self.agent_system else 0
                ),
            },
        }

    def _calculate_uptime(self) -> float:
        """Calculate system uptime in seconds"""
        if self._workflow_history:
            first_workflow = self._workflow_history[0]
            return (datetime.now() - first_workflow.start_time).total_seconds()
        return 0.0


async def create_and_initialize_workflow_system(
    config: Optional[Dict[str, Any]] = None,
) -> CompleteWorkflowSystem:
    """Factory function to create and initialize workflow system"""
    system = CompleteWorkflowSystem(config)
    await system.initialize()
    return system


async def demonstrate_complete_workflow_system():
    """Demonstrate the complete workflow system"""
    logger.info("🚀 Starting Complete Workflow System Demonstration")

    # Create and initialize system
    system = await create_and_initialize_workflow_system(
        {"max_workers": 4, "enable_monitoring": True}
    )

    try:
        # Create sample workflow configuration
        workflow_config = WorkflowConfiguration(
            name="data_processing_workflow",
            description="Process and analyze data with multiple tools",
            workflow_type="data_analysis",
            priority=7,
            goals=[
                "Load data from source",
                "Transform and clean data",
                "Analyze patterns",
                "Generate insights",
            ],
            constraints={"max_memory_gb": 4, "max_execution_time": 300},
            timeout_seconds=600,
            require_tu_approval=True,
            enable_monitoring=True,
            enable_error_recovery=True,
        )

        logger.info(f"📋 Created workflow configuration: {workflow_config.name}")

        # Execute workflow
        logger.info("⚙️ Executing workflow...")
        result = await system.execute_workflow(workflow_config)

        # Display results
        logger.info("✅ Workflow completed successfully!")
        logger.info(
            f"📊 Execution time: {result['execution_time_seconds']:.2f} seconds"
        )
        logger.info(
            f"🔧 Tool executions: {result['execution_metrics']['tool_executions']}"
        )
        logger.info(
            f"✓ Tu Agent approved: {result['execution_metrics']['tu_agent_approved']}"
        )

        # Get system statistics
        stats = system.get_system_statistics()
        logger.info(f"\n📈 System Statistics:")
        logger.info(
            f"  Total workflows: {stats['workflow_statistics']['total_workflows']}"
        )
        logger.info(
            f"  Success rate: {stats['workflow_statistics']['successful_workflows'] / max(1, stats['workflow_statistics']['total_workflows']) * 100:.1f}%"
        )
        logger.info(
            f"  Average execution time: {stats['workflow_statistics']['average_execution_time']:.2f}s"
        )

    except Exception as e:
        logger.error(f"❌ Workflow execution failed: {e}")
        traceback.print_exc()

    finally:
        # Shutdown system
        logger.info("\n🔄 Shutting down workflow system...")
        await system.shutdown()
        logger.info("✅ Shutdown complete")


if __name__ == "__main__":
    asyncio.run(demonstrate_complete_workflow_system())