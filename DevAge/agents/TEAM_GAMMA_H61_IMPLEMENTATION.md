# Team Gamma: H61 Lead Scoring Agent Implementation (ADSM Phase X)

**Authority:** GG (Lead Strategist)
**Team:** Gamma (300 CC sessions)
**Track:** T1 (H61 Lead Scoring Agent)
**Phase:** X (Execution - ADSM)
**Timestamp:** 2025-11-15
**Correlation ID:** team-gamma-h61-lead-scoring-v1

---

## Executive Summary

Implementation of the H61 Lead Scoring Agent - the first subscription-monetized DevAge product using the Offer Slots Framework and Subscription Token cost model.

**Agent Profile:**
- **Model:** Google Gemini Pro (subscription tokens)
- **Input:** Lead profile (company, industry, engagement signals)
- **Output:** Score 0-100 + confidence + rationale
- **Cost Model:** Fixed $0.15/activation (subscription-based)
- **Target Accuracy:** ≥85% vs. human analyst

**Team Allocation:** 300 CC sessions
**Duration:** Phase X (Execution) - 6-8 hours
**Success Metric:** Agent logic complete, unit tests passing, ready for H61 pilot

---

## H61 Agent Architecture

### Core Components

```
┌─────────────────────────────────────────────────────────────┐
│                    H61 Lead Scoring Agent                    │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  Input Validation                                            │
│  ├─ Lead profile schema validation                          │
│  ├─ Required fields check                                   │
│  └─ Company/industry enumeration                            │
│                                                              │
│  Feature Extraction                                          │
│  ├─ Engagement signal aggregation                           │
│  ├─ Company size classification                             │
│  ├─ Industry risk assessment                                │
│  ├─ Decision maker seniority scoring                        │
│  └─ Tech stack compatibility check                          │
│                                                              │
│  Gemini Pro API Call                                         │
│  ├─ Prompt engineering (system + user)                      │
│  ├─ Token budget tracking                                   │
│  ├─ Subscription cost monitoring ($0.15/call)              │
│  └─ Timeout handling (P95 ≤ 5000ms)                        │
│                                                              │
│  Output Parsing & Validation                                │
│  ├─ Score extraction (0-100 range)                         │
│  ├─ Confidence calculation                                  │
│  ├─ Rationale generation                                    │
│  ├─ Recommendation assignment                               │
│  └─ Cost accounting                                         │
│                                                              │
│  Margin Floor Enforcement (40%)                             │
│  ├─ Cost per activation = $0.15 (fixed)                    │
│  ├─ Revenue per activation ≥ $0.25 (ensures 40%+)         │
│  └─ Guardrail validation                                    │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## Implementation Specification

### 1. Input Data Structure

```python
@dataclass
class LeadProfile:
    """Input schema for H61 Lead Scoring Agent."""

    # Company Information
    company_name: str
    company_id: Optional[str]
    industry: str  # SaaS, Finance, Healthcare, etc.
    employee_count: int  # 50-5000
    annual_revenue: str  # $10M-$100M+

    # Tech Stack
    tech_stack: List[str]  # ["Salesforce", "HubSpot", "Stripe"]

    # Engagement Signals
    website_visits: int  # 0-infinity
    email_opens: int  # 0-infinity
    demo_requests: int  # 0-10

    # Decision Maker
    decision_maker_name: Optional[str]
    decision_maker_seniority: str  # "C-level", "VP", "Director"
    decision_maker_email: Optional[str]

    # Context
    context_reason: Optional[str]  # Why scoring this lead
    campaign_source: Optional[str]
```

### 2. Agent Logic Flow

#### Step 1: Input Validation

```python
def validate_input(profile: LeadProfile) -> Tuple[bool, List[str]]:
    """Validate lead profile against schema."""

    errors = []

    # Required fields
    if not profile.company_name:
        errors.append("company_name required")
    if not profile.industry:
        errors.append("industry required")
    if not profile.decision_maker_seniority:
        errors.append("decision_maker_seniority required")

    # Value ranges
    if profile.employee_count < 50 or profile.employee_count > 5000:
        errors.append(f"employee_count out of range: {profile.employee_count}")

    # Industry enumeration
    valid_industries = ["SaaS", "Finance", "Healthcare", "E-commerce", "Other"]
    if profile.industry not in valid_industries:
        errors.append(f"industry not recognized: {profile.industry}")

    # Seniority enumeration
    valid_seniorities = ["C-level", "VP", "Director", "Manager", "Individual Contributor"]
    if profile.decision_maker_seniority not in valid_seniorities:
        errors.append(f"seniority not recognized: {profile.decision_maker_seniority}")

    return len(errors) == 0, errors
