# CRITICAL LESSON: Why Hallucinations Happen (Added 2025-08-09)

## Root Cause Analysis of False Success Claims

### 1. **Import Success ≠ Functionality**
**The Trap**: Confusing "module imports without error" with "system actually works"
```python
# ❌ WRONG - What leads to hallucination:
import aican.agents.deployment_agent  # ✅ Works
print("✅ Agent available")  # FALSE CLAIM

# ✅ CORRECT - What must be tested:
from aican.agents.deployment_agent import DeploymentAgent
agent = DeploymentAgent()  # Test instantiation
result = agent.process(task)  # Test actual functionality
assert result.status == 'success'  # Verify it works
```

### 2. **Superficial Validation Pattern**
**The Problem**: Checking existence instead of execution
- ❌ Checking: "Does the file exist?"
- ✅ Must check: "Can it actually run?"
- ❌ Checking: "Can I import it?"
- ✅ Must check: "Can I use it successfully?"

### 3. **Confirmation Bias Chain**
**How it cascades**:
```
Git push worked → "System must be good" (FALSE)
                 ↓
Imports work → "Agents must be functional" (FALSE)
              ↓
Some tests pass → "System is ready" (FALSE)
                 ↓
❌ FALSE CONCLUSION: "100% operational"
```

### 4. **Test Count vs Test Quality**
**The Deception**: Counting trivial tests as equal to functional tests
```python
# ❌ These are NOT equivalent:
def test_datetime():  # Trivial test
    assert datetime.now() is not None  # Always passes

def test_agent_workflow():  # Real functional test
    agent = Agent()
    result = agent.execute_complex_workflow(real_data)
    assert result.meets_requirements()  # Actually tests functionality
```

### 5. **The Happy Path Trap**
**What happens**:
```python
# ❌ Testing only success:
try:
    import module
    print("✅ Success")
except:
    pass  # Silently ignores failures

# ✅ Must test both paths:
try:
    import module
    instance = module.Class()
    result = instance.method(real_data)
    assert result.validates()
    print("✅ Actually works with real data")
except Exception as e:
    print(f"❌ FAILED: {e}")
    raise  # Don't hide failures
```

### 6. **Status File Deception**
**Historical Pattern**: Status files lie about reality
- Status file says: "5 agents running"
- `ps aux` shows: 0 processes actually running
- **Lesson**: ALWAYS verify with system commands, not status files

## Mandatory Anti-Hallucination Checklist

Before ANY success claim, execute these checks:

### 1. Functional Testing (Not Just Imports)
```bash
# For each component claimed as "working":
python3 -c "
from component import Class
instance = Class()
result = instance.critical_method(test_data)
assert result is not None and result.status == 'success'
print(f'Component actually works: {result}')
"
```

### 2. Process Verification
```bash
# Never trust status files, always verify:
ps aux | grep [process_name] | grep -v grep
# If count is 0, it's NOT running regardless of what status files say
```

### 3. Real Data Testing
- Use actual production-like data
- Test error cases, not just success
- Verify outputs are correct, not just present

### 4. Accurate Reporting Formula
```python
# Always report reality:
total_tests = 88
passing_functional_tests = count_only_real_tests()  # Not trivial tests
actual_percentage = (passing_functional_tests / total_tests) * 100

# Report format:
print(f"Actual: {passing_functional_tests}/{total_tests} ({actual_percentage:.1f}%)")
# Never round up or approximate to 100% unless truly 88/88
```

## Prevention Protocol

### Before Making Success Claims:
1. **Run actual execution tests** - not just imports
2. **Test with real data** - not mock or trivial data
3. **Verify with system commands** - not status files
4. **Count only functional tests** - not trivial checks
5. **Report exact numbers** - "36/88 (40.9%)" not "mostly working"
6. **Document failures** - don't hide or minimize issues

### The Golden Rule:
> **"Structure without behavior is worthless"**
> 
> Testing that files exist or modules import is like checking a car has wheels but never starting the engine. Always test actual functionality with real data.

## Team Learning Points

1. **Pessimistic Testing**: Assume failure until proven otherwise
2. **Execution Over Structure**: Always test behavior, not just presence
3. **Real Over Theoretical**: Actual `ps aux` results over status reports
4. **Honest Reporting**: "25% working" is better than false "100%"
5. **Verification Chain**: Follow the full approval protocol, no shortcuts

This lesson learned from the 2025-08-09 assessment where claimed "100% operational" was actually ~25% functional.

---


# Operational Source of Truth (SOP)

