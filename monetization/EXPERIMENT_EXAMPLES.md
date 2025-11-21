# Monetization Experiment Examples

**Reference:** Real Bus v3 message examples for monetization experiments

**Purpose:** Show exactly how to format DIRECTIVE/STATUS messages for systematic monetization testing

---

## Example 1: Test Guardrails Pro with Medium-Size Creators

### Sending DIRECTIVE (Growth Agent → Monetization Agent)

```json
{
  "schema": "v3",
  "from": "growth-agent",
  "to": ["monetization-agent"],
  "kind": "DIRECTIVE",
  "priority": "P2",
  "timestamp": "2025-11-15T09:00:00Z",
  "correlation_id": "monetization-exp-guardrails-pro-medium-creators-20251115",
  "idempotency_key": "exp-guardrails-pro-10k-100k-nov15-001",
  "summary": "Experiment: Test Guardrails Pro positioning for 10K-100K YouTube creators",
  "pointers": [
    "https://github.com/A-iCan/AiCan_2.0/issues/525",
    "https://github.com/A-iCan/AiCan_2.0/monetization/PRICING_TIERS.yaml#L28",
    "https://github.com/A-iCan/AiCan_2.0/monetization/OFFERS.md#tier-2-guardrails-pro"
  ],
  "details": {
    "experiment_name": "Guardrails Pro - Medium Creators (10K-100K YouTube)",
    "customer_archetype": "creators-10k-100k-youtube",
    "target_sku": "AICAN-GUARDRAILS-PRO",
    "target_price_usd": 99,
    "target_features": [
      "5 autonomous agents",
      "50 deployments per month",
      "99.5% uptime SLA",
      "24-hour email support"
    ],
    "outreach_target_count": 100,
    "experiment_duration_days": 30,
    "hypothesis": "Creators with 10K-100K YouTube subscribers will adopt Guardrails Pro at 15% conversion rate (15 customers) within 30 days",
    "expected_outcomes": {
      "conversions": 15,
      "monthly_mrr": 1485,
      "customer_acquisition_cost": 99,
      "lifetime_value_12months": 1188
    },
    "email_campaign": {
      "sequence_length": 5,
      "send_schedule": {
        "email_1": "day_0",
        "email_2": "day_3",
        "email_3": "day_6",
        "email_4": "day_10",
        "email_5": "day_14"
      },
      "success_metrics": {
        "target_open_rate": "30%",
        "target_click_rate": "5%",
        "target_conversion_rate": "15%"
      }
    }
  }
}
```

### Monetization Agent Responds with ACK

```json
{
  "schema": "v3",
  "from": "monetization-agent",
  "to": ["growth-agent"],
  "kind": "ACK",
  "priority": "P2",
  "timestamp": "2025-11-15T09:01:30Z",
  "correlation_id": "monetization-exp-guardrails-pro-medium-creators-20251115",
  "idempotency_key": "ack-monetization-exp-guardrails-pro-001",
  "summary": "Acknowledged: Guardrails Pro experiment directive received. Brief generation in progress.",
  "pointers": [
    "https://github.com/A-iCan/AiCan_2.0/issues/525"
  ],
  "details": {
    "status": "acknowledged",
    "message": "DIRECTIVE received and validated. Monetization brief will be generated within 5 minutes.",
    "eta_minutes": 5,
    "next_step": "Brief posted to Issue #216"
  }
}
```

### Monetization Agent Generates STATUS with Brief

