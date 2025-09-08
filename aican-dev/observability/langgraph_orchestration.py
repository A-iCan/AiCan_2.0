#!/usr/bin/env python3
"""
LangGraph-based Multi-Agent Orchestration System
Implements enterprise-grade orchestration with StateGraph patterns
Following SOLID principles and Microsoft Azure AI Agent Orchestration Patterns
"""

import asyncio
import functools
import hashlib
import json
import logging
import time
import uuid
from abc import ABC, abstractmethod
from contextlib import asynccontextmanager
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from operator import add
from typing import (
    Annotated,
    Any,
    Callable,
    Dict,
    List,
    Optional,
    Tuple,
    TypedDict,
    Union,
)

# Import our specialized agents and shared memory
from shared_memory_layer import (
    AgentId,
    ContextId,
    SessionId,
    SharedMemoryFactory,
    SharedMemoryLayer,
)
from specialized_agents import (
    AgentResponse,
    AgentTask,
    AgentType,
    ISpecializedAgent,
    Priority,
    SpecializedAgentFactory,
    TaskStatus,
)

# Type imports for LangGraph-style state management
from typing_extensions import Annotated, TypedDict


# LangGraph-style State Management
class OrchestrationState(TypedDict):
    """State structure for LangGraph orchestration"""

    session_id: str
    workflow_id: str
    current_step: str
    tasks: List[Dict[str, Any]]
    agent_responses: Annotated[List[Dict[str, Any]], add]
    context_data: Dict[str, Any]
    error_messages: Annotated[List[str], add]
    step_history: Annotated[List[str], add]
    performance_metrics: Dict[str, Any]
    workflow_status: str
    created_at: float
    updated_at: float


class WorkflowType(Enum):
    """Types of workflows supported by the orchestration system"""

    SEQUENTIAL = "sequential"  # Execute agents in sequence
    PARALLEL = "parallel"  # Execute agents in parallel
    CONDITIONAL = "conditional"  # Execute based on conditions
    INTELLIGENT = "intelligent"  # AI-driven execution order
    HYBRID = "hybrid"  # Mix of patterns


class OrchestrationPattern(Enum):
    """Microsoft Azure AI Agent Orchestration Patterns"""

    SCATTER_GATHER = "scatter_gather"  # Distribute task, gather results
    PIPELINE = "pipeline"  # Sequential processing pipeline
    HIERARCHICAL = "hierarchical"  # Tree-like execution
    EVENT_DRIVEN = "event_driven"  # React to events/triggers
    COLLABORATIVE = "collaborative"  # Agents collaborate on shared context


@dataclass
class WorkflowDefinition:
    """Defines a workflow configuration"""

    id: str
    name: str
    description: str
    workflow_type: WorkflowType
    orchestration_pattern: OrchestrationPattern
    agent_sequence: List[AgentType]
    dependencies: Dict[str, List[str]]
    timeout_seconds: Optional[int] = 3600
    retry_policy: Dict[str, Any] = field(default_factory=dict)
    success_criteria: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        result = asdict(self)
        result["workflow_type"] = self.workflow_type.value
        result["orchestration_pattern"] = self.orchestration_pattern.value
        result["agent_sequence"] = [at.value for at in self.agent_sequence]
        return result


class IOrchestrationStrategy(ABC):
    """Interface for orchestration strategies"""

    @abstractmethod
    async def execute_workflow(
        self,
        workflow: WorkflowDefinition,
        initial_state: OrchestrationState,
        agents: Dict[AgentType, ISpecializedAgent],
    ) -> OrchestrationState:
        """Execute workflow with the given strategy"""
        pass


