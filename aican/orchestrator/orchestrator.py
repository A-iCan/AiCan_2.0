"""
Agent Orchestrator - Anthropic Multi-Agent Research Pattern

Implements orchestrator-worker pattern where:
- Lead agent (orchestrator) handles planning, delegation, and synthesis
- Worker agents execute specialized tasks in parallel
- 90.2% performance improvement demonstrated by Anthropic

Based on: https://www.anthropic.com/engineering/multi-agent-research-system
"""

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from aican.agents.base import AgentContext, AgentResponse, BaseAgent, Message

# OpenTelemetry tracing (industry standard)
try:
    from opentelemetry import trace
    from opentelemetry.trace import Status, StatusCode
    TRACING_ENABLED = True
except ImportError:
    TRACING_ENABLED = False
    logging.warning("OpenTelemetry not available for orchestrator")

logger = logging.getLogger(__name__)


class TaskStatus(Enum):
    """Status of orchestrated tasks"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class SubTask:
    """Subtask for worker agents"""
    task_id: str
    agent_name: str
    description: str
    input_data: Dict[str, Any]
    dependencies: List[str]  # IDs of tasks that must complete first
    status: TaskStatus = TaskStatus.PENDING
    result: Optional[Any] = None
    error: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None


@dataclass
class ExecutionPlan:
    """Execution plan created by lead agent"""
    plan_id: str
    subtasks: List[SubTask]
    parallel_groups: List[List[str]]  # Groups of task IDs that can run in parallel
    estimated_duration_seconds: float
    metadata: Dict[str, Any]


class AgentOrchestrator:
    """
    Orchestrator-Worker Pattern Implementation (Anthropic Best Practice)

    Architecture:
    - Lead Agent (Orchestrator): Global planning, delegation, synthesis
      - Narrow tool permissions: "read and route"
      - Responsible for overall strategy
    - Worker Agents: Specialized execution
      - Clear inputs/outputs
      - Single goal per agent
      - Parallel execution where possible

    Performance: 90.2% improvement over single-agent (Anthropic research eval)
    """

    def __init__(
        self,
        lead_agent: BaseAgent,
        worker_agents: Dict[str, BaseAgent],
        max_parallel_workers: int = 5,
        enable_tracing: bool = True,
    ):
        """
        Initialize orchestrator.

        Args:
            lead_agent: Lead agent for planning/synthesis (e.g., Claude Opus)
            worker_agents: Dict of worker agents by name (e.g., Claude Sonnet workers)
            max_parallel_workers: Maximum workers to run in parallel
            enable_tracing: Enable OpenTelemetry tracing
        """
        self.lead_agent = lead_agent
        self.worker_agents = worker_agents
        self.max_parallel_workers = max_parallel_workers
        self.tracer = None

        if enable_tracing and TRACING_ENABLED:
            self.tracer = trace.get_tracer("aican.orchestrator")

        logger.info(
            f"Orchestrator initialized with lead={lead_agent.name}, "
            f"workers={list(worker_agents.keys())}"
        )

    async def execute_task(
        self,
        task_description: str,
        context: AgentContext,
        additional_data: Optional[Dict[str, Any]] = None,
    ) -> AgentResponse:
        """
        Execute task using orchestrator-worker pattern.

        Steps:
        1. Lead agent creates execution plan
        2. Workers execute subtasks in parallel where possible
        3. Lead agent synthesizes results

        Args:
            task_description: High-level task description
            context: Agent execution context
            additional_data: Optional additional context data

        Returns:
            AgentResponse with synthesized result
        """
        span_attrs = {
            "task.description": task_description,
            "orchestrator.worker_count": len(self.worker_agents),
        }

        if self.tracer:
            span = self.tracer.start_as_current_span(
                "orchestrator.execute_task",
                attributes=span_attrs
            )
        else:
            from contextlib import nullcontext
            span = nullcontext()

        with span:
            try:
                # STEP 1: Lead agent creates execution plan
                logger.info(f"Step 1: Lead agent planning task: {task_description}")
                plan = await self._create_execution_plan(
                    task_description, context, additional_data
                )

                if self.tracer and TRACING_ENABLED:
                    span.set_attribute("plan.subtask_count", len(plan.subtasks))
                    span.set_attribute("plan.parallel_groups", len(plan.parallel_groups))

                # STEP 2: Execute subtasks in parallel groups
                logger.info(f"Step 2: Executing {len(plan.subtasks)} subtasks")
                await self._execute_subtasks(plan, context)

                # STEP 3: Lead agent synthesizes results
                logger.info("Step 3: Lead agent synthesizing results")
                final_result = await self._synthesize_results(plan, context)

                if self.tracer and TRACING_ENABLED:
                    span.set_status(Status(StatusCode.OK))
                    span.set_attribute("execution.success", True)

                return final_result

            except Exception as e:
                logger.error(f"Orchestration failed: {e}", exc_info=True)
                if self.tracer and TRACING_ENABLED:
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                    span.set_attribute("execution.success", False)
                    span.set_attribute("error.type", type(e).__name__)
                raise

    async def _create_execution_plan(
        self,
        task_description: str,
        context: AgentContext,
        additional_data: Optional[Dict[str, Any]],
    ) -> ExecutionPlan:
        """
        Use lead agent to create execution plan.

        The lead agent:
        - Analyzes the task
        - Decomposes into subtasks
        - Assigns to appropriate workers
        - Identifies dependencies and parallelization opportunities
        """
        # Create planning prompt for lead agent
        planning_prompt = f"""