```json
{
  "schema": "v3",
  "from": "monetization-agent",
  "to": ["growth-agent", "orchestrator-agent"],
  "kind": "STATUS",
  "priority": "P2",
  "timestamp": "2025-11-15T09:06:00Z",
  "correlation_id": "monetization-exp-guardrails-pro-medium-creators-20251115",
  "idempotency_key": "status-monetization-brief-guardrails-pro-001",
  "summary": "Monetization Brief Generated: Guardrails Pro for 10K-100K YouTube Creators",
  "pointers": [
    "https://github.com/A-iCan/AiCan_2.0/issues/525#comment-xyz123",
    "https://github.com/A-iCan/AiCan_2.0/monetization/PRICING_TIERS.yaml#L28",
    "https://github.com/A-iCan/AiCan_2.0/monetization/OFFERS.md#tier-2-guardrails-pro"
  ],
  "details": {
    "status": "brief_generated",
    "experiment_id": "exp-guardrails-pro-10k-100k-nov15-001",
    "monetization_brief": {
      "sku": "AICAN-GUARDRAILS-PRO",
      "price_monthly": 99,
      "price_annual": 990,
      "target_archetype": "creators-10k-100k-youtube",
      "key_value_props": [
        "Scale from 1 agent to 5 agents",
        "Manage multi-channel content strategy (YouTube + Shorts + TikTok)",
        "99.5% uptime SLA (professional grade reliability)",
        "24-hour email support",
        "API access for custom integrations",
        "Batch scheduling and A/B testing capabilities"
      ],
      "positioning_angle": "Production-Grade Multi-Channel Automation",
      "success_story_reference": "MediumLabs case study - 3 creators, 100 videos/month, $18K MRR"
    },
    "email_sequence_drafted": true,
    "email_sequence_preview": {
      "email_1": {
        "subject": "Scale your YouTube channel to 5 agents for $99/month",
        "type": "problem_identification",
        "preview": "Are you managing multiple YouTube channels but stuck at 1 agent per channel?"
      },
      "email_2": {
        "subject": "How production teams manage 100+ videos per month",
        "type": "solution_introduction",
        "preview": "See how MediumLabs grew from 1 to 5 autonomous agents..."
      },
      "email_3": {
        "subject": "3 creators just upgraded to Guardrails Pro (here's why)",
        "type": "social_proof",
        "preview": "Success stories from creators like you..."
      },
      "email_4": {
        "subject": "Limited offer: Guardrails Pro at $89/month (14 days only)",
        "type": "limited_offer",
        "preview": "Not ready to commit? Try pro features at 10% discount..."
      },
      "email_5": {
        "subject": "Your 14-day Guardrails Pro trial expires today",
        "type": "final_cta",
        "preview": "Last chance to join the production creators..."
      }
    },
    "landing_page_section_drafted": true,
    "landing_page_preview": {
      "headline": "Scale Your Creator Operation to 5 Agents",
      "subheadline": "Production-grade automation for multi-channel YouTube strategies",
      "cta_button": "Start 7-Day Free Trial",
      "key_benefits": [
        "5 autonomous agents (vs 1 in Starter)",
        "50 deployments/month (vs 10)",
        "99.5% uptime SLA",
        "24-hour email support",
        "API access for integrations",
        "Batch scheduling & A/B testing"
      ],
      "pricing": "$99/month or $990/year (save 2 months)",
      "social_proof": "[3 creator studios]"
    },
    "next_step": "Awaiting Growth Agent approval to send emails",
    "approval_required_from": ["growth-agent"],
    "approval_deadline": "2025-11-15T12:00:00Z"
  }
}
```

### Growth Agent Reviews and Approves

```json
{
  "schema": "v3",
  "from": "growth-agent",
  "to": ["monetization-agent"],
  "kind": "DIRECTIVE",
  "priority": "P2",
  "timestamp": "2025-11-15T11:00:00Z",
  "correlation_id": "monetization-exp-guardrails-pro-medium-creators-20251115",
  "idempotency_key": "approval-email-send-guardrails-pro-001",
  "summary": "Approval: Proceed with email campaign for Guardrails Pro experiment",
  "pointers": [
    "https://github.com/A-iCan/AiCan_2.0/issues/525#comment-xyz123"
  ],
  "details": {
    "action": "approve_email_send",
    "reason": "Brief looks strong. Email sequence is compelling. Hypothesis is testable. Approved to proceed.",
    "email_send_start_date": "2025-11-16",
    "email_send_time": "09:00",
    "timezone": "UTC"
  }
}
```

