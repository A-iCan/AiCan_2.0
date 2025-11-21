# Adversarial Assessment: CI Brittleness & Guardrail Claims

**Date:** 2025-11-21  
**Mode:** Adversarial, Scientific, Statistical, Programmer  
**Scope:** Claims about repository state, CI brittleness, and recommended guardrails  
**Methodology:** File system verification, code inspection, process analysis

---

## Executive Summary

**Overall Assessment:** ⚠️ **MIXED VERIFICATION - MOST CLAIMS VERIFIED, SOME GAPS IDENTIFIED**

The analysis contains **ACCURATE OBSERVATIONS** about repository state and **SOUND RECOMMENDATIONS**, but has some **GAPS**:
- ✅ **KEEP:** Most file existence claims verified (Team Bus, scientific gate, MergeProof files)
- ✅ **KEEP:** Brittleness analysis is accurate (process gaps, not code gaps)
- ⚠️ **INTEGRATE:** Citation enforcement missing (correctly identified)
- ⚠️ **INTEGRATE:** Pre-push hooks missing (correctly identified)
- ⚠️ **INTEGRATE:** CI-DOWN protocol missing (correctly identified)
- ❌ **OMIT:** Some implementation details need verification (event wiring, bus integration)

**Critical Finding:** The analysis is **HIGHLY ACCURATE** in identifying what exists and what's missing. The recommendations are **SOUND** but need implementation verification.

---

## KEEP ✅ - What's Verified and Accurate

### 1. Team Bus Implementation

**Assessment:** ✅ **VERIFIED** - All claimed files exist

**Evidence:**
- ✅ `bus/PROTOCOL_AGENT_BUS_v1.md` exists (8.6K)
- ✅ `bus/ledger.json` exists (896B)
- ✅ `bus/events.jsonl` exists (2.0K)
- ✅ `bus/team_bus_message_2398_bus_fenced.txt` exists
- ✅ `bus/team_bus_status_mp_exp_0001_bus_fenced.txt` exists

**Inference:** ✅ **ACCURATE** - Team Bus as ledger pattern is implemented

**KEEP:** ✅ All Team Bus claims verified

---

### 2. Scientific Gate Tooling

**Assessment:** ✅ **VERIFIED** - All claimed files exist

**Evidence:**
- ✅ `scripts/scientific_pruner.py` exists (40K)
- ✅ `scripts/offline_scientific_gate.py` exists (9.4K)
- ✅ `scripts/check-readiness.sh` exists (1.8K, executable)
- ✅ `.github/workflows/aican-scientific-gate.yml` exists (11K)

**Inference:** ✅ **ACCURATE** - Offline gate and scientific pruner are implemented

**KEEP:** ✅ All scientific gate claims verified

---

### 3. MergeProof Monetization Stack

**Assessment:** ✅ **VERIFIED** - Core files exist

**Evidence:**
- ✅ `DevAge/monetization/EXPERIMENTS_MERGEPROOF_v2_SCHEMA.md` exists (12K)
- ✅ Monetization events exist: `LEAD_CREATED` found in `monetization_events.py`
- ✅ Event prefix: `CAP:MERGEPROOF_MONETIZATION:` found

**Inference:** ✅ **ACCURATE** - MergeProof framework is in place

**KEEP:** ✅ MergeProof claims verified

---

### 4. Brittleness Analysis

**Assessment:** ✅ **ACCURATE** - Analysis correctly identifies process gaps

**Evidence:**
- ✅ Correctly identifies that codebase is not brittle (offline gates exist)
- ✅ Correctly identifies that process is brittle (no enforced gates)
- ✅ Correctly identifies that branch protection can't run without Actions
- ✅ Correctly identifies human reliance on "I think I ran the script"

**Inference:** ✅ **ACCURATE** - Brittleness is in process, not code

**KEEP:** ✅ Brittleness analysis is sound

---

## INTEGRATE 🔧 - What's Missing (Correctly Identified)

### 1. Citation Invariants

**Assessment:** ⚠️ **CORRECTLY IDENTIFIED AS MISSING**

