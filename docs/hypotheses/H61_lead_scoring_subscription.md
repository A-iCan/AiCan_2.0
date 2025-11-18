# H61 – Lead Scoring Agent: Subscription Token Model Validation

**ID:** H61
**Owner:** GG (Lead Strategist)
**Status:** Proposed
**Priority:** P1
**Created:** 2025-11-15
**Authority:** GG
**Correlation ID:** gg-20251115-h61-001

---

## Problem Statement

**Current Risk (Pay-per-Token Model):**
- AI costs vary based on input length, model complexity, conversation depth
- Cost volatility makes the 40% margin floor unpredictable
- Difficult to forecast revenue and COGS for financial planning
- Monetization strategy is fragile and lacks unit economics predictability

**Strategic Need:**
AiCan needs a stable, predictable cost model to:
- Enable reliable 40% margin floor enforcement
- Scale to 600+ CC sessions without cost uncertainty
- Provide transparent pricing to customers
- Build investor confidence in unit economics

**GG's Mandate:**
Pivot from pay-per-token to subscription-based token model as core constraint for all future DevAge agents, starting with H61 as validation test.

---

## Hypothesis

**If** we adopt a subscription-based token model (fixed cost per activation),
**Then** we achieve predictable unit economics and maintain the 40% margin floor guardrail,
**Because** fixed costs eliminate token-count variance and enable financial planning.

**Specific Prediction:**
- Subscription cost: $0.15/activation (fixed)
- AI accuracy: ≥85% (vs human baseline)
- Latency P95: ≤5000ms
- Margin predictability: 0% variance (consistent cost)

---

## Scope

**Surfaces Affected:**
- **DevAge:** New `lead-scoring-agent.yaml` agent definition
- **Monetization:** Subscription token API integration
- **DevAge/experiments:** First agent using subscription model
- **Future Cascade:** If successful, H62, H63, H64+ will adopt same model

**Out of Scope:**
- Customer-facing pricing changes (internal validation only)
- Production deployment of lead scoring (pilot phase)
- Full sales pipeline integration (future)

---

## Constraints (Precondition Guards)

From `docs/PRECONDITION_GUARDS.md`:
1. **Guard 1:** Repository identity = `A-iCan/AiCan_2.0`
2. **Guard 4:** No promotion without validation passing
3. **Guard 5:** Statistical significance (n≥50, p<0.05) - *Note: H61 uses n=50*
4. **Guard 7:** P1 status requires evidence

**Monetization Constraints:**
- **Margin floor:** 40% minimum (hard enforced)
- **Cost per activation:** $0.15 maximum (subscription token)
- **Cost variance:** 0% allowed (fixed subscription model)
- **Real data only:** Production sales pipeline leads (no synthetic)

---

## Success Metrics

### Primary Criteria (Hard Requirements)

| Criterion | Baseline | Target | Threshold | Critical |
|-----------|----------|--------|-----------|----------|
| **Accuracy vs. Human** | N/A | ≥85% | Must match/exceed human | 🔴 YES |
| **Cost per Lead (USD)** | ~$0.025 (human) | $0.15 | Must not exceed $0.15 | 🔴 YES |
| **Latency P95 (ms)** | ~120,000 (2 min) | ≤5000 | No degradation >5s | 🔴 YES |
| **Margin Floor** | N/A | ≥40% | Pricing respects floor | 🔴 YES |

### Secondary Criteria

| Criterion | Target | Unit |
|-----------|--------|------|
| Error Rate | <1% | % failed assessments |
| False Positives | <5% | % incorrectly high-scored |
| False Negatives | <10% | % incorrectly low-scored |
| Cost Predictability | 0% variance | Consistent $0.15/activation |

### Statistical Validation
- **Test:** Two-sample t-test (accuracy: AI vs. human)
- **Significance:** p < 0.05 (95% confidence)
- **Sample Size:** n=50 per group (baseline + variant)
- **Metric:** Lead score accuracy correlation

**Verdict Logic:**
```
IF (accuracy ≥ 0.85) AND
   (cost ≤ $0.15) AND
   (latency_p95 ≤ 5000ms) AND
   (margin_floor ≥ 0.40) AND
   (p_value < 0.05)
THEN PASS → Promote to Phase P (Production)
ELSE FAIL → Iterate (return to E) or Omit
```

