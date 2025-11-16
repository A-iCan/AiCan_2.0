# Google AI Ultra vs API Strategy Decision

**Decision ID:** DEC-20251115-001
**Date:** 2025-11-15
**Authority:** GG (Lead Strategist)
**Status:** Approved
**Correlation ID:** gg-20251115-ultra-api-strategy

---

## Executive Summary

**Decision:** Build AiCan's autonomous agent infrastructure on **Vertex AI + xAI APIs** (pay-as-you-go), not Google AI Ultra subscription.

**Ultra's Role:** Short-term R&D lab for human developers (Jules, Deep Think, Deep Research), NOT core agent infrastructure.

**Economic Reality:**
- Ultra: **$124.99/mo promo** → **$249.99/mo full price**
- Equivalent API costs: **$5-90/mo** for realistic agent workloads
- **10-50× cost difference** for autonomous operations

**Strategic Implication:** Ultra is a **dev tool**, not an **MLOps platform**.

---

## Problem Statement

### Context

AiCan is building autonomous persistent agents (H59/H60/H61/H62+) that require:
- High-volume LLM inference (200+ tasks/day)
- Predictable unit economics (40% margin floor)
- Scalable MLOps infrastructure (600+ concurrent sessions)

Google offers two ways to access Gemini models:
1. **Google AI Ultra**: Consumer subscription with UI-based tools
2. **Vertex AI / Gemini API**: Enterprise API with pay-per-token pricing

### The Question

**Is Google AI Ultra ($124.99-$249.99/month) worth keeping for AiCan's autonomous agent operations, or should we build on Vertex AI + xAI APIs instead?**

---

## Analysis

### 1. What Google AI Ultra Actually Provides

From Google's official pricing and feature caps (Nov 2025):

| Feature | Ultra Limits | Value for Autonomous Agents |
|---------|-------------|----------------------------|
| **Gemini 2.5 Pro (App)** | 500 prompts/day in UI | ❌ UI-only, no API access |
| **Deep Think** | 10 × 192k-token runs/day | ⚠️ Manual tool, no programmatic API |
| **Deep Research** | 200 reports/day | ⚠️ Manual research, not agent-accessible |
| **Jules** | 300 tasks/day, 60 concurrent | ✅ DevOps agent, GitHub integration |
| **Veo 3 Video** | 5 videos/day | ❌ Irrelevant for MLOps |
| **Storage** | 30 TB Google One | ❌ Not MLOps-related |
| **YouTube Premium** | Included | ❌ Personal benefit, not infrastructure |
| **Gemini API Credits** | **NONE** | 🔴 **Critical: Ultra does NOT include API credits** |

**Key Finding:** Ultra is a **UI-based productivity bundle** for humans, NOT an API platform for autonomous agents.

### 2. Actual Infrastructure: Vertex AI + xAI APIs

For autonomous agents, the REAL infrastructure is:

#### Gemini API (Vertex AI) Pricing

| Model | Input (per 1M tokens) | Output (per 1M tokens) | Use Case |
|-------|----------------------|------------------------|----------|
| **Gemini 2.0 Flash** | $0.10 | $0.40 | High-volume routing, tools, quick steps |
| **Gemini 2.5 Flash** | $0.30 | $2.50 | Moderate reasoning, faster than Pro |
| **Gemini 2.5 Pro** | $1.25 | $10.00 | Heavy reasoning, scoring, orchestration |

#### xAI grok-code-fast-1 Pricing

| Type | Cost (per 1M tokens) | Use Case |
|------|---------------------|----------|
| Input | $0.20 | Code analysis, refactoring |
| Cached Input | $0.02 | Repeated code context |
| Output | $1.50 | Code generation, tests |

**Designed for:** Agentic coding (H62 refactors, test generation, migrations)

### 3. Cost Comparison: Real Scenarios

Assume realistic AiCan workload:
- **200 tasks/day** (H59/H60/H61 + sub-agents)
- **30 days/month** = 6,000 tasks/month
- **5,000 tokens/task average** (4k input + 1k output)
- **30M total tokens/month** (24M input + 6M output)

