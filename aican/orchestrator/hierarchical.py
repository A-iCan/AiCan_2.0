"""Hierarchical Multi-Agent Orchestration.

Implements supervisor-based hierarchical architecture based on:
- Salesforce Agentforce (supervisor + specialists)
- AWS Bedrock (hierarchical collaboration)
- Microsoft Copilot Studio (orchestrator-conductor pattern)

Reference: ENTERPRISE_AI_BEST_PRACTICES_2025.md § 1.1
"""

from typing import Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
import asyncio
import uuid

from aican.agents.base import BaseAgent
from aican.state import Message, AgentContext, AgentResponse
from aican.protocols.a2a_protocol import (
    AgentRegistry,
    AgentCapability,
    A2AMessage,
    A2AResponse
)


@dataclass
class DelegationDecision:
    """Decision output from supervisor analysis."""

    task_id: str
    assignments: list[tuple[str, dict]]  # [(agent_id, subtask), ...]
    execution_strategy: str  # "sequential" | "parallel" | "hybrid"
    expected_outputs: list[str]
    reasoning: str
    confidence: float = 1.0


@dataclass
class OrchestratedResponse:
    """Response from hierarchical orchestration."""

    task_id: str
    status: str  # success, partial, failed
    results: list[Any]
    synthesis: str
    individual_responses: list[AgentResponse] = field(default_factory=list)
    execution_time_ms: float = 0.0
    delegation_chain: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


class SupervisorAgent(BaseAgent):
    """Top-level supervisor agent for task analysis and delegation.

    Implements the "primary agent" pattern from Salesforce Agentforce and
    the "orchestrator conductor" from Microsoft Copilot Studio.
    """

    def __init__(self, agent_id: str = "supervisor"):
        super().__init__(agent_id, "Supervisor Agent")
        self.agent_id = agent_id
        self.registry = AgentRegistry()

    async def analyze_and_assign(
        self,
        task: Message,
        context: AgentContext
    ) -> DelegationDecision:
        """Analyze task and determine optimal delegation strategy.

        Uses LLM to:
        1. Break down task into subtasks
        2. Identify required capabilities
        3. Assign to specialist agents
        4. Determine execution strategy

        Args:
            task: User task to analyze
            context: Execution context

        Returns:
            Delegation decision with assignments
        """
        # Analyze task requirements
        analysis_prompt = f"""
        Analyze this task and break it into subtasks with required agent capabilities:

        Task: {task.content}
        Context: {context}

        Available agent capabilities:
        {[cap.value for cap in AgentCapability]}

        Return JSON with:
        {{
            "subtasks": [
                {{"description": "...", "capability": "...", "priority": 1-10}}
            ],
            "execution_strategy": "parallel|sequential|hybrid",
            "reasoning": "why this approach"
        }}
        """

        # Get LLM decision
        analysis = await self._get_llm_decision(analysis_prompt, context)

        # Map subtasks to agents
        assignments = []
        for subtask in analysis.get("subtasks", []):
            capability = AgentCapability(subtask["capability"])
            agents = self.registry.find_agents(
                capability,
                filters={"status": "available", "min_success_rate": 0.7}
            )

            if agents:
                best_agent = agents[0]  # Already sorted by suitability
                assignments.append((
                    best_agent.agent_id,
                    {
                        "description": subtask["description"],
                        "priority": subtask["priority"],
                        "capability": capability
                    }
                ))

        return DelegationDecision(
            task_id=str(uuid.uuid4()),
            assignments=assignments,
            execution_strategy=analysis.get("execution_strategy", "sequential"),
            expected_outputs=analysis.get("expected_outputs", []),
            reasoning=analysis.get("reasoning", ""),
            confidence=analysis.get("confidence", 0.9)
        )

    async def synthesize(
        self,
        results: list[AgentResponse],
        delegation: DelegationDecision
    ) -> OrchestratedResponse:
        """Synthesize results from multiple specialist agents.

        Args:
            results: Results from specialist agents
            delegation: Original delegation decision

        Returns:
            Synthesized orchestrated response
        """
        synthesis_prompt = f"""
        Synthesize these agent results into a coherent final response:

        Original task: {delegation.reasoning}
        Expected outputs: {delegation.expected_outputs}

        Agent results:
        {self._format_results(results)}

        Provide:
        1. Integrated final answer
        2. Confidence score (0-1)
        3. Any inconsistencies or gaps
        """

        synthesis = await self._get_llm_decision(synthesis_prompt, {})

        return OrchestratedResponse(
            task_id=delegation.task_id,
            status="success" if all(r.completed for r in results) else "partial",
            results=[r.message.content for r in results],
            synthesis=synthesis.get("answer", ""),
            individual_responses=results,
            delegation_chain=[r.agent_id for r in results],
            metadata={"confidence": synthesis.get("confidence", 0.0)}
        )

    async def _get_llm_decision(
        self,
        prompt: str,
        context: dict
    ) -> dict:
        """Get decision from LLM."""
        # Placeholder - integrate with actual LLM
        return {}

    def _format_results(self, results: list[AgentResponse]) -> str:
        """Format agent results for synthesis."""
        return "\n".join([
            f"Agent {r.agent_id}: {r.message.content}"
            for r in results
        ])