Task: {task_description}

Available worker agents: {list(self.worker_agents.keys())}

Create an execution plan by:
1. Breaking down the task into subtasks
2. Assigning each subtask to the most appropriate worker agent
3. Identifying dependencies between subtasks
4. Grouping independent subtasks that can run in parallel

Additional context: {additional_data or 'None'}

Provide a structured plan with:
- Subtask descriptions
- Worker assignments
- Dependency chains
- Parallelization groups
"""

        messages = [Message(content=planning_prompt, role="user")]

        # Lead agent creates plan (using execute_with_observability for tracing)
        response = await self.lead_agent.execute_with_observability(messages, context)

        # Parse response into ExecutionPlan
        # NOTE: In production, use structured output parsing (e.g., JSON schema)
        # For now, create a simple plan based on available workers
        plan = self._parse_plan_from_response(response, task_description)

        logger.info(f"Created plan with {len(plan.subtasks)} subtasks")
        return plan

    def _parse_plan_from_response(
        self, response: AgentResponse, task_description: str
    ) -> ExecutionPlan:
        """
        Parse execution plan from lead agent response.

        NOTE: Production implementation should use structured output (JSON schema).
        This is a simplified version for demonstration.
        """
        import uuid

        # Create subtasks for each available worker
        # In production, parse from structured LLM output
        subtasks = []
        worker_names = list(self.worker_agents.keys())

        for idx, worker_name in enumerate(worker_names[:3]):  # Limit to 3 for demo
            subtask = SubTask(
                task_id=f"task_{idx}",
                agent_name=worker_name,
                description=f"Execute {worker_name} analysis for: {task_description}",
                input_data={"task": task_description, "worker_role": worker_name},
                dependencies=[],  # No dependencies for parallel execution
            )
            subtasks.append(subtask)

        # Group all subtasks for parallel execution (no dependencies)
        parallel_groups = [[t.task_id for t in subtasks]]

        plan = ExecutionPlan(
            plan_id=str(uuid.uuid4()),
            subtasks=subtasks,
            parallel_groups=parallel_groups,
            estimated_duration_seconds=len(subtasks) * 10.0,  # Rough estimate
            metadata={"created_at": datetime.utcnow().isoformat()},
        )

        return plan

    async def _execute_subtasks(self, plan: ExecutionPlan, context: AgentContext):
        """
        Execute subtasks in parallel groups (Anthropic pattern).

        Processes parallel groups sequentially, but within each group
        executes tasks in parallel using asyncio.gather.
        """
        for group_idx, task_ids in enumerate(plan.parallel_groups):
            logger.info(
                f"Executing parallel group {group_idx + 1}/{len(plan.parallel_groups)} "
                f"with {len(task_ids)} tasks"
            )

            # Get subtasks for this group
            group_tasks = [
                task for task in plan.subtasks if task.task_id in task_ids
            ]

            # Execute in parallel (limited by max_parallel_workers)
            semaphore = asyncio.Semaphore(self.max_parallel_workers)

            async def execute_with_semaphore(subtask: SubTask):
                async with semaphore:
                    return await self._execute_single_subtask(subtask, context)

            # Run all tasks in group in parallel
            await asyncio.gather(
                *[execute_with_semaphore(task) for task in group_tasks],
                return_exceptions=True
            )

    async def _execute_single_subtask(
        self, subtask: SubTask, context: AgentContext
    ) -> SubTask:
        """Execute a single subtask using assigned worker agent."""
        subtask.start_time = datetime.utcnow()
        subtask.status = TaskStatus.IN_PROGRESS

        try:
            # Get assigned worker
            worker = self.worker_agents.get(subtask.agent_name)
            if not worker:
                raise ValueError(f"Worker agent '{subtask.agent_name}' not found")

            # Create message for worker
            messages = [Message(content=subtask.description, role="user")]

            # Execute worker with observability
            response = await worker.execute_with_observability(messages, context)

            # Store result
            subtask.result = response
            subtask.status = TaskStatus.COMPLETED
            subtask.end_time = datetime.utcnow()

            logger.info(f"Subtask {subtask.task_id} completed successfully")

        except Exception as e:
            logger.error(f"Subtask {subtask.task_id} failed: {e}", exc_info=True)
            subtask.error = str(e)
            subtask.status = TaskStatus.FAILED
            subtask.end_time = datetime.utcnow()

        return subtask

    async def _synthesize_results(
        self, plan: ExecutionPlan, context: AgentContext
    ) -> AgentResponse:
        """
        Use lead agent to synthesize worker results (Anthropic pattern).

        The lead agent:
        - Reviews all worker outputs
        - Identifies conflicts or gaps
        - Synthesizes into coherent final result
        """
        # Gather results from completed subtasks
        results_summary = []
        for subtask in plan.subtasks:
            if subtask.status == TaskStatus.COMPLETED and subtask.result:
                results_summary.append(
                    f"Worker {subtask.agent_name}: {subtask.result.message.content if subtask.result.message else 'No output'}"
                )
            elif subtask.status == TaskStatus.FAILED:
                results_summary.append(
                    f"Worker {subtask.agent_name}: FAILED - {subtask.error}"
                )

        # Create synthesis prompt
        synthesis_prompt = f"""
Based on the following worker agent results, synthesize a coherent final answer:

{chr(10).join(results_summary)}

Provide a comprehensive synthesis that:
1. Integrates insights from all workers
2. Resolves any conflicts or contradictions
3. Identifies any gaps in the analysis
4. Provides a clear, actionable conclusion
"""

        messages = [Message(content=synthesis_prompt, role="user")]

        # Lead agent synthesizes
        final_response = await self.lead_agent.execute_with_observability(
            messages, context
        )

        logger.info("Synthesis complete")
        return final_response

    async def health_check(self) -> Dict[str, Any]:
        """Check health of orchestrator and all agents."""
        lead_health = await self.lead_agent.health_check()

        worker_health = {}
        for name, worker in self.worker_agents.items():
            worker_health[name] = await worker.health_check()

        return {
            "orchestrator": "healthy",
            "lead_agent": lead_health,
            "worker_agents": worker_health,
            "max_parallel_workers": self.max_parallel_workers,
            "tracing_enabled": self.tracer is not None,
            "timestamp": datetime.utcnow().isoformat(),
        }
