# AiCan 2.0 Technical Inventory
**Developer Reference Guide**

**Last Updated:** 2025-11-01  
**Maintainer:** Development Team

---

## Quick Reference

| Category | Count | Location |
|----------|-------|----------|
| **Agents** | 48 | `aican/agents/` |
| **Workflows** | 12 | `aican/workflows/` |
| **Tools** | 13 | `aican/tools/` |
| **GitHub Actions** | 23 | `.github/workflows/` |
| **Python Files** | 584 | Repository-wide |
| **JS/TS Files** | 2,615 | Repository-wide |
| **Tests** | 28 | `aican/testing/`, `tests/` |
| **Documentation** | 844 MD | Repository-wide |

---

## 1. Agent System Inventory

### 1.1 Agent Categories

#### Core Infrastructure (7 agents)

| Agent | File | Purpose | Status |
|-------|------|---------|--------|
| BaseAgent | `base.py` | Foundation class for all agents | Active |
| Enhanced BaseAgent | `enhanced_base_agent.py` | Extended base with additional features | Active |
| Agent Registry | `registry.py` | Agent factory and registration | Active |
| Dynamic Agent System | `dynamic_agent_system.py` | Runtime agent instantiation | Active |
| Master Orchestrator | `master_orchestrator_tu.py` | Tu agent orchestration | Active |
| Tu Agent Interface | `tu_agent_interface.py` | Interface to Tu system | Active |
| Tu Agent Supervisor | `tu_agent_supervisor.py` | Tu agent supervision | Active |

#### Code & Development (11 agents)

| Agent | File | Purpose | Status |
|-------|------|---------|--------|
| Consolidated Code Agent | `consolidated_code_agent.py` | Unified code generation | Active |
| Autonomous Code Improver | `autonomous_code_improver.py` | Self-improving code | Active |
| Enhanced Autonomous Code Improver | `enhanced_autonomous_code_improver.py` | Advanced version | Active |
| Production Improver | `production_improver.py` | Production code enhancement | Active |
| Multi-Language Analyzer | `multi_language_analyzer.py` | Cross-language support | Active |
| Development Agents | `development_agents.py` | Development workflows | Active |
| Intelligent Agent Consolidator | `intelligent_agent_consolidator.py` | Agent consolidation | Active |
| Production Hardening | `production_hardening_agent.py` | Security hardening | Active |
| Production Security Fixer | `production_security_fixer.py` | Security patches | Active |
| Specialized Improvers | `specialized_improvers.py` | Domain-specific improvers | Active |
| Code Agent (Expert) | `aican/agents/` | Code + tests with best practices | Active |

#### Deployment & Operations (9 agents)

| Agent | File | Purpose | Status |
|-------|------|---------|--------|
| Deployment Agent | `deployment_agent.py` | Deployment automation | Active |
| Deployment CLI | `deployment_cli.py` | CLI interface | Active |
| Deployment Integration | `deployment_integration.py` | Integration orchestration | Active |
| Deployment Monitor | `deployment_monitor.py` | Monitoring | Active |
| Deployment Monitor Agent | `deployment_monitor_agent.py` | Agent-based monitoring | Active |
| Deployment Scheduler | `deployment_scheduler.py` | Scheduled deployments | Active |
| Deployment Webhook | `deployment_webhook.py` | Webhook handling | Active |
| Remote Dev | `remote_dev.py` | Remote development | Active |
| Git PR Creator | `git_pr_creator.py` | Automated PRs | Active |

#### Task Execution (5 agents)

| Agent | File | Purpose | Status |
|-------|------|---------|--------|
| Execution Agent | `execution_agent.py` | General execution | Active |
| Complete Workflow Agents | `complete_workflow_agents.py` | Complete workflow set | Active |
| AIOS Workflow Agent | `aios_workflow_agent.py` | AIOS integration | Active |
| Specialized Workflow Agents | `specialized_workflow_agents.py` | Workflow specialists | Active |
| Workflow Configuration Agent | `workflow_configuration_agent.py` | Workflow config | Active |

#### Integration Agents (7 agents)

