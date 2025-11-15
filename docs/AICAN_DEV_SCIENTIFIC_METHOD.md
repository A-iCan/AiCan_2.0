# [A]iCan Dev Scientific Method (AiDSM) – v2.0

**Purpose:** Rapid experimentation at AI-speed with **zero regression** in production.

**Version:** 2.0.0
**Last Updated:** 2025-11-15
**Authority:** SOP v25.1 + PLATFORM_MODEL.md + PRECONDITION_GUARDS.md

---

## Overview

AiCan Dev Scientific Method (AiDSM) is the operating system for how AiCan_2.0 evolves. It defines a rigorous, measurable process for proposing, testing, validating, and deploying changes across DevApp, DevAge, Read, and monetization—with **strong guardrails** enforced by the AiDSM workflow.

**Conceptual Model:**
Treat the platform like a neural network undergoing continuous training:
- Generate many **Hypotheses (H)**
- Run focused **Experiments (E)** with real data
- **Execute (X)** under controlled conditions
- **Validate (V)** with statistical rigor (n≥30, p<0.05)
- **Select (S)** using KIO framework (Keep/Integrate/Omit)
- **Promote (P)** only what passes validation
- **Retrospect (R)** to capture learnings for the next cycle

All without violating **PRECONDITION_GUARDS** or degrading production behavior.

---

## Core States: H → E → X → V → S → P → R

| State | Description | Artifact Location | Guardrail | Industry Alignment |
| :--- | :--- | :--- | :--- | :--- |
| **H**ypothesis | Structured belief about impact | `docs/hypotheses/HNN_*.md` | Business value, risk assessment | Google SAIF: Narrow scope, measurable goals |
| **E**xperiment Spec | Machine-readable test definition | `DevAge/experiments/HNN/*.yaml` | Metrics, guardrails, sample size (n≥30) | AWS SageMaker: Experiment tracking, versioning |
| **X**ecution | Running the test with real data | CI/CD, Cloud Run, logs | Observability, failure detection, human-in-loop | Salesforce Trust Layer: Audit trails, data masking |
| **V**alidation | Statistical test & metric aggregation | `DevAge/experiments/HNN/results.md` | Statistical significance (p<0.05), no regression | Microsoft Azure: Reproducible workflows, dashboards |
| **S**election | Automated decision (KIO framework) | Experiment status update | NNP thresholds: Keep≥0.70, Integrate 0.40-0.69, Omit<0.40 | AWS: Model drift detection |
| **P**romotion | Merge to production baseline | Pull request (gated by V) | CI/CD enforcement, zero regression | Google SAIF: Harmonized controls |
| **R**etrospective | Learnings captured for next cycle | Bus STATUS, final report, archive | Root cause analysis, prune failed experiments | Salesforce: Continuous monitoring |

---

## Industry Alignment (2025 Best Practices)

AiDSM integrates proven patterns from leading AI/ML platforms:

### Google SAIF (Secure AI Framework)
- ✅ **Narrow scope**: Each experiment targets specific, measurable improvements
- ✅ **Measurable goals**: All experiments define success criteria upfront
- ✅ **Secure experimentation**: Guardrails prevent data leakage, cost overruns
- ✅ **Risk self-assessment**: Each hypothesis includes risk analysis

### Salesforce Einstein Trust Layer
- ✅ **Human-in-the-loop**: Validation step requires human review for P0/P1 experiments
- ✅ **Audit trails**: AiDSM workflow logs every experiment state change
- ✅ **Data governance**: PRECONDITION_GUARDS enforce data handling rules
- ✅ **Toxicity/quality checks**: Guardrails include accuracy, margin compliance

### AWS SageMaker MLOps
- ✅ **Experiment tracking**: MLflow-style tracking via `DevAge/experiments/`
- ✅ **CI/CD integration**: GitHub Actions enforces AiDSM workflow
- ✅ **Model monitoring**: Drift detection via metrics dashboards
- ✅ **Version control**: Git-based versioning for all artifacts

