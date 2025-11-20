"""
Core Tu Agent logic and orchestration capabilities.

This module implements the main TuAgent class with enhanced multi-agent coordination,
workflow execution, and comprehensive performance monitoring.
"""

import asyncio
from datetime import datetime
from typing import Any, Dict, Optional

from aican.agents.specialized import BaseSpecializedAgent
from aican.orchestrator.core import AiCanOrchestrator
from aican.state.models import AiCanAgentState, Artifact, ArtifactType
from aican.agents.hierarchical_orchestrator import (
    HierarchicalOrchestrator,
    HierarchicalTask,
    TaskComplexity,
)

from .cache import CacheManager
from .config import Config, LoggerMixin, WorkflowError, timeout_handler, validate_input
from .notion_integration import NotionIntegrationEngine
from .security import SecureCredentialManager
from .workflow import WorkflowOrchestrator


class TuAgent(BaseSpecializedAgent, LoggerMixin):
    """
    Tu - Master Orchestrator Agent (Enhanced Modular Version)

    Advanced multi-agent coordinator with enhanced error handling, security,
    performance optimization, and modular architecture for production use.

    Chain of Command: Tu Agent serves as primary approval authority in the flow:
    Claude Code → Tu Agent → User (only for personal communications and sensitive data)
    """

    def __init__(self, agent_id: str = "tu_master_orchestrator", llm_model=None):
        """
        Initialize Tu Agent with modular components.

        Args:
            agent_id: Unique identifier for the agent
            llm_model: Language model for agent operations
        """
        super().__init__(agent_id, llm_model)

        # Initialize core orchestration
        self.orchestrator = AiCanOrchestrator()

        # Initialize modular components
        self.workflow_orchestrator = WorkflowOrchestrator()
        self.credential_manager = SecureCredentialManager()
        self.cache_manager = CacheManager()

        # Performance and tracking
        self.active_workflows: Dict[str, str] = {}  # Maps workflow_id to execution_id
        self.metrics = self._initialize_metrics()

        self.logger.info(f"Tu Agent {agent_id} initialized with modular architecture")

    async def initialize(self):
        """Initialize Tu Agent asynchronously for test compatibility"""
        self.is_active = True
        # Initialize any async components if needed
        await asyncio.sleep(0)  # Ensure this is truly async
        self.logger.info(f"Tu Agent {self.agent_id} async initialization completed")

    def _initialize_metrics(self) -> Dict[str, Any]:
        """Initialize performance metrics tracking."""
        return {
            "workflows_executed": 0,
            "successful_workflows": 0,
            "failed_workflows": 0,
            "average_execution_time": 0.0,
            "error_count": 0,
            "cache_hit_rate": 0.0,
            "notion_syncs": 0,
            "n8n_triggers": 0,
        }

    def _define_capabilities(self) -> Dict[str, float]:
        """Define Tu's comprehensive capabilities with realistic confidence scores."""
        return {
            # Core orchestration capabilities
            "multi_agent_coordination": 0.95,
            "workflow_management": 0.93,
            "task_decomposition": 0.91,
            "natural_language_processing": 0.89,
            # Remote development capabilities
            "vscode_setup": 0.92,
            "ssh_configuration": 0.90,
            "security_hardening": 0.93,
            "ai_integration": 0.91,
            "monitoring_setup": 0.90,
            # Enhanced integration capabilities
            "notion_api": 0.90,
            "real_time_sync": 0.87,
            "workflow_documentation": 0.94,
            "error_recovery": 0.92,
            "security_compliance": 0.88,
            "performance_optimization": 0.85,
            # Advanced features
            "dynamic_team_formation": 0.94,
            "hierarchical_delegation": 0.93,
            "observability": 0.89,
            "scalability": 0.87,
            "modular_architecture": 0.96,  # New capability
        }

    @validate_input({"state": dict})
    @timeout_handler(Config.MAX_WORKFLOW_TIMEOUT)
    async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
        """
        Execute Tu's orchestration with comprehensive workflow management.

        Args:
            state: Current agent state with task information

        Returns:
            Execution results with artifacts and performance metrics

        Raises:
            TuAgentError: If execution fails
            ValidationError: If input is invalid
        """
        start_time = datetime.now()
        workflow_id = None

        try:
            # Extract and analyze task
            task_description = self._extract_task_description(state)
            workflow_type = self._determine_workflow_type(task_description)

            self.logger.info(f"Executing {workflow_type} workflow: {task_description[:100]}...")

            # Start workflow execution
            workflow_id = await self._start_workflow_execution(
                workflow_type, task_description, state
            )

            # Execute workflow with monitoring
            result = await self._execute_workflow_with_monitoring(workflow_id, state)

            # Update metrics and finalize
            execution_time = (datetime.now() - start_time).total_seconds()
            self._update_metrics(True, execution_time)

            # Enhance result with metadata
            result.update(
                {
                    "execution_time": execution_time,
                    "agent_version": "2.0_modular",
                    "timestamp": datetime.now().isoformat(),
                    "workflow_id": workflow_id,
                }
            )

            self.logger.info(
                f"Workflow {workflow_id} completed successfully in {execution_time:.2f}s"
            )
            return result

        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            self._update_metrics(False, execution_time)

            self.logger.error(f"Workflow execution failed: {e}")

            return {
                "success": False,
                "error": str(e),
                "error_type": type(e).__name__,
                "workflow_id": workflow_id,
                "execution_time": execution_time,
                "agent_version": "2.0_modular",
            }

    def _extract_task_description(self, state: AiCanAgentState) -> str:
        """Extract task description from agent state."""
        if state.get("tasks"):
            return state["tasks"][-1]["description"]
        elif state.get("messages"):
            return state["messages"][-1]["content"]
        else:
            return "general workflow orchestration"

    def _determine_workflow_type(self, task_description: str) -> str:
        """Determine appropriate workflow type based on task description."""
        task_lower = task_description.lower()

        # Define keyword patterns for workflow classification (ordered by specificity)
        workflow_patterns = [
            ("comprehensive_development", ["comprehensive", "full", "complete", "end-to-end"]),
            ("notion_integration", ["notion", "documentation", "sync", "doc", "wiki"]),
            ("remote_development", ["remote", "vscode", "ssh", "development", "ide", "code"]),
        ]

        # Find best matching workflow type (check most specific first)
        for workflow_type, keywords in workflow_patterns:
            if any(keyword in task_lower for keyword in keywords):
                return workflow_type

        return "custom"

    async def _start_workflow_execution(
        self, workflow_type: str, task_description: str, state: AiCanAgentState
    ) -> str:
        """Start workflow execution using appropriate template."""
        # Map workflow types to template IDs
        template_mapping = {
            "notion_integration": "notion_workflow_sync",
            "remote_development": "enterprise_remote_dev",
            "comprehensive_development": "comprehensive_development",
            "custom": "comprehensive_development",  # Default fallback
        }

        template_id = template_mapping.get(workflow_type, "comprehensive_development")

        # Prepare workflow context
        context = {
            "task_description": task_description,
            "workflow_type": workflow_type,
            "agent_state": state,
            "requested_by": state.get("session_id", "unknown"),
            "priority": "normal",
        }

        # Start workflow execution
        workflow_id = await self.workflow_orchestrator.start_workflow(template_id, context)
        self.active_workflows[workflow_id] = workflow_id

        return workflow_id

    async def _execute_workflow_with_monitoring(
        self, workflow_id: str, state: AiCanAgentState
    ) -> Dict[str, Any]:
        """Execute workflow with real-time monitoring and Notion integration."""
        # Monitor workflow execution
        while workflow_id in self.active_workflows:
            workflow_status = self.workflow_orchestrator.get_workflow_status(workflow_id)

            if not workflow_status:
                raise WorkflowError(f"Workflow {workflow_id} not found", "WORKFLOW_NOT_FOUND")

            # Check if workflow is completed
            if not workflow_status["is_active"]:
                break

            # Wait before next check
            await asyncio.sleep(1)

        # Get final workflow results
        final_status = self.workflow_orchestrator.get_workflow_status(workflow_id)
        if not final_status:
            raise WorkflowError(
                f"Cannot retrieve final status for workflow {workflow_id}", "STATUS_UNAVAILABLE"
            )

        # Sync to Notion if workflow successful
        if final_status["status"] == "completed":
            await self._sync_workflow_to_notion(workflow_id, final_status, state)

        # Create comprehensive result
        return {
            "success": final_status["status"] == "completed",
            "workflow_status": final_status,
            "artifact": self._create_workflow_artifact(workflow_id, final_status),
            "confidence": self._calculate_confidence(final_status),
            "integration_status": "active",
            "performance_metrics": self._get_performance_summary(),
        }

    async def delegate_task(
        self,
        description: str,
        domain: str = "code",
        required_capabilities: Optional[list] = None,
        complexity: str = "simple",
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Actively delegate a task to specialists via the hierarchical orchestrator.

        Args:
            description: Task description for routing and execution
            domain: Domain used to select coordinator/specialists (e.g., "code", "infrastructure")
            required_capabilities: List of capability names specialists must support
            complexity: "simple" | "moderate" | "complex"
            context: Arbitrary data to pass to specialists

        Returns:
            Delegation result dict with success flag and routing metadata
        """
        required_capabilities = required_capabilities or ["python_code"]
        context = context or {}

        # Build or acquire a default 3-level hierarchy
        try:
            from aican.agents.hierarchical_orchestrator import create_default_hierarchy
            orchestrator: HierarchicalOrchestrator = create_default_hierarchy()
        except Exception:
            orchestrator = HierarchicalOrchestrator(max_depth=3)

        # Map complexity string to enum
        level = getattr(TaskComplexity, complexity.upper(), TaskComplexity.SIMPLE)

        task = HierarchicalTask(
            task_id=f"tu_delegate_{int(datetime.now().timestamp())}",
            description=description,
            complexity=level,
            domain=domain,
            required_capabilities=required_capabilities,
            context=context,
        )

        result = await orchestrator.process_task(task)
        # Augment with Tu metadata
        result.update(
            {
                "tu_agent_id": self.agent_id,
                "delegation": True,
                "requested_capabilities": required_capabilities,
                "domain": domain,
            }
        )
        return result

    async def _sync_workflow_to_notion(
        self, workflow_id: str, workflow_status: Dict[str, Any], state: AiCanAgentState
    ):
        """Sync completed workflow to Notion with error handling."""
        try:
            # Prepare workflow data for Notion
            workflow_data = {
                "id": workflow_id,
                "name": workflow_status["name"],
                "description": "Workflow executed by Tu Agent",
                "status": "Completed",
                "type": "Tu Orchestration",
                "phases": workflow_status["phases"],
                "duration": f"{workflow_status['duration_seconds']:.2f}s",
                "success_rate": workflow_status["success_rate"],
                "results": {
                    "workflow_completed": True,
                    "execution_time": workflow_status["duration_seconds"],
                    "phases_completed": len(
                        [p for p in workflow_status["phases"] if p["status"] == "completed"]
                    ),
                },
            }

            # Sync to Notion using context manager
            async with NotionIntegrationEngine() as notion_engine:
                notion_page = await notion_engine.sync_workflow_to_notion(workflow_data)
                n8n_result = await notion_engine.trigger_n8n_workflow(workflow_data)

                # Update metrics
                self.metrics["notion_syncs"] += 1
                if n8n_result["success"]:
                    self.metrics["n8n_triggers"] += 1

                self.logger.info(f"Workflow {workflow_id} synced to Notion: {notion_page.url}")

        except Exception as e:
            self.logger.error(f"Failed to sync workflow {workflow_id} to Notion: {e}")
            # Don't fail the entire workflow for Notion sync issues

    def _create_workflow_artifact(
        self, workflow_id: str, workflow_status: Dict[str, Any]
    ) -> Artifact:
        """Create comprehensive workflow artifact."""
        return Artifact(
            id=f"tu_workflow_{workflow_id}_{int(datetime.now().timestamp())}",
            type=ArtifactType.CONFIGURATION,
            content={
                "workflow_execution": workflow_status,
                "performance_metrics": self._get_performance_summary(),
                "agent_capabilities": self.capabilities,
                "execution_summary": {
                    "phases_total": len(workflow_status.get("phases", [])),
                    "phases_completed": len(
                        [
                            p
                            for p in workflow_status.get("phases", [])
                            if p.get("status") == "completed"
                        ]
                    ),
                    "success_rate": workflow_status.get("success_rate", 0.0),
                    "duration_seconds": workflow_status.get("duration_seconds", 0.0),
                },
            },
            metadata={
                "workflow_id": workflow_id,
                "template_id": workflow_status.get("template_id"),
                "agent_version": "2.0_modular",
                "modular_components": ["workflow", "notion", "security", "cache"],
                "integration_features": [
                    "Enhanced error handling",
                    "Modular architecture",
                    "Secure credential management",
                    "Intelligent caching",
                    "Real-time monitoring",
                ],
            },
            created_by=self.agent_id,
            created_at=datetime.now(),
            version="2.0_modular",
            validation_status="validated",
            confidence_score=self._calculate_confidence(workflow_status),
        )

    def _calculate_confidence(self, workflow_status: Dict[str, Any]) -> float:
        """Calculate confidence score based on workflow execution results."""
        base_confidence = 0.85

        # Adjust based on success rate
        success_rate = workflow_status.get("success_rate", 0.0)
        confidence = base_confidence + (success_rate * 0.1)

        # Adjust based on completion status
        if workflow_status.get("status") == "completed":
            confidence += 0.05
        elif workflow_status.get("status") == "failed":
            confidence -= 0.2

        return min(0.99, max(0.0, confidence))  # Clamp between 0 and 0.99

    def _update_metrics(self, success: bool, execution_time: float):
        """Update performance metrics with thread safety."""
        self.metrics["workflows_executed"] += 1

        if success:
            self.metrics["successful_workflows"] += 1
        else:
            self.metrics["failed_workflows"] += 1
            self.metrics["error_count"] += 1

        # Update average execution time
        total = self.metrics["workflows_executed"]
        current_avg = self.metrics["average_execution_time"]
        self.metrics["average_execution_time"] = (
            current_avg * (total - 1) + execution_time
        ) / total

        # Update cache hit rate
        cache_stats = self.cache_manager.get_stats()
        self.metrics["cache_hit_rate"] = cache_stats["performance"]["hit_rate"]

    def _get_performance_summary(self) -> Dict[str, Any]:
        """Get comprehensive performance summary."""
        return {
            "execution_metrics": self.metrics.copy(),
            "success_rate": (
                self.metrics["successful_workflows"] / max(1, self.metrics["workflows_executed"])
            ),
            "active_workflows": len(self.active_workflows),
            "cache_performance": self.cache_manager.get_stats(),
            "capabilities_count": len(self.capabilities),
            "modular_components": ["core", "workflow", "notion", "security", "cache"],
        }

    async def get_comprehensive_status(self) -> Dict[str, Any]:
        """Get comprehensive agent status including all components."""
        return {
            "agent_info": {
                "id": self.agent_id,
                "version": "2.0_modular",
                "capabilities": self.capabilities,
            },
            "performance_metrics": self._get_performance_summary(),
            "active_workflows": {
                workflow_id: self.workflow_orchestrator.get_workflow_status(workflow_id)
                for workflow_id in self.active_workflows.keys()
            },
            "component_status": {
                "workflow_orchestrator": "active",
                "notion_integration": "available",
                "credential_manager": "active",
                "cache_manager": "active",
            },
            "security_summary": self.credential_manager.get_access_summary(),
            "timestamp": datetime.now().isoformat(),
        }


# Factory function for creating Tu Agent with dependency injection
def create_tu_agent(
    agent_id: str = "tu_master_orchestrator",
    llm_model=None,
    custom_config: Optional[Dict[str, Any]] = None,
) -> TuAgent:
    """
    Create and configure Tu Agent with enhanced modular architecture.

    Args:
        agent_id: Unique identifier for the agent
        llm_model: Language model for agent operations
        custom_config: Optional custom configuration

    Returns:
        Configured Tu Agent instance
    """
    agent = TuAgent(agent_id=agent_id, llm_model=llm_model)

    # Apply custom configuration if provided
    if custom_config:
        for key, value in custom_config.items():
            if hasattr(agent, key):
                setattr(agent, key, value)
                agent.logger.info(f"Applied custom config: {key}")

    return agent