| Agent | File | Purpose | Status |
|-------|------|---------|--------|
| Email Agent | `email_agent.py` | Email automation | Active |
| Notion Integration | `notion_integration_agent.py` | Notion sync | Active |
| Tu Notion Agent | `tu_notion_agent.py` | Tu-Notion bridge | Active |
| OpenAI Integration | `openai_integration_agent.py` | OpenAI API | Active |
| Gemini CLI | `gemini_cli_agent.py` | Gemini interface | Active |
| N8N Automation | `n8n_automation_agent.py` | n8n workflows | Active |
| Podcast Production | `podcast_production_agent.py` | Content generation | Active |

#### Specialized Functions (9 agents)

| Agent | File | Purpose | Status |
|-------|------|---------|--------|
| CEO Task Handler | `ceo_task_handler.py` | High-level routing | Active |
| Behalf Negotiation | `behalf_negotiation_agent.py` | Negotiation logic | Active |
| Efficiency Optimizer | `efficiency_optimizer_agent.py` | Performance optimization | Active |
| Load Balancer | `intelligent_load_balancer_agent.py` | Load balancing | Active |
| DSM Audit Coordinator | `dsm_audit_coordinator.py` | Audit coordination | Active |
| Usage Limit Monitor | `usage_limit_monitor.py` | Usage tracking | Active |
| Gumroad Sale Listener | `gumroad_sale_listener.py` | Payment webhooks | Active |
| Specialized Base | `specialized.py` | Specialized agent base | Active |
| PR Creator JWT | `pr_creator_jwt.py` | JWT-based PRs | Active |

### 1.2 Agent Communication Patterns

```python
# Message Bus Pattern (SOP v14)
{
    "type": "COORDINATION",
    "from": "agent_id",
    "to": "target_agent_id",
    "correlation_id": "uuid",
    "sop": "v22.0",
    "payload": {...}
}

# Direct Agent Invocation
from aican.agents.registry import create_agent

agent = create_agent('code_agent')
response = await agent.execute(messages, context)

# Workflow Orchestration
from aican.workflows.complete_workflow_system import WorkflowEngine

engine = WorkflowEngine()
result = await engine.execute_workflow(steps, context)
```

---

## 2. Workflow System Inventory

### 2.1 Workflow Engines

| Workflow | File | Purpose | Features |
|----------|------|---------|----------|
| **AIOS Orchestrator** | `aios_orchestrator.py` | Main orchestration engine | Retries, timeouts, checkpoints |
| **Complete Workflow System** | `complete_workflow_system.py` | Comprehensive engine | All patterns, full observability |
| **Eight-Phase Pipeline** | `eight_phase_pipeline.py` | 8-phase execution | Structured phases, gates |
| **Event-Driven Workflow** | `event_driven_workflow.py` | Event-based execution | Event sourcing, async |
| **Self-Healing Workflow** | `self_healing_workflow.py` | Auto-repair | Circuit breakers, recovery |

### 2.2 Specialized Workflows

| Workflow | File | Purpose |
|----------|------|---------|
| **Deployment Integration** | `deployment_integration.py` | Deployment orchestration |
| **Development Workflow** | `development_workflow.py` | Dev lifecycle |
| **Email Workflow** | `email_workflow_orchestrator.py` | Email automation |
| **Remote Dev Workflow** | `remote_dev_workflow.py` | Remote development |

### 2.3 Workflow Templates

| Template | File | Use Case |
|----------|------|----------|
| **Enterprise Templates** | `enterprise_templates.py` | Enterprise patterns |
| **Workflow Templates** | `workflow_templates.py` | Reusable templates |
| **Workflow Monitoring** | `workflow_monitoring_analytics.py` | Analytics & metrics |

### 2.4 Workflow Patterns Supported

```python
# Plan-and-Execute Pattern
workflow = PlanAndExecuteWorkflow()
result = await workflow.run(task)

# Supervisor-Worker Pattern
supervisor = SupervisorAgent()
workers = [WorkerAgent() for _ in range(5)]
result = await supervisor.delegate(task, workers)

# Self-Refine Pattern
agent = SelfRefineAgent()
result = await agent.plan_reflect_loop(task)
```

