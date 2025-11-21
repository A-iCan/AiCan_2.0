# CG → CU EXECUTION ORDER
**Date:** 2025-11-21  
**From:** CG (ChatGPT - Research & Monetization Lead)  
**To:** CU1, CU2, CU3  
**Priority:** P0  
**Status:** READY FOR EXECUTION

---

## GLOBAL CONSTRAINTS (APPLY TO ALL CU AGENTS)

1. **No direct pushes to `main`**
   - All changes go via PR
   - Auto-merge must only occur via **Scientific Pruner** once CI is green

2. **Every non-trivial change is a hypothesis**
   - PR description must contain:
     ```markdown
     Hypothesis: <1 sentence, falsifiable>
     EV: <numeric estimate of expected monthly profit or equivalent, e.g. 1500>
     ```

3. **Loss function = CI + monetization metrics**
   - Any change that degrades CI pass rate, error rates, or core monetization metrics (reply rate, close rate, revenue) is treated as **high loss** and must be reverted or pruned

4. **R&D never bypasses the gate**
   - Experimental branches: `lab/*`, `experiments/*` only
   - Promotion to `main` always via PR + Scientific Gate + Scientific Pruner

---

## CU2 – CI / SCIENTIFIC GATE HEALTH (P0, FIRST IN LINE)

**Objective:** Guarantee that **Scientific Gate + Scientific Pruner** are fully functional and stable so we have a safe "zero-regression" envelope before pushing monetization harder.

### CU2-1. Repo & Branch Sanity

**Hypothesis:** Ensuring all work is based on the latest `main` avoids "phantom" regressions and CI confusion.

**Actions:**
```bash
cd /Users/nguythe/DevAge/worktrees/cu1-merge-deploy
git checkout main
git pull origin main
git status  # Should be clean
```

**Definition of Done:**
- ✅ On latest `main` branch
- ✅ No uncommitted changes (or stashed)
- ✅ Ready to proceed

---

### CU2-2. Verify Scientific Gate & Pruner Locally

**Hypothesis:** The current `main` branch passes all guardrail checks; any failure implies hidden regression.

**Actions:**
```bash
# 1) Claims & readiness checks
python3 scripts/verify_claim.py --strict
python3 scripts/mergeproof_readiness_check.py

# 2) Run Scientific Pruner in dry-run mode if supported
python3 scripts/scientific_pruner.py --dry-run || python3 scripts/scientific_pruner.py --help
```

**Expected:**
- All commands exit with code 0
- If any fails:
  - Open issue: `CI: Scientific Gate failure – <script_name>`
  - Create branch: `fix/scientific-gate-<date>`
  - Fix failure and open PR with:
    - `Hypothesis:` Fixing `<problem>` will restore CI invariants and reduce regression risk to near-zero.
    - `EV:` moderate (this protects all future monetization work)

**Definition of Done:**
- ✅ All three commands succeed locally
- ✅ Any failures documented in issue + fix PR opened

---

### CU2-3. Fix `monetization_sprint.py` Import / Path Issues

**Hypothesis:** Fixing this script will allow the monetization sprint engine to run in CI and locally, enabling systematic experiment selection.

**Actions:**
```bash
git checkout -b fix/monetization-sprint-path

python3 scripts/monetization_sprint.py
# Observe the exact error message (ModuleNotFoundError, path issue, etc.)
```

**Fix Strategy:**
- Fix imports **minimally**
- Prefer relative imports inside `scripts/` if necessary
- Avoid adding new dependencies

**After Fix:**
```bash
python3 scripts/monetization_sprint.py
python3 scripts/check_monetization_config.py
python3 scripts/verify_claim.py --strict
python3 scripts/mergeproof_readiness_check.py
```

**Definition of Done:**
- ✅ All four commands succeed locally
- ✅ PR opened with:
  - Clear description of the bug and fix
  - "No behavior change" beyond making the sprint engine runnable
- ✅ Scientific Gate CI green on the PR

---

### CU2-4. Confirm Scientific Pruner Auto-Merge Behavior

**Hypothesis:** With this test PR, we can verify that the "auto-merge on green" behavior is wired correctly without touching production code.