class SequentialOrchestrationStrategy(IOrchestrationStrategy):
    """Sequential execution strategy - agents execute one after another"""

    def __init__(self, memory_layer: SharedMemoryLayer):
        self.memory_layer = memory_layer
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

    async def execute_workflow(
        self,
        workflow: WorkflowDefinition,
        initial_state: OrchestrationState,
        agents: Dict[AgentType, ISpecializedAgent],
    ) -> OrchestrationState:
        """Execute agents sequentially"""
        state = initial_state.copy()
        state["workflow_status"] = "executing"
        state["step_history"].append("sequential_execution_started")

        start_time = time.time()

        try:
            for i, agent_type in enumerate(workflow.agent_sequence):
                step_name = f"step_{i+1}_{agent_type.value}"
                state["current_step"] = step_name
                state["step_history"].append(f"executing_{step_name}")

                agent = agents.get(agent_type)
                if not agent:
                    error_msg = f"Agent {agent_type.value} not available"
                    state["error_messages"].append(error_msg)
                    continue

                # Create task for this agent
                task = AgentTask(
                    id=f"{workflow.id}_{step_name}_{uuid.uuid4().hex[:8]}",
                    type=agent_type.value,
                    description=f"Execute {agent_type.value} step in workflow {workflow.name}",
                    input_data=state["context_data"],
                    status=TaskStatus.PENDING,
                    priority=Priority.HIGH,
                    assigned_agent=agent.agent_id,
                    session_id=state["session_id"],
                    created_at=time.time(),
                    updated_at=time.time(),
                )

                # Execute task
                self.logger.info(
                    f"Executing {agent_type.value} for workflow {workflow.id}"
                )
                if await agent.can_handle_task(task):
                    response = await agent.execute_task(task)

                    # Store response
                    state["agent_responses"].append(
                        {
                            "agent_type": agent_type.value,
                            "step": step_name,
                            "response": asdict(response),
                            "timestamp": time.time(),
                        }
                    )

                    # Update context with agent results for next step
                    if response.status == TaskStatus.COMPLETED:
                        state["context_data"].update(response.result)
                        state["step_history"].append(f"completed_{step_name}")
                    else:
                        error_msg = f"Agent {agent_type.value} failed: {response.error or 'Unknown error'}"
                        state["error_messages"].append(error_msg)
                        state["step_history"].append(f"failed_{step_name}")

                        # Decide whether to continue or abort based on error severity
                        if (
                            response.status == TaskStatus.FAILED
                            and not workflow.retry_policy.get(
                                "continue_on_failure", False
                            )
                        ):
                            state["workflow_status"] = "failed"
                            break
                else:
                    error_msg = (
                        f"Agent {agent_type.value} cannot handle the assigned task"
                    )
                    state["error_messages"].append(error_msg)
                    state["step_history"].append(f"skipped_{step_name}")

            # Calculate performance metrics
            execution_time = time.time() - start_time
            state["performance_metrics"] = {
                "total_execution_time": execution_time,
                "steps_completed": len(
                    [
                        r
                        for r in state["agent_responses"]
                        if r["response"]["status"] == TaskStatus.COMPLETED.value
                    ]
                ),
                "steps_failed": len(
                    [
                        r
                        for r in state["agent_responses"]
                        if r["response"]["status"] == TaskStatus.FAILED.value
                    ]
                ),
                "average_step_time": execution_time / len(workflow.agent_sequence)
                if workflow.agent_sequence
                else 0,
            }

            # Determine final status
            if not state["error_messages"] and state["workflow_status"] != "failed":
                state["workflow_status"] = "completed"
            elif state["workflow_status"] != "failed":
                state["workflow_status"] = "completed_with_warnings"

            state["updated_at"] = time.time()

        except Exception as e:
            self.logger.error(f"Sequential workflow execution failed: {e}")
            state["error_messages"].append(f"Orchestration error: {str(e)}")
            state["workflow_status"] = "failed"
            state["updated_at"] = time.time()

        return state


