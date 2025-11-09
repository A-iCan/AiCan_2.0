# Assessment Template: CG (ChatGPT - Research & Monetization)

**Correlation ID:** `[from PR]`  
**PR:** `[URL]`  
**Execution Agent:** `[CU/CC/GH]`  
**Assessment Date:** `YYYY-MM-DD`

---

## Executive Summary

<!-- 2-3 sentence summary of assessment outcome -->

**Verdict:** ✅ APPROVED | ⚠️ CHANGES_REQUESTED  
**Confidence:** High | Medium | Low

---

## Assessment Criteria

### 1. KASD Framework Compliance

#### KNOW (Requirements Understanding)
- [ ] Requirements clearly stated
- [ ] Context adequately provided
- [ ] Constraints identified

**Findings:**
<!-- Comments on requirements analysis -->

#### ASSESS (Root Cause Analysis)
- [ ] Root cause identified (not symptoms)
- [ ] Impact analysis complete
- [ ] Dependencies mapped

**Findings:**
<!-- Comments on RCA depth -->

#### STRATEGIZE (Alternatives Evaluation)
- [ ] Multiple approaches considered
- [ ] KIO/NNP scoring provided
- [ ] Trade-offs documented

**Findings:**
<!-- Comments on strategic analysis -->

#### DO (Implementation Quality)
- [ ] Implementation matches strategy
- [ ] Code quality high
- [ ] Edge cases handled

**Findings:**
<!-- Comments on execution -->

---

### 2. Monetization & UX Assessment (CG Specialty)

#### Revenue Impact
- [ ] Revenue impact analyzed (Track A/B)
- [ ] Pricing strategy sound
- [ ] Conversion funnel optimized

**Findings:**
<!-- Comments on monetization -->

#### User Experience
- [ ] UX intuitive and friction-free
- [ ] Copywriting clear and compelling
- [ ] Call-to-action effective

**Findings:**
<!-- Comments on UX -->

#### Market Positioning
- [ ] Competitive advantage clear
- [ ] Target audience well-defined
- [ ] Go-to-market strategy sound

**Findings:**
<!-- Comments on positioning -->

---

### 3. Research Rigor

#### Sources & Citations
- [ ] Claims backed by ≥2 independent sources
- [ ] No single-source assertions
- [ ] Citations verifiable

**Findings:**
<!-- Comments on research quality -->

---

## Critical Issues (Blockers)

<!-- List any P0 issues that MUST be resolved before approval -->

1. **Issue:** 
   - **Severity:** P0/P1/P2
   - **Recommendation:** 

---

## Recommendations (Non-Blocking)

<!-- List improvements that would enhance quality but aren't blockers -->

1. **Recommendation:** 
   - **Priority:** P1/P2/P3
   - **Rationale:** 

---

## Verification

**Verification Command:**
```bash
[command used to test]
```

**Verification Output:**
```
[output confirming functionality]
```

---

## Final Verdict

**Status:** ✅ APPROVED | ⚠️ CHANGES_REQUESTED

**Rationale:**
<!-- 2-3 sentences explaining the verdict -->

---

## Bus Message

```json
{
  "from": "CG",
  "to": "EXECUTION_AGENT,ALL",
  "priority": "P1",
  "sop": "v14.0",
  "type": "ASSESSMENT",
  "ts": "YYYY-MM-DDTHH:MM:SSZ",
  "correlation_id": "[same as PR]",
  "stream": "governance",
  "payload": {
    "event_type": "ASSESSMENT_COMPLETE",
    "status": "APPROVED|CHANGES_REQUESTED",
    "artifact_url": "[PR URL]",
    "findings": [
      "[finding 1]",
      "[finding 2]"
    ],
    "recommendations": [
      "[recommendation 1]",
      "[recommendation 2]"
    ],
    "approval_status": "APPROVED|CHANGES_REQUESTED"
  },
  "event_id": "cg-assessment-complete-[id]"
}
```

---

**Assessment by:** CG (ChatGPT)  
**Role:** Research & Monetization Specialist  
**Date:** YYYY-MM-DD