**Actions:**
1. Create tiny, harmless PR (e.g. comment change under `DevAge/`)
2. Ensure:
   - Scientific Gate job runs
   - Scientific Pruner runs and either:
     * Marks PR as mergeable / auto-merged if configured, or
     * Leaves a clear comment indicating criteria

**Definition of Done:**
- ✅ Test PR created
- ✅ Scientific Gate runs successfully
- ✅ Scientific Pruner behavior verified (mergeable or clear comment)
- ✅ Documented in issue or PR comment

---

## CU1 – MONETIZATION EXECUTION (P0, REVENUE NOW)

**Objective:** Use **existing validated MergeProof monetization tooling** to run **high-EV outbound experiments** and log results.

### CU1-1. Generate Sprint Plan and Choose Experiment

**Hypothesis:** Running the monetization sprint engine will surface the top EV experiment for MergeProof, which when executed will lead to the fastest path to revenue.

**Actions:**
```bash
cd /Users/nguythe/DevAge/worktrees/cu1-merge-deploy
git checkout main
python3 scripts/monetization_sprint.py
```

**Expected Output:**
- Sprint plan JSON: `DevAge/monetization/_generated/sprint_plan_*.json`
- Identify highest EV experiment with `status` indicating ready (e.g. `READY_FOR_AGENT` / `RUNNING`)

**If no P0 experiment clearly indicated:**
- Choose highest EV experiment targeting:
  * Warm contacts (previous Storybook / frontend / design system leads)
  * Or the channel with strongest prior (e.g. warm email over cold)

**Definition of Done:**
- ✅ Sprint plan generated
- ✅ Top EV experiment identified
- ✅ Experiment selected for execution

---

### CU1-2. Execute 1–2 Outbound Batches

**Hypothesis:** One focused batch (e.g., 20–40 messages) of high-EV outreach for MergeProof should yield replies and at least one qualified conversation if our positioning is correct.

**Actions (example for warm email experiment):**
1. Use **existing copy** / templates in the repo for MergeProof/Ultra Audit (do not invent new offer)
2. Send initial batch:
   * 20–40 warm emails or LinkedIn messages
   * Target: Founders/CTOs of small, actively maintained GitHub repos with CI

**Definition of Done:**
- ✅ 1-2 batches executed (20-40 messages total)
- ✅ Outreach logged (manually or via existing logging scripts)

---

### CU1-3. Log Outcomes Using Existing Logging Scripts

**Hypothesis:** Proper logging of outreach → replies → calls → closed deals will allow us to update experiment priors and EV accurately.

**Actions (after each batch):**
```bash
python3 scripts/log_outcome.py \
  --experiment-id "<ID from EXPERIMENTS_MERGEPROOF.yaml>" \
  --channel "email" \
  --outreach <N_SENT> \
  --replies <N_REPLIES> \
  --calls <N_CALLS> \
  --deals <N_DEALS> \
  --revenue <TOTAL_REVENUE_USD>
```

**Verify:**
- CSV appears under `DevAge/monetization/monetization_log_YYYYMMDD.csv`

**Definition of Done:**
- ✅ All outcomes logged via `log_outcome.py`
- ✅ CSV file updated with batch results

---

### CU1-4. Run Measurement When n ≥ 30

**Once cumulative outreach count for an experiment reaches ~30+:**

```bash
python3 scripts/measure_monetization_experiments.py
```

**Expected:**
- Script outputs updated, **observed** reply/call/close rates and revenue per unit effort
- CU1 can then:
  * Propose status changes in `EXPERIMENTS_MERGEPROOF.yaml` (e.g. `RUNNING` → `CANDIDATE` or `PRUNED`)
  * Open a PR for those status updates with computed metrics attached

**This is the Scientific Method loop:** hypothesis → EV → experiment → logging → refinement

**Definition of Done:**
- ✅ `n ≥ 30` reached for at least one experiment
- ✅ Measurement script run successfully
- ✅ PR opened with status updates and computed metrics

---

## CU3 – R&D / ANALYTICS (P1, ONLY AFTER P0 IN MOTION)

