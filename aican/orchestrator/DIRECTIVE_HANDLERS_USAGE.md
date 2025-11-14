# DIRECTIVE Handlers Usage Guide

## Overview

The DIRECTIVE handlers system provides pluggable execution of DIRECTIVE messages based on `execution_hint` routing. This enables automated task execution across different execution contexts (shell, GitHub CLI, Python functions) with built-in idempotency, timeout management, and status tracking.

## Quick Start

```python
import asyncio
from aican.orchestrator.directive_handlers import get_router

# Get the singleton router instance
router = get_router()

# Define a DIRECTIVE message
directive = {
    "schema": "v3",
    "kind": "DIRECTIVE",
    "from": "CG",
    "to": ["CC"],
    "priority": "high",
    "correlation_id": "task-001",
    "idempotency_key": "unique-key-001",
    "summary": "Execute test command",
    "details": {
        "execution_hint": "local-shell",
        "command": "ls -la",
        "timeout": 10,
        "sandbox": True
    }
}

# Route and execute
result = await router.route(directive)
print(f"Status: {result.status}")
print(f"Output: {result.output}")
```

## Execution Hints

### 1. local-shell

Execute shell commands locally with sandboxing.

**Allowed Commands (Sandbox Mode):**
- File operations: `ls`, `cat`, `pwd`, `echo`
- Version control: `git`
- Package managers: `npm`
- Interpreters: `python`, `python3`
- Testing: `pytest`
- Containers: `docker`, `kubectl`
- Network: `curl`, `wget`
- System: `date`, `whoami`

**Example:**
```python
directive = {
    "kind": "DIRECTIVE",
    "from": "CG",
    "to": ["CC"],
    "priority": "high",
    "correlation_id": "shell-task-001",
    "idempotency_key": "shell-idemp-001",
    "summary": "Run tests",
    "details": {
        "execution_hint": "local-shell",
        "command": "pytest tests/ -v",
        "timeout": 60,
        "sandbox": True  # Enable command whitelist
    }
}

result = await router.route(directive)
```

**Security Notes:**
- Sandbox mode (default: `True`) restricts commands to whitelist
- Set `sandbox: False` to bypass (use with caution)
- Dangerous commands blocked: `rm -rf`, `dd`, `mkfs`, etc.

### 2. gh

Execute GitHub CLI commands.

**Validation:**
- Commands must start with `gh `
- Inherits timeout and error handling

**Example:**
```python
directive = {
    "kind": "DIRECTIVE",
    "from": "CG",
    "to": ["CC"],
    "priority": "high",
    "correlation_id": "gh-task-001",
    "idempotency_key": "gh-idemp-001",
    "summary": "Create issue comment",
    "details": {
        "execution_hint": "gh",
        "command": "gh issue comment 123 --body 'Task completed'",
        "timeout": 30
    }
}

result = await router.route(directive)
```

### 3. python-func

Execute registered Python functions (sync or async).

**Registration:**
```python
# Register a function
def calculate_metrics(dataset: str, threshold: float) -> dict:
    # Your logic here
    return {"accuracy": 0.95, "precision": 0.92}

router.register_python_function("calculate_metrics", calculate_metrics)
```

**Execution:**
```python
directive = {
    "kind": "DIRECTIVE",
    "from": "CG",
    "to": ["CC"],
    "priority": "high",
    "correlation_id": "py-task-001",
    "idempotency_key": "py-idemp-001",
    "summary": "Calculate metrics",
    "details": {
        "execution_hint": "python-func",
        "function_name": "calculate_metrics",
        "function_args": {
            "dataset": "production",
            "threshold": 0.85
        },
        "timeout": 120
    }
}

result = await router.route(directive)
metrics = json.loads(result.output)  # {"accuracy": 0.95, "precision": 0.92}
```

**Async Functions:**
```python
# Async functions are automatically detected
async def fetch_data(api_url: str) -> dict:
    async with aiohttp.ClientSession() as session:
        async with session.get(api_url) as response:
            return await response.json()

router.register_python_function("fetch_data", fetch_data)
```

## Idempotency

The system prevents duplicate execution using `idempotency_key`:

```python
# First execution
result1 = await router.route(directive)
print(result1.status)  # "success"

# Second execution with same idempotency_key
result2 = await router.route(directive)
print(result2.status)  # "success" (cached, not re-executed)

# Result is identical
assert result1.output == result2.output
```

**Idempotency Registry:**
- In-memory by default (suitable for single-process)
- Production: Replace with Redis-backed registry for distributed systems