class ParallelOrchestrationStrategy(IOrchestrationStrategy):
    """Parallel execution strategy - agents execute simultaneously"""

    def __init__(self, memory_layer: SharedMemoryLayer):
        self.memory_layer = memory_layer
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

    async def execute_workflow(
        self,
        workflow: WorkflowDefinition,
        initial_state: OrchestrationState,
        agents: Dict[AgentType, ISpecializedAgent],
    ) -> OrchestrationState:
        """Execute agents in parallel"""
        state = initial_state.copy()
        state["workflow_status"] = "executing"
        state["step_history"].append("parallel_execution_started")

        start_time = time.time()

        try:
            # Create tasks for all agents
            tasks = []
            agent_tasks = []

            for i, agent_type in enumerate(workflow.agent_sequence):
                agent = agents.get(agent_type)
                if not agent:
                    error_msg = f"Agent {agent_type.value} not available"
                    state["error_messages"].append(error_msg)
                    continue

                step_name = f"parallel_step_{i+1}_{agent_type.value}"

                # Create task for this agent
                agent_task = AgentTask(
                    id=f"{workflow.id}_{step_name}_{uuid.uuid4().hex[:8]}",
                    type=agent_type.value,
                    description=f"Execute {agent_type.value} step in parallel workflow {workflow.name}",
                    input_data=state["context_data"].copy(),  # Each agent gets a copy
                    status=TaskStatus.PENDING,
                    priority=Priority.HIGH,
                    assigned_agent=agent.agent_id,
                    session_id=state["session_id"],
                    created_at=time.time(),
                    updated_at=time.time(),
                )

                agent_tasks.append((agent, agent_task, step_name, agent_type))

            # Execute all agents in parallel
            self.logger.info(
                f"Executing {len(agent_tasks)} agents in parallel for workflow {workflow.id}"
            )

            async def execute_agent_task(agent_info):
                agent, task, step_name, agent_type = agent_info
                try:
                    if await agent.can_handle_task(task):
                        response = await agent.execute_task(task)
                        return {
                            "agent_type": agent_type.value,
                            "step": step_name,
                            "response": asdict(response),
                            "timestamp": time.time(),
                        }
                    else:
                        return {
                            "agent_type": agent_type.value,
                            "step": step_name,
                            "response": {
                                "agent_id": agent.agent_id,
                                "task_id": task.id,
                                "status": TaskStatus.FAILED.value,
                                "result": {},
                                "error": "Agent cannot handle assigned task",
                            },
                            "timestamp": time.time(),
                        }
                except Exception as e:
                    return {
                        "agent_type": agent_type.value,
                        "step": step_name,
                        "response": {
                            "agent_id": agent.agent_id,
                            "task_id": task.id,
                            "status": TaskStatus.FAILED.value,
                            "result": {},
                            "error": str(e),
                        },
                        "timestamp": time.time(),
                    }

            # Wait for all agents to complete
            responses = await asyncio.gather(
                *[execute_agent_task(info) for info in agent_tasks]
            )

            # Process responses
            for response in responses:
                state["agent_responses"].append(response)

                if response["response"]["status"] == TaskStatus.COMPLETED.value:
                    state["step_history"].append(f"completed_{response['step']}")
                    # Merge results from all successful agents
                    if "result" in response["response"]:
                        state["context_data"].update(response["response"]["result"])
                else:
                    error_msg = f"Agent {response['agent_type']} failed: {response['response'].get('error', 'Unknown error')}"
                    state["error_messages"].append(error_msg)
                    state["step_history"].append(f"failed_{response['step']}")

            # Calculate performance metrics
            execution_time = time.time() - start_time
            completed_count = len(
                [
                    r
                    for r in responses
                    if r["response"]["status"] == TaskStatus.COMPLETED.value
                ]
            )
            failed_count = len(
                [
                    r
                    for r in responses
                    if r["response"]["status"] == TaskStatus.FAILED.value
                ]
            )

            state["performance_metrics"] = {
                "total_execution_time": execution_time,
                "steps_completed": completed_count,
                "steps_failed": failed_count,
                "parallel_efficiency": completed_count / len(agent_tasks)
                if agent_tasks
                else 0,
                "average_agent_time": sum(
                    [
                        r.get("response", {}).get("execution_time_seconds", 0)
                        for r in responses
                    ]
                )
                / len(responses)
                if responses
                else 0,
            }

            # Determine final status
            if failed_count == 0:
                state["workflow_status"] = "completed"
            elif completed_count > 0:
                state["workflow_status"] = "completed_with_warnings"
            else:
                state["workflow_status"] = "failed"

            state["updated_at"] = time.time()

        except Exception as e:
            self.logger.error(f"Parallel workflow execution failed: {e}")
            state["error_messages"].append(f"Orchestration error: {str(e)}")
            state["workflow_status"] = "failed"
            state["updated_at"] = time.time()

        return state


