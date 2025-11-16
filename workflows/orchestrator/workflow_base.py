"""
Simple Synchronous Workflow Engine for Master Orchestrator

Implements industry best practices from:
- Google Vertex AI: Sequential pipeline steps with checkpointing
- AWS SageMaker: Champion-Challenger workflow patterns
- Salesforce Agentforce: Task delegation and orchestration
- Microsoft AutoGen: Multi-agent coordination patterns

Design Principles:
- Sequential execution with fail-fast on guardrail violations
- Comprehensive observability and audit trails
- Idempotent step execution
- Scientific rigor in measurement and validation
"""
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional
from enum import Enum
from datetime import datetime


class StepStatus(str, Enum):
    """Step execution status."""
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"


@dataclass
class StepResult:
    """Result from a workflow step execution."""
    status: StepStatus
    data: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    execution_time_ms: float = 0.0
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())


@dataclass
class WorkflowContext:
    """Context passed through workflow execution."""
    execution_id: str
    config: Dict[str, Any] = field(default_factory=dict)
    step_results: Dict[str, StepResult] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


class Step:
    """
    Workflow step with execution logic.

    Implements Google Vertex AI's pipeline step pattern with:
    - Unique identifier for tracking
    - Callable execution function
    - Result caching for observability
    """

    def __init__(self, name: str, func: Callable[[WorkflowContext], str]):
        """
        Initialize workflow step.

        Args:
            name: Unique step identifier
            func: Function to execute (receives context, returns status string)
        """
        self.name = name
        self.func = func

    def execute(self, context: WorkflowContext) -> StepResult:
        """
        Execute step with error handling and metrics.

        Args:
            context: Workflow execution context

        Returns:
            StepResult with status and execution metadata
        """
        print(f"\n{'='*80}")
        print(f"[STEP] {self.name}")
        print(f"{'='*80}")

        start_time = time.time()

        try:
            # Execute step function
            status_str = self.func(context)

            # Map string status to enum
            if status_str == "SUCCESS":
                status = StepStatus.SUCCESS
            elif status_str == "FAILED":
                status = StepStatus.FAILED
            elif status_str == "SKIPPED":
                status = StepStatus.SKIPPED
            else:
                status = StepStatus.FAILED
                raise ValueError(f"Invalid status returned: {status_str}")

            execution_time_ms = (time.time() - start_time) * 1000

            result = StepResult(
                status=status,
                execution_time_ms=execution_time_ms,
                data={"step_name": self.name}
            )

            print(f"[STEP] {self.name} completed: {status.value} ({execution_time_ms:.2f}ms)")

            return result

        except Exception as e:
            execution_time_ms = (time.time() - start_time) * 1000
            error_msg = f"{type(e).__name__}: {str(e)}"

            print(f"[STEP] {self.name} FAILED: {error_msg}")

            return StepResult(
                status=StepStatus.FAILED,
                error=error_msg,
                execution_time_ms=execution_time_ms,
                data={"step_name": self.name}
            )


class Workflow:
    """
    Sequential workflow orchestrator.

    Implements best practices from:
    - Salesforce Agentforce: Atlas Reasoning Engine for task delegation
    - AWS SageMaker: MLOps pipeline orchestration
    - Google Vertex AI: Managed workflow execution with observability

    Key Features:
    - Sequential step execution (fail-fast on guardrail violations)
    - Comprehensive audit trail and metrics
    - Context propagation across steps
    - Scientific rigor in measurement
    """

    def __init__(self, name: str, description: str):
        """
        Initialize workflow.

        Args:
            name: Unique workflow identifier
            description: Human-readable workflow description
        """
        self.name = name
        self.description = description
        self.steps: List[Step] = []

    def add_step(self, step: Step) -> None:
        """
        Add step to workflow execution sequence.

        Args:
            step: Step to add
        """
        self.steps.append(step)

    def execute(self, context: WorkflowContext) -> str:
        """
        Execute workflow steps sequentially.

        Implements fail-fast pattern: if any step fails, workflow halts immediately.
        This is critical for guardrails (H61 cost check must fail fast).

        Args:
            context: Workflow execution context

        Returns:
            Final workflow status ("SUCCESS" or "FAILED")
        """
        print(f"\n{'#'*80}")
        print(f"# WORKFLOW: {self.name}")
        print(f"# {self.description}")
        print(f"# Execution ID: {context.execution_id}")
        print(f"{'#'*80}\n")

        workflow_start = time.time()

        for step in self.steps:
            result = step.execute(context)
            context.step_results[step.name] = result

            # Fail-fast on step failure (critical for guardrails)
            if result.status == StepStatus.FAILED:
                print(f"\n[WORKFLOW] {self.name} FAILED at step: {step.name}")
                print(f"[WORKFLOW] Execution halted. Total time: {(time.time() - workflow_start):.2f}s")
                return "FAILED"

        # All steps succeeded
        total_time = time.time() - workflow_start
        print(f"\n{'#'*80}")
        print(f"# WORKFLOW: {self.name} COMPLETED SUCCESSFULLY")
        print(f"# Total execution time: {total_time:.2f}s")
        print(f"# Steps executed: {len(self.steps)}")
        print(f"{'#'*80}\n")

        return "SUCCESS"