---

## Risk Assessment

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|-----------|
| AI accuracy < 85% | Medium | **HIGH** | Iterate on model, re-run pilot with improved prompts |
| Latency exceeds 5s | Low | Medium | Use optimized model (Gemini Flash), abort if timeout |
| Cost variance > $0.15 | Low | Medium | Enforce subscription tier limits, monitor token usage |
| Lead quality variance | Medium | Low | Use real pipeline data for realistic test |
| Subscription model adoption resistance | Low | Medium | Demonstrate cost predictability benefits to stakeholders |

**Overall Risk Level:** Medium (high-impact accuracy risk mitigated by iteration capability)

---

## Validation Criteria

### Hypothesis Pass/Fail Logic

**PASS (Promote to Production):**
- All primary criteria met (accuracy, cost, latency, margin)
- Statistical significance achieved (p<0.05)
- NNP ≥ 0.70 (KIO framework)

**INTEGRATE (Iterate):**
- Partial criteria met (e.g., accuracy 80% but not 85%)
- Promising results but needs refinement
- NNP 0.40-0.69

**OMIT (Prune):**
- Subscription model fails to meet quality/cost targets
- NNP < 0.40
- Fundamental model limitations identified

---

## Experiment Design

### Baseline (Control)
- **Model:** Human lead analyst (manual scoring)
- **Cost:** ~$0.025 per lead (salary amortized)
- **Quality:** 85% accuracy (historical benchmark)
- **Speed:** ~2 minutes per lead
- **Sample Size:** n=50 real leads from sales pipeline

### Variant (Treatment)
- **Model:** AI Lead Scoring Agent with subscription token
- **Cost:** $0.15/activation (fixed)
- **Quality Target:** ≥85% accuracy
- **Speed Target:** <5s per lead (P95)
- **Sample Size:** n=50 real leads (same dataset as baseline)

### Collection Method
- **Data Source:** Actual sales pipeline (real lead quality variance)
- **Duration:** 6-8 hours (parallel baseline + variant collection)
- **Method:** Real execution (production leads, not synthetic)

---

## Estimated Resource Requirements

- **CC Sessions:** 2 (baseline scoring + variant AI, can run parallel)
- **Duration:** 6-12 hours total (E + X + V phases)
- **Cost:** 50 activations × $0.15 = **$7.50** (subscription budget)
- **Human Time:**
  - Setup: 2-3 hours
  - Human baseline scoring: 100 minutes (50 leads × 2 min)
  - Review & approval: 2-3 hours
- **Timeline:** Can start immediately after H61 PR merge

---

## Authority & Ownership

- **Owner:** GG (Lead Strategist)
- **Technical Lead:** CC (Claude Code)
- **Escalation:** GG (if guardrails violated or business decision needed)
- **Approval Authority:** GG (final verdict on KEEP/INTEGRATE/OMIT)

**Monetization Significance:**
This is the **first DevAge agent** to validate subscription-based unit economics. Success here:
1. Unlocks predictable cost model for H62, H63, H64+
2. Enables 600-session scaling with financial confidence
3. Validates 40% margin floor enforcement
4. Provides template for all future monetized agents

---

## Implementation Roadmap (AiDSM Phases)

### Phase E: Experiment Setup (2-3 hours)
**Tasks:**
1. Integrate Google subscription token API
2. Configure lead scoring AI harness
3. Prepare 50 real leads from sales pipeline
4. Set up human analyst scoring workflow
5. Deploy test infrastructure

**Success Criteria:**
- Baseline and variant workflows ready
- Metrics infrastructure operational

### Phase X: Execution (6-8 hours)
**Tasks:**
1. Human analyst scores 50 leads (baseline)
2. AI agent scores same 50 leads (variant, parallel)
3. Collect real execution data (latency, accuracy, cost)
4. Verify accuracy correlation (AI vs. human)

**Success Criteria:**
- 50 baseline + 50 variant leads scored
- All guardrails respected
- Metrics ready for analysis