### Microsoft Azure AI Responsible AI
- ✅ **Task adherence**: Experiments must align with stated hypothesis
- ✅ **Reproducible workflows**: All experiments specify sample size, test method
- ✅ **Iterative approach**: KIO framework enables progressive refinement
- ✅ **PII detection**: Guardrails include data privacy checks

---

## Mandatory Guardrails (Pre-Flight Checks)

Based on **PRECONDITION_GUARDS.md**:

1. **Guard 1 – Repository Identity (MANDATORY)**
   MUST verify `git remote get-url origin` is `A-iCan/AiCan_2.0`
   **Failure mode:** ABORT - Never proceed

2. **Guard 2 – Working Directory Match (MANDATORY)**
   MUST verify commands execute in `AiCan_2.0` directory
   **Failure mode:** ABORT - Never proceed

3. **Guard 3 – Branch Existence (MANDATORY before git ops)**
   MUST verify branch exists via `git rev-parse --verify "$BRANCH"`
   **Failure mode:** ABORT - Never proceed

4. **Guard 4 – No Regression (MANDATORY before Promotion)**
   Promotion (P) BLOCKED if secondary metrics violate hard limits
   **Failure mode:** BLOCK - Experiment rejected

5. **Guard 5 – Statistical Significance (MANDATORY for Validation)**
   Experiments with n≥30 MUST achieve p<0.05 to pass Validation (V)
   **Failure mode:** FAIL - Return to Experiment (E) or Omit

6. **Guard 6 – Bus v3 Compliance (MANDATORY for agent-driven experiments)**
   All DIRECTIVE messages MUST include idempotency_key and correlation_id
   **Failure mode:** REJECT - Message refused

7. **Guard 7 – Evidence Requirement (MANDATORY for P0/P1 STATUS)**
   P0/P1 STATUS messages MUST include pointers to evidence
   **Failure mode:** REJECT - Status refused

---

## Repository Structure (Canonical Artifact Locations)

```
AiCan_2.0/
├── docs/
│   ├── AICAN_DEV_SCIENTIFIC_METHOD.md  ← This document
│   ├── PLATFORM_MODEL.md
│   ├── PRECONDITION_GUARDS.md
│   ├── BUS_V3_SCHEMA.md
│   └── hypotheses/                     ← NEW: Hypothesis docs
│       ├── H58_ai_code_review.md
│       ├── H59_product_agent.md
│       ├── H60_sales_pricing_agent.md
│       └── H61_lead_scoring_subscription.md
│
├── DevAge/
│   ├── agents/
│   │   ├── boss-agent.yaml
│   │   ├── growth-agent.yaml
│   │   ├── monetization-agent.yaml
│   │   ├── product-agent.yaml
│   │   └── sales-pricing-agent.yaml
│   │
│   ├── experiments/                    ← Experiment specs (YAML)
│   │   ├── h58-ai-code-review.yaml
│   │   ├── h59-product-agent.yaml
│   │   ├── h60-sales-pricing-agent.yaml
│   │   ├── h61-lead-scoring-subscription.yaml
│   │   └── H60/                        ← Optional: per-hypothesis folders
│   │       ├── H60-E1_baseline.yaml
│   │       ├── H60-E1_results.md
│   │       └── H60-E1_notes.md
│   │
│   ├── prompts/
│   │   └── h60-sales-pricing-v1.txt
│   │
│   ├── eval/
│   │   ├── golden_datasets/
│   │   ├── validators/
│   │   └── statistics.py
│   │
│   └── archive/
│       ├── ARCHIVE_INDEX.md
│       └── deprecated-experiments/
│
├── DevApp/
│   ├── config/
│   │   └── agents.yaml               ← Promoted agents only
│   └── apps/
│
├── src/coordination/
│   ├── schema.ts                     ← Bus v3 schema
│   └── guards.ts                     ← Precondition guard implementations
│
└── .github/workflows/
    └── aidsm_enforcement.yml         ← AiDSM workflow (enforces guards)
```

