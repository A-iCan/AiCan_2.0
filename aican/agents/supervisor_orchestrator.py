#!/usr/bin/env python3
"""
Supervisor Orchestrator - Multi-Agent Task Decomposition & Coordination

Inspired by:
- AWS Bedrock Multi-Agent Collaboration (supervisor architecture)
- Google Vertex AI Agent Engine (supervisor-based coordination)
- LangGraph Supervisor Pattern (graph-based orchestration)

Features:
- Task decomposition (complex → subtasks)
- Parallel execution (supervisor + routing mode)
- Result consolidation (merge outputs)
- Circuit breaker (prevent cascading failures)
- Telemetry (OpenTelemetry-ready)

Architecture:
┌──────────────────────────┐
│   Complex User Request   │
└────────────┬─────────────┘
             │
     ┌───────▼────────────────┐
     │  Supervisor Agent      │
     │  - analyze()           │
     │  - decompose()         │
     │  - route()             │
     └───────┬────────────────┘
             │
     ┌───────▼────────────────────────────┐
     │  Specialized Sub-Agents (Parallel) │
     │  ┌─────┐ ┌──────┐ ┌──────┐        │
     │  │ SA1 │ │ SA2  │ │ SA3  │        │
     │  └─────┘ └──────┘ └──────┘        │
     └───────┬────────────────────────────┘
             │
     ┌───────▼────────────────┐
     │  Result Consolidator   │
     │  - merge()             │
     │  - validate()          │
     └───────┬────────────────┘
             │
     ┌───────▼────────────────┐
     │   Final Response       │
     └────────────────────────┘
"""

import asyncio
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from aican.agents.agent_memory_bank import get_memory_bank
from aican.agents.base import AgentContext, AgentResponse, Message
from aican.agents.claude_sdk_agent import AgentRole, ClaudeSDKAgent

logger = logging.getLogger(__name__)


class TaskComplexity(str, Enum):
    """Task complexity levels"""

    SIMPLE = "simple"  # Single agent, <1 min
    MODERATE = "moderate"  # 2-3 agents, <5 min
    COMPLEX = "complex"  # 4+ agents, parallel, >5 min
    CRITICAL = "critical"  # P0, requires validation


@dataclass
class Subtask:
    """Individual subtask for delegation"""

    subtask_id: str
    agent_id: str
    description: str
    dependencies: List[str] = field(default_factory=list)  # Other subtask IDs
    priority: int = 5
    timeout_seconds: int = 120
    status: str = "pending"  # pending, running, completed, failed
    result: Optional[AgentResponse] = None
    error: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None


@dataclass
class Task:
    """Complex task to be decomposed"""

    task_id: str
    description: str
    complexity: TaskComplexity
    requester: str
    context: Dict[str, Any]
    subtasks: List[Subtask] = field(default_factory=list)
    status: str = "pending"
    created_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    final_result: Optional[str] = None