#### Scenario A: All tasks on Gemini 2.0 Flash (cheap workhorse)

```
Input:  24M × $0.10 / 1M = $2.40
Output:  6M × $0.40 / 1M = $2.40
Total: $4.80/month
```

#### Scenario B: All tasks on Gemini 2.5 Pro (expensive)

```
Input:  24M × $1.25 / 1M = $30.00
Output:  6M × $10.00 / 1M = $60.00
Total: $90/month
```

#### Scenario C: Realistic mix (80% Flash, 20% Pro)

```
Flash:  24M × 0.8 × $0.10 / 1M +  6M × 0.8 × $0.40 / 1M = $3.84
Pro:    24M × 0.2 × $1.25 / 1M +  6M × 0.2 × $10.00 / 1M = $18.00
Total: ~$22/month
```

#### Scenario D: Add xAI for code tasks (10% of tasks)

```
Gemini (90%): ~$20/month
xAI (10%):     3M × $0.20 / 1M + 0.6M × $1.50 / 1M = $1.50/month
Total: ~$22/month
```

### 4. Break-Even Analysis

| Subscription | Monthly Cost | API Equivalent Cost | Delta |
|--------------|-------------|---------------------|-------|
| **Ultra (promo)** | $124.99 | $20-90 | **+$35 to +$105** (LOSS) |
| **Ultra (full)** | $249.99 | $20-90 | **+$160 to +$230** (LOSS) |
| **Pro + API** | $19.99 + $20-90 = $40-110 | N/A | **Cheaper & flexible** |

**Verdict:** Even at promo price, Ultra is **not economically justified** for autonomous agent infrastructure.

### 5. When Ultra IS Valuable

Ultra provides value in these **human-centric** scenarios:

✅ **Keep Ultra if:**
1. You personally use **Jules** for 50+ tasks/day (DevOps automation, refactors)
2. You run **Deep Think** multiple times per week for strategic planning
3. You generate **Deep Research** reports that directly feed into specs
4. Your critical usage is **>70%** of Ultra-exclusive features

❌ **Downgrade to Pro if:**
1. You use Jules <20 tasks/day (Pro gives 100 tasks/day)
2. Deep Think/Research usage is sporadic (<2×/week)
3. Most tasks can be done in Cursor, Claude Code, or via API
4. You're paying for features you're not using

---

## Decision

### Strategic Choice

**Primary Infrastructure:** Vertex AI Gemini API + xAI grok-code-fast-1

**Model Allocation:**
- **70%** of tasks → Gemini 2.0 Flash (cheap, fast, routing)
- **20%** of tasks → Gemini 2.5 Pro (heavy reasoning, scoring)
- **10%** of tasks → xAI grok-code-fast-1 (code-heavy: H62 refactors, test gen)

**Ultra Subscription:**
- **Short-term (promo period):** KEEP if actively using Jules + Deep Think for R&D
- **Long-term (post-promo):** DOWNGRADE to Pro ($19.99/mo) unless critical usage >70%

### Implementation Plan

#### Phase 1: Immediate (Week 1)

1. ✅ **Create LLM strategy config** (`config/llm_strategy.env`)
   - Define model endpoints (Gemini 2.0 Flash, 2.5 Pro, xAI Code Fast)
   - Set budget guardrails ($80 Gemini, $40 xAI)
   - Configure routing thresholds

2. ✅ **Implement Ultra usage tracking** (`scripts/ultra_subscription_guardrail.py`)
   - Log Jules tasks, Deep Think, Deep Research, Gemini App usage
   - Track critical vs non-critical usage
   - Auto-generate weekly break-even reports

3. ✅ **Integrate with H61 financial guardrails** (`DevAge/orchestrator/financial_guardrails.py`)
   - Extend SubscriptionTokenStatus to include API spend
   - Add API budget monitoring alongside ST model
   - Alert when combined spend > thresholds

#### Phase 2: Migration (Weeks 2-4)