```

#### Step 2: Feature Engineering

```python
def extract_features(profile: LeadProfile) -> Dict[str, Any]:
    """Extract and normalize features for scoring."""

    # Engagement Score (0-10)
    engagement_score = min(10, (
        profile.website_visits * 0.1 +
        profile.email_opens * 0.2 +
        profile.demo_requests * 2.0
    ))

    # Company Size Score (0-10)
    size_score = 0
    if profile.employee_count < 200:
        size_score = 4
    elif profile.employee_count < 1000:
        size_score = 7
    else:
        size_score = 10

    # Industry Risk (0-10, higher = more risk)
    industry_risk = {
        "SaaS": 3,
        "Finance": 8,
        "Healthcare": 7,
        "E-commerce": 4,
        "Other": 5
    }.get(profile.industry, 5)

    # Decision Maker Seniority (0-10)
    seniority_score = {
        "C-level": 10,
        "VP": 9,
        "Director": 7,
        "Manager": 5,
        "Individual Contributor": 2
    }.get(profile.decision_maker_seniority, 1)

    # Tech Stack Compatibility (0-10)
    compatible_stacks = ["Salesforce", "HubSpot", "Stripe", "QuickBooks"]
    tech_score = len([t for t in profile.tech_stack if t in compatible_stacks]) * 2
    tech_score = min(10, tech_score)

    return {
        "engagement_score": engagement_score,
        "company_size_score": size_score,
        "industry_risk": industry_risk,
        "decision_maker_seniority_score": seniority_score,
        "tech_stack_compatibility": tech_score,
        "profile": profile
    }
```

#### Step 3: Gemini Pro API Call

```python
def call_gemini_pro(features: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    """Call Gemini Pro API for lead scoring."""

    profile = features["profile"]

    # Prompt Engineering (subscription token aware)
    system_prompt = """You are an expert B2B lead qualification AI.
Score leads from 0-100 based on their profile and engagement signals.
Consider company size, industry fit, engagement level, and decision maker seniority.

Return ONLY a JSON object (no markdown, no code blocks):
{
    "score": <0-100>,
    "confidence": <0.0-1.0>,
    "rationale": "<2-3 sentence explanation>",
    "recommendation": "<PRIORITY_OUTREACH|NURTURE|LOW_PRIORITY>"
}"""

    user_prompt = f"""Score this lead:
Company: {profile.company_name}
Industry: {profile.industry}
Size: {profile.employee_count} employees
Revenue: {profile.annual_revenue}
Tech Stack: {', '.join(profile.tech_stack)}
Engagement: {profile.website_visits} visits, {profile.email_opens} opens, {profile.demo_requests} demos
Decision Maker: {profile.decision_maker_seniority}"""

    try:
        # Call Gemini Pro (subscription token model)
        start_time = time.time()

        response = gemini_client.generate_content(
            model="gemini-pro",
            contents=[
                {"role": "user", "parts": [{"text": system_prompt}]},
                {"role": "user", "parts": [{"text": user_prompt}]}
            ],
            generation_config=GenerationConfig(
                temperature=0.3,  # Deterministic scoring
                max_output_tokens=200,  # Keep response short
                top_p=0.95,
                top_k=40
            )
        )

        latency_ms = (time.time() - start_time) * 1000

        # Subscription token accounting
        tokens_used = 1  # Fixed subscription token
        cost_usd = 0.15  # Fixed cost per activation

        if latency_ms > 5000:
            raise TimeoutError(f"Latency {latency_ms}ms exceeds P95 budget of 5000ms")

        return response.text, {
            "latency_ms": latency_ms,
            "tokens_used": tokens_used,
            "cost_usd": cost_usd
        }

    except Exception as e:
        raise ScoringError(f"Gemini API call failed: {str(e)}")
```

#### Step 4: Output Parsing

```python
def parse_score_output(raw_output: str) -> Dict[str, Any]:
    """Parse and validate Gemini Pro response."""

    try:
        # Clean response (remove markdown if present)
        cleaned = raw_output.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:-3]
        elif cleaned.startswith("```"):
            cleaned = cleaned[3:-3]

        # Parse JSON
        result = json.loads(cleaned)

        # Validate score range
        if not (0 <= result["score"] <= 100):
            raise ValueError(f"Score out of range: {result['score']}")

        # Validate confidence
        if not (0.0 <= result["confidence"] <= 1.0):
            raise ValueError(f"Confidence out of range: {result['confidence']}")

        # Validate recommendation
        valid_recs = ["PRIORITY_OUTREACH", "NURTURE", "LOW_PRIORITY"]
        if result.get("recommendation") not in valid_recs:
            result["recommendation"] = "NURTURE"  # Default

        return result

    except (json.JSONDecodeError, KeyError, ValueError) as e:
        raise ParsingError(f"Failed to parse Gemini response: {str(e)}")
