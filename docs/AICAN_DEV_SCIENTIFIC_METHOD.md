# AiCan Dev Scientific Method (v1)

> Goal: Rapid, AI-speed experimentation with **0 regression** by enforcing
> that every meaningful platform change is tied to a clear hypothesis,
> experiment design, measurement plan, and guardrails.

## 1. Core Objects
> **Goal:** Rapid, AI-speed experimentation with **0 regression** by enforcing
> that every meaningful platform change is tied to a clear hypothesis,
> experiment design, measurement plan, and guardrails.

**Version:** 1.0.0
**Last Updated:** 2025-11-15
**Authority:** SOP v25.1 | PLATFORM_MODEL.md | PRECONDITION_GUARDS.md

We use four primary object types:

- **HXX – Hypothesis**
- **EXX – Experiment**
- **MXX – Measurement**
- **GXX – Guardrail** (logical; enforced via AiDSM + CI)

### 1.1. Hypothesis (HXX)

Location: `docs/hypotheses/HXX_<slug>.md`

Minimum fields:
AiCan Dev Scientific Method (AiDSM) provides a disciplined framework for platform evolution through hypothesis-driven development. By enforcing clear structure around **Hypotheses**, **Experiments**, **Measurements**, and **Guardrails**, we achieve rapid innovation while maintaining zero regression in production.

---

## 1. Core Objects

We use four primary object types:

- **HXX – Hypothesis**
- **EXX – Experiment**
- **MXX – Measurement**
- **GXX – Guardrail** (logical; enforced via AiDSM + CI)

### 1.1. Hypothesis (HXX)

**Location:** `docs/hypotheses/HXX_<slug>.md`

**Fields (minimum):**

- `HID`: e.g. `H58`
- `Title`
- `Problem`
- `Proposed change`
- `Target surface`: one of `DevApp`, `DevAge`, `Read`, `Monetization`, `Platform`
- `Expected signal`: what metric should move (direction + magnitude)
- `Risk / regression concerns`
- `Guardrail owner`: human or agent primarily responsible

### 1.2. Experiment (EXX)

Location: `DevAge/experiments/HXX/HXX-EXY.yaml`

Minimum fields:
**Example:**

```markdown
# H58: AI Code Review Agent for DevAge

**HID:** H58
**Target Surface:** DevAge
**Problem:** Code review bottlenecks delay feature velocity by 30%
**Proposed Change:** Deploy autonomous code review agent with quality gates
**Expected Signal:** +40% review completion rate, <5% false positive rate
**Risk:** Over-automation may miss nuanced issues
**Guardrail Owner:** DevAge Platform Team
```

### 1.2. Experiment (EXX)

**Location:** `DevAge/experiments/HXX/HXX-EXY.yaml`

**Fields (minimum):**

- `hypothesis_id`: `H58`
- `experiment_id`: `H58-EX1`
- `variant_definition`: control vs treatment(s)
- `traffic_policy`: who sees what (percentages, cohorts)
- `runtime_agents`: which agents are in the loop
- `fallback_strategy`: what happens if things go wrong

### 1.3. Measurement (MXX)

Location: `docs/metrics/HXX_METRICS.md` (or YAML equivalent)

Minimum fields:
**Example:**

```yaml
hypothesis_id: H58
experiment_id: H58-EX1
variant_definition:
  control: manual_review_only
  treatment_a: ai_review_with_human_fallback
  treatment_b: ai_review_autonomous
traffic_policy:
  control: 40%
  treatment_a: 40%
  treatment_b: 20%
runtime_agents:
  - code_review_agent
  - quality_gate_agent
fallback_strategy:
  trigger: error_rate > 5%
  action: revert_to_control
  notification: team_bus_alert
```

### 1.3. Measurement (MXX)

**Location:** `docs/metrics/HXX_METRICS.md` (or YAML equivalent)

**Fields (minimum):**

- `metrics`: list (e.g. success rate, latency, conversion)
- `data_source`: where metrics come from (bus logs, DB, analytics)
- `success_criteria`: clear thresholds (e.g. +5% conversion, no more than +2% error)
- `time_window`: duration and sample-size notes

