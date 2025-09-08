#!/usr/bin/env python3
"""
XDO Framework Implementation
Experience, Data, Operations layers for enterprise multi-agent orchestration
Following SOLID principles and enterprise architecture patterns
"""

import asyncio
import hashlib
import json
import logging
import time
import uuid
import weakref
from abc import ABC, abstractmethod
from contextlib import asynccontextmanager
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, AsyncIterator, Callable, Dict, List, Optional, Tuple, Union

from langgraph_orchestration import (
    LangGraphOrchestrator,
    OrchestrationPattern,
    OrchestrationState,
    WorkflowDefinition,
    WorkflowTemplates,
    WorkflowType,
)

# Import our orchestration components
from shared_memory_layer import AgentId, ContextId, SessionId, SharedMemoryLayer


class LayerType(Enum):
    """XDO Framework layers"""

    EXPERIENCE = "experience"  # User interaction and workflow orchestration
    DATA = "data"  # Knowledge management and context persistence
    OPERATIONS = "operations"  # Agent lifecycle, monitoring, and governance


class ExperienceLevel(Enum):
    """User experience complexity levels"""

    BASIC = "basic"  # Simple single-step operations
    INTERMEDIATE = "intermediate"  # Multi-step workflows with guidance
    ADVANCED = "advanced"  # Complex orchestrated workflows
    EXPERT = "expert"  # Full system control and customization


@dataclass
class UserIntent:
    """Represents user intent and requirements"""

    id: str
    user_id: str
    description: str
    intent_type: str
    complexity_level: ExperienceLevel
    parameters: Dict[str, Any]
    constraints: Dict[str, Any]
    expected_outcomes: List[str]
    timestamp: float

    def to_dict(self) -> Dict[str, Any]:
        result = asdict(self)
        result["complexity_level"] = self.complexity_level.value
        return result


@dataclass
class KnowledgeArtifact:
    """Represents knowledge stored in the data layer"""

    id: str
    type: str  # workflow_template, agent_capability, domain_knowledge, etc.
    content: Dict[str, Any]
    metadata: Dict[str, Any]
    version: str
    created_by: str
    created_at: float
    updated_at: float
    access_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class OperationalMetric:
    """Represents operational metrics and KPIs"""

    metric_name: str
    value: float
    unit: str
    timestamp: float
    agent_id: Optional[str] = None
    workflow_id: Optional[str] = None
    tags: Dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ===== EXPERIENCE LAYER =====