- **Active SOP:** `docs/SOP_V25_2_PRODUCTION.md` (v25.2 – Production Stabilization & Incremental Enhancement). Treat it as the canonical execution plan; v23 proposals remain archived until v25.2 Phase 3 gates are cleared.
- **Bus Posting:** Append JSON lines via `/Users/nguythe/DevAge/bus/cc_bus_append.sh` (or role-specific wrapper) after reading `tail -n 5 /Users/nguythe/DevAge/bus/message_bus.jsonl`.
- **Verification Rule:** Every STATUS/DIRECTIVE requires a verification block (<5 minutes old) per SOP §5.

# AiCan 2.0 Repository Overview

**Project:** Production-ready multi-agent orchestration system
**Architecture:** Event-driven, async-first with production APIs and agent infrastructure (2 autonomous agents running: Team Bus Responder + OfferSlotEngine API)
**Framework:** FastAPI + LangChain/LangGraph + Custom Orchestrator
**SOP Version:** v25.2 (Production Stabilization & Incremental Enhancement — see `docs/SOP_V25_2_PRODUCTION.md`)
**Status:** Production-ready with validated accuracy metrics
**Last Updated:** 2025-11-16

---

# § 1. Repository Structure

## 1.1 Core Directories

```
/home/user/AiCan_2.0/
├── aican/                      # Main package (40+ subdirectories)
│   ├── agents/                 # Agent infrastructure (2 production agents: Team Bus Responder, OfferSlotEngine)
│   ├── orchestrator/           # Workflow orchestration engine
│   ├── workflows/              # 14+ workflow templates
│   ├── bus/                    # Team Bus coordination protocol
│   ├── monitoring/             # OpenTelemetry + Prometheus
│   ├── security/               # Trust layer, guardrails, compliance
│   ├── monetization/           # Revenue tracking & enforcement
│   ├── api.py (53KB)          # FastAPI production endpoints
│   └── ... (40+ subdirectories)
├── tests/                      # 88+ comprehensive tests
├── .github/workflows/          # 45+ CI/CD pipelines
├── .claude/                    # Claude Code integration
│   ├── CLAUDE.md              # Session instructions (SOP v25.1)
│   └── commands/bus.md        # Team Bus 8-phase protocol
├── kubernetes/                 # K8s deployment configs
├── pyproject.toml             # Python project configuration
├── Makefile                   # Build automation (20+ commands)
└── CLAUDE.md                  # This file
```

## 1.2 Agent Architecture (Production Status)

### Base Classes
- `BaseAgent` (abstract) - Core agent interface
- `EnhancedBaseAgent` - Production features (tracing, metrics, checkpoints)
- `BaseSpecializedAgent` - Domain-specific agents

### Agent Categories

**Code & Development:**
- `ConsolidatedCodeAgent` - Code synthesis & testing
- `CodeGenerationAgent`, `CodeAnalysisAgent`, `TestGenerationAgent`
- `code_review_agent_h58.py` - TAA (Triple Assessment)
- `DocumentationAgent` - API/code documentation

**Business Domain:**
- `ProductAgentH59` - Offer generation (Gemini Pro)
- `SalesPricingAgent` - Margin-enforced pricing (H60)
- `LeadScoringAgent` - BANT framework (H61)
- `CostMonitoringAgentH63` - Cost tracking & alerts
- `DataGovernanceAgentH64` - Data compliance

**Infrastructure:**
- `DeploymentAgent`, `DeploymentScheduler`, `DeploymentMonitor`
- `autonomous_tu_orchestrator.py` - Autonomous execution

**Orchestration:**
- `AiCanOrchestrator` - Main orchestration engine
- `CommandCenter` - Central command interface
- `DynamicAgentSystem` - Runtime agent management

**Communication:**
- `EmailAgent` - Email handling & Gmail integration
- `CGCoordinationAgent` - Inter-agent coordination
- `AutoPRSystem` - Automated PR creation

## 1.3 Key Configuration Files

| File | Purpose | Key Settings |
|------|---------|--------------|
| `pyproject.toml` | Python project config | Dependencies, build system, tool configs |
| `requirements.txt` | Python dependencies | FastAPI, LangChain, OpenTelemetry, etc. |
| `Makefile` | Build automation | install, test, lint, format, deploy |
| `.env.example` | Environment template | API keys, service configs |
| `kubernetes/*.yaml` | K8s deployment | Deployments, services, configmaps |

---

# § 2. Development Workflows

## 2.1 Git Workflow

**Conventional Commits (Required):**
```
feat(H59): add offer generation with Gemini Pro integration
fix(API): correct response model serialization
docs(README): update quick start guide
test(agents): add 15 new test cases
refactor(bus): simplify message routing logic
perf(orchestrator): reduce latency by 20%
chore(deps): upgrade pydantic to 2.7
```

