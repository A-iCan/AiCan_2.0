# Monetization Infrastructure

**Purpose:** Configuration-driven monetization system that enables systematic revenue experimentation via Bus v3 coordination.

**Last Updated:** 2025-11-15
**Status:** Alpha (Phase 1 complete)

---

## Quick Reference

| File | Purpose | Audience |
|------|---------|----------|
| **PRICING_TIERS.yaml** | SKU definitions (price, features, tiers) | Monetization-agent, billing systems, sales |
| **OFFERS.md** | Marketing positioning + email templates | Sales, marketing, monetization-agent |
| **README.md** | This file | All teams |
| **config/offer_slots.json** | Offer slot definitions for in-app monetization surfaces | Product, engineering, growth |
| **docs/monetization/OFFER_SLOTS_PLAYBOOK.md** | Guide for implementing offer slots | Engineering, product managers |

### Run Scripts Without Surprise Windows
- CLI helpers such as `monetization/_generated/EXECUTE_DAY2.sh` and `scripts/dashboard_deploy_now.sh` **no longer auto-open GUI windows**.
- If you actually want them to launch guides or dashboards, opt in explicitly:
  ```bash
  export AICAN_ALLOW_AUTO_OPEN=1
  ./monetization/_generated/EXECUTE_DAY2.sh
  ```
- Leave the variable unset (default) to keep everything terminal-only.

---

## How It Works

### 1. Read Configuration
The monetization-agent reads configuration files:
- `PRICING_TIERS.yaml` → Pull SKU definitions, prices, features
- `OFFERS.md` → Pull marketing positioning, email templates

### 2. Receive Experiment Directive
Growth Agent sends Bus v3 DIRECTIVE to monetization-agent with experiment details:
```json
{
  "kind": "DIRECTIVE",
  "from": "growth-agent",
  "to": ["monetization-agent"],
  "details": {
    "customer_archetype": "creators-10k-100k-youtube",
    "target_sku": "AICAN-GUARDRAILS-PRO",
    "experiment_duration_days": 30,
    "hypothesis": "Will achieve 15% conversion rate in 30 days"
  }
}
```

### 3. Generate Monetization Brief
Monetization-agent:
- Reads `PRICING_TIERS.yaml` to extract tier details
- Reads `OFFERS.md` to extract positioning + email templates
- Generates personalized Monetization Brief for this customer archetype

### 4. Post STATUS & Execute
Agent posts STATUS to GitHub Issue #216 with:
- Monetization Brief (which SKU, why, expected outcomes)
- Email sequence draft (5-email campaign)
- Landing page section draft

Growth Agent reviews and approves → Agent sends emails (via integration or manual)

### 5. Measure & Report
After 30 days:
- Track: Conversion rate, MRR generated, CAC, LTV
- Calculate: NNP score (Net-Net Positive)
- Report findings back to Growth Agent
- KEEP messaging if NNP >= 0.70, INTEGRATE if 0.40-0.69, OMIT if < 0.40

---

## Files in Detail

### PRICING_TIERS.yaml

Defines all product offerings. Structure:
```yaml
pricing_tiers:
  agent_platform_starter:       # SKU ID (machine-readable)
    sku: "AICAN-AGENT-STARTER"  # SKU code
    name: "Agent Platform Starter"  # Display name
    monthly_price_usd: 29       # Price
    annual_price_usd: 290       # Annual price (11-month discount)
    description: "..."          # One-line description
    features:                   # Feature list
      - agents_count: 1
      - deployments_per_month: 10
      - api_calls_limit: 10000
      - support: "community"
    positioning:                # Sales positioning
      elevator_pitch: "..."     # 1-sentence value prop
      use_case: "..."           # Best fit customer
      success_metric: "..."     # How we measure success
```

**Usage:**
- Monetization-agent reads this to extract pricing + features
- DevApp billing system uses this to create subscription records
- Sales teams reference this for pricing logic
- Revenue projections use this (pricing * conversion_rate)

**Update Process:**
1. Edit PRICING_TIERS.yaml
2. Validate YAML syntax (IDE or `yamllint`)
3. Commit to main branch
4. Monetization-agent reads fresh on next experiment

---

### OFFERS.md

