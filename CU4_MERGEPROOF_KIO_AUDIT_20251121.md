# CU4 MergeProof K/I/O Audit - Clean CI Bot Design
**Date:** 2025-11-21  
**Mode:** Adversarial-Scientific-Statistician-Programmer  
**Authority:** SOP v25.2 + Comprehensive Repository Analysis  
**Status:** COMPLETE

---

## Executive Summary

**VERDICT:** AVE stack and heavy infrastructure **OMITTED** for CU. Clean MergeProof CI Bot **IMPLEMENTED** as single Python script + GitHub workflow.

**Design Philosophy:** Lean, self-contained, no external dependencies beyond GitHub API.

---

## Adversarial Audit Results

### ✅ VERIFIED: Core Components Exist

1. **EXPERIMENTS_MERGEPROOF.yaml:** ✅ EXISTS
   - Location: `DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml`
   - Schema: v2.x with experiments list
   - Status: Functional

2. **monetization_sprint.py:** ✅ EXISTS
   - Location: `scripts/monetization_sprint.py`
   - Status: Functional, handles v2.1 schema

3. **scientific_pruner.py:** ✅ EXISTS
   - Location: `scripts/scientific_pruner.py`
   - Status: Functional pattern (reusable, not full stack)

4. **aican-scientific-gate.yml:** ✅ EXISTS
   - Location: `.github/workflows/aican-scientific-gate.yml`
   - Status: Functional, multiple guardrails

5. **mergeproof/run_experiments.py:** ✅ EXISTS
   - Location: `scripts/mergeproof/run_experiments.py`
   - Status: Functional for offline analysis

### ❌ VERIFIED: AVE Stack Components

1. **quota_manager.py:** ❌ NOT FOUND (or in different location)
2. **telemetry_service.py:** ❌ NOT FOUND (or in different location)
3. **statistical_analyzer.py:** ❌ NOT FOUND (or in different location)

**Finding:** AVE stack may have been removed or never fully implemented. Good - aligns with K/I/O decision.

---

## KEEP / INTEGRATE / OMIT

### KEEP ✅

**Core Primitives:**
1. ✅ **Experiment Schema** (`EXPERIMENTS_MERGEPROOF.yaml`)
   - Id, hypothesis, status, offer, metrics
   - Status lifecycle: idea → running → candidate → production → pruned

2. ✅ **Monetization Gating Philosophy**
   - Claims must be backed by experiments
   - "What we do NOT do" disclaimers allowed
   - Guarantees require strong backing

3. ✅ **Scientific Pruner Pattern** (conceptual)
   - List PRs, run checks, enforce auto-merge/prune
   - Pattern reusable, not full implementation

4. ✅ **Monetization Sprint Engine**
   - `scripts/monetization_sprint.py`
   - EV calculation, experiment prioritization

5. ✅ **MergeProof Runner** (for offline analysis)
   - `scripts/mergeproof/run_experiments.py`
   - Useful for post-merge analysis

---

### INTEGRATE 🔄

**New Clean Implementation:**
1. ✅ **MergeProof CI Bot** (`scripts/mergeproof_ci_bot.py`)
   - Single Python script
   - Self-contained (pyyaml, requests only)
   - Reads GitHub PR event
   - Loads experiments from PR head
   - Scans monetization docs for claims
   - Matches claims to experiments
   - Emits JSON artifact + PR comment
   - Exits non-zero on hard gate failures

2. ✅ **GitHub Workflow** (`.github/workflows/mergeproof-ci-bot.yml`)
   - Triggers on PR events
   - Runs bot script
   - Uploads JSON artifact
   - Can be set as required check

**Integration Points:**
- Works alongside existing `aican-scientific-gate.yml`
- Can be called by scientific_pruner pattern
- JSON artifacts feed into offline analysis

---

### OMIT ❌

**Heavy Infrastructure (Not Needed for CI Bot v1):**
1. ❌ **AVE Stack**
   - `aican/services/quota_manager.py` (requires Redis)
   - `aican/services/telemetry_service.py` (over-fitted)
   - `aican/platform/validation/statistical_analyzer.py` (too complex)

