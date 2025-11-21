# MergeProof CI Orchestrator v2 Specification
**Date:** 2025-11-21  
**Status:** ✅ IMPLEMENTATION COMPLETE  
**Authority:** CU4 Adversarial Analysis

---

## Executive Summary

**Decision:**
> **CI Bot v2 = Thin orchestrator/reporter on top of validated stack. NOT another gate.**

**Validated Stack (Single Source of Truth):**
- ✅ Scientific Gate + Scientific Pruner (already extended with MergeProof awareness)
- ✅ MergeProof Readiness Check + Monetization Gate
- ✅ Experiment Lifecycle + Monetization Infrastructure
- ✅ Dev Scientific Method

**What Was Implemented:**
- ✅ `scripts/mergeproof_ci_orchestrator.py` - Pure reporter/orchestrator
- ✅ Reads from validated stack (read-only)
- ✅ Emits events to `bus/events.jsonl`
- ✅ Writes `bus/READY_TO_PASTE_CI_BOT_SUMMARY_YYYYMMDD.md`
- ✅ **NEVER returns non-zero exit code** - pure reporting, no gating

---

## 1. K/I/O Assessment

### ✅ KEEP (K) - Validated Stack as Single Source of Truth

**Core Scientific/Monetization Stack:**
- ✅ `scripts/scientific_pruner.py` (already extended with MergeProof awareness)
- ✅ `.github/workflows/aican-scientific-gate.yml`
- ✅ `scripts/mergeproof_readiness_check.py`
- ✅ `scripts/mergeproof_monetization_gate.py`
- ✅ `scripts/verify_claim.py`
- ✅ `scripts/check_monetization_config.py`

**Experiment Lifecycle:**
- ✅ `DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml`
- ✅ `scripts/monetization_sprint.py`
- ✅ `DevAge/tools/ultra_audit_crm.py`
- ✅ `manage_experiment_lifecycle.py` (if exists)

**Dev Scientific Method:**
- ✅ `scripts/dev_scientific_method_harness.py`
- ✅ `scripts/scientific_method_kio_analysis.py`
- ✅ `aican_dev/dev_scientific_method.py`

**Conclusion:**
These are the **validated system and protocol**. Do NOT duplicate or bypass.

---

### ⚠️ INTEGRATE (I) - Thin Orchestrator/Reporter Layer

**1. Daily Orchestrators:**
- ✅ `scripts/run_daily_systems.sh`
- ✅ `scripts/daily_orchestrator.py`
- ✅ `scripts/run_agent_health_and_monetization.sh`
- **CI Orchestrator integrates here**, not as separate pipeline

**2. MergeProof CI Orchestrator (NEW):**
- ✅ `scripts/mergeproof_ci_orchestrator.py`
- **Role:** Thin orchestrator + reporter:
  - Reads from validated stack (read-only)
  - Emits structured events into `bus/events.jsonl`
  - Writes `bus/READY_TO_PASTE_CI_BOT_SUMMARY_YYYYMMDD.md`
  - **NO gating logic** - pure reporting

**3. Event Bus:**
- ✅ `bus/events.jsonl` - Cross-agent coordination fabric
- ✅ CI orchestrator outputs post into bus, not new silos

---

### ❌ OMIT (O) - Do NOT Resurrect

**1. Standalone MergeProof CI Bot as Another Gate:**
- ❌ `scripts/mergeproof_ci_bot.py` (archived) - **DO NOT RESURRECT**
- ❌ `.github/workflows/mergeproof-ci-bot.yml` (archived) - **DO NOT RESURRECT**
- Both explicitly marked as **regressions** and archived

**2. Any New Workflow That Re-implements Gating Logic:**
- Must NOT add new pass/fail logic
- Must delegate entirely to validated stack
- Only observability / reporting allowed

**3. Re-inflated, Unvalidated Claims:**
- "ready-to-merge" guarantees
- 24h SLA, GDPR/CCPA claims not covered by tests
- Already pruned once; re-introducing is regression

---