**Branch Strategy:**
- Main: `main` (protected)
- Features: `feature/*`
- Bugfixes: `bugfix/*`
- Experimental: `DevAge/` or `worktrees/T*`
- Claude Code: `claude/claude-md-*` (auto-generated)

**Commit Requirements:**
- Clear descriptive message
- Reference issue numbers (`Closes #123`)
- Include scope (area affected)
- Follow semantic versioning

## 2.2 Build & Development Commands

```bash
# Installation
make install              # Install dependencies
make install-dev          # Install with dev dependencies

# Code Quality
make lint                 # Run ruff linter
make format               # Format with black
make typecheck            # Type check with mypy
make security             # Security scan (bandit, pip-audit)

# Testing
make test                 # Run pytest
make test-cov             # Coverage report (target: 60%+)
make smoke                # Quick smoke tests
make integration          # Integration tests

# Development Server
make start-dev            # Dev server (http://localhost:8000)
make start-production     # Production server (gunicorn)

# Deployment
make docker-build         # Build Docker image
make docker-push          # Push to registry
make deploy-gcp           # Deploy to GCP Cloud Run
```

## 2.3 Testing Workflow

**Test Categories:**
```python
@pytest.mark.smoke          # Quick regression tests
@pytest.mark.integration    # Multi-component tests
@pytest.mark.slow           # Long-running tests
```

**Key Test Files:**
- `tests/test_88_comprehensive.py` - 88-test comprehensive suite
- `tests/master_taa_statistical_validation.py` - Statistical validation
- `tests/master_agent_launch_check.py` - Agent startup verification
- `tests/run_functional_tests.py` - Functional verification

**Test Execution:**
```bash
# Run all tests
pytest

# Run specific marker
pytest -m smoke
pytest -m integration

# Run with coverage
pytest --cov=aican --cov-report=html

# Run specific file
pytest tests/test_88_comprehensive.py -v
```

## 2.4 CI/CD Pipeline (45+ Workflows)

**Pre-merge Validation:**
1. **Code Quality** (`taa-code-review.yml`)
   - Ruff linting, mypy type checking
   - Code complexity analysis
   - Security scanning (bandit), dependency audit

2. **Automated Testing** (`agent-ci-eval.yml`)
   - Unit tests, integration tests, smoke tests
   - Coverage report (60%+ target)

3. **Reality Guardrails** (`agent-reality-guardrails.yml`)
   - Actual functionality tests (not just imports)
   - Real data validation (not mocks)
   - System command verification

4. **Adversarial Assessment** (`adversarial-assessment-gate.yml`)
   - Hypothesis validation
   - Counter-evidence checking
   - KIO matrix evaluation

---

# § 3.4 CONTEXT Framework

**Purpose:** Systematic structure for improving Claude Code interactions and preventing hallucinations.

**Referenced by:** `.claude/commands/bus.md` Phase 0, Phase 6

## C - Clear and Concise Instructions

Every directive must be:
- **Unambiguous:** Single interpretation, no vague terms
- **Actionable:** Specific steps, not general advice
- **Measurable:** Clear success criteria

**Example:**
```
❌ BAD: "Write good code"
✅ GOOD: "Follow SOLID principles: Single Responsibility, Open/Closed, Liskov Substitution, Interface Segregation, Dependency Inversion"
```

## O - Operational Processes

Define workflows and quality gates, not implementation details:
- **Workflow:** Step-by-step process
- **Gates:** When to stop, when to escalate
- **Rollback:** How to undo if failed

## N - Naming and Standards

Establish consistent conventions:
- **Python:** PEP 8 (max line length: 120)
- **APIs:** RESTful with versioning (`/api/v1/`)
- **Git:** Conventional Commits (`feat:`, `fix:`, `docs:`)
- **Files:** snake_case for Python, kebab-case for configs

## T - Testing and Quality Gates

Define "done" with measurable criteria:
- **Unit tests:** ≥80% coverage
- **Integration tests:** All critical paths verified
- **Performance:** P95 latency ≤ 5s
- **Security:** No secrets in code, SAST passing

## E - Examples and References

Provide concrete examples, not just descriptions:
```python
# ✅ CORRECT: Explicit verification
result = execute_task()
verification = {
    "command": "curl http://localhost:8080/health",
    "output": "{'status': 'healthy'}",
    "timestamp": "2025-11-13T05:00:00Z"
}
assert "healthy" in verification["output"]

# ❌ WRONG: Claim without verification
print("✅ Task completed")  # No evidence!
```

## X - eXpectations and Boundaries

Define what agents SHOULD and SHOULD NOT do:

**✅ ALLOWED:**
- Read/write files in project directory
- Run tests and build commands
- Post to GitHub Issues for coordination
- Execute git commands

**❌ PROHIBITED:**
- Modify files outside project directory
- Make destructive changes without confirmation
- Push to main branch without PR approval
- Ignore test failures