---

## 3. Tool System Inventory

### 3.1 Core Tools

| Tool | File | Purpose | Interface |
|------|------|---------|-----------|
| **Base Tool** | `base.py` | Tool foundation | Protocol |
| **Tool Registry** | `tool_registry.py` | Tool registration | Registry |
| **Tool Executor** | `tool_executor.py` | Execution engine | Executor |
| **Tool Mapping** | `tool_mapping.py` | Tool routing | Mapper |
| **Enhanced Discovery** | `enhanced_tool_discovery.py` | Dynamic discovery | Discovery |

### 3.2 Specialized Tools

| Tool | File | Purpose |
|------|------|---------|
| **Complete Tool Set** | `complete_tool_set.py` | Comprehensive suite |
| **Development Tools** | `development_tools.py` | Dev utilities |
| **Workflow Integration** | `workflow_integration.py` | Workflow tools |
| **Sandboxed Executor** | `sandboxed_executor.py` | Secure execution |
| **Shell Integration** | `shell_integration.py` | Shell commands |
| **Log Tailer** | `log_tailer.py` | Log streaming |
| **Behalf CLI** | `behalf_cli.py` | Behalf interface |
| **Podcast CLI** | `podcast_cli.py` | Podcast generation |

### 3.3 Tool Usage Examples

```python
# Register a tool
from aican.tools.tool_registry import ToolRegistry

registry = ToolRegistry()
registry.register_tool(
    name="calculator",
    function=calculate,
    schema=CalculatorSchema
)

# Execute a tool
from aican.tools.tool_executor import ToolExecutor

executor = ToolExecutor()
result = await executor.execute(
    tool_name="calculator",
    parameters={"operation": "add", "a": 5, "b": 3}
)

# Use sandboxed execution
from aican.tools.sandboxed_executor import SandboxedExecutor

sandbox = SandboxedExecutor()
result = await sandbox.execute(
    code="print('Hello, World!')",
    timeout=5
)
```

---

## 4. GitHub Workflows Inventory

### 4.1 Governance Workflows

| Workflow | File | Trigger | Purpose |
|----------|------|---------|---------|
| **TAA Code Review** | `taa-code-review.yml` | PR | Automated code review |
| **SOP v22 Conformance** | `sop-v22-conformance.yml` | PR | SOP compliance check |
| **SOP v22 Repo Guard** | `sopv22-repo-guard.yml` | Push | Repository guard |
| **Adversarial Assessment** | `adversarial-assessment-gate.yml` | PR | Adversarial testing |
| **URR Gate** | `urr-gate.yml` | PR | Unified Readiness Report |
| **Catalog Guard** | `ci_catalog_guard.yml` | PR | Service catalog validation |
| **Pre-commit** | `pre-commit.yml` | Push | Pre-commit hooks |

### 4.2 Testing Workflows

| Workflow | File | Trigger | Purpose |
|----------|------|---------|---------|
| **Synthetic Scope Tests** | `ci-synthetic-scope-tests.yml` | PR/Push | Comprehensive testing |
| **Service Smoke Tests** | `service_smoke.yml` | Schedule/Manual | Smoke testing |
| **Bus Verification** | `test-verify-bus.yml` | PR | Bus system tests |
| **ADSM Experiments** | `aidsm_experiment_runner.yml` | Manual | Experimental runs |

### 4.3 Bus & Coordination Workflows

| Workflow | File | Trigger | Purpose |
|----------|------|---------|---------|
| **Bus Direct Write** | `bus_direct_write.yml` | Workflow dispatch | Direct bus writes |
| **Bus Dispatch Intake** | `bus_dispatch_intake.yml` | Workflow dispatch | Message intake |
| **Publish Bus** | `publish-bus.yml` | Push | Publish bus updates |
| **Comment Intake** | `comment_intake_to_outbox.yml` | Issue comment | Comment routing |
| **Coordination Dispatch** | `coordination-dispatch.yml` | Workflow dispatch | Coordination |

