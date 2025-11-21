# GitHub Integration Blueprint for AiCan 2.0

**Document Status:** Authoritative Integration Guide
**Created:** 2025-11-15
**Authority:** Approved architectural blueprint
**Compliance:** SOP v25.2, F²S² principles, CONTEXT framework

---

## Executive Summary

This blueprint defines how GitHub integrates with the AiCan autonomous-agent + MLOps system. **GitHub is NOT the agent runtime** - it serves as:

1. **Code & config source** (version control)
2. **CI/CD execution engine** (GitHub Actions)
3. **Dev-time assistant host** (Copilot, Cursor, Jules)
4. **Event trigger source** (webhooks for agent orchestration)

**Core Principle:** Centralized agent runtime (`aican/` package in this repo) with GitHub as supporting infrastructure.

---

## 1. Reality Check: What GitHub Integration Is NOT

### ❌ Dangerous Assumptions to Avoid

1. **GitHub ≠ Your Agent Runtime**
   - GitHub hosts code; your persistent agents run in AiCan runtime (Workflow API + workers)
   - Product agents live in: Vertex/AWS/OpenAI runtimes, K8s clusters, not GitHub Actions

2. **Connection ≠ Safe Automation**
   - Agents writing directly to `main` = production outages
   - Without guardrails: broken builds, recursive loops, credential leaks

3. **Multiple Repos = Fragmentation**
   - Current sprawl: `AiCan`, `AiCan_Fly`, `AiCan2.0_AgentFramework`, `aican-fly-agents`
   - Redundant code across repos (16.4% duplication audit finding)
   - **This repo (AiCan_2.0) is the canonical runtime**

---

## 2. Codebase Structure Validation

### ✅ Confirmed Canonical Runtime

**This repository (`AiCan_2.0`) is the authoritative agent runtime:**

```
AiCan_2.0/
├── aican/                      # Main package (canonical runtime)
│   ├── agents/                 # 60+ agent implementations
│   │   ├── base.py
│   │   ├── product_agent_h59.py
│   │   ├── gmail_product_agent.py
│   │   ├── deployment_agent.py
│   │   ├── code_review_agent_h58.py
│   │   └── ... (60+ more)
│   ├── mlops/                  # MLOps infrastructure
│   ├── evaluation/             # Agent eval framework
│   ├── monitoring/             # Observability
│   ├── orchestration/          # Job orchestration
│   ├── security/               # Security controls
│   └── workflows/              # Workflow definitions
├── eval/                       # NEW: Evaluation test cases
│   └── sample_tasks.jsonl      # JSONL eval dataset
├── .github/workflows/          # NEW: CI/CD automation
│   └── agent-ci-eval.yml       # Test + eval pipeline
├── pyproject.toml              # Package definition
└── docs/                       # Documentation
    └── GITHUB_INTEGRATION_BLUEPRINT.md  # This document
```

### ⚠️ Sprawl to Address

**Redundant agent locations (consolidation needed):**
- `agents/` (top-level) - only `base.py` and `product_agent/`
- `.aican/agents/` - unclear purpose
- `DevAge/agents/` - development artifacts
- `DevAge/aican/` - development copy

**Action:** Gradual migration to `aican/agents/` as single source of truth.

---

## 3. KEEP / INTEGRATE / OMIT Framework

### 3.1. Agent Runtime & Core Framework

**Current repos identified:**
- `AiCan` (legacy)
- `AiCan2.0_AgentFramework` (this repo)
- `AiCan_Fly` (deployment templates)
- `aican-fly-agents` (fly.io configs)

**Decision:**

| Action | What | Why |
|--------|------|-----|
| **KEEP** | `AiCan2.0_AgentFramework` (this repo) as canonical runtime | Contains comprehensive agent infrastructure + MLOps |
| **INTEGRATE** | Migrate runtime logic from `AiCan` (legacy) into this repo | Single source of truth prevents divergence |
| **INTEGRATE** | Use `AiCan_Fly` / `aican-fly-agents` for deployment configs only | Infrastructure-as-code, not runtime logic |
| **OMIT** | Multiple parallel "core frameworks" | Causes 16.4% redundancy, divergent guardrails |