Marketing positioning + sales copy for each tier. Structure:
```markdown
## TIER 1: Agent Platform Starter ($29/month)
### Target Customer
- Archetype: Solo creators, indie hackers
- YouTube: 1K - 10K subscribers
### Value Proposition
"Run one autonomous agent..."
### Key Benefits
1. One Autonomous Agent Included
2. Done Daily
3. Monetization from Day 1
### Success Story
"Creator Jane..."
### Email Subject Lines
- "Automate your YouTube channel for $29/month"
### Landing Page Section
```
**Usage:**
- Monetization-agent reads to populate email templates
- Generates customer-specific outreach based on archetype match
- Sales team uses as reference for customer conversations
- Marketing uses as source of truth for positioning

**Update Process:**
1. Edit OFFERS.md (add new email subjects, landing page copy)
2. Commit to main branch
3. Monetization-agent reads fresh on next experiment

---

### monetization-agent.yaml

Configuration file for the monetization agent itself (not pricing configs, but agent definition).

**Location:** `DevAge/agents/monetization-agent.yaml`

**Defines:**
- How agent reads PRICING_TIERS.yaml + OFFERS.md
- Bus v3 protocol (receives DIRECTIVE, sends STATUS)
- Execution loop (5 phases: Hypothesis → Plan → Experiment → Measure → Select)
- Decision tree (which SKU for which customer type)
- Guardrails (idempotency, pricing integrity, evidence requirement)

---

## Integration Points

### With Growth Agent
- Growth Agent sends DIRECTIVE with customer archetype
- Monetization-agent responds with STATUS + Monetization Brief
- Growth Agent approves and triggers email send

### With DevApp Billing
- New subscriptions create records in DevApp
- Monetization-agent reads subscription list to calculate MRR
- Reports daily MRR vs targets back to Growth Agent

### With Revenue Aggregator
- Tracks MRR by tier, by cohort, by experiment
- Reports daily STATUS to Issue #216

### With Email Service (Future)
- Monetization-agent drafts email sequences
- Integration sends emails (Sendgrid, custom service)
- Tracks opens, clicks, signups
- Reports conversion metrics

---

## Example Workflow

### Day 0: Hypothesis
Growth Agent sends DIRECTIVE:
```
Hypothesis: Creators with 10K-100K YouTube subs will adopt Guardrails Pro
at 15% conversion rate within 30 days
```

### Day 1: Monetization-Agent Responds
Monetization-agent posts STATUS:
```
✅ Monetization Brief Generated
  SKU: AICAN-GUARDRAILS-PRO
  Price: $99/month
  Target: Creators 10K-100K subscribers
  Expected Conversions: 15 customers (from 100 outreach)
  Expected MRR: $1,485 (15 × $99)

Email sequence drafted (5 emails):
  1. Problem identification
  2. Solution introduction
  3. Social proof
  4. Limited-time offer
  5. Final CTA
```

### Days 2-31: Email Campaign Runs
- Day 0: Send Email 1 (problem identification)
- Day 3: Send Email 2 (solution intro)
- Day 6: Send Email 3 (social proof)
- Day 10: Send Email 4 (limited-time offer)
- Day 14: Send Email 5 (final CTA)
- Days 15-31: Track conversions

### Day 31: Measurement & Selection
Monetization-agent reports:
```
Experiment Results:
  Outreach: 100 creators
  Signups: 12 (12% conversion vs 15% target)
  MRR Generated: $1,188 (12 × $99)
  CAC (Customer Acquisition Cost): $X
  LTV (estimated 12 months): $1,188

NNP Score: 0.68 (12/15 = 80% of target)
  → Recommendation: INTEGRATE
  → Next iteration: Tweak email subject lines, test $89/month pricing
```

---

## Bus v3 Protocol

Monetization experiments use standard Bus v3 messages.

### Receive: DIRECTIVE
From: growth-agent
To: monetization-agent
Kind: DIRECTIVE
Details: { customer_archetype, target_sku, experiment_duration_days, hypothesis }

### Send: ACK (Immediate)
From: monetization-agent
To: growth-agent
Kind: ACK
Details: { message: "Brief generation in progress", eta_minutes: 5 }