---

## Implementation Status

### Active Experiments
- ✅ **H58 (AI Code Review):** First canonical AiDSM Experiment
- ✅ **H60 (Sales & Pricing Agent):** Monetization velocity validation
- ✅ **H61 (Lead Scoring Subscription):** Subscription token model validation

### Framework Maturity
- ✅ **AiDSM Workflow Enforcement:** Operational (audit mode)
- ✅ **Guardrails:** PRECONDITION_GUARDS.md implemented
- ✅ **Statistical Rigor:** n≥30, p<0.05 enforced in experiments
- 🔄 **docs/hypotheses/:** Directory structure being created
- 🔄 **Monitoring Dashboard:** Planned (Phase 3)

---

## Detailed Lifecycle: H → E → X → V → S → P → R

### State H: Hypothesis

**Purpose:** Capture a structured belief about impact before committing resources.

**Who:** Product, engineering, or monetization stakeholder

**Artifacts:**
- File: `docs/hypotheses/HNN_<slug>.md`
- Bus announcement: Post `bus-directive-v3` to Issue #525 with `kind: "HYPOTHESIS"`

**Required Fields:**
```markdown
# HNN – [Title]

## Problem Statement
What is broken, missing, or underperforming?

## Hypothesis
If [change X], then [outcome Y], because [reasoning Z].

## Scope
Surfaces affected: DevApp, DevAge, Read, monetization, infra

## Constraints (Precondition Guards)
Relevant rules from PRECONDITION_GUARDS.md

## Success Metrics
- Primary metric: [measurable, directional]
- Secondary metrics: [list]
- Guardrail metrics (must NOT worsen): [list]

## Risk Assessment
| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|-----------|
| ... | ... | ... | ... |

## Estimated Resource Requirements
- CC sessions: [number]
- Duration: [hours/days]
- Cost: [estimated $]

## Authority & Ownership
- Owner: [name/role]
- Escalation path: [GG, technical lead, etc.]
```

**Example:** See `docs/hypotheses/H61_lead_scoring_subscription.md`

**Next Step:** Design Experiment (E)

---

### State E: Experiment Spec

**Purpose:** Define a machine-readable, reproducible test plan.

**Who:** Technical lead or CC agent

**Artifacts:**
- File: `DevAge/experiments/hNN-<slug>.yaml` (flat structure)
  OR `DevAge/experiments/HNN/HNN-EY_<slug>.yaml` (nested structure)

**Required Fields:**
```yaml
id: HNN-EY-VARIANT-V0
title: "Concise experiment title"
owner: "team/individual"
status: "proposed"  # or: active, completed, rejected
priority: "P1"      # P0/P1/P2/P3

hypothesis: |
  If [change], then [outcome], because [reasoning].

baseline:
  agent: "current-system"
  version: "vX.Y"
  metrics:
    metric_name: baseline_value

variants:
  - name: "variant-a"
    agent: "new-agent"
    model: "GEMINI_PRO"
    prompt_template: "DevAge/prompts/hNN-prompt.txt"
    tools: [...]
    parameters:
      temperature: 0.3
      max_tokens: 4000

traffic:
  strategy: "internal_only"  # or: a_b_test, canary
  min_samples: 30            # AiDSM minimum
  ramp_schedule:
    week_1: 10
    week_2: 20
    week_3: 30

metrics:
  primary: "metric_name"
  secondary: [...]

guardrails:
  hard_limits:
    latency_ms_p95: 5000
    cost_per_call_usd: 0.50
    margin_floor_percent: 40
  safety_checks:
    - "no_pii_leakage"
    - "accuracy_threshold_met"

validation_criteria:
  statistical:
    - metric: "primary_metric"
      test: "t-test"
      p_value_threshold: 0.05
      direction: "increase"  # or: decrease
      target: 0.20           # 20% improvement
  operational:
    - metric: "latency_ms_p95"
      threshold: 5000
      requirement: "must_not_exceed"

kio_decision_framework:
  keep_threshold: 0.70    # NNP ≥ 0.70 → KEEP
  integrate_threshold: 0.40
  omit_threshold: 0.40    # NNP < 0.40 → OMIT

rollback_conditions:
  - condition: "accuracy < 0.90"
    action: "immediate_rollback"
    reason: "Quality floor violated"

data_collection:
  instruments:
    - name: "latency_tracker"
      type: "timer"
      granularity: "millisecond"
  storage:
    location: "DevAge/eval/data/hNN-results/"
    format: "jsonl"
    retention: "90_days"
    pii_handling: "redact_before_storage"

metadata:
  created_by: "claude-code"
  created_at: "2025-11-15T..."
  related_experiments: [...]
```

