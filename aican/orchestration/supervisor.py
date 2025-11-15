"""
Supervisor Agent - Multi-Agent Orchestration (Salesforce Agentforce Pattern)

Implements the Supervisor pattern from Salesforce Agentforce 3.0, where a
supervisor agent routes tasks to specialized agents. Supports both simple
routing (direct delegation) and complex orchestration (multi-agent workflows).

Key Features:
- Fast routing for simple tasks (bypass full orchestration)
- Multi-agent orchestration for complex workflows
- Parallel execution (AWS Bedrock pattern)
- Automatic failover and error handling

Based on industry best practices from:
- Salesforce Agentforce: Supervisor + Specialist pattern
- AWS Bedrock: Supervisor with routing mode
- Google Vertex AI: Agent orchestration with A2A protocol

Author: AiCan Team
Date: 2025-11-15
License: MIT
"""

import asyncio
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum


class RoutingStrategy(Enum):
    """Routing strategies for supervisor agent"""
    SIMPLE = "simple"           # Direct routing to single specialist
    PARALLEL = "parallel"       # Execute multiple specialists in parallel
    SEQUENTIAL = "sequential"   # Execute specialists in sequence
    HIERARCHICAL = "hierarchical"  # Nested supervisor delegation


@dataclass
class Task:
    """Task to be executed by agents"""
    id: str
    description: str
    context: Dict[str, Any]
    priority: int = 5  # 1-10, higher = more urgent
    timeout: int = 30  # seconds


@dataclass
class Result:
    """Result from agent execution"""
    task_id: str
    success: bool
    output: Any
    agent_name: str
    latency_ms: int
    error: Optional[str] = None