### 1.4. Guardrails (GXX)

Guardrails are logical rules enforced by AiDSM and CI:

- **G1 – Hypothesis Discipline:**  
  Any PR that changes core surfaces (`DevApp/`, `DevAge/`, `src/`, `Read/`)
  MUST include at least one hypothesis file under `docs/hypotheses/`,
  except for `[HOTFIX]` or `[CHORE]` PRs.

- **G2 – Experiment Design before Rollout:**  
  Bounded-rollout changes (feature flags, new agents) must have a
  corresponding experiment YAML under `DevAge/experiments/HXX/`.

- **G3 – Measurement Defined Before Merge:**  
  PRs implementing a new HXX SHOULD add or update a `docs/metrics/HXX_METRICS.md`
  file describing how results will be measured.

- **G4 – Bus-First Logging:**  
  Experiments must log key events via Bus v3 so that metrics can be computed
  from the bus stream.

- **G5 – Hotfix Escape Hatch:**  
  `[HOTFIX]` in the PR title allows bypassing H/E/M requirements, but:
  - must be small in scope,
  - must include a follow-up HXX if it changes user-visible behavior.

## 2. PR & Workflow Conventions

### 2.1. PR Title Patterns

Recommended patterns:

- `feat(H58): add DevAge monetization agent`
- `refactor(H60): simplify Read pipeline`
- `fix(H61): address latency issues in DevApp`
- `[HOTFIX] resolve production incident XYZ`
- `[CHORE] tooling or CI changes only`

### 2.2. Enforcement via AiDSM + CI

The `.github/workflows/aidsm_enforcement.yml` workflow enforces:

- If a PR targets `main` and touches:
  - `DevApp/`
  - `DevAge/`
  - `src/`
  - `Read/`
- Then at least one `docs/hypotheses/H*.md` file must also be changed,
  unless the PR title contains `[HOTFIX]` or `[CHORE]`.

This ensures that:
- Platform behavior changes are hypothesis-driven.
- Hotfixes remain possible but explicit.
- Regression risk is minimized through structured experimentation.

## 3. Integration with Bus v3 and AiDSM

- **Bus v3** is the canonical event log:
  - Experiments should emit events (e.g. `experiment_started`, `variant_assigned`,
    `experiment_outcome`) tagged with `HID` and `EXID`.

- **AiDSM** acts as the policy layer:
  - Validates that experimental changes align with guardrails.
  - May block deployments if required metrics regress beyond thresholds.

## 4. Minimal Adoption Plan

1. Start with **G1 only** (hypothesis file requirement for core changes).
2. Gradually adopt G2–G4 as you add experiment YAMLs and metrics docs.
3. Only later introduce strict enforcement of PR title patterns.

This document is authoritative for v1 of the AiCan Dev Scientific Method.
**Example:**

```markdown
# H58 Metrics Plan

**Metrics:**
- Review completion rate (reviews/day)
- False positive rate (flagged issues / total issues)
- Time to merge (hours from PR open to merge)
- Developer satisfaction (NPS survey)

**Data Source:**
- Bus v3 event logs (code_review_completed events)
- GitHub API (PR metadata, merge times)
- Weekly developer survey (NPS)

**Success Criteria:**
- Review completion rate: +40% (baseline: 10/day → target: 14/day)
- False positive rate: ≤5%
- Time to merge: -20% (baseline: 8h → target: 6.4h)
- Developer NPS: no regression (maintain ≥40)

**Time Window:**
- n ≥ 30 PRs per variant (minimum)
- Statistical significance: p < 0.05
- Duration: 2-4 weeks
```

### 1.4. Guardrails (GXX)

Guardrails are logical rules enforced by AiDSM and CI:

#### **G1 – Hypothesis Discipline**

Any PR that changes core surfaces (`DevApp/`, `DevAge/`, `src/`, `Read/`)
**MUST** include at least one hypothesis file under `docs/hypotheses/`,
except for `[HOTFIX]` or `[CHORE]` PRs.

**Enforcement:** AiDSM workflow fails PR if violation detected.

#### **G2 – Experiment Design Before Rollout**