**Example:** See `DevAge/experiments/h61-lead-scoring-subscription.yaml`

**Next Step:** Execute (X)

---

### State X: Execution

**Purpose:** Run the experiment with real data under controlled conditions.

**Who:** CC agent, orchestrator, or human operator

**Activities:**
1. Deploy variant (if infrastructure required)
2. Collect baseline data (n samples from current system)
3. Collect variant data (n samples from new system)
4. Log all metrics to immutable storage (BigQuery, files, etc.)
5. Monitor guardrails in real-time
6. Trigger rollback if guardrails violated

**Evidence Required:**
- Execution logs with timestamps
- Raw metric data (latency, accuracy, cost, etc.)
- Guardrail checks (all passed/failed)
- Sample count confirmation (n≥30)

**Failure Modes:**
- If guardrails violated → immediate rollback → return to E
- If sample collection incomplete → pause → resume or abort

**Next Step:** Validate (V)

---

### State V: Validation

**Purpose:** Perform statistical analysis and determine if experiment passes.

**Who:** CC agent with statistical rigor, or human analyst

**Activities:**
1. Calculate baseline vs. variant deltas for all metrics
2. Run statistical tests (t-test, z-test, chi-square, etc.)
3. Check p-value < 0.05 for primary metric
4. Verify no regression in secondary/guardrail metrics
5. Calculate NNP (Net Normalized Performance)
6. Generate evidence report

**NNP Calculation:**
```python
improvements = count(metrics exceeding target)
regressions = count(metrics failing guardrails)
total_metrics = count(all measured metrics)

NNP = (improvements - regressions) / total_metrics
```

**Evidence Required:**
- Statistical test results (p-values, confidence intervals)
- NNP score with breakdown
- Evidence report: `DevAge/experiments/HNN/HNN-EY_results.md`

**Failure Modes:**
- If p ≥ 0.05 → NOT statistically significant → return to E (iterate)
- If guardrails violated → FAIL → return to E or Omit
- If NNP < 0.40 → Omit (prune)

**Next Step:** Select (S)

---

### State S: Selection (KIO Framework)

**Purpose:** Make automated decision based on NNP score.

**Who:** Orchestrator or human decision-maker

**Decision Logic:**
```
IF NNP ≥ 0.70 → KEEP (promote to production)
IF 0.40 ≤ NNP < 0.70 → INTEGRATE (adapt, iterate, test again)
IF NNP < 0.40 → OMIT (prune, archive)
```

**Activities:**
1. Review NNP score from Validation (V)
2. Check business approval (if required for P0/P1)
3. Update experiment status in YAML file
4. Post decision to Bus #525

**Evidence Required:**
- NNP score
- Business approval (for KEEP)
- Justification for decision

**Next Step:**
- If KEEP → Promote (P)
- If INTEGRATE → return to E (design new variant)
- If OMIT → Retire (R)

---

### State P: Promotion

**Purpose:** Merge validated variant into production baseline.

**Who:** CC agent or human operator

**Activities:**
1. Create PR with title: `feat(HNN-EY): <description>`
2. PR body includes:
   - Link to hypothesis doc
   - Link to experiment spec
   - Link to validation results
   - NNP score
   - Approval evidence