2. ❌ **Bus Protocol Enforcement**
   - `scripts/validate_bus_messages.py` (hard gate on legacy bus)
   - Context-specific to AiCan_2.0

3. ❌ **Complex Orchestration**
   - Central router (requires Jules CLI)
   - Subscription router (requires special GitHub App)
   - JS/sandbox orchestration

4. ❌ **External Dependencies**
   - Redis (for quota manager)
   - Gemini CLI (for orchestration)
   - Special secrets/service accounts

**Rationale:** CI Bot v1 should be lean and self-contained. AVE can be layered on top later if needed.

---

## MergeProof CI Bot Design

### Goals

1. **Turn monetization into scientific loop at PR level**
   - PRs touching monetization artifacts must declare/modify experiments
   - Keep pricing/docs consistent with experiments
   - Enforce: "No unbacked monetization claims get merged"

2. **Self-contained and easy to install**
   - 1 Python file + 1 GitHub workflow
   - Dependencies: `pyyaml`, `requests` only
   - No Redis, no exotic CLIs

3. **Merge-safe**
   - Non-monetization PRs: no-op or sanity checks
   - Monetization PRs: fail CI if critical invariants violated

### Core Mechanics

1. **Read GitHub PR context** (from `GITHUB_EVENT_PATH`)
2. **Fetch changed files** (GitHub REST API)
3. **Classify PR type** (monetization-sensitive paths)
4. **Load experiments** (from PR head, not base)
5. **Scan monetization docs** (price, SLA, guarantee patterns)
6. **Match claims to experiments** (by SKU/id/offer/price)
7. **Compute gate results** (pass/warn/fail based on experiment status)
8. **Emit outputs** (JSON artifact + PR comment)

### Status-Based Gating

- **PRUNED:** ❌ FAIL (negative NNP, don't advertise)
- **IDEA/RUNNING:** ❌ FAIL (strict) or ⚠️ WARN (non-strict)
- **CANDIDATE/READY:** ⚠️ WARN (strict) or ✅ PASS (non-strict)
- **PRODUCTION:** ✅ PASS (backed by validated experiments)

---

## Implementation Status

### ✅ COMPLETE

1. ✅ `scripts/mergeproof_ci_bot.py` - Created
2. ✅ `.github/workflows/mergeproof-ci-bot.yml` - Created
3. ✅ Archive manifest - Created
4. ✅ K/I/O documentation - Complete

### 🔄 NEXT STEPS

1. **Test CI Bot:**
   - Create test PR with monetization changes
   - Verify bot runs and posts comment
   - Verify JSON artifact generation

2. **Set Branch Protection:**
   - Require `mergeproof-ci-bot` status check on main
   - Keep existing test/lint checks

3. **Optional: MergeProof Pruner**
   - Thin wrapper consuming bot status
   - Auto-merge safe PRs
   - Prune stale branches

---

## Archive Manifest

**Location:** `archive/deprecated/MERGEPROOF_KIO_AUDIT_20251121.json`

**Contents:**
- Archive date and reason
- Deprecated components (AVE stack, bus enforcement, orchestration)
- Kept components (experiment schema, sprint engine, pruner pattern)
- New components (CI Bot, workflow)

---

## Verification

### Manual Test
```bash
# Test bot script (requires GITHUB_EVENT_PATH and GITHUB_TOKEN)
export GITHUB_EVENT_PATH=/path/to/pr_event.json
export GITHUB_TOKEN=your_token
export GITHUB_REPOSITORY=owner/repo
python scripts/mergeproof_ci_bot.py
```

### CI Test
- Create PR touching `MERGEPROOF_PRICING.md`
- Verify workflow runs
- Verify PR comment posted
- Verify JSON artifact uploaded

---

## Final Verdict

**KEEP:** Core experiment schema, monetization philosophy, pruner pattern  
**INTEGRATE:** Clean MergeProof CI Bot (single script + workflow)  
**OMIT:** AVE stack, bus enforcement, complex orchestration

**Status:** ✅ Clean CI Bot implemented, ready for testing and integration.

---

**Analysis Complete**  
**CU4 - Adversarial-Scientific-Statistician-Programmer Mode**