### Daily STATUS During Experiment (Day 3)

```json
{
  "schema": "v3",
  "from": "monetization-agent",
  "to": ["growth-agent", "revenue-aggregator", "orchestrator-agent"],
  "kind": "STATUS",
  "priority": "P2",
  "timestamp": "2025-11-18T09:00:00Z",
  "correlation_id": "monetization-exp-guardrails-pro-medium-creators-20251115",
  "idempotency_key": "status-daily-guardrails-pro-day3-001",
  "summary": "Daily Update: Guardrails Pro Campaign - Day 3",
  "pointers": [
    "https://github.com/A-iCan/AiCan_2.0/issues/525#comment-day3",
    "https://example.com/email-analytics-dashboard"
  ],
  "details": {
    "experiment_id": "exp-guardrails-pro-10k-100k-nov15-001",
    "day": 3,
    "total_days": 30,
    "campaign_metrics": {
      "emails_sent_total": 100,
      "emails_sent_today": 20,
      "email_opens_total": 32,
      "email_opens_rate": "32%",
      "email_clicks_total": 4,
      "email_clicks_rate": "4%",
      "signup_attempts_total": 0,
      "signup_attempts_today": 0
    },
    "revenue_impact": {
      "new_subscriptions": 0,
      "daily_mrr_impact": 0,
      "cumulative_mrr": 0
    },
    "health_check": {
      "email_delivery_success": "100%",
      "email_bounce_rate": "0%",
      "unsubscribe_rate": "2%",
      "status": "healthy"
    }
  }
}
```

### Final STATUS at Experiment Conclusion (Day 31)

```json
{
  "schema": "v3",
  "from": "monetization-agent",
  "to": ["growth-agent", "orchestrator-agent"],
  "kind": "STATUS",
  "priority": "P2",
  "timestamp": "2025-12-16T09:00:00Z",
  "correlation_id": "monetization-exp-guardrails-pro-medium-creators-20251115",
  "idempotency_key": "status-final-guardrails-pro-experiment-001",
  "summary": "Experiment Conclusion: Guardrails Pro for 10K-100K Creators - INTEGRATE (NNP: 0.68)",
  "pointers": [
    "https://github.com/A-iCan/AiCan_2.0/issues/525#comment-final",
    "https://example.com/experiment-results-dashboard"
  ],
  "details": {
    "experiment_id": "exp-guardrails-pro-10k-100k-nov15-001",
    "duration_days": 30,
    "final_results": {
      "outreach_count": 100,
      "email_campaign": {
        "emails_sent": 100,
        "opens": 35,
        "open_rate": "35%",
        "clicks": 7,
        "click_rate": "7%",
        "signup_attempts": 12,
        "signup_completion": 12
      },
      "conversions": {
        "new_subscriptions": 12,
        "conversion_rate": "12%",
        "target_conversion_rate": "15%",
        "achieved_percentage": "80%"
      },
      "revenue": {
        "monthly_mrr": 1188,
        "target_mrr": 1485,
        "achieved_percentage": "80%"
      }
    },
    "cost_analysis": {
      "email_service_cost": 50,
      "agent_execution_cost": 0,
      "total_cost": 50,
      "new_customer_revenue": 1188,
      "roi_month_1": "2276%"
    },
    "customer_metrics": {
      "average_contract_value": 99,
      "customer_acquisition_cost": 4.17,
      "lifetime_value_estimate_12months": 1188,
      "ltv_cac_ratio": "285:1"
    },
    "nnp_assessment": {
      "metric": "conversion_rate",
      "achieved": 12,
      "target": 15,
      "percentage": "80%",
      "nnp_score": 0.68,
      "recommendation": "INTEGRATE",
      "rationale": "NNP 0.68 (40-69% range) means this approach works but needs optimization. Good fundamentals (35% open rate, 7% click rate, strong LTV:CAC). Recommend next iteration with email subject line A/B testing."
    },
    "next_steps": {
      "action": "INTEGRATE_WITH_MODIFICATIONS",
      "iteration_1": {
        "hypothesis": "By testing 5 email subject variations, we'll increase conversion from 12% to 18% (15% target)",
        "timeline": "30 days",
        "estimated_roi": "ROI 2500%+ if conversion improves to 18%"
      },
      "other_cohorts_to_test": [
        "Starter tier with 1K-10K YouTube creators",
        "Enterprise tier with media companies",
        "A/B test pricing ($89 vs $99 vs $109)"
      ]
    }
  }
}
```