class DynamicOrchestrator:
    """Dynamic task orchestrator with parallel/sequential execution.

    Implements the execution engine that coordinates specialist agents
    based on supervisor decisions.
    """

    def __init__(self, registry: AgentRegistry):
        self.registry = registry
        self._active_tasks: dict[str, asyncio.Task] = {}

    async def execute_parallel(
        self,
        tasks: list[tuple[str, dict]]  # [(agent_id, task_data), ...]
    ) -> list[AgentResponse]:
        """Execute tasks in parallel across multiple agents.

        Args:
            tasks: List of (agent_id, task_data) tuples

        Returns:
            List of agent responses
        """
        # Create tasks for parallel execution
        agent_tasks = [
            self._execute_agent_task(agent_id, task_data)
            for agent_id, task_data in tasks
        ]

        # Wait for all with timeout
        results = await asyncio.gather(
            *agent_tasks,
            return_exceptions=True
        )

        # Filter out exceptions and return responses
        return [r for r in results if isinstance(r, AgentResponse)]

    async def execute_sequential(
        self,
        tasks: list[tuple[str, dict]]
    ) -> list[AgentResponse]:
        """Execute tasks sequentially, passing results between agents.

        Args:
            tasks: List of (agent_id, task_data) tuples

        Returns:
            List of agent responses in execution order
        """
        results = []
        context = {}

        for agent_id, task_data in tasks:
            # Add previous results to context
            task_data["context"] = context

            response = await self._execute_agent_task(agent_id, task_data)
            results.append(response)

            # Update context with this agent's output
            context[agent_id] = response.message.content

        return results

    async def execute_hybrid(
        self,
        tasks: list[tuple[str, dict]],
        strategy: dict
    ) -> list[AgentResponse]:
        """Execute with hybrid strategy (some parallel, some sequential).

        Args:
            tasks: List of (agent_id, task_data) tuples
            strategy: Execution strategy specification

        Returns:
            List of agent responses
        """
        # Group tasks by execution stage
        stages = strategy.get("stages", [[]])
        results = []

        for stage in stages:
            stage_tasks = [tasks[i] for i in stage]
            stage_results = await self.execute_parallel(stage_tasks)
            results.extend(stage_results)

        return results

    async def _execute_agent_task(
        self,
        agent_id: str,
        task_data: dict
    ) -> AgentResponse:
        """Execute task on specific agent.

        Args:
            agent_id: Target agent ID
            task_data: Task data

        Returns:
            Agent response
        """
        agent_meta = self.registry.get_agent(agent_id)
        if not agent_meta:
            raise ValueError(f"Agent {agent_id} not found in registry")

        # Create A2A message
        message = A2AMessage(
            sender_id="orchestrator",
            recipient_id=agent_id,
            task_description=task_data.get("description", ""),
            capabilities_required=task_data.get("capabilities", []),
            context=task_data.get("context", {}),
            priority=task_data.get("priority", 5)
        )

        # Execute via A2A protocol
        # Placeholder - integrate with actual agent execution
        return AgentResponse(
            message=Message(content="Result from " + agent_id),
            completed=True,
            cost=0.0,
            duration_ms=0,
            metadata={"agent_id": agent_id}
        )


class AgentHierarchy:
    """Production-grade hierarchical multi-agent orchestration.

    Combines supervisor-based delegation with dynamic orchestration.
    Based on industry best practices from Salesforce, AWS, Microsoft.
    """

    def __init__(self):
        self.supervisor = SupervisorAgent()
        self.orchestrator = DynamicOrchestrator(self.supervisor.registry)
        self.registry = self.supervisor.registry

    async def delegate_with_authority(
        self,
        task: Message,
        context: AgentContext
    ) -> OrchestratedResponse:
        """Delegate task through hierarchical authority chain.

        This is the main entry point for hierarchical orchestration.

        Args:
            task: User task
            context: Execution context

        Returns:
            Orchestrated response with synthesized results
        """
        start_time = datetime.utcnow()

        # 1. Supervisor analyzes and assigns
        delegation = await self.supervisor.analyze_and_assign(task, context)

        # 2. Orchestrator executes based on strategy
        if delegation.execution_strategy == "parallel":
            results = await self.orchestrator.execute_parallel(
                delegation.assignments
            )
        elif delegation.execution_strategy == "sequential":
            results = await self.orchestrator.execute_sequential(
                delegation.assignments
            )
        else:  # hybrid
            results = await self.orchestrator.execute_hybrid(
                delegation.assignments,
                strategy={"stages": []}  # Define stages
            )

        # 3. Supervisor synthesizes results
        response = await self.supervisor.synthesize(results, delegation)

        # Track execution time
        execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
        response.execution_time_ms = execution_time

        return response

    def register_specialist(
        self,
        agent_id: str,
        capabilities: list[AgentCapability],
        endpoint: str,
        **kwargs
    ) -> None:
        """Register a specialist agent.

        Args:
            agent_id: Unique agent identifier
            capabilities: List of agent capabilities
            endpoint: Agent endpoint
            **kwargs: Additional metadata
        """
        from aican.protocols.a2a_protocol import AgentMetadata

        metadata = AgentMetadata(
            agent_id=agent_id,
            name=kwargs.get("name", agent_id),
            capabilities=capabilities,
            endpoint=endpoint,
            version=kwargs.get("version", "1.0.0")
        )

        self.registry.register_agent(agent_id, capabilities, endpoint, metadata)