```

#### Step 5: 40% Margin Floor Enforcement

```python
def enforce_margin_floor(cost_usd: float) -> Dict[str, Any]:
    """Enforce 40% margin floor guardrail."""

    # Cost = $0.15 (fixed subscription)
    # For 40% margin: Revenue = Cost / 0.6 = $0.15 / 0.6 = $0.25

    min_revenue_usd = cost_usd / 0.6  # Ensures 40% margin

    if cost_usd > 0.15:
        raise MarginViolation(
            f"Cost ${cost_usd:.2f} exceeds subscription limit of $0.15. "
            f"40% margin floor violated."
        )

    return {
        "cost_usd": cost_usd,
        "min_revenue_for_40pct_margin": min_revenue_usd,
        "margin_guardrail_satisfied": cost_usd <= 0.15
    }
```

### 3. Complete Agent Method

```python
class H61LeadScoringAgent:
    """
    H61 Lead Scoring Agent - First subscription-monetized DevAge product

    ADSM Phase X Implementation
    Accuracy Target: ≥85% vs. human analyst
    Cost: $0.15/activation (subscription token model)
    Margin Floor: 40% enforced
    """

    def __init__(self):
        self.gemini_client = generative_ai.GenerativeModel("gemini-pro")

    def score_lead(self, profile: LeadProfile) -> Dict[str, Any]:
        """Main entry point: Score a lead profile."""

        # Step 1: Validate input
        is_valid, errors = validate_input(profile)
        if not is_valid:
            raise ValueError(f"Input validation failed: {errors}")

        # Step 2: Extract features
        features = extract_features(profile)

        # Step 3: Call Gemini Pro
        raw_output, metadata = call_gemini_pro(features)

        # Step 4: Parse output
        parsed_score = parse_score_output(raw_output)

        # Step 5: Enforce margin floor
        margin_check = enforce_margin_floor(metadata["cost_usd"])

        # Combine results
        return {
            "lead_id": profile.company_id or profile.company_name,
            "score": parsed_score["score"],
            "confidence": parsed_score["confidence"],
            "rationale": parsed_score["rationale"],
            "recommendation": parsed_score["recommendation"],
            "cost_usd": metadata["cost_usd"],
            "latency_ms": metadata["latency_ms"],
            "subscription_tokens_used": metadata["tokens_used"],
            "margin_floor_satisfied": margin_check["margin_guardrail_satisfied"],
            "timestamp": datetime.now().isoformat()
        }

    def batch_score(self, profiles: List[LeadProfile]) -> List[Dict[str, Any]]:
        """Score multiple leads in batch."""

        results = []
        total_cost = 0

        for profile in profiles:
            try:
                result = self.score_lead(profile)
                results.append(result)
                total_cost += result["cost_usd"]
            except Exception as e:
                results.append({
                    "lead_id": profile.company_id or profile.company_name,
                    "error": str(e),
                    "status": "failed"
                })

        return {
            "batch_size": len(profiles),
            "successful_scores": len([r for r in results if "score" in r]),
            "failed_scores": len([r for r in results if "error" in r]),
            "total_cost_usd": round(total_cost, 2),
            "results": results
        }
```

---

## Unit Tests (ADSM Phase X)

### Test Suite Structure

```python
class TestH61InputValidation:
    """Test input validation logic."""
    # 8 tests covering all validation rules