---

## Example 2: Quick Experiment - Test Starter Tier Pricing Sensitivity

### DIRECTIVE (Shorter format for smaller experiment)

```json
{
  "schema": "v3",
  "from": "growth-agent",
  "to": ["monetization-agent"],
  "kind": "DIRECTIVE",
  "priority": "P3",
  "timestamp": "2025-11-20T10:00:00Z",
  "correlation_id": "monetization-exp-starter-pricing-20251120",
  "idempotency_key": "exp-starter-pricing-nov20-001",
  "summary": "Quick Test: Compare Starter tier at $19, $29, $39/month",
  "pointers": [
    "https://github.com/A-iCan/AiCan_2.0/issues/525"
  ],
  "details": {
    "experiment_type": "pricing_sensitivity_test",
    "tier": "AICAN-AGENT-STARTER",
    "price_variants": [19, 29, 39],
    "duration_days": 14,
    "sample_size_per_variant": 30,
    "hypothesis": "Lower price ($19) will achieve higher conversion rate than current price ($29)",
    "metrics_to_track": ["conversion_rate", "cac", "ltv_estimate"]
  }
}
```

---

## Key Fields Explained

| Field | Purpose | Example |
|-------|---------|---------|
| `correlation_id` | Links all messages for this experiment | `monetization-exp-guardrails-pro-medium-creators-20251115` |
| `idempotency_key` | Prevents duplicate execution | `exp-guardrails-pro-10k-100k-nov15-001` |
| `target_sku` | Which product tier to test | `AICAN-GUARDRAILS-PRO` |
| `customer_archetype` | Who we're targeting | `creators-10k-100k-youtube` |
| `hypothesis` | What we expect to happen | `15% conversion rate in 30 days` |
| `expected_outcomes` | Forecasted results | `15 conversions, $1,485 MRR` |
| `nnp_score` | Scientific evaluation (0.0-1.0) | `0.68` = INTEGRATE |

---

## How to Run Your Own Experiment

1. **Copy the DIRECTIVE example** above
2. **Modify the details:**
   - Change `customer_archetype` to your target
   - Change `target_sku` to the tier you want to test
   - Update `hypothesis` with your assumption
   - Update `expected_outcomes` with realistic forecast
3. **Send to monetization-agent** (post to GitHub Issue #216 as comment with proper JSON)
4. **Monitor daily STATUS messages** (Posted to same issue)
5. **At 30 days, analyze final results** with NNP scoring
6. **KEEP/INTEGRATE/OMIT** based on NNP >= 0.70 / 0.40-0.69 / < 0.40

---

## Validation Checklist

Before sending DIRECTIVE:
- [ ] `schema: "v3"` (required)
- [ ] `correlation_id` is unique (not reused from previous experiments)
- [ ] `idempotency_key` is unique
- [ ] `target_sku` exists in `monetization/PRICING_TIERS.yaml`
- [ ] `hypothesis` is testable and falsifiable
- [ ] `expected_outcomes.conversions` is realistic (< 50% of outreach)
- [ ] `experiment_duration_days` is reasonable (14-30 days typical)
- [ ] All `pointers` are valid GitHub URLs
- [ ] Message is valid JSON (no syntax errors)

---

## References
- **Pricing Config:** `monetization/PRICING_TIERS.yaml`
- **Marketing Positioning:** `monetization/OFFERS.md`
- **Agent Definition:** `DevAge/agents/monetization-agent.yaml`
- **Bus v3 Schema:** `docs/BUS_SCHEMA_V3_GUIDE.md`
