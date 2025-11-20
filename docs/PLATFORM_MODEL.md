# AiCan 2.0 Platform Model

**Version**: 1.0
**Status**: Active
**Last Updated**: 2025-11-15T06:50:00Z

---

## Overview

**AiCan 2.0** is the canonical developer platform for building and operating high-autonomy AI agents with zero regression.

It consists of three layers:

1. **DevApp** – Build applications & UX that call agents
2. **DevAge** – Define, experiment on, and deploy AI agents
3. **Infra** – Guardrails, bus, evaluation, and operations

```
┌─────────────────────────────────────────────────────┐
│               AiCan_2.0 (Canonical Repo)            │
├─────────────────────────────────────────────────────┤
│                    DevApp Layer                      │
│   (User-Facing Apps, Dashboards, CLI, Integration) │
├─────────────────────────────────────────────────────┤
│                    DevAge Layer                      │
│   (Agent Specs, Prompts, Experiments, Evaluation)   │
├─────────────────────────────────────────────────────┤
│     Infra (Bus v3, Guards, Metrics, Validation)     │
└─────────────────────────────────────────────────────┘
```

---

## Layer 1: DevApp (Applications)

**Purpose**: User-facing surfaces that consume **promoted** agents.

**Responsibility**:
- Build features (routing, UX, flows)
- Call agents via stable APIs / SDK
- Log results for metrics
- Handle errors gracefully

**What DevApp Can Do**:
- Read from DevAge configs (which agents are promoted)
- Call agent endpoints / services
- Store user data, preferences, conversation history
- Generate reports, dashboards

**What DevApp CANNOT Do**:
- Mutate DevAge agent definitions
- Run unpromoted (experimental) agents in production
- Bypass governance checks
- Make infra changes directly

**Folder Structure**:

```
DevApp/
├── README.md
│   └── "DevApp is for building applications that call agents.
│      Only use PROMOTED agents from DevAge."
├── config/
│   └── agents.yaml
│       └── "promoted_agents":
│           - name: "Boss Agent"
│             endpoint: "https://aican-api.run.app/agents/boss"
│             status: "promoted"
│           - name: "Growth Agent"
│             status: "promoted"
├── apps/
│   ├── cli/
│   │   └── main.ts
│   ├── dashboard/
│   │   └── index.tsx
│   └── api/
│       └── integrations.ts
└── tests/
    └── agent-integration.test.ts
```

**Key File: `DevApp/config/agents.yaml`**

This file is the **contract** between DevApp and DevAge:

```yaml
promoted_agents:
  - id: "boss-agent"
    name: "Boss Agent"
    version: "v1.2.3"
    endpoint: "https://aican-api.run.app/agents/boss"
    status: "promoted"
    context: "Strategic planning & priority setting"
    max_concurrency: 1

  - id: "growth-agent"
    name: "Growth Agent"
    version: "v2.1.0"
    endpoint: "https://aican-api.run.app/agents/growth"
    status: "promoted"
    context: "Sales, marketing, content automation"
    max_concurrency: 5

  - id: "dev-agent"
    name: "Development Agent"
    version: "v1.5.1"
    endpoint: "https://aican-api.run.app/agents/dev"
    status: "promoted"
    context: "Code generation, refactoring, testing"
    max_concurrency: 3

# Staging/experimental agents are NOT listed here
# DevApp must never call unpromoted agents
```

---

## Layer 2: DevAge (Agents & Experiments)

**Purpose**: Define, experiment on, and promote AI agents.

**Responsibility**:
- Store agent definitions (prompts, tools, config)
- Run experiments (A/B test, golden dataset validation)
- Evaluate agents before promotion
- Document playbooks and procedures

**What DevAge Can Do**:
- Create new agent variants
- Define experiments
- Run evaluation pipelines
- Update experiment metrics
- Request promotion (but requires human approval)

**What DevAge CANNOT Do**:
- Directly push agents to production
- Make infra changes
- Consume unpromoted agents in DevApp

**Folder Structure**:

```
DevAge/
├── README.md
│   └── "DevAge defines agents & experiments.
│      Agents are promoted only after evaluation passes."
├── agents/
│   ├── boss-agent.yaml
│   │   ├── name: "Boss Agent"
│   │   ├── version: "v1.2.3"
│   │   ├── status: "promoted"
│   │   ├── system_prompt: |
│   │   │   "You are the boss agent. Your job is..."
│   │   ├── tools:
│   │   │   - read_notion
│   │   │   - update_priorities
│   │   └── guardrails:
│   │       - max_monthly_budget: 5000
│   │       - requires_human_approval: ["major_strategy_changes"]
│   │
│   ├── growth-agent.yaml
│   │   ├── status: "promoted"
│   │   └── ...
│   │
│   └── experimental/
│       └── growth-v3-multithread.yaml
│           └── status: "experimental"
│
├── prompts/
│   ├── boss-system.txt
│   ├── growth-email-sequence.txt
│   └── dev-code-review.txt
│
├── experiments/
│   ├── growth-v2-vs-v3/
│   │   ├── config.yaml
│   │   │   ├── hypothesis: "Threading increases email open rate by 15%"
│   │   │   ├── variant_a: "growth-agent v2.0"
│   │   │   ├── variant_b: "growth-agent v3.0"
│   │   │   ├── metric: "email_open_rate"
│   │   │   ├── sample_size: 1000
│   │   │   └── duration: "1 week"
│   │   └── results.json
│   │       ├── variant_a_mean: 0.22
│   │       ├── variant_b_mean: 0.31
│   │       ├── p_value: 0.018
│   │       ├── effect_size: 0.15
│   │       └── recommendation: "PROMOTE variant_b"
│   │
│   └── dev-agent-refactor/
│       └── config.yaml
│
├── eval/
│   ├── golden_datasets/
│   │   ├── growth-emails.json
│   │   │   └── [{input, expected_output, metric}]
│   │   └── dev-code-reviews.json
│   │
│   ├── validators/
│   │   ├── tone-validator.py
│   │   └── correctness-validator.py
│   │
│   └── run_evaluation.sh
│       └── "Test all agents on golden datasets"
│
├── archive/
│   ├── NOTES.md
│   │   └── "Historical decisions, failed experiments, research"
│   └── deprecated-prompts/
│       └── "old versions kept for reference"
│
└── promotion_checklist.md
    └── "Before promoting an agent:
       1. Passes all golden datasets
       2. p-value < 0.05 (if A/B tested)
       3. No regressions vs baseline
       4. Documented and peer-reviewed
       5. Human approval from tech lead"
```

**Key Files**:

### `DevAge/agents/[agent-name].yaml`

```yaml
name: "Growth Agent"
version: "v2.1.0"
status: "promoted"  # or "experimental" or "archived"
description: "Handles sales outreach, content creation, and email campaigns"

system_prompt: |
  You are the Growth Agent for AiCan.
  Your role is to:
  1. Draft personalized outreach sequences
  2. Create marketing content
  3. Manage lead intelligence

  Constraints:
  - Never send emails directly (only draft)
  - Never commit to timelines without human approval

tools:
  - type: "web_scraper"
    endpoint: "https://aican-api.run.app/tools/scrape"
    permissions: ["read_only"]

  - type: "notion"
    workspace: "AiCan Growth"
    permissions: ["read", "write"]

  - type: "email_draft"
    permissions: ["draft_only"]

guardrails:
  max_api_calls_per_day: 100
  requires_human_approval_for:
    - "campaigns > $1000 spend"
    - "new audience segments"
  timeout_seconds: 60

evaluation:
  golden_dataset: "DevAge/eval/golden_datasets/growth-emails.json"
  passing_criteria:
    - "tone_matches_brand: true"
    - "personalization_score: >= 0.85"
    - "relevance_score: >= 0.80"

metadata:
  created_by: "claude-code"
  created_at: "2025-11-15T06:50:00Z"
  promoted_at: "2025-11-14T04:00:00Z"
  last_modified: "2025-11-15T06:50:00Z"
```

### `DevAge/experiments/[experiment-name]/config.yaml`

```yaml
hypothesis: |
  Multithreaded email sequences (variant B)
  increase open rates by 15% compared to
  single-thread sequences (variant A).

experiment_id: "growth-v2-vs-v3-001"
created_at: "2025-11-10T00:00:00Z"

variant_a:
  agent: "growth-agent"
  version: "v2.0"
  traffic_split: 0.5

variant_b:
  agent: "growth-agent"
  version: "v3.0-multithread"
  traffic_split: 0.5

metric: "email_open_rate"
sample_size: 1000

success_criteria:
  min_effect_size: 0.10
  max_p_value: 0.05
  min_sample_size: 1000

duration_days: 7
status: "completed"

results:
  variant_a:
    mean: 0.22
    std_dev: 0.08
    n: 500
  variant_b:
    mean: 0.31
    std_dev: 0.09
    n: 500

  statistical_test:
    test_type: "two_sample_ttest"
    p_value: 0.018
    effect_size: 0.15

  recommendation: "PROMOTE variant_b"
  confidence: "HIGH"
```

---

## Layer 3: Infra & Guardrails

**Purpose**: Enforce safety, validate messages, evaluate agents.

**Components**:

### 3.1 Bus v3 Schema (Coordination)

Located: `src/coordination/schema.ts`

All agent-to-agent and agent-to-human messages must:
- Conform to v3 schema
- Include idempotency key (for directives)
- Reference pointers (not raw payloads)
- Have priority (P0/P1/P2/P3)

### 3.2 Precondition Guards

Before any git/GitHub/GCP operation:

1. **Repo identity**: `git remote get-url origin` must be `https://github.com/A-iCan/AiCan_2.0.git`
2. **Working directory**: must contain `AiCan_2.0`
3. **Branch existence**: `git rev-parse --verify "$BRANCH"` must succeed
4. **CI/CD checks**: no destructive ops without explicit DIRECTIVE + idempotency key

