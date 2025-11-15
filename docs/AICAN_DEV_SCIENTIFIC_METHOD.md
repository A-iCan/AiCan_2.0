# AiCan Dev Scientific Method (AiDSM) – v1

> Rapid experimentation at AI speed with zero regression.

AiCan Dev Scientific Method (AiDSM) is the operating system for how AiCan_2.0 evolves. It defines **how we propose, test, measure, and prune changes** across DevApp, DevAge, Read, and monetization, with clear guardrails enforced by the AiDSM workflow.

We treat the platform itself like a neural network:

- Generate many **Hypotheses (H)**
- Run focused **Experiments (E)**
- Roll out **Executions (X)** behind guardrails
- Capture **Measurement (M)**
- **Keep** what works, **iterate** on promising ideas, **prune** what doesn't

All without violating **PRECONDITION_GUARDS** or degrading production behavior.

---

## 1. Entities

### 1.1 Hypothesis (H)

A Hypothesis is a structured belief about impact.

- ID format: `HNN` (e.g. `H59`) or `HNNN` (e.g. `H101`).
- Scope examples:
  - Product (e.g. Read, DevApp UX)
  - Platform (DevAge, AiDSM, infra)
  - Monetization / GTM

**Artifact:**

- Path: `docs/hypotheses/HNN_<slug>.md`
- Recommended fields:

```markdown
# H59 – Product Agent Hypothesis

## Problem
<What is broken or missing?>

## Hypothesis
<Short, falsifiable statement of expected impact.>

## Scope
<Surfaces this H touches: DevApp, DevAge, Read, monetization, infra.>

## Constraints (Precondition Guards)
<Relevant rules from docs/PRECONDITION_GUARDS.md.>

## Metrics
- Primary:
- Secondary:
- Guardrail metrics (must NOT worsen):

## Risk Level
<low / medium / high>

## Links
- Bus discussion: <Issue #525 comment link>
- Related experiments:
```

---

### 1.2 Experiment (E)

An Experiment tests a single hypothesis under controlled conditions.

* ID format: `HNN-Ex` (e.g. `H59-E1`, `H59-E2`).
* Tight scope: one change cluster, one evaluation method.

**Artifacts:**

* Config: `DevAge/experiments/HNN/HNN-Ex_<slug>.yaml`
* Notes: `DevAge/experiments/HNN/HNN-Ex_notes.md` (optional)

Example YAML shape:

```yaml
id: H59-E1
hypothesis_id: H59
title: "Product Agent converts freeform ideas into structured experiments"
scope:
  surfaces:
    - DevAge
    - DevApp
risk: medium
evaluation:
  type: "offline + human rating"
  metrics:
    - name: time_to_structured_spec
      direction: lower_is_better
    - name: human_quality_rating
      direction: higher_is_better
guardrails:
  - "Must not create invalid experiment configs."
  - "Must not bypass PRECONDITION_GUARDS."
implementation:
  affected_paths:
    - "DevAge/agents/product-agent.yaml"
    - "DevAge/experiments/H59/"
    - "docs/hypotheses/H59_product_agent.md"
```

---

### 1.3 Execution / Rollout (X)

Execution is how experiments become real code and deployments.

* PR titles **must** include the hypothesis ID, and should include the experiment ID when applicable.

Examples:

* `feat(H59-E1): add product agent experiment generator`
* `fix(H59): tighten product agent guardrails for invalid inputs`

**PR requirements:**

* Title contains `HNN`.
* Body references:

  * Hypothesis doc (`docs/hypotheses/HNN_*.md`).
  * Experiment config(s) (`DevAge/experiments/HNN/HNN-Ex_*.yaml`).
  * Bus correlation ID / idempotency key when relevant.

AiDSM workflow checks:

* PR touches production surfaces (DevApp, DevAge, Read, monetization).
* Required docs/configs exist.
* HNN tag present in title.
* Optional: block merges for high-risk changes without a linked experiment config.

---

### 1.4 Measurement (M)

Measurement turns experiments into decisions.

**Artifacts:**

* Path: `DevAge/experiments/HNN/HNN-Ex_results.md` (human-readable)
* Optional structured data: `metrics/experiments/HNN-Ex.json`

Recommended fields:

```markdown
# Results – H59-E1

## Summary
<Short narrative.>

## Quantitative
- time_to_structured_spec:
  - baseline:
  - experiment:
- human_quality_rating:
  - baseline:
  - experiment:

## Qualitative
- Notes from testers:
- Unexpected effects:

## Decision
- Status: accepted / iterate / rejected / retired
- Rationale:
- Follow-ups:
  - H59-E2 – <desc>
```

---

### 1.5 Retire / Prune (R)

Pruning keeps the system lean.

* When an experiment is rejected or superseded:

  * Mark `Status: rejected` or `Status: retired` in its results file.
  * Optionally move configs to `DevAge/archive/` with a pointer in `ARCHIVE_INDEX_*.md`.

Retiring is **not** hiding. The goal is a clear trail of:

* What we tried
* Why it didn't make the cut
* What we learned

---

## 2. Lifecycle

1. **Propose (H)**

   * Author writes `docs/hypotheses/HNN_*.md`.
   * Posts a `bus-directive-v3` block to Issue #525 with:

     * `kind: "HYPOTHESIS"`
     * `id: "HNN"`
     * Summary + links.

2. **Design (E)**

   * DevAge author creates `DevAge/experiments/HNN/HNN-Ex_*.yaml`.
   * Adds evaluation + guardrails.
   * Optional short note file.

3. **Implement & Deploy (X)**

   * PR title includes `HNN` (and `HNN-Ex` where relevant).
   * Code changes remain small and focused.
   * AiDSM enforces:

     * HNN present in title.
     * Hypothesis + experiment artifacts exist.
     * Platform invariants maintained (PLATFORM_MODEL, PRECONDITION_GUARDS, schemas, etc.).

4. **Measure (M)**

   * After deployment and a defined observation period:

     * Record metrics & qualitative study in `HNN-Ex_results.md`.
   * Decision:

     * accepted → integrate permanently.
     * iterate → design HNN-E(next).
     * rejected → mark as such and prune.

5. **Prune (R)**

   * Turn off or remove features that failed or regressed metrics.
   * Archive configs with a short explanation.
   * Keep a clean mainline and avoid "zombie" branches/experiments.

---

## 3. Integration with AiDSM Workflow

The `.github/workflows/aidsm_enforcement.yml` job can enforce:

1. **Repo & branch invariants**

   * Only enforce strictly on `A-iCan/AiCan_2.0` and `main`.

2. **Platform invariants**

   * Ensure critical files exist:

     * `docs/PLATFORM_MODEL.md`
     * `docs/PRECONDITION_GUARDS.md`
     * `src/coordination/schema.ts`
     * `docs/READ_PROJECT_SPECIFICATION.md`

3. **H/E metadata checks**

   * If PR title lacks `HNN` → warn or block (depending on mode).
   * If PR touches `DevAge/experiments/`:

     * Ensure corresponding `docs/hypotheses/HNN_*.md` exists.
   * Optionally verify presence of results files for PRs that modify existing experiments.

4. **Read & monetization guardrails**

   * For changes under `apps/read` or `monetization/`:

     * Encourage/require linked Hxx hypotheses and experiment configs.
     * Prevent "stealth" monetization changes.

5. **Audit trail**

   * Each AiDSM run logs a compact JSON summary with:

     * PR number, H/E IDs seen, risk flags.
   * These summaries can be ingested into the Bus or external analytics.

---

## 4. Operating Principles

* **Speed with discipline**

  * Many small experiments, each measurable, instead of one giant risky change.

* **Context encoded in artifacts**

  * Bus threads, hypothetical conversations, and CC logs are useful but *not canonical*.
  * Canonical truth lives in `docs/hypotheses/`, `DevAge/experiments/`, and code.

* **Guardrails first, not last**

  * PRECONDITION_GUARDS + AiDSM run before every merge to `main`.

* **Prune aggressively**

  * Experiments without clear wins are retired, not left to rot.
  * Code / configs with unclear ownership are avoided.

---

## 5. Next Steps

1. Adopt this document as `docs/AICAN_DEV_SCIENTIFIC_METHOD.md`.
2. Create at least one real hypothesis doc and experiment config (e.g., H59).
3. Extend AiDSM workflow to:

   * Validate H tags in titles.
   * Cross-check presence of hypothesis/experiment files for relevant changes.
4. Use the Bus (Issue #525) to:

   * Announce new H/E items.
   * Record major decisions and retrospectives.

This gives AiCan_2.0 a **repeatable, inspectable "brain training" loop** while keeping production safe.