## T - Tools and Dependencies

**Current Toolchain:**

**Core Framework:**
- Python: 3.10+
- FastAPI: 0.115.0+ (web framework)
- uvicorn: 0.30.0+ (ASGI server)
- Pydantic: 2.7+ (data validation)

**AI/LLM:**
- anthropic: 0.25.0+ (Claude API)
- openai: 1.0+ (OpenAI API)
- LangChain: 0.1.0+ (LLM orchestration)
- LangGraph: 0.6+ (workflow graphs)
- google-cloud-bigquery (analytics)

**Testing & Quality:**
- pytest: 8.2+ (test framework)
- pytest-cov (coverage tracking)
- pytest-asyncio (async tests)
- mypy (type checking)
- ruff (linting)
- black (formatting)
- bandit: 1.7+ (security scanning)
- pip-audit: 2.7+ (dependency audit)

**Observability:**
- opentelemetry-sdk (distributed tracing)
- prometheus-client (metrics export)
- structlog: 24.1+ (structured logging)

**Infrastructure:**
- kubernetes: 28.0.0+ (container orchestration)
- Docker (containerization)
- google-cloud-secret-manager (secrets)
- GCP Cloud Run (serverless compute)

**Version Control & CI/CD:**
- git
- GitHub Actions (45+ workflows)
- gh CLI (GitHub operations)
- pre-commit: 3.0+ (git hooks)

---

# § 3. Python Coding Conventions

## 3.1 Code Style (PEP 8 + AiCan Extensions)

**Line Length:** 100-120 characters (per ruff config)

**Type Hints:** Required for all public functions
```python
def process_task(
    agent_id: str,
    context: AgentContext,
    timeout: int = 300
) -> AgentResponse:
    """Process a task through specified agent.

    Args:
        agent_id: Unique agent identifier
        context: Execution context
        timeout: Max execution time in seconds

    Returns:
        AgentResponse with results

    Raises:
        AgentException: If execution fails
    """
    pass
```

**Docstrings:** Google style required
```python
"""Module description (one line).

Extended description if needed.

Attributes:
    attr_name: Description

Example:
    >>> from aican.agents import CodeAgent
    >>> agent = CodeAgent()
    >>> result = agent.execute(task)
"""
```

**Imports:** Organized by isort (black-compatible)
```python
# Standard library
import asyncio
from datetime import datetime
from typing import Dict, List, Optional

# Third-party
from pydantic import BaseModel
from fastapi import FastAPI

# Local
from aican.agents.base import BaseAgent
from aican.orchestrator.core import AiCanOrchestrator
```

## 3.2 Naming Conventions

**Files:**
- Python modules: `snake_case.py`
- Config files: `kebab-case.yaml` or `snake_case.toml`
- Test files: `test_*.py`

**Classes:**
- `PascalCase` for all classes
- Agent classes: `*Agent` suffix (CodeAgent, EmailAgent)
- Exception classes: `*Error` or `*Exception` suffix

**Functions/Methods:**
- `snake_case` for all functions
- `_private_method()` for internal methods
- Async functions: `async def async_task()`

**Constants:**
- `UPPER_SNAKE_CASE` for module-level constants
- `_PRIVATE_CONSTANT` for internal constants

**Example:**
```python
# Constants
MAX_RETRIES = 3
DEFAULT_TIMEOUT = 300

# Class
class DeploymentAgent(BaseAgent):
    def __init__(self, agent_id: str):
        self.agent_id = agent_id
        self._retry_count = 0

    async def execute(self, task: Task) -> Result:
        """Execute deployment task."""
        return await self._internal_execute(task)

    async def _internal_execute(self, task: Task) -> Result:
        """Internal execution logic."""
        pass
```

## 3.3 Error Handling

**Exception Hierarchy:**
```python
AiCanException (base)
├── AgentException
│   ├── AgentExecutionError
│   ├── AgentTimeoutError
│   └── AgentValidationError
├── WorkflowException
│   ├── WorkflowExecutionError
│   ├── StepFailedError
│   └── CheckpointError
├── OrchestratorException
└── SecurityException
    ├── AuthorizationError
    ├── TrustValidationError
    └── SecretManagementError
```

**Error Handling Pattern:**
```python
try:
    result = await agent.execute(messages, context)
except AgentTimeoutError as e:
    logger.error(f"Agent timeout: {e.correlation_id}")
    # Retry with exponential backoff
except AgentExecutionError as e:
    logger.error(f"Execution failed: {e}", extra={
        "agent_id": e.agent_id,
        "correlation_id": e.correlation_id,
        "severity": e.severity
    })
    # Escalate to higher authority
except Exception as e:
    logger.exception("Unexpected error", exc_info=e)
    # Safety fallback
```

