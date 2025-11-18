# E1 Metrics Tracking: Research Blueprint Experiment

**Experiment ID:** `E1-research-blueprint-v1`  
**Status:** ACTIVE  
**Start Date:** 2025-11-16

---

## Metrics Definition

### Primary Metrics (P)

**P2_time_to_insight**
- **Definition:** Median time from a `DIRECTIVE` with `role: "CG"` to a `STATUS` that contains a *usable* plan or decision.
- **Measurement:** Manual logging initially, automated later
- **Unit:** Minutes
- **Baseline:** TBD (to be established from first few responses)

### Guardrails (G)

**G1_actionability**
- **Definition:** Percentage of CG responses rated "actionable" (4 or 5 on a 1–5 scale)
- **Measurement:** Subjective rating per substantial response
- **Target:** Not worse than -10% vs baseline
- **Baseline:** TBD

**G3_malformed_messages**
- **Definition:** Number of v3 messages per week that fail schema validation
- **Measurement:** Automated validation count
- **Target:** No more than +10% vs baseline
- **Baseline:** TBD

---

## Tracking Log

### Test Directive #1
**Date:** 2025-11-16  
**Correlation ID:** `cg-test-e1-protocol-1763336245`  
**Intent:** `cg.research.monetization`  
**Directive Time:** 2025-11-16T21:34:05Z  
**Response Time:** [Awaiting CG response]  
**P2_time_to_insight:** [To be measured]  
**G1_actionability:** [To be rated 1-5]  
**G3_malformed_messages:** [To be checked]  
**Status:** ⏳ PENDING

---

## Baseline Establishment

### First 3-5 Substantial Directives
Track the first 3-5 substantial CG directives to establish baseline:
- P2_time_to_insight: Calculate median
- G1_actionability: Calculate average rating
- G3_malformed_messages: Count per week

**Baseline Status:** ⏳ AWAITING FIRST RESPONSES

---

## Success Criteria

**E1 is successful if:**
- P2_time_to_insight improves by ~20% vs baseline OR clearly feels faster
- G1_actionability does not fall by more than 10% vs baseline
- G3_malformed_messages does not increase by more than 10% vs baseline

---

## Weekly Summary

### Week 1 (2025-11-16 to 2025-11-23)
- **P2_time_to_insight:** [To be calculated]
- **G1_actionability:** [To be calculated]
- **G3_malformed_messages:** [To be counted]
- **Status:** Baseline establishment in progress

---

## Research Blueprint Template Compliance

For each CG response, verify presence of:
- [ ] Problem & Constraints
- [ ] External Landscape
- [ ] Options (Tiered)
- [ ] Experiments
- [ ] Risks & Open Questions

**Compliance Rate:** [To be calculated after responses]

---

**Last Updated:** 2025-11-16  
**Next Update:** After first CG response received