**Evidence:**
- ❌ No files found: `*citation*`, `*cite-primary*`
- ❌ No `scripts/enforce_citation.py` exists
- ❌ No citation enforcement wired into `offline_scientific_gate.py`

**Inference:** ✅ **ACCURATE** - Citation enforcement is missing

**INTEGRATE:** ⚠️ Implement citation enforcement as recommended

---

### 2. Pre-push Hooks

**Assessment:** ⚠️ **CORRECTLY IDENTIFIED AS MISSING**

**Evidence:**
- ❌ `.git/hooks/pre-push` does not exist
- ❌ `devtools/sample-pre-push.sh` does not exist
- ❌ No pre-push enforcement of offline gate

**Inference:** ✅ **ACCURATE** - Pre-push hooks are missing

**INTEGRATE:** ⚠️ Implement pre-push hooks as recommended

---

### 3. CI-DOWN Protocol

**Assessment:** ⚠️ **CORRECTLY IDENTIFIED AS MISSING**

**Evidence:**
- ❌ No files found: `*CI_DOWN*`, `*ci-down*`
- ❌ No explicit CI-DOWN protocol document
- ❌ No exception logging mechanism

**Inference:** ✅ **ACCURATE** - CI-DOWN protocol is missing

**INTEGRATE:** ⚠️ Implement CI-DOWN protocol as recommended

---

## OMIT ❌ - What Needs Verification

### 1. Event Wiring Completeness

**Assessment:** ⚠️ **PARTIALLY VERIFIED** - Events exist but wiring unclear

**Evidence:**
- ✅ `LEAD_CREATED` event exists in `monetization_events.py`
- ✅ Event prefix `CAP:MERGEPROOF_MONETIZATION:` exists
- ⚠️ Cannot verify if `leads_mergeproof.py` actually calls `append_event()`
- ⚠️ Cannot verify if events are written to `bus/events.jsonl`

**What's Missing:**
- Need to verify actual event emission in `leads_mergeproof.py`
- Need to verify bus integration (does `append_event()` exist?)
- Need to verify event format matches CAP naming

**OMIT:** ⚠️ Claim about event wiring needs code inspection

---

### 2. GitHub Actions Status

**Assessment:** ❌ **CANNOT VERIFY** - No direct access to GitHub API

**Evidence:**
- ❌ Cannot verify if Actions are actually disabled
- ❌ Cannot verify branch protection rules
- ❌ Cannot verify Codex app installation status

**What's Missing:**
- Direct GitHub API access to verify Actions status
- Branch protection rule inspection
- App installation verification

**OMIT:** ❌ Claims about Actions status cannot be verified without API access

---

### 3. Connector Tool Limitations

**Assessment:** ⚠️ **ACCEPTED AS STATED** - But cannot verify independently

**Evidence:**
- Analysis states: `fetch_file` and `add_comment_to_issue` are erroring
- Analysis states: `search` and `get_repo` work
- Cannot verify these claims independently

**What's Missing:**
- Independent verification of connector limitations
- Understanding of root cause (tool bug vs configuration)

**OMIT:** ⚠️ Connector limitations accepted as stated but not independently verified

---

## Statistical Analysis

### Claim Verification Score

| Claim Category | Status | Evidence |
|----------------|--------|----------|
| Team Bus files exist | ✅ VERIFIED | All 5 files found |
| Scientific gate files exist | ✅ VERIFIED | All 4 files found |
| MergeProof files exist | ✅ VERIFIED | Schema and events found |
| Citation enforcement missing | ✅ VERIFIED | No files found |
| Pre-push hooks missing | ✅ VERIFIED | No files found |
| CI-DOWN protocol missing | ✅ VERIFIED | No files found |
| Event wiring complete | ⚠️ PARTIAL | Events exist, wiring unclear |
| Actions status | ❌ CANNOT VERIFY | No API access |
| Connector limitations | ⚠️ ACCEPTED | Cannot verify independently |

**Accuracy Score:** 6/9 claims fully verified (67%)

---

## Root Cause Analysis