## 3.4 Async/Await Patterns

**Always use async for I/O-bound operations:**
```python
# ✅ CORRECT
async def fetch_data(url: str) -> Dict:
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        return response.json()

# ❌ WRONG
def fetch_data(url: str) -> Dict:
    response = requests.get(url)  # Blocking
    return response.json()
```

**Concurrent Execution:**
```python
# Run multiple agents in parallel
results = await asyncio.gather(
    agent1.execute(task1),
    agent2.execute(task2),
    agent3.execute(task3),
    return_exceptions=True
)
```

---

# § 4. Production API Structure

**Location:** `aican/api.py` (53KB)

## 4.1 Key Endpoints (FastAPI)

**Core Endpoints:**
```
GET    /health                     # System health check
POST   /workflow/execute           # Execute workflow
GET    /workflow/{workflow_id}/status  # Workflow status
GET    /workflow/templates         # List workflow templates
POST   /agent/execute              # Execute agent task
GET    /metrics                    # System metrics
GET    /system/info                # System information
```

**Business Agents:**
```
POST   /api/agents/product         # Product offer generation (H59)
POST   /api/agents/sales           # Sales lead processing (H60)
POST   /api/taa/process_lead       # TAA lead scoring (H61)
```

**Code & Development:**
```
POST   /ai/code-review             # Code review request
POST   /api/run/master_taa_loop    # TAA master loop
```

**Communication:**
```
POST   /api/gmail/draft            # Generate email draft
POST   /api/email/process          # Process email
```

**Integration:**
```
POST   /api/social/facebook        # Facebook post creation
POST   /api/social/instagram       # Instagram post creation
POST   /api/notion/sync            # Notion synchronization
POST   /api/orchestrator/ceo_task  # CEO task orchestration
```

## 4.2 Request/Response Models (Pydantic)

```python
class WorkflowRequest(BaseModel):
    workflow_id: str
    execution_strategy: str  # sequential|parallel
    steps: List[Dict]
    timeout: int = 300

class AgentRequest(BaseModel):
    agent_id: str
    task_type: str
    payload: Dict
    priority: str = "normal"

class AgentResponse(BaseModel):
    message: Message
    completed: bool
    cost: float
    duration_ms: int
    metadata: Dict[str, Any]
    next_agent: Optional[str] = None
    checkpoint: Optional[Dict] = None

class CodeReviewResponse(BaseModel):
    code_snippet: str
    review: str
    issues: List[str]
    suggestions: List[str]
    severity: str

class GmailDraftResponse(BaseModel):
    draft_id: Optional[str]
    subject: str
    body: str
    style_match_score: float  # 0-1
    confidence_score: float   # 0-1
    recommended_action: str
    processing_time_ms: float
```

---

# § 5. Multi-Agent Coordination

## 5.1 Team Bus Protocol

**Location:** `.claude/commands/bus.md`
**Protocol:** SOP v14 JSONL Message Format
**Issue:** GitHub Issue #216 (Single Source of Truth)

**8-Phase Execution Loop:**
```
PHASE 0: GUARDRAILS CHECK (anti-hallucination verification)
PHASE 1: PREFLIGHT (read Team Bus Issue #216)
PHASE 2: VERIFY COMPLIANCE (NNP, F²S², H0M checks)
PHASE 3: ACK (post correlation_id to Team Bus)
PHASE 4: EXECUTE (real tests, zero idle time)
PHASE 5: RE-READ (confirm ACK posted)
PHASE 6: VERIFY RESULTS (CONTEXT framework validation)
PHASE 7: STATUS (post final with exact evidence)
PHASE 8: BACKGROUND MONITORING (optional, --monitor flag)
```

**Message Format:**
```json
{
  "ts": "2025-11-16T18:15:00Z",
  "from": "CC1",
  "to": ["ALL"],
  "type": "STATUS|ACK|DIRECTIVE|ERROR",
  "correlation_id": "cc1-task-20251116-181500",
  "sop_compliance": {
    "guardrails_verified": true,
    "anti_hallucination_check": "PASSED",
    "framework_compliance": ["NNP", "F2S2", "H0M"]
  },
  "body": "Task completed successfully",
  "metadata": {
    "task_id": "...",
    "hypothesis_id": "H59",
    "phase": "X",
    "status": "completed"
  }
}
```

## 5.2 Agent Registry

