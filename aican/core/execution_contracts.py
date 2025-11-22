"""Execution Contracts - Define contracts and specifications for agent execution.

This module defines the execution contracts and specifications that agents
must follow when executing tasks, including input/output specifications,
error handling, and validation rules.
"""

from typing import Any, Callable, Dict, List, Optional, Awaitable
from dataclasses import dataclass
from enum import Enum
import asyncio


class ExecutionStatus(Enum):
    """Status of an execution contract."""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"


@dataclass
class InputSpecification:
    """Specification for input parameters."""
    parameter_name: str
    parameter_type: str
    required: bool = True
    description: str = ""
    default_value: Any = None


@dataclass
class OutputSpecification:
    """Specification for output values."""
    output_name: str
    output_type: str
    description: str = ""


class ExecutionContract:
    """Defines a contract for agent execution.

    An execution contract specifies the inputs, outputs, constraints, and
    validation rules for executing a task.
    """

    def __init__(
        self,
        contract_id: str,
        task_name: str,
        inputs: List[InputSpecification],
        outputs: List[OutputSpecification],
        timeout_seconds: int = 300
    ):
        """Initialize ExecutionContract.

        Args:
            contract_id: Unique contract identifier
            task_name: Name of the task
            inputs: List of input specifications
            outputs: List of output specifications
            timeout_seconds: Maximum execution time
        """
        self.contract_id = contract_id
        self.task_name = task_name
        self.inputs = inputs
        self.outputs = outputs
        self.timeout_seconds = timeout_seconds
        self.status = ExecutionStatus.PENDING
        self.validators: List[Callable] = []

    def add_validator(self, validator: Callable) -> None:
        """Add a validation function.

        Args:
            validator: Callable that validates execution results
        """
        self.validators.append(validator)

    def validate_inputs(self, input_data: Dict[str, Any]) -> bool:
        """Validate input data against contract specifications.

        Args:
            input_data: Input data to validate

        Returns:
            True if validation passes, False otherwise
        """
        for input_spec in self.inputs:
            if input_spec.required and input_spec.parameter_name not in input_data:
                return False

            if input_spec.parameter_name in input_data:
                value = input_data[input_spec.parameter_name]
                if not isinstance(value, eval(input_spec.parameter_type)):
                    return False

        return True

    def validate_outputs(self, output_data: Dict[str, Any]) -> bool:
        """Validate output data against contract specifications.

        Args:
            output_data: Output data to validate

        Returns:
            True if validation passes, False otherwise
        """
        for output_spec in self.outputs:
            if output_spec.output_name not in output_data:
                return False

            value = output_data[output_spec.output_name]
            if not isinstance(value, eval(output_spec.output_type)):
                return False

        return True

    def execute_validators(self, context: Dict[str, Any]) -> bool:
        """Execute all registered validators.

        Args:
            context: Execution context containing inputs and outputs

        Returns:
            True if all validators pass, False otherwise
        """
        for validator in self.validators:
            if not validator(context):
                return False
        return True

    def mark_running(self) -> None:
        """Mark contract as running."""
        self.status = ExecutionStatus.RUNNING

    def mark_success(self) -> None:
        """Mark contract execution as successful."""
        self.status = ExecutionStatus.SUCCESS

    def mark_failed(self) -> None:
        """Mark contract execution as failed."""
        self.status = ExecutionStatus.FAILED

    def mark_timeout(self) -> None:
        """Mark contract execution as timeout."""
        self.status = ExecutionStatus.TIMEOUT

    def to_dict(self) -> Dict[str, Any]:
        """Convert contract to dictionary.

        Returns:
            Dictionary representation of contract
        """
        return {
            "contract_id": self.contract_id,
            "task_name": self.task_name,
            "status": self.status.value,
            "timeout_seconds": self.timeout_seconds,
            "inputs": [
                {
                    "name": inp.parameter_name,
                    "type": inp.parameter_type,
                    "required": inp.required,
                    "description": inp.description
                }
                for inp in self.inputs
            ],
            "outputs": [
                {
                    "name": out.output_name,
                    "type": out.output_type,
                    "description": out.description
                }
                for out in self.outputs
            ]
        }


def normalize_state(state: Any) -> Any:
    """Normalize agent state into deterministic, JSON-serializable form.

    Converts nested structures (dicts, lists, etc.) into pure Python types,
    sorts dict keys for determinism, and ensures consistency.

    Args:
        state: Any agent state structure

    Returns:
        Normalized, deterministic representation
    """
    from collections.abc import Mapping, Sequence

    # Primitives: leave as-is
    if state is None or isinstance(state, (bool, int, float, str)):
        return state

    # Mappings: sort keys for determinism
    if isinstance(state, Mapping):
        return {
            str(k): normalize_state(v)
            for k, v in sorted(state.items(), key=lambda kv: str(kv[0]))
        }

    # Sequences (but not strings): normalize elements
    if isinstance(state, Sequence) and not isinstance(state, (str, bytes, bytearray)):
        return [normalize_state(v) for v in state]

    # Fallback: string representation
    return str(state)


async def run_guarded(
    func: Callable[..., Awaitable[Any]],
    contract: ExecutionContract,
    *args: Any,
    **kwargs: Any
) -> Dict[str, Any]:
    """Run a function with execution contract guards.

    Executes a function while enforcing the execution contract,
    including validation, timeout, and error handling.

    Args:
        func: Async function to execute
        contract: Execution contract to enforce
        *args: Positional arguments for function
        **kwargs: Keyword arguments for function

    Returns:
        Dictionary with execution result and status
    """
    contract.mark_running()

    # Validate inputs
    if not contract.validate_inputs(kwargs):
        contract.mark_failed()
        return {
            "status": "failed",
            "error": "Input validation failed",
            "contract_id": contract.contract_id
        }

    try:
        # Execute with timeout
        result = await asyncio.wait_for(
            func(*args, **kwargs),
            timeout=contract.timeout_seconds
        )

        # Validate outputs
        if isinstance(result, dict) and contract.validate_outputs(result):
            contract.mark_success()
            return {
                "status": "success",
                "result": result,
                "contract_id": contract.contract_id
            }
        else:
            contract.mark_failed()
            return {
                "status": "failed",
                "error": "Output validation failed",
                "contract_id": contract.contract_id
            }

    except asyncio.TimeoutError:
        contract.mark_timeout()
        return {
            "status": "timeout",
            "error": f"Execution exceeded {contract.timeout_seconds}s timeout",
            "contract_id": contract.contract_id
        }
    except Exception as e:
        contract.mark_failed()
        return {
            "status": "failed",
            "error": str(e),
            "contract_id": contract.contract_id
        }
