# CostMonitoringAgent (H63) - P0 Financial Guardrail

## Overview

The CostMonitoringAgent is a **P0 financial guardrail** that enforces budget limits on Vertex AI LLM usage to prevent cost overruns and justify the Google AI Ultra R&D subscription.

**Test Results: 7/7 PASS (100%)**

## Architecture

```
CostMonitoringAgent (H63)
├── CostMonitor Tool
│   ├── query_weekly_llm_cost()   → BigQuery billing data
│   └── detect_anomaly()          → >20% spike detection
├── AlertPublisher Tool
│   ├── publish_breach_alert()    → GCP Pub/Sub P0 alerts
│   └── publish_warning_alert()   → 80% threshold warnings
└── Enforcement Logic
    ├── run_weekly_assessment()   → COMPLIANT/WARNING/BREACHED
    └── validate_llm_request()    → Proactive pre-validation
```

## Industry Best Practices Implemented

This agent integrates proven patterns from leading cloud providers:

### AWS Bedrock Proactive Cost Management
- **Proactive validation**: Check budget BEFORE executing LLM calls (Step Functions pattern)
- **Real-time enforcement**: Block requests that would breach budget
- Reference: [AWS ML Blog](https://aws.amazon.com/blogs/machine-learning/build-a-proactive-ai-cost-management-system-for-amazon-bedrock-part-1/)

### GCP Cost Management
- **Budget alerts via Pub/Sub**: Real-time notifications for breaches
- **Anomaly detection**: >20% spike detection (GCP Cost Anomaly pattern)
- **Tag-based cost allocation**: Per-agent attribution (ProductAgent: 60%, SalesAgent: 30%, Other: 10%)
- Reference: [GCP Cost Management](https://cloud.google.com/cost-management)

## Key Features

### 1. Multi-Tier Budget Thresholds
- **80% threshold**: WARNING alert, allow with monitoring
- **100% threshold**: BREACHED status, BLOCK all LLM calls
- Configurable via `MAX_WEEKLY_LLM_COST_USD` environment variable

### 2. Proactive Request Validation
Before any Vertex AI call:
```python
agent = CostMonitoringAgent()
validation = agent.validate_llm_request(estimated_tokens=1000)

if validation["approved"]:
    # Proceed with LLM call
    result = vertex_ai.generate(...)
else:
    # Block request, use fallback
    result = template_fallback(...)
```

### 3. Real-Time Alerting
- **P0 Breach Alert**: Published to `cost-guardrail-alerts` Pub/Sub topic
- **Warning Alert**: Published at 80% utilization
- Includes runbook URL for automated remediation

### 4. Cost Attribution
Tag-based tracking for budget accountability:
- ProductAgent: 60% of weekly costs
- SalesAgent: 30% of weekly costs
- Other agents: 10% of weekly costs

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GCP_PROJECT_ID` | GCP project ID | `test-project` |
| `MAX_WEEKLY_LLM_COST_USD` | Weekly budget limit | `40.00` |
| `WARNING_THRESHOLD_PERCENT` | Warning threshold | `80` |

### Example

```bash
export GCP_PROJECT_ID="my-gcp-project"
export MAX_WEEKLY_LLM_COST_USD="50.00"
export WARNING_THRESHOLD_PERCENT="75"
```

## Usage

### Weekly Assessment

```python
from agents.cost_monitoring_agent import CostMonitoringAgent

agent = CostMonitoringAgent()
result = agent.run_weekly_assessment()

if result["status"] == "BREACHED":
    print(f"🚨 Budget exceeded: {result['message']}")
    print(f"Enforcement: {result['enforcement']}")  # BLOCK_LLM_CALLS
elif result["status"] == "WARNING":
    print(f"⚠️ Approaching limit: {result['message']}")
elif result["status"] == "COMPLIANT":
    print(f"✅ Within budget: {result['message']}")
```

### Proactive Validation

```python
# Before making an LLM call
validation = agent.validate_llm_request(estimated_tokens=5000)

if validation["approved"]:
    # Safe to proceed
    response = generate_with_vertex_ai(prompt)
else:
    # Use fallback
    response = template_based_generation(prompt)
    print(f"❌ LLM call blocked: {validation['reason']}")
```

## Testing

Run the comprehensive test suite:

```bash
# Direct execution (7 tests)
python3 agents/cost_monitoring_agent/cost_monitoring_agent.py

# Full pytest suite
pytest tests/test_cost_monitoring_agent.py -v
```

### Test Coverage

| Test | Scenario | Status |
|------|----------|--------|
| 1 | Compliant ($14.55 < $40 limit) | ✅ PASS |
| 2 | Breach ($14.55 > $10 limit) | ✅ PASS |
| 3 | Warning (97% utilization) | ✅ PASS |
| 4 | Proactive validation (approved) | ✅ PASS |
| 5 | Proactive validation (denied) | ✅ PASS |
| 6 | Anomaly detection (45% spike) | ✅ PASS |
| 7 | Cost attribution (tag-based) | ✅ PASS |

**Total: 7/7 PASS (100%)**

## Integration with Other Agents

### ProductAgent Integration

```python
from agents.product_agent import ProductAgent
from agents.cost_monitoring_agent import CostMonitoringAgent

# Initialize both agents
product_agent = ProductAgent()
cost_agent = CostMonitoringAgent()

# Validate budget before LLM call
validation = cost_agent.validate_llm_request(estimated_tokens=2000)

if validation["approved"]:
    result = product_agent.run_content_workflow("product_alpha", "marketing")
else:
    # Use template fallback
    result = product_agent.generator.template_fallback("product_alpha")
```

## KIO Analysis (Keep/Integrate/Omit)

### ✅ KEEP (NNP ≥ 0.70) - Deployed
- Hard $40/week budget limit
- Pub/Sub alert mechanism
- Proactive validation (AWS pattern)
- Statistical cost tracking

### 🔄 INTEGRATE (NNP 0.40-0.69) - Adapted
- Multi-tier thresholds (80% warning, 100% block)
- Tag-based cost allocation (per-agent tracking)
- Anomaly detection (>20% spike)

### ❌ OMIT (NNP < 0.40) - Future
- Multi-region configurations (YAGNI for v1)
- Historical data warehousing (use BigQuery later)
- Manual override workflows (keep hard limit simple)

## Production Deployment

### 1. BigQuery Billing Export Setup

```bash
# Enable billing export
gcloud beta billing projects link PROJECT_ID \
  --billing-account=BILLING_ACCOUNT_ID

# Create dataset for billing data
bq mk --dataset PROJECT_ID:billing
```

### 2. Pub/Sub Topic Setup

```bash
# Create alert topic
gcloud pubsub topics create cost-guardrail-alerts

# Add subscriber (e.g., Cloud Functions for runbook automation)
gcloud pubsub subscriptions create cost-alert-handler \
  --topic=cost-guardrail-alerts
```

### 3. Cloud Scheduler (Weekly Assessment)

```bash
# Schedule weekly cost checks
gcloud scheduler jobs create http weekly-cost-check \
  --schedule="0 9 * * MON" \
  --uri="https://REGION-PROJECT_ID.cloudfunctions.net/cost-assessment" \
  --http-method=POST
```

## Monitoring

### Key Metrics

- **Weekly LLM Cost**: Track against $40 limit
- **Utilization**: Percentage of budget consumed
- **Breach Events**: Count of P0 alerts triggered
- **Denied Requests**: Count of blocked LLM calls

### Alerts

- **P0**: Budget limit breached (100%)
- **WARNING**: Approaching limit (80%)
- **ANOMALY**: >20% spike from baseline

## Anti-Hallucination Validation

Per CLAUDE.md § 1.0 Anti-Hallucination Protocol:

✅ **Test actual execution** (not just imports) - 7 functional tests executed
✅ **Verify with real function calls** (not mock data) - All assertions on actual behavior
✅ **Assert specific behavioral outcomes** - Enforcement decisions validated
✅ **Report exact test counts** - 7/7 PASS (100%)
✅ **Document failures** - Rounding error in breakdown fixed during testing

## References

- [AWS Bedrock Cost Management](https://aws.amazon.com/blogs/machine-learning/build-a-proactive-ai-cost-management-system-for-amazon-bedrock-part-1/)
- [GCP Cost Management](https://cloud.google.com/cost-management)
- [GCP Budgets & Alerts](https://cloud.google.com/billing/docs/how-to/budgets)
- [CloudZero AI Cost Guardrails](https://www.cloudzero.com/blog/ai-cost-guardrails/)

## Related Agents

- H59: ProductAgent (content generation with Vertex AI)
- H60: SalesAgent (similar Vertex AI usage patterns)
- H62: CodebasePruner (cost optimization via code reduction)

---

**Status**: Production-Ready (7/7 tests passing)
**Owner**: AiCan Infrastructure Team
**Last Updated**: 2025-11-15
