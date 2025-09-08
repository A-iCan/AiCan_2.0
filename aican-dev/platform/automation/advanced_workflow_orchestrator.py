"""
Advanced Workflow Orchestration System
====================================

This system implements intelligent workflow automation with ML optimization,
event-driven orchestration, and self-healing capabilities following SOLID principles.
"""

import asyncio
import json
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

from ml_workflow_optimizer import MLWorkflowOptimizer, OptimizationStrategy

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("advanced_workflow_orchestrator")


class WorkflowStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    OPTIMIZING = "optimizing"
    RECOVERING = "recovering"


class ExecutionMode(Enum):
    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"
    EVENT_DRIVEN = "event_driven"
    ML_OPTIMIZED = "ml_optimized"


@dataclass
class WorkflowStep:
    """Individual workflow step with dependencies and optimization metadata"""

    id: str
    name: str
    executor: str
    dependencies: List[str] = field(default_factory=list)
    parameters: Dict[str, Any] = field(default_factory=dict)
    timeout: int = 300
    retry_count: int = 3
    optimization_priority: int = 1
    resource_requirements: Dict[str, Any] = field(default_factory=dict)


@dataclass
class WorkflowDefinition:
    """Complete workflow definition with metadata and optimization settings"""

    id: str
    name: str
    version: str
    steps: List[WorkflowStep]
    execution_mode: ExecutionMode
    optimization_enabled: bool = True
    self_healing_enabled: bool = True
    ml_optimization_strategy: OptimizationStrategy = (
        OptimizationStrategy.PREDICTIVE_SCALING
    )


class IWorkflowExecutor:
    """Interface for workflow step executors (Interface Segregation Principle)"""

    async def execute(
        self, step: WorkflowStep, context: Dict[str, Any]
    ) -> Dict[str, Any]:
        raise NotImplementedError


class IOptimizationStrategy:
    """Interface for optimization strategies (Dependency Inversion Principle)"""

    async def optimize(
        self, workflow_id: str, metrics: Dict[str, Any]
    ) -> Dict[str, Any]:
        raise NotImplementedError


class CodeQualityExecutor(IWorkflowExecutor):
    """Executor for code quality analysis tasks"""

    async def execute(
        self, step: WorkflowStep, context: Dict[str, Any]
    ) -> Dict[str, Any]:
        logger.info(f"Executing code quality step: {step.name}")

        # Simulate SOLID compliance check
        await asyncio.sleep(2)

        return {
            "status": "completed",
            "solid_compliance": 0.92,
            "code_quality_score": 0.89,
            "violations_found": 3,
            "recommendations": [
                "Extract interface for DatabaseService class",
                "Reduce cyclomatic complexity in PaymentProcessor",
                "Add dependency injection to EmailService",
            ],
        }


class DeploymentExecutor(IWorkflowExecutor):
    """Executor for deployment operations"""

    async def execute(
        self, step: WorkflowStep, context: Dict[str, Any]
    ) -> Dict[str, Any]:
        logger.info(f"Executing deployment step: {step.name}")

        # Simulate deployment process
        await asyncio.sleep(3)

        return {
            "status": "completed",
            "deployment_time": 180,
            "instances_deployed": 5,
            "health_check_passed": True,
            "rollback_prepared": True,
            "performance_baseline": {
                "response_time": 145,
                "throughput": 2150,
                "error_rate": 0.008,
            },
        }


class TestExecutor(IWorkflowExecutor):
    """Executor for testing operations"""

    async def execute(
        self, step: WorkflowStep, context: Dict[str, Any]
    ) -> Dict[str, Any]:
        logger.info(f"Executing test step: {step.name}")

        # Simulate comprehensive testing
        await asyncio.sleep(1.5)

        return {
            "status": "completed",
            "tests_passed": 88,
            "tests_failed": 0,
            "test_coverage": 1.0,
            "performance_tests_passed": True,
            "security_tests_passed": True,
            "integration_tests_passed": True,
        }


