"""
Workflow management system for Tu Agent.

This module provides comprehensive workflow orchestration, template management,
execution tracking, and performance monitoring capabilities.
"""

import asyncio
import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum, auto
from typing import Any, Callable, Dict, List, Optional, Union

from .config import (
    Config,
    LoggerMixin,
    TuAgentError,
    WorkflowError,
    WorkflowTemplate,
    timeout_handler,
    validate_input,
)


class WorkflowStatus(Enum):
    """Workflow execution status enumeration."""

    PENDING = "pending"
    INITIALIZING = "initializing"
    IN_PROGRESS = "in_progress"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class PhaseStatus(Enum):
    """Phase execution status enumeration."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class PhaseExecution:
    """Execution details for a workflow phase."""

    name: str
    description: str
    status: PhaseStatus = PhaseStatus.PENDING
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    duration_seconds: float = 0.0
    output: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    agents_involved: List[str] = field(default_factory=list)
    metrics: Dict[str, Any] = field(default_factory=dict)

    @property
    def is_completed(self) -> bool:
        """Check if phase is completed (successfully or with failure)."""
        return self.status in [
            PhaseStatus.COMPLETED,
            PhaseStatus.FAILED,
            PhaseStatus.SKIPPED,
        ]

    def start_execution(self):
        """Mark phase as started."""
        self.status = PhaseStatus.RUNNING
        self.start_time = datetime.now()

    def complete_execution(
        self, success: bool = True, output: Optional[Dict[str, Any]] = None
    ):
        """Mark phase as completed."""
        self.end_time = datetime.now()
        self.status = PhaseStatus.COMPLETED if success else PhaseStatus.FAILED
        if self.start_time:
            self.duration_seconds = (self.end_time - self.start_time).total_seconds()
        if output:
            self.output.update(output)


@dataclass
class WorkflowExecution:
    """Comprehensive workflow execution tracking."""

    workflow_id: str
    template_id: str
    name: str
    description: str
    status: WorkflowStatus = WorkflowStatus.PENDING
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    duration_seconds: float = 0.0
    phases: List[PhaseExecution] = field(default_factory=list)
    context: Dict[str, Any] = field(default_factory=dict)
    results: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    success_rate: float = 0.0

    @property
    def is_active(self) -> bool:
        """Check if workflow is currently active."""
        return self.status in [
            WorkflowStatus.INITIALIZING,
            WorkflowStatus.IN_PROGRESS,
            WorkflowStatus.PAUSED,
        ]

    @property
    def is_completed(self) -> bool:
        """Check if workflow is completed (successfully or with failure)."""
        return self.status in [
            WorkflowStatus.COMPLETED,
            WorkflowStatus.FAILED,
            WorkflowStatus.CANCELLED,
        ]

    def calculate_success_rate(self):
        """Calculate success rate based on completed phases."""
        if not self.phases:
            self.success_rate = 0.0
            return

        completed_phases = [p for p in self.phases if p.status == PhaseStatus.COMPLETED]
        self.success_rate = len(completed_phases) / len(self.phases)

    def get_current_phase(self) -> Optional[PhaseExecution]:
        """Get currently executing phase."""
        for phase in self.phases:
            if phase.status == PhaseStatus.RUNNING:
                return phase
        return None


class WorkflowTemplateManager(LoggerMixin):
    """
    Manager for workflow templates with validation and customization capabilities.
    """

    def __init__(self):
        """Initialize template manager."""
        self.templates: Dict[str, WorkflowTemplate] = {}
        self.custom_templates: Dict[str, WorkflowTemplate] = {}
        self._load_default_templates()

    def _load_default_templates(self):
        """Load default workflow templates."""
        try:
            default_templates = {
                "enterprise_remote_dev": WorkflowTemplate(
                    id="enterprise_remote_dev",
                    name="Enterprise Remote Development Setup",
                    description="Complete VS Code remote development environment with security, AI, and monitoring",
                    phases=[
                        "security_setup",
                        "vscode_configuration",
                        "ai_integration",
                        "monitoring_deployment",
                    ],
                    agents_required=[
                        "remote_security",
                        "vscode_remote",
                        "ai_integration",
                        "remote_monitoring",
                    ],
                    estimated_duration=1800,  # 30 minutes
                    success_criteria={
                        "ssh_hardened": True,
                        "vscode_operational": True,
                        "copilot_enabled": True,
                        "monitoring_active": True,
                    },
                ),
                "notion_workflow_sync": WorkflowTemplate(
                    id="notion_workflow_sync",
                    name="Notion Workflow Synchronization",
                    description="Real-time synchronization of development workflows with Notion",
                    phases=[
                        "notion_setup",
                        "webhook_configuration",
                        "real_time_sync",
                        "documentation_generation",
                    ],
                    agents_required=[
                        "notion_integration",
                        "webhook_manager",
                        "documentation",
                    ],
                    estimated_duration=600,  # 10 minutes
                    success_criteria={
                        "notion_connected": True,
                        "webhooks_active": True,
                        "sync_operational": True,
                    },
                ),
                "comprehensive_development": WorkflowTemplate(
                    id="comprehensive_development",
                    name="Comprehensive Development Workflow",
                    description="Full development lifecycle with research, coding, testing, and deployment",
                    phases=[
                        "research",
                        "planning",
                        "development",
                        "testing",
                        "deployment",
                        "monitoring",
                    ],
                    agents_required=[
                        "research",
                        "code",
                        "testing",
                        "deployment",
                        "monitoring",
                    ],
                    estimated_duration=3600,  # 60 minutes
                    success_criteria={
                        "research_complete": True,
                        "code_generated": True,
                        "tests_passed": True,
                        "deployment_successful": True,
                    },
                ),
            }

            self.templates.update(default_templates)
            self.logger.info(
                f"Loaded {len(default_templates)} default workflow templates"
            )

        except Exception as e:
            self.logger.error(f"Error loading default templates: {e}")

    def get_template(self, template_id: str) -> Optional[WorkflowTemplate]:
        """Get template by ID from default or custom templates."""
        return self.templates.get(template_id) or self.custom_templates.get(template_id)

    def add_custom_template(self, template: WorkflowTemplate) -> bool:
        """Add custom workflow template."""
        try:
            # Validate template
            if not template.id or not template.name:
                raise WorkflowError("Template must have ID and name")

            self.custom_templates[template.id] = template
            self.logger.info(f"Added custom template: {template.id}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to add custom template: {e}")
            return False

    def list_templates(self) -> List[WorkflowTemplate]:
        """List all available templates."""
        all_templates = list(self.templates.values()) + list(
            self.custom_templates.values()
        )
        return sorted(all_templates, key=lambda t: t.name)


class WorkflowOrchestrator(LoggerMixin):
    """
    Advanced workflow orchestrator with execution tracking and error recovery.
    """

    def __init__(self):
        """Initialize workflow orchestrator."""
        self.template_manager = WorkflowTemplateManager()
        self.active_workflows: Dict[str, WorkflowExecution] = {}
        self.execution_history: List[WorkflowExecution] = []
        self.phase_handlers: Dict[str, Callable] = {}
        self._setup_default_handlers()

    def _setup_default_handlers(self):
        """Setup default phase handlers."""
        self.phase_handlers.update(
            {
                "security_setup": self._handle_security_setup,
                "vscode_configuration": self._handle_vscode_configuration,
                "ai_integration": self._handle_ai_integration,
                "monitoring_deployment": self._handle_monitoring_deployment,
                "notion_setup": self._handle_notion_setup,
                "webhook_configuration": self._handle_webhook_configuration,
                "real_time_sync": self._handle_real_time_sync,
                "documentation_generation": self._handle_documentation_generation,
                "research": self._handle_research,
                "planning": self._handle_planning,
                "development": self._handle_development,
                "testing": self._handle_testing,
                "deployment": self._handle_deployment,
                "monitoring": self._handle_monitoring,
            }
        )

    @validate_input({"template_id": str, "context": dict})
    async def start_workflow(
        self,
        template_id: str,
        context: Dict[str, Any],
        workflow_id: Optional[str] = None,
    ) -> str:
        """
        Start a new workflow execution.

        Args:
            template_id: ID of the workflow template to execute
            context: Execution context and parameters
            workflow_id: Optional custom workflow ID

        Returns:
            Workflow execution ID

        Raises:
            WorkflowError: If template not found or initialization fails
        """
        template = self.template_manager.get_template(template_id)
        if not template:
            raise WorkflowError(
                f"Template not found: {template_id}", "TEMPLATE_NOT_FOUND"
            )

        # Generate workflow ID if not provided
        if not workflow_id:
            workflow_id = f"{template_id}_{int(datetime.now().timestamp())}"

        # Create workflow execution
        execution = WorkflowExecution(
            workflow_id=workflow_id,
            template_id=template_id,
            name=template.name,
            description=template.description,
            context=context.copy(),
        )

        # Initialize phases
        for phase_name in template.phases:
            phase = PhaseExecution(
                name=phase_name, description=f"Execute {phase_name} phase"
            )
            execution.phases.append(phase)

        # Track workflow
        self.active_workflows[workflow_id] = execution

        # Start execution asynchronously
        asyncio.create_task(self._execute_workflow(execution, template))

        self.logger.info(f"Started workflow {workflow_id} using template {template_id}")
        return workflow_id

    @timeout_handler(Config.MAX_WORKFLOW_TIMEOUT)
    async def _execute_workflow(
        self, execution: WorkflowExecution, template: WorkflowTemplate
    ):
        """Execute workflow with comprehensive error handling."""
        try:
            execution.status = WorkflowStatus.INITIALIZING
            execution.start_time = datetime.now()

            self.logger.info(f"Executing workflow {execution.workflow_id}")

            # Execute phases sequentially
            for phase in execution.phases:
                if execution.status == WorkflowStatus.CANCELLED:
                    break

                await self._execute_phase(phase, execution, template)

                # Check if critical phase failed
                if phase.status == PhaseStatus.FAILED:
                    self.logger.error(f"Critical phase failed: {phase.name}")
                    execution.status = WorkflowStatus.FAILED
                    execution.error = f"Phase {phase.name} failed: {phase.error}"
                    break

            # Complete workflow
            if execution.status not in [
                WorkflowStatus.FAILED,
                WorkflowStatus.CANCELLED,
            ]:
                execution.status = WorkflowStatus.COMPLETED
                self.logger.info(
                    f"Workflow {execution.workflow_id} completed successfully"
                )

        except Exception as e:
            execution.status = WorkflowStatus.FAILED
            execution.error = str(e)
            self.logger.error(f"Workflow {execution.workflow_id} failed: {e}")

        finally:
            # Finalize execution
            execution.end_time = datetime.now()
            if execution.start_time:
                execution.duration_seconds = (
                    execution.end_time - execution.start_time
                ).total_seconds()

            execution.calculate_success_rate()

            # Move to history
            if execution.workflow_id in self.active_workflows:
                del self.active_workflows[execution.workflow_id]
            self.execution_history.append(execution)

    async def _execute_phase(
        self,
        phase: PhaseExecution,
        execution: WorkflowExecution,
        template: WorkflowTemplate,
    ):
        """Execute individual workflow phase."""
        try:
            phase.start_execution()
            execution.status = WorkflowStatus.IN_PROGRESS

            self.logger.info(
                f"Executing phase {phase.name} in workflow {execution.workflow_id}"
            )

            # Get phase handler
            handler = self.phase_handlers.get(phase.name, self._handle_default_phase)

            # Execute phase with timeout
            result = await asyncio.wait_for(
                handler(phase, execution, template),
                timeout=Config.DEFAULT_PHASE_TIMEOUT,
            )

            phase.complete_execution(success=True, output=result)
            self.logger.info(f"Phase {phase.name} completed successfully")

        except asyncio.TimeoutError:
            phase.error = f"Phase {phase.name} timed out"
            phase.complete_execution(success=False)
            self.logger.error(f"Phase {phase.name} timed out")

        except Exception as e:
            phase.error = str(e)
            phase.complete_execution(success=False)
            self.logger.error(f"Phase {phase.name} failed: {e}")

    # Default phase handlers (placeholders for actual implementation)
    async def _handle_security_setup(
        self,
        phase: PhaseExecution,
        execution: WorkflowExecution,
        template: WorkflowTemplate,
    ) -> Dict[str, Any]:
        """Handle security setup phase."""
        return {"security_configured": True, "ssh_hardened": True}

    async def _handle_vscode_configuration(
        self,
        phase: PhaseExecution,
        execution: WorkflowExecution,
        template: WorkflowTemplate,
    ) -> Dict[str, Any]:
        """Handle VS Code configuration phase."""
        return {"vscode_operational": True, "extensions_installed": True}

    async def _handle_ai_integration(
        self,
        phase: PhaseExecution,
        execution: WorkflowExecution,
        template: WorkflowTemplate,
    ) -> Dict[str, Any]:
        """Handle AI integration phase."""
        return {"copilot_enabled": True, "ai_tools_configured": True}

    async def _handle_monitoring_deployment(
        self,
        phase: PhaseExecution,
        execution: WorkflowExecution,
        template: WorkflowTemplate,
    ) -> Dict[str, Any]:
        """Handle monitoring deployment phase."""
        return {"monitoring_active": True, "dashboards_deployed": True}

    async def _handle_notion_setup(
        self,
        phase: PhaseExecution,
        execution: WorkflowExecution,
        template: WorkflowTemplate,
    ) -> Dict[str, Any]:
        """Handle Notion setup phase."""
        return {"notion_connected": True, "workspace_configured": True}

    async def _handle_webhook_configuration(
        self,
        phase: PhaseExecution,
        execution: WorkflowExecution,
        template: WorkflowTemplate,
    ) -> Dict[str, Any]:
        """Handle webhook configuration phase."""
        return {"webhooks_active": True, "n8n_configured": True}

    async def _handle_real_time_sync(
        self,
        phase: PhaseExecution,
        execution: WorkflowExecution,
        template: WorkflowTemplate,
    ) -> Dict[str, Any]:
        """Handle real-time sync phase."""
        return {"sync_operational": True, "real_time_updates": True}

    async def _handle_documentation_generation(
        self,
        phase: PhaseExecution,
        execution: WorkflowExecution,
        template: WorkflowTemplate,
    ) -> Dict[str, Any]:
        """Handle documentation generation phase."""
        return {"documentation_generated": True, "api_docs_created": True}

    async def _handle_research(
        self,
        phase: PhaseExecution,
        execution: WorkflowExecution,
        template: WorkflowTemplate,
    ) -> Dict[str, Any]:
        """Handle research phase."""
        return {"research_complete": True, "requirements_analyzed": True}

    async def _handle_planning(
        self,
        phase: PhaseExecution,
        execution: WorkflowExecution,
        template: WorkflowTemplate,
    ) -> Dict[str, Any]:
        """Handle planning phase."""
        return {"architecture_designed": True, "plan_created": True}

    async def _handle_development(
        self,
        phase: PhaseExecution,
        execution: WorkflowExecution,
        template: WorkflowTemplate,
    ) -> Dict[str, Any]:
        """Handle development phase."""
        return {"code_generated": True, "features_implemented": True}

    async def _handle_testing(
        self,
        phase: PhaseExecution,
        execution: WorkflowExecution,
        template: WorkflowTemplate,
    ) -> Dict[str, Any]:
        """Handle testing phase."""
        return {"tests_passed": True, "quality_verified": True}

    async def _handle_deployment(
        self,
        phase: PhaseExecution,
        execution: WorkflowExecution,
        template: WorkflowTemplate,
    ) -> Dict[str, Any]:
        """Handle deployment phase."""
        return {"deployment_successful": True, "services_running": True}

    async def _handle_monitoring(
        self,
        phase: PhaseExecution,
        execution: WorkflowExecution,
        template: WorkflowTemplate,
    ) -> Dict[str, Any]:
        """Handle monitoring phase."""
        return {"monitoring_enabled": True, "alerts_configured": True}

    async def _handle_default_phase(
        self,
        phase: PhaseExecution,
        execution: WorkflowExecution,
        template: WorkflowTemplate,
    ) -> Dict[str, Any]:
        """Default handler for unknown phases."""
        self.logger.warning(
            f"No specific handler for phase {phase.name}, using default"
        )
        return {"phase_executed": True, "default_handler_used": True}

    def get_workflow_status(self, workflow_id: str) -> Optional[Dict[str, Any]]:
        """Get comprehensive workflow status."""
        # Check active workflows
        if workflow_id in self.active_workflows:
            execution = self.active_workflows[workflow_id]
            return self._format_workflow_status(execution, is_active=True)

        # Check execution history
        for execution in self.execution_history:
            if execution.workflow_id == workflow_id:
                return self._format_workflow_status(execution, is_active=False)

        return None

    def _format_workflow_status(
        self, execution: WorkflowExecution, is_active: bool
    ) -> Dict[str, Any]:
        """Format workflow status for response."""
        return {
            "workflow_id": execution.workflow_id,
            "template_id": execution.template_id,
            "name": execution.name,
            "status": execution.status.value,
            "is_active": is_active,
            "start_time": (
                execution.start_time.isoformat() if execution.start_time else None
            ),
            "end_time": execution.end_time.isoformat() if execution.end_time else None,
            "duration_seconds": execution.duration_seconds,
            "success_rate": execution.success_rate,
            "phases": [
                {
                    "name": phase.name,
                    "status": phase.status.value,
                    "duration_seconds": phase.duration_seconds,
                    "error": phase.error,
                }
                for phase in execution.phases
            ],
            "current_phase": (
                execution.get_current_phase().name
                if execution.get_current_phase()
                else None
            ),
            "error": execution.error,
        }


# Factory function for creating workflow orchestrator
def create_workflow_orchestrator() -> WorkflowOrchestrator:
    """
    Create and configure a workflow orchestrator.

    Returns:
        Configured workflow orchestrator instance
    """
    return WorkflowOrchestrator()