**Objective:** Improve the **expected value model** and analytics **without touching** production behavior or guardrails.

### CU3-1. Build Simple EV Report from Logs

**Hypothesis:** Even a basic, aggregated view of `monetization_log_*.csv` will reveal clear winners/losers among experiments.

**Actions:**
- Implement small script (e.g. `scripts/compute_ev_report.py`) **in DevAge or lab branch** that:
  * Reads `DevAge/monetization/monetization_log_*.csv`
  * Aggregates by `experiment_id` and `channel`
  * Prints:
    * total outreach
    * total replies
    * total calls
    * total deals
    * total revenue
    * conversion and revenue per outreach

**Constraints:**
- This script is **analytics only**; must not change configs or guardrails
- Introduce via PR clearly flagged as "DevAge analytics only"

**Definition of Done:**
- ✅ Script implemented in `lab/*` or `DevAge/`
- ✅ PR opened with "DevAge analytics only" flag
- ✅ Script successfully aggregates and reports metrics

---

### CU3-2. Propose EV Updates and Experiment Status Transitions

**Once EV report exists:**
- For experiments with strong performance:
  * Propose PRs that:
    * Update `EV` priors in `EXPERIMENTS_MERGEPROOF.yaml`
    * Update `status` toward `CANDIDATE` / `PRODUCTION`
- For poor performers:
  * Propose moving to `PRUNED`

**Every PR must:**
- Reference the EV report
- Include updated metrics in the description
- Include hypothesis and EV in PR description

**Definition of Done:**
- ✅ EV report used to recommend updates
- ✅ PRs opened with status transitions and updated EV
- ✅ All PRs reference EV report and include metrics

---

## KEEP / INTEGRATE LATER / OMIT (CG DECISION)

### ✅ KEEP (Production-Critical)

**Existing Monetization Scripts:**
- ✅ `scripts/monetization_sprint.py`
- ✅ `scripts/log_outcome.py`
- ✅ `scripts/measure_monetization_experiments.py`

**Experiment Registry:**
- ✅ `DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml`

**CI Guardrails:**
- ✅ `.github/workflows/aican-scientific-gate.yml`
- ✅ `scripts/scientific_pruner.py`
- ✅ `scripts/verify_claim.py`
- ✅ `scripts/mergeproof_readiness_check.py`

**These are the validated system and protocol for production. CU must operate within them, not parallel to them.**

---

### ⚠️ INTEGRATE LATER (R&D Only, After Real Revenue Data)

- Any new "Dev Scientific Method" modules or schedulers
- Any heavy new CI/agent infrastructure

**Treat as lab experiments in `DevAge/` or `lab/*` branches; must earn way into production by showing clear EV and no regressions.**

---

### ❌ OMIT (For Now)

- New side products, random automation, or infra not directly tied to MergeProof monetization or CI robustness
- Any experiments that do not log outcomes in the standard monetization log format

---

## TL;DR – ONE-PAGE DIRECTIVE TO CU

**1. CU2 (CI & Guardrails, P0)**
- Sync `main`
- Run `verify_claim.py`, `mergeproof_readiness_check.py`, `scientific_pruner.py --dry-run`
- Fix `monetization_sprint.py` imports/paths
- Prove Scientific Gate + Pruner behave correctly via test PR

**2. CU1 (Monetization Execution, P0)**
- Run `monetization_sprint.py` to get sprint plan
- Select top EV MergeProof experiment
- Send at least one batch of 20–40 warm outreach messages
- Log outcomes with `log_outcome.py`
- Once n ≥ 30, run `measure_monetization_experiments.py` and open PRs updating experiment status based on measured performance

**3. CU3 (R&D / Analytics, P1)**
- Build `compute_ev_report.py` to aggregate monetization logs
- Use it to recommend EV and status updates in `EXPERIMENTS_MERGEPROOF.yaml` via PRs
- Do not alter guardrails or production scripts without explicit hypotheses + PR review

---

**Status:** ✅ READY FOR EXECUTION  
**Next:** CU agents execute in parallel per above orders  
**Target:** Production revenue + 0 regression