### 4.4 Execution Workflows

| Workflow | File | Trigger | Purpose |
|----------|------|---------|---------|
| **VAP Run and Log** | `vap-run-and-log.yml` | Workflow dispatch | Verifiable actions |

---

## 5. Chrome Extension Variants

### 5.1 Extension Comparison

| Variant | Manifest Version | Key Features | Status |
|---------|------------------|--------------|--------|
| **base** | MV3 | Core extraction | Active |
| **v2** | MV3 | Enhanced extraction | Active |
| **v2.1-exp** | MV3 | Experimental features | Experimental |
| **v2.5-pro** | MV3 | Professional edition | Active |
| **pro** | MV3 | Pro features | Active |
| **auto** | MV3 | Automated workflows | Active |

### 5.2 Consolidation Recommendation

**Recommended Structure:**
```
apps/read/tools/
├── gemini-chrome-extension/          # Production (consolidated)
│   ├── manifest.json
│   ├── src/
│   │   ├── background.js
│   │   ├── content.js
│   │   ├── popup/
│   │   └── lib/
│   ├── test/
│   └── README.md
├── gemini-chrome-extension-dev/      # Development
│   └── [experimental features]
└── archive/
    └── [deprecated versions]
```

---

## 6. Database Schema

### 6.1 Current Databases

**aican_state.db:**
```sql
-- Agent state tracking
CREATE TABLE agent_states (
    agent_id TEXT PRIMARY KEY,
    state TEXT,
    updated_at TIMESTAMP
);

-- Workflow state
CREATE TABLE workflow_states (
    workflow_id TEXT PRIMARY KEY,
    state TEXT,
    checkpoint TEXT,
    updated_at TIMESTAMP
);
```

**episodic_memory.db:**
```sql
-- Episodic memory storage
CREATE TABLE episodes (
    id TEXT PRIMARY KEY,
    agent_id TEXT,
    content TEXT,
    metadata TEXT,
    created_at TIMESTAMP
);
```

**tasks.db:**
```sql
-- Task tracking
CREATE TABLE tasks (
    id TEXT PRIMARY KEY,
    description TEXT,
    status TEXT,
    assigned_to TEXT,
    created_at TIMESTAMP,
    completed_at TIMESTAMP
);
```

### 6.2 Proposed Unified Schema

**aican.db:**
```sql
-- Agent state
CREATE TABLE agent_state (
    agent_id TEXT PRIMARY KEY,
    state TEXT NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Episodic memory
CREATE TABLE episodic_memory (
    id TEXT PRIMARY KEY,
    agent_id TEXT NOT NULL,
    content TEXT NOT NULL,
    metadata TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (agent_id) REFERENCES agent_state(agent_id)
);

-- Task tracking
CREATE TABLE tasks (
    id TEXT PRIMARY KEY,
    description TEXT NOT NULL,
    status TEXT DEFAULT 'pending',
    assigned_to TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    FOREIGN KEY (assigned_to) REFERENCES agent_state(agent_id)
);

-- Workflow state
CREATE TABLE workflow_state (
    workflow_id TEXT PRIMARY KEY,
    state TEXT NOT NULL,
    checkpoint TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Metadata
CREATE TABLE metadata (
    key TEXT PRIMARY KEY,
    value TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

## 7. Configuration Management

### 7.1 Configuration Files

| File | Purpose | Format |
|------|---------|--------|
| `pyproject.toml` | Python project config | TOML |
| `package.json` | Node.js dependencies | JSON |
| `.env.example` | Environment template | ENV |
| `Makefile` | Build automation | Make |
| `.pre-commit-config.yaml` | Git hooks | YAML |

### 7.2 Environment Variables

**Required:**
```bash
# API Keys
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
GEMINI_API_KEY=...

# Database
DATABASE_URL=sqlite:///aican.db

# Notion
NOTION_API_KEY=secret_...
NOTION_DATABASE_ID=...

# GitHub
GITHUB_TOKEN=ghp_...
GITHUB_APP_ID=...
GITHUB_APP_PRIVATE_KEY=...