class SupervisorAgent:
    """
    Supervisor agent that routes tasks to specialist agents (Salesforce pattern)

    The supervisor acts as a single front door, routing requests to the best
    specialist agent. For simple tasks, it bypasses full orchestration for speed.
    For complex tasks, it creates an execution plan and coordinates multiple agents.

    Examples:
        # Create supervisor with specialists
        supervisor = SupervisorAgent(
            specialists={
                "code": CodeReviewAgent(),
                "deploy": DeploymentAgent(),
                "test": TestingAgent()
            }
        )

        # Execute simple task (fast routing)
        result = await supervisor.execute("Deploy to production")

        # Execute complex task (multi-agent orchestration)
        result = await supervisor.execute(
            "Review code, run tests, and deploy if tests pass"
        )
    """

    def __init__(
        self,
        name: str = "supervisor",
        specialists: Optional[Dict[str, Any]] = None,
        router_llm: Optional[Any] = None
    ):
        """
        Initialize supervisor agent

        Args:
            name: Supervisor name
            specialists: Dictionary mapping capability to specialist agent
            router_llm: LLM configuration for routing decisions
        """
        self.name = name
        self.specialists = specialists or {}
        self.router_llm = router_llm
        self.routing_history: List[Dict[str, Any]] = []

    async def execute(self, task: str | Task) -> Result:
        """
        Route task to best specialist, bypass for simple tasks

        Args:
            task: Task description or Task object

        Returns:
            Result from agent execution

        Example:
            >>> result = await supervisor.execute("Review this code")
            >>> print(result.output)
        """
        # Convert string to Task object
        if isinstance(task, str):
            task_obj = Task(
                id=f"task_{len(self.routing_history)}",
                description=task,
                context={}
            )
        else:
            task_obj = task

        # Determine routing strategy
        strategy = self._determine_strategy(task_obj)

        # Execute based on strategy
        if strategy == RoutingStrategy.SIMPLE:
            return await self._execute_simple(task_obj)
        elif strategy == RoutingStrategy.PARALLEL:
            return await self._execute_parallel(task_obj)
        elif strategy == RoutingStrategy.SEQUENTIAL:
            return await self._execute_sequential(task_obj)
        else:
            return await self._execute_hierarchical(task_obj)

    def _determine_strategy(self, task: Task) -> RoutingStrategy:
        """
        Determine best routing strategy for task

        Uses simple heuristics (in production, would use LLM):
        - Single keyword → SIMPLE
        - Multiple keywords with "and" → PARALLEL
        - Multiple keywords with "then" → SEQUENTIAL
        - Complex nested structure → HIERARCHICAL

        Args:
            task: Task to analyze

        Returns:
            Best routing strategy
        """
        description = task.description.lower()

        # Check for sequential indicators
        if any(word in description for word in ["then", "after", "once", "when"]):
            return RoutingStrategy.SEQUENTIAL

        # Check for parallel indicators
        if any(word in description for word in ["and", "also", "additionally"]):
            return RoutingStrategy.PARALLEL

        # Check for hierarchical indicators
        if any(word in description for word in ["if", "unless", "complex", "multi"]):
            return RoutingStrategy.HIERARCHICAL

        # Default to simple
        return RoutingStrategy.SIMPLE

    async def _execute_simple(self, task: Task) -> Result:
        """
        Fast routing for simple tasks (Salesforce pattern)

        Bypasses full orchestration and routes directly to specialist.

        Args:
            task: Task to execute

        Returns:
            Result from specialist execution
        """
        import time

        start = time.time()

        # Route to specialist
        specialist = self._route_simple(task)

        if not specialist:
            return Result(
                task_id=task.id,
                success=False,
                output=None,
                agent_name=self.name,
                latency_ms=int((time.time() - start) * 1000),
                error="No specialist found for task"
            )

        # Execute specialist (placeholder - actual implementation would call agent)
        print(f"🎯 Routing to: {specialist}")
        output = f"Executed by {specialist}: {task.description}"

        latency_ms = int((time.time() - start) * 1000)

        result = Result(
            task_id=task.id,
            success=True,
            output=output,
            agent_name=specialist,
            latency_ms=latency_ms
        )

        # Record routing decision
        self.routing_history.append({
            "task_id": task.id,
            "strategy": "SIMPLE",
            "specialist": specialist,
            "latency_ms": latency_ms
        })

        return result

    async def _execute_parallel(self, task: Task) -> Result:
        """
        Execute multiple agents in parallel (AWS Bedrock pattern)

        Args:
            task: Task to execute

        Returns:
            Merged results from all agents
        """
        import time

        start = time.time()

        # Parse task into subtasks
        subtasks = self._parse_parallel_subtasks(task)

        # Route each subtask to specialist
        specialists = [self._route_simple(st) for st in subtasks]

        # Execute in parallel (placeholder)
        print(f"🔀 Parallel execution: {', '.join(specialists)}")
        results = await asyncio.gather(
            *[self._mock_agent_execution(task, spec) for spec in specialists]
        )

        # Merge results
        merged_output = {
            "subtask_results": results,
            "summary": f"Completed {len(results)} subtasks"
        }

        latency_ms = int((time.time() - start) * 1000)

        return Result(
            task_id=task.id,
            success=True,
            output=merged_output,
            agent_name=f"{self.name}(parallel)",
            latency_ms=latency_ms
        )

    async def _execute_sequential(self, task: Task) -> Result:
        """
        Execute agents in sequence

        Args:
            task: Task to execute

        Returns:
            Result from sequential execution
        """
        import time

        start = time.time()

        # Parse task into sequential steps
        steps = self._parse_sequential_steps(task)

        results = []
        for step in steps:
            specialist = self._route_simple(step)
            print(f"⏭️  Sequential step: {specialist}")
            result = await self._mock_agent_execution(step, specialist)
            results.append(result)

        latency_ms = int((time.time() - start) * 1000)

        return Result(
            task_id=task.id,
            success=True,
            output={"steps": results},
            agent_name=f"{self.name}(sequential)",
            latency_ms=latency_ms
        )

    async def _execute_hierarchical(self, task: Task) -> Result:
        """
        Execute with nested supervisor delegation

        Args:
            task: Task to execute

        Returns:
            Result from hierarchical execution
        """
        import time

        start = time.time()

        print(f"🌳 Hierarchical execution for: {task.description}")

        # Placeholder for complex orchestration logic
        output = f"Hierarchical execution of: {task.description}"

        latency_ms = int((time.time() - start) * 1000)

        return Result(
            task_id=task.id,
            success=True,
            output=output,
            agent_name=f"{self.name}(hierarchical)",
            latency_ms=latency_ms
        )

    def _route_simple(self, task: Task) -> str:
        """
        Fast routing for simple tasks (Salesforce pattern)

        Uses keyword matching (in production, would use fast LLM like gemini-flash)

        Args:
            task: Task to route

        Returns:
            Name of specialist agent
        """
        description = task.description.lower()

        # Keyword-based routing
        if any(word in description for word in ["deploy", "deployment", "release"]):
            return "deployment_agent"
        elif any(word in description for word in ["test", "testing", "verify"]):
            return "testing_agent"
        elif any(word in description for word in ["code", "review", "refactor"]):
            return "code_review_agent"
        elif any(word in description for word in ["monitor", "health", "status"]):
            return "monitoring_agent"
        else:
            return "general_agent"

    def _parse_parallel_subtasks(self, task: Task) -> List[Task]:
        """Parse task into parallel subtasks"""
        # Simple split on "and" (in production, would use LLM)
        parts = task.description.split(" and ")
        return [
            Task(
                id=f"{task.id}_sub{i}",
                description=part.strip(),
                context=task.context
            )
            for i, part in enumerate(parts)
        ]

    def _parse_sequential_steps(self, task: Task) -> List[Task]:
        """Parse task into sequential steps"""
        # Simple split on "then" (in production, would use LLM)
        parts = task.description.split(" then ")
        return [
            Task(
                id=f"{task.id}_step{i}",
                description=part.strip(),
                context=task.context
            )
            for i, part in enumerate(parts)
        ]

    async def _mock_agent_execution(self, task: Task, specialist: str) -> str:
        """Mock agent execution (placeholder)"""
        await asyncio.sleep(0.1)  # Simulate work
        return f"{specialist}: {task.description}"

    def get_metrics(self) -> Dict[str, Any]:
        """Get supervisor metrics"""
        if not self.routing_history:
            return {"total_tasks": 0}

        total_tasks = len(self.routing_history)
        avg_latency = sum(r["latency_ms"] for r in self.routing_history) / total_tasks

        strategies = {}
        for record in self.routing_history:
            strategy = record["strategy"]
            strategies[strategy] = strategies.get(strategy, 0) + 1

        return {
            "total_tasks": total_tasks,
            "avg_latency_ms": round(avg_latency, 2),
            "strategies": strategies
        }