---

### 3.2. Product / Experience Repos

**Identified products:**
- `AiCan_Read`, `AiCan_Read_v2` (research agent)
- `AiOke`, `aioke-karaoke-app` (karaoke)
- `AiGen` (generation)
- `iCanBonsai` (bonsai tooling)
- `AiCanJam`, `Binh_XS`, `Black_Jack` (games/experiments)

**Decision:**

| Action | What | Why |
|--------|------|-----|
| **KEEP** | Separate product repos for distinct user-facing apps | Clear separation of concerns |
| **INTEGRATE** | Each product depends on `aican` package via: | Prevents code duplication |
|  | - Internal PyPI package (preferred) |  |
|  | - Git submodule (acceptable) |  |
|  | - Shared monorepo directory (if consolidating) |  |
| **OMIT** | Copy-pasting `aican/` core into product repos | Re-creates redundancy problem × N |

**Pattern:** Products define UI + product-specific configs; runtime lives in one place.

---

### 3.3. Infra / Utilities

**Repos:**
- `circuit-breaker-library`
- `gemini-storybook-extractor`
- `ag06_mixer`
- `dotfiles`

**Decision:**

| Action | What | Why |
|--------|------|-----|
| **KEEP** | As separate packages with semantic versioning | Reusable, well-scoped libraries |
| **INTEGRATE** | Declare as dependencies in `pyproject.toml` | Clear dependency graph |
| **OMIT** | Embedding copies in multiple repos | Use package management instead |

---

## 4. GitHub Integration Layers

### 4.1. Event Layer (Triggers for Agents)

**What GitHub does well:**
- Webhooks: `push`, `pull_request`, `issue`, `release`, `workflow_run`
- Scheduled: GitHub Actions `cron`

**Integration Pattern:**

```mermaid
graph LR
    A[GitHub Event] -->|webhook| B[AiCan Ingress /api/events/github]
    B --> C{Event Type}
    C -->|PR opened| D[Code Review Agent]
    C -->|Issue labeled aican-dev| E[Dev Agent]
    C -->|Release published| F[Deployment Agent]
    D --> G[Post PR comment]
    E --> H[Create branch + PR]
    F --> I[Trigger eval + deploy]
```

**Implementation:**

| Action | How | Safety |
|--------|-----|--------|
| **INTEGRATE** | Webhook → AiCan endpoint `/api/events/github` | Signature verification required |
| **KEEP** | GitHub as event source for dev/release flows | Not for product events (use app webhooks) |
| **OMIT** | GitHub webhooks for runtime app events | E.g., "new customer" should come from your app |

**Code Location:** `aican/integrations/github_webhook_handler.py` (to be created)

---

### 4.2. Code-Change Layer (Dev Agents)

**Available dev agents:**
- GitHub Copilot coding agents
- Cursor
- Jules (Ultra/Pro)
- AiCan's own Dev agent (xAI Grok / Claude / Gemini)

**Adversarial Reality:** Using all uncoordinated = chaos (conflicting PRs, style drift, broken builds)

**Safe Pattern:**

```
1. Issue created with label `aican-dev`
   ↓
2. AiCan Dev Agent reads issue via GitHub API
   ↓
3. Agent analyzes codebase, proposes changes
   ↓
4. Agent creates branch: agent/<agent_name>/<short_desc>
   ↓
5. Agent opens PR with:
   - Description of intent
   - Risk assessment
   - List of touched files
   ↓
6. GitHub Actions runs:
   - Tests (pytest)
   - Linting (ruff)
   - Security (bandit, pip-audit)
   - Evals (if labeled `aican-eval`)
   ↓
7. Human reviews + merges (NEVER auto-merge to main)
```

**Guardrails (Mandatory):**

| Rule | Enforcement |
|------|-------------|
| Agents NEVER push to `main` directly | Branch protection rules required |
| All agent changes via PR | GitHub API enforces PR creation |
| CI must pass before merge | GitHub required checks |
| Human approval required | CODEOWNERS or protected branch rules |