### Phase V: Validation (2-3 hours)
**Tasks:**
1. Calculate accuracy delta (AI vs. human)
2. Run two-sample t-test
3. Verify cost = $0.15/activation
4. Check latency P95 ≤ 5000ms
5. Generate evidence report

**Success Criteria:**
- Statistical significance (p<0.05)
- All hard requirements met
- Evidence report complete

---

## Metrics & Data Collection

### Primary Metrics
```python
lead_score_accuracy = (ai_score_match_count / total_leads) * 100
cost_per_activation_usd = total_subscription_cost / total_activations
latency_p95_ms = percentile(response_times, 95)
error_rate_pct = (failed_assessments / total_leads) * 100
false_positive_rate = (high_score_mismatches / total_leads) * 100
false_negative_rate = (low_score_mismatches / total_leads) * 100
```

### Storage & Analysis
- **Storage:** BigQuery (DevAge.metrics table)
- **Analysis Tool:** `h59-h60-scientific-framework.py` (t-test engine)
- **Report:** `DevAge/experiments/H61/H61_EVIDENCE_REPORT.md`
- **Retention:** 90 days (audit trail)

---

## Decision Framework (KIO)

After validation, apply KIO (Keep/Integrate/Omit):

**NNP ≥ 0.70 (KEEP):**
- All criteria met: accuracy ≥85%, cost=$0.15, margin≥40%
- **Action:** Deploy H61 to production as first subscription-monetized agent
- **Cascade:** Apply subscription model to H62, H63, H64+

**NNP 0.40-0.69 (INTEGRATE):**
- Criteria partially met, needs iteration
- **Action:** Refine model, re-run H61 with adjusted parameters
- **Timeline:** 1-week iteration cycle

**NNP < 0.40 (OMIT):**
- Subscription model fails quality/cost targets
- **Action:** Explore alternative cost structures (tiered pricing, hybrid model)
- **Escalate:** To GG for strategic pivot decision

---

## Experiment Status

- **Experiment Spec:** `DevAge/experiments/h61-lead-scoring-subscription.yaml`
- **Current State:** Hypothesis (H) → Ready for Experiment (E)
- **Next Step:** Merge this PR → AiDSM orchestrator dispatches Phase E
- **Bus Thread:** Issue #216 (Team Bus)
- **Correlation ID:** gg-20251115-h61-001

---

## Scientific Integrity (Anti-Hallucination Protocol)

This experiment adheres to rigorous scientific standards:

✅ **Real Data Only:** Production sales pipeline leads (not synthetic)
✅ **n≥50 Minimum:** 50 human-scored + 50 AI-scored leads
✅ **Statistical Significance:** p<0.05 threshold enforced
✅ **Hard Guardrails:** $0.15/activation cap, 40% margin floor
✅ **Immutable Audit Trail:** All metrics logged in BigQuery
✅ **No Claims Without Evidence:** Only measured results reported
✅ **Reproducible:** Full experiment spec in YAML, rerun capability

---

## Next Steps (Logical Sequence)

1. **Merge This PR** → H61 enters AiDSM Hypothesis (H) state
2. **AiDSM Orchestrator Reads Bus #216** → Detects H61 ready
3. **Orchestrator Dispatches to CC Session** → Phase E begins
4. **Phase E→X→V Execution** → Automated progression
5. **Validation Complete** → Evidence report generated
6. **GG Decision** → Apply KIO framework
7. **If KEEP** → Production deployment + cascade to H62+

---

## References

- **Experiment Spec:** `DevAge/experiments/h61-lead-scoring-subscription.yaml`
- **AiDSM Framework:** `docs/AICAN_DEV_SCIENTIFIC_METHOD.md`
- **Precondition Guards:** `docs/PRECONDITION_GUARDS.md`
- **Platform Model:** `docs/PLATFORM_MODEL.md`
- **Related Hypotheses:** H60 (Sales Pricing), H59 (Product Agent), H58 (Code Review)
- **Bus Thread:** Issue #216 (Team Bus for coordination)

---

**This hypothesis is the cornerstone of AiCan's monetization pivot: proving that subscription-based unit economics can deliver quality, speed, and predictable margins at scale.**