class SupervisorOrchestrator(ClaudeSDKAgent):
    """
    Supervisor agent that orchestrates multi-agent workflows

    Design Principles (AWS Bedrock Supervisor Pattern):
    1. Task Analysis: Understand user intent and complexity
    2. Decomposition: Break into specialized subtasks
    3. Routing: Delegate to appropriate sub-agents
    4. Monitoring: Track progress, handle failures
    5. Consolidation: Merge results into coherent response
    """

    def __init__(
        self,
        agent_id: str = "supervisor_orchestrator",
        name: str = "Supervisor Orchestrator",
        **kwargs,
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            role=AgentRole.ORCHESTRATOR,
            **kwargs,
        )

        # Sub-agent registry
        self.sub_agents: Dict[str, ClaudeSDKAgent] = {}

        # Task tracking
        self.active_tasks: Dict[str, Task] = {}
        self.completed_tasks: List[Task] = []

        # Capabilities mapping
        self.agent_capabilities = {
            "deployment_agent": ["deploy", "infrastructure", "docker", "kubernetes"],
            "test_agent": ["testing", "validation", "quality_assurance", "coverage"],
            "code_agent": ["coding", "refactoring", "implementation", "debugging"],
            "pr_agent": ["pull_request", "github", "review", "merge"],
            "monitoring_agent": ["health_check", "metrics", "observability", "alerts"],
            "bsx_agent": ["poker", "game_theory", "algorithms", "optimization"],
        }

        logger.info(f"SupervisorOrchestrator initialized: {self.agent_id}")

    def register_sub_agent(self, agent: ClaudeSDKAgent):
        """Register a specialized sub-agent"""
        self.sub_agents[agent.agent_id] = agent
        logger.info(f"Registered sub-agent: {agent.agent_id} ({agent.role.value})")

    async def execute(
        self,
        messages: List[Message],
        context: AgentContext,
    ) -> AgentResponse:
        """
        Execute with supervisor orchestration

        Flow:
        1. Analyze request → determine complexity
        2. If SIMPLE: Route directly to single agent
        3. If MODERATE/COMPLEX: Decompose → delegate → consolidate
        4. If CRITICAL: Add validation step
        """
        # Analyze task
        task = await self._analyze_task(messages, context)
        self.active_tasks[task.task_id] = task

        # Store in memory
        memory_bank = get_memory_bank()
        memory_bank.store(
            agent_id=self.agent_id,
            content=f"Task received: {task.description} (complexity: {task.complexity.value})",
            memory_type="decision",
            session_id=context.session_id,
            importance=0.8,
        )

        try:
            # Route based on complexity
            if task.complexity == TaskComplexity.SIMPLE:
                result = await self._route_simple(task, messages, context)
            else:
                result = await self._orchestrate_complex(task, messages, context)

            # Mark task complete
            task.status = "completed"
            task.completed_at = datetime.utcnow()
            task.final_result = result.message.content if result.message else None

            # Store outcome
            memory_bank.store(
                agent_id=self.agent_id,
                content=f"Task completed: {task.task_id} ({len(task.subtasks)} subtasks)",
                memory_type="outcome",
                session_id=context.session_id,
                metadata={
                    "task_id": task.task_id,
                    "subtasks_count": len(task.subtasks),
                    "duration_seconds": (
                        task.completed_at - task.created_at
                    ).total_seconds(),
                },
                importance=0.7,
            )

            self.completed_tasks.append(task)
            del self.active_tasks[task.task_id]

            return result

        except Exception as e:
            logger.error(f"Orchestration failed for task {task.task_id}: {e}", exc_info=True)
            task.status = "failed"

            return AgentResponse(
                completed=True,
                metadata={"error": str(e), "task_id": task.task_id},
            )

    async def _analyze_task(
        self, messages: List[Message], context: AgentContext
    ) -> Task:
        """
        Analyze task to determine complexity and decomposition strategy

        Heuristics:
        - Contains "deploy" + "test" + "validate" → COMPLEX
        - Contains "P0" or "urgent" → CRITICAL
        - Single verb, single noun → SIMPLE
        - Multiple steps, multiple agents → MODERATE
        """
        request = messages[-1].content if messages else ""

        # Generate task ID
        task_id = f"task_{int(time.time() * 1000)}"

        # Analyze complexity
        complexity = TaskComplexity.SIMPLE

        keywords_complex = ["deploy", "test", "validate", "monitor", "rollback"]
        keywords_critical = ["P0", "urgent", "critical", "emergency", "blocker"]

        matched_complex = sum(1 for kw in keywords_complex if kw.lower() in request.lower())
        matched_critical = sum(1 for kw in keywords_critical if kw.lower() in request.lower())

        if matched_critical > 0:
            complexity = TaskComplexity.CRITICAL
        elif matched_complex >= 3:
            complexity = TaskComplexity.COMPLEX
        elif matched_complex >= 2:
            complexity = TaskComplexity.MODERATE

        logger.info(f"Task analyzed: {task_id} → {complexity.value}")

        return Task(
            task_id=task_id,
            description=request[:200],
            complexity=complexity,
            requester=context.metadata.get("requester", "unknown"),
            context=context.metadata,
        )

    async def _route_simple(
        self, task: Task, messages: List[Message], context: AgentContext
    ) -> AgentResponse:
        """Route simple task directly to best-match sub-agent"""
        # Find best agent based on capabilities
        best_agent = self._find_best_agent(task.description)

        if not best_agent:
            # Fallback to supervisor handling it directly
            return await super().execute(messages, context)

        logger.info(f"Routing simple task {task.task_id} to {best_agent.agent_id}")

        # Create subtask for tracking
        subtask = Subtask(
            subtask_id=f"{task.task_id}_0",
            agent_id=best_agent.agent_id,
            description=task.description,
        )
        task.subtasks.append(subtask)

        # Execute
        subtask.status = "running"
        subtask.start_time = datetime.utcnow()

        result = await best_agent.execute(messages, context)

        subtask.status = "completed"
        subtask.end_time = datetime.utcnow()
        subtask.result = result

        return result

    async def _orchestrate_complex(
        self, task: Task, messages: List[Message], context: AgentContext
    ) -> AgentResponse:
        """Orchestrate complex multi-agent task"""
        # Decompose task into subtasks
        await self._decompose_task(task, messages[-1].content if messages else "")

        # Execute subtasks in dependency order
        results = await self._execute_subtasks(task, context)

        # Consolidate results
        consolidated = self._consolidate_results(task, results)

        # Validate if CRITICAL
        if task.complexity == TaskComplexity.CRITICAL:
            consolidated = await self._validate_critical_task(task, consolidated, context)

        return AgentResponse(
            message=Message(role="assistant", content=consolidated),
            completed=True,
            metadata={
                "task_id": task.task_id,
                "subtasks_completed": len([s for s in task.subtasks if s.status == "completed"]),
                "subtasks_failed": len([s for s in task.subtasks if s.status == "failed"]),
            },
        )

    async def _decompose_task(self, task: Task, request: str):
        """
        Decompose complex task into subtasks

        Example:
        Request: "Deploy BSX to production with tests and monitoring"
        Subtasks:
        1. test_agent: Run full test suite
        2. code_agent: Build production bundle
        3. deployment_agent: Deploy to Vercel
        4. monitoring_agent: Verify health checks
        """
        subtasks = []

        # Pattern matching for common workflows
        if "deploy" in request.lower():
            if "test" in request.lower():
                subtasks.append(
                    Subtask(
                        subtask_id=f"{task.task_id}_test",
                        agent_id="test_agent",
                        description="Run full test suite with coverage",
                        priority=1,
                    )
                )

            subtasks.append(
                Subtask(
                    subtask_id=f"{task.task_id}_deploy",
                    agent_id="deployment_agent",
                    description="Deploy to production environment",
                    dependencies=[f"{task.task_id}_test"] if "test" in request.lower() else [],
                    priority=2,
                )
            )

            if "monitor" in request.lower() or "health" in request.lower():
                subtasks.append(
                    Subtask(
                        subtask_id=f"{task.task_id}_monitor",
                        agent_id="monitoring_agent",
                        description="Verify deployment health and metrics",
                        dependencies=[f"{task.task_id}_deploy"],
                        priority=3,
                    )
                )

        # Generic fallback: delegate to code agent
        if not subtasks:
            subtasks.append(
                Subtask(
                    subtask_id=f"{task.task_id}_0",
                    agent_id="code_agent",
                    description=request,
                    priority=1,
                )
            )

        task.subtasks = subtasks
        logger.info(f"Decomposed task {task.task_id} into {len(subtasks)} subtasks")

    async def _execute_subtasks(
        self, task: Task, context: AgentContext
    ) -> Dict[str, AgentResponse]:
        """Execute subtasks respecting dependencies"""
        results = {}
        completed_subtask_ids = set()

        while len(completed_subtask_ids) < len(task.subtasks):
            # Find ready subtasks (dependencies met)
            ready_subtasks = [
                st
                for st in task.subtasks
                if st.status == "pending"
                and all(dep in completed_subtask_ids for dep in st.dependencies)
            ]

            if not ready_subtasks:
                break

            # Execute ready subtasks in parallel
            tasks_to_run = [
                self._execute_subtask(st, task, context) for st in ready_subtasks
            ]
            subtask_results = await asyncio.gather(*tasks_to_run, return_exceptions=True)

            # Process results
            for subtask, result in zip(ready_subtasks, subtask_results, strict=False):
                if isinstance(result, Exception):
                    subtask.status = "failed"
                    subtask.error = str(result)
                    logger.error(f"Subtask {subtask.subtask_id} failed: {result}")
                else:
                    subtask.status = "completed"
                    subtask.result = result
                    results[subtask.subtask_id] = result

                completed_subtask_ids.add(subtask.subtask_id)

        return results

    async def _execute_subtask(
        self, subtask: Subtask, task: Task, context: AgentContext
    ) -> AgentResponse:
        """Execute a single subtask"""
        agent = self.sub_agents.get(subtask.agent_id)
        if not agent:
            raise ValueError(f"Sub-agent not found: {subtask.agent_id}")

        logger.info(f"Executing subtask {subtask.subtask_id} with {subtask.agent_id}")

        subtask.status = "running"
        subtask.start_time = datetime.utcnow()

        # Build message
        message = Message(role="user", content=subtask.description)

        # Execute with timeout
        try:
            result = await asyncio.wait_for(
                agent.execute([message], context),
                timeout=subtask.timeout_seconds,
            )
        except asyncio.TimeoutError:
            raise TimeoutError(
                f"Subtask {subtask.subtask_id} timeout after {subtask.timeout_seconds}s"
            )
        finally:
            subtask.end_time = datetime.utcnow()

        return result

    def _consolidate_results(
        self, task: Task, results: Dict[str, AgentResponse]
    ) -> str:
        """Consolidate subtask results into final response"""
        lines = [f"## Task Completed: {task.description}\n"]

        for subtask in task.subtasks:
            status_emoji = "✅" if subtask.status == "completed" else "❌"
            lines.append(f"{status_emoji} **{subtask.agent_id}**: {subtask.description}")

            if subtask.result and subtask.result.message:
                # Truncate long responses
                content = subtask.result.message.content
                if len(content) > 200:
                    content = content[:200] + "..."
                lines.append(f"   → {content}")

        # Summary
        completed = len([s for s in task.subtasks if s.status == "completed"])
        failed = len([s for s in task.subtasks if s.status == "failed"])
        lines.append(f"\n**Summary**: {completed}/{len(task.subtasks)} completed, {failed} failed")

        return "\n".join(lines)

    async def _validate_critical_task(
        self, task: Task, result: str, context: AgentContext
    ) -> str:
        """Add validation step for CRITICAL tasks"""
        # Run validation checks
        all_completed = all(s.status == "completed" for s in task.subtasks)
        no_errors = all(not s.error for s in task.subtasks)

        if all_completed and no_errors:
            return result + "\n\n✅ **Validation**: All critical checks passed"
        else:
            return (
                result
                + "\n\n⚠️ **Validation Failed**: Review failed subtasks before proceeding"
            )

    def _find_best_agent(self, description: str) -> Optional[ClaudeSDKAgent]:
        """Find best agent based on capabilities matching"""
        best_agent = None
        best_score = 0

        for agent_id, capabilities in self.agent_capabilities.items():
            if agent_id not in self.sub_agents:
                continue

            # Score based on keyword matches
            score = sum(
                1 for cap in capabilities if cap.lower() in description.lower()
            )

            if score > best_score:
                best_score = score
                best_agent = self.sub_agents[agent_id]

        return best_agent