**Implementation:**
- **Workflow:** `.github/workflows/agent-ci-eval.yml` (created in this PR)
- **Agent:** `aican/agents/autonomous_code_improver.py` (exists) + GitHub API integration

---

### 4.3. MLOps Layer (Evals, Guardrails, Metrics)

**What GitHub handles:**

| GitHub's Role | What to Store | What NOT to Store |
|---------------|---------------|-------------------|
| **Config & Tests** | Eval test cases (JSONL), expected outputs | Raw metrics, billions of logs |
| **CI/CD Executor** | Run evals on PRs, surface summaries | Production runtime metrics |
| **Result Summaries** | Pass/fail, coverage %, warnings | Detailed token usage, latencies |

**Storage Split:**

```
GitHub:
  - eval/sample_tasks.jsonl        # Test cases
  - .github/workflows/              # CI/CD definitions
  - PR comments                     # Summary results

Your Infrastructure:
  - PostgreSQL / BigQuery           # Job logs, metrics
  - Prometheus / Grafana            # Real-time monitoring
  - S3 / GCS                        # Model artifacts, outputs
```

**Eval Workflow (Created in this PR):**

File: `.github/workflows/agent-ci-eval.yml`

```yaml
# Triggers on PRs + pushes to main/claude/** branches
# Steps:
1. Run ruff, mypy (code quality)
2. Run pytest with coverage
3. If PR labeled `aican-eval`: run agent eval tasks
4. Run bandit, pip-audit (security)
5. Post summary comment to PR
```

**Eval Dataset (Created):**

File: `eval/sample_tasks.jsonl`

```jsonl
{"id": "product-summary-001", "agent": "product_agent_h59", ...}
{"id": "gmail-agent-001", "agent": "gmail_product_agent", ...}
...
```

**Next Step:** Implement `aican/evaluation/run_eval.py` that:
1. Loads tasks from JSONL
2. Instantiates agents by name (using `aican/agents/registry.py`)
3. Runs `agent.execute(task.input)`
4. Validates outputs against `expected` criteria
5. Reports metrics (pass/fail, accuracy proxies)

---

## 5. Consolidated K/I/O Decisions

### ✅ KEEP

- **Multi-repo structure** for distinct products (AiCan_Read, iCanBonsai, AiOke)
- **This repo as canonical runtime** (`aican/` package)
- **GitHub Actions** as CI/CD engine
- **Dev-time agents** (Copilot, Cursor, Jules) as helpers, not orchestrators

### 🔗 INTEGRATE

- **Agent Runtime ↔ GitHub:**
  - Webhooks: GitHub → AiCan (`/api/events/github`)
  - GitHub API: AiCan → PRs, comments, issues
- **Standard patterns across repos:**
  - `.github/workflows/test.yml` (unit tests)
  - `.github/workflows/eval.yml` (agent evals)
  - Labels: `aican-dev`, `aican-eval`, `aican-agent`
- **H62 Pruning:**
  - Redundancy metrics → targeted refactor issues
  - Copilot/Cursor/Jules handle edits via PRs

### ❌ OMIT

- **Multiple "core framework" repos** in active parallel use
- **Direct agent writes to `main`** (always via PR + CI)
- **GitHub as primary MLOps store** (use for config/tests, not telemetry)

---

## 6. Implementation Checklist

### Phase 1: Foundation (This PR)

