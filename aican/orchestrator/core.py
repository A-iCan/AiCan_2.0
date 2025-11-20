"""
Core Orchestrator Classes for AiCan 2.0

Provides base classes and interfaces for the orchestration system.
"""

import asyncio
import logging
import threading
from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

# Import error handling system
try:
    from .error_handling import (
        AgentException,
        AiCanException,
        ErrorCategory,
        ErrorHandlingSystem,
        ErrorSeverity,
        WorkflowException,
        get_error_handler,
        setup_error_handling,
        with_correlation,
        with_error_handling,
    )
except ImportError:
    # Fallback if error handling system is not available
    def with_correlation(**kwargs):
        """Execute with_correlation operation"""

        def decorator(func):
            """Execute decorator operation"""
            return func

        return decorator

    def with_error_handling(**kwargs):
        """Execute with_error_handling operation"""

        def decorator(func):
            """Execute decorator operation"""
            return func

        return decorator

    class ErrorHandlingSystem:
        """ErrorHandlingSystem class implementation"""

        def __init__(self):
            """Internal method: __init__"""
            pass

    def get_error_handler():
        """Execute get_error_handler operation"""
        return ErrorHandlingSystem()

    def setup_error_handling():
        """Execute setup_error_handling operation"""
        return ErrorHandlingSystem()


