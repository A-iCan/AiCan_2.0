# H0M Revenue Loop - Revenue Validation Framework

## 🎯 Overview

The **H0M Revenue Loop** is a production-grade revenue validation framework that connects H59 (Product Agent) and H60 (Sales Agent) performance metrics to **actual revenue outcomes**, enabling data-driven decision-making for autonomous agent improvements.

**Purpose:** Answer the critical business question - "Do the AI agents actually increase revenue?"

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                   REVENUE VALIDATION PIPELINE                │
├─────────────────────────────────────────────────────────────┤
│  1. Revenue Event Tracking                                   │
│     - Deal creation, progression, closure                    │
│     - Agent attribution (H59/H60 touchpoints)                │
│     - Cost tracking (agent operation costs)                  │
│                                                              │
│  2. Statistical Analysis                                     │
│     - Baseline comparison (n ≥ 30)                          │
│     - Hypothesis testing (p < 0.05)                         │
│     - Revenue lift calculation                              │
│                                                              │
│  3. KIO Classification                                       │
│     - NNP Score Calculation (0-1 scale)                     │
│     - KEEP (≥0.70): Deploy to production                    │
│     - INTEGRATE (0.40-0.69): Optimize                       │
│     - OMIT (<0.40): Investigate or deprecate                │
│                                                              │
│  4. Dashboard & Reporting                                    │
│     - Revenue summaries                                      │
│     - ROI tracking                                           │
│     - Margin compliance monitoring                          │
└─────────────────────────────────────────────────────────────┘
```

---

## 📊 Industry Best Practices Applied

| Practice | Source | Implementation |
|----------|--------|----------------|
| **Revenue Attribution** | Salesforce Revenue Cloud | Multi-touch attribution models (first-touch, last-touch, linear, time-decay) |
| **MRR/ARR Tracking** | Stripe Revenue Recognition | Cohort analysis, churn tracking |
| **Funnel Analysis** | HubSpot Revenue Ops | Lead→Proposal→Won tracking |
| **Win/Loss Analysis** | Gong Revenue Intelligence | Deal insights, performance metrics |
| **Statistical Validation** | Meta FBDetect | n ≥ 30, p < 0.05, baseline comparison |

---

## 🧪 H0M Framework Validation

### Hypothesis (H)
"H59 (Product Agent) and H60 (Sales Agent) increase revenue by improving offer quality, pricing optimization, and conversion rates."

### Outcome (O)
- **H59**: +25% average deal value, +0.6 quality score, 80% faster generation
- **H60**: +15% win rate, maintains 42% margin floor, <5s quote latency

### Measurement (M)
- **Sample Size**: n ≥ 30 revenue events per agent
- **Statistical Significance**: p < 0.05 (paired t-test)
- **Baseline Comparison**: 30 days baseline vs 30 days with AI agents
- **Revenue Metrics**: Total revenue, attributed revenue, ROI, margin compliance

---

## 📦 Core Components

### 1. RevenueEvent
Tracks individual revenue events with agent attribution.

**Key Fields:**
- `deal_value_usd`: Total deal value
- `gross_margin_pct`: Margin achieved (H60 validates ≥40% floor)
- `agent_cost_usd`: Cost of agent operation
- `is_won`: Deal outcome
- `attribution_weight`: 0.0-1.0 (percentage attributed to AI agent)
- `quality_score`, `personalization_score`: H59 metrics
- `baseline_deal_value_usd`, `baseline_margin_pct`: For comparison

**Methods:**
- `calculate_roi()`: (Revenue - Cost) / Cost
- `calculate_revenue_lift()`: % improvement over baseline
- `validate()`: Ensures data integrity and margin floor compliance

### 2. H0MRevenueLoop
Main validation engine.

**Key Methods:**
- `log_revenue_event(event)`: Record revenue event
- `analyze_revenue_performance(agent_id, days)`: Statistical analysis
- `get_revenue_summary(agent_id, days)`: Dashboard-friendly summary

**Database Schema:**
- `revenue_events`: Event tracking with full attribution
- `revenue_analysis`: Historical analysis results

### 3. RevenueAnalysisResult
Statistical validation output.

**Metrics:**
- Total/attributed revenue, average deal value, win rate
- Average margin, margin violations, average ROI
- Revenue lift %, p-value, confidence intervals
- NNP score, KIO classification, recommendation

---

## 🚀 Usage Examples

### Example 1: Log Revenue Events

```python
from aican.validation.h0m_revenue_loop import (
    H0MRevenueLoop,
    RevenueEvent,
    RevenueStage
)
from datetime import datetime, timezone
import uuid

