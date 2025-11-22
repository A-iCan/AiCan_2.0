# Two Lanes, One Brain: Production vs R&D Architecture

**Authority:** SOP v25.2 - Agent Orchestration  
**Status:** ACTIVE PROTOCOL  
**Last Updated:** 2025-11-21  
**Owner:** CG (Production Lead)

---

## Executive Summary

**Architecture:** Neural network-style training loop with explicit separation:
- **Production Track (P0):** Validated playbooks only, locked behind Scientific Gate
- **R&D Track (P1/P2):** Experiments with gradients on, but cannot bypass Scientific Gate

**Core Principle:**
> Production executes the current brain. R&D extends the brain. Both use the same experiment registry and guardrails.

---

## 1. System Architecture - Two Lanes, One Brain

### Production Track (P0) - "Forward Pass with Gradients Off"

**Purpose:** Generate cash and reputation via MergeProof

**Constraints:**
- Only validated playbooks
- Only code that passes Scientific Gate touches `main`
- MergeProof monetization loop enforced by CI
- Scientific Pruner auto-merge on green

**Components:**
- MergeProof monetization loop (`experiments/monetization/`)
- Scientific Gate CI (`.github/workflows/aican-scientific-gate.yml`)
- Scientific Pruner (`scripts/scientific_pruner.py`)
- Telemetry bus (`bus/events.jsonl`)
- Validation harness (`scripts/mergeproof_test_harness.py`)

**Rule:** No experimental code reaches production without:
1. Experiment file in `experiments/monetization/`
2. Scientific Gate passing
3. Scientific Pruner approval (or manual merge with evidence)

### R&D Track (P1/P2) - "Experiments with Gradients On"

**Purpose:** Generate and refine new hypotheses (copy, offers, outreach channels, automation)

**Allowed:**
- Cursor 2.x multi-agent
- Agent Review pane
- Worktrees
- Wild prompts
- Experimental scripts in `DevAge/` or `lab/*` branches

**Constraints:**
- **Cannot** ship directly to `main`
- Must go through: Experiments → PR → Scientific Gate + MergeProof checks → Scientific Pruner
- R&D changes that touch core guardrail scripts require explicit PR with "Guardrail change:" prefix

**Components:**
- `DevAge/` directory for experimental code
- `lab/*` branches for aggressive experimentation
- Experiment registry (`experiments/monetization/`)
- Metrics and analytics scripts

**Rule:** R&D can explore freely, but promotion to production requires:
1. Validated experiment results
2. CI passing
3. Evidence-based decision

---

## 2. Single Brain: AiCan Dev Scientific Method

**Framework:** Every change is a hypothesis with expected value and guardrails

### 2.1 Canonical Experiment Schema

**File:** `DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml`

**Required Fields:**
- `id`: Unique, stable (e.g., `M-001-WARM-LI-OUTREACH`)
- `hypothesis`: One-sentence falsifiable claim
- `target_segment`: Who you're targeting
- `offer`: SKU, price, promise, constraints
- `status`: `IDEA` → `READY_FOR_AGENT` → `RUNNING` → `CANDIDATE` → `PRODUCTION` → `PRUNED`
- `metrics` / `oec`: OEC and guardrails
- `logging`: Where results are recorded

**Action:** When inventing new variant (e.g., "cold email to CTOs with 15-50 engineers"):
1. Add to `EXPERIMENTS_MERGEPROOF.yaml` with `status: IDEA`
2. No shadow experiments outside registry

### 2.2 Change Classification: Every Change is a Hypothesis

**For every PR:**
```markdown
Hypothesis: Adding a 3-email warm sequence to existing LinkedIn leads will double qualified calls in 14 days.

EV: 2800  # monthly incremental profit in USD
```

**Consequence:**
- PR = training step on "business NN"
- MergeProof CI can parse EV and hypothesis for logging
- Zero-information PRs are flagged (strict mode)

### 2.3 Production Monetization Loop (Validated System - Do Not Re-design)

**1. Plan - `monetization_sprint.py`**
- Generate sprint plan: experiments ranked by **EV/hour**
- P0: Top 1-3 `READY_FOR_AGENT`/`RUNNING` experiments