# Vercel
VERCEL_TOKEN=...

# Monitoring
LANGFUSE_PUBLIC_KEY=...
LANGFUSE_SECRET_KEY=...
```

**Optional:**
```bash
# Development
DEBUG=true
LOG_LEVEL=INFO
PYTHONPATH=.

# Testing
TEST_MODE=true
USE_CASSETTES=true

# Feature Flags
AICAN_USE_CODE_AGENT=true
AICAN_BP_MIN_SCORE=0.8
```

---

## 8. Testing Infrastructure

### 8.1 Test Organization

```
aican/testing/          # Primary test suite
├── test_metrics_cli_smoke.py
├── test_podcast_cli.py
├── test_orchestrator_behalf_env_enable.py
├── test_podcast_feed_preview.py
├── test_execution_parallelism_smoke.py
├── test_behalf_cli.py
├── test_approval_summary_smoke.py
├── test_orchestrator_podcast_integration.py
└── comprehensive_test_framework.py

tests/                  # Legacy test suite
├── integration/
├── test_contracts.py
├── test_deployment_agent.py
└── ...
```

### 8.2 Test Commands

```bash
# Run all tests
make test

# Run smoke tests only
make test-88
pytest -m smoke

# Run with coverage
make test-cov

# Run specific test file
pytest aican/testing/test_orchestrator_behalf_env_enable.py

# Run specific test
pytest aican/testing/test_metrics_cli_smoke.py::test_metrics_json_output
```

### 8.3 Test Markers

```python
@pytest.mark.smoke      # Quick smoke tests
@pytest.mark.integration  # Integration tests
@pytest.mark.slow        # Long-running tests

# Usage
pytest -m smoke          # Run only smoke tests
pytest -m "not slow"     # Skip slow tests
```

---

## 9. Build & Development

### 9.1 Development Setup

```bash
# Clone repository
git clone https://github.com/teano-uTTu-9788/AiCan_2.0.git
cd AiCan_2.0

# Install dependencies
make install

# Set up environment
cp .env.example .env
# Edit .env with your credentials

# Install pre-commit hooks
pre-commit install

# Run tests
make test
```

### 9.2 Common Development Tasks

```bash
# Linting
make lint              # Check code style
make format            # Auto-format code

# Type checking
make typecheck         # Run mypy

# Security scanning
make security          # Run bandit and pip-audit

# Run development server
make start-dev         # Start on port 8000

# View logs
make logs              # Tail orchestrator logs
make logs FILE=logs/custom.jsonl LAST=50

# Metrics
make metrics           # View metrics summary
make approvals         # View approval history
```

### 9.3 Build Artifacts

```
build/                 # Build output
dist/                  # Distribution packages
*.egg-info/            # Python package metadata
node_modules/          # Node dependencies
__pycache__/           # Python bytecode
.pytest_cache/         # Pytest cache
.mypy_cache/           # Mypy cache
```

**Note:** All build artifacts are gitignored

---

## 10. Observability Stack

### 10.1 Logging

**Structured Logging:**
```python
from aican.logging import get_logger

logger = get_logger(__name__)
logger.info("Processing task", 
           task_id=task_id, 
           correlation_id=correlation_id)