# Initialize revenue loop
revenue_loop = H0MRevenueLoop()

# Log H59 (Product Agent) revenue event
h59_event = RevenueEvent(
    event_id=str(uuid.uuid4()),
    deal_id="DEAL_12345",
    customer_id="CUST_67890",
    timestamp=datetime.now(timezone.utc).isoformat(),
    agent_id="H59_PRODUCT",
    agent_interaction_type="offer_generation",
    deal_value_usd=75000.00,  # $75K deal (up from $50K baseline)
    gross_margin_pct=43.5,
    agent_cost_usd=0.35,
    stage=RevenueStage.CLOSED_WON,
    is_won=True,
    is_attributed=True,
    attribution_weight=0.8,  # 80% attributed to AI
    quality_score=3.9,  # Improved from 3.2 baseline
    personalization_score=3.6,  # Improved from 2.8 baseline
    generation_time_seconds=2700,  # 45 minutes (down from 4 hours)
    baseline_deal_value_usd=50000.00,
    baseline_margin_pct=42.0,
)

success, message = revenue_loop.log_revenue_event(h59_event)
print(f"Event logged: {success}, {message}")
```

### Example 2: Analyze Revenue Performance

```python
# Analyze last 30 days
analysis = revenue_loop.analyze_revenue_performance(
    agent_id="H59_PRODUCT",
    days=30
)

if analysis:
    print(f"NNP Score: {analysis.nnp_score:.3f}")
    print(f"KIO Action: {analysis.kio_action}")
    print(f"Total Revenue: ${analysis.total_revenue_usd:,.2f}")
    print(f"ROI: {analysis.average_roi * 100:.1f}%")
    print(f"Revenue Lift: {analysis.revenue_lift_pct:+.1f}%")
    print(f"Statistical Significance: p = {analysis.p_value:.4f}")
```

### Example 3: Get Dashboard Summary

```python
# Get dashboard-friendly summary
summary = revenue_loop.get_revenue_summary("H60_SALES", days=30)

if summary["status"] == "success":
    print("Revenue Summary:")
    print(f"  Total Revenue: ${summary['summary']['total_revenue_usd']:,.2f}")
    print(f"  Win Rate: {summary['summary']['win_rate']:.1f}%")
    print(f"  Average Margin: {summary['summary']['average_margin_pct']:.1f}%")
    print(f"  NNP Score: {summary['performance']['nnp_score']:.3f}")
    print(f"  KIO Action: {summary['performance']['kio_action']}")
```

---

## 📈 NNP Score Calculation

**Formula:**
```
NNP = (Win Rate × 0.40) + (Margin × 0.30) + (ROI × 0.20) + (Compliance × 0.10)
```

**Components:**
1. **Win Rate (40%)**: Normalized to 30% target
   - `win_rate_score = min(1.0, win_rate / 0.30)`

2. **Margin Performance (30%)**: Normalized to 42% target
   - `margin_score = min(1.0, avg_margin / 42.0)` if margin ≥ 40%
   - `margin_score = 0.0` if margin < 40% (floor violation)

3. **ROI Performance (20%)**: Capped at 300% ROI
   - `roi_score = min(1.0, max(0.0, avg_roi / 3.0))`

4. **Compliance (10%)**: Penalty for margin violations
   - `compliance_rate = 1.0 - (violations / total_events)`

**KIO Thresholds:**
- **KEEP (NNP ≥ 0.70)**: Agent drives measurable revenue → Deploy
- **INTEGRATE (0.40 ≤ NNP < 0.70)**: Shows promise → Optimize
- **OMIT (NNP < 0.40)**: Fails validation → Investigate/deprecate

---

## 🧪 Testing with Mock Data

Run the comprehensive test suite:

```bash
python3 tests/test_h0m_revenue_loop.py
```

**Test Coverage:**
- 60 baseline events (no AI agents)
- 60 AI-enhanced events (with H59/H60)
- Statistical validation (n=60, p<0.05)
- KIO classification
- Margin floor compliance
- ROI calculation

**Expected Output:**
```
H59 (Product Agent) Summary:
  Total Revenue: $2,450,000
  Attributed Revenue: $1,960,000
  Win Rate: 25.0%
  Average ROI: 125%
  NNP Score: 0.82
  KIO Action: KEEP
  Revenue Lift: +25.3%
  Statistical Significance: p = 0.003 ✅

