# Monetization Flags & Instrumentation (H1/H2/H3) - Usage Notes

## Overview

Feature flags and event instrumentation for AiDSM monetization experiments.

## Usage (Server-Side / UI)

**Evaluate flags for a user/session:**
```ts
import { evaluateMonetizationFlags } from 'apps/read/lib/feature-flags';
const flags = evaluateMonetizationFlags(currentFlagSet, user.id);
// flags.pricingCompareEnabled, flags.pricingCompareVariant, flags.firstSessionDiscountEnabled, etc.
```

**Track assignments & KPI events:**
```ts
import { trackExperimentAssignment, trackEvent } from 'apps/read/lib/monetization-events';

// On assignment (deterministic evaluate + show modal)
await trackExperimentAssignment({ experimentId: 'H1_pricing_compare', variant: 'three_column', userId: user.id });

// On CTA click
await trackEvent('pricing_cta_click', { experiment: 'H1_pricing_compare', variant: 'three_column', product: 'premium' });
```

## Operational Guardrails

- **Defaults are conservative:** All monetization features disabled and rollout_pct = 0
- **Deploy to staging** with small rollout (5-10%) and validate events arrive in analytics + local bus
- **Run H0M gate** (scripts/h0m_gate_client.py) and ensure P1/P0 checks pass before promotion

## Experiments

### H1: Pricing Compare Table
- **Hypothesis:** 3-column compare table increases CTA CTR +10%
- **Flag:** `enable_pricing_compare_table`
- **Variant:** `pricing_compare_table_variant`
- **Rollout:** `pricing_compare_table_rollout_pct`

### H2: First-Session Annual Discount
- **Hypothesis:** 40% annual discount on first session increases conversion +15%
- **Flag:** `enable_first_session_annual_discount`
- **Discount:** `first_session_annual_discount_pct` (default 40)
- **Rollout:** `first_session_annual_discount_rollout_pct`

### H3: Pause-at-Cancel
- **Hypothesis:** Pause option at cancel reduces churn −20%
- **Flag:** `enable_pause_at_cancel`
- **Rollout:** `pause_at_cancel_rollout_pct`

## Framework

- **AiDSM:** GENERATE → TEST → OUTCOME → LEARN
- **SOP v22.2 §12:** Decision framework with evidence-based decisions
- **Zero Regression:** Automated guardrails via CI/CD