## 2. Functional Specification

### 2.1 Inputs (Read-Only)

**GitHub API (read-only):**
- PR metadata (branch, labels, touched files)
- Status of `aican-scientific-gate` workflow

**Files/Scripts (read-only):**
- `EXPERIMENTS_MERGEPROOF.yaml`
- `EXPERIMENTS_MERGEPROOF_STATUS.md` (if exists)
- KIO analyses (KIO framework docs + KIO scores)
- Monetization logs (CSV/JSON) with experiment results

**Bus (read-only for historical signals):**
- `bus/events.jsonl` for historical signals
- `bus/STATUS_CU*_*.md`, `bus/READY_TO_PASTE_*` for coordination

### 2.2 Outputs (Reporting Only)

**1. PR-scoped status summaries:**
- Human-readable summary:
  * Which guardrails ran & passed/failed
  * Which experiments this PR touches
  * K/I/O classification for each affected experiment
- **NO additional pass/fail logic** - only mirrors what Scientific Gate & Pruner decided

**2. Daily "MergeProof CI Health" snapshot:**
- For each monetization-related PR merged in last N days:
  * Gate statuses (Scientific gate pass/fail, pruner actions)
  * Corresponding experiments & statuses
  * Any violations (e.g., claims changed without matching EXPERIMENTS entry)

**3. Monetization execution prompts:**
- Identify **ACTIVE / READY** experiments with `channel` fields
- Generate **ready-to-execute next actions** for these experiments

### 2.3 Critical Constraint

> This orchestrator **NEVER returns a nonzero exit code** based on its own logic. It is pure reporting. All blocking happens in:
> - `.github/workflows/aican-scientific-gate.yml`
> - `scripts/scientific_pruner.py`
> - `scripts/mergeproof_readiness_check.py`
> - `scripts/verify_claim.py`
> - `scripts/mergeproof_monetization_gate.py`

---

## 3. Implementation

### 3.1 File: `scripts/mergeproof_ci_orchestrator.py`

**Status:** ✅ **IMPLEMENTED**

**CLI Commands:**
```bash
# Daily summary
python3 scripts/mergeproof_ci_orchestrator.py --daily

# PR summary
python3 scripts/mergeproof_ci_orchestrator.py --pr-number 123 --pr-branch feature/mergeproof --pr-files file1.py file2.md

# Experiments status
python3 scripts/mergeproof_ci_orchestrator.py --experiments-status

# Custom output paths
python3 scripts/mergeproof_ci_orchestrator.py --daily --output-json summary.json --output-markdown summary.md
```

**Core Responsibilities:**
1. Read current experiment & lifecycle state (from `EXPERIMENTS_MERGEPROOF.yaml`)
2. Read CI/guardrail state (from GitHub API or local git logs)
3. Compute non-blocking summaries (no gating logic)
4. Write bus events + ready-to-paste summaries

**Features:**
- ✅ K/I/O classification of experiments
- ✅ PR-scoped summaries (which experiments touched, guardrail status)
- ✅ Daily health snapshots (experiments by status, ready for execution)
- ✅ Monetization execution prompts (top EV/hour experiments)
- ✅ Bus event emission (structured JSONL)
- ✅ Markdown summary generation (ready-to-paste format)

---

## 4. Integration Points

### 4.1 Daily Systems Integration

**Option A: Extend `scripts/daily_orchestrator.py`**
- Add call to `mergeproof_ci_orchestrator.py --daily`
- Non-blocking step (always succeeds)

**Option B: Add to `scripts/run_daily_systems.sh`**
- Add step: `python3 scripts/mergeproof_ci_orchestrator.py --daily || true`
- `|| true` ensures it never fails the daily run

**Option C: Add to `scripts/run_agent_health_and_monetization.sh`**
- Add step: `python3 scripts/mergeproof_ci_orchestrator.py --daily || true`
- Non-blocking monetization reporting

---

### 4.2 CI Integration (Optional - Read-Only Reporting)