```

**Log Locations:**
- `logs/orchestrator.jsonl` - Main orchestrator logs
- `logs/agents/*.jsonl` - Agent-specific logs
- `logs/workflows/*.jsonl` - Workflow logs

### 10.2 Metrics

**Prometheus Metrics:**
```python
from aican.monitoring.metrics import (
    task_duration,
    task_success_rate,
    token_usage,
    cost_tracker
)

# Record metrics
task_duration.observe(duration)
task_success_rate.inc()
token_usage.observe(tokens)
cost_tracker.inc(cost)
```

**Metrics Endpoint:** `http://localhost:8001/metrics`

### 10.3 Tracing

**OpenTelemetry:**
```python
from aican.monitoring.tracing import get_tracer

tracer = get_tracer(__name__)

with tracer.start_as_current_span("operation") as span:
    span.set_attribute("task.id", task_id)
    # ... operation
```

**Langfuse (TypeScript):**
```typescript
import { Langfuse } from "langfuse";

const langfuse = new Langfuse();
const trace = langfuse.trace({ name: "operation" });
```

---

## 11. Deployment

### 11.1 Deployment Targets

| Target | Platform | Purpose | URL |
|--------|----------|---------|-----|
| **Serverless Functions** | Vercel | API endpoints | `*.vercel.app` |
| **Services** | Render | Long-running services | `*.onrender.com` |
| **Static Site** | GitHub Pages | Documentation | `teano-uttu-9788.github.io` |

### 11.2 Deployment Commands

```bash
# Vercel deployment
cd serverless
vercel deploy              # Deploy preview
vercel deploy --prod       # Deploy production

# Docker deployment
docker build -t aican:latest .
docker run -p 8000:8000 aican:latest

# Kubernetes deployment
kubectl apply -f kubernetes/
kubectl rollout status deployment/aican
```

### 11.3 Deployment Checklist

```markdown
- [ ] All tests passing
- [ ] Security scan clean
- [ ] Environment variables set
- [ ] Database migrations run
- [ ] Monitoring configured
- [ ] Rollback plan documented
- [ ] Stakeholders notified
```

---

## 12. Dependencies

### 12.1 Python Dependencies (Core)

```toml
# From pyproject.toml
pydantic>=2.7           # Data validation
httpx>=0.27             # HTTP client
tenacity>=8.2           # Retry logic
structlog>=24.1         # Structured logging
opentelemetry-sdk>=1.26 # Tracing
prometheus-client>=0.20 # Metrics
aiohttp>=3.8            # Async HTTP
langgraph>=0.6          # Workflow graphs
openai>=1.0             # OpenAI API
```

### 12.2 Python Dependencies (Dev)

```toml
pytest>=8.2             # Testing
pytest-cov>=5.0         # Coverage
pytest-asyncio>=0.23    # Async tests
mypy>=1.10              # Type checking
ruff>=0.4               # Linting
black>=24.4             # Formatting
bandit>=1.7             # Security
pip-audit>=2.7          # Dependency audit
```

### 12.3 JavaScript Dependencies

```json
{
  "dependencies": {
    "jsonwebtoken": "9.0.2",
    "pg": "^8.16.3",
    "recharts": "^3.3.0"
  }
}
```

### 12.4 External Services

| Service | Purpose | Required |
|---------|---------|----------|
| **OpenAI** | LLM provider | Yes |
| **Anthropic** | Claude models | Optional |
| **Google Gemini** | Gemini models | Optional |
| **Vercel** | Serverless hosting | Production |
| **GitHub** | VCS + workflows | Yes |
| **Notion** | Scientific notebook | Optional |
| **N8N** | Workflow automation | Optional |
| **Langfuse** | Tracing (TS) | Optional |

---

## 13. Security

### 13.1 Security Tools

```bash
# Security scanning
make security

# Individual tools
bandit -r aican/              # Python security
pip-audit                     # Dependency vulnerabilities
npm audit                     # JS dependencies
```

### 13.2 Security Best Practices

**Secrets Management:**
- Never commit secrets to repository
- Use `.env` for local development
- Use GitHub Secrets for CI/CD
- Use cloud secret managers for production

**HMAC Verification:**
```python
from aican.security.hmac import verify_signature

if verify_signature(payload, signature, secret):
    # Process payload
    pass
else:
    raise SecurityError("Invalid signature")
```

**JWT Authentication:**
```python
from aican.security.jwt import verify_token

token_data = verify_token(token)
if token_data:
    user_id = token_data['user_id']
```

---

## 14. Troubleshooting

### 14.1 Common Issues

**Issue: Import Error**
```bash
# Solution: Set PYTHONPATH
export PYTHONPATH=.
# Or use make commands which set it automatically
make test
```

**Issue: Database Locked**
```bash
# Solution: Close all connections
pkill -f python
rm aican_state.db-journal
```

**Issue: Tests Failing**
```bash
# Solution: Clean cache and reinstall
rm -rf .pytest_cache __pycache__
pip uninstall aican
make install
make test
```

**Issue: Pre-commit Hooks Failing**
```bash
# Solution: Auto-fix formatting
make format
pre-commit run --all-files
```

### 14.2 Debug Mode

```bash
# Enable debug logging
export DEBUG=true
export LOG_LEVEL=DEBUG

# Run with verbose output
pytest -v -s

# Check health
curl http://localhost:8000/health
```

---

## 15. Contributing

### 15.1 Development Workflow

1. **Create Branch**
   ```bash
   git checkout -b feature/my-feature
   ```

2. **Make Changes**
   ```bash
   # Edit files
   make lint
   make test
   ```

3. **Commit**
   ```bash
   git add .
   git commit -m "feat(component): description"
   ```

4. **Push & PR**
   ```bash
   git push origin feature/my-feature
   # Create PR on GitHub
   ```

### 15.2 Commit Message Format

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

**Types:**
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation
- `chore`: Maintenance
- `refactor`: Code refactoring
- `test`: Test updates
- `perf`: Performance improvement

---

## 16. Quick Start Guides

### 16.1 Adding a New Agent

```python
# 1. Create agent file
# aican/agents/my_agent.py

from aican.agents.core.base import BaseAgent, AgentContext

class MyAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            agent_id="my_agent",
            name="My Agent"
        )
    
    def validate_input(self, messages, context):
        return len(messages) > 0
    
    async def execute(self, messages, context):
        # Implementation
        return AgentResponse(...)

# 2. Register agent
# aican/agents/core/registry.py

AGENT_REGISTRY['my_agent'] = MyAgent

# 3. Add tests
# aican/testing/test_my_agent.py

def test_my_agent():
    agent = create_agent('my_agent')
    result = await agent.execute(...)
    assert result.completed

# 4. Document
# docs/agents/MY_AGENT.md
```

### 16.2 Adding a New Tool

```python
# 1. Create tool
# aican/tools/my_tool.py

from aican.tools.base import BaseTool

class MyTool(BaseTool):
    name = "my_tool"
    description = "Tool description"
    
    async def execute(self, **kwargs):
        # Implementation
        return result

# 2. Register tool
from aican.tools.tool_registry import ToolRegistry

registry = ToolRegistry()
registry.register_tool(MyTool())

# 3. Add schema
MY_TOOL_SCHEMA = {
    "type": "object",
    "properties": {
        "param1": {"type": "string"},
    },
    "required": ["param1"]
}
```

### 16.3 Adding a New Workflow

```python
# 1. Create workflow
# aican/workflows/my_workflow.py

from aican.workflows.complete_workflow_system import WorkflowEngine

class MyWorkflow:
    def __init__(self):
        self.engine = WorkflowEngine()
    
    async def run(self, task):
        steps = [
            StepConfig(name="step1", func=self.step1),
            StepConfig(name="step2", func=self.step2),
        ]
        return await self.engine.execute_workflow(steps, context)

# 2. Add to workflow registry
# 3. Add tests
# 4. Document
```

---

## Appendix: File Locations Reference

### Critical Files
- **Main Entry Point:** `aican/api.py`
- **Orchestrator:** `aican/workflows/aios_orchestrator.py`
- **Agent Registry:** `aican/agents/core/registry.py`
- **Tool Registry:** `aican/tools/tool_registry.py`
- **Configuration:** `pyproject.toml`, `.env`

### Documentation
- **Architecture:** `docs/ARCHITECTURE.md`
- **SOP v22:** `docs/SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md`
- **Contributing:** `CONTRIBUTING.md`
- **README:** `README.md`

### Configuration
- **Python:** `pyproject.toml`
- **Node.js:** `package.json`
- **Build:** `Makefile`
- **Pre-commit:** `.pre-commit-config.yaml`
- **Git:** `.gitignore`, `.mailmap`

---

**Last Updated:** 2025-11-01  
**For Questions:** See `CONTRIBUTING.md` or open an issue on GitHub