3. AiDSM workflow runs (preflight, metadata, audit)
4. Required checks pass (CI/CD, tests, linting)
5. Merge to main
6. Deploy to production (if infrastructure change)
7. Update `DevApp/config/agents.yaml` (if agent promotion)

**Guardrails:**
- All CI/CD checks MUST pass
- AiDSM workflow MUST pass
- No regression in production metrics (monitored)

**Evidence Required:**
- PR URL
- Merge commit SHA
- Deployment confirmation (if applicable)

**Next Step:** Retrospective (R)

---

### State R: Retrospective

**Purpose:** Capture learnings for the next cycle.

**Who:** Team, stakeholders

**Activities:**
1. Document what worked / what didn't
2. Identify process improvements
3. Update framework (if needed)
4. Archive experiment artifacts (if Omit)
5. Post final STATUS to Bus #525

**Artifacts:**
- Final report: `DevAge/experiments/HNN/HNN_retrospective.md`
- Bus STATUS message with:
  - Outcome (KEEP/INTEGRATE/OMIT)
  - Key learnings
  - Follow-up hypotheses (if INTEGRATE)

**For OMIT/Retired Experiments:**
- Mark status: `"retired"` or `"rejected"` in YAML
- Move to `DevAge/archive/` (optional)
- Document in `ARCHIVE_INDEX.md` with short explanation

**Next Step:** Cycle complete. Generate new Hypothesis (H) based on learnings.

---

## Integration with AiDSM Workflow

The `.github/workflows/aidsm_enforcement.yml` enforces:

1. **Repo & Branch Invariants** (Guards 1, 2, 3)
2. **Platform Invariants** (critical files exist)
3. **H/E Metadata Checks**
   - If PR title contains `HNN` → verify `docs/hypotheses/HNN_*.md` exists
   - If PR touches `DevAge/experiments/` → verify experiment YAML valid
4. **Bus v3 Compliance** (correlation_id, idempotency_key)
5. **Audit Trail** (JSON summary uploaded as artifact)

**Enforcement Modes:**
- **Audit mode (current):** Warnings only, no CI failures
- **Strict mode (Phase 3):** Hard blocks for violations

---

## Operating Principles

1. **Speed with discipline**
   - Many small experiments, each measurable, instead of one giant risky change

2. **Context encoded in artifacts**
   - Bus threads and logs are useful but NOT canonical
   - Canonical truth: `docs/hypotheses/`, `DevAge/experiments/`, and code

3. **Guardrails first, not last**
   - PRECONDITION_GUARDS + AiDSM run before every merge to main

4. **Prune aggressively**
   - Experiments without clear wins are retired, not left to rot
   - Code/configs with unclear ownership are avoided

5. **Evidence-based claims**
   - Never claim success without pointers to evidence
   - Anti-Hallucination Protocol: Real data, n≥30, p<0.05, exact numbers

---

## Next Steps for Framework Adoption

1. ✅ **Adopt this document** as canonical AiDSM guide
2. 🔄 **Create docs/hypotheses/ directory** and populate with H58, H59, H60, H61
3. 🔄 **Extend AiDSM workflow** to validate H tags and cross-check artifacts
4. 🔄 **Use Bus #525** to announce new H/E items and record decisions
5. 📋 **Plan Phase 3:** Monitoring dashboard, strict enforcement mode, drift detection

---

## References

- **SOP v25.1:** `.claude/CLAUDE.md`, `CLAUDE.md`
- **Platform Model:** `docs/PLATFORM_MODEL.md`
- **Precondition Guards:** `docs/PRECONDITION_GUARDS.md`
- **Bus v3 Schema:** `docs/BUS_V3_SCHEMA.md`
- **AiDSM Workflow:** `.github/workflows/aidsm_enforcement.yml`
- **Example Experiments:** `DevAge/experiments/h60-*.yaml`, `h61-*.yaml`

---

**This framework gives AiCan_2.0 a repeatable, inspectable "neural network training loop" for the platform itself—while keeping production safe through strong guardrails and statistical rigor.**
