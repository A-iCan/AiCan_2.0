# AiCan Dev Scientific Method (v1)

> Goal: Rapid, AI-speed experimentation with **0 regression** by enforcing
> that every meaningful platform change is tied to a clear hypothesis,
> experiment design, measurement plan, and guardrails.

## 1. Core Objects

We use four primary object types:

- **HXX – Hypothesis**
- **EXX – Experiment**
- **MXX – Measurement**
- **GXX – Guardrail** (logical; enforced via AiDSM + CI)

### 1.1. Hypothesis (HXX)

Location: `docs/hypotheses/HXX_<slug>.md`

Minimum fields:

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

- `hypothesis_id`: `H58`
- `experiment_id`: `H58-EX1`
- `variant_definition`: control vs treatment(s)
- `traffic_policy`: who sees what (percentages, cohorts)
- `runtime_agents`: which agents are in the loop
- `fallback_strategy`: what happens if things go wrong

### 1.3. Measurement (MXX)

Location: `docs/metrics/HXX_METRICS.md` (or YAML equivalent)

Minimum fields:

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