**If added to CI workflow:**
- Add **non-blocking** step in `.github/workflows/aican-scientific-gate.yml`:
  ```yaml
  - name: 📊 MergeProof CI Orchestrator (Reporting Only)
    if: always()  # Always run, even if previous steps failed
    continue-on-error: true  # Never fail CI
    run: |
      python3 scripts/mergeproof_ci_orchestrator.py --pr-number ${{ github.event.pull_request.number }} --pr-branch ${{ github.head_ref }} || true
  ```

**Critical:** This step must **never** block merges. It's pure reporting.

---

## 5. Parallel Lanes: Production vs R&D

### Lane A - Production Monetization (High-EV, Minimal Code Change)

**CU1 - Monetization Sprint Execution:**
- Run `scripts/monetization_sprint.py`
- Pick **P0/P1 experiments** (LinkedIn, warm emails, Show HN)
- Log outcomes to monetization logs
- Ensure N progresses toward 30+ for at least one experiment

**CU2 - CRM + Pipeline Tracking:**
- Normalize leads using `ultra_audit_crm.py`
- Keep lead status updated
- Export metrics for lifecycle management

**CU3 - Experiment Lifecycle Updater:**
- Generate validation reports for executed experiments
- Run `manage_experiment_lifecycle.py`
- Promote experiments: `idea → running → candidate → production | pruned`

---

### Lane B - R&D: CI Orchestrator + DX (No Regressions Allowed)

**CU4 - MergeProof CI Orchestrator Implementation:**
- ✅ **COMPLETE:** `scripts/mergeproof_ci_orchestrator.py` implemented
- **Next:** Wire into daily systems (non-blocking)

**CC1 / CC2 - Validation & Guardrail Enforcement:**
- Run: `check_monetization_config.py`, `verify_claim.py --strict`
- Confirm: No new claims or experiments bypass the gate
- Confirm: CI workflows remain passing even if orchestrator fails

**CU3 - DX Fix (Agent Review):**
- Verify project root: `git rev-parse --show-toplevel`
- Set Cursor "Project Root" explicitly to `AiCan_2.0` repo root
- Re-run Agent Review to verify `git diff` runs cleanly

---

## 6. Terminal Command Checklist

```bash
# 0. Ensure you're in the correct repo root
cd /Users/nguythe/DevAge/worktrees/cu1-merge-deploy
git rev-parse --show-toplevel  # should print .../AiCan_2.0

# 1. Verify validated stack is present
python3 << 'PY'
from pathlib import Path
required = [
    "scripts/scientific_pruner.py",
    "scripts/mergeproof_readiness_check.py",
    "DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml",
    "scripts/monetization_sprint.py",
]
for f in required:
    print(f"{'✅' if Path(f).exists() else '❌'} {f}")
PY

# 2. Test CI orchestrator (non-blocking)
python3 scripts/mergeproof_ci_orchestrator.py --daily
python3 scripts/mergeproof_ci_orchestrator.py --experiments-status

# 3. Production lane - monetization sprint
python3 scripts/monetization_sprint.py

# 4. Check monetization config + claims
python3 scripts/check_monetization_config.py
python3 scripts/verify_claim.py --strict

# 5. R&D lane - verify orchestrator integration
# (CU: verify orchestrator is called in daily systems, non-blocking)
grep -r "mergeproof_ci_orchestrator" scripts/run_daily_systems.sh scripts/daily_orchestrator.py scripts/run_agent_health_and_monetization.sh || echo "Not yet integrated"

# 6. Run daily systems to verify nothing regresses
bash scripts/run_daily_systems.sh
bash scripts/run_agent_health_and_monetization.sh

# 7. Cursor 2.1 Agent Review DX fix (local)
git rev-parse --show-toplevel  # verify root
# If incorrect, reopen Cursor workspace at AiCan_2.0 repo root and retry Agent Review
```

---

**Status:** ✅ IMPLEMENTATION COMPLETE  
**Next:** CU wires orchestrator into daily systems (non-blocking), then executes production monetization lane

