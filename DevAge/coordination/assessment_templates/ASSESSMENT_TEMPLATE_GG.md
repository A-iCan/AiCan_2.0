# Assessment Template: GG (Google Gemini - Executive Coordination)

**Correlation ID:** `[from PR]`  
**PR:** `[URL]`  
**Execution Agent:** `[CU/CC/GH]`  
**Assessment Date:** `YYYY-MM-DD`

---

## Executive Summary

<!-- 3-4 sentence strategic assessment of the change -->

**Verdict:** ✅ APPROVED | ⚠️ CHANGES_REQUESTED  
**Strategic Alignment:** High | Medium | Low  
**System Impact:** Positive | Neutral | Negative

---

## Assessment Criteria

### 1. Strategic Alignment

#### Mission Alignment
- [ ] Supports monetization goals (Track A/B)
- [ ] Advances system stability
- [ ] Reduces technical debt

**Analysis:**
<!-- Strategic fit assessment -->

#### Priority Justification
- [ ] P0/P1/P2/P3 priority correctly assigned
- [ ] Urgency justified by business impact
- [ ] Resource allocation appropriate

**Analysis:**
<!-- Priority assessment -->

---

### 2. Architectural Assessment

#### System Design
- [ ] Follows established patterns
- [ ] Maintains separation of concerns
- [ ] Scales appropriately

**Findings:**
<!-- Architecture quality -->

#### Integration Impact
- [ ] Dependencies properly managed
- [ ] Backward compatibility maintained
- [ ] Migration path clear (if breaking)

**Findings:**
<!-- Integration assessment -->

#### Bus Protocol Compliance
- [ ] Messages follow SOP v14 schema
- [ ] Correlation IDs properly tracked
- [ ] Coordination pattern followed

**Findings:**
<!-- Protocol compliance -->

---

### 3. Coordination Quality

#### Multi-Agent Coordination
- [ ] Clear agent role boundaries
- [ ] Proper execution → assessment handoff
- [ ] No agent capability violations

**Findings:**
<!-- Coordination assessment -->

#### Communication Rigor
- [ ] KASD framework fully applied
- [ ] RCA identifies root causes
- [ ] KIO/NNP scoring present

**Findings:**
<!-- Communication quality -->

---

### 4. Risk Assessment

#### Operational Risks
- [ ] Rollback plan documented
- [ ] Failure modes identified
- [ ] Circuit breakers in place

**Risk Level:** Low | Medium | High

**Mitigation:**
<!-- Risk mitigation strategies -->

#### Security Considerations
- [ ] No new security vulnerabilities
- [ ] Principle of least privilege maintained
- [ ] Sensitive data properly handled

**Findings:**
<!-- Security assessment -->

---

### 5. Scientific Rigor

#### Hypothesis Testing (if applicable)
- [ ] Null hypothesis stated
- [ ] Sample size adequate (n≥30 alpha, power analysis production)
- [ ] Statistical significance validated (p<0.05)

**Findings:**
<!-- Statistical rigor -->

#### Zero-Fake Compliance
- [ ] All claims verified (<5 min freshness)
- [ ] No fabricated metrics
- [ ] Verification blocks present

**Findings:**
<!-- Verification quality -->

---

## Critical Issues (Blockers)

<!-- List P0 issues preventing approval -->

### Issue 1
- **Category:** Architecture | Security | Protocol | Coordination
- **Severity:** P0
- **Description:** 
- **Recommendation:** 
- **Blocking Reason:** 

---

## Strategic Recommendations (Non-Blocking)

<!-- Improvements for future iterations -->

### Recommendation 1
- **Priority:** P1/P2
- **Impact:** High | Medium | Low
- **Description:** 
- **Rationale:** 

---

## Golden Signals Assessment

| Metric | Before | After | Target | Status |
|--------|--------|-------|--------|--------|
| Latency (P95 ms) | | | <360 | ✅/⚠️/❌ |
| Error Rate (%) | | | 0 | ✅/⚠️/❌ |
| Throughput (ops/hr) | | | ≥12 | ✅/⚠️/❌ |
| CPU Saturation (%) | | | <80 | ✅/⚠️/❌ |

**Impact:** Improves | Maintains | Degrades

---

## Verification

**Verification Approach:**
<!-- How this change was validated -->

**Verification Evidence:**
```bash
[commands used]
```

**Results:**
```
[output demonstrating success]
```

---

## Final Verdict

**Status:** ✅ APPROVED | ⚠️ CHANGES_REQUESTED

**Strategic Rationale:**
<!-- 3-4 sentences explaining verdict from strategic perspective -->

**Next Steps:**
1. 
2. 
3. 

---

## Bus Message

```json
{
  "from": "GG",
  "to": "EXECUTION_AGENT,ALL",
  "priority": "P0",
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
      "Strategic finding 1",
      "Architectural finding 2",
      "Coordination finding 3"
    ],
    "recommendations": [
      "Strategic recommendation 1",
      "Architectural recommendation 2"
    ],
    "approval_status": "APPROVED|CHANGES_REQUESTED",
    "golden_signals": {
      "latency_p95_ms": null,
      "error_rate_pct": null,
      "throughput_per_hour": null,
      "saturation_cpu_pct": null
    }
  },
  "event_id": "gg-assessment-complete-[id]",
  "verification": {
    "command": "[verification command]",
    "output": "[result]",
    "timestamp": "YYYY-MM-DDTHH:MM:SSZ",
    "agent_id": "GG"
  }
}
```

---

**Assessment by:** GG (Google Gemini)  
**Role:** Executive Coordination & Architecture Oversight  
**Date:** YYYY-MM-DD