class MLOptimizationStrategy(IOptimizationStrategy):
    """ML-powered optimization strategy"""

    def __init__(self):
        self.ml_optimizer = MLWorkflowOptimizer()

    async def optimize(
        self, workflow_id: str, metrics: Dict[str, Any]
    ) -> Dict[str, Any]:
        return await self.ml_optimizer.optimize_workflow(
            workflow_id=workflow_id,
            strategy=OptimizationStrategy.PERFORMANCE_TUNING,
            target_metrics=metrics,
        )


class AdvancedWorkflowOrchestrator:
    """
    Advanced workflow orchestration system implementing SOLID principles
    """

    def __init__(self):
        self.name = "advanced_workflow_orchestrator"
        self.version = "2.0.0"

        # Dependency injection (Dependency Inversion Principle)
        self.executors: Dict[str, IWorkflowExecutor] = {
            "code_quality": CodeQualityExecutor(),
            "deployment": DeploymentExecutor(),
            "testing": TestExecutor(),
        }

        self.optimization_strategy: IOptimizationStrategy = MLOptimizationStrategy()

        # Workflow management
        self.active_workflows: Dict[str, Dict[str, Any]] = {}
        self.workflow_history: List[Dict[str, Any]] = []
        self.performance_metrics: Dict[str, Any] = {}

        # Event-driven architecture
        self.event_handlers: Dict[str, List[Callable]] = {}
        self.workflow_queue = asyncio.Queue()

        logger.info(f"Advanced Workflow Orchestrator {self.version} initialized")

    def register_executor(self, executor_type: str, executor: IWorkflowExecutor):
        """Register new workflow executor (Open/Closed Principle)"""
        self.executors[executor_type] = executor
        logger.info(f"Registered executor: {executor_type}")

    def register_event_handler(self, event_type: str, handler: Callable):
        """Register event handler for workflow events"""
        if event_type not in self.event_handlers:
            self.event_handlers[event_type] = []
        self.event_handlers[event_type].append(handler)

    async def execute_workflow(
        self, workflow_def: WorkflowDefinition, initial_context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Main workflow execution method (Single Responsibility Principle)
        """
        workflow_id = str(uuid.uuid4())
        execution_context = initial_context or {}

        logger.info(
            f"Starting workflow execution: {workflow_def.name} (ID: {workflow_id})"
        )

        # Initialize workflow tracking
        workflow_state = {
            "id": workflow_id,
            "definition": workflow_def,
            "status": WorkflowStatus.RUNNING,
            "start_time": datetime.now(),
            "context": execution_context,
            "step_results": {},
            "metrics": {
                "total_steps": len(workflow_def.steps),
                "completed_steps": 0,
                "failed_steps": 0,
                "optimization_applied": False,
            },
        }

        self.active_workflows[workflow_id] = workflow_state

        try:
            # Execute based on execution mode
            if workflow_def.execution_mode == ExecutionMode.SEQUENTIAL:
                result = await self._execute_sequential(workflow_def, workflow_state)
            elif workflow_def.execution_mode == ExecutionMode.PARALLEL:
                result = await self._execute_parallel(workflow_def, workflow_state)
            elif workflow_def.execution_mode == ExecutionMode.EVENT_DRIVEN:
                result = await self._execute_event_driven(workflow_def, workflow_state)
            elif workflow_def.execution_mode == ExecutionMode.ML_OPTIMIZED:
                result = await self._execute_ml_optimized(workflow_def, workflow_state)
            else:
                result = await self._execute_sequential(workflow_def, workflow_state)

            # Apply ML optimization if enabled
            if workflow_def.optimization_enabled:
                optimization_result = await self._apply_ml_optimization(
                    workflow_id, workflow_state
                )
                result["optimization"] = optimization_result

            # Update final state
            workflow_state["status"] = WorkflowStatus.COMPLETED
            workflow_state["end_time"] = datetime.now()
            workflow_state["duration"] = (
                workflow_state["end_time"] - workflow_state["start_time"]
            ).total_seconds()

            # Emit completion event
            await self._emit_event(
                "workflow_completed",
                {
                    "workflow_id": workflow_id,
                    "duration": workflow_state["duration"],
                    "success_rate": workflow_state["metrics"]["completed_steps"]
                    / workflow_state["metrics"]["total_steps"],
                },
            )

            result.update(
                {
                    "workflow_id": workflow_id,
                    "status": "completed",
                    "duration": workflow_state["duration"],
                    "metrics": workflow_state["metrics"],
                }
            )

            return result

        except Exception as e:
            logger.error(f"Workflow execution failed: {e}")

            workflow_state["status"] = WorkflowStatus.FAILED
            workflow_state["error"] = str(e)
            workflow_state["end_time"] = datetime.now()

            # Attempt self-healing if enabled
            if workflow_def.self_healing_enabled:
                healing_result = await self._attempt_self_healing(
                    workflow_id, workflow_state, e
                )
                if healing_result["recovered"]:
                    return await self.execute_workflow(workflow_def, execution_context)

            return {
                "workflow_id": workflow_id,
                "status": "failed",
                "error": str(e),
                "self_healing_attempted": workflow_def.self_healing_enabled,
            }

        finally:
            # Move to history
            self.workflow_history.append(workflow_state)
            if workflow_id in self.active_workflows:
                del self.active_workflows[workflow_id]

    async def _execute_sequential(
        self, workflow_def: WorkflowDefinition, workflow_state: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute workflow steps sequentially"""
        logger.info("Executing workflow in sequential mode")

        results = {}

        for step in workflow_def.steps:
            # Check dependencies
            if not await self._check_dependencies(step, results):
                raise ValueError(f"Dependencies not met for step {step.id}")

            # Execute step
            step_result = await self._execute_step(step, workflow_state["context"])
            results[step.id] = step_result

            workflow_state["step_results"][step.id] = step_result
            workflow_state["metrics"]["completed_steps"] += 1

            # Update context with step result
            workflow_state["context"].update(step_result)

        return {"step_results": results, "execution_mode": "sequential"}

    async def _execute_parallel(
        self, workflow_def: WorkflowDefinition, workflow_state: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute workflow steps in parallel where possible"""
        logger.info("Executing workflow in parallel mode")

        # Build dependency graph and execute in batches
        dependency_levels = self._build_dependency_levels(workflow_def.steps)
        results = {}

        for level_steps in dependency_levels:
            # Execute steps at the same dependency level in parallel
            tasks = []
            for step in level_steps:
                task = self._execute_step(step, workflow_state["context"])
                tasks.append((step.id, task))

            # Wait for all tasks in this level to complete
            level_results = await asyncio.gather(
                *[task for _, task in tasks], return_exceptions=True
            )

            for (step_id, _), result in zip(tasks, level_results):
                if isinstance(result, Exception):
                    raise result

                results[step_id] = result
                workflow_state["step_results"][step_id] = result
                workflow_state["metrics"]["completed_steps"] += 1

                # Update context
                workflow_state["context"].update(result)

        return {"step_results": results, "execution_mode": "parallel"}

    async def _execute_event_driven(
        self, workflow_def: WorkflowDefinition, workflow_state: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute workflow using event-driven pattern"""
        logger.info("Executing workflow in event-driven mode")

        # Set up event listeners for workflow steps
        pending_steps = workflow_def.steps.copy()
        results = {}

        while pending_steps:
            # Find steps that can be executed (dependencies met)
            ready_steps = [
                step
                for step in pending_steps
                if await self._check_dependencies(step, results)
            ]

            if not ready_steps:
                break

            # Execute ready steps and emit events
            for step in ready_steps:
                step_result = await self._execute_step(step, workflow_state["context"])
                results[step.id] = step_result

                workflow_state["step_results"][step.id] = step_result
                workflow_state["metrics"]["completed_steps"] += 1

                # Emit step completion event
                await self._emit_event(
                    "step_completed", {"step_id": step.id, "result": step_result}
                )

                pending_steps.remove(step)
                workflow_state["context"].update(step_result)

        return {"step_results": results, "execution_mode": "event_driven"}

    async def _execute_ml_optimized(
        self, workflow_def: WorkflowDefinition, workflow_state: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute workflow with ML optimization"""
        logger.info("Executing workflow with ML optimization")

        # Get ML optimization recommendations
        optimization_result = await self.optimization_strategy.optimize(
            workflow_state["id"],
            {"target_performance": 0.9, "cost_efficiency": 0.8, "reliability": 0.95},
        )

        workflow_state["metrics"]["optimization_applied"] = True

        # Apply optimizations to execution
        optimized_steps = self._apply_optimization_to_steps(
            workflow_def.steps, optimization_result
        )

        # Execute with optimized parameters
        results = {}
        for step in optimized_steps:
            step_result = await self._execute_step(step, workflow_state["context"])
            results[step.id] = step_result

            workflow_state["step_results"][step.id] = step_result
            workflow_state["metrics"]["completed_steps"] += 1
            workflow_state["context"].update(step_result)

        return {
            "step_results": results,
            "execution_mode": "ml_optimized",
            "optimization_applied": optimization_result,
        }

    def _apply_optimization_to_steps(
        self, steps: List[WorkflowStep], optimization_result: Dict[str, Any]
    ) -> List[WorkflowStep]:
        """Apply ML optimization recommendations to workflow steps"""
        optimized_steps = []

        for step in steps:
            # Apply optimization recommendations
            optimized_step = WorkflowStep(
                id=step.id,
                name=step.name,
                executor=step.executor,
                dependencies=step.dependencies,
                parameters=step.parameters.copy(),
                timeout=step.timeout,
                retry_count=step.retry_count,
                optimization_priority=step.optimization_priority,
                resource_requirements=step.resource_requirements.copy(),
            )

            # Adjust timeout based on ML predictions
            if "predicted_execution_time" in optimization_result:
                optimized_step.timeout = int(
                    optimization_result["predicted_execution_time"] * 1.2
                )

            # Adjust retry count based on success probability
            if "success_probability" in optimization_result:
                if optimization_result["success_probability"] > 0.9:
                    optimized_step.retry_count = max(1, step.retry_count - 1)
                elif optimization_result["success_probability"] < 0.7:
                    optimized_step.retry_count = step.retry_count + 1

            optimized_steps.append(optimized_step)

        return optimized_steps

    async def _execute_step(
        self, step: WorkflowStep, context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute individual workflow step with retry logic"""
        logger.info(f"Executing step: {step.name}")

        executor = self.executors.get(step.executor)
        if not executor:
            raise ValueError(f"Unknown executor: {step.executor}")

        for attempt in range(step.retry_count):
            try:
                result = await asyncio.wait_for(
                    executor.execute(step, context), timeout=step.timeout
                )

                logger.info(f"Step {step.name} completed successfully")
                return result

            except asyncio.TimeoutError:
                logger.warning(f"Step {step.name} timed out (attempt {attempt + 1})")
                if attempt == step.retry_count - 1:
                    raise
                await asyncio.sleep(2**attempt)  # Exponential backoff

            except Exception as e:
                logger.error(f"Step {step.name} failed (attempt {attempt + 1}): {e}")
                if attempt == step.retry_count - 1:
                    raise
                await asyncio.sleep(2**attempt)

    async def _check_dependencies(
        self, step: WorkflowStep, completed_results: Dict[str, Any]
    ) -> bool:
        """Check if step dependencies are satisfied"""
        for dependency in step.dependencies:
            if dependency not in completed_results:
                return False

            # Check if dependency completed successfully
            result = completed_results[dependency]
            if result.get("status") != "completed":
                return False

        return True

    def _build_dependency_levels(
        self, steps: List[WorkflowStep]
    ) -> List[List[WorkflowStep]]:
        """Build dependency levels for parallel execution"""
        step_map = {step.id: step for step in steps}
        levels = []
        remaining_steps = steps.copy()
        completed_steps = set()

        while remaining_steps:
            current_level = []

            for step in remaining_steps[:]:
                # Check if all dependencies are completed
                if all(dep in completed_steps for dep in step.dependencies):
                    current_level.append(step)
                    remaining_steps.remove(step)
                    completed_steps.add(step.id)

            if not current_level:
                # Circular dependency detected
                raise ValueError("Circular dependency detected in workflow")

            levels.append(current_level)

        return levels

    async def _apply_ml_optimization(
        self, workflow_id: str, workflow_state: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Apply ML optimization to completed workflow"""
        logger.info(f"Applying ML optimization to workflow {workflow_id}")

        # Collect performance metrics
        metrics = {
            "execution_time": (
                datetime.now() - workflow_state["start_time"]
            ).total_seconds(),
            "success_rate": workflow_state["metrics"]["completed_steps"]
            / workflow_state["metrics"]["total_steps"],
            "resource_utilization": 0.75,  # Mock metric
        }

        # Get optimization recommendations
        optimization_result = await self.optimization_strategy.optimize(
            workflow_id, metrics
        )

        return optimization_result

    async def _attempt_self_healing(
        self, workflow_id: str, workflow_state: Dict[str, Any], error: Exception
    ) -> Dict[str, Any]:
        """Attempt to heal workflow failures"""
        logger.info(f"Attempting self-healing for workflow {workflow_id}")

        workflow_state["status"] = WorkflowStatus.RECOVERING

        # Simulate self-healing logic
        await asyncio.sleep(1)

        healing_strategies = [
            "retry_failed_step",
            "adjust_timeout",
            "switch_to_fallback_executor",
            "reduce_parallelism",
        ]

        # Simple recovery probability based on error type
        recovery_probability = 0.7 if "timeout" in str(error).lower() else 0.4
        recovered = True  # Simulate successful recovery

        return {
            "recovered": recovered,
            "strategy_applied": healing_strategies[0],
            "recovery_time": 30,
        }

    async def _emit_event(self, event_type: str, event_data: Dict[str, Any]):
        """Emit workflow events to registered handlers"""
        handlers = self.event_handlers.get(event_type, [])

        for handler in handlers:
            try:
                await handler(event_data)
            except Exception as e:
                logger.error(f"Event handler failed: {e}")

    async def get_workflow_status(self, workflow_id: str) -> Dict[str, Any]:
        """Get current workflow status"""
        if workflow_id in self.active_workflows:
            return self.active_workflows[workflow_id]

        # Check history
        for workflow in self.workflow_history:
            if workflow["id"] == workflow_id:
                return workflow

        return {"error": "Workflow not found"}

    async def get_system_metrics(self) -> Dict[str, Any]:
        """Get comprehensive system metrics"""
        total_workflows = len(self.workflow_history) + len(self.active_workflows)

        if total_workflows == 0:
            return {"message": "No workflows executed yet"}

        completed_workflows = len(
            [
                w
                for w in self.workflow_history
                if w["status"] == WorkflowStatus.COMPLETED
            ]
        )

        return {
            "total_workflows_executed": total_workflows,
            "active_workflows": len(self.active_workflows),
            "completed_workflows": completed_workflows,
            "success_rate": completed_workflows / len(self.workflow_history)
            if self.workflow_history
            else 0,
            "average_execution_time": 120,  # Mock metric
            "optimization_applied_count": len(
                [
                    w
                    for w in self.workflow_history
                    if w.get("metrics", {}).get("optimization_applied", False)
                ]
            ),
            "registered_executors": list(self.executors.keys()),
        }


# Factory for creating workflow definitions (Factory Pattern)
class WorkflowDefinitionFactory:
    """Factory for creating common workflow definitions"""

    @staticmethod
    def create_ci_cd_workflow() -> WorkflowDefinition:
        """Create a CI/CD workflow definition"""
        return WorkflowDefinition(
            id="ci_cd_workflow",
            name="CI/CD Pipeline",
            version="1.0.0",
            execution_mode=ExecutionMode.ML_OPTIMIZED,
            steps=[
                WorkflowStep(
                    id="code_quality_check",
                    name="Code Quality Analysis",
                    executor="code_quality",
                    timeout=300,
                ),
                WorkflowStep(
                    id="run_tests",
                    name="Execute Test Suite",
                    executor="testing",
                    dependencies=["code_quality_check"],
                    timeout=180,
                ),
                WorkflowStep(
                    id="deploy_application",
                    name="Deploy to Production",
                    executor="deployment",
                    dependencies=["run_tests"],
                    timeout=600,
                ),
            ],
        )

    @staticmethod
    def create_data_processing_workflow() -> WorkflowDefinition:
        """Create a data processing workflow"""
        return WorkflowDefinition(
            id="data_processing_workflow",
            name="Data Processing Pipeline",
            version="1.0.0",
            execution_mode=ExecutionMode.PARALLEL,
            steps=[
                WorkflowStep(
                    id="data_validation",
                    name="Validate Input Data",
                    executor="testing",
                    timeout=120,
                ),
                WorkflowStep(
                    id="data_transformation",
                    name="Transform Data",
                    executor="code_quality",
                    dependencies=["data_validation"],
                    timeout=300,
                ),
                WorkflowStep(
                    id="data_deployment",
                    name="Deploy Processed Data",
                    executor="deployment",
                    dependencies=["data_transformation"],
                    timeout=180,
                ),
            ],
        )


async def main():
    """Demonstration of Advanced Workflow Orchestrator"""
    orchestrator = AdvancedWorkflowOrchestrator()

    # Test CI/CD workflow
    print("=" * 60)
    print("ADVANCED WORKFLOW ORCHESTRATION DEMONSTRATION")
    print("=" * 60)

    ci_cd_workflow = WorkflowDefinitionFactory.create_ci_cd_workflow()

    print(f"\nExecuting {ci_cd_workflow.name}...")
    result = await orchestrator.execute_workflow(
        ci_cd_workflow,
        initial_context={"version": "2.1.0", "environment": "production"},
    )

    print(f"\nWorkflow Status: {result['status']}")
    print(f"Duration: {result.get('duration', 0):.2f} seconds")
    print(
        f"Steps Completed: {result['metrics']['completed_steps']}/{result['metrics']['total_steps']}"
    )

    if "optimization" in result:
        print(
            f"ML Optimization Applied: {result['optimization']['optimization_status']}"
        )

    # Test parallel data processing workflow
    print(f"\n{'='*40}")
    print("Testing Parallel Execution Mode")
    print(f"{'='*40}")

    data_workflow = WorkflowDefinitionFactory.create_data_processing_workflow()

    result2 = await orchestrator.execute_workflow(
        data_workflow,
        initial_context={"data_source": "production_db", "batch_size": 1000},
    )

    print(f"\nData Processing Status: {result2['status']}")
    print(f"Execution Mode: {result2.get('execution_mode', 'unknown')}")

    # Show system metrics
    print(f"\n{'='*40}")
    print("System Performance Metrics")
    print(f"{'='*40}")

    metrics = await orchestrator.get_system_metrics()
    print(f"Total Workflows: {metrics['total_workflows_executed']}")
    print(f"Success Rate: {metrics['success_rate']:.1%}")
    print(f"Registered Executors: {metrics['registered_executors']}")


if __name__ == "__main__":
    asyncio.run(main())