Bounded-rollout changes (feature flags, new agents) must have a
corresponding experiment YAML under `DevAge/experiments/HXX/`.

**Enforcement:** Code review requirement (initially soft, later hard).

#### **G3 – Measurement Defined Before Merge**

PRs implementing a new HXX **SHOULD** add or update a `docs/metrics/HXX_METRICS.md`
file describing how results will be measured.

**Enforcement:** Warning in AiDSM workflow (phase 1), hard block in phase 3.

#### **G4 – Bus-First Logging**

Experiments must log key events via Bus v3 so that metrics can be computed
from the bus stream.

**Enforcement:** Code review + integration tests verify bus event emission.

#### **G5 – Hotfix Escape Hatch**

`[HOTFIX]` in the PR title allows bypassing H/E/M requirements, but:
- Must be small in scope
- Must include a follow-up HXX if it changes user-visible behavior

**Enforcement:** AiDSM workflow allows bypass but logs for post-analysis.

---

## 2. PR & Workflow Conventions

### 2.1. PR Title Patterns

**Recommended patterns:**

- `feat(H58): add DevAge monetization agent`
- `refactor(H60): simplify Read pipeline`
- `fix(H61): address latency issues in DevApp`
- `[HOTFIX] resolve production incident XYZ`
- `[CHORE] tooling or CI changes only`

### 2.2. Enforcement via AiDSM + CI

The `.github/workflows/aidsm_enforcement.yml` workflow enforces:

**If a PR targets `main` and touches:**
- `DevApp/`
- `DevAge/`
- `src/`
- `Read/`

**Then at least one `docs/hypotheses/H*.md` file must also be changed,**
unless the PR title contains `[HOTFIX]` or `[CHORE]`.

This ensures that:
- Platform behavior changes are hypothesis-driven
- Hotfixes remain possible but explicit
- Regression risk is minimized through structured experimentation

### 2.3. Branch Naming

**Recommended patterns:**
- `feat/h58-code-review-agent`
- `experiment/h59-product-offers`
- `hotfix/production-incident-123`

---

## 3. Integration with Bus v3 and AiDSM

### 3.1. Bus v3 as the Canonical Event Log

**Bus v3** is the canonical event log for all experiments:

Experiments should emit events (e.g. `experiment_started`, `variant_assigned`,
`experiment_outcome`) tagged with `HID` and `EXID`.

**Example Bus v3 event:**
```json
{
  "event_type": "experiment_outcome",
  "hypothesis_id": "H58",
  "experiment_id": "H58-EX1",
  "variant": "treatment_a",
  "outcome": "success",
  "metrics": {
    "review_completion_rate": 14.2,
    "false_positive_rate": 0.03,
    "time_to_merge_hours": 6.1
  },
  "timestamp": "2025-11-15T10:30:00Z"
}
```

### 3.2. AiDSM as the Policy Layer

**AiDSM** acts as the policy layer:

- Validates that experimental changes align with guardrails
- May block deployments if required metrics regress beyond thresholds
- Provides audit trail for all hypothesis-driven changes

---

## 4. Minimal Adoption Plan

### Phase 1: Audit Mode (Current)

1. Start with **G1 only** (hypothesis file requirement for core changes)
2. Workflow warns but does not fail (soft enforcement)
3. Collect data on compliance rate and signal capture

### Phase 2: Hybrid Mode

1. Enable **G1 hard enforcement** (fail PRs missing hypothesis files)
2. Add **G2** for experiment design (soft enforcement)
3. Add **G3** for metrics definition (soft enforcement)
4. Analyze n ≥ 30 PRs for compliance and quality signals

### Phase 3: Strict Mode

1. Enable **G2 and G3 hard enforcement**
2. Integrate deep policy hooks (prompt linting, security analysis)
3. Add automated metrics collection and regression detection
4. Full hypothesis-driven development enforced

---

## 5. Alignment with Industry Best Practices

### 5.1. Salesforce Agentforce

- **Out-of-box agents with clear jobs-to-be-done**
- **Native integration with platform flows and data**
- **Trust layer with audit trails**

AiCan alignment: H/E/M/G framework + Bus v3 coordination

