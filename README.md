# AiCan 2.0 – Production Agent Workflows

This repository provides production-ready orchestration and agent building blocks:

- **Workflows** with retries, timeouts, cancellation, idempotency, and checkpoints
- **Agent and Tool contracts** with schema validation and error handling
- **Provider abstraction** with deterministic record/replay and budget enforcement
- **Centralized configuration** and secrets management
- **Observability** with structured logging, OpenTelemetry hooks, and Prometheus metrics
- **CI/CD** with quality gates (lint/format/type/security/tests/coverage)
- **Developer ergonomics** (pre-commit, Makefile, bootstrap script)

## Quick Start

1. **Bootstrap the environment:**
   ```bash
   ./scripts/bootstrap.sh --test
   ```

2. **Set up your environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your API keys and configuration
   ```

3. **Run the demos:**
   ```bash
   make demo-contracts   # Demo agent/tool contracts
   make demo-workflow    # Demo workflow engine
   ```

4. **Run tests:**
   ```bash
   make test            # Run all tests
   make test-contracts  # Test agent/tool contracts
   make test-engine     # Test workflow reliability
   make test-providers  # Test provider record/replay
   ```

## Core Components

### Agent Contracts (`aican/agents/base.py`)

Base classes for creating reliable, testable agents:

```python
from aican.agents.base import BaseAgent, Message, AgentContext

class MyAgent(BaseAgent):
    async def process(self, messages: List[Message], context: AgentContext):
        # Your agent logic here
        return AgentResponse(
            message=Message(role="assistant", content="Response"),
            tool_invocations=[]
        )
    
    @property 
    def required_tools(self) -> List[str]:
        return ["my_tool"]
```

### Tool Contracts (`aican/tools/base.py`)

Schema-validated tools with error handling:

```python
from aican.tools.base import BaseTool, ToolSchema, ToolResult

class MyTool(BaseTool):
    @property
    def schema(self) -> ToolSchema:
        return ToolSchema(
            name="my_tool",
            description="Does something useful",
            parameters={"type": "object", "properties": {...}}
        )
    
    async def execute(self, **kwargs) -> ToolResult:
        # Your tool logic here
        return ToolResult(success=True, result="Done")
```

### Workflow Engine (`aican/workflows/engine.py`)

Reliable workflows with retries, timeouts, and checkpoints:

```python
from aican.workflows.engine import WorkflowEngine, StepConfig, RetryConfig

engine = WorkflowEngine()

async def my_step():
    # Your step logic
    return "completed"

steps = [
    (my_step, StepConfig(
        timeout=60.0,
        retry_config=RetryConfig(max_attempts=3),
        checkpoint_key="my_step"
    ))
]

results = await engine.execute_workflow("my-workflow", steps)
```

### Provider Abstraction (`aican/providers/base.py`)

LLM providers with record/replay and budget controls:

```python
from aican.providers.base import RecordReplayClient, BudgetLimits

client = RecordReplayClient(
    client=your_llm_client,
    mode="record",  # or "replay" or "live"
    recording_dir="llm_recordings"
)

# Set budget limits
client.set_budget_limits(BudgetLimits(
    max_tokens_per_hour=10000,
    max_cost_per_hour=10.0
))

response = await client.chat_completion(request)
```

## Configuration

Centralized settings with environment variable support:

```python
from aican.config.settings import settings

# All settings are available via the global settings object
api_key = settings.openai_api_key
debug_mode = settings.debug
```

Configure via environment variables (see `.env.example`) or programmatically.

## Observability

### Structured Logging

```python
from aican.observability.logging import setup_logging, log_workflow_step

logger = setup_logging(log_level="INFO", log_format="json")

with log_workflow_step("my-workflow", "step-1"):
    logger.info("Executing step", user_id=123)
```

### Prometheus Metrics

```python
from aican.observability.metrics import metrics, start_metrics_server

# Start metrics server
start_metrics_server(port=9090)

# Record metrics
metrics.record_agent_request("my-agent", "success")
metrics.record_token_usage("input", "gpt-4", "my-agent", 100)
```

## Development

### Available Commands

```bash
make help               # Show all available commands
make bootstrap          # Bootstrap development environment  
make install            # Install dependencies
make lint               # Run linting checks
make format             # Format code
make typecheck          # Run type checking
make test               # Run all tests
make test-cov           # Run tests with coverage
make security           # Run security scans
make precommit          # Run pre-commit hooks
make clean              # Clean build artifacts
```

### Testing

The system includes comprehensive tests for all core contracts and reliability features:

- **Contract tests** (`aican/tests/test_contracts.py`) - Validate agent/tool contracts
- **Engine reliability tests** (`aican/tests/test_engine_reliability.py`) - Test retries, timeouts, checkpoints
- **Provider tests** (`aican/tests/test_provider_replay.py`) - Test record/replay and budgets

### Pre-commit Hooks

Quality gates are enforced via pre-commit hooks:

- **Ruff** - Fast Python linting and formatting
- **MyPy** - Static type checking  
- **Bandit** - Security scanning
- **Tests** - Run relevant tests on changed files

## Architecture

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for detailed system architecture and patterns.

## License

MIT License - see [LICENSE](LICENSE) file for details.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development guidelines.