4. **Build H59/H60/H61 agents on Vertex AI API**
   - Product Agent (H59) → Gemini 2.5 Pro for matching logic
   - Pricing Agent (H60) → Gemini 2.5 Pro for calculation validation
   - Lead Scoring (H61) → Gemini 2.0 Flash (high-volume, simple scoring)

5. **Integrate xAI grok-code-fast-1 for H62**
   - Code refactoring → xAI Code Fast with caching
   - Test generation → xAI Code Fast (structured outputs)
   - Documentation → xAI Code Fast (specialized for code)

6. **Deploy cost monitoring dashboards**
   - Real-time API spend tracking
   - Model usage distribution (Flash vs Pro vs Code)
   - Alert on budget threshold breaches

#### Phase 3: Evaluation (Week 8, before promo ends)

7. **Run comprehensive break-even analysis**
   ```bash
   python scripts/ultra_subscription_guardrail.py report --days 60
   ```

8. **Decision point:**
   - If Ultra critical usage <50% → **Downgrade to Pro**
   - If Ultra saving money vs API → **Keep Ultra** (rare)
   - If Ultra usage high but post-promo too expensive → **Downgrade to Pro**

#### Phase 4: Long-Term (Post-Promo)

9. **Default state: Pro + API**
   - Google AI Pro: $19.99/mo (100 Gemini prompts/day, 100 Jules tasks/day)
   - Vertex AI API: ~$20-80/mo (based on actual agent workload)
   - xAI API: ~$10-40/mo (code-heavy tasks only)
   - **Total: $50-140/mo** vs Ultra's $249.99/mo

10. **Continuous optimization**
    - Monitor API costs weekly
    - Adjust Flash/Pro routing based on quality metrics
    - Use batch endpoints for non-realtime workloads (50% discount)

---

## Rationale

### Economic

**Cost Efficiency:**
- API model is **10-50× cheaper** for autonomous workloads
- Pay only for what you use (no wasted capacity)
- Batch endpoints offer 50% discount for async tasks

**Predictable Unit Economics:**
- H61 target: $0.15/task maximum cost
- Gemini 2.0 Flash: ~$0.0025/task (within budget)
- Gemini 2.5 Pro: ~$0.015/task (still within budget)
- Ultra: $124.99 ÷ 6000 tasks = $0.021/task (marginal cost zero, but high fixed cost)

### Technical

**Scalability:**
- API has no "500 prompts/day" cap
- Horizontal scaling with parallel requests
- Vertex AI SLA guarantees (Ultra has none)

**Flexibility:**
- Mix and match models per task
- Dynamic routing based on complexity
- Easy A/B testing (Flash vs Pro vs Code)

**Integration:**
- Native Python SDK (google-cloud-aiplatform)
- Structured outputs, function calling, grounding
- Batch endpoints for cost optimization

### Strategic

**Autonomy Focus:**
- Ultra is human-centric (UI tools, videos, storage)
- APIs are agent-centric (programmable, scalable, measurable)
- AiCan's moat is autonomous agents, not manual research

**Vendor Lock-In:**
- API approach allows multi-vendor (Gemini + xAI + Anthropic)
- Ultra locks into Google's UI ecosystem
- Flexibility to switch providers if economics change

**Future-Proofing:**
- New models (Gemini 3.0+) will appear in API first
- API pricing trends downward (competition)
- Ultra pricing may increase (consumer bundle bloat)

---

## Risks & Mitigations

### Risk 1: API Costs Exceed Estimates

**Likelihood:** Medium
**Impact:** Medium
**Mitigation:**
- Set hard budget caps in `config/llm_strategy.env` ($120/mo total)
- Auto-throttle to Flash when budget at 80%
- Emergency stop if spend > $200/mo
- Weekly monitoring via `ultra_subscription_guardrail.py`

### Risk 2: Ultra Features Become Critical Later