### 5.2. Anthropic MCP

- **Single protocol for tools/data integration**
- **Context as finite resource (careful curation)**
- **Security guardrails with least privilege**

AiCan alignment: Bus v3 as unified protocol, experiment YAML defines context budgets

### 5.3. AWS Well-Architected

- **Multiple environments, sandboxing, feature flags**
- **Safe experimentation with clear rollback**
- **Observability and metrics-driven decisions**

AiCan alignment: DevAge experiments = sandbox, AiDSM = guardrails, Bus v3 = observability

### 5.4. Google SAIF (Secure AI Framework)

- **Strong security foundations**
- **Harmonized controls across platforms**
- **Immutable audit trails**

AiCan alignment: G1-G5 guardrails, AiDSM enforcement, Bus v3 audit log

---

## 6. Success Metrics for the Method Itself

The Dev Scientific Method is itself an experiment (H61):

**Hypothesis:** Structured H/E/M/G enforcement increases signal capture ≥50% with 0% CI regression

**Metrics:**
- Signal capture rate: % of PRs with actionable hypothesis
- Regression rate: production incidents caused by experimental changes
- Developer velocity: time from idea to production
- Quality: false positive rate in experiments

**Success Criteria:**
- Signal capture ≥ 50% (baseline: ~10%)
- Regression rate = 0% (zero production incidents from experiments)
- Developer velocity: no degradation (maintain current speed)
- Quality: false positive rate ≤ 5%

---

## Appendix A: Quick Reference

| Object | Location | Purpose |
|--------|----------|---------|
| HXX | `docs/hypotheses/HXX_<slug>.md` | Define problem and proposed change |
| EXX | `DevAge/experiments/HXX/HXX-EXY.yaml` | Specify experiment design and variants |
| MXX | `docs/metrics/HXX_METRICS.md` | Define success criteria and data sources |
| GXX | AiDSM workflow + CI | Enforce rules and prevent regressions |

## Appendix B: Example Workflow

1. **Identify problem:** "Code review bottlenecks delay features"
2. **Create hypothesis:** `docs/hypotheses/H58_code_review_agent.md`
3. **Design experiment:** `DevAge/experiments/H58/H58-EX1.yaml`
4. **Define metrics:** `docs/metrics/H58_METRICS.md`
5. **Open PR:** `feat(H58): add autonomous code review agent`
6. **AiDSM validates:** Checks for H58 hypothesis file (✅ passes)
7. **Run experiment:** Deploy to subset of users, collect Bus v3 events
8. **Measure outcomes:** Analyze metrics against success criteria
9. **Decision:** KEEP (deploy), INTEGRATE (adapt), or OMIT (rollback)

---

## Repository Structure (Canonical Artifact Locations)

```
AiCan_2.0/
├── docs/
│   ├── AICAN_DEV_SCIENTIFIC_METHOD.md  ← This document
│   ├── PLATFORM_MODEL.md
│   ├── PRECONDITION_GUARDS.md
│   ├── hypotheses/                     ← Hypothesis docs
│   │   ├── H58_ai_code_review.md
│   │   ├── H59_product_agent.md
│   │   ├── H60_sales_pricing_agent.md
│   │   └── H61_lead_scoring_subscription.md
│   └── metrics/                        ← Metrics definitions
│       ├── H58_METRICS.md
│       ├── H60_METRICS.md
│       └── H61_METRICS.md
│
├── DevAge/
│   ├── agents/
│   │   ├── monetization-agent.yaml
│   │   ├── product-agent.yaml
│   │   └── sales-pricing-agent.yaml
│   │
│   └── experiments/                    ← Experiment specs
│       ├── H58/
│       │   ├── H58-EX1.yaml
│       │   └── H58-EX1_results.md
│       ├── H59/
│       ├── H60/
│       └── H61/
│
├── src/coordination/
│   └── schema.ts                       ← Bus v3 schema
│
└── .github/workflows/
    └── aidsm_enforcement.yml           ← AiDSM enforcement workflow
```

---

**This document is the authoritative source for v1 of the AiCan Dev Scientific Method.**