H60 (Sales Agent) Summary:
  Total Revenue: $2,300,000
  Attributed Revenue: $1,610,000
  Win Rate: 23.0%
  Average Margin: 42.1%
  Margin Violations: 0
  NNP Score: 0.75
  KIO Action: KEEP
```

---

## 🔗 Integration with Master TAA Workflow

The H0M Revenue Loop integrates seamlessly with the Master TAA Orchestration:

```python
from aican.workflows.master_taa_with_revenue_validation import (
    MasterTAAWithRevenueValidation
)

# Create workflow with revenue validation
workflow = MasterTAAWithRevenueValidation()

# Execute (automatically includes revenue validation)
result = await workflow.execute({
    "execution_id": "exec_12345",
    "trigger_type": "scheduler"
})

# Check revenue validation results
if result.metrics.get("revenue_validation_passed"):
    print("✅ Revenue validation passed - agents deliver business value")
    print(f"H59 Revenue: ${result.metrics['h59_revenue_validation']['summary']['attributed_revenue_usd']:,.2f}")
    print(f"H60 Revenue: ${result.metrics['h60_revenue_validation']['summary']['attributed_revenue_usd']:,.2f}")
```

---

## 📊 Dashboard Integration

### Grafana/Datadog Dashboard Queries

```sql
-- Total attributed revenue (last 30 days)
SELECT
    agent_id,
    SUM(deal_value_usd * attribution_weight) as attributed_revenue
FROM revenue_events
WHERE
    is_won = 1
    AND timestamp >= datetime('now', '-30 days')
GROUP BY agent_id;

-- Win rate trend
SELECT
    DATE(timestamp) as date,
    agent_id,
    COUNT(*) as total_deals,
    SUM(CASE WHEN is_won = 1 THEN 1 ELSE 0 END) as won_deals,
    CAST(SUM(CASE WHEN is_won = 1 THEN 1 ELSE 0 END) AS FLOAT) / COUNT(*) as win_rate
FROM revenue_events
WHERE timestamp >= datetime('now', '-30 days')
GROUP BY DATE(timestamp), agent_id
ORDER BY date DESC;

-- Margin compliance
SELECT
    agent_id,
    COUNT(*) as total_won,
    SUM(CASE WHEN gross_margin_pct < 40.0 THEN 1 ELSE 0 END) as violations,
    AVG(gross_margin_pct) as avg_margin
FROM revenue_events
WHERE is_won = 1
GROUP BY agent_id;
```

---

## 🚨 Alerts and Monitoring

### Critical Alerts

1. **Margin Floor Violation**
   - **Trigger**: H60 deal closes with margin < 40%
   - **Action**: Immediate investigation, block future deals
   - **Severity**: P0

2. **Negative ROI**
   - **Trigger**: Agent ROI < 0% over 7 days
   - **Action**: Pause agent, investigate costs
   - **Severity**: P1

3. **Statistical Significance Lost**
   - **Trigger**: p-value > 0.05 in weekly analysis
   - **Action**: Review agent performance, validate metrics
   - **Severity**: P2

4. **NNP Score Drop**
   - **Trigger**: NNP < 0.40 for 2 consecutive weeks
   - **Action**: Initiate OMIT protocol, investigate regression
   - **Severity**: P1

---

## 🎯 Success Criteria

After 30 days of production usage:

- ✅ **Data Collection**: ≥30 revenue events per agent
- ✅ **Statistical Validation**: p < 0.05 for revenue lift
- ✅ **Margin Compliance**: 0 violations of 40% floor
- ✅ **Positive ROI**: Agent ROI > 100%
- ✅ **NNP Score**: ≥0.70 for both H59 and H60
- ✅ **Revenue Increase**: Measurable revenue lift vs baseline

---

## 📚 References

- **Salesforce Revenue Cloud**: https://www.salesforce.com/products/revenue-cloud/
- **Stripe Revenue Recognition**: https://stripe.com/docs/revenue-recognition
- **HubSpot Revenue Operations**: https://www.hubspot.com/products/operations/revenue-operations
- **Statistical Testing**: "Practical Statistics for Data Scientists" (O'Reilly, 2020)
- **Attribution Models**: "Marketing Analytics" (Wiley, 2021)

---

**SOP Compliance:** v25.1
**Industry References:** Salesforce, Stripe, HubSpot, Gong
**Phase:** 4 - Revenue Validation & Hardening
**Last Updated:** 2025-11-16
