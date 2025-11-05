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
   cp .env.example .env
   # Edit .env with your API keys and settings
   ```

3. **Set up GitHub App (for automation workflows):**
   - See [GitHub App Installation Guide](./docs/GITHUB_APP_INSTALLATION.md)
   - Required for workflows like `post-adversarial-request.yml`

4. **Run tests:**
   ```bash
   make test
   ```

5. **Start development server:**
   ```bash
   make start-dev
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

## TypeScript Twin Agent

A complete TypeScript implementation of the agent system is available in `ts-llm-notion-agent/`:

```bash
cd ts-llm-notion-agent
npm install
npm run repl        # Interactive terminal agent
npm run chat "help" # Single chat interaction
```

The TypeScript twin provides:
- OpenAI tool-calling with safe shell/Kubernetes/GCloud/Git/Terraform tools
- Langfuse tracing integration with comprehensive metrics
- Notion sync with automatic trace linking
- CLI with repl, chat, save-notion, save-clipboard commands

See [ts-llm-notion-agent/README.md](ts-llm-notion-agent/README.md) for complete documentation.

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

## Zero-Relay Coordination (SOP v24.1)

Execute agent coordination directly via GitHub's native APIs - no intermediate relay endpoints required.

**Quick Start:**
```bash
# Install GitHub CLI
brew install gh && gh auth login

# Single coordination cycle
./scripts/quick_relay.sh "Test task" "echo hello"

# Batch task execution
./scripts/burst_task_launcher.sh tasks.txt
```

**Key Features:**
- ✅ ACK → EXECUTE → STATUS pattern with full bus protocol
- ✅ Correlation ID tracking for auditability
- ✅ Zero-relay path (repository_dispatch + workflow_dispatch)
- ✅ Subscription-first execution (Gemini API, zero marginal cost)
- ✅ SOP v24.1 compliant

**Documentation:**
- 📖 [Quick Start Guide](./docs/ZERO_RELAY_QUICKSTART.md)
- 📖 [Complete Documentation](./docs/ZERO_RELAY_PATTERN.md)
- 📋 [Issue #216 (Bus)](https://github.com/teano-uTTu-9788/AiCan_2.0/issues/216)