class IntelligentOrchestrationStrategy(IOrchestrationStrategy):
    """Intelligent execution strategy - AI-driven execution order based on context"""

    def __init__(self, memory_layer: SharedMemoryLayer):
        self.memory_layer = memory_layer
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

    async def execute_workflow(
        self,
        workflow: WorkflowDefinition,
        initial_state: OrchestrationState,
        agents: Dict[AgentType, ISpecializedAgent],
    ) -> OrchestrationState:
        """Execute agents using intelligent ordering"""
        state = initial_state.copy()
        state["workflow_status"] = "executing"
        state["step_history"].append("intelligent_execution_started")

        start_time = time.time()

        try:
            # Analyze context to determine optimal execution order
            optimal_order = await self._determine_optimal_order(workflow, state, agents)

            state["step_history"].append(
                f"determined_order_{[at.value for at in optimal_order]}"
            )

            # Execute in the determined order with adaptive behavior
            for i, agent_type in enumerate(optimal_order):
                step_name = f"intelligent_step_{i+1}_{agent_type.value}"
                state["current_step"] = step_name

                agent = agents.get(agent_type)
                if not agent:
                    error_msg = f"Agent {agent_type.value} not available"
                    state["error_messages"].append(error_msg)
                    continue

                # Check if we should skip this agent based on current context
                if await self._should_skip_agent(agent_type, state):
                    state["step_history"].append(f"skipped_{step_name}_by_intelligence")
                    continue

                # Create adaptive task based on current state
                task = await self._create_adaptive_task(
                    workflow, agent_type, state, step_name
                )

                # Execute with intelligent monitoring
                self.logger.info(
                    f"Intelligently executing {agent_type.value} for workflow {workflow.id}"
                )
                if await agent.can_handle_task(task):
                    response = await agent.execute_task(task)

                    # Store response with intelligence metadata
                    state["agent_responses"].append(
                        {
                            "agent_type": agent_type.value,
                            "step": step_name,
                            "response": asdict(response),
                            "intelligence_score": await self._calculate_intelligence_score(
                                response
                            ),
                            "adaptation_applied": True,
                            "timestamp": time.time(),
                        }
                    )

                    # Intelligent context updating
                    if response.status == TaskStatus.COMPLETED:
                        await self._intelligent_context_update(state, response)
                        state["step_history"].append(f"completed_{step_name}")

                        # Check if we can optimize remaining steps
                        remaining_agents = optimal_order[i + 1 :]
                        if remaining_agents:
                            optimized_remaining = await self._optimize_remaining_steps(
                                remaining_agents, state
                            )
                            optimal_order = optimal_order[: i + 1] + optimized_remaining
                    else:
                        error_msg = f"Agent {agent_type.value} failed: {response.error or 'Unknown error'}"
                        state["error_messages"].append(error_msg)
                        state["step_history"].append(f"failed_{step_name}")

                        # Intelligent failure handling
                        if not await self._can_recover_from_failure(agent_type, state):
                            state["workflow_status"] = "failed"
                            break
                else:
                    error_msg = f"Agent {agent_type.value} cannot handle the intelligently assigned task"
                    state["error_messages"].append(error_msg)
                    state["step_history"].append(f"rejected_{step_name}")

            # Calculate intelligent performance metrics
            execution_time = time.time() - start_time
            intelligence_metrics = await self._calculate_intelligence_metrics(state)

            state["performance_metrics"] = {
                "total_execution_time": execution_time,
                "steps_completed": len(
                    [
                        r
                        for r in state["agent_responses"]
                        if r["response"]["status"] == TaskStatus.COMPLETED.value
                    ]
                ),
                "steps_failed": len(
                    [
                        r
                        for r in state["agent_responses"]
                        if r["response"]["status"] == TaskStatus.FAILED.value
                    ]
                ),
                "intelligence_efficiency": intelligence_metrics.get("efficiency", 0),
                "adaptation_effectiveness": intelligence_metrics.get(
                    "adaptation_effectiveness", 0
                ),
                "learning_value": intelligence_metrics.get("learning_value", 0),
            }

            # Determine final status with intelligence
            if not state["error_messages"] and state["workflow_status"] != "failed":
                state["workflow_status"] = "completed"
                await self._record_learning_data(workflow, state)
            elif state["workflow_status"] != "failed":
                state["workflow_status"] = "completed_with_warnings"

            state["updated_at"] = time.time()

        except Exception as e:
            self.logger.error(f"Intelligent workflow execution failed: {e}")
            state["error_messages"].append(
                f"Intelligence orchestration error: {str(e)}"
            )
            state["workflow_status"] = "failed"
            state["updated_at"] = time.time()

        return state

    async def _determine_optimal_order(
        self,
        workflow: WorkflowDefinition,
        state: OrchestrationState,
        agents: Dict[AgentType, ISpecializedAgent],
    ) -> List[AgentType]:
        """Determine optimal agent execution order based on context"""
        # Simple heuristic for now - can be enhanced with ML models
        context_data = state["context_data"]

        # Analyze context to determine best starting point
        if "requirements" in context_data or "plan" in context_data:
            # Start with builder if we have requirements
            priority_order = [
                AgentType.BUILDER,
                AgentType.QA,
                AgentType.SECURITY,
                AgentType.PERFORMANCE,
                AgentType.PLANNER,
            ]
        elif "security" in str(context_data).lower():
            # Prioritize security if security context detected
            priority_order = [
                AgentType.SECURITY,
                AgentType.QA,
                AgentType.BUILDER,
                AgentType.PERFORMANCE,
                AgentType.PLANNER,
            ]
        elif (
            "performance" in str(context_data).lower()
            or "optimize" in str(context_data).lower()
        ):
            # Prioritize performance if optimization needed
            priority_order = [
                AgentType.PERFORMANCE,
                AgentType.QA,
                AgentType.BUILDER,
                AgentType.SECURITY,
                AgentType.PLANNER,
            ]
        else:
            # Default: start with planning
            priority_order = [
                AgentType.PLANNER,
                AgentType.BUILDER,
                AgentType.QA,
                AgentType.SECURITY,
                AgentType.PERFORMANCE,
            ]

        # Filter to only include agents in the workflow
        optimal_order = [at for at in priority_order if at in workflow.agent_sequence]

        # Add any missing agents from the workflow
        for agent_type in workflow.agent_sequence:
            if agent_type not in optimal_order:
                optimal_order.append(agent_type)

        return optimal_order

    async def _should_skip_agent(
        self, agent_type: AgentType, state: OrchestrationState
    ) -> bool:
        """Determine if an agent should be skipped based on current state"""
        # Skip QA if no build artifacts available
        if agent_type == AgentType.QA:
            has_build_artifacts = any(
                "artifacts" in r.get("response", {}).get("result", {})
                for r in state["agent_responses"]
            )
            return not has_build_artifacts

        # Skip Performance if system not ready
        if agent_type == AgentType.PERFORMANCE:
            has_system_ready = any(
                r.get("response", {}).get("status") == TaskStatus.COMPLETED.value
                for r in state["agent_responses"]
            )
            return not has_system_ready

        return False

    async def _create_adaptive_task(
        self,
        workflow: WorkflowDefinition,
        agent_type: AgentType,
        state: OrchestrationState,
        step_name: str,
    ) -> AgentTask:
        """Create adaptive task based on current state and intelligence"""
        # Enhance input data based on previous agent results
        enhanced_data = state["context_data"].copy()

        # Add intelligence from previous steps
        for response_data in state["agent_responses"]:
            if response_data["response"]["status"] == TaskStatus.COMPLETED.value:
                result = response_data["response"].get("result", {})
                # Add prefixed data to avoid conflicts
                for key, value in result.items():
                    enhanced_data[f"{response_data['agent_type']}_{key}"] = value

        return AgentTask(
            id=f"{workflow.id}_{step_name}_{uuid.uuid4().hex[:8]}",
            type=agent_type.value,
            description=f"Intelligently execute {agent_type.value} step in workflow {workflow.name}",
            input_data=enhanced_data,
            status=TaskStatus.PENDING,
            priority=Priority.HIGH,
            assigned_agent=f"{agent_type.value}_intelligent",
            session_id=state["session_id"],
            created_at=time.time(),
            updated_at=time.time(),
        )

    async def _calculate_intelligence_score(self, response: AgentResponse) -> float:
        """Calculate intelligence score for agent response"""
        base_score = 0.5

        # Boost score for successful completion
        if response.status == TaskStatus.COMPLETED:
            base_score += 0.3

        # Add confidence score if available
        if response.confidence_score:
            base_score += response.confidence_score * 0.2

        # Boost for having recommendations
        if response.recommendations:
            base_score += min(0.2, len(response.recommendations) * 0.05)

        return min(1.0, base_score)

    async def _intelligent_context_update(
        self, state: OrchestrationState, response: AgentResponse
    ):
        """Intelligently update context based on agent response"""
        # Update context with high-priority information first
        priority_keys = [
            "status",
            "artifacts",
            "security_score",
            "performance_metrics",
            "recommendations",
        ]

        for key in priority_keys:
            if key in response.result:
                state["context_data"][f"priority_{key}"] = response.result[key]

        # Add all other results
        state["context_data"].update(response.result)

        # Store intelligence metadata
        state["context_data"]["_intelligence_metadata"] = {
            "last_update": time.time(),
            "confidence": response.confidence_score or 0.5,
            "source_agent": response.agent_id,
        }

    async def _optimize_remaining_steps(
        self, remaining_agents: List[AgentType], state: OrchestrationState
    ) -> List[AgentType]:
        """Optimize remaining execution steps based on current state"""
        # Simple optimization - prioritize based on current context
        context_data = state["context_data"]

        if "security_score" in context_data and context_data["security_score"] < 80:
            # Prioritize security if score is low
            remaining_agents = sorted(
                remaining_agents, key=lambda x: 0 if x == AgentType.SECURITY else 1
            )
        elif "performance_metrics" in context_data:
            # Prioritize performance if metrics available
            remaining_agents = sorted(
                remaining_agents, key=lambda x: 0 if x == AgentType.PERFORMANCE else 1
            )

        return remaining_agents

    async def _can_recover_from_failure(
        self, failed_agent: AgentType, state: OrchestrationState
    ) -> bool:
        """Determine if workflow can recover from agent failure"""
        # Allow recovery if other agents have succeeded
        successful_agents = [
            r["agent_type"]
            for r in state["agent_responses"]
            if r["response"]["status"] == TaskStatus.COMPLETED.value
        ]

        # Critical agents that must succeed
        critical_agents = {AgentType.PLANNER.value, AgentType.BUILDER.value}

        if failed_agent.value in critical_agents:
            return False  # Cannot recover from critical agent failure

        return len(successful_agents) > 0  # Can recover if at least one agent succeeded

    async def _calculate_intelligence_metrics(
        self, state: OrchestrationState
    ) -> Dict[str, float]:
        """Calculate metrics specific to intelligent orchestration"""
        responses = state["agent_responses"]

        if not responses:
            return {"efficiency": 0, "adaptation_effectiveness": 0, "learning_value": 0}

        # Efficiency: ratio of successful to total steps
        successful_count = len(
            [
                r
                for r in responses
                if r["response"]["status"] == TaskStatus.COMPLETED.value
            ]
        )
        efficiency = successful_count / len(responses)

        # Adaptation effectiveness: average intelligence score
        intelligence_scores = [r.get("intelligence_score", 0.5) for r in responses]
        adaptation_effectiveness = sum(intelligence_scores) / len(intelligence_scores)

        # Learning value: based on context richness and successful adaptations
        context_richness = len(state["context_data"]) / 10  # Normalize
        successful_adaptations = len(
            [r for r in responses if r.get("adaptation_applied", False)]
        )
        learning_value = min(
            1.0, (context_richness + successful_adaptations) / len(responses)
        )

        return {
            "efficiency": efficiency,
            "adaptation_effectiveness": adaptation_effectiveness,
            "learning_value": learning_value,
        }

    async def _record_learning_data(
        self, workflow: WorkflowDefinition, state: OrchestrationState
    ):
        """Record learning data for future intelligent decisions"""
        learning_data = {
            "workflow_id": workflow.id,
            "workflow_type": workflow.workflow_type.value,
            "execution_pattern": [r["agent_type"] for r in state["agent_responses"]],
            "performance_metrics": state["performance_metrics"],
            "context_snapshot": state["context_data"],
            "success_factors": [
                r["step"]
                for r in state["agent_responses"]
                if r["response"]["status"] == TaskStatus.COMPLETED.value
            ],
            "timestamp": time.time(),
        }

        # Store learning data in shared memory for future reference
        await self.memory_layer.store_context(
            agent_id="orchestration_intelligence",
            context_id="learning_data",
            session_id=state["session_id"],
            data=learning_data,
            ttl_seconds=7 * 24 * 3600,  # Keep for a week
            priority=5,  # High priority for learning data
        )