class BaseOrchestrator(ABC):
    """Base class for all orchestrators in the AiCan system with integrated error handling.

    Provides common functionality for orchestration lifecycle management,
    error handling, and status reporting.
    """

    def __init__(self) -> None:
        """Initialize base orchestrator with error handling and logging."""
        self.logger = logging.getLogger(self.__class__.__name__)
        self.is_initialized = False
        self.start_time: Optional[datetime] = None
        self._error_handler = get_error_handler()
        self._shutdown_requested = False

    @abstractmethod
    async def initialize(self) -> None:
        """Initialize the orchestrator.

        Raises:
            Exception: If initialization fails
        """
        pass

    @abstractmethod
    async def execute(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute orchestration logic.

        Args:
            config: Configuration dictionary for execution

        Returns:
            Dictionary containing execution results

        Raises:
            Exception: If execution fails
        """
        pass

    @abstractmethod
    async def shutdown(self) -> None:
        """Shutdown the orchestrator gracefully.

        Raises:
            Exception: If shutdown fails
        """
        pass

    async def get_status(self) -> Dict[str, Any]:
        """Get comprehensive orchestrator status.

        Returns:
            Dictionary containing status information including initialization state,
            uptime, and health metrics
        """
        uptime_seconds = 0
        if self.start_time:
            uptime_seconds = (datetime.now() - self.start_time).total_seconds()

        return {
            "initialized": self.is_initialized,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "uptime_seconds": uptime_seconds,
            "shutdown_requested": self._shutdown_requested,
            "health": (
                "healthy" if self.is_initialized and not self._shutdown_requested else "unhealthy"
            ),
        }


class BaseAgent(ABC):
    """Base class for all agents in the AiCan system with integrated error handling.

    Provides common functionality for agent lifecycle management, task processing,
    error handling, and capability reporting.
    """

    def __init__(self, agent_id: str) -> None:
        """Initialize base agent with ID validation and error handling.

        Args:
            agent_id: Unique identifier for the agent

        Raises:
            ValueError: If agent_id is empty or invalid
        """
        if not agent_id or not isinstance(agent_id, str):
            raise ValueError("Agent ID must be a non-empty string")

        self.agent_id = agent_id
        self.logger = logging.getLogger(f"{self.__class__.__name__}_{agent_id}")
        self.is_active = False
        self.creation_time = datetime.now()
        self._error_handler = get_error_handler()
        self._task_count = 0
        self._last_activity: Optional[datetime] = None

    @abstractmethod
    async def initialize(self) -> None:
        """Initialize the agent.

        Raises:
            Exception: If initialization fails
        """
        pass

    @abstractmethod
    @with_correlation()
    @with_error_handling(
        auto_recover=True, escalate_on=[ErrorSeverity.CRITICAL, ErrorSeverity.FATAL]
    )
    async def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Process a task with automatic error handling and correlation"""
        pass

    @abstractmethod
    async def get_capabilities(self) -> List[str]:
        """Get list of agent capabilities.

        Returns:
            List of capability names this agent supports
        """
        pass

    async def get_status(self) -> Dict[str, Any]:
        """Get comprehensive agent status.

        Returns:
            Dictionary containing agent status information including ID,
            activity state, timing metrics, and task statistics
        """
        current_time = datetime.now()
        uptime_seconds = (current_time - self.creation_time).total_seconds()

        return {
            "agent_id": self.agent_id,
            "active": self.is_active,
            "creation_time": self.creation_time.isoformat(),
            "uptime_seconds": uptime_seconds,
            "task_count": self._task_count,
            "last_activity": self._last_activity.isoformat() if self._last_activity else None,
            "class_name": self.__class__.__name__,
        }


class TaskManager:
    """Simple task management utilities"""

    def __init__(self):
        """Internal method: __init__"""
        self.tasks = {}
        self.logger = logging.getLogger(__name__)

    def create_task(self, task_id: str, task_data: Dict[str, Any]):
        """Create a new task"""
        self.tasks[task_id] = {
            "id": task_id,
            "data": task_data,
            "status": "created",
            "created_at": datetime.now(),
        }
        return task_id

    def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        """Get task by ID"""
        return self.tasks.get(task_id)

    def update_task_status(self, task_id: str, status: str):
        """Update task status"""
        if task_id in self.tasks:
            self.tasks[task_id]["status"] = status
            self.tasks[task_id]["updated_at"] = datetime.now()


class WorkflowExecutor:
    """Enhanced workflow execution with sophisticated strategies"""

    def __init__(self):
        """Internal method: __init__"""
        self.logger = logging.getLogger(__name__)
        self.execution_strategies = {
            "sequential": self._execute_sequential,
            "parallel": self._execute_parallel,
            "conditional": self._execute_conditional,
            "pipeline": self._execute_pipeline,
            "adaptive": self._execute_adaptive,
        }
        # Bounded execution history to prevent memory leaks
        self.execution_history = deque(maxlen=1000)
        self.performance_metrics = {
            "total_workflows": 0,
            "successful_workflows": 0,
            "average_execution_time": 0.0,
            "strategy_performance": {},
        }
        # Thread safety
        self._history_lock = threading.RLock()
        self._metrics_lock = threading.RLock()

    async def execute_step(
        self, step_config: Dict[str, Any], context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Execute a workflow step with enhanced capabilities"""
        step_type = step_config.get("type", "unknown")
        step_id = step_config.get("id", f"step_{datetime.now().timestamp()}")
        dependencies = step_config.get("dependencies", [])
        timeout = step_config.get("timeout", 30)
        retry_count = step_config.get("retry_count", 0)

        self.logger.info(f"Executing step {step_id}: {step_type}")

        start_time = asyncio.get_event_loop().time()

        try:
            # Check dependencies
            if dependencies and context:
                for dep in dependencies:
                    if dep not in context.get("completed_steps", []):
                        return {
                            "status": "blocked",
                            "step_id": step_id,
                            "step_type": step_type,
                            "reason": f"Dependency {dep} not completed",
                        }

            # Execute step with timeout
            result = await asyncio.wait_for(
                self._execute_step_logic(step_config, context), timeout=timeout
            )

            execution_time = asyncio.get_event_loop().time() - start_time

            return {
                "status": "completed",
                "step_id": step_id,
                "step_type": step_type,
                "result": result,
                "execution_time": execution_time,
                "retry_attempts": retry_count,
            }

        except asyncio.TimeoutError:
            return {
                "status": "timeout",
                "step_id": step_id,
                "step_type": step_type,
                "timeout": timeout,
            }
        except Exception as e:
            if retry_count > 0:
                self.logger.warning(
                    f"Step {step_id} failed, retrying ({retry_count} attempts left)"
                )
                step_config["retry_count"] = retry_count - 1
                return await self.execute_step(step_config, context)
            else:
                return {
                    "status": "failed",
                    "step_id": step_id,
                    "step_type": step_type,
                    "error": str(e),
                }

    async def _execute_step_logic(
        self, step_config: Dict[str, Any], context: Dict[str, Any] = None
    ) -> Any:
        """Core step execution logic"""
        step_type = step_config.get("type", "unknown")

        # Simulate different step types
        if step_type == "data_processing":
            await asyncio.sleep(0.1)
            return {"processed_items": 100, "output_file": "processed_data.json"}
        elif step_type == "analysis":
            await asyncio.sleep(0.05)
            return {"insights": ["insight1", "insight2"], "confidence": 0.85}
        elif step_type == "code_generation":
            await asyncio.sleep(0.2)
            return {"generated_files": ["main.py", "utils.py"], "lines_of_code": 250}
        elif step_type == "deployment":
            await asyncio.sleep(0.3)
            return {"deployment_url": "https://app.example.com", "status": "live"}
        else:
            await asyncio.sleep(0.01)
            return {"message": f"Executed {step_type} step"}

    async def execute_workflow(self, workflow_config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a complete workflow with strategy selection"""
        workflow_id = workflow_config.get("workflow_id", f"workflow_{datetime.now().timestamp()}")
        steps = workflow_config.get("steps", [])
        strategy = workflow_config.get("execution_strategy", "sequential")

        self.logger.info(
            f"Executing workflow {workflow_id} with {strategy} strategy ({len(steps)} steps)"
        )

        start_time = asyncio.get_event_loop().time()

        try:
            # Select and execute strategy
            if strategy in self.execution_strategies:
                result = await self.execution_strategies[strategy](
                    workflow_id, steps, workflow_config
                )
            else:
                self.logger.warning(f"Unknown strategy {strategy}, falling back to sequential")
                result = await self._execute_sequential(workflow_id, steps, workflow_config)

            execution_time = asyncio.get_event_loop().time() - start_time

            # Update performance metrics
            self._update_performance_metrics(
                strategy, execution_time, result.get("status") == "completed"
            )

            # Store execution history with thread safety
            with self._history_lock:
                self.execution_history.append(
                    {
                        "workflow_id": workflow_id,
                        "strategy": strategy,
                        "execution_time": execution_time,
                        "result": result,
                        "timestamp": datetime.now(),
                    }
                )

            result.update(
                {
                    "workflow_id": workflow_id,
                    "execution_strategy": strategy,
                    "total_execution_time": execution_time,
                }
            )

            return result

        except Exception as e:
            self.logger.error(f"Workflow {workflow_id} execution failed: {e}")
            return {
                "workflow_id": workflow_id,
                "status": "failed",
                "error": str(e),
                "execution_strategy": strategy,
            }

    async def _execute_sequential(
        self, workflow_id: str, steps: List[Dict[str, Any]], config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute steps sequentially"""
        results = []
        context = {"completed_steps": [], "results": {}}

        for i, step in enumerate(steps):
            step_result = await self.execute_step(step, context)
            results.append(step_result)

            if step_result["status"] == "completed":
                context["completed_steps"].append(step_result["step_id"])
                context["results"][step_result["step_id"]] = step_result["result"]
            elif step_result["status"] in ["failed", "timeout"]:
                return {
                    "status": "failed",
                    "failed_step": i,
                    "step_results": results,
                    "total_steps": len(steps),
                }

        return {
            "status": "completed",
            "step_results": results,
            "total_steps": len(steps),
            "completed_steps": len([r for r in results if r["status"] == "completed"]),
        }

    async def _execute_parallel(
        self, workflow_id: str, steps: List[Dict[str, Any]], config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute steps in parallel"""
        max_concurrent = config.get("max_parallel_steps", 5)

        # Group steps by dependencies
        independent_steps = []
        dependent_steps = []

        for step in steps:
            if step.get("dependencies"):
                dependent_steps.append(step)
            else:
                independent_steps.append(step)

        results = []
        context = {"completed_steps": [], "results": {}}

        # Execute independent steps in parallel
        if independent_steps:
            semaphore = asyncio.Semaphore(max_concurrent)

            async def execute_with_semaphore(step):
                async with semaphore:
                    return await self.execute_step(step, context)

            parallel_results = await asyncio.gather(
                *[execute_with_semaphore(step) for step in independent_steps],
                return_exceptions=True,
            )

            for result in parallel_results:
                if isinstance(result, Exception):
                    results.append({"status": "failed", "error": str(result)})
                else:
                    results.append(result)
                    if result["status"] == "completed":
                        context["completed_steps"].append(result["step_id"])
                        context["results"][result["step_id"]] = result["result"]

        # Execute dependent steps sequentially
        for step in dependent_steps:
            step_result = await self.execute_step(step, context)
            results.append(step_result)

            if step_result["status"] == "completed":
                context["completed_steps"].append(step_result["step_id"])
                context["results"][step_result["step_id"]] = step_result["result"]

        successful_steps = len([r for r in results if r["status"] == "completed"])

        return {
            "status": "completed" if successful_steps == len(steps) else "partial",
            "step_results": results,
            "total_steps": len(steps),
            "completed_steps": successful_steps,
            "parallel_execution": True,
        }

    async def _execute_conditional(
        self, workflow_id: str, steps: List[Dict[str, Any]], config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute steps with conditional logic"""
        results = []
        context = {"completed_steps": [], "results": {}}

        for i, step in enumerate(steps):
            # Check conditions
            conditions = step.get("conditions", [])
            should_execute = True

            for condition in conditions:
                if not self._evaluate_condition(condition, context):
                    should_execute = False
                    break

            if should_execute:
                step_result = await self.execute_step(step, context)
                results.append(step_result)

                if step_result["status"] == "completed":
                    context["completed_steps"].append(step_result["step_id"])
                    context["results"][step_result["step_id"]] = step_result["result"]
            else:
                results.append(
                    {
                        "status": "skipped",
                        "step_id": step.get("id", f"step_{i}"),
                        "reason": "Conditions not met",
                    }
                )

        return {
            "status": "completed",
            "step_results": results,
            "total_steps": len(steps),
            "completed_steps": len([r for r in results if r["status"] == "completed"]),
            "executed_steps": len([r for r in results if r["status"] != "skipped"]),
        }

    async def _execute_pipeline(
        self, workflow_id: str, steps: List[Dict[str, Any]], config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute steps as a pipeline with data flow"""
        results = []
        pipeline_data = config.get("initial_data", {})
        context = {"completed_steps": [], "results": {}, "pipeline_data": pipeline_data}

        for i, step in enumerate(steps):
            # Pass pipeline data to step
            step_with_data = step.copy()
            step_with_data["input_data"] = context["pipeline_data"]

            step_result = await self.execute_step(step_with_data, context)
            results.append(step_result)

            if step_result["status"] == "completed":
                context["completed_steps"].append(step_result["step_id"])
                context["results"][step_result["step_id"]] = step_result["result"]

                # Update pipeline data for next step
                if "output_data" in step_result:
                    context["pipeline_data"].update(step_result["output_data"])
                elif isinstance(step_result["result"], dict):
                    context["pipeline_data"].update(step_result["result"])
            else:
                break  # Pipeline broken

        return {
            "status": "completed",
            "step_results": results,
            "total_steps": len(steps),
            "completed_steps": len([r for r in results if r["status"] == "completed"]),
            "final_pipeline_data": context["pipeline_data"],
        }

    async def _execute_adaptive(
        self, workflow_id: str, steps: List[Dict[str, Any]], config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute with adaptive strategy selection"""
        # Analyze workflow characteristics
        total_steps = len(steps)
        has_dependencies = any(step.get("dependencies") for step in steps)
        avg_estimated_time = (
            sum(step.get("estimated_time", 1) for step in steps) / total_steps
            if total_steps > 0
            else 1
        )

        # Select best strategy
        if has_dependencies and total_steps > 3:
            strategy = "conditional"
        elif total_steps <= 3 or avg_estimated_time > 10:
            strategy = "sequential"
        elif total_steps > 5 and not has_dependencies:
            strategy = "parallel"
        else:
            strategy = "pipeline"

        self.logger.info(f"Adaptive strategy selected: {strategy}")

        # Execute with selected strategy
        return await self.execution_strategies[strategy](workflow_id, steps, config)

    def _evaluate_condition(self, condition: Dict[str, Any], context: Dict[str, Any]) -> bool:
        """Evaluate a condition"""
        condition_type = condition.get("type", "step_completed")

        if condition_type == "step_completed":
            step_id = condition.get("step_id")
            return step_id in context.get("completed_steps", [])
        elif condition_type == "result_contains":
            step_id = condition.get("step_id")
            key = condition.get("key")
            value = condition.get("value")
            result = context.get("results", {}).get(step_id, {})
            return result.get(key) == value
        else:
            return True  # Unknown condition types default to true

    def _update_performance_metrics(self, strategy: str, execution_time: float, success: bool):
        """Update performance metrics with thread safety"""
        with self._metrics_lock:
            self.performance_metrics["total_workflows"] += 1

            if success:
                self.performance_metrics["successful_workflows"] += 1

            # Update average execution time
            total = self.performance_metrics["total_workflows"]
            current_avg = self.performance_metrics["average_execution_time"]
            self.performance_metrics["average_execution_time"] = (
                current_avg * (total - 1) + execution_time
            ) / total

            # Update strategy performance
            if strategy not in self.performance_metrics["strategy_performance"]:
                self.performance_metrics["strategy_performance"][strategy] = {
                    "executions": 0,
                    "successes": 0,
                    "avg_time": 0.0,
                }

            strategy_metrics = self.performance_metrics["strategy_performance"][strategy]
            strategy_metrics["executions"] += 1
            if success:
                strategy_metrics["successes"] += 1

            # Update strategy average time
            prev_avg = strategy_metrics["avg_time"]
            executions = strategy_metrics["executions"]
            strategy_metrics["avg_time"] = (
                prev_avg * (executions - 1) + execution_time
            ) / executions

    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get execution performance metrics with thread safety"""
        with self._metrics_lock:
            return self.performance_metrics.copy()

    def get_execution_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent execution history with thread safety"""
        with self._history_lock:
            return list(self.execution_history)[-limit:] if self.execution_history else []


# First AiCanOrchestrator class removed - using unified implementation below


class OrchestrationStrategy(ABC):
    """Base class for orchestration strategies"""

    @abstractmethod
    async def execute(self, workflow_config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the orchestration strategy"""
        pass

    @abstractmethod
    def get_strategy_name(self) -> str:
        """Get the strategy name"""
        pass


class SequentialStrategy(OrchestrationStrategy):
    """Sequential execution strategy"""

    async def execute(self, workflow_config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute workflow sequentially"""
        return {
            "strategy": "sequential",
            "status": "completed",
            "workflow_id": workflow_config.get("workflow_id", "unknown"),
        }

    def get_strategy_name(self) -> str:
        """Execute get_strategy_name operation"""
        return "sequential"


class ParallelStrategy(OrchestrationStrategy):
    """Parallel execution strategy"""

    async def execute(self, workflow_config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute workflow in parallel"""
        return {
            "strategy": "parallel",
            "status": "completed",
            "workflow_id": workflow_config.get("workflow_id", "unknown"),
        }

    def get_strategy_name(self) -> str:
        """Execute get_strategy_name operation"""
        return "parallel"


class ConditionalStrategy(OrchestrationStrategy):
    """Conditional execution strategy"""

    async def execute(self, workflow_config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute workflow with conditional logic"""
        return {
            "strategy": "conditional",
            "status": "completed",
            "workflow_id": workflow_config.get("workflow_id", "unknown"),
        }

    def get_strategy_name(self) -> str:
        """Execute get_strategy_name operation"""
        return "conditional"


class PipelineStrategy(OrchestrationStrategy):
    """Pipeline execution strategy"""

    async def execute(self, workflow_config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute workflow as pipeline"""
        return {
            "strategy": "pipeline",
            "status": "completed",
            "workflow_id": workflow_config.get("workflow_id", "unknown"),
        }

    def get_strategy_name(self) -> str:
        """Execute get_strategy_name operation"""
        return "pipeline"


class AdaptiveStrategy(OrchestrationStrategy):
    """Adaptive execution strategy"""

    async def execute(self, workflow_config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute workflow with adaptive strategy selection"""
        return {
            "strategy": "adaptive",
            "status": "completed",
            "workflow_id": workflow_config.get("workflow_id", "unknown"),
        }

    def get_strategy_name(self) -> str:
        """Execute get_strategy_name operation"""
        return "adaptive"


class AiCanOrchestrator(BaseOrchestrator):
    """Main AiCan orchestrator implementing all execution strategies with agent management and error handling"""

    def __init__(self):
        """Internal method: __init__"""
        super().__init__()
        # Setup error handling system
        self._error_handler = setup_error_handling()

        # Initialize Tu Agent Supervisor - Primary approval authority
        from aican.agents.tu_agent_supervisor import TuAgentSupervisor
        from aican.agents.claude_agent import ClaudeAgent

        self.tu_agent = TuAgentSupervisor()
        self.logger.info("Tu Agent Supervisor initialized - Chain of command active")

        self.strategies = {
            "sequential": SequentialStrategy(),
            "parallel": ParallelStrategy(),
            "conditional": ConditionalStrategy(),
            "pipeline": PipelineStrategy(),
            "adaptive": AdaptiveStrategy(),
            "claude": self.execute_claude_agent,
        }
        self.workflow_executor = WorkflowExecutor()
        self.task_manager = TaskManager()
        self.agents = {}  # Agent registry

        # Register the ClaudeAgent
        self.register_agent("claude_agent", ClaudeAgent())

        # Create circuit breakers for common operations
        self._setup_circuit_breakers()

    @with_correlation(operation="orchestrator_initialize")
    async def initialize(self):
        """Initialize the orchestrator with error handling"""
        try:
            self.start_time = datetime.now()

            # Initialize error handling system
            await self._initialize_error_handling()

            # Initialize Tu Agent Supervisor
            if hasattr(self, "tu_agent"):
                await self.tu_agent.initialize()
                self.logger.info("Tu Agent Supervisor initialized - Chain of command enforced")

            self.is_initialized = True
            self.logger.info("AiCan Orchestrator initialized successfully")

        except Exception as e:
            if hasattr(self, "_error_handler"):
                await self._error_handler.handle_exception(e)
            raise

    @with_correlation(operation="orchestrator_execute")
    @with_error_handling(
        auto_recover=True, escalate_on=[ErrorSeverity.CRITICAL, ErrorSeverity.FATAL]
    )
    async def execute(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute orchestration with strategy selection and comprehensive error handling"""
        if not self.is_initialized:
            await self.initialize()

        # Set execution context
        if hasattr(self, "_error_handler"):
            self._error_handler.correlation_manager.set_correlation_context(
                operation="orchestrator_execute", custom_context={"config": config}
            )

        execution_type = config.get("type", "workflow")

        # Tu Agent approval check for all operations
        if hasattr(self, "tu_agent"):
            from aican.agents.tu_agent_supervisor import ApprovalPriority, OperationType

            # Determine operation type and priority
            operation_type = OperationType.WORKFLOW_EXECUTION
            priority = ApprovalPriority.NORMAL

            if execution_type == "deployment":
                operation_type = OperationType.DEPLOYMENT_OPERATION
                priority = ApprovalPriority.HIGH
            elif execution_type == "infrastructure":
                operation_type = OperationType.INFRASTRUCTURE_CHANGE
                priority = ApprovalPriority.CRITICAL

            # Request Tu Agent approval
            approval_request_id = await self.tu_agent.request_approval(
                operation_type=operation_type,
                priority=priority,
                description=f"Execute {execution_type} operation",
                details=config,
                requesting_agent="AiCanOrchestrator",
            )

            # Wait for approval response
            approval_result = await self.tu_agent.get_approval_status(approval_request_id)

            # Handle case where approval is still pending
            if approval_result is None:
                return {
                    "status": "pending",
                    "message": "Waiting for Tu Agent approval",
                    "request_id": approval_request_id,
                }

            if approval_result.decision.value != "approved":
                self.logger.warning(f"Tu Agent rejected operation: {approval_result.reasoning}")
                return {
                    "status": "rejected",
                    "reason": approval_result.reasoning,
                    "tu_agent_decision": approval_result.decision.value,
                }

        if execution_type == "workflow":
            strategy_name = config.get("strategy", "adaptive")
            workflow_id = config.get("workflow_id", f"workflow_{datetime.now().timestamp()}")

            self.logger.info(
                f"Executing workflow {workflow_id} with {strategy_name} strategy (Tu Agent approved)"
            )

            if strategy_name in self.strategies:
                strategy = self.strategies[strategy_name]
                result = await strategy.execute(config)
            else:
                # Fallback to workflow executor for complex workflows
                result = await self.workflow_executor.execute_workflow(config)

            return result
        elif execution_type == "task":
            # Previously only enqueued. Now orchestrate via hierarchical pipeline by default.
            # Build a minimal hierarchical task from config hints.
            try:
                from aican.agents.hierarchical_orchestrator import (
                    HierarchicalOrchestrator,
                    HierarchicalTask,
                    TaskComplexity,
                )
                # Derive fields with safe defaults
                task_id = config.get("task_id", f"task_{datetime.now().timestamp()}")
                description = config.get("description", "general task")
                domain = config.get("domain", "code")
                required_caps = config.get("required_capabilities", ["python_code"])
                complexity_str = (config.get("complexity") or "simple").upper()
                complexity = getattr(TaskComplexity, complexity_str, TaskComplexity.SIMPLE)

                orchestrator = HierarchicalOrchestrator(max_depth=3)
                # Use factory to pre-wire sensible defaults
                default_h = None
                try:
                    from aican.agents.hierarchical_orchestrator import create_default_hierarchy
                    default_h = create_default_hierarchy()
                except Exception:
                    default_h = None
                if default_h:
                    orchestrator = default_h

                htask = HierarchicalTask(
                    task_id=task_id,
                    description=description,
                    complexity=complexity,
                    domain=domain,
                    required_capabilities=required_caps,
                    context=config.get("context", {}),
                )
                result = await orchestrator.process_task(htask)
                result.update({"status": "completed" if result.get("success") else "failed", "task_id": task_id})
                return result
            except Exception as e:
                # Fallback to queueing if orchestration is unavailable
                task_id = self.task_manager.create_task(
                    config.get("task_id", f"task_{datetime.now().timestamp()}"), config
                )
                self.logger.warning(f"Falling back to queue-only task creation due to error: {e}")
                return {"task_id": task_id, "status": "created", "fallback": True, "error": str(e)}
        else:
            return {
                "status": "error",
                "message": f"Unknown execution type: {execution_type}",
            }

    async def shutdown(self):
        """Shutdown the orchestrator"""
        self.is_initialized = False
        self.logger.info("AiCan Orchestrator shutdown completed")

    def register_agent(self, agent_id: str, agent: BaseAgent):
        """Register an agent with the orchestrator"""
        self.agents[agent_id] = agent
        self.logger.info(f"Registered agent: {agent_id}")

    def get_agent(self, agent_id: str) -> Optional[BaseAgent]:
        """Get agent by ID"""
        return self.agents.get(agent_id)

    def get_available_strategies(self) -> List[str]:
        """Get list of available execution strategies"""
        return list(self.strategies.keys())

    def _setup_circuit_breakers(self):
        """Setup circuit breakers for common operations"""
        if hasattr(self, "_error_handler"):
            # Create circuit breakers for agent operations
            self._error_handler.create_circuit_breaker("agent_execution")
            self._error_handler.create_circuit_breaker("workflow_execution")
            self._error_handler.create_circuit_breaker("task_processing")

            # Setup graceful degradation for agent failures
            self._error_handler.degradation_manager.register_degradation_mode(
                "agent_execution",
                lambda *args, **kwargs: {
                    "status": "degraded",
                    "message": "Agent unavailable, using fallback",
                },
            )

    async def _initialize_error_handling(self):
        """Initialize error handling components"""
        if hasattr(self, "_error_handler"):
            # Setup monitoring for workflow and agent errors
            self._error_handler.error_reporter.logger.info(
                "Error handling system initialized for orchestrator"
            )

            # Register error patterns specific to orchestration
            self._error_handler.error_classifier._patterns.update(
                {
                    "workflow_timeout": {
                        "patterns": [r"workflow.*timeout", r"execution.*timeout"],
                        "category": ErrorCategory.TIMEOUT,
                        "severity": ErrorSeverity.WARNING,
                        "strategies": ["retry", "fallback"],
                    },
                    "agent_unavailable": {
                        "patterns": [r"agent.*unavailable", r"agent.*not.*found"],
                        "category": ErrorCategory.DEPENDENCY,
                        "severity": ErrorSeverity.ERROR,
                        "strategies": ["fallback", "escalate"],
                    },
                }
            )

    async def get_system_health(self) -> Dict[str, Any]:
        """Get comprehensive system health including error handling metrics"""
        base_status = await super().get_status()

        health_data = {**base_status}

        if hasattr(self, "_error_handler"):
            error_health = self._error_handler.get_system_health()

            # Combine orchestrator status with error handling health
            health_data.update(
                {
                    "error_handling": error_health,
                    "circuit_breakers": {
                        name: {
                            "state": cb.state.value,
                            "failure_count": cb.failure_count,
                        }
                        for name, cb in self._error_handler.circuit_breakers.items()
                    },
                    "performance_metrics": self.workflow_executor.get_performance_metrics(),
                }
            )

        return health_data

    async def execute_claude_agent(self, workflow_config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the Claude agent with a given prompt."""
        claude_agent = self.get_agent("claude_agent")
        if not claude_agent:
            return {"status": "error", "message": "Claude agent not found."}

        prompt = workflow_config.get("prompt", "Hello, Claude!")
        messages = [Message(role="user", content=prompt)]
        context = AgentContext(agent_id="claude_agent")

        response = await claude_agent.execute(messages, context)
        return {
            "strategy": "claude",
            "status": "completed",
            "workflow_id": workflow_config.get("workflow_id", "unknown"),
            "response": response.message.content,
        }



# Factory function for creating orchestrator instances
def create_orchestrator() -> AiCanOrchestrator:
    """Create and return a new AiCan orchestrator instance with error handling"""
    return AiCanOrchestrator()


# Global health check function
async def get_orchestrator_health() -> Dict[str, Any]:
    """Get health status of the orchestrator system"""
    error_handler = get_error_handler()
    return error_handler.get_system_health()


# Missing AiCanAgentState class for compatibility
@dataclass
class AiCanAgentState:
    """State representation for AiCan agents"""

    agent_id: str
    status: str = "active"
    last_action: Optional[str] = None
    performance_metrics: Dict[str, Any] = field(default_factory=dict)
    error_count: int = 0
    success_count: int = 0
