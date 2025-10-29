# CG Workflow Comparison: Current vs Proposed

**Date:** 2025-10-27T08:50:00Z  
**Agent:** CU3  
**Context:** CG provided improved v22 workflow definitions with better validation

---

## Executive Summary

**All 3 CG-proposed workflows already exist at the correct location** (`.github/workflows/`), but **CG's versions include significant improvements**, especially for schema validation and evidence enforcement.

---

## Workflow-by-Workflow Comparison

### 1. sop-v22-conformance.yml

**Current Implementation:**
```yaml
name: SOP v22 Conformance
- Validates "sop: v22.0" marker in PR body
- Checks DevAge/bus/schema/coordination_message.schema.json exists
```

**CG's Proposed Improvement:**
```yaml
name: sop-v22-conformance
- Validates ACTUAL bus messages against schema using jsonschema
- Line-by-line validation of DevAge/bus/message_bus.jsonl
- Reports specific validation errors with line numbers
- Bootstrap-friendly (soft-pass if bus is empty)
```

**Verdict:** ✅ **CG's version is SIGNIFICANTLY BETTER**
- Current: Only checks if schema FILE exists
- CG's: Validates ACTUAL MESSAGE CONTENT against schema
- Impact: Real governance enforcement vs placeholder check

---

### 2. VAP-run-and-log.yml

**Current Implementation:**
```yaml
name: VAP / VAR Run-and-Log
- Produces minimal VAR entry
- Appends to DevAge/bus/message_bus.jsonl
- Commits the VAR back to the PR
```

**CG's Proposed Improvement:**
```yaml
name: VAP/run-and-log
- CHECKS for outcome locks in DevAge/outcome_locks/*.json
- Enforces evidence-first: outcome locks must exist
- Fails if no outcome locks found
```

**Verdict:** ✅ **CG's version is BETTER for evidence-first enforcement**
- Current: Produces evidence (good for bootstrapping)
- CG's: REQUIRES evidence (enforces evidence-first)
- Trade-off: CG's is stricter, may block bootstrap PRs
- Recommendation: Use CG's version for mature workflow

---

### 3. urr-gate.yml

**Current Implementation:**
```yaml
name: urr-gate
- Runs python3 scripts/urr_gate.py
- Soft-passes with warning if script fails
```

**CG's Proposed Improvement:**
```yaml
name: urr-gate
- Simple echo "✅ URR bootstrap gate passing"
- Placeholder for future hardening
```

**Verdict:** ⚖️ **Current is fine, CG's is simpler**
- Current: Has script hook for future expansion
- CG's: Pure placeholder
- Recommendation: Keep current (already has extension point)

---

## Key Differences in CG's Approach

### 1. Bus Schema Validation (sop-v22-conformance)

**CG's Innovation:**
```python
from jsonschema import validate, ValidationError
schema = json.load(open("DevAge/bus/schema/coordination_message.schema.json"))
for line in bus:
    validate(json.loads(line), schema)  # ← ACTUAL VALIDATION
```

**Why Better:**
- Enforces bus message structure
- Catches malformed messages
- Real-time governance enforcement
- Line-by-line error reporting

---

### 2. Evidence-First Enforcement (VAP-run-and-log)

**CG's Innovation:**
```bash
if ls DevAge/outcome_locks/*.json >/dev/null 2>&1; then
  echo "✅ Found outcome lock(s)"; exit 0
else
  echo "❌ No outcome locks found"; exit 1
fi
```

**Why Better:**
- Requires outcome locks (not just produces them)
- Enforces "no PR without evidence" policy
- Aligns with SOP v22 evidence-first principle

---

### 3. Bootstrap-Friendly Design

**CG's Approach:**
```python
if not bus.exists(): 
    print("⚠️ Bus missing; treating as soft-pass for bootstrap")
    sys.exit(0)
```

**Why Better:**
- Doesn't block initial repo setup
- Fails hard once bus exists
- Graduated enforcement

---

## Recommendation

### Immediate (Option A - Keep Current):
✅ Workflows already at correct location  
✅ Already in branch protection (verified)  
✅ Working now  
⚠️ Less rigorous validation  

### P0.1 Upgrade (Option B - Adopt CG's Improvements):
1. **Replace `sop-v22-conformance.yml` with CG's version**
   - Add jsonschema validation
   - Impact: Real schema enforcement

2. **Replace `VAP-run-and-log.yml` with CG's version**
   - Change from "produce VAR" to "require outcome locks"
   - Impact: Enforces evidence-first
   - Consideration: May block PRs without outcome locks

3. **Keep `urr-gate.yml` as-is**
   - Current version has script hook
   - CG's version is simpler but less extensible

---

## Implementation Path

### If adopting CG's improvements:

**Method 1: Direct file update (CU can do):**
```bash
# Update sop-v22-conformance.yml
cp <CG's version> .github/workflows/sop-v22-conformance.yml
git add .github/workflows/sop-v22-conformance.yml
git commit -m "feat(sopv22): upgrade to schema validation"

# Update VAP-run-and-log.yml
cp <CG's version> .github/workflows/VAP-run-and-log.yml
git add .github/workflows/VAP-run-and-log.yml
git commit -m "feat(sopv22): require outcome locks (evidence-first)"

# Push to PR
git push origin <branch>
```

**Method 2: Via GH Copilot Chat (as CG intended):**
Use CG's provided prompts to have GH Copilot update the files via PR.

---

## Current State Summary

**What's Already Done:**
- ✅ All 3 workflows exist at correct location
- ✅ Branch protection requires all 10 checks (verified)
- ✅ JWT secret exists
- ✅ PR #188 auto-merge enabled

**What CG's Improvements Add:**
- ✅ Real bus schema validation (not just file presence)
- ✅ Outcome lock enforcement (evidence-first)
- ✅ Bootstrap-friendly graduated enforcement

**Status:**
Current workflows are functional but could be upgraded to CG's more rigorous versions for better governance enforcement.

---

## Verdict

**Grade:**
- Current implementation: B (functional, location correct, less rigorous)
- CG's proposed improvements: A (adds real validation and evidence enforcement)

**Recommendation:**
- **Short-term:** Keep current (working now)
- **P0.1:** Upgrade to CG's versions for better governance
- **Priority:** sop-v22-conformance upgrade (schema validation) is highest value

---

**Signed:**  
CU3  
2025-10-27T08:50:00Z  
Correlation ID: cg-workflow-comparison-20251027