if __name__ == "__main__":
    # Demo: Supervisor agent with different routing strategies
    print("=" * 60)
    print("Supervisor Agent Demo (Salesforce Agentforce Pattern)")
    print("=" * 60)

    async def demo():
        supervisor = SupervisorAgent(name="main_supervisor")

        # Simple routing
        print("\n1. Simple Routing:")
        result1 = await supervisor.execute("Deploy to production")
        print(f"   Result: {result1.agent_name} ({result1.latency_ms}ms)")

        # Parallel routing
        print("\n2. Parallel Routing:")
        result2 = await supervisor.execute("Review code and run tests")
        print(f"   Result: {result2.agent_name} ({result2.latency_ms}ms)")

        # Sequential routing
        print("\n3. Sequential Routing:")
        result3 = await supervisor.execute("Run tests then deploy")
        print(f"   Result: {result3.agent_name} ({result3.latency_ms}ms)")

        # Metrics
        print("\n4. Supervisor Metrics:")
        metrics = supervisor.get_metrics()
        print(f"   Total tasks: {metrics['total_tasks']}")
        print(f"   Avg latency: {metrics['avg_latency_ms']}ms")
        print(f"   Strategies: {metrics['strategies']}")

    asyncio.run(demo())

    print("\n" + "=" * 60)
    print("✅ Supervisor agent demo complete!")
    print("=" * 60)