class LangGraphOrchestrator:
    """
    Main orchestrator implementing LangGraph-style state management
    for enterprise multi-agent coordination
    """

    def __init__(self, memory_layer: SharedMemoryLayer):
        self.memory_layer = memory_layer
        self.agents: Dict[AgentType, ISpecializedAgent] = {}
        self.strategies: Dict[WorkflowType, IOrchestrationStrategy] = {}
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self.active_workflows: Dict[str, OrchestrationState] = {}

        # Initialize orchestration strategies
        self._initialize_strategies()

    def _initialize_strategies(self):
        """Initialize orchestration strategies"""
        self.strategies = {
            WorkflowType.SEQUENTIAL: SequentialOrchestrationStrategy(self.memory_layer),
            WorkflowType.PARALLEL: ParallelOrchestrationStrategy(self.memory_layer),
            WorkflowType.INTELLIGENT: IntelligentOrchestrationStrategy(
                self.memory_layer
            ),
        }

    async def initialize(self):
        """Initialize the orchestrator with all specialized agents"""
        # Create all specialized agents
        self.agents = SpecializedAgentFactory.create_all_agents(self.memory_layer)

        self.logger.info(
            f"LangGraph Orchestrator initialized with {len(self.agents)} agents"
        )
        self.logger.info(f"Available agents: {[at.value for at in self.agents.keys()]}")

    async def create_workflow(
        self,
        name: str,
        description: str,
        workflow_type: WorkflowType = WorkflowType.SEQUENTIAL,
        orchestration_pattern: OrchestrationPattern = OrchestrationPattern.PIPELINE,
        agent_sequence: Optional[List[AgentType]] = None,
    ) -> WorkflowDefinition:
        """Create a new workflow definition"""

        if agent_sequence is None:
            # Default sequence: Plan -> Build -> QA -> Security -> Performance
            agent_sequence = [
                AgentType.PLANNER,
                AgentType.BUILDER,
                AgentType.QA,
                AgentType.SECURITY,
                AgentType.PERFORMANCE,
            ]

        workflow = WorkflowDefinition(
            id=f"workflow_{uuid.uuid4().hex[:12]}",
            name=name,
            description=description,
            workflow_type=workflow_type,
            orchestration_pattern=orchestration_pattern,
            agent_sequence=agent_sequence,
            dependencies={},  # Can be enhanced based on agent requirements
            timeout_seconds=3600,
            retry_policy={"continue_on_failure": True, "max_retries": 2},
            success_criteria={"min_successful_agents": len(agent_sequence) // 2},
        )

        self.logger.info(f"Created workflow {workflow.id}: {workflow.name}")
        return workflow

    async def execute_workflow(
        self,
        workflow: WorkflowDefinition,
        initial_context: Dict[str, Any],
        session_id: Optional[str] = None,
    ) -> OrchestrationState:
        """Execute a workflow with LangGraph-style state management"""

        if session_id is None:
            session_id = f"session_{uuid.uuid4().hex[:12]}"

        # Create initial state
        initial_state: OrchestrationState = {
            "session_id": session_id,
            "workflow_id": workflow.id,
            "current_step": "initialization",
            "tasks": [],
            "agent_responses": [],
            "context_data": initial_context.copy(),
            "error_messages": [],
            "step_history": ["workflow_started"],
            "performance_metrics": {},
            "workflow_status": "initializing",
            "created_at": time.time(),
            "updated_at": time.time(),
        }

        # Store initial state
        self.active_workflows[workflow.id] = initial_state
        await self._store_workflow_state(workflow.id, initial_state)

        try:
            # Get appropriate strategy
            strategy = self.strategies.get(workflow.workflow_type)
            if not strategy:
                raise ValueError(
                    f"No strategy available for workflow type: {workflow.workflow_type}"
                )

            self.logger.info(
                f"Executing workflow {workflow.id} using {workflow.workflow_type.value} strategy"
            )

            # Execute workflow
            final_state = await strategy.execute_workflow(
                workflow, initial_state, self.agents
            )

            # Update stored state
            self.active_workflows[workflow.id] = final_state
            await self._store_workflow_state(workflow.id, final_state)

            self.logger.info(
                f"Workflow {workflow.id} completed with status: {final_state['workflow_status']}"
            )

            return final_state

        except Exception as e:
            error_state = initial_state.copy()
            error_state["error_messages"].append(f"Workflow execution failed: {str(e)}")
            error_state["workflow_status"] = "failed"
            error_state["updated_at"] = time.time()

            self.active_workflows[workflow.id] = error_state
            await self._store_workflow_state(workflow.id, error_state)

            self.logger.error(f"Workflow {workflow.id} failed: {e}")
            return error_state

    async def get_workflow_status(
        self, workflow_id: str
    ) -> Optional[OrchestrationState]:
        """Get current status of a workflow"""
        return self.active_workflows.get(workflow_id)

    async def stream_workflow_updates(
        self, workflow_id: str
    ) -> AsyncIterator[OrchestrationState]:
        """Stream real-time updates for a workflow (async generator)"""
        last_update_time = 0

        while workflow_id in self.active_workflows:
            current_state = self.active_workflows[workflow_id]

            if current_state["updated_at"] > last_update_time:
                yield current_state
                last_update_time = current_state["updated_at"]

            if current_state["workflow_status"] in [
                "completed",
                "failed",
                "completed_with_warnings",
            ]:
                break

            await asyncio.sleep(0.5)  # Check for updates every 500ms

    async def get_agent_performance_summary(self) -> Dict[str, Any]:
        """Get performance summary for all agents"""
        summary = {}

        for agent_type, agent in self.agents.items():
            metrics = await agent.get_performance_metrics()
            summary[agent_type.value] = metrics

        return summary

    async def cleanup_completed_workflows(self, older_than_hours: int = 24):
        """Clean up old completed workflows"""
        cutoff_time = time.time() - (older_than_hours * 3600)
        workflows_to_remove = []

        for workflow_id, state in self.active_workflows.items():
            if (
                state["workflow_status"]
                in ["completed", "failed", "completed_with_warnings"]
                and state["updated_at"] < cutoff_time
            ):
                workflows_to_remove.append(workflow_id)

        for workflow_id in workflows_to_remove:
            del self.active_workflows[workflow_id]

        self.logger.info(f"Cleaned up {len(workflows_to_remove)} old workflows")
        return len(workflows_to_remove)

    async def _store_workflow_state(self, workflow_id: str, state: OrchestrationState):
        """Store workflow state in shared memory"""
        await self.memory_layer.store_context(
            agent_id="langgraph_orchestrator",
            context_id=f"workflow_state_{workflow_id}",
            session_id=state["session_id"],
            data=state,
            ttl_seconds=24 * 3600,  # Keep workflow states for 24 hours
            priority=4,  # High priority for workflow state
        )


# Predefined workflow templates
class WorkflowTemplates:
    """Predefined workflow templates for common patterns"""

    @staticmethod
    def create_full_development_pipeline() -> WorkflowDefinition:
        """Create a full development pipeline workflow"""
        return WorkflowDefinition(
            id="template_full_dev_pipeline",
            name="Full Development Pipeline",
            description="Complete development lifecycle: Plan -> Build -> Test -> Secure -> Optimize",
            workflow_type=WorkflowType.SEQUENTIAL,
            orchestration_pattern=OrchestrationPattern.PIPELINE,
            agent_sequence=[
                AgentType.PLANNER,
                AgentType.BUILDER,
                AgentType.QA,
                AgentType.SECURITY,
                AgentType.PERFORMANCE,
            ],
            dependencies={},
            timeout_seconds=7200,  # 2 hours
            retry_policy={"continue_on_failure": False, "max_retries": 1},
            success_criteria={"min_successful_agents": 4},
        )

    @staticmethod
    def create_security_audit_workflow() -> WorkflowDefinition:
        """Create a security-focused audit workflow"""
        return WorkflowDefinition(
            id="template_security_audit",
            name="Security Audit Workflow",
            description="Security-focused analysis and validation",
            workflow_type=WorkflowType.PARALLEL,
            orchestration_pattern=OrchestrationPattern.SCATTER_GATHER,
            agent_sequence=[AgentType.SECURITY, AgentType.QA, AgentType.PERFORMANCE],
            dependencies={},
            timeout_seconds=1800,  # 30 minutes
            retry_policy={"continue_on_failure": True, "max_retries": 2},
            success_criteria={"min_successful_agents": 2},
        )

    @staticmethod
    def create_intelligent_optimization_workflow() -> WorkflowDefinition:
        """Create an intelligent optimization workflow"""
        return WorkflowDefinition(
            id="template_intelligent_optimization",
            name="Intelligent System Optimization",
            description="AI-driven system analysis and optimization",
            workflow_type=WorkflowType.INTELLIGENT,
            orchestration_pattern=OrchestrationPattern.COLLABORATIVE,
            agent_sequence=[
                AgentType.PERFORMANCE,
                AgentType.SECURITY,
                AgentType.QA,
                AgentType.BUILDER,
            ],
            dependencies={},
            timeout_seconds=3600,  # 1 hour
            retry_policy={"continue_on_failure": True, "max_retries": 3},
            success_criteria={"min_successful_agents": 3},
        )


# Factory for creating orchestrator instances
class LangGraphOrchestratorFactory:
    """Factory for creating LangGraph orchestrator instances"""

    @staticmethod
    async def create_orchestrator(
        memory_layer: Optional[SharedMemoryLayer] = None,
    ) -> LangGraphOrchestrator:
        """Create a fully initialized orchestrator"""
        if memory_layer is None:
            memory_layer = SharedMemoryFactory.create_sqlite_backend()
            await memory_layer.initialize()

        orchestrator = LangGraphOrchestrator(memory_layer)
        await orchestrator.initialize()

        return orchestrator

    @staticmethod
    async def create_with_memory_context() -> AsyncContextManager[
        LangGraphOrchestrator
    ]:
        """Create orchestrator with automatic memory management"""

        @asynccontextmanager
        async def orchestrator_context():
            memory_layer = SharedMemoryFactory.create_sqlite_backend()
            async with memory_layer.context_manager():
                orchestrator = LangGraphOrchestrator(memory_layer)
                await orchestrator.initialize()
                try:
                    yield orchestrator
                finally:
                    await orchestrator.cleanup_completed_workflows(
                        0
                    )  # Clean all on shutdown

        return orchestrator_context()


if __name__ == "__main__":

    async def demo():
        """Demonstration of LangGraph orchestration"""
        async with LangGraphOrchestratorFactory.create_with_memory_context() as orchestrator:
            # Create a workflow
            workflow = await orchestrator.create_workflow(
                name="Demo Application Development",
                description="Build a demo application with full pipeline",
                workflow_type=WorkflowType.SEQUENTIAL,
                orchestration_pattern=OrchestrationPattern.PIPELINE,
            )

            # Execute workflow
            initial_context = {
                "goal": "Build user authentication system",
                "requirements": ["secure login", "password reset", "user profiles"],
                "constraints": {"timeline": "1 week", "budget": "$5000"},
            }

            print(f"Starting workflow: {workflow.name}")
            result_state = await orchestrator.execute_workflow(
                workflow, initial_context
            )

            print(f"Workflow completed with status: {result_state['workflow_status']}")
            print(
                f"Steps completed: {result_state['performance_metrics'].get('steps_completed', 0)}"
            )
            print(
                f"Total execution time: {result_state['performance_metrics'].get('total_execution_time', 0):.2f}s"
            )

            if result_state["error_messages"]:
                print(f"Errors encountered: {result_state['error_messages']}")

            # Get agent performance summary
            agent_summary = await orchestrator.get_agent_performance_summary()
            print(f"Agent performance summary: {agent_summary}")

    asyncio.run(demo())