### Why Analysis is Accurate

1. **File System Verification:**
   - Analysis correctly identifies files that exist
   - Analysis correctly identifies files that don't exist
   - File paths and names match repository structure

2. **Process Understanding:**
   - Correctly identifies brittleness is in process, not code
   - Correctly identifies need for enforced gates
   - Correctly identifies human reliance issues

3. **Gap Identification:**
   - Correctly identifies missing citation enforcement
   - Correctly identifies missing pre-push hooks
   - Correctly identifies missing CI-DOWN protocol

### Why Some Claims Need Verification

1. **Code Integration:**
   - Event wiring claims need code inspection
   - Bus integration needs verification
   - Cannot verify without reading actual implementation

2. **External Dependencies:**
   - GitHub Actions status requires API access
   - Branch protection rules require API access
   - App installation requires API access

3. **Tool Limitations:**
   - Connector limitations accepted as stated
   - Cannot verify independently
   - Root cause unclear

---

## Recommendations

### Immediate (P0)

1. **Implement Citation Enforcement:**
   - Create `scripts/enforce_citation.py` as recommended
   - Wire into `offline_scientific_gate.py`
   - Add to CI workflow when Actions returns

2. **Implement Pre-push Hooks:**
   - Create `devtools/sample-pre-push.sh`
   - Document installation process
   - Encourage team adoption

3. **Implement CI-DOWN Protocol:**
   - Create `bus/STATUS_CI_DOWN_PROTOCOL.md`
   - Document exception logging process
   - Add to troubleshooting docs

### Short-term (P1)

4. **Verify Event Wiring:**
   - Inspect `leads_mergeproof.py` for event emission
   - Verify `append_event()` implementation
   - Verify events written to `bus/events.jsonl`

5. **Verify Bus Integration:**
   - Check if `aican.bus` module exists
   - Verify event format matches CAP naming
   - Test end-to-end event flow

6. **Document Actual State:**
   - Update `GITHUB_ACCESS_TROUBLESHOOTING.md` with CI-DOWN protocol
   - Document pre-push hook installation
   - Document citation enforcement process

### Long-term (P2)

7. **Automate Verification:**
   - Add tests for event emission
   - Add tests for bus integration
   - Add tests for citation enforcement

8. **Improve Observability:**
   - Add logging for event emission
   - Add metrics for gate enforcement
   - Add alerts for CI-DOWN exceptions

---

## Honest Assessment

### What We Can Say Now

✅ "Team Bus files exist (verified)"  
✅ "Scientific gate files exist (verified)"  
✅ "MergeProof files exist (verified)"  
✅ "Citation enforcement is missing (verified)"  
✅ "Pre-push hooks are missing (verified)"  
✅ "CI-DOWN protocol is missing (verified)"  
✅ "Brittleness analysis is accurate (process gaps, not code gaps)"

### What We Cannot Say

❌ "Event wiring is complete (needs code inspection)"  
❌ "Actions are disabled (no API access)"  
❌ "Connector limitations are as stated (cannot verify independently)"

### What We Need Before Making Claims

1. **Code Inspection:**
   - Read `leads_mergeproof.py` to verify event emission
   - Read bus integration code to verify wiring
   - Test event flow end-to-end

2. **API Access:**
   - Verify Actions status via GitHub API
   - Verify branch protection rules
   - Verify app installation

3. **Independent Verification:**
   - Test connector limitations independently
   - Understand root cause of tool bugs
   - Document workarounds

---

## Conclusion

**Current State:** Analysis is **HIGHLY ACCURATE** in identifying repository state and gaps.

**Gap:** Some implementation details need verification (event wiring, Actions status).

**Action Required:**
- **KEEP** accurate file existence claims
- **INTEGRATE** missing guardrails (citation, pre-push, CI-DOWN)
- **VERIFY** event wiring and bus integration
- **IMPLEMENT** recommended guardrails

**Recommendation:** **KEEP** the analysis as accurate. **INTEGRATE** the recommended guardrails. **VERIFY** implementation details before claiming completeness.