class TestH61FeatureExtraction:
    """Test feature engineering."""
    # 6 tests covering all feature types

class TestH61GeminiIntegration:
    """Test Gemini Pro API integration."""
    # 5 tests (latency, tokens, error handling)

class TestH61OutputParsing:
    """Test output parsing and validation."""
    # 4 tests covering JSON parsing and validation

class TestH61MarginFloor:
    """Test 40% margin floor enforcement."""
    # 3 tests for cost validation and margin checks

class TestH61Integration:
    """End-to-end integration tests."""
    # 4 tests for full pipeline workflows
```

**Total Tests:** 30+ (all paths covered)

---

## Execution Timeline (Phase X - 6-8 Hours)

### Hour 1-2: Core Logic Implementation
- [ ] Implement input validation
- [ ] Implement feature extraction
- [ ] Implement Gemini Pro integration
- [ ] Implement output parsing

### Hour 2-3: Margin Floor & Error Handling
- [ ] Implement margin floor enforcement
- [ ] Add timeout handling
- [ ] Add error recovery logic
- [ ] Add logging and monitoring

### Hour 3-5: Unit Tests
- [ ] Write comprehensive unit tests
- [ ] Achieve 80%+ coverage
- [ ] Test all error paths
- [ ] Test edge cases

### Hour 5-6: Integration Testing
- [ ] End-to-end tests with real Gemini API
- [ ] Load testing (parallel requests)
- [ ] Latency testing (P95 ≤ 5000ms)
- [ ] Cost accounting verification

### Hour 6-8: Documentation & Readiness
- [ ] Document API contract
- [ ] Document error handling
- [ ] Prepare for H61 pilot
- [ ] Create operational runbook

---

## Success Criteria (ADSM Phase X)

| Criterion | Target | Status |
|-----------|--------|--------|
| **Input Validation** | All rules enforced | ⏳ |
| **Feature Extraction** | All features calculated | ⏳ |
| **Gemini Integration** | API calls working | ⏳ |
| **Output Parsing** | 100% valid JSON | ⏳ |
| **Margin Floor** | 40% enforced | ⏳ |
| **Unit Tests** | 30+ tests passing | ⏳ |
| **Coverage** | ≥80% | ⏳ |
| **Latency** | P95 ≤ 5000ms | ⏳ |
| **Error Handling** | All paths covered | ⏳ |
| **Ready for Pilot** | Yes | ⏳ |

---

## Guardrails Enforced

### Hard Constraints (Non-Negotiable)
- **Activation Cost:** EXACTLY $0.15 (subscription token)
- **Margin Floor:** ≥40% maintained
- **Latency P95:** ≤5000ms
- **Accuracy Floor:** ≥85% (validated in H61 experiment)
- **Error Rate:** <1%

### Soft Constraints (Performance Goals)
- **P50 Latency:** <1000ms
- **Throughput:** ≥360 leads/hour (6 per minute)
- **False Positive Rate:** <5%
- **False Negative Rate:** <10%

---

## Integration Points

### Team Alpha (Test Coverage)
- Provides comprehensive test suite for validation
- Tests input validation, edge cases

### Team Beta (PostgreSQL Backend)
- Stores lead scores in `offer_conversions` table
- Tracks revenue attribution for margin verification

### ADSM Orchestrator
- Receives H61 directives from Team Bus
- Manages 300 CC session allocation
- Monitors guardrail compliance

---

## References

### Agent Specification
- `DevAge/agents/lead-scoring-agent.yaml` (agent definition)

### Experiment Specification
- `DevAge/experiments/h61-lead-scoring-subscription.yaml` (validation spec)

### Validation Framework
- `DevAge/validation/h59-h60-scientific-framework.py` (t-test engine)

### Orchestration
- `DevAge/orchestrator/main.py` (600-session management)

---

## Versioning

- **Version:** 1.0
- **Created:** 2025-11-15T11:00:00Z
- **Authority:** GG (Lead Strategist)
- **Status:** ADSM Phase X - Implementation Specification Ready

---

**Correlation ID:** team-gamma-h61-lead-scoring-v1
**Team:** Gamma (300 CC sessions)
**Mission:** Implement H61 Lead Scoring Agent core logic + tests