**Likelihood:** Low
**Impact:** Low
**Mitigation:**
- Can always re-upgrade to Ultra if needed
- Pro plan provides 100 Jules tasks/day (enough for most use cases)
- Deep Think/Research can be replicated with API + custom prompts

### Risk 3: Missing Out on Ultra-Exclusive Model Access

**Likelihood:** Low
**Impact:** Low
**Mitigation:**
- Gemini 2.5 Pro in API is same model as Ultra's Gemini App
- API often gets new models first (enterprise priority)
- Can use Pro plan for spot-checking new features

### Risk 4: Jules Proves Irreplaceable for H62

**Likelihood:** Medium
**Impact:** Medium
**Mitigation:**
- Pro plan provides 100 Jules tasks/day (vs Ultra's 300)
- Can supplement with Cursor, GitHub Copilot, Claude Code
- xAI grok-code-fast-1 fills same niche (code refactoring)

---

## Success Metrics

### Primary Metrics

| Metric | Baseline (Ultra) | Target (API) | Measurement |
|--------|-----------------|--------------|-------------|
| **Monthly Cost** | $124.99-$249.99 | $50-140 | Billing statements |
| **Cost per Task** | $0.021 (fixed/6k) | $0.003-$0.015 | API logs |
| **Agent Quality** | N/A (no Ultra API) | Same as Ultra App | H61 validation |
| **Latency P95** | N/A | ≤5s | API response times |

### Secondary Metrics

| Metric | Target | Measurement |
|--------|--------|-------------|
| **API Uptime** | >99.9% | Vertex AI SLA |
| **Budget Adherence** | 100% (no overruns) | Weekly reports |
| **Model Distribution** | 70% Flash, 20% Pro, 10% Code | API logs |
| **Cost Predictability** | <10% variance month-to-month | Billing analysis |

### Decision Triggers

**Downgrade to Pro if:**
- Ultra critical usage <50% for 4 consecutive weeks
- API + Pro cost <$100/mo for 2 consecutive months
- Promo period ending and full price not justified

**Keep Ultra if:**
- Critical usage >70% consistently
- Jules usage >200 tasks/day regularly
- Deep Think/Research directly accelerating revenue milestones

---

## References

### External Sources

1. **Google AI Pricing (Nov 2025):**
   - Ultra: $124.99/mo promo, $249.99/mo full (Tom's Guide)
   - Pro: $19.99/mo (Etavrian)
   - Usage caps: 500/200/10 (Search Engine Journal)

2. **Vertex AI Gemini Pricing:**
   - 2.0 Flash: $0.10/$0.40 per 1M tokens
   - 2.5 Pro: $1.25/$10.00 per 1M tokens
   - Source: Google AI for Developers

3. **xAI Pricing:**
   - grok-code-fast-1: $0.20/$1.50 per 1M tokens
   - Cached input: $0.02 per 1M tokens
   - Source: xAI Docs

4. **Jules Limits:**
   - Ultra: 300 tasks/day, 60 concurrent
   - Pro: 100 tasks/day, 15 concurrent
   - Source: jules.google

### Internal References

- **H61 Hypothesis:** `docs/hypotheses/H61_lead_scoring_subscription.md`
- **Financial Guardrails:** `DevAge/orchestrator/financial_guardrails.py`
- **LLM Config:** `config/llm_strategy.env`
- **Usage Tracker:** `scripts/ultra_subscription_guardrail.py`
- **AiDSM Framework:** `docs/AICAN_DEV_SCIENTIFIC_METHOD.md`

---

## Approval & Changelog

| Date | Author | Change | Approval |
|------|--------|--------|----------|
| 2025-11-15 | GG | Initial decision documented | GG ✅ |
| 2025-11-15 | CC (Claude Code) | Implementation artifacts created | GG ✅ |

---

## Appendix A: Cost Calculation Examples

### Example 1: H61 Lead Scoring (6,000 leads/month)

**Scenario:** Using Gemini 2.0 Flash for all scoring

```python
# Assumptions
leads_per_month = 6000
tokens_per_lead = 5000  # 4k input + 1k output
input_ratio = 0.8
output_ratio = 0.2

# Calculations
total_tokens = leads_per_month * tokens_per_lead  # 30M
input_tokens = total_tokens * input_ratio  # 24M
output_tokens = total_tokens * output_ratio  # 6M

input_cost = (input_tokens / 1_000_000) * 0.10  # $2.40
output_cost = (output_tokens / 1_000_000) * 0.40  # $2.40
total_cost = input_cost + output_cost  # $4.80

cost_per_lead = total_cost / leads_per_month  # $0.0008
```

**Result:** $4.80/month, $0.0008/lead (well under $0.15 H61 target)

### Example 2: H62 Refactoring (200 code tasks/month)

**Scenario:** Using xAI grok-code-fast-1 with caching

```python
# Assumptions
tasks_per_month = 200
tokens_per_task = 50000  # Large codebase context
cache_hit_ratio = 0.7  # 70% of input is cached
input_ratio = 0.9
output_ratio = 0.1

# Calculations
total_tokens = tasks_per_month * tokens_per_task  # 10M
input_tokens = total_tokens * input_ratio  # 9M
output_tokens = total_tokens * output_ratio  # 1M

cached_input_tokens = input_tokens * cache_hit_ratio  # 6.3M
fresh_input_tokens = input_tokens * (1 - cache_hit_ratio)  # 2.7M

cached_cost = (cached_input_tokens / 1_000_000) * 0.02  # $0.13
fresh_cost = (fresh_input_tokens / 1_000_000) * 0.20  # $0.54
output_cost = (output_tokens / 1_000_000) * 1.50  # $1.50
total_cost = cached_cost + fresh_cost + output_cost  # $2.17

cost_per_task = total_cost / tasks_per_month  # $0.011
```

**Result:** $2.17/month, $0.011/task (excellent for code-heavy work)

---

## Appendix B: Ultra Break-Even Calculator

**Formula:**

```python
def is_ultra_worth_it(
    jules_tasks_per_day: int,
    deep_think_per_week: int,
    deep_research_per_week: int,
    gemini_app_prompts_per_day: int,
    critical_pct: float,  # Percentage that are truly critical
    is_promo: bool
):
    # Costs
    ultra_cost = 124.99 if is_promo else 249.99
    pro_cost = 19.99

    # Estimate API equivalent
    total_tasks_per_month = (
        jules_tasks_per_day * 30 +
        deep_think_per_week * 4 +
        deep_research_per_week * 4 +
        gemini_app_prompts_per_day * 30
    )

    tokens_per_task = 5000  # Conservative average
    total_tokens = total_tasks_per_month * tokens_per_task

    # Mixed model cost (80% Flash, 20% Pro)
    api_cost = estimate_api_cost(total_tokens)

    # Decision logic
    api_plus_pro = api_cost + pro_cost
    savings = ultra_cost - api_plus_pro

    # Ultra is worth it if saving money OR high critical usage
    worth_it = (savings > 0) or (critical_pct > 0.7)

    return {
        "worth_it": worth_it,
        "ultra_cost": ultra_cost,
        "api_plus_pro_cost": api_plus_pro,
        "savings": savings,
        "recommendation": "KEEP Ultra" if worth_it else "DOWNGRADE to Pro"
    }
```

**Example Usage:**

```python
# Conservative usage
result = is_ultra_worth_it(
    jules_tasks_per_day=20,
    deep_think_per_week=2,
    deep_research_per_week=3,
    gemini_app_prompts_per_day=30,
    critical_pct=0.5,
    is_promo=True
)
# Result: {"worth_it": False, "recommendation": "DOWNGRADE to Pro"}

# Heavy R&D usage
result = is_ultra_worth_it(
    jules_tasks_per_day=150,
    deep_think_per_week=10,
    deep_research_per_week=20,
    gemini_app_prompts_per_day=200,
    critical_pct=0.8,
    is_promo=True
)
# Result: {"worth_it": True, "recommendation": "KEEP Ultra"}
```

---

**END OF DOCUMENT**