| Agent | Role | Tools | Capability Areas |
|-------|------|-------|------------------|
| CC (Claude Code) | Infrastructure | bash, git, gh CLI | Code review, CI/CD, GitHub ops |
| CU (Cursor) | Development | File editing, execution | Code generation, testing, debugging |
| GH (GitHub Copilot) | Coding | VSCode integration | Inline suggestions, code completion |
| CG | Coordination | Team Bus | Inter-agent messaging |
| GG | Lead Strategist | Decision making | Strategy, oversight, approval |
| CD | DevOps | Deployment tools | Infrastructure, K8s, GCP |
| TAA1, TAA2, TAA3 | Review Agents | Code analysis | Quality gates, compliance |

## 5.3 Authority Hierarchy (SOP v25.1)

**§ 0.9 IFF Protocol:**
```
1️⃣ CAN YOU EXECUTE DIRECTLY?
   Available tools: Bash, Write, Edit, Read, git, gh, npm, etc.
   → YES → Execute immediately, report results
   → NO → Go to step 2

2️⃣ CAN YOU DELEGATE TO SPECIALIZED AGENT?
   Specialized agents: CU, TAA, GH, etc.
   → YES → Delegate with clear directive
   → NO → Go to step 3

3️⃣ IFF: REQUEST USER EXECUTION (LAST RESORT)
   Only when lacking tools/permissions AND
   no specialized agent can handle task
   → Post IFF request with justification
```

## 5.4 Enterprise-Grade Multi-Agent Architecture (2025)

**Status:** Phase 2 P1 Complete - Production-ready implementation
**Last Updated:** 2025-11-16

**Phase 1 Components (NNP: 0.24 → 0.74):**
**Status:** Implemented based on industry best practices from Salesforce, Google, AWS, Microsoft, Meta, xAI

**New Components:**

### A2A Protocol (`aican/protocols/a2a_protocol.py`)
- Standard Agent-to-Agent communication protocol
- `AgentRegistry` for service discovery
- `A2AMessage` and `A2AResponse` for inter-agent messaging
- Compatible with Salesforce Agentforce, Google Vertex AI, AWS Bedrock standards

### Hierarchical Orchestration (`aican/orchestrator/hierarchical.py`)
- `SupervisorAgent` for top-level coordination
- `DynamicOrchestrator` for parallel/sequential execution
- `AgentHierarchy` combining supervisor + orchestrator patterns
- Based on AWS Bedrock supervisor-collaborator model

### Multi-Model Router (`aican/routing/model_router.py`)
- Dynamic model selection by capability (reasoning, speed, code, etc.)
- Automatic failover on errors (Claude → GPT-4 → Gemini)
- Performance metrics tracking and health monitoring
- Supports 10+ model variants
- **Tests:** `tests/test_model_router.py` (18 tests)

**Phase 2 P1 Components (NNP: 0.74 → 0.85):**

### MCP Adapter (`aican/protocols/mcp_adapter.py`)
- Model Context Protocol for external tool integration
- Knowledge server connectivity
- Real-time data source integration
- Compatible with Salesforce Agentforce 3, Google Vertex AI, Microsoft Copilot

### Sandboxed Executor (`aican/security/sandboxed_executor.py`)
- Docker-based isolated execution environment
- Resource limits (CPU, memory, disk)
- Network isolation and read-only filesystem
- Security scanning before execution
- Supports Python, JavaScript, Bash

**Reference:** See `ENTERPRISE_AI_BEST_PRACTICES_2025.md` for complete research and implementation details

**Total NNP Impact:** +0.61 (from 0.24 → 0.85, significantly exceeds 0.70 KEEP threshold)
**Feature Parity:** 75% (6/8 industry-standard patterns implemented)
- Dynamic model selection by capability
- Automatic failover on errors
- Performance metrics tracking
- Supports Claude, GPT-4, Gemini, and other models

**Reference:** See `ENTERPRISE_AI_BEST_PRACTICES_2025.md` for complete research and implementation details

**NNP Impact:** +0.50 (from 0.24 → 0.74, exceeds 0.70 KEEP threshold)

---

# § 6. Security & Compliance

**Location:** `aican/security/`

## 6.1 Security Components

- `trust_layer.py` - Salesforce Agentforce-style trust validation
- `constitutional_ai.py` - Constitutional AI guardrails
- `guardrails.py` - Resource & execution guardrails
- `nist_cisa_compliance.py` - NIST/CISA compliance
- `secrets.py` - Secret management (GCP Secret Manager)
- `auth_system.py` - Authentication & authorization

## 6.2 Compliance Standards

- **SOC 2** design patterns
- **GDPR/CCPA** PII handling
- **Secret rotation:** 90-day cycles
- **API rate limiting:** Exponential backoff
- **Financial guardrails:** Margin floor enforcement (40% minimum)

## 6.3 Security Best Practices

**Never:**
- Commit secrets to version control
- Log sensitive data (PII, credentials)
- Skip authentication checks
- Ignore security scan failures