**Clearing Cache (Testing):**
```python
from aican.orchestrator.directive_handlers import IdempotencyRegistry

registry = IdempotencyRegistry()
registry.clear()  # Clear all cached results
```

## Status & Reply Emission

The system automatically emits messages to the bus:

### STATUS Messages

Posted at key execution points:
1. **start**: When execution begins
2. **success**: When execution completes successfully
3. **failure**: When execution fails
4. **timeout**: When execution exceeds timeout

**Format:**
```json
{
  "from": "CC",
  "to": "CG",
  "priority": "high",
  "type": "STATUS",
  "correlation_id": "task-001",
  "payload": {
    "status": "SUCCESS",
    "message": "Directive executed successfully",
    "idempotency_key": "unique-key-001",
    "directive_summary": "Execute test command"
  }
}
```

### REPLY Messages

Posted with full execution results:

**Format:**
```json
{
  "from": "CC",
  "to": "CG",
  "priority": "high",
  "type": "COORDINATION",
  "correlation_id": "task-001",
  "payload": {
    "kind": "REPLY",
    "idempotency_key": "unique-key-001",
    "result": {
      "status": "success",
      "output": "Command output here",
      "error": null,
      "exit_code": 0,
      "duration_ms": 124.5,
      "metadata": {}
    }
  }
}
```

## Timeout Management

All execution types support configurable timeouts:

```python
directive = {
    "details": {
        "execution_hint": "local-shell",
        "command": "long_running_task.sh",
        "timeout": 300  # 5 minutes
    }
}

result = await router.route(directive)
if result.status == "timeout":
    print(f"Task exceeded {directive['details']['timeout']}s timeout")
```

**Timeout Behavior:**
- Process/function is forcefully terminated
- Status set to `"timeout"`
- Error message includes timeout duration
- Proper cleanup (SIGKILL for processes)

## Error Handling

### Command Failures

```python
result = await router.route(directive)

if result.status == "failure":
    print(f"Command failed with exit code {result.exit_code}")
    print(f"Error: {result.error}")
```

### Invalid DIRECTIVEs

```python
invalid_directive = {
    "kind": "DIRECTIVE"
    # Missing required fields
}

result = await router.route(invalid_directive)
assert result.status == "failure"
assert "Invalid DIRECTIVE format" in result.error
```

### Unknown Execution Hint

```python
directive["details"]["execution_hint"] = "unknown-hint"

result = await router.route(directive)
assert result.status == "failure"
assert "Unknown execution_hint" in result.error
```

## Production Considerations

### 1. Idempotency Registry

Replace in-memory registry with Redis for distributed systems:

```python
import redis
from aican.orchestrator.directive_handlers import IdempotencyRegistry

class RedisIdempotencyRegistry(IdempotencyRegistry):
    def __init__(self, redis_client: redis.Redis):
        super().__init__()
        self.redis = redis_client

    def is_completed(self, key: str) -> bool:
        return self.redis.exists(f"idemp:{key}")

    def get_result(self, key: str):
        data = self.redis.get(f"idemp:{key}")
        return json.loads(data) if data else None

    def mark_completed(self, key: str, result):
        self.redis.setex(
            f"idemp:{key}",
            86400,  # 24 hour TTL
            json.dumps(result)
        )

# Use custom registry
router = DirectiveRouter(idempotency_registry=RedisIdempotencyRegistry(redis_client))
```

### 2. Sandbox Customization

Extend allowed commands for your use case:

```python
from aican.orchestrator.directive_handlers import LocalShellHandler

# Add custom commands to whitelist
LocalShellHandler.ALLOWED_COMMANDS.update({
    "terraform",
    "ansible-playbook",
    "gcloud"
})
```

### 3. Monitoring

Log execution metrics:

```python
logger.info(
    "directive_executed",
    correlation_id=directive["correlation_id"],
    execution_hint=directive["details"]["execution_hint"],
    status=result.status,
    duration_ms=result.duration_ms
)
```

## Testing

Run the comprehensive test suite:

```bash
pytest tests/unit/test_directive_handlers.py -v
```

**Test Coverage:**
- DirectiveMessage parsing
- IdempotencyRegistry operations
- LocalShellHandler (success, failure, timeout, sandbox)
- GitHubHandler (command validation)
- PythonFuncHandler (sync, async, errors, timeout)
- DirectiveHandler (STATUS/REPLY emission, idempotency)
- DirectiveRouter (routing logic, error handling)
- Integration tests (complete workflow)

## Examples

See `/tmp/test_directive_execution.py` for real-world usage examples demonstrating:
- Local shell execution
- Idempotency verification
- Python function execution with calculations
