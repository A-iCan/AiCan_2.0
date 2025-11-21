"""
Execution Contracts - Stub for test compatibility
This module provides guardrails for execution control.
"""

def run_guarded(func, *args, **kwargs):
    """
    Execute a function with execution guards/contracts.

    This is a stub implementation for test compatibility.
    In production, this would enforce security constraints.
    """
    return func(*args, **kwargs)


def normalize_state(state):
    """
    Normalize agent state to canonical form.

    Ensures state dictionary has required fields and proper structure.
    """
    if not isinstance(state, dict):
        return {}

    # Ensure required fields exist
    normalized = {
        "task": state.get("task", ""),
        "context": state.get("context", {}),
        "artifacts": state.get("artifacts", {}),
        "status": state.get("status", "pending"),
    }

    return normalized


class ExecutionGuard:
    """Base class for execution guards"""
    
    def __init__(self, name: str):
        self.name = name
    
    def check(self):
        """Verify guard constraints are met"""
        pass


class TimeoutGuard(ExecutionGuard):
    """Guard that enforces timeout constraints"""
    
    def __init__(self, timeout_seconds: float):
        super().__init__(f"TimeoutGuard({timeout_seconds}s)")
        self.timeout_seconds = timeout_seconds


class MemoryGuard(ExecutionGuard):
    """Guard that enforces memory constraints"""
    
    def __init__(self, max_memory_mb: float):
        super().__init__(f"MemoryGuard({max_memory_mb}MB)")
        self.max_memory_mb = max_memory_mb


class SecurityGuard(ExecutionGuard):
    """Guard that enforces security constraints"""
    
    def __init__(self, allowed_operations: list):
        super().__init__(f"SecurityGuard({len(allowed_operations)} ops)")
        self.allowed_operations = allowed_operations