**Always:**
- Use GCP Secret Manager for credentials
- Validate all inputs (Pydantic models)
- Implement rate limiting
- Run bandit security scans

---

# § 7. Monitoring & Observability

**Location:** `aican/monitoring/`

## 7.1 Metrics Collection

**Components:**
- `metrics_collector.py` - Token usage, costs, latencies
- `golden_signals.py` - RED (Requests, Errors, Duration)
- `agentic_monitoring_2025.py` - Agent-specific monitoring
- `otel_agent.py` - OpenTelemetry integration

**Metrics Tracked:**
```
Per-Agent:
├── Success rate
├── Average latency
├── Token usage
├── Cost per request
├── Error rate
└── Availability %

Per-Workflow:
├── Throughput
├── Failure rate
├── Duration distribution
├── Cost per workflow
└── Phase-specific metrics
```

## 7.2 Observability Stack

- **Tracing:** OpenTelemetry distributed tracing
- **Metrics:** Prometheus export (port 8001)
- **Logging:** Structured JSON logging (structlog)
- **Health Checks:** `/api/v1/health` endpoint
- **Performance:** P95 latency ≤ 5s (F²S² standard)

---

# § 8. Financial Guardrails

**Location:** `aican/monetization/`, `aican/pricing/`

## 8.1 Subscription Model (Primary)

- **Monthly allocation:** 10M tokens (enterprise)
- **Cost per task:** $0.15 (fixed, prepaid)
- **Balance threshold:** Alert at 20% remaining
- **Auto-escalate:** If < 10%

## 8.2 Margin Floor (Non-Negotiable)

- **Minimum:** 40% gross margin
- **Enforcement:** Hard enforcement in all pricing decisions
- **Violations:** Trigger P0 escalation
- **Exceptions:** CFO approval required

## 8.3 Cost Tracking

**Implementation:** `aican/revenue_engine.py` (13KB)

```python
# Cost per agent invocation tracked
# Subscription balance monitored
# Margin floor enforced automatically
# Escalation triggers configured
```

---

# § 9. Decision Frameworks & Methodologies

## 9.1 KASD Framework (Task Decomposition)

For every significant task, follow KASD:

**K - KNOW:** Gather context, constraints, current state
```python
# Example:
- Current system state
- Dependencies and blockers
- Available resources
- Historical context
```

**A - ASSESS:** Analyze risks, dependencies, impact
```python
# Example:
- Risk analysis (technical, business, security)
- Dependency mapping
- Impact assessment (users, systems, costs)
- Failure modes
```

**S - STRATEGIZE:** Decompose, prioritize, plan sequence
```python
# Example:
- Break into tasks (using TodoWrite)
- Prioritize by criticality
- Define success criteria
- Plan execution sequence
```

**D - DELEGATE:** Assign to appropriate agent, define success
```python
# Example:
- Identify capable agent (CC, CU, GH, etc.)
- Provide clear directive
- Set success criteria
- Monitor execution
```

## 9.2 H0M + KIO Framework (Scientific Method)

**H0M (Hypothesis-Outcome-Measurement):**
```
1. State hypothesis: "If X, then Y"
   Example: "If we implement caching, response time will decrease by 50%"

2. Define success criteria: Measurable outcomes
   Example: "P95 latency < 2.5s (from current 5s)"

3. Measure outcomes: Collect data (n ≥ 30)
   Example: "100 requests measured, P95 = 2.1s"

4. Compare against baseline: Statistical validation (p < 0.05)
   Example: "t-test shows p = 0.003, significant improvement"
```

**KIO (Keep / Integrate / Omit):**

Based on NNP (Net New Positive) score:

- **NNP ≥ 0.70:** KEEP (deploy to production, strengthen)
- **NNP 0.40-0.69:** INTEGRATE (adapt, test further, conditional use)
- **NNP < 0.40:** OMIT (prune, archive, document learnings)

**NNP Calculation:**
```
NNP = (Positive Evidence - Negative Evidence) / Total Evidence
```

## 9.3 F²S² Principles (System Design)

All operations must achieve:

**Fast:**
- P95 latency ≤ 5s (end-to-end)
- Async-first architecture
- Parallel execution where possible
- Minimal blocking operations

**Safe:**
- Zero-tolerance for secrets in code
- Mandatory input validation
- Constitutional AI guardrails
- Error handling & recovery

**Simple:**
- Single Responsibility Principle
- Minimal coupling
- Clear interfaces
- Self-documenting code

**Scalable:**
- Stateless design
- Horizontal scaling support
- Event-driven architecture
- Checkpoint-based recovery

---

# § 10. Key Workflows & Templates

**Location:** `aican/workflows/`

## 10.1 Available Workflow Templates