class IExperienceLayer(ABC):
    """Interface for the Experience Layer"""

    @abstractmethod
    async def interpret_user_intent(
        self, user_input: str, user_id: str, context: Dict[str, Any]
    ) -> UserIntent:
        """Interpret natural language user input into structured intent"""
        pass

    @abstractmethod
    async def recommend_workflow(self, intent: UserIntent) -> WorkflowDefinition:
        """Recommend optimal workflow based on user intent"""
        pass

    @abstractmethod
    async def orchestrate_execution(
        self, workflow: WorkflowDefinition, intent: UserIntent
    ) -> AsyncIterator[Dict[str, Any]]:
        """Orchestrate workflow execution with real-time updates"""
        pass

    @abstractmethod
    async def provide_guidance(
        self, user_id: str, current_step: str, context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Provide contextual guidance to users"""
        pass


class ExperienceLayer(IExperienceLayer):
    """
    Experience Layer: User interaction and workflow orchestration
    Provides intelligent user experience with adaptive guidance
    """

    def __init__(self, orchestrator: LangGraphOrchestrator, data_layer: "IDataLayer"):
        self.orchestrator = orchestrator
        self.data_layer = data_layer
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self.user_sessions: Dict[str, Dict[str, Any]] = {}
        self.intent_history: Dict[str, List[UserIntent]] = {}

    async def interpret_user_intent(
        self, user_input: str, user_id: str, context: Dict[str, Any]
    ) -> UserIntent:
        """Interpret natural language user input into structured intent"""

        # Analyze user input to extract intent
        intent_analysis = await self._analyze_user_input(user_input, user_id, context)

        # Determine complexity level based on input and user history
        complexity_level = await self._determine_complexity_level(user_input, user_id)

        # Extract parameters and constraints
        parameters = await self._extract_parameters(user_input, intent_analysis)
        constraints = await self._extract_constraints(user_input, context)
        expected_outcomes = await self._extract_expected_outcomes(
            user_input, intent_analysis
        )

        intent = UserIntent(
            id=f"intent_{uuid.uuid4().hex[:12]}",
            user_id=user_id,
            description=user_input,
            intent_type=intent_analysis.get("type", "general"),
            complexity_level=complexity_level,
            parameters=parameters,
            constraints=constraints,
            expected_outcomes=expected_outcomes,
            timestamp=time.time(),
        )

        # Store intent in history
        if user_id not in self.intent_history:
            self.intent_history[user_id] = []
        self.intent_history[user_id].append(intent)

        # Update user session
        await self._update_user_session(user_id, intent)

        self.logger.info(
            f"Interpreted intent {intent.id} for user {user_id}: {intent.intent_type}"
        )
        return intent

    async def recommend_workflow(self, intent: UserIntent) -> WorkflowDefinition:
        """Recommend optimal workflow based on user intent"""

        # Get user's experience level and preferences
        user_profile = await self._get_user_profile(intent.user_id)

        # Analyze intent to determine workflow requirements
        workflow_requirements = await self._analyze_workflow_requirements(intent)

        # Check for existing templates that match requirements
        template_match = await self._find_matching_template(workflow_requirements)

        if template_match:
            # Customize existing template
            workflow = await self._customize_template(
                template_match, intent, workflow_requirements
            )
        else:
            # Create new workflow from scratch
            workflow = await self._create_custom_workflow(intent, workflow_requirements)

        # Store workflow recommendation in data layer for learning
        await self.data_layer.store_artifact(
            KnowledgeArtifact(
                id=f"recommendation_{workflow.id}",
                type="workflow_recommendation",
                content={
                    "intent": intent.to_dict(),
                    "workflow": workflow.to_dict(),
                    "requirements": workflow_requirements,
                    "user_profile": user_profile,
                },
                metadata={"recommendation_timestamp": time.time()},
                version="1.0",
                created_by="experience_layer",
                created_at=time.time(),
                updated_at=time.time(),
            )
        )

        self.logger.info(f"Recommended workflow {workflow.id} for intent {intent.id}")
        return workflow

    async def orchestrate_execution(
        self, workflow: WorkflowDefinition, intent: UserIntent
    ) -> AsyncIterator[Dict[str, Any]]:
        """Orchestrate workflow execution with real-time updates"""

        session_id = f"exp_session_{uuid.uuid4().hex[:12]}"

        # Prepare initial context from intent
        initial_context = {
            "user_intent": intent.to_dict(),
            "user_id": intent.user_id,
            **intent.parameters,
        }

        # Start workflow execution
        self.logger.info(f"Starting orchestrated execution for workflow {workflow.id}")

        try:
            # Execute workflow and stream updates
            execution_task = asyncio.create_task(
                self.orchestrator.execute_workflow(
                    workflow, initial_context, session_id
                )
            )

            # Stream real-time updates
            async for update in self.orchestrator.stream_workflow_updates(workflow.id):
                # Enhance update with experience layer information
                enhanced_update = await self._enhance_workflow_update(update, intent)
                yield enhanced_update

                # Provide contextual guidance if needed
                if update.get("workflow_status") in [
                    "failed",
                    "completed_with_warnings",
                ]:
                    guidance = await self.provide_guidance(
                        intent.user_id, update.get("current_step", ""), update
                    )
                    yield {"type": "guidance", "content": guidance}

            # Get final result
            final_result = await execution_task

            # Store execution results for learning
            await self._store_execution_results(workflow, intent, final_result)

            # Provide final summary
            summary = await self._generate_execution_summary(final_result, intent)
            yield {"type": "summary", "content": summary}

        except Exception as e:
            self.logger.error(f"Orchestrated execution failed: {e}")
            error_response = {
                "type": "error",
                "content": {
                    "error": str(e),
                    "workflow_id": workflow.id,
                    "intent_id": intent.id,
                    "timestamp": time.time(),
                },
            }
            yield error_response

    async def provide_guidance(
        self, user_id: str, current_step: str, context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Provide contextual guidance to users"""

        user_profile = await self._get_user_profile(user_id)
        experience_level = user_profile.get("experience_level", ExperienceLevel.BASIC)

        # Generate guidance based on current context and user level
        guidance = {
            "step": current_step,
            "experience_level": experience_level.value,
            "recommendations": [],
            "next_steps": [],
            "resources": [],
            "timestamp": time.time(),
        }

        # Contextual guidance based on workflow status
        workflow_status = context.get("workflow_status", "unknown")

        if workflow_status == "failed":
            guidance["recommendations"] = [
                "Review error messages for specific issues",
                "Check input parameters and constraints",
                "Consider simplifying the workflow",
            ]
            guidance["next_steps"] = [
                "Address critical errors first",
                "Retry with modified parameters",
                "Contact support if issues persist",
            ]
        elif workflow_status == "completed_with_warnings":
            guidance["recommendations"] = [
                "Review warnings to ensure quality",
                "Consider running additional validation",
                "Monitor system performance",
            ]
            guidance["next_steps"] = [
                "Review and address warnings",
                "Proceed with deployment if acceptable",
                "Set up monitoring for deployed system",
            ]
        elif workflow_status == "executing":
            guidance["recommendations"] = [
                "Monitor progress in real-time",
                "Be patient during complex operations",
                "Prepare for next steps",
            ]
            guidance["next_steps"] = [
                "Wait for current step to complete",
                "Review intermediate results",
                "Prepare deployment environment",
            ]

        # Add experience-level specific guidance
        if experience_level == ExperienceLevel.BASIC:
            guidance["resources"] = [
                "Getting Started Guide",
                "Basic Tutorial Videos",
                "FAQ for Common Issues",
            ]
        elif experience_level == ExperienceLevel.EXPERT:
            guidance["resources"] = [
                "Advanced Configuration Options",
                "API Documentation",
                "System Architecture Details",
            ]

        return guidance

    async def _analyze_user_input(
        self, user_input: str, user_id: str, context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze user input to extract intent type and details"""

        # Simple keyword-based analysis (can be enhanced with NLP/LLM)
        keywords = user_input.lower().split()

        intent_analysis = {
            "type": "general",
            "confidence": 0.5,
            "entities": [],
            "actions": [],
        }

        # Determine intent type based on keywords
        if any(
            word in keywords for word in ["build", "create", "develop", "implement"]
        ):
            intent_analysis["type"] = "development"
            intent_analysis["confidence"] = 0.8
            intent_analysis["actions"] = ["build", "develop"]
        elif any(word in keywords for word in ["test", "validate", "verify", "check"]):
            intent_analysis["type"] = "validation"
            intent_analysis["confidence"] = 0.8
            intent_analysis["actions"] = ["test", "validate"]
        elif any(word in keywords for word in ["secure", "security", "audit", "scan"]):
            intent_analysis["type"] = "security"
            intent_analysis["confidence"] = 0.8
            intent_analysis["actions"] = ["secure", "audit"]
        elif any(
            word in keywords for word in ["optimize", "performance", "improve", "speed"]
        ):
            intent_analysis["type"] = "optimization"
            intent_analysis["confidence"] = 0.8
            intent_analysis["actions"] = ["optimize", "improve"]
        elif any(
            word in keywords for word in ["plan", "design", "analyze", "architect"]
        ):
            intent_analysis["type"] = "planning"
            intent_analysis["confidence"] = 0.8
            intent_analysis["actions"] = ["plan", "design"]

        # Extract entities (simple implementation)
        for word in keywords:
            if word in [
                "app",
                "application",
                "system",
                "service",
                "api",
                "website",
                "database",
            ]:
                intent_analysis["entities"].append({"type": "target", "value": word})

        return intent_analysis

    async def _determine_complexity_level(
        self, user_input: str, user_id: str
    ) -> ExperienceLevel:
        """Determine appropriate complexity level for user"""

        # Check user history
        user_history = self.intent_history.get(user_id, [])

        # Simple heuristics (can be enhanced with ML)
        if len(user_history) == 0:
            return ExperienceLevel.BASIC
        elif len(user_history) < 5:
            return ExperienceLevel.INTERMEDIATE
        elif len(user_history) < 15:
            return ExperienceLevel.ADVANCED
        else:
            return ExperienceLevel.EXPERT

    async def _extract_parameters(
        self, user_input: str, intent_analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Extract parameters from user input"""
        parameters = {}

        # Extract entities as parameters
        for entity in intent_analysis.get("entities", []):
            parameters[entity["type"]] = entity["value"]

        # Extract common parameters
        if "timeline" in user_input.lower():
            # Simple extraction - can be enhanced
            if "week" in user_input.lower():
                parameters["timeline"] = "1 week"
            elif "month" in user_input.lower():
                parameters["timeline"] = "1 month"

        if "budget" in user_input.lower():
            # Extract budget information
            import re

            budget_match = re.search(r"\$(\d+(?:,\d{3})*)", user_input)
            if budget_match:
                parameters["budget"] = budget_match.group(0)

        return parameters

    async def _extract_constraints(
        self, user_input: str, context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Extract constraints from user input and context"""
        constraints = {}

        # Common constraints
        if "secure" in user_input.lower() or "security" in user_input.lower():
            constraints["security_required"] = True

        if "fast" in user_input.lower() or "performance" in user_input.lower():
            constraints["performance_critical"] = True

        if "cost" in user_input.lower() or "budget" in user_input.lower():
            constraints["budget_conscious"] = True

        # Extract from context
        if "resource_limits" in context:
            constraints.update(context["resource_limits"])

        return constraints

    async def _extract_expected_outcomes(
        self, user_input: str, intent_analysis: Dict[str, Any]
    ) -> List[str]:
        """Extract expected outcomes from user input"""
        outcomes = []

        intent_type = intent_analysis.get("type", "general")

        if intent_type == "development":
            outcomes = ["working application", "deployable artifacts", "documentation"]
        elif intent_type == "validation":
            outcomes = ["test results", "quality report", "validation summary"]
        elif intent_type == "security":
            outcomes = [
                "security report",
                "vulnerability assessment",
                "compliance status",
            ]
        elif intent_type == "optimization":
            outcomes = [
                "performance report",
                "optimization recommendations",
                "improved metrics",
            ]
        elif intent_type == "planning":
            outcomes = ["project plan", "task breakdown", "timeline estimate"]
        else:
            outcomes = ["completed task", "results summary"]

        return outcomes

    async def _update_user_session(self, user_id: str, intent: UserIntent):
        """Update user session with new intent"""
        if user_id not in self.user_sessions:
            self.user_sessions[user_id] = {
                "created_at": time.time(),
                "last_activity": time.time(),
                "intent_count": 0,
                "complexity_progression": [],
            }

        session = self.user_sessions[user_id]
        session["last_activity"] = time.time()
        session["intent_count"] += 1
        session["complexity_progression"].append(intent.complexity_level.value)
        session["latest_intent"] = intent.to_dict()

    async def _get_user_profile(self, user_id: str) -> Dict[str, Any]:
        """Get user profile and preferences"""
        session = self.user_sessions.get(user_id, {})
        history = self.intent_history.get(user_id, [])

        # Determine experience level from session
        complexity_progression = session.get("complexity_progression", [])
        if complexity_progression:
            latest_complexity = complexity_progression[-1]
            experience_level = ExperienceLevel(latest_complexity)
        else:
            experience_level = ExperienceLevel.BASIC

        return {
            "user_id": user_id,
            "experience_level": experience_level,
            "total_intents": len(history),
            "session_data": session,
            "preferences": {
                "workflow_type": self._infer_preferred_workflow_type(history),
                "communication_style": self._infer_communication_style(user_id),
            },
        }

    async def _analyze_workflow_requirements(
        self, intent: UserIntent
    ) -> Dict[str, Any]:
        """Analyze intent to determine workflow requirements"""
        requirements = {
            "agent_types_needed": [],
            "workflow_type": WorkflowType.SEQUENTIAL,
            "estimated_complexity": "medium",
            "estimated_duration": "1 hour",
        }

        # Determine required agents based on intent type
        if intent.intent_type == "development":
            requirements["agent_types_needed"] = ["planner", "builder", "qa"]
            requirements["workflow_type"] = WorkflowType.SEQUENTIAL
        elif intent.intent_type == "validation":
            requirements["agent_types_needed"] = ["qa", "security"]
            requirements["workflow_type"] = WorkflowType.PARALLEL
        elif intent.intent_type == "security":
            requirements["agent_types_needed"] = ["security", "qa"]
            requirements["workflow_type"] = WorkflowType.SEQUENTIAL
        elif intent.intent_type == "optimization":
            requirements["agent_types_needed"] = ["performance", "builder"]
            requirements["workflow_type"] = WorkflowType.INTELLIGENT
        elif intent.intent_type == "planning":
            requirements["agent_types_needed"] = ["planner"]
            requirements["workflow_type"] = WorkflowType.SEQUENTIAL
        else:
            # Default comprehensive workflow
            requirements["agent_types_needed"] = [
                "planner",
                "builder",
                "qa",
                "security",
                "performance",
            ]
            requirements["workflow_type"] = WorkflowType.INTELLIGENT

        # Adjust complexity based on user level
        if intent.complexity_level == ExperienceLevel.BASIC:
            requirements["estimated_complexity"] = "low"
            requirements["workflow_type"] = WorkflowType.SEQUENTIAL
        elif intent.complexity_level == ExperienceLevel.EXPERT:
            requirements["estimated_complexity"] = "high"
            requirements["workflow_type"] = WorkflowType.INTELLIGENT

        return requirements

    async def _find_matching_template(
        self, requirements: Dict[str, Any]
    ) -> Optional[WorkflowDefinition]:
        """Find existing workflow template that matches requirements"""

        # Check predefined templates
        templates = {
            "development": WorkflowTemplates.create_full_development_pipeline(),
            "security": WorkflowTemplates.create_security_audit_workflow(),
            "optimization": WorkflowTemplates.create_intelligent_optimization_workflow(),
        }

        # Simple matching logic
        needed_agents = set(requirements.get("agent_types_needed", []))

        for template_name, template in templates.items():
            template_agents = set(at.value for at in template.agent_sequence)

            # Check if template covers needed agents
            if needed_agents.issubset(template_agents):
                return template

        return None

    async def _customize_template(
        self,
        template: WorkflowDefinition,
        intent: UserIntent,
        requirements: Dict[str, Any],
    ) -> WorkflowDefinition:
        """Customize existing template based on intent"""

        # Create customized workflow
        customized = WorkflowDefinition(
            id=f"customized_{template.id}_{uuid.uuid4().hex[:8]}",
            name=f"Custom {template.name} for {intent.user_id}",
            description=f"Customized workflow based on: {intent.description}",
            workflow_type=requirements.get("workflow_type", template.workflow_type),
            orchestration_pattern=template.orchestration_pattern,
            agent_sequence=template.agent_sequence,  # Can be filtered based on requirements
            dependencies=template.dependencies,
            timeout_seconds=template.timeout_seconds,
            retry_policy=template.retry_policy,
            success_criteria=template.success_criteria,
        )

        # Apply user preferences
        if intent.complexity_level == ExperienceLevel.BASIC:
            customized.retry_policy["continue_on_failure"] = True
            customized.success_criteria["min_successful_agents"] = (
                len(customized.agent_sequence) // 3
            )
        elif intent.complexity_level == ExperienceLevel.EXPERT:
            customized.retry_policy["continue_on_failure"] = False
            customized.success_criteria["min_successful_agents"] = len(
                customized.agent_sequence
            )

        return customized

    async def _create_custom_workflow(
        self, intent: UserIntent, requirements: Dict[str, Any]
    ) -> WorkflowDefinition:
        """Create custom workflow from scratch"""

        from specialized_agents import AgentType

        # Map string agent names to AgentType enums
        agent_type_map = {
            "planner": AgentType.PLANNER,
            "builder": AgentType.BUILDER,
            "qa": AgentType.QA,
            "security": AgentType.SECURITY,
            "performance": AgentType.PERFORMANCE,
        }

        agent_sequence = [
            agent_type_map[agent_name]
            for agent_name in requirements.get("agent_types_needed", [])
            if agent_name in agent_type_map
        ]

        return WorkflowDefinition(
            id=f"custom_{intent.id}_{uuid.uuid4().hex[:8]}",
            name=f"Custom workflow for {intent.user_id}",
            description=f"Custom workflow: {intent.description}",
            workflow_type=requirements.get("workflow_type", WorkflowType.SEQUENTIAL),
            orchestration_pattern=OrchestrationPattern.PIPELINE,
            agent_sequence=agent_sequence,
            dependencies={},
            timeout_seconds=7200,  # 2 hours
            retry_policy={"continue_on_failure": True, "max_retries": 2},
            success_criteria={
                "min_successful_agents": max(1, len(agent_sequence) // 2)
            },
        )

    async def _enhance_workflow_update(
        self, update: OrchestrationState, intent: UserIntent
    ) -> Dict[str, Any]:
        """Enhance workflow update with experience layer information"""

        enhanced = {
            "type": "workflow_update",
            "workflow_id": update["workflow_id"],
            "session_id": update["session_id"],
            "status": update["workflow_status"],
            "current_step": update.get("current_step", ""),
            "progress": self._calculate_progress(update),
            "user_context": {
                "intent_id": intent.id,
                "user_id": intent.user_id,
                "complexity_level": intent.complexity_level.value,
            },
            "timestamp": update["updated_at"],
            "raw_update": update,
        }

        return enhanced

    async def _store_execution_results(
        self,
        workflow: WorkflowDefinition,
        intent: UserIntent,
        result: OrchestrationState,
    ):
        """Store execution results for learning"""

        execution_artifact = KnowledgeArtifact(
            id=f"execution_{workflow.id}_{intent.id}",
            type="execution_result",
            content={
                "workflow": workflow.to_dict(),
                "intent": intent.to_dict(),
                "result": result,
                "success": result["workflow_status"] == "completed",
                "performance_metrics": result.get("performance_metrics", {}),
            },
            metadata={
                "execution_timestamp": time.time(),
                "user_id": intent.user_id,
                "complexity_level": intent.complexity_level.value,
            },
            version="1.0",
            created_by="experience_layer",
            created_at=time.time(),
            updated_at=time.time(),
        )

        await self.data_layer.store_artifact(execution_artifact)

    async def _generate_execution_summary(
        self, result: OrchestrationState, intent: UserIntent
    ) -> Dict[str, Any]:
        """Generate execution summary for user"""

        summary = {
            "workflow_status": result["workflow_status"],
            "intent_fulfilled": result["workflow_status"] == "completed",
            "execution_time": result.get("performance_metrics", {}).get(
                "total_execution_time", 0
            ),
            "steps_completed": result.get("performance_metrics", {}).get(
                "steps_completed", 0
            ),
            "steps_failed": result.get("performance_metrics", {}).get(
                "steps_failed", 0
            ),
            "user_outcomes": [],
            "recommendations": [],
            "timestamp": time.time(),
        }

        # Map outcomes based on results
        if result["workflow_status"] == "completed":
            summary["user_outcomes"] = intent.expected_outcomes
            summary["recommendations"] = [
                "Results are ready for use",
                "Consider setting up monitoring",
                "Review documentation for maintenance",
            ]
        elif result["workflow_status"] == "completed_with_warnings":
            summary["user_outcomes"] = [
                f"Partial: {outcome}" for outcome in intent.expected_outcomes
            ]
            summary["recommendations"] = [
                "Review warnings before proceeding",
                "Consider additional validation",
                "Monitor system closely after deployment",
            ]
        else:
            summary["user_outcomes"] = ["Workflow failed - outcomes not achieved"]
            summary["recommendations"] = [
                "Review error messages",
                "Adjust parameters and retry",
                "Contact support if issues persist",
            ]

        return summary

    def _calculate_progress(self, update: OrchestrationState) -> float:
        """Calculate workflow progress percentage"""
        total_steps = len(update.get("step_history", []))
        if total_steps == 0:
            return 0.0

        completed_steps = len(
            [
                step
                for step in update.get("step_history", [])
                if step.startswith("completed_")
            ]
        )

        return min(1.0, completed_steps / max(1, total_steps - completed_steps))

    def _infer_preferred_workflow_type(self, history: List[UserIntent]) -> WorkflowType:
        """Infer user's preferred workflow type from history"""
        if not history:
            return WorkflowType.SEQUENTIAL

        # Simple heuristic based on complexity levels
        complexity_levels = [
            intent.complexity_level for intent in history[-5:]
        ]  # Last 5

        if all(cl == ExperienceLevel.BASIC for cl in complexity_levels):
            return WorkflowType.SEQUENTIAL
        elif any(cl == ExperienceLevel.EXPERT for cl in complexity_levels):
            return WorkflowType.INTELLIGENT
        else:
            return WorkflowType.PARALLEL

    def _infer_communication_style(self, user_id: str) -> str:
        """Infer user's preferred communication style"""
        session = self.user_sessions.get(user_id, {})
        intent_count = session.get("intent_count", 0)

        if intent_count <= 2:
            return "detailed"  # New users need more explanation
        elif intent_count <= 10:
            return "balanced"  # Regular users want balance
        else:
            return "concise"  # Experienced users prefer brevity


# ===== DATA LAYER =====


class IDataLayer(ABC):
    """Interface for the Data Layer"""

    @abstractmethod
    async def store_artifact(self, artifact: KnowledgeArtifact) -> bool:
        """Store knowledge artifact"""
        pass

    @abstractmethod
    async def retrieve_artifact(self, artifact_id: str) -> Optional[KnowledgeArtifact]:
        """Retrieve knowledge artifact by ID"""
        pass

    @abstractmethod
    async def query_artifacts(self, query: Dict[str, Any]) -> List[KnowledgeArtifact]:
        """Query artifacts by criteria"""
        pass

    @abstractmethod
    async def update_artifact(self, artifact_id: str, updates: Dict[str, Any]) -> bool:
        """Update existing artifact"""
        pass

    @abstractmethod
    async def get_knowledge_graph(self, domain: str) -> Dict[str, Any]:
        """Get knowledge graph for a domain"""
        pass


class DataLayer(IDataLayer):
    """
    Data Layer: Knowledge management and context persistence
    Provides intelligent knowledge storage and retrieval
    """

    def __init__(self, memory_layer: SharedMemoryLayer):
        self.memory_layer = memory_layer
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self.artifacts_cache: Dict[str, KnowledgeArtifact] = {}
        self.knowledge_graphs: Dict[str, Dict[str, Any]] = {}

    async def store_artifact(self, artifact: KnowledgeArtifact) -> bool:
        """Store knowledge artifact with intelligent indexing"""
        try:
            # Store in shared memory
            entry_id = await self.memory_layer.store_context(
                agent_id="data_layer",
                context_id=f"artifact_{artifact.type}",
                session_id=artifact.id,
                data=artifact.to_dict(),
                ttl_seconds=30 * 24 * 3600,  # Keep for 30 days
                priority=4,  # High priority for knowledge
            )

            # Update cache
            self.artifacts_cache[artifact.id] = artifact

            # Update knowledge graph
            await self._update_knowledge_graph(artifact)

            self.logger.info(f"Stored artifact {artifact.id} of type {artifact.type}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to store artifact {artifact.id}: {e}")
            return False

    async def retrieve_artifact(self, artifact_id: str) -> Optional[KnowledgeArtifact]:
        """Retrieve knowledge artifact with access tracking"""

        # Check cache first
        if artifact_id in self.artifacts_cache:
            artifact = self.artifacts_cache[artifact_id]
            artifact.access_count += 1
            return artifact

        # Retrieve from memory layer
        contexts = await self.memory_layer.get_agent_context(
            agent_id="data_layer", session_id=artifact_id
        )

        if contexts:
            artifact_data = contexts[0]  # Most recent
            artifact = KnowledgeArtifact(**artifact_data)
            artifact.access_count += 1

            # Update cache
            self.artifacts_cache[artifact_id] = artifact

            return artifact

        return None

    async def query_artifacts(self, query: Dict[str, Any]) -> List[KnowledgeArtifact]:
        """Query artifacts with intelligent filtering"""

        # Get all artifacts from memory layer
        all_contexts = await self.memory_layer.get_agent_context(agent_id="data_layer")

        artifacts = []
        for context in all_contexts:
            try:
                artifact = KnowledgeArtifact(**context)

                # Apply query filters
                if self._matches_query(artifact, query):
                    artifacts.append(artifact)

            except Exception as e:
                self.logger.warning(f"Failed to parse artifact from context: {e}")

        # Sort by relevance and access count
        artifacts.sort(key=lambda a: (a.access_count, a.updated_at), reverse=True)

        return artifacts

    async def update_artifact(self, artifact_id: str, updates: Dict[str, Any]) -> bool:
        """Update existing artifact"""

        artifact = await self.retrieve_artifact(artifact_id)
        if not artifact:
            return False

        # Apply updates
        for key, value in updates.items():
            if hasattr(artifact, key):
                setattr(artifact, key, value)

        artifact.updated_at = time.time()

        # Store updated artifact
        return await self.store_artifact(artifact)

    async def get_knowledge_graph(self, domain: str) -> Dict[str, Any]:
        """Get knowledge graph for a domain"""

        if domain in self.knowledge_graphs:
            return self.knowledge_graphs[domain]

        # Build knowledge graph from artifacts
        artifacts = await self.query_artifacts({"domain": domain})

        graph = {
            "domain": domain,
            "nodes": [],
            "edges": [],
            "metadata": {
                "total_artifacts": len(artifacts),
                "last_updated": time.time(),
            },
        }

        # Create nodes from artifacts
        for artifact in artifacts:
            graph["nodes"].append(
                {
                    "id": artifact.id,
                    "type": artifact.type,
                    "content_summary": self._summarize_content(artifact.content),
                    "access_count": artifact.access_count,
                    "created_at": artifact.created_at,
                }
            )

        # Create edges based on relationships
        graph["edges"] = self._identify_relationships(artifacts)

        # Cache the graph
        self.knowledge_graphs[domain] = graph

        return graph

    def _matches_query(
        self, artifact: KnowledgeArtifact, query: Dict[str, Any]
    ) -> bool:
        """Check if artifact matches query criteria"""

        for key, value in query.items():
            if key == "type" and artifact.type != value:
                return False
            elif key == "created_by" and artifact.created_by != value:
                return False
            elif key == "content_contains":
                if not any(
                    value.lower() in str(v).lower() for v in artifact.content.values()
                ):
                    return False
            elif key == "min_access_count" and artifact.access_count < value:
                return False
            elif key == "domain":
                # Check if domain matches in metadata or content
                domain_found = (
                    value in artifact.metadata.get("domain", "")
                    or value in str(artifact.content).lower()
                )
                if not domain_found:
                    return False

        return True

    async def _update_knowledge_graph(self, artifact: KnowledgeArtifact):
        """Update knowledge graph with new artifact"""

        # Determine domain from artifact
        domain = artifact.metadata.get("domain", "general")

        # Invalidate cached graph to force rebuild
        if domain in self.knowledge_graphs:
            del self.knowledge_graphs[domain]

    def _summarize_content(self, content: Dict[str, Any]) -> str:
        """Create summary of artifact content"""

        # Simple summarization - can be enhanced with NLP
        summary_parts = []

        for key, value in content.items():
            if isinstance(value, str) and len(value) > 50:
                summary_parts.append(f"{key}: {value[:50]}...")
            else:
                summary_parts.append(f"{key}: {value}")

        return "; ".join(summary_parts[:3])  # Limit to 3 parts

    def _identify_relationships(
        self, artifacts: List[KnowledgeArtifact]
    ) -> List[Dict[str, Any]]:
        """Identify relationships between artifacts"""

        edges = []

        for i, artifact1 in enumerate(artifacts):
            for j, artifact2 in enumerate(artifacts[i + 1 :], i + 1):
                # Check for relationships
                relationship = self._find_relationship(artifact1, artifact2)

                if relationship:
                    edges.append(
                        {
                            "source": artifact1.id,
                            "target": artifact2.id,
                            "relationship": relationship,
                            "strength": self._calculate_relationship_strength(
                                artifact1, artifact2
                            ),
                        }
                    )

        return edges

    def _find_relationship(
        self, artifact1: KnowledgeArtifact, artifact2: KnowledgeArtifact
    ) -> Optional[str]:
        """Find relationship between two artifacts"""

        # Same type artifacts are related
        if artifact1.type == artifact2.type:
            return "same_type"

        # Check content overlap
        content1_str = str(artifact1.content).lower()
        content2_str = str(artifact2.content).lower()

        common_words = set(content1_str.split()) & set(content2_str.split())
        if len(common_words) > 5:  # Arbitrary threshold
            return "content_similarity"

        # Check temporal relationship
        time_diff = abs(artifact1.created_at - artifact2.created_at)
        if time_diff < 3600:  # Within 1 hour
            return "temporal_proximity"

        # Check creator relationship
        if artifact1.created_by == artifact2.created_by:
            return "same_creator"

        return None

    def _calculate_relationship_strength(
        self, artifact1: KnowledgeArtifact, artifact2: KnowledgeArtifact
    ) -> float:
        """Calculate strength of relationship between artifacts"""

        strength = 0.0

        # Type similarity
        if artifact1.type == artifact2.type:
            strength += 0.3

        # Access count correlation
        min_access = min(artifact1.access_count, artifact2.access_count)
        max_access = max(artifact1.access_count, artifact2.access_count)
        if max_access > 0:
            strength += 0.2 * (min_access / max_access)

        # Temporal proximity
        time_diff = abs(artifact1.created_at - artifact2.created_at)
        if time_diff < 86400:  # Within 24 hours
            strength += 0.3 * (1 - time_diff / 86400)

        # Creator relationship
        if artifact1.created_by == artifact2.created_by:
            strength += 0.2

        return min(1.0, strength)


# ===== OPERATIONS LAYER =====


class IOperationsLayer(ABC):
    """Interface for the Operations Layer"""

    @abstractmethod
    async def monitor_agent_health(self) -> Dict[str, Any]:
        """Monitor health of all agents"""
        pass

    @abstractmethod
    async def collect_metrics(self) -> List[OperationalMetric]:
        """Collect operational metrics"""
        pass

    @abstractmethod
    async def manage_lifecycle(self, action: str, target: str) -> bool:
        """Manage agent/workflow lifecycle"""
        pass

    @abstractmethod
    async def enforce_governance(self) -> Dict[str, Any]:
        """Enforce governance policies"""
        pass

    @abstractmethod
    async def generate_audit_report(
        self, time_range: Tuple[float, float]
    ) -> Dict[str, Any]:
        """Generate audit report for time range"""
        pass


class OperationsLayer(IOperationsLayer):
    """
    Operations Layer: Agent lifecycle, monitoring, and governance
    Provides enterprise-grade operations management
    """

    def __init__(
        self,
        orchestrator: LangGraphOrchestrator,
        data_layer: IDataLayer,
        memory_layer: SharedMemoryLayer,
    ):
        self.orchestrator = orchestrator
        self.data_layer = data_layer
        self.memory_layer = memory_layer
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self.metrics_buffer: List[OperationalMetric] = []
        self.governance_policies: Dict[str, Any] = {}
        self.health_status: Dict[str, Any] = {}

        # Initialize governance policies
        self._initialize_governance_policies()

    async def monitor_agent_health(self) -> Dict[str, Any]:
        """Monitor health of all agents with comprehensive checks"""

        health_report = {
            "timestamp": time.time(),
            "overall_status": "healthy",
            "agent_health": {},
            "system_health": {},
            "alerts": [],
        }

        try:
            # Check orchestrator health
            orchestrator_health = await self._check_orchestrator_health()
            health_report["system_health"]["orchestrator"] = orchestrator_health

            # Check individual agent health
            agent_summary = await self.orchestrator.get_agent_performance_summary()

            for agent_id, metrics in agent_summary.items():
                agent_health = self._assess_agent_health(agent_id, metrics)
                health_report["agent_health"][agent_id] = agent_health

                # Generate alerts for unhealthy agents
                if agent_health["status"] != "healthy":
                    health_report["alerts"].append(
                        {
                            "type": "agent_health",
                            "severity": agent_health.get("severity", "warning"),
                            "agent_id": agent_id,
                            "message": agent_health.get(
                                "message", "Agent health degraded"
                            ),
                            "timestamp": time.time(),
                        }
                    )

            # Check memory layer health
            memory_health = await self._check_memory_health()
            health_report["system_health"]["memory_layer"] = memory_health

            # Determine overall status
            all_statuses = [
                orchestrator_health.get("status", "unknown"),
                memory_health.get("status", "unknown"),
            ] + [
                ah.get("status", "unknown")
                for ah in health_report["agent_health"].values()
            ]

            if any(status == "critical" for status in all_statuses):
                health_report["overall_status"] = "critical"
            elif any(status == "degraded" for status in all_statuses):
                health_report["overall_status"] = "degraded"
            elif any(status == "warning" for status in all_statuses):
                health_report["overall_status"] = "warning"

            # Store health status
            self.health_status = health_report

            # Store in data layer for historical analysis
            health_artifact = KnowledgeArtifact(
                id=f"health_report_{int(time.time())}",
                type="health_report",
                content=health_report,
                metadata={"report_type": "system_health"},
                version="1.0",
                created_by="operations_layer",
                created_at=time.time(),
                updated_at=time.time(),
            )
            await self.data_layer.store_artifact(health_artifact)

            return health_report

        except Exception as e:
            self.logger.error(f"Health monitoring failed: {e}")
            health_report["overall_status"] = "critical"
            health_report["alerts"].append(
                {
                    "type": "monitoring_failure",
                    "severity": "critical",
                    "message": f"Health monitoring system failed: {str(e)}",
                    "timestamp": time.time(),
                }
            )
            return health_report

    async def collect_metrics(self) -> List[OperationalMetric]:
        """Collect comprehensive operational metrics"""

        metrics = []
        current_time = time.time()

        try:
            # Agent performance metrics
            agent_summary = await self.orchestrator.get_agent_performance_summary()

            for agent_id, perf_data in agent_summary.items():
                metrics.extend(
                    [
                        OperationalMetric(
                            metric_name="tasks_executed",
                            value=perf_data.get("tasks_executed", 0),
                            unit="count",
                            timestamp=current_time,
                            agent_id=agent_id,
                        ),
                        OperationalMetric(
                            metric_name="success_rate",
                            value=perf_data.get("success_rate", 0.0),
                            unit="percentage",
                            timestamp=current_time,
                            agent_id=agent_id,
                        ),
                        OperationalMetric(
                            metric_name="avg_execution_time",
                            value=perf_data.get("avg_execution_time", 0.0),
                            unit="seconds",
                            timestamp=current_time,
                            agent_id=agent_id,
                        ),
                    ]
                )

            # System metrics
            system_metrics = await self._collect_system_metrics()
            metrics.extend(system_metrics)

            # Workflow metrics
            workflow_metrics = await self._collect_workflow_metrics()
            metrics.extend(workflow_metrics)

            # Memory layer metrics
            memory_metrics = await self._collect_memory_metrics()
            metrics.extend(memory_metrics)

            # Store metrics in buffer
            self.metrics_buffer.extend(metrics)

            # Trim buffer if too large
            if len(self.metrics_buffer) > 10000:
                self.metrics_buffer = self.metrics_buffer[-5000:]

            self.logger.info(f"Collected {len(metrics)} operational metrics")

        except Exception as e:
            self.logger.error(f"Metrics collection failed: {e}")
            # Add error metric
            metrics.append(
                OperationalMetric(
                    metric_name="metrics_collection_errors",
                    value=1,
                    unit="count",
                    timestamp=current_time,
                    tags={"error": str(e)},
                )
            )

        return metrics

    async def manage_lifecycle(self, action: str, target: str) -> bool:
        """Manage agent/workflow lifecycle operations"""

        try:
            self.logger.info(f"Lifecycle action: {action} on {target}")

            if action == "restart_agent":
                return await self._restart_agent(target)
            elif action == "stop_workflow":
                return await self._stop_workflow(target)
            elif action == "pause_system":
                return await self._pause_system()
            elif action == "resume_system":
                return await self._resume_system()
            elif action == "cleanup_resources":
                return await self._cleanup_resources()
            elif action == "update_configuration":
                return await self._update_configuration(target)
            else:
                self.logger.warning(f"Unknown lifecycle action: {action}")
                return False

        except Exception as e:
            self.logger.error(f"Lifecycle management failed: {e}")
            return False

    async def enforce_governance(self) -> Dict[str, Any]:
        """Enforce governance policies across the system"""

        governance_report = {
            "timestamp": time.time(),
            "policies_checked": 0,
            "violations": [],
            "compliance_score": 100.0,
            "recommendations": [],
        }

        try:
            for policy_name, policy_config in self.governance_policies.items():
                governance_report["policies_checked"] += 1

                violation = await self._check_policy_compliance(
                    policy_name, policy_config
                )

                if violation:
                    governance_report["violations"].append(violation)

                    # Calculate compliance impact
                    impact = policy_config.get("impact", 10)
                    governance_report["compliance_score"] -= impact

            # Ensure score doesn't go below 0
            governance_report["compliance_score"] = max(
                0, governance_report["compliance_score"]
            )

            # Generate recommendations
            if governance_report["violations"]:
                governance_report[
                    "recommendations"
                ] = self._generate_governance_recommendations(
                    governance_report["violations"]
                )

            # Store governance report
            governance_artifact = KnowledgeArtifact(
                id=f"governance_report_{int(time.time())}",
                type="governance_report",
                content=governance_report,
                metadata={"report_type": "governance_compliance"},
                version="1.0",
                created_by="operations_layer",
                created_at=time.time(),
                updated_at=time.time(),
            )
            await self.data_layer.store_artifact(governance_artifact)

            self.logger.info(
                f"Governance check: {governance_report['compliance_score']:.1f}% compliance"
            )

        except Exception as e:
            self.logger.error(f"Governance enforcement failed: {e}")
            governance_report["violations"].append(
                {
                    "policy": "governance_system",
                    "violation": "System failure during governance check",
                    "severity": "critical",
                    "details": str(e),
                }
            )

        return governance_report

    async def generate_audit_report(
        self, time_range: Tuple[float, float]
    ) -> Dict[str, Any]:
        """Generate comprehensive audit report for specified time range"""

        start_time, end_time = time_range

        audit_report = {
            "report_id": f"audit_{int(time.time())}",
            "time_range": {"start": start_time, "end": end_time},
            "generated_at": time.time(),
            "summary": {},
            "agent_activity": {},
            "workflow_executions": [],
            "governance_compliance": {},
            "security_events": [],
            "performance_analysis": {},
            "recommendations": [],
        }

        try:
            # Collect audit data
            audit_artifacts = await self.data_layer.query_artifacts(
                {"type": "execution_result", "time_range": time_range}
            )

            # Analyze agent activity
            agent_activity = {}
            workflow_executions = []

            for artifact in audit_artifacts:
                content = artifact.content

                # Extract agent activity
                if "workflow" in content and "result" in content:
                    workflow_id = content["workflow"]["id"]
                    workflow_executions.append(
                        {
                            "workflow_id": workflow_id,
                            "status": content["result"]["workflow_status"],
                            "execution_time": content["result"]
                            .get("performance_metrics", {})
                            .get("total_execution_time", 0),
                            "timestamp": artifact.created_at,
                        }
                    )

                    # Aggregate agent activity
                    for response in content["result"].get("agent_responses", []):
                        agent_type = response.get("agent_type", "unknown")
                        if agent_type not in agent_activity:
                            agent_activity[agent_type] = {
                                "total_executions": 0,
                                "successful_executions": 0,
                                "failed_executions": 0,
                                "total_time": 0,
                            }

                        agent_activity[agent_type]["total_executions"] += 1
                        exec_time = response.get("response", {}).get(
                            "execution_time_seconds", 0
                        )
                        agent_activity[agent_type]["total_time"] += exec_time

                        if response.get("response", {}).get("status") == "completed":
                            agent_activity[agent_type]["successful_executions"] += 1
                        else:
                            agent_activity[agent_type]["failed_executions"] += 1

            # Calculate summary statistics
            total_workflows = len(workflow_executions)
            successful_workflows = len(
                [w for w in workflow_executions if w["status"] == "completed"]
            )

            audit_report["summary"] = {
                "total_workflows_executed": total_workflows,
                "successful_workflows": successful_workflows,
                "success_rate": (successful_workflows / total_workflows * 100)
                if total_workflows > 0
                else 0,
                "total_execution_time": sum(
                    w["execution_time"] for w in workflow_executions
                ),
                "average_execution_time": sum(
                    w["execution_time"] for w in workflow_executions
                )
                / total_workflows
                if total_workflows > 0
                else 0,
            }

            audit_report["agent_activity"] = agent_activity
            audit_report["workflow_executions"] = workflow_executions

            # Get governance compliance data
            governance_artifacts = await self.data_layer.query_artifacts(
                {"type": "governance_report", "time_range": time_range}
            )

            if governance_artifacts:
                latest_governance = max(
                    governance_artifacts, key=lambda x: x.created_at
                )
                audit_report["governance_compliance"] = latest_governance.content

            # Performance analysis
            audit_report["performance_analysis"] = self._analyze_performance_trends(
                workflow_executions
            )

            # Generate recommendations
            audit_report["recommendations"] = self._generate_audit_recommendations(
                audit_report
            )

            # Store audit report
            audit_artifact = KnowledgeArtifact(
                id=audit_report["report_id"],
                type="audit_report",
                content=audit_report,
                metadata={
                    "report_type": "comprehensive_audit",
                    "time_range_start": start_time,
                    "time_range_end": end_time,
                },
                version="1.0",
                created_by="operations_layer",
                created_at=time.time(),
                updated_at=time.time(),
            )
            await self.data_layer.store_artifact(audit_artifact)

            self.logger.info(f"Generated audit report {audit_report['report_id']}")

        except Exception as e:
            self.logger.error(f"Audit report generation failed: {e}")
            audit_report["error"] = str(e)

        return audit_report

    def _initialize_governance_policies(self):
        """Initialize default governance policies"""
        self.governance_policies = {
            "agent_performance_threshold": {
                "description": "Agents must maintain minimum performance standards",
                "criteria": {"min_success_rate": 0.8, "max_avg_execution_time": 300},
                "impact": 15,
                "severity": "medium",
            },
            "workflow_timeout_compliance": {
                "description": "Workflows must complete within defined timeouts",
                "criteria": {"max_timeout_violations": 5},
                "impact": 20,
                "severity": "high",
            },
            "resource_utilization_limits": {
                "description": "System resources must stay within limits",
                "criteria": {"max_memory_usage": 0.85, "max_cpu_usage": 0.90},
                "impact": 25,
                "severity": "high",
            },
            "data_retention_policy": {
                "description": "Data must be retained according to policy",
                "criteria": {"max_retention_days": 90},
                "impact": 10,
                "severity": "low",
            },
            "security_scan_frequency": {
                "description": "Security scans must run regularly",
                "criteria": {"max_hours_between_scans": 24},
                "impact": 30,
                "severity": "critical",
            },
        }

    async def _check_orchestrator_health(self) -> Dict[str, Any]:
        """Check orchestrator health status"""
        health = {
            "status": "healthy",
            "active_workflows": len(self.orchestrator.active_workflows),
            "available_agents": len(self.orchestrator.agents),
            "last_check": time.time(),
        }

        # Check if orchestrator is responsive
        try:
            # Simple health check - create a minimal workflow
            test_workflow = await self.orchestrator.create_workflow(
                "Health Check", "System health verification", WorkflowType.SEQUENTIAL
            )

            if test_workflow:
                health["status"] = "healthy"
            else:
                health["status"] = "degraded"
                health["message"] = "Failed to create test workflow"

        except Exception as e:
            health["status"] = "critical"
            health["message"] = f"Orchestrator unresponsive: {str(e)}"

        return health

    def _assess_agent_health(
        self, agent_id: str, metrics: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Assess health of individual agent"""
        health = {"status": "healthy", "metrics": metrics, "last_check": time.time()}

        # Check success rate
        success_rate = metrics.get("success_rate", 0.0)
        if success_rate < 0.5:
            health["status"] = "critical"
            health["severity"] = "critical"
            health["message"] = f"Success rate critically low: {success_rate:.2f}"
        elif success_rate < 0.8:
            health["status"] = "degraded"
            health["severity"] = "warning"
            health["message"] = f"Success rate below threshold: {success_rate:.2f}"

        # Check execution time
        avg_time = metrics.get("avg_execution_time", 0.0)
        if avg_time > 300:  # 5 minutes
            if health["status"] == "healthy":
                health["status"] = "warning"
            health["message"] = (
                health.get("message", "") + f" Slow execution: {avg_time:.1f}s"
            )

        # Check last activity
        last_activity = metrics.get("last_activity")
        if last_activity and time.time() - last_activity > 3600:  # 1 hour
            if health["status"] == "healthy":
                health["status"] = "warning"
            health["message"] = health.get("message", "") + " No recent activity"

        return health

    async def _check_memory_health(self) -> Dict[str, Any]:
        """Check shared memory layer health"""
        health = {"status": "healthy", "last_check": time.time()}

        try:
            # Test memory operations
            test_data = {"health_check": True, "timestamp": time.time()}

            entry_id = await self.memory_layer.store_context(
                agent_id="operations_layer",
                context_id="health_check",
                session_id="health_test",
                data=test_data,
                ttl_seconds=60,
            )

            retrieved = await self.memory_layer.retrieve_context(entry_id)

            if retrieved == test_data:
                health["status"] = "healthy"
            else:
                health["status"] = "degraded"
                health["message"] = "Memory store/retrieve mismatch"

        except Exception as e:
            health["status"] = "critical"
            health["message"] = f"Memory layer error: {str(e)}"

        return health

    async def _collect_system_metrics(self) -> List[OperationalMetric]:
        """Collect system-level metrics"""
        metrics = []
        current_time = time.time()

        try:
            import psutil

            # CPU metrics
            cpu_percent = psutil.cpu_percent(interval=1)
            metrics.append(
                OperationalMetric(
                    metric_name="cpu_usage",
                    value=cpu_percent,
                    unit="percentage",
                    timestamp=current_time,
                    tags={"component": "system"},
                )
            )

            # Memory metrics
            memory = psutil.virtual_memory()
            metrics.append(
                OperationalMetric(
                    metric_name="memory_usage",
                    value=memory.percent,
                    unit="percentage",
                    timestamp=current_time,
                    tags={"component": "system"},
                )
            )

            # Disk metrics
            disk = psutil.disk_usage("/")
            metrics.append(
                OperationalMetric(
                    metric_name="disk_usage",
                    value=disk.percent,
                    unit="percentage",
                    timestamp=current_time,
                    tags={"component": "system"},
                )
            )

        except ImportError:
            # psutil not available - use basic metrics
            metrics.append(
                OperationalMetric(
                    metric_name="system_metrics_unavailable",
                    value=1,
                    unit="count",
                    timestamp=current_time,
                    tags={"reason": "psutil_not_installed"},
                )
            )
        except Exception as e:
            metrics.append(
                OperationalMetric(
                    metric_name="system_metrics_error",
                    value=1,
                    unit="count",
                    timestamp=current_time,
                    tags={"error": str(e)},
                )
            )

        return metrics

    async def _collect_workflow_metrics(self) -> List[OperationalMetric]:
        """Collect workflow-specific metrics"""
        metrics = []
        current_time = time.time()

        # Active workflows
        active_count = len(self.orchestrator.active_workflows)
        metrics.append(
            OperationalMetric(
                metric_name="active_workflows",
                value=active_count,
                unit="count",
                timestamp=current_time,
                tags={"component": "orchestrator"},
            )
        )

        # Workflow status distribution
        status_counts = {}
        for workflow_state in self.orchestrator.active_workflows.values():
            status = workflow_state.get("workflow_status", "unknown")
            status_counts[status] = status_counts.get(status, 0) + 1

        for status, count in status_counts.items():
            metrics.append(
                OperationalMetric(
                    metric_name="workflows_by_status",
                    value=count,
                    unit="count",
                    timestamp=current_time,
                    tags={"status": status, "component": "orchestrator"},
                )
            )

        return metrics

    async def _collect_memory_metrics(self) -> List[OperationalMetric]:
        """Collect memory layer metrics"""
        metrics = []
        current_time = time.time()

        try:
            # Get contexts for operations layer
            contexts = await self.memory_layer.get_agent_context(
                agent_id="operations_layer"
            )

            metrics.append(
                OperationalMetric(
                    metric_name="memory_contexts_count",
                    value=len(contexts),
                    unit="count",
                    timestamp=current_time,
                    tags={"component": "memory_layer"},
                )
            )

        except Exception as e:
            metrics.append(
                OperationalMetric(
                    metric_name="memory_metrics_error",
                    value=1,
                    unit="count",
                    timestamp=current_time,
                    tags={"error": str(e)},
                )
            )

        return metrics

    async def _restart_agent(self, agent_id: str) -> bool:
        """Restart a specific agent"""
        # In a real implementation, this would restart the agent process
        self.logger.info(f"Restarting agent: {agent_id}")
        return True

    async def _stop_workflow(self, workflow_id: str) -> bool:
        """Stop a running workflow"""
        if workflow_id in self.orchestrator.active_workflows:
            workflow_state = self.orchestrator.active_workflows[workflow_id]
            workflow_state["workflow_status"] = "stopped"
            workflow_state["updated_at"] = time.time()
            self.logger.info(f"Stopped workflow: {workflow_id}")
            return True
        return False

    async def _pause_system(self) -> bool:
        """Pause the entire system"""
        # Implementation would pause all active operations
        self.logger.info("System paused")
        return True

    async def _resume_system(self) -> bool:
        """Resume the entire system"""
        # Implementation would resume all paused operations
        self.logger.info("System resumed")
        return True

    async def _cleanup_resources(self) -> bool:
        """Cleanup system resources"""
        try:
            # Cleanup old workflows
            cleaned = await self.orchestrator.cleanup_completed_workflows(24)

            # Cleanup old metrics
            cutoff_time = time.time() - (24 * 3600)  # 24 hours
            initial_count = len(self.metrics_buffer)
            self.metrics_buffer = [
                m for m in self.metrics_buffer if m.timestamp > cutoff_time
            ]
            metrics_cleaned = initial_count - len(self.metrics_buffer)

            self.logger.info(
                f"Cleaned up {cleaned} workflows and {metrics_cleaned} metrics"
            )
            return True

        except Exception as e:
            self.logger.error(f"Resource cleanup failed: {e}")
            return False

    async def _update_configuration(self, config_data: str) -> bool:
        """Update system configuration"""
        # Implementation would update system configuration
        self.logger.info(f"Configuration updated: {config_data}")
        return True

    async def _check_policy_compliance(
        self, policy_name: str, policy_config: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Check compliance with a specific governance policy"""

        criteria = policy_config.get("criteria", {})

        if policy_name == "agent_performance_threshold":
            # Check agent performance
            agent_summary = await self.orchestrator.get_agent_performance_summary()

            for agent_id, metrics in agent_summary.items():
                success_rate = metrics.get("success_rate", 0.0)
                avg_time = metrics.get("avg_execution_time", 0.0)

                if success_rate < criteria.get("min_success_rate", 0.8):
                    return {
                        "policy": policy_name,
                        "violation": "Agent success rate below threshold",
                        "severity": policy_config.get("severity", "medium"),
                        "details": {
                            "agent_id": agent_id,
                            "success_rate": success_rate,
                            "threshold": criteria.get("min_success_rate", 0.8),
                        },
                    }

                if avg_time > criteria.get("max_avg_execution_time", 300):
                    return {
                        "policy": policy_name,
                        "violation": "Agent execution time exceeds threshold",
                        "severity": policy_config.get("severity", "medium"),
                        "details": {
                            "agent_id": agent_id,
                            "avg_execution_time": avg_time,
                            "threshold": criteria.get("max_avg_execution_time", 300),
                        },
                    }

        elif policy_name == "resource_utilization_limits":
            # Check resource utilization
            system_metrics = [
                m
                for m in self.metrics_buffer
                if m.metric_name in ["cpu_usage", "memory_usage"]
                and m.timestamp > time.time() - 300
            ]  # Last 5 minutes

            for metric in system_metrics:
                if (
                    metric.metric_name == "memory_usage"
                    and metric.value > criteria.get("max_memory_usage", 85) * 100
                ):
                    return {
                        "policy": policy_name,
                        "violation": "Memory usage exceeds limit",
                        "severity": policy_config.get("severity", "high"),
                        "details": {
                            "current_usage": metric.value,
                            "limit": criteria.get("max_memory_usage", 85) * 100,
                        },
                    }

                if (
                    metric.metric_name == "cpu_usage"
                    and metric.value > criteria.get("max_cpu_usage", 90) * 100
                ):
                    return {
                        "policy": policy_name,
                        "violation": "CPU usage exceeds limit",
                        "severity": policy_config.get("severity", "high"),
                        "details": {
                            "current_usage": metric.value,
                            "limit": criteria.get("max_cpu_usage", 90) * 100,
                        },
                    }

        # Add more policy checks as needed

        return None  # No violation found

    def _generate_governance_recommendations(
        self, violations: List[Dict[str, Any]]
    ) -> List[str]:
        """Generate recommendations based on governance violations"""
        recommendations = []

        for violation in violations:
            if "success rate" in violation.get("violation", "").lower():
                recommendations.append(
                    "Review and improve agent algorithms for better success rates"
                )
                recommendations.append(
                    "Implement additional error handling and retry mechanisms"
                )

            elif "execution time" in violation.get("violation", "").lower():
                recommendations.append(
                    "Optimize agent processing algorithms for better performance"
                )
                recommendations.append("Consider parallel processing for complex tasks")

            elif "memory usage" in violation.get("violation", "").lower():
                recommendations.append("Implement memory cleanup procedures")
                recommendations.append("Consider scaling to additional nodes")

            elif "cpu usage" in violation.get("violation", "").lower():
                recommendations.append("Optimize CPU-intensive operations")
                recommendations.append("Implement load balancing across multiple cores")

        # Remove duplicates
        return list(set(recommendations))

    def _analyze_performance_trends(
        self, workflow_executions: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Analyze performance trends from workflow executions"""

        if not workflow_executions:
            return {"trend": "insufficient_data"}

        # Sort by timestamp
        sorted_executions = sorted(workflow_executions, key=lambda x: x["timestamp"])

        # Calculate trend
        execution_times = [w["execution_time"] for w in sorted_executions]

        if len(execution_times) < 2:
            return {"trend": "insufficient_data"}

        # Simple linear trend calculation
        n = len(execution_times)
        sum_x = sum(range(n))
        sum_y = sum(execution_times)
        sum_xy = sum(i * execution_times[i] for i in range(n))
        sum_x_squared = sum(i * i for i in range(n))

        slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x_squared - sum_x * sum_x)

        trend_analysis = {
            "trend": "improving"
            if slope < -0.1
            else "degrading"
            if slope > 0.1
            else "stable",
            "slope": slope,
            "average_execution_time": sum_y / n,
            "total_executions": n,
            "success_rate": len(
                [w for w in sorted_executions if w["status"] == "completed"]
            )
            / n
            * 100,
        }

        return trend_analysis

    def _generate_audit_recommendations(
        self, audit_report: Dict[str, Any]
    ) -> List[str]:
        """Generate recommendations based on audit findings"""
        recommendations = []

        summary = audit_report.get("summary", {})

        # Success rate recommendations
        success_rate = summary.get("success_rate", 0)
        if success_rate < 80:
            recommendations.append("Investigate and address workflow failure causes")
            recommendations.append(
                "Implement additional error handling and recovery mechanisms"
            )

        # Performance recommendations
        avg_execution_time = summary.get("average_execution_time", 0)
        if avg_execution_time > 300:  # 5 minutes
            recommendations.append("Optimize workflow execution performance")
            recommendations.append("Consider parallel processing for independent tasks")

        # Agent activity recommendations
        agent_activity = audit_report.get("agent_activity", {})
        for agent_id, activity in agent_activity.items():
            if activity.get("failed_executions", 0) > activity.get(
                "successful_executions", 0
            ):
                recommendations.append(
                    f"Review and improve {agent_id} agent reliability"
                )

        # Governance compliance recommendations
        governance = audit_report.get("governance_compliance", {})
        compliance_score = governance.get("compliance_score", 100)
        if compliance_score < 90:
            recommendations.append("Address governance policy violations")
            recommendations.append("Implement automated compliance monitoring")

        return recommendations


# ===== XDO FRAMEWORK INTEGRATION =====


class XDOFramework:
    """
    Complete XDO Framework integration
    Coordinates Experience, Data, and Operations layers
    """

    def __init__(self, memory_layer: Optional[SharedMemoryLayer] = None):
        self.memory_layer = memory_layer
        self.orchestrator: Optional[LangGraphOrchestrator] = None
        self.data_layer: Optional[IDataLayer] = None
        self.experience_layer: Optional[IExperienceLayer] = None
        self.operations_layer: Optional[IOperationsLayer] = None
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self._initialized = False

    async def initialize(self):
        """Initialize all XDO framework layers"""
        if self._initialized:
            return

        try:
            # Initialize memory layer if not provided
            if self.memory_layer is None:
                from shared_memory_layer import SharedMemoryFactory

                self.memory_layer = SharedMemoryFactory.create_sqlite_backend()
                await self.memory_layer.initialize()

            # Initialize orchestrator
            from langgraph_orchestration import LangGraphOrchestratorFactory

            self.orchestrator = await LangGraphOrchestratorFactory.create_orchestrator(
                self.memory_layer
            )

            # Initialize Data Layer
            self.data_layer = DataLayer(self.memory_layer)

            # Initialize Experience Layer
            self.experience_layer = ExperienceLayer(self.orchestrator, self.data_layer)

            # Initialize Operations Layer
            self.operations_layer = OperationsLayer(
                self.orchestrator, self.data_layer, self.memory_layer
            )

            self._initialized = True
            self.logger.info("XDO Framework initialized successfully")

            # Store initialization artifact
            init_artifact = KnowledgeArtifact(
                id=f"xdo_initialization_{int(time.time())}",
                type="system_initialization",
                content={
                    "initialization_timestamp": time.time(),
                    "components_initialized": [
                        "memory_layer",
                        "orchestrator",
                        "data_layer",
                        "experience_layer",
                        "operations_layer",
                    ],
                    "status": "success",
                },
                metadata={"system": "xdo_framework"},
                version="1.0",
                created_by="xdo_framework",
                created_at=time.time(),
                updated_at=time.time(),
            )
            await self.data_layer.store_artifact(init_artifact)

        except Exception as e:
            self.logger.error(f"XDO Framework initialization failed: {e}")
            raise

    async def process_user_request(
        self, user_input: str, user_id: str, context: Optional[Dict[str, Any]] = None
    ) -> AsyncIterator[Dict[str, Any]]:
        """Process user request through the complete XDO framework"""

        if not self._initialized:
            await self.initialize()

        if context is None:
            context = {}

        try:
            # EXPERIENCE LAYER: Interpret user intent
            self.logger.info(f"Processing request from user {user_id}")

            intent = await self.experience_layer.interpret_user_intent(
                user_input, user_id, context
            )

            yield {
                "type": "intent_interpreted",
                "content": {
                    "intent_id": intent.id,
                    "intent_type": intent.intent_type,
                    "complexity_level": intent.complexity_level.value,
                    "expected_outcomes": intent.expected_outcomes,
                },
            }

            # EXPERIENCE LAYER: Recommend workflow
            workflow = await self.experience_layer.recommend_workflow(intent)

            yield {
                "type": "workflow_recommended",
                "content": {
                    "workflow_id": workflow.id,
                    "workflow_name": workflow.name,
                    "workflow_type": workflow.workflow_type.value,
                    "agent_sequence": [at.value for at in workflow.agent_sequence],
                },
            }

            # EXPERIENCE LAYER: Orchestrate execution with real-time updates
            async for update in self.experience_layer.orchestrate_execution(
                workflow, intent
            ):
                yield update

            # OPERATIONS LAYER: Generate summary metrics
            final_metrics = await self.operations_layer.collect_metrics()

            yield {
                "type": "final_metrics",
                "content": {
                    "metrics_collected": len(final_metrics),
                    "timestamp": time.time(),
                },
            }

        except Exception as e:
            self.logger.error(f"XDO Framework request processing failed: {e}")
            yield {
                "type": "error",
                "content": {"error": str(e), "timestamp": time.time()},
            }

    async def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status across all layers"""

        if not self._initialized:
            return {"status": "not_initialized"}

        try:
            # Get status from each layer
            ops_health = await self.operations_layer.monitor_agent_health()
            ops_metrics = await self.operations_layer.collect_metrics()

            # Get knowledge graph summary
            knowledge_graph = await self.data_layer.get_knowledge_graph("general")

            return {
                "xdo_framework_status": "operational",
                "timestamp": time.time(),
                "experience_layer": {
                    "active_user_sessions": len(self.experience_layer.user_sessions),
                    "intent_history_count": sum(
                        len(intents)
                        for intents in self.experience_layer.intent_history.values()
                    ),
                },
                "data_layer": {
                    "cached_artifacts": len(self.data_layer.artifacts_cache),
                    "knowledge_graphs": len(self.data_layer.knowledge_graphs),
                    "general_knowledge_nodes": len(knowledge_graph.get("nodes", [])),
                },
                "operations_layer": {
                    "overall_health": ops_health.get("overall_status", "unknown"),
                    "active_workflows": ops_health.get("system_health", {})
                    .get("orchestrator", {})
                    .get("active_workflows", 0),
                    "recent_metrics": len(ops_metrics),
                    "governance_policies": len(
                        self.operations_layer.governance_policies
                    ),
                },
            }

        except Exception as e:
            self.logger.error(f"System status check failed: {e}")
            return {"status": "error", "error": str(e), "timestamp": time.time()}

    async def shutdown(self):
        """Gracefully shutdown XDO framework"""
        if not self._initialized:
            return

        try:
            self.logger.info("Shutting down XDO Framework")

            # Cleanup operations layer
            if self.operations_layer:
                await self.operations_layer.cleanup_resources()

            # Cleanup orchestrator
            if self.orchestrator:
                await self.orchestrator.cleanup_completed_workflows(0)

            # Shutdown memory layer
            if self.memory_layer and hasattr(self.memory_layer, "shutdown"):
                await self.memory_layer.shutdown()

            self._initialized = False
            self.logger.info("XDO Framework shutdown complete")

        except Exception as e:
            self.logger.error(f"XDO Framework shutdown error: {e}")


# Factory for creating XDO framework instances
class XDOFrameworkFactory:
    """Factory for creating XDO framework instances"""

    @staticmethod
    async def create_framework() -> XDOFramework:
        """Create fully initialized XDO framework"""
        framework = XDOFramework()
        await framework.initialize()
        return framework

    @staticmethod
    @asynccontextmanager
    async def create_with_lifecycle():
        """Create framework with automatic lifecycle management"""
        framework = XDOFramework()
        try:
            await framework.initialize()
            yield framework
        finally:
            await framework.shutdown()


if __name__ == "__main__":

    async def demo():
        """Demonstration of complete XDO Framework"""
        async with XDOFrameworkFactory.create_with_lifecycle() as framework:
            # Process a user request
            user_input = "Build a secure web application with user authentication and performance optimization"
            user_id = "demo_user_001"

            print("Processing user request through XDO Framework...")

            async for update in framework.process_user_request(user_input, user_id):
                print(f"Update: {update['type']} - {update.get('content', {})}")

            # Get system status
            status = await framework.get_system_status()
            print(f"\nSystem Status: {status}")

    asyncio.run(demo())