### Send: STATUS (After brief generated)
From: monetization-agent
To: growth-agent, orchestrator-agent, issue #216
Kind: STATUS
Details: { monetization_brief: {...}, email_sequence_drafted: true, next_action: "awaiting approval to send emails" }

### Send: STATUS (Daily during experiment)
From: monetization-agent
To: growth-agent, revenue-aggregator, issue #216
Kind: STATUS
Details: { emails_sent_today: 20, opens: 8, clicks: 2, signups: 0, daily_mrr: 0 }

### Send: STATUS (At experiment conclusion)
From: monetization-agent
To: growth-agent, orchestrator-agent, issue #216
Kind: STATUS
Details: { final_results: {...}, nnp_score: 0.68, recommendation: "INTEGRATE" }

---

## Monitoring & Metrics

### Primary Metrics (Tracked Daily)
- **Email Campaign:**
  - Emails sent (cumulative)
  - Open rate (%)
  - Click rate (%)
  - Daily signups (count)

- **Conversion Funnel:**
  - Outreach → Open → Click → Signup → Subscription
  - Conversion rate at each stage

- **Revenue:**
  - Daily MRR from this experiment
  - Cumulative MRR (this + previous experiments)

### Secondary Metrics (Calculated at Conclusion)
- **CAC (Customer Acquisition Cost)**
  - Formula: (Email service cost + agent cost) / new customers
  - Benchmark: < $100 CAC for Starter tier

- **LTV (Lifetime Value)**
  - Formula: (Monthly price × expected 12-month retention)
  - Starter example: $29 × 12 = $348 LTV

- **LTV:CAC Ratio**
  - Formula: LTV / CAC
  - Target: >= 3:1 (spend $1 to acquire, get $3 back)

- **NNP Score (Scientific Selection)**
  - Formula: (Signups / Target) × 100%
  - KEEP: >= 70%
  - INTEGRATE: 40-69%
  - OMIT: < 40%

---

## Deployment Status

### Phase 1: Config Foundation (COMPLETE)
- ✅ PRICING_TIERS.yaml created
- ✅ OFFERS.md created
- ✅ monetization-agent.yaml defined (structure + decision tree)

### Phase 2: Agent Implementation (IN PROGRESS)
- ⏳ Python implementation to read YAML + generate briefs
- ⏳ Bus v3 message handling
- ⏳ GitHub Issue posting capability

### Phase 3: Email Integration (PLANNED)
- 📋 Email service API integration (Sendgrid or custom)
- 📋 Email template generation
- 📋 Open/click/signup tracking

### Phase 4: DevApp Integration (PLANNED)
- 📋 Subscription creation in DevApp
- 📋 MRR calculation + dashboard
- 📋 Tier upgrade/downgrade handling

### Phase 5: Revenue Reporting (PLANNED)
- 📋 Daily MRR STATUS messages
- 📋 Revenue aggregator consolidation
- 📋 Creator Dashboard UI

### Phase 1.5: Offer Slots Framework (COMPLETE - NEW!)
- ✅ `config/offer_slots.json` created with 6 example slots
- ✅ `aican/monetization/offer_slots.py` implementation complete
- ✅ `docs/monetization/OFFER_SLOTS_PLAYBOOK.md` documentation
- ✅ `examples/offer_slot_integration_example.py` working examples
- ✅ Configuration validation tool
- ✅ A/B testing framework built-in

**What is Offer Slots Framework?**
A configuration-driven system for showing monetization offers at strategic user touchpoints (automation success, onboarding, usage limits, feature gates, etc.). Inspired by Stripe pricing tables, AWS quota prompts, and Salesforce feature gates.

**Key Features:**
- Event-driven triggers (automation_run_completed, user_first_login, etc.)
- Targeting rules (plan tier, usage thresholds, cooldown periods)
- A/B testing variants with weighted random assignment
- Analytics tracking (impressions, clicks, conversions, attribution)
- Non-intrusive (respects user preferences, max displays, cooldowns)

**Quick Start:**
```bash
# Validate configuration
python3 -m aican.monetization.offer_slots

# Run integration examples
PYTHONPATH=/home/user/AiCan_2.0:$PYTHONPATH python3 examples/offer_slot_integration_example.py

# Read full playbook
cat docs/monetization/OFFER_SLOTS_PLAYBOOK.md
```