**2. Act - Outbound Execution**
- CU1 runs outbound (LinkedIn DMs, warm email, HN Show HN)
- Use existing copy templates (don't start from zero)

**3. Log - `log_outcome.py`**
- Record: `outreach_count`, `replies`, `calls`, `deals`, `revenue`, `channel`, `experiment_id`
- Write to `DevAge/monetization/monetization_log_YYYYMMDD.csv`

**4. Measure - `measure_monetization_experiments.py`**
- For n ≥ 30: compute observed reply/call/close rates
- Compute observed revenue/hour/agent

**5. Update - `EXPERIMENTS_MERGEPROOF.yaml`**
- Bump status: `CANDIDATE` → `PRODUCTION` (promising) or `PRUNED` (bad)
- Update priors for future EV calculations

**6. Prune / Keep - Scientific Pruner + experiments file**
- `PRUNED` experiments stay documented but excluded from planning
- Only `CANDIDATE`/`PRODUCTION` support strong marketing claims

---

## 3. Parallel Work Allocation

### 3.1 CG (Research & Monetization Lead)

**Production Focus:**
1. Select top production experiment (from sprint plan)
2. Perform 1-2 focused outbound sessions (30-60 min each, 20-40 messages)
3. Review and tighten offer positioning (match validated service definition)
4. Review CU1/2/3 outputs weekly

**Role:** Optimizer selecting which experiments to double down on and which to prune

### 3.2 CU1 - Monetization Execution Agent (Production)

**Continuous Loop:**
1. Run `monetization_sprint.py` daily
2. Take top P0 experiment (coordinated with CG)
3. Execute outreach
4. Log outcomes

**Free Cycles (R&D within bounded scope):**
- Refine copy variants for same experiment
- Still logged under `EXPERIMENTS_MERGEPROOF`

### 3.3 CU2 - Dev / CI / Claims Hygiene (R&D Support)

**Fix and Harden:**
- `monetization_sprint.py` import issues
- `compute_delta.py` format mismatches
- Failing tests/CI around MergeProof scripts

**Continuously:**
- Ensure `verify_claim.py` stays strict
- Improve script ergonomics (CLI flags), but avoid changing semantics

### 3.4 CU3 - Data & Experiments Scientist

**Consume `monetization_log_*.csv` and build:**
- Simple dashboards
- EV recalculation scripts
- Experiment ranking improvements

**Propose:**
- Updated priors in `EXPERIMENTS_MERGEPROOF.yaml`
- New experiment designs (new segments, sequences) as **PRs**

**Role:** Tuning "weights" based on logged data

### 3.5 CU4 - Adversarial Analysis & Integration

**Adversarial Analysis:**
- K/I/O assessment of all claims and components
- Identify hallucinations and regressions
- Statistical rigor validation

**Integration:**
- Ensure production protocol alignment
- Verify Scientific Gate integration
- Document gaps and risks

### 3.6 CC1 / CC2 - Long-horizon R&D

**CC1 - Productization R&D:**
- Build report generation engine (JSON harness → Markdown/PDF)
- Research AI summarization (flaky tests, grouping failures)

**CC2 - Scientific Gate / MLOps R&D:**
- Research statistical significance testing
- Drift detection and guardrail metrics
- Promotion policies for noisy metrics

**Rule:** CU agents = shipping and logging. CC agents = new capabilities and stronger gates.

---

## 4. Guardrails for "AI-speed, 0 Regression"

### 4.1 CI / Git / Branch Protection

**Branch Protection on `main`:**
- Required checks:
  - Scientific Gate workflow (`aican-scientific-gate.yml`)
  - MergeProof CI jobs (`verify_claim.py`, `mergeproof_readiness_check.py`)
- No direct pushes to `main`
- Only merges via PR
- Only auto-merge via Scientific Pruner once checks are green

**R&D Branches:**
- Clearly named: `lab/*`, `experiments/*`
- Can use Cursor 2.x multi-agent, Agent Review
- Merging to `main` still requires CI + gate

### 4.2 Claims & Offer Guardrails

**Claims Must Be Backed by Experiments:**
- Strong claims (e.g., "ready-to-merge PRs", "4x faster CI reviews") must cite:
  - `PRODUCTION` or `CANDIDATE` experiment
  - Supporting metrics
- `verify_claim.py` enforces mechanically

**Clear "NOT GUARANTEED" Wording:**
- Not backed by experiments → "we aim to..." / "we focus on..." (not guarantees)

**Pricing Changes → Experiment Changes:**
- Price adjustments must:
  - Update corresponding experiment(s) in `EXPERIMENTS_MERGEPROOF.yaml`
  - Pass `check_monetization_config.py` and `mergeproof_readiness_check.py`

### 4.3 R&D Guardrails

**DevAge Experiments Must Log or Die:**
- No promotion if:
  - No logged data
  - Not through `measure_monetization_experiments.py` with sufficient n

**R&D Changes Can't Touch Core Guardrail Scripts Without PR:**
- Protected code: `verify_claim.py`, `mergeproof_readiness_check.py`, `scientific_pruner.py`
- Changes require PR with explicit mention: "Guardrail change: <summary>"

**Cursor Agent Review = Advisory Only:**
- In-editor Agent Review is a dev tool, not arbiter
- Authoritative signal: CI pipeline + experiments + logs

---

## 5. Production Protocol: Generate Revenue Now

### Phase 1: Use Validated System (NOW)

**Pre-conditions:**
1. ✅ Scientific Gate green
2. ✅ Telemetry bus operational
3. ✅ Experiment registry in place
4. ⚠️ Stripe/webhook: Verify manually (out of scope for this environment)

**Experiment M-20251121-001: MergeProof CI Pilot (Warm Outbound)**
- Owner: CG/CU1
- 10 total sends (5 LinkedIn, 5 warm email) to high-fit founders/CTOs
- Offer: 1-month paid MergeProof CI pilot (~$300)
- Success: ≥1 paid pilot within 14 days, ≥20% reply rate

**Experiment M-20251121-002: Client Zero (Internal Dogfood)**
- Owner: CU2
- Run MergeProof harness on A-iCan/AiCan_2.0 for baseline
- Apply improvements over 2 weeks
- Run post harness
- Generate case study

### Phase 2: Build Automation (Parallel - CC1/CC2)

**CC1 Tasks:**
- Test and refine `audit_wrapper.py`
- Test and refine `validate_mergeproof_claims.py`
- Verify `append_science_notebook.py` integration
- Add minimal pytest tests

**CC2 Tasks:**
- Verify Guardrail 11 in CI
- Test notebook sanity check
- Ensure CI fails if critical scripts missing

### Phase 3: Promotion (After 2-3 Case Studies)

**Criteria:**
- At least 2-3 logged engagements with before/after metrics
- All metrics in JSONL science notebook
- Validation pipeline automated
- Scientific Gate passing with Guardrail 11

**Then:**
- Update sales copy: "Scientifically validated for these use cases"
- Update pricing based on actual EV/hour
- Create case study summaries from science notebook

---

## 6. Terminal / To-Do Summary

### Immediate Actions (Terminal-Ready)

```bash
# 1. Verify Scientific Gate passing locally
cd /Users/nguythe/DevAge/worktrees/cu1-merge-deploy
python3 scripts/verify_claim.py --strict
python3 scripts/mergeproof_readiness_check.py
python3 scripts/monetization_experiment_check.py

# 2. Generate sprint plan
python3 scripts/monetization_sprint.py

# 3. Create experiment files (see below)
# 4. Start Phase 1 outbound (CG/CU1)
```

### Experiment File Templates

**File:** `experiments/monetization/M-20251121-001-mergeproof-ci-pilot.md`

See: `DevAge/coordination/MERGEPROOF_PRODUCTION_PROTOCOL.md` Section 2.2

**File:** `experiments/monetization/M-20251121-002-client-zero-mergerepo.md`

See: `DevAge/coordination/MERGEPROOF_PRODUCTION_PROTOCOL.md` Section 2.3

---

## 7. Adversarial K/I/O Assessment

### ✅ KEEP (Core Primitives - Do Not Destabilize)

1. **Scientific Gate CI**
   - `.github/workflows/aican-scientific-gate.yml`
   - `scripts/scientific_pruner.py`
   - Monetization experiment schema check

2. **Monetization Experiment Loop**
   - `experiments/monetization/` directory
   - `scripts/monetization_experiment_check.py`

3. **Telemetry → Bus**
   - `aican/monetization/bus_event_publisher.py`
   - `scripts/api/leads_mergeproof.py`
   - `bus/events.jsonl`

4. **MergeProof Harness**
   - `scripts/mergeproof_test_harness.py` (healthy, exit 0)

### ⚠️ INTEGRATE (Standard Operating Procedure)

1. **Experiment-first outbound** - Every campaign must have experiment file
2. **Lead logging as ground truth** - Only `bus/events.jsonl` is real data
3. **Harness as gate for technical claims** - Baseline/post required
4. **Audit trail** - Keep decision log

### ❌ OMIT / QUARANTINE

1. **Overstated marketing claims** - No "production-ready", "fully automated", "guarantees"
2. **Unverified Stripe/revenue claims** - Until webhook verified, use Bayesian ranges
3. **Autopilot not tied to experiment loop** - Future R&D only

---

**Status:** Protocol active. Production track locked behind Scientific Gate. R&D track can experiment freely but must pass gate to reach production.

**Next:** Execute Phase 1 experiments (M-20251121-001, M-20251121-002) while CC1/CC2 build automation in parallel.

