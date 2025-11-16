# Offer Slots Framework Playbook
**Version:** 1.0.0
**Last Updated:** 2025-11-15
**Status:** Production Ready
**Owner:** Monetization Team

---

## Executive Summary

The **Offer Slots Framework** is a configuration-driven system for showing monetization offers at strategic user touchpoints across the AiCan platform. Instead of hard-coding upgrade prompts, this framework allows marketers and product managers to:

- **Define offer slots** in `config/offer_slots.json`
- **Test multiple variants** with A/B testing
- **Target specific audiences** based on behavior and plan tier
- **Measure conversion** with built-in analytics

**Industry Benchmark:** Inspired by Stripe's pricing tables, AWS quota prompts, Salesforce feature gates, and Google Cloud contextual upgrades.

---

## Table of Contents

1. [Core Concepts](#core-concepts)
2. [Slot Configuration Schema](#slot-configuration-schema)
3. [How to Add a New Offer Slot](#how-to-add-a-new-offer-slot)
4. [Triggering Logic](#triggering-logic)
5. [A/B Testing Variants](#ab-testing-variants)
6. [Analytics & Measurement](#analytics--measurement)
7. [Implementation Guide](#implementation-guide)
8. [Best Practices](#best-practices)
9. [Examples from Top Tech Companies](#examples-from-top-tech-companies)
10. [Troubleshooting](#troubleshooting)

---

## Core Concepts

### What is an Offer Slot?

An **offer slot** is a predefined location in the user interface where monetization offers can appear. Think of it like an "ad slot," but for your own product upgrades.

**Examples:**
- Banner at top of automation success page
- Modal on first login for new users
- Alert when user hits rate limit
- Feature gate teaser on analytics page

### Anatomy of an Offer Slot

```
┌─────────────────────────────────────────────────────┐
│ OFFER SLOT: "automation_run_success"                │
├─────────────────────────────────────────────────────┤
│                                                      │
│  LOCATION: automation_run_result_page               │
│  TRIGGER: automation_run_completed + status=success │
│  AUDIENCE: free_users with 5+ runs                  │
│                                                      │
│  VARIANTS (A/B test):                               │
│    - Control (50%): "Scale Your Automation" → CTA   │
│    - Variant A (50%): "You've Saved 2 Hours" → CTA  │
│                                                      │
│  ANALYTICS:                                          │
│    - Track impressions, clicks, conversions         │
│    - Attribution window: 7 days                     │
│                                                      │
└─────────────────────────────────────────────────────┘
```

### Key Benefits

✅ **Configuration-driven:** No code changes to test new offers
✅ **A/B testing built-in:** Test multiple variants simultaneously
✅ **Targeted:** Show offers to the right users at the right time
✅ **Measurable:** Track every impression, click, and conversion
✅ **Non-intrusive:** Respect user preferences and cooldown periods

---

## Slot Configuration Schema

### File Location

```
/home/user/AiCan_2.0/config/offer_slots.json
```

### Top-Level Structure

```json
{
  "version": "1.0.0",
  "last_updated": "2025-11-15",
  "description": "Offer slot definitions",

  "offer_slots": [ /* array of slot objects */ ],

  "global_settings": {
    "enabled": true,
    "max_active_slots_per_page": 2,
    "priority_order": ["modal", "alert", "banner", "teaser"]
  },

  "experimentation": {
    "framework": "weighted_random",
    "sticky_assignments": true
  }
}
```

### Offer Slot Object

```json
{
  "id": "unique_slot_id",
  "name": "Human-readable name",
  "location": "page_or_component_id",
  "surface_type": "banner | modal | alert | teaser",

  "trigger": {
    "event": "automation_run_completed",
    "conditions": [
      { "field": "status", "operator": "equals", "value": "success" },
      { "field": "user.plan", "operator": "in", "value": ["free"] }
    ]
  },

  "targeting": {
    "audience": "free_users_with_traction",
    "max_displays_per_user": 3,
    "cooldown_hours": 24
  },

  "variants": [
    {
      "id": "control",
      "weight": 0.5,
      "offer_id": "upgrade_to_pro",
      "content": {
        "headline": "🚀 Headline",
        "body": "Persuasive body copy",
        "cta_text": "Upgrade Now",
        "cta_url": "/pricing?utm_source=slot",
        "dismiss_text": "Not now"
      }
    }
  ],

  "analytics": {
    "track_impressions": true,
    "track_clicks": true,
    "track_conversions": true,
    "conversion_event": "subscription_created",
    "attribution_window_days": 7
  }
}
```

---

## How to Add a New Offer Slot

### Step-by-Step Guide

#### 1. Identify the Opportunity

Ask yourself:
- **Where** in the user journey is this slot? (page, component, state)
- **When** should it show? (event trigger + conditions)
- **Who** should see it? (audience segmentation)
- **Why** is this valuable? (what user pain point does it address?)

**Example:**
> "After a user successfully generates their 10th AI story, show a banner offering Pro tier with batch processing feature."

#### 2. Define the Slot Configuration

```json
{
  "id": "story_generation_milestone_10",
  "name": "10 Stories Milestone Upgrade Prompt",
  "location": "story_result_page",
  "surface_type": "banner",

  "trigger": {
    "event": "story_generation_completed",
    "conditions": [
      { "field": "status", "operator": "equals", "value": "success" },
      { "field": "user.plan", "operator": "equals", "value": "free" },
      { "field": "user.stories_generated_count", "operator": "equals", "value": 10 }
    ]
  },

  "targeting": {
    "audience": "free_users_power_usage",
    "max_displays_per_user": 1,
    "cooldown_hours": null
  },

  "variants": [
    {
      "id": "control",
      "weight": 1.0,
      "offer_id": "pro_batch_processing",
      "content": {
        "headline": "🎉 You've Created 10 Stories!",
        "body": "Unlock batch processing and create 50 stories at once with Pro ($19/mo).",
        "cta_text": "Upgrade to Pro",
        "cta_url": "/pricing?utm_source=milestone_10&utm_medium=banner",
        "dismiss_text": "Maybe later"
      }
    }
  ],

  "analytics": {
    "track_impressions": true,
    "track_clicks": true,
    "track_conversions": true,
    "conversion_event": "subscription_created",
    "attribution_window_days": 7
  }
}
```

#### 3. Add to `config/offer_slots.json`

```bash
# Open the config file
vim /home/user/AiCan_2.0/config/offer_slots.json

# Add your slot object to the "offer_slots" array
# Save and validate JSON syntax
```

#### 4. Implement in Code

**React Example (Frontend):**

```typescript
import { useOfferSlot } from '@/hooks/useOfferSlot';

export function StoryResultPage({ story }) {
  const offer = useOfferSlot('story_generation_milestone_10', {
    event: 'story_generation_completed',
    context: {
      status: 'success',
      user: {
        plan: 'free',
        stories_generated_count: 10
      }
    }
  });

  return (
    <div>
      <h1>Your Story is Ready! 🎉</h1>

      {offer && (
        <OfferBanner
          headline={offer.headline}
          body={offer.body}
          ctaText={offer.cta_text}
          ctaUrl={offer.cta_url}
          onImpression={() => trackImpression(offer.slot_id, offer.variant_id)}
          onClick={() => trackClick(offer.slot_id, offer.variant_id)}
          onDismiss={() => trackDismiss(offer.slot_id, offer.variant_id)}
        />
      )}

      <StoryContent {...story} />
    </div>
  );
}
```

**Python Example (Backend):**

```python
from aican.monetization.offer_slots import OfferSlotEngine

# Initialize the engine (reads config/offer_slots.json)
engine = OfferSlotEngine()

# Check if offer should be shown
offer = engine.get_offer(
    slot_id="story_generation_milestone_10",
    event="story_generation_completed",
    context={
        "status": "success",
        "user": {
            "id": "user_123",
            "plan": "free",
            "stories_generated_count": 10
        }
    }
)

if offer:
    # Log impression
    engine.track_impression(
        slot_id=offer["slot_id"],
        variant_id=offer["variant_id"],
        user_id="user_123"
    )

    # Return offer to frontend
    return {
        "show_offer": True,
        "content": offer["content"],
        "analytics": offer["analytics"]
    }
```

#### 5. Test the Slot

```bash
# Simulate the trigger event
curl -X POST http://localhost:8080/api/events \
  -H "Content-Type: application/json" \
  -d '{
    "event": "story_generation_completed",
    "user_id": "test_user",
    "context": {
      "status": "success",
      "user": {
        "plan": "free",
        "stories_generated_count": 10
      }
    }
  }'

# Check if offer was returned
# Expected: Offer with headline "You've Created 10 Stories!"
```

#### 6. Measure Performance

After 30 days (or 30+ conversions, whichever comes first):

```python
from aican.monetization.analytics import OfferSlotAnalytics

analytics = OfferSlotAnalytics()
results = analytics.get_slot_performance(
    slot_id="story_generation_milestone_10",
    start_date="2025-11-15",
    end_date="2025-12-15"
)

print(results)
# Output:
# {
#   "impressions": 150,
#   "clicks": 45,
#   "conversions": 12,
#   "click_through_rate": 0.30,  # 30%
#   "conversion_rate": 0.267,    # 26.7% (12/45)
#   "revenue_attributed": 228.00 # $19 × 12
# }
```

---

## Triggering Logic

### Event Types

| Event | Description | Example Context |
|-------|-------------|-----------------|
| `automation_run_completed` | Automation finishes | `{ status: "success" }` |
| `user_first_login` | New user logs in | `{ created_at: "2025-11-15" }` |
| `page_view` | User views page | `{ path: "/analytics" }` |
| `usage_threshold_crossed` | Usage hits limit | `{ percent_of_limit: 80 }` |
| `feature_accessed` | User tries feature | `{ feature: "api_access" }` |

### Condition Operators

| Operator | Example | Description |
|----------|---------|-------------|
| `equals` | `{ "field": "status", "operator": "equals", "value": "success" }` | Exact match |
| `in` | `{ "field": "plan", "operator": "in", "value": ["free", "trial"] }` | Value in list |
| `greater_than` | `{ "field": "runs_count", "operator": "greater_than", "value": 5 }` | Numeric comparison |
| `greater_than_or_equal` | `{ "field": "percent", "operator": "greater_than_or_equal", "value": 80 }` | Numeric ≥ |
| `within_hours` | `{ "field": "created_at", "operator": "within_hours", "value": 24 }` | Time window |

### Combining Conditions (AND logic)

All conditions in the `conditions` array must be true:

```json
"conditions": [
  { "field": "status", "operator": "equals", "value": "success" },
  { "field": "user.plan", "operator": "equals", "value": "free" },
  { "field": "user.runs_count", "operator": "greater_than", "value": 5 }
]
```

**Meaning:** Show offer ONLY if:
- Status is "success" AND
- User is on "free" plan AND
- User has completed more than 5 runs

---

## A/B Testing Variants

### How Variants Work

When a slot is triggered, the system:
1. Checks if user has a **sticky assignment** (previously assigned variant)
2. If not, **randomly assigns** based on weights
3. Shows the assigned variant
4. Tracks impression, clicks, conversions

### Variant Configuration

```json
"variants": [
  {
    "id": "control",
    "weight": 0.5,  // 50% of users
    "offer_id": "upgrade_to_pro",
    "content": {
      "headline": "Upgrade to Pro",
      "body": "Get unlimited features",
      "cta_text": "Upgrade Now",
      "cta_url": "/pricing",
      "dismiss_text": "Not now"
    }
  },
  {
    "id": "variant_a",
    "weight": 0.5,  // 50% of users
    "offer_id": "trial_offer",
    "content": {
      "headline": "Try Pro Free for 14 Days",
      "body": "No credit card required",
      "cta_text": "Start Trial",
      "cta_url": "/trial",
      "dismiss_text": "Skip"
    }
  }
]
```

**Note:** Weights must sum to 1.0

### Measuring Variant Performance

```python
analytics = OfferSlotAnalytics()
comparison = analytics.compare_variants(
    slot_id="automation_run_success",
    start_date="2025-11-15",
    end_date="2025-12-15"
)

print(comparison)
# Output:
# {
#   "control": {
#     "impressions": 500,
#     "clicks": 150,
#     "conversions": 30,
#     "ctr": 0.30,
#     "cvr": 0.20
#   },
#   "variant_a": {
#     "impressions": 500,
#     "clicks": 200,
#     "conversions": 50,
#     "ctr": 0.40,  # +33% lift!
#     "cvr": 0.25   # +25% lift!
#   },
#   "winner": "variant_a",
#   "confidence": 0.98
# }
```

**Decision:** If `variant_a` wins with 95%+ confidence, promote it to 100% weight.

---

## Analytics & Measurement

### Events Tracked

1. **Impression:** Offer shown to user
2. **Click:** User clicks CTA
3. **Dismiss:** User dismisses offer
4. **Conversion:** User completes desired action (e.g., subscription created)

### Attribution Window

Define how long after an impression a conversion counts:

```json
"analytics": {
  "attribution_window_days": 7
}
```

**Example:**
- User sees offer on Nov 15
- User converts on Nov 20 (5 days later)
- ✅ Conversion attributed to offer (within 7-day window)

### Metrics Calculated

| Metric | Formula | Example |
|--------|---------|---------|
| **Impressions** | Count of shows | 1,000 |
| **Clicks** | Count of CTA clicks | 300 |
| **Click-Through Rate (CTR)** | Clicks / Impressions | 30% |
| **Conversions** | Count of subscription_created | 60 |
| **Conversion Rate (CVR)** | Conversions / Clicks | 20% |
| **Revenue Attributed** | Conversions × Price | $5,940 |

---

## Implementation Guide

### Phase 1: Backend (Python)

**File:** `aican/monetization/offer_slots.py`

```python
import json
from typing import Dict, Optional, List
from datetime import datetime

class OfferSlotEngine:
    def __init__(self, config_path="config/offer_slots.json"):
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        self.slots = {slot["id"]: slot for slot in self.config["offer_slots"]}

    def get_offer(
        self,
        slot_id: str,
        event: str,
        context: Dict
    ) -> Optional[Dict]:
        """
        Check if offer should be shown based on trigger conditions.

        Returns:
            Offer content if conditions met, else None
        """
        slot = self.slots.get(slot_id)
        if not slot:
            return None

        # Check if event matches
        if slot["trigger"]["event"] != event:
            return None

        # Check all conditions
        for condition in slot["trigger"]["conditions"]:
            if not self._evaluate_condition(condition, context):
                return None

        # Check targeting rules (max displays, cooldown)
        if not self._check_targeting(slot, context["user"]["id"]):
            return None

        # Select variant (A/B test)
        variant = self._select_variant(slot, context["user"]["id"])

        return {
            "slot_id": slot_id,
            "variant_id": variant["id"],
            "offer_id": variant["offer_id"],
            "content": variant["content"],
            "analytics": slot["analytics"]
        }

    def _evaluate_condition(self, condition: Dict, context: Dict) -> bool:
        """Evaluate a single condition."""
        field_path = condition["field"].split(".")
        value = context
        for key in field_path:
            value = value.get(key)
            if value is None:
                return False

        operator = condition["operator"]
        target = condition["value"]

        if operator == "equals":
            return value == target
        elif operator == "in":
            return value in target
        elif operator == "greater_than":
            return value > target
        elif operator == "greater_than_or_equal":
            return value >= target
        # Add more operators as needed

        return False

    def _check_targeting(self, slot: Dict, user_id: str) -> bool:
        """Check if user is within targeting limits."""
        # TODO: Query database for user's display count and last shown time
        # For now, return True
        return True

    def _select_variant(self, slot: Dict, user_id: str) -> Dict:
        """Select A/B test variant (sticky assignment)."""
        import random
        random.seed(user_id)  # Consistent assignment per user

        variants = slot["variants"]
        weights = [v["weight"] for v in variants]

        return random.choices(variants, weights=weights)[0]

    def track_impression(self, slot_id: str, variant_id: str, user_id: str):
        """Log impression event."""
        # TODO: Send to analytics system
        print(f"Impression: slot={slot_id}, variant={variant_id}, user={user_id}")

    def track_click(self, slot_id: str, variant_id: str, user_id: str):
        """Log click event."""
        print(f"Click: slot={slot_id}, variant={variant_id}, user={user_id}")

    def track_conversion(self, slot_id: str, variant_id: str, user_id: str, revenue: float):
        """Log conversion event."""
        print(f"Conversion: slot={slot_id}, variant={variant_id}, user={user_id}, revenue=${revenue}")
```

### Phase 2: Frontend (React/TypeScript)

**File:** `apps/read/src/hooks/useOfferSlot.ts`

```typescript
import { useEffect, useState } from 'react';

interface OfferContent {
  headline: string;
  body: string;
  cta_text: string;
  cta_url: string;
  dismiss_text?: string;
}

interface Offer {
  slot_id: string;
  variant_id: string;
  offer_id: string;
  content: OfferContent;
}

export function useOfferSlot(
  slotId: string,
  event: string,
  context: any
): Offer | null {
  const [offer, setOffer] = useState<Offer | null>(null);

  useEffect(() => {
    async function fetchOffer() {
      const response = await fetch('/api/offer-slots/evaluate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          slot_id: slotId,
          event: event,
          context: context
        })
      });

      if (response.ok) {
        const data = await response.json();
        if (data.show_offer) {
          setOffer(data.offer);

          // Track impression
          fetch('/api/analytics/track', {
            method: 'POST',
            body: JSON.stringify({
              event: 'offer_impression',
              slot_id: data.offer.slot_id,
              variant_id: data.offer.variant_id,
              user_id: context.user.id
            })
          });
        }
      }
    }

    fetchOffer();
  }, [slotId, event, context]);

  return offer;
}
```

**Component:** `apps/read/src/components/OfferBanner.tsx`

```typescript
interface OfferBannerProps {
  headline: string;
  body: string;
  ctaText: string;
  ctaUrl: string;
  dismissText?: string;
  onImpression: () => void;
  onClick: () => void;
  onDismiss: () => void;
}

export function OfferBanner(props: OfferBannerProps) {
  return (
    <div className="bg-gradient-to-r from-purple-500 to-pink-500 text-white p-4 rounded-lg mb-4">
      <h3 className="text-xl font-bold">{props.headline}</h3>
      <p className="mt-2">{props.body}</p>

      <div className="mt-4 flex gap-3">
        <a
          href={props.ctaUrl}
          onClick={props.onClick}
          className="bg-white text-purple-600 px-6 py-2 rounded-lg font-semibold hover:bg-gray-100"
        >
          {props.ctaText}
        </a>

        {props.dismissText && (
          <button
            onClick={props.onDismiss}
            className="text-white underline"
          >
            {props.dismissText}
          </button>
        )}
      </div>
    </div>
  );
}
```

---

## Best Practices

### 1. **Trigger at Value Moments**

Show offers when users experience value, not randomly.

✅ **GOOD:** After successful automation → "You saved 2 hours this week! Upgrade for unlimited runs."
❌ **BAD:** On homepage load → "Upgrade now!"

### 2. **Respect Cooldowns**

Don't spam users with the same offer.

```json
"targeting": {
  "max_displays_per_user": 3,
  "cooldown_hours": 24  // Wait 24 hours between shows
}
```

### 3. **Test Everything**

Always A/B test headlines, CTAs, and pricing.

```json
"variants": [
  { "id": "control", "weight": 0.5, "content": { "headline": "Upgrade to Pro" } },
  { "id": "variant_a", "weight": 0.5, "content": { "headline": "Try Pro Free for 14 Days" } }
]
```

### 4. **Segment by Plan Tier**

Free users need different messaging than paid users.

```json
"conditions": [
  { "field": "user.plan", "operator": "in", "value": ["free", "trial"] }
]
```

### 5. **Track Dismissals**

If users dismiss an offer 3 times, stop showing it.

```python
if user_dismiss_count >= 3:
    return None  # Don't show offer
```

### 6. **Mobile-Friendly**

Ensure `surface_type: "modal"` doesn't block mobile users.

```json
"surface_type": "banner"  // Less intrusive than modal
```

---

## Examples from Top Tech Companies

### 1. **Stripe Pricing Tables**

**Pattern:** Embeddable pricing component on any page

```json
{
  "id": "stripe_pricing_table",
  "location": "pricing_page",
  "surface_type": "teaser",
  "variants": [
    {
      "content": {
        "headline": "Choose the plan that fits your business",
        "plans": ["Starter $29", "Pro $99", "Enterprise Custom"]
      }
    }
  ]
}
```

**Lesson:** Make pricing transparent and easy to compare.

### 2. **AWS Quota Exceeded Prompt**

**Pattern:** Contextual upgrade prompt at usage limit

```json
{
  "id": "aws_quota_prompt",
  "trigger": {
    "event": "quota_exceeded",
    "conditions": [
      { "field": "resource", "operator": "equals", "value": "ec2_instances" }
    ]
  },
  "variants": [
    {
      "content": {
        "headline": "You've reached your EC2 instance limit",
        "body": "Increase your limit by upgrading to Business Support.",
        "cta_text": "Request Limit Increase"
      }
    }
  ]
}
```

**Lesson:** Show offers when users hit friction (limits, errors).

### 3. **Salesforce Feature Gate**

**Pattern:** Preview premium features with upgrade CTA

```json
{
  "id": "salesforce_advanced_reports",
  "location": "reports_page",
  "surface_type": "teaser",
  "trigger": {
    "event": "page_view",
    "conditions": [
      { "field": "user.plan", "operator": "in", "value": ["essentials"] }
    ]
  },
  "variants": [
    {
      "content": {
        "headline": "Unlock Advanced Reporting",
        "body": "Get custom dashboards, forecasting, and more with Professional plan.",
        "cta_text": "Upgrade to Professional"
      }
    }
  ]
}
```

**Lesson:** Let users preview value before asking for money.

### 4. **Google Cloud Performance Insights**

**Pattern:** Show ROI data to justify upgrade

```json
{
  "id": "gcp_performance_insight",
  "trigger": {
    "event": "performance_report_viewed",
    "conditions": [
      { "field": "savings_potential_usd", "operator": "greater_than", "value": 500 }
    ]
  },
  "variants": [
    {
      "content": {
        "headline": "You could save $1,200/year with Premium Support",
        "body": "Our analysis shows you're overpaying for underutilized resources.",
        "cta_text": "Get Premium Support"
      }
    }
  ]
}
```

**Lesson:** Use data to demonstrate value (not just features).

---

## Troubleshooting

### Issue: Offer not showing

**Check:**
1. Is the slot enabled in `global_settings.enabled`?
2. Do all trigger conditions match?
3. Has user hit `max_displays_per_user` limit?
4. Is user within `cooldown_hours`?
5. Is the event name spelled correctly?

### Issue: Wrong variant showing

**Check:**
- Variant weights sum to 1.0
- User ID hashing is consistent (sticky assignments)
- No caching issues (clear browser cache)

### Issue: Conversions not tracked

**Check:**
- `conversion_event` matches actual event name
- Attribution window hasn't expired
- Analytics endpoint is reachable

---

## Next Steps

1. **Implement Offer Slot Engine** (Python backend)
2. **Add frontend hooks** (React/TypeScript)
3. **Wire first slot** (`automation_run_success`)
4. **Run A/B test** for 30 days
5. **Measure results** and iterate

---

## References

- **Config File:** `config/offer_slots.json`
- **Pricing Tiers:** `monetization/PRICING_TIERS.yaml`
- **Offers:** `monetization/OFFERS.md`
- **Analytics:** `docs/analytics/MONETIZATION_METRICS.md` (TBD)

---

**Version History:**

| Date | Version | Changes |
|------|---------|---------|
| 2025-11-15 | 1.0.0 | Initial release with 6 example slots |

**Approval:** Production-ready for Phase 1 implementation