**Location**: `src/coordination/guards.ts` (to be created)

### 3.3 Experiment Validator

CI step that validates DevAge configs:

```bash
# Before any merge to main:
./scripts/validate_experiments.sh

# Checks:
# - All agent configs have valid schema
# - All experiments have >= sample_size 30
# - No status: "promoted" without evaluation data
# - Unique version numbers
```

### 3.4 Evaluation Runner

Script to validate promoted agents:

```bash
./scripts/run_evaluation.sh --agent=growth-agent --golden_dataset=emails

# Runs agent on golden dataset
# Compares outputs vs expected
# Reports scores
# Blocks promotion if score < threshold
```

---

## Cross-Layer Contracts

### DevApp → DevAge

**What DevApp needs**:
- List of promoted agents
- Agent endpoint URLs
- Max concurrency limits
- Tool permissions

**Where**: `DevApp/config/agents.yaml`

**Guarantee**: Only agents in this file are used in production.

### DevAge → DevApp

**What DevAge provides**:
- Agent specs (prompts, tools, guardrails)
- Experiment results
- Evaluation metrics

**Where**: `DevAge/agents/*.yaml` and `DevAge/experiments/*/results.json`

**Guarantee**: Agents are promoted only after passing evaluation.

### DevApp/DevAge → Infra

**What they both use**:
- Bus v3 schema for messages
- Precondition guards before actions
- Idempotency keys for directives

**Where**: `src/coordination/schema.ts`, guards, validators

**Guarantee**: No action bypasses these checks.

---

## Governance Rules

### Rule 1: Only Promoted Agents in Production

```
if (agent.status !== "promoted") {
  throw Error("Cannot use experimental agent in DevApp");
}
```

Enforced by: `DevApp/config/agents.yaml` validator

### Rule 2: Experiments Must Have Data

```
if (agent.status === "promoted" && !agent.evaluation.results) {
  throw Error("Promoted agent must have evaluation results");
}
```

Enforced by: CI step `validate_experiments.sh`

### Rule 3: Destructive Operations Require Directive

Before `git reset --hard`, `git push --force`, or `gcloud deploy` without approval:

```
if (operation.destructive && !directive.idempotency_key) {
  throw Error("Destructive operation requires v3 DIRECTIVE with idempotency_key");
}
```

Enforced by: Precondition guards in every infra agent

### Rule 4: Changes Belong in This Repo Only

```
if (!process.cwd().includes("AiCan_2.0")) {
  throw Error("All agent config must live in AiCan_2.0 repo");
}
```

Enforced by: Precondition checks before any git operation

---

## Folder Structure (Complete)

```
AiCan_2.0/
├── DevApp/
│   ├── README.md
│   ├── config/
│   │   └── agents.yaml (promoted agents only)
│   ├── apps/
│   │   ├── cli/
│   │   ├── dashboard/
│   │   └── api/
│   └── tests/
│
├── DevAge/
│   ├── README.md
│   ├── agents/
│   │   ├── boss-agent.yaml
│   │   ├── growth-agent.yaml
│   │   ├── dev-agent.yaml
│   │   ├── ops-agent.yaml
│   │   ├── pm-agent.yaml
│   │   └── experimental/
│   ├── prompts/
│   ├── experiments/
│   │   ├── [experiment-name]/
│   │   │   ├── config.yaml
│   │   │   └── results.json
│   │   └── README.md
│   ├── eval/
│   │   ├── golden_datasets/
│   │   ├── validators/
│   │   └── run_evaluation.sh
│   ├── archive/
│   │   └── NOTES.md (research, historical decisions)
│   └── promotion_checklist.md
│
├── src/
│   ├── coordination/
│   │   ├── schema.ts (Bus v3)
│   │   ├── guards.ts (precondition checks) [new]
│   │   └── validator.ts
│   ├── common/
│   └── ...
│
├── docs/
│   ├── PLATFORM_MODEL.md (this file)
│   ├── BUS_V3_SCHEMA.md
│   ├── GUARDRAILS.md [new]
│   └── ...
│
├── scripts/
│   ├── validate_experiments.sh [new]
│   ├── run_evaluation.sh [new]
│   └── ...
│
└── .github/workflows/
    ├── ci.yml
    │   └── Includes: validate_experiments
    └── ...
```

---

## Next Steps

1. **Create folders** (`DevApp/`, `DevApp/config/`, `DevAge/agents/`, etc.)
2. **Write README.md files** in each layer
3. **Create starter agent configs** (boss, growth, dev, ops, pm)
4. **Implement guardrails** (`guards.ts`)
5. **Add CI validator** (`validate_experiments.sh`)
6. **Document promotion checklist** (what must pass before an agent goes to production)

---

## References

- **Bus v3 Schema**: `docs/BUS_V3_SCHEMA.md`
- **Guardrails Details**: `docs/GUARDRAILS.md` (to be created)
- **Agent Specs**: `docs/AGENT_SPECS.md` (to be created)