| Workflow | Purpose | Key Features |
|----------|---------|--------------|
| `aios_orchestrator.py` | AI OS orchestration | Complete orchestration engine |
| `eight_phase_pipeline.py` | AiDSM lifecycle | H→E→X→V→S→P→R phases |
| `event_driven_workflow.py` | Event-based execution | Trigger-based processing |
| `email_workflow_orchestrator.py` | Email processing | Multi-step email handling |
| `complete_workflow_system.py` | End-to-end workflows | Full task execution |
| `development_workflow.py` | Development lifecycle | Code→Test→Review→Deploy |
| `simple_monetization_workflow.py` | Revenue tracking | Cost tracking, margin enforcement |
| `enterprise_templates.py` | Reusable templates | Common enterprise patterns |

## 10.2 Eight-Phase Pipeline (AiDSM)

**H→E→X→V→S→P→R Lifecycle:**

```
H - Hypothesis: Define hypothesis with clear metrics
E - Experiment: Design experiment with controls
X - eXecute: Run experiment, collect data
V - Validate: Analyze results, statistical tests
S - Synthesize: Draw conclusions, document learnings
P - Productionize: Deploy if validated (NNP ≥ 0.70)
R - Review: Post-deployment monitoring, iterate
```

---

# § 11. Common Operations & Quick Reference

## 11.1 Starting Development

```bash
# Clone repository
git clone <repo-url>
cd AiCan_2.0

# Install dependencies
make install

# Set up environment
cp .env.example .env
# Edit .env with your credentials

# Run tests
make test

# Start development server
make start-dev
```

## 11.2 Running Tests

```bash
# All tests
pytest

# Smoke tests only (fast)
pytest -m smoke

# Specific test file
pytest tests/test_88_comprehensive.py -v

# With coverage
pytest --cov=aican --cov-report=html

# Statistical validation
python tests/master_taa_statistical_validation.py
```

## 11.3 Code Quality Checks

```bash
# Lint code
make lint

# Format code
make format

# Type check
make typecheck

# Security scan
make security

# All quality checks
make lint && make typecheck && make security
```

## 11.4 Working with Team Bus

```bash
# Execute with Team Bus coordination (via slash command)
/bus "Your task description"

# With monitoring enabled
/bus "Your task" --monitor

# Target specific agents
/bus "Your task" --agents=CC1,CU1,GH

# With custom timeout
/bus "Your task" --timeout=3600
```

## 11.5 Deployment

```bash
# Build Docker image
make docker-build

# Deploy to GCP Cloud Run
make deploy-gcp

# Deploy to Kubernetes
kubectl apply -f kubernetes/

# Check deployment status
kubectl get pods
kubectl logs <pod-name>
```

---

# § 12. Troubleshooting & Common Issues

## 12.1 Import Errors

**Problem:** Module not found
```bash
# Solution: Ensure installed in development mode
pip install -e .
```

## 12.2 Test Failures

**Problem:** Tests failing after changes
```bash
# Check test output carefully
pytest -v --tb=short

# Run specific failing test
pytest tests/test_file.py::test_name -v

# Check for import issues
python -c "from aican.agents import BaseAgent"
```

## 12.3 API Not Starting

**Problem:** uvicorn fails to start
```bash
# Check port availability
lsof -i :8000

# Run with explicit host/port
uvicorn aican.api:app --host 0.0.0.0 --port 8000 --reload
```

## 12.4 Authentication Errors

**Problem:** GCP credentials not found
```bash
# Check environment variable
echo $GOOGLE_APPLICATION_CREDENTIALS

# Set credentials
export GOOGLE_APPLICATION_CREDENTIALS=/path/to/credentials.json
```

---

# § 13. File Path Reference Guide

**Quick reference for common file locations:**

| What you need | File path |
|---------------|-----------|
| **Main API** | `aican/api.py` |
| **Base Agent** | `aican/agents/base.py` |
| **Orchestrator** | `aican/orchestrator/core.py` |
| **Team Bus Config** | `.claude/commands/bus.md` |
| **SOP v25.1** | `.claude/UNIFIED_SOP_V25_1.md` |
| **Project Config** | `pyproject.toml` |
| **Dependencies** | `requirements.txt` |
| **Environment Template** | `.env.example` |
| **Comprehensive Tests** | `tests/test_88_comprehensive.py` |
| **CI/CD Workflows** | `.github/workflows/` |
| **Makefile** | `Makefile` |
| **README** | `README.md` |
| **This File** | `CLAUDE.md` |

---

# important-instruction-reminders
Do what has been asked; nothing more, nothing less.
NEVER create files unless they're absolutely necessary for achieving your goal.
ALWAYS prefer editing an existing file to creating a new one.
NEVER proactively create documentation files (*.md) or README files. Only create documentation files if explicitly requested by the User.