**Example Slots Configured:**
1. `automation_run_success` - Show upgrade prompt after successful automation (2 A/B variants)
2. `automation_run_error` - Show upgrade prompt when hitting rate limits
3. `dashboard_onboarding` - Welcome modal for new users (3 A/B variants: trial, discount, demo)
4. `free_tier_limit_approaching` - Warning banner at 80% usage
5. `feature_gate_advanced_analytics` - Teaser for premium features
6. `annual_plan_upsell` - Savings prompt for monthly subscribers

---

## How to Modify Pricing

### Scenario: Change Starter from $29 to $39/month

1. **Edit `monetization/PRICING_TIERS.yaml`:**
   ```yaml
   agent_platform_starter:
     monthly_price_usd: 39  # Changed from 29
     annual_price_usd: 390  # Updated proportionally
   ```

2. **Commit the change:**
   ```bash
   git add monetization/PRICING_TIERS.yaml
   git commit -m "feat(monetization): Increase Starter tier from $29 to $39/month"
   ```

3. **Next experiment reads fresh pricing:**
   - Monetization-agent reads PRICING_TIERS.yaml on next directive
   - Uses new $39 price automatically
   - No code changes needed

---

## How to Add a New Tier

### Scenario: Add "Agency Partner" tier at $249/month

1. **Add to `monetization/PRICING_TIERS.yaml`:**
   ```yaml
   agency_partner:
     sku: "AICAN-AGENCY-PARTNER"
     name: "Agency Partner"
     monthly_price_usd: 249
     annual_price_usd: 2490
     description: "10 agents + white-label for agencies"
     features:
       - agents_count: 10
       - deployments_per_month: 200
       - api_calls_limit: 500000
       - support: "dedicated-slack"
     positioning:
       elevator_pitch: "White-label platform for agencies to offer to clients"
   ```

2. **Add positioning to `monetization/OFFERS.md`:**
   ```markdown
   ## TIER 2.5: Agency Partner ($249/month)
   ### Target Customer
   - Agencies with 5-20 clients
   ### Value Proposition
   "White-label..."
   ```

3. **Update decision tree in `DevAge/agents/monetization-agent.yaml`:**
   ```yaml
   if_customer_type: "creative_agency"
     then_recommend: "AICAN-AGENCY-PARTNER"
     price: 249
   ```

4. **Commit all files:**
   ```bash
   git add monetization/ DevAge/agents/monetization-agent.yaml
   git commit -m "feat(monetization): Add Agency Partner tier ($249/month)"
   ```

---

## Troubleshooting

### Q: Monetization-agent can't read PRICING_TIERS.yaml
**A:** Check file exists at `monetization/PRICING_TIERS.yaml` and is valid YAML (no syntax errors). Use `yamllint` to validate.

### Q: Email subject lines don't appear in draft
**A:** Check OFFERS.md has "Email Subject Lines" section under the target tier. Monetization-agent looks for this header.

### Q: Experiment shows 0 conversions
**A:** Check:
1. Email service integration is working (test with real email)
2. Customer archetype is correctly specified in DIRECTIVE
3. Pricing is competitive for that archetype (check market rates)
4. Email subject lines are compelling (run A/B test)

### Q: Previous pricing is still being used
**A:** Agent caches may need refresh. Restart monetization-agent process or clear cache explicitly.

---

## References

- **Monetization Playbook:** `docs/MONETIZATION_PLAYBOOK.md` (14-day execution roadmap)
- **Monetization Analysis:** `docs/monetization/MAP_v1.md` (financial models + projections)
- **Monetization Agent:** `DevAge/agents/monetization-agent.yaml` (agent definition)
- **Bus v3 Protocol:** `docs/BUS_SCHEMA_V3_GUIDE.md` (messaging standard)
- **AGENTS_SOP.md:** `docs/AGENTS_SOP.md` (scientific method + guardrails)

---

## Version History

| Date | Version | Changes |
|------|---------|---------|
| 2025-11-15 | 1.0 | Initial release: PRICING_TIERS.yaml, OFFERS.md, monetization-agent.yaml |
| TBD | 1.1 | Agent implementation in Python |
| TBD | 2.0 | Email service integration |
| TBD | 3.0 | DevApp billing integration + revenue dashboard |
