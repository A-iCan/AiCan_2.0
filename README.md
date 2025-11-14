# AiCan – Production Agent Workflows

A production-ready multi-agent orchestration system with enterprise-grade infrastructure:
- Workflows with retries, timeouts, cancellation, idempotency, and checkpoints
- Agent and Tool contracts with schema validation  
- Provider abstraction with deterministic record/replay and budget enforcement

[![Notion JS Starter](https://github.com/teano-uTTu-9788/AiCan_2.0/actions/workflows/notion-js-starter.yml/badge.svg)](https://github.com/teano-uTTu-9788/AiCan_2.0/actions/workflows/notion-js-starter.yml)

## Quick Start

1. **Install dependencies:**
   ```bash
   make install
   ```

2. **Configure environment:**
   ```bash
   cp .env.sample .env
   # Edit .env with your required values (see Environment Configuration below)
   ```

3. **Validate environment configuration:**
   ```bash
   python3 -m aican.core.env_validator
   ```

4. **Set up GitHub App (for automation workflows):**
   - See [GitHub App Installation Guide](./docs/GITHUB_APP_INSTALLATION.md)
   - Required for workflows like `post-adversarial-request.yml`

5. **Run tests:**
   ```bash
   make test
   ```

6. **Start development server:**
   ```bash
   make start-dev
   ```

## Environment Configuration

AiCan uses strict environment variable validation with fail-fast behavior. All required variables must be set before the application starts.

### Required Environment Variables

| Variable | Description | Example | Validation |
|----------|-------------|---------|------------|
| `BUS_FILE` | Path to message bus JSONL file for inter-agent communication | `DevAge/bus/message_bus.jsonl` | Must end with `.jsonl` |
| `TEAM_BUS_ISSUE` | GitHub issue number for team coordination | `216` | Must be numeric |
| `TEAM_BUS_REPO` | GitHub repository for team bus | `A-iCan/AiCan_2.0` | Format: `owner/repo` |

### Optional Environment Variables (with defaults)

| Variable | Description | Default | Valid Values |
|----------|-------------|---------|--------------|
| `APP_ENV` | Application environment | `dev` | `dev`, `staging`, `production` |
| `LOG_LEVEL` | Logging level | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` |
| `OPENAI_API_KEY` | OpenAI API key for LLM operations | - | API key starting with `sk-` |
| `WORKFLOW_MAX_RETRIES` | Maximum workflow retries | `3` | Positive integer |
| `AGENT_MAX_CONCURRENT` | Maximum concurrent agents | `10` | Positive integer |

### Configuration Files

- **`.env.sample`** - Template with all available variables and documentation
- **`.env`** - Your local configuration (git-ignored)
- **`config/.env.example`** - Legacy example (deprecated, use `.env.sample`)

### Local Development

```bash
# 1. Copy sample configuration
cp .env.sample .env

# 2. Edit and set required variables
vim .env

# 3. Load environment variables
export $(cat .env | grep -v '^#' | xargs)

# 4. Validate configuration
python3 -m aican.core.env_validator
```

### Production Deployment

In production, environment variables are injected by the deployment system (GitHub Actions, Kubernetes, etc.). The application will fail-fast with helpful error messages if required variables are missing.

```bash
# Production environment variables (injected)
export BUS_FILE=/var/lib/aican/bus/message_bus.jsonl
export TEAM_BUS_ISSUE=216
export TEAM_BUS_REPO=A-iCan/AiCan_2.0
export APP_ENV=production
export LOG_LEVEL=INFO
```

## Code Quality & Review

All pull requests are automatically reviewed by **TAA (Triple Assessment Agents)** per SOP v22:
- **TAA1co (Code Agent):** Automated code quality checks, security scanning
- Quality threshold: ≥ 0.70 required to merge
- **Scientific Notebook Integration (Planned):** TAA agents will autonomously analyze all agent activities
- See [TAA Code Review Documentation](./docs/TAA_CODE_REVIEW.md) for details

## Production Features

### Agent System
- **Production Contracts**: BaseAgent with observability and error handling
- **Structured Communication**: Standardized Message/Response formats
- **Health Monitoring**: Built-in health checks and capability discovery

### Workflow Engine
- **Reliable Execution**: Retries, timeouts, checkpoints for resilience
- **Graceful Recovery**: Resume workflows from any checkpoint
- **Signal Handling**: Graceful shutdown on SIGTERM/SIGINT

### Provider System
- **Record/Replay**: Deterministic testing with request cassettes
- **Budget Enforcement**: Hard limits prevent runaway costs
- **Cost Transparency**: Per-request cost tracking and reporting

### Observability
- **Structured Logging**: JSON logs with correlation IDs
- **Prometheus Metrics**: Token usage, costs, latencies, error rates
- **Health Checks**: Component status monitoring

## Usage

### Creating an Agent
```python
from aican.agents.base import BaseAgent, AgentContext, Message, AgentResponse

class MyAgent(BaseAgent):
    def __init__(self):
        super().__init__(agent_id="my_agent", name="My Agent")
    
    def validate_input(self, messages, context):
        return len(messages) > 0
    
    async def execute(self, messages, context):
        return AgentResponse(
            message=Message(content="Response"),
            completed=True,
        )
```

### Creating a Workflow
```python
from workflows.engine import WorkflowEngine, StepConfig, WorkflowContext

engine = WorkflowEngine()
context = WorkflowContext(workflow_id="my_workflow")

steps = [
    StepConfig(name="process", func=process_data),
    StepConfig(name="notify", func=send_notification),
]

result = await engine.execute_workflow(steps, context)
```

## Legacy System Integration

The existing AiCan system remains fully functional:

```python
from aican.orchestrator.core import AiCanOrchestrator
from aican.state.models import AiCanAgentState, create_initial_state
from aican.agents.registry import create_agent, AGENT_REGISTRY

__all__ = [
    "AiCanOrchestrator", 
    "AiCanAgentState",
    "create_initial_state", 
    "create_agent",
    "AGENT_REGISTRY",
]
```

## Development

```bash
make lint          # Lint code
make format        # Format code
make test          # Run tests
make security      # Security scan
```

## Code Agent Expert (Python)

The expert Code Agent synthesizes code + unit tests, self-verifies with pytest, and runs an offline best‑practices analyzer (syntax/docstrings/type hints/dangerous calls/complexity/line length). Its confidence blends test pass status with the analyzer score.

- Enable via agent registry: `from aican.agents.registry import create_agent; agent = create_agent('code_agent')`.
- Orchestrator can enable it in config under `workflow.phases.execution.use_code_agent` with variant `code_agent_variant: expert|legacy`.
- Env overrides:
  - `AICAN_USE_CODE_AGENT=true|false` to toggle integration in orchestration.
  - `AICAN_BP_MIN_SCORE` (default `0.8`) to require a minimum best‑practices score for validation.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for detailed system design.

## Governance

AiCan follows **SOP v22: Unified AgentOps Protocol** for multi-agent coordination and execution:

- **Canonical SOP:** [SOP v22 Unified AgentOps Protocol](./docs/SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md)
- **Compatibility Map:** [SOP v22 Compatibility Map](./docs/SOP_V22_COMPATIBILITY_MAP.md) - Preserves v14, v18, v17.2, v17.3.1
- **Integration Guide:** [GitHub App and Trusted Bridge](./docs/GITHUB_APP_AND_TRUSTED_BRIDGE.md)

**Key Protocols (Active):**
- **SOP v14:** [Bus Communication Schema](./DevAge/SOP_v14_BUS_SCHEMA.md) - JSONL message format
- **SOP v18:** [Verifiable Action Protocol](./docs/SOP_V18_VERIFIABLE_ACTION_PROTOCOL.md) - Execution audit trail
- **SOP v17.2:** [MergeProof](./docs/MERGEPROOF_SOP_V17_2.md) + [Canary Rollout](./docs/CANARY_ROLLOUT_SOP_V17_2.md) - Statistical validation
- **SOP v17.3.1:** Dual-Lane Secure Relay via [HMAC Verification](./DevAge/docs/HMAC_VERIFICATION_GUIDE.md)

**Agent Overlays:**
- [CC (Claude Code)](./docs/agents/CC.md) - Infrastructure interface
- [CU (Cursor)](./docs/agents/CU.md) - Development interface