- [x] Create `eval/` directory with sample test cases
- [x] Create `.github/workflows/agent-ci-eval.yml`
- [x] Document K/I/O decisions in this blueprint
- [ ] **Manual:** Create GitHub labels (requires repo admin):
  - `aican-dev` (color: #0e8a16, desc: "Changes proposed by AiCan Dev Agents")
  - `aican-eval` (color: #0366d6, desc: "PRs triggering agent evals")
  - `aican-agent` (color: #d73a4a, desc: "Agent-generated PR")

### Phase 2: Eval Infrastructure

- [ ] Implement `aican/evaluation/run_eval.py`:
  - Load tasks from JSONL
  - Use `aican/agents/registry.py` to instantiate agents
  - Execute tasks, validate outputs
  - Report metrics (JSON + human-readable)
- [ ] Extend eval dataset with real-world scenarios
- [ ] Add agent-specific eval suites (per-agent JSONL files)

### Phase 3: GitHub API Integration

- [ ] Implement `aican/integrations/github_webhook_handler.py`:
  - Verify webhook signatures (HMAC SHA256)
  - Parse events (PR, issue, release)
  - Route to appropriate agents
- [ ] Extend `aican/agents/autonomous_code_improver.py`:
  - Read issues labeled `aican-dev`
  - Create branches, open PRs via GitHub API
  - Post progress updates as comments
- [ ] Implement `aican/integrations/github_api_client.py`:
  - Authenticated GitHub API calls
  - Rate limiting, retries
  - PR creation, labeling, commenting

### Phase 4: Guardrails & Safety

- [ ] **GitHub branch protection** for `main`:
  - Require PR reviews (1+ approvals)
  - Require status checks (CI must pass)
  - No force pushes, no deletions
- [ ] **CODEOWNERS file** for critical paths:
  - `aican/agents/` → require specific reviewers
  - `aican/security/` → security team approval
  - `.github/workflows/` → platform team approval
- [ ] **Agent PR templates** in `aican/integrations/`:
  - Risk assessment (low/medium/high)
  - Blast radius analysis
  - Rollback plan
- [ ] **Circuit breakers** in webhook handler:
  - Rate limit: max N PRs per hour per agent
  - Kill switch: disable agent-generated PRs if error rate > threshold

### Phase 5: Multi-Repo Consolidation (H62)

- [ ] Audit code duplication across repos:
  - Run `aican/agents/intelligent_agent_consolidator.py`
  - Generate redundancy report (K/I/O classification)
- [ ] Create GitHub issues for refactoring:
  - Label: `h62-consolidation`, `aican-dev`
  - Auto-assign to dev agents
- [ ] Migrate logic from legacy `AiCan` repo:
  - Identify unique functionality
  - Port to `aican/` package
  - Deprecate old repo (archive after migration)
- [ ] Establish `aican` as internal package:
  - Publish to internal PyPI or use git+ssh URLs
  - Update product repos to depend on it
  - Remove embedded copies

---

## 7. Guardrails & Safety Protocols

### 7.1. Agent Authority Limits

| What Agents CAN Do | What Agents CANNOT Do |
|--------------------|----------------------|
| ✅ Create branches (prefix: `agent/`) | ❌ Push to `main` directly |
| ✅ Open PRs with clear descriptions | ❌ Merge PRs without human approval |
| ✅ Post comments, updates | ❌ Delete branches, force push |
| ✅ Label PRs (`aican-agent`) | ❌ Modify GitHub settings, webhooks |
| ✅ Trigger eval workflows | ❌ Bypass CI checks |

### 7.2. PR Review Requirements

**For agent-generated PRs (`aican-agent` label):**

1. **Automated Checks (Required):**
   - ✅ All tests pass (`pytest`)
   - ✅ Code quality passes (`ruff`, `mypy`)
   - ✅ Security audit passes (`bandit`, `pip-audit`)
   - ✅ Coverage ≥ 60% maintained

2. **Human Review (Required):**
   - **Low risk:** 1 approval from any maintainer
   - **Medium risk:** 1 approval + platform team notification
   - **High risk:** 2 approvals + security team review

3. **Risk Classification:**
   - **Low:** Docs, tests, refactoring (no behavior change)
   - **Medium:** New features, dependency updates, schema changes
   - **High:** Security code, authentication, data access, production configs

### 7.3. Circuit Breakers

**Webhook Handler Limits:**

```python
# aican/integrations/github_webhook_handler.py
CIRCUIT_BREAKER_CONFIG = {
    "max_prs_per_hour": 10,           # Per agent
    "max_events_per_minute": 100,     # Total
    "error_rate_threshold": 0.15,     # 15% failure → disable
    "kill_switch_env_var": "AICAN_GITHUB_ENABLED",
}
```

**Agent PR Limits:**

```python
# aican/agents/autonomous_code_improver.py
PR_GUARDRAILS = {
    "max_files_changed": 50,          # Flag if exceeded
    "max_lines_changed": 2000,        # Flag if exceeded
    "require_tests": True,            # Must include test changes
    "require_documentation": True,    # For new features
}
```

---

## 8. Usage Guide

### 8.1. For Developers: Triggering Agent Dev Work

**Via GitHub Issues:**

1. Create issue: "Refactor email_agent.py to use async/await"
2. Add label: `aican-dev`
3. AiCan Dev Agent:
   - Reads issue via webhook
   - Analyzes `aican/agents/email_agent.py`
   - Creates branch: `agent/autonomous_code_improver/async-email-agent`
   - Opens PR with refactored code
   - Adds tests, updates docs
4. Review PR, provide feedback in comments
5. Agent iterates based on feedback
6. Human approves + merges

### 8.2. For Agents: Opening PRs

**Template (`aican/integrations/pr_template.py`):**

```python
from aican.integrations.github_api_client import GitHubClient

async def open_agent_pr(
    branch: str,
    title: str,
    changes: dict[str, str],  # file_path -> new_content
    risk_level: str,  # "low" | "medium" | "high"
):
    gh = GitHubClient()

    # Create branch
    await gh.create_branch(branch, base="main")

    # Commit changes
    for file_path, content in changes.items():
        await gh.update_file(branch, file_path, content)

    # Open PR
    pr = await gh.create_pr(
        title=title,
        branch=branch,
        base="main",
        body=generate_pr_body(changes, risk_level),
        labels=["aican-agent", f"risk-{risk_level}", "aican-eval"],
    )

    return pr
```

### 8.3. For Evaluators: Running Evals

**Locally:**

```bash
# Install package
pip install -e .[dev]

# Run eval on specific agent
python -m aican.evaluation.run_eval \
  --dataset eval/sample_tasks.jsonl \
  --agent product_agent_h59

# Run all eval tasks
python -m aican.evaluation.run_eval \
  --dataset eval/sample_tasks.jsonl \
  --output eval_results.json
```

**In CI (automatic):**

1. Open PR
2. Add label: `aican-eval`
3. GitHub Actions triggers eval workflow
4. Results posted as PR comment

**Expected Output:**

```
Agent Evaluation Results
========================

Dataset: eval/sample_tasks.jsonl (5 tasks)

Results:
  ✅ product-summary-001: PASS (output contains required fields)
  ✅ gmail-agent-001: PASS (emails fetched successfully)
  ❌ deployment-monitor-001: FAIL (missing 'uptime' field)
  ✅ code-review-001: PASS (analysis provided)
  ✅ autonomous-improver-001: PASS (coverage improved)

Summary: 4/5 passed (80.0%)
```

---

## 9. Anti-Patterns to Avoid

### ❌ What NOT to Do

1. **Letting agents push to `main`**
   - **Why bad:** Bypasses review, breaks builds, creates outages
   - **Instead:** Always via PR + human approval

2. **Using GitHub as telemetry store**
   - **Why bad:** Not designed for high-volume metrics, query performance
   - **Instead:** Use PostgreSQL/BigQuery for logs, Prometheus for metrics

3. **Auto-merging agent PRs**
   - **Why bad:** Agents can be wrong, hallucinate, introduce bugs
   - **Instead:** Require human review for ALL agent PRs

4. **Trusting status files over system commands**
   - **Why bad:** Historical lesson from CLAUDE.md (claimed 100%, was 25%)
   - **Instead:** Verify with `ps aux`, API calls, actual execution tests

5. **Copy-pasting runtime logic into product repos**
   - **Why bad:** Re-creates 16.4% redundancy problem
   - **Instead:** Use `aican` package as dependency

---

## 10. Success Metrics

### 10.1. Integration Health

| Metric | Target | How to Measure |
|--------|--------|----------------|
| Agent PR acceptance rate | ≥ 70% | # merged / # opened |
| CI pass rate on agent PRs | ≥ 90% | GitHub Actions success rate |
| Mean time to merge (agent PRs) | ≤ 24 hours | PR created → merged timestamp |
| Agent-triggered incidents | 0 per week | Rollback count, outage reports |

### 10.2. Code Quality

| Metric | Target | How to Measure |
|--------|--------|----------------|
| Test coverage | ≥ 60% | `pytest --cov` |
| Duplicate code | ≤ 10% | Consolidation audit (H62) |
| Security findings | 0 critical | `bandit`, `pip-audit` |
| Type coverage | ≥ 80% | `mypy` strict mode |

### 10.3. Eval Performance

| Metric | Target | How to Measure |
|--------|--------|----------------|
| Eval task pass rate | ≥ 85% | `eval/sample_tasks.jsonl` results |
| Agent accuracy (NNP) | ≥ 0.70 | Statistical validation (n ≥ 30) |
| False positive rate | ≤ 5% | Manual review of agent outputs |
| Eval execution time | ≤ 5 min | CI workflow duration |

---

## 11. Next Steps

### Immediate (This PR)

1. **Review this blueprint** - ensure alignment with team
2. **Merge PR** to `main` (or target branch)
3. **Create GitHub labels** manually (requires admin):
   - `aican-dev`, `aican-eval`, `aican-agent`
4. **Set up branch protection** on `main`

### Short-term (Next Sprint)

1. **Implement eval runner** (`aican/evaluation/run_eval.py`)
2. **Test CI workflow** on a sample PR
3. **Set up webhook** endpoint (`/api/events/github`)
4. **Create first agent-generated PR** as proof-of-concept

### Mid-term (Next Month)

1. **Extend eval dataset** with real production scenarios
2. **Implement GitHub API client** for agent PR creation
3. **Deploy webhook handler** to staging environment
4. **Run H62 consolidation** audit across repos

### Long-term (Next Quarter)

1. **Publish `aican` package** to internal PyPI
2. **Migrate product repos** to depend on it
3. **Archive legacy repos** (`AiCan`, old experiments)
4. **Achieve ≥ 85% eval pass rate** on all agents

---

## 12. References

### Internal Documents

- `CLAUDE.md` - Anti-hallucination protocols, historical lessons
- `.claude/CLAUDE.md` - SOP v25.2, CONTEXT framework, F²S² principles
- `.claude/commands/bus.md` - Agent coordination bus (Issue #216)
- `aican/agents/README_AGENTIC_SYSTEM.md` - Agent architecture

### Code Locations

- **Agent runtime:** `aican/` package
- **Agent implementations:** `aican/agents/`
- **Eval framework:** `aican/evaluation/`
- **MLOps:** `aican/mlops/`, `aican/monitoring/`
- **Orchestration:** `aican/orchestration/`, `aican/orchestrator/`

### External Resources

- [GitHub Apps API](https://docs.github.com/en/apps)
- [GitHub Actions Workflow Syntax](https://docs.github.com/en/actions/reference/workflow-syntax-for-github-actions)
- [Webhooks Documentation](https://docs.github.com/en/webhooks)

---

## Appendix A: Decision Log

| Date | Decision | Rationale | Authority |
|------|----------|-----------|-----------|
| 2025-11-15 | This repo (`AiCan_2.0`) is canonical runtime | Contains comprehensive agent infra + MLOps | Architectural analysis |
| 2025-11-15 | Agents never push to `main` directly | Safety: prevent outages, enable review | SOP v25.2 guardrails |
| 2025-11-15 | GitHub for config/tests, not raw metrics | GitHub not optimized for high-volume data | F²S² scalability |
| 2025-11-15 | K/I/O framework for multi-repo consolidation | Systematic reduction of 16.4% redundancy | H62 protocol |

---

## Appendix B: Contact & Escalation

**For Questions:**
- Blueprint questions → Create issue with label `docs-question`
- Implementation blockers → Create issue with label `blocked`
- Security concerns → Label `security`, tag security team

**For Changes to This Blueprint:**
- Minor clarifications → PR with label `docs-update`
- Architectural changes → RFC issue, requires approval from platform team
- Emergency changes → Incident response protocol (SOP v25.2 § 3.2)

---

**End of Blueprint**
