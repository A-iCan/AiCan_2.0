# W12 – MONETIZATION METRICS SCHEMA v0
**Worker:** CCM-α01
**Created:** 2025-11-15
**Status:** Industry-Standard Metrics Framework
**Purpose:** Define comprehensive metrics schema for AiCan 2.0 monetization tracking

---

## Purpose

Establish a **single source of truth** metrics schema for tracking monetization performance across all AiCan 2.0 revenue streams. Based on industry best practices from:
- **SaaS leaders**: LTV:CAC 3:1+, NRR 120%+, <1% monthly churn
- **API platforms**: 67% use consumption-based, real-time metering
- **Top-quartile benchmarks**: Rule of 40 (revenue growth % + profit margin % ≥ 40%)

---

## Industry Benchmarks (2025 Data)

### SaaS Metrics Benchmarks

| Metric | Startup (0-$1M ARR) | Growth ($1M-$10M ARR) | Scale ($10M+ ARR) | Top Quartile |
|--------|---------------------|----------------------|-------------------|--------------|
| **MRR Growth (MoM)** | 8-20% | 5-15% | 3-8% | 15-25% |
| **Net Revenue Retention** | 90-100% | 100-110% | 110-120% | **120%+** |
| **Monthly Churn** | 3-6% | 2-3% | <2% | **<1%** |
| **LTV:CAC Ratio** | 2:1 | 3:1 | 5:1+ | **5:1+** |
| **CAC Payback (months)** | 12-18 | 6-12 | 3-6 | **<3** |
| **Rule of 40** | 20-30% | 30-40% | 40-50% | **50%+** |
| **Gross Margin** | 50-60% | 60-70% | 70-80% | **80%+** |

### API Marketplace Benchmarks

| Metric | Benchmark | Top Quartile | Notes |
|--------|-----------|--------------|-------|
| **API Call Volume Growth** | 20-30% MoM | 40%+ MoM | Early-stage API platforms |
| **Active API Keys** | 100-500 | 1,000+ | Developers using API |
| **API Requests per Key (avg)** | 10K-50K/month | 100K+/month | Power user indicator |
| **API Error Rate** | <5% | **<1%** | Reliability metric |
| **API P95 Latency** | <500ms | **<200ms** | Performance metric |
| **Consumption Pricing Adoption** | 67% of SaaS (2025) | 80%+ | Usage-based vs seat-based |

### Valuation Multiples

| NRR | ARR Multiple (Public SaaS) | Notes |
|-----|----------------------------|-------|
| **<100%** | 5-8x ARR | Baseline |
| **100-110%** | 8-12x ARR | Good retention |
| **110-120%** | 12-16x ARR | Strong upsell |
| **120%+** | 16-25x ARR | **Best-in-class (25% premium)** |

---

## Core Monetization Metrics

### 1. Revenue Metrics

#### 1.1 Monthly Recurring Revenue (MRR)
- **Definition:** Predictable monthly revenue from subscriptions
- **Formula:**
  ```
  MRR = Σ (Active Subscriptions × Monthly Price)
  ```
- **Breakdown:**
  - **New MRR:** From new customers this month
  - **Expansion MRR:** From upgrades (Starter → Pro, Pro → Enterprise)
  - **Contraction MRR:** From downgrades (Pro → Starter)
  - **Churned MRR:** From cancellations
  - **Net New MRR:** New + Expansion - Contraction - Churned
- **Target:** 8-20% MoM growth (early-stage), 5-15% (established)
- **Data Source:** Stripe subscriptions, billing database
- **How We Observe:**
  - Stripe Dashboard: Filter subscriptions by status (active, past_due, canceled)
  - SQL Query:
    ```sql
    SELECT
      DATE_TRUNC('month', created_at) AS month,
      SUM(amount / 100) AS mrr
    FROM stripe_subscriptions
    WHERE status = 'active'
    GROUP BY month
    ORDER BY month DESC;
    ```

---

#### 1.2 Annual Recurring Revenue (ARR)
- **Definition:** Annual projection of MRR
- **Formula:**
  ```
  ARR = MRR × 12
  ```
- **Target:** $1M+ (Series A milestone), $10M+ (Series B)
- **Data Source:** MRR × 12
- **How We Observe:**
  - Dashboard KPI card: "ARR: $X.XM"
  - Calculated automatically from MRR

---

#### 1.3 Total Revenue (All Sources)
- **Definition:** MRR + one-time revenue + usage-based revenue
- **Breakdown:**
  - **Subscription Revenue:** MRR × 12 (e.g., AiCan Read Creator tier)
  - **Usage-Based Revenue:** API calls, agent executions (e.g., $0.01/call)
  - **One-Time Revenue:** Chrome extension purchases, setup fees
  - **Marketplace Revenue:** 20% commission from agent marketplace
- **Formula:**
  ```
  Total Revenue = Subscription + Usage-Based + One-Time + Marketplace
  ```
- **Target:** 70% subscription (predictable), 20% usage, 10% one-time
- **Data Source:** Stripe invoices, API metering, marketplace transactions
- **How We Observe:**
  - Revenue dashboard with breakdown by source
  - Monthly revenue report (automated)

---

### 2. Customer Acquisition Metrics

#### 2.1 Customer Acquisition Cost (CAC)
- **Definition:** Total cost to acquire one paying customer
- **Formula:**
  ```
  CAC = (Sales + Marketing Spend) / New Customers Acquired
  ```
- **Breakdown by Channel:**
  - **Organic (SEO):** $10-30/customer (blog, docs, organic search)
  - **Paid Ads:** $50-150/customer (Google Ads, Facebook Ads)
  - **Product Hunt:** $20-50/customer (launch campaigns)
  - **Referrals:** $5-15/customer (existing customer referrals)
  - **Partnership:** $100-500/customer (B2B partnerships, resellers)
- **Target:** <$100/customer (Starter tier), <$500/customer (Enterprise)
- **Data Source:** Marketing spend (ads, tools) ÷ new signups
- **How We Observe:**
  - Google Analytics: UTM tracking for acquisition channel
  - Stripe: Tag customers with `acquisition_channel` metadata
  - Monthly CAC report by channel

---

#### 2.2 CAC Payback Period
- **Definition:** Months to recover CAC from customer revenue
- **Formula:**
  ```
  CAC Payback (months) = CAC / (ARPU × Gross Margin)
  ```
  Example: CAC $100, ARPU $25/mo, Gross Margin 70%
  ```
  Payback = 100 / (25 × 0.70) = 5.7 months
  ```
- **Target:** <6 months (good), <3 months (excellent)
- **Data Source:** CAC, ARPU, cost of goods sold
- **How We Observe:**
  - Dashboard KPI: "CAC Payback: X months"
  - Alert if payback > 12 months (unsustainable)

---

#### 2.3 Lead Conversion Metrics
- **Definition:** Conversion rate at each funnel stage
- **Funnel:**
  ```
  Website Visitor → Signup (Free) → Activation (1st Story) → Trial → Paying Customer
  ```
- **Benchmarks:**
  - **Visitor → Signup:** 5-10% (landing page conversion)
  - **Signup → Activation:** 40-60% (onboarding effectiveness)
  - **Activation → Trial:** 30-50% (product value)
  - **Trial → Paying:** 15-25% (free-to-paid conversion)
- **Target (Overall):** 0.5-1% of visitors become paying customers
- **Data Source:** Analytics (Google Analytics, PostHog), Stripe
- **How We Observe:**
  - Funnel visualization in analytics dashboard
  - Weekly cohort report (% of new signups → paying in 30 days)

---

### 3. Customer Lifetime Value (LTV)

#### 3.1 LTV Formula
- **Definition:** Total revenue from a customer over their lifetime
- **Formula:**
  ```
  LTV = (ARPU × Gross Margin) / Monthly Churn Rate
  ```
  Example: ARPU $25/mo, Gross Margin 70%, Churn 5%/month
  ```
  LTV = (25 × 0.70) / 0.05 = $350
  ```
- **Target:** LTV:CAC ratio ≥ 3:1 (good), ≥ 5:1 (excellent)
- **Data Source:** ARPU, churn rate, gross margin
- **How We Observe:**
  - Dashboard KPI: "LTV: $X" and "LTV:CAC: Y:1"
  - Alert if LTV:CAC < 2:1 (unsustainable)

---

#### 3.2 Average Revenue Per User (ARPU)
- **Definition:** Average monthly revenue per paying customer
- **Formula:**
  ```
  ARPU = MRR / Total Paying Customers
  ```
- **Breakdown by Tier:**
  - **Free:** $0 (conversion funnel)
  - **Starter:** $29/month (target ARPU)
  - **Creator/Pro:** $50-100/month (blended avg from $19-99 tiers)
  - **Enterprise:** $500+/month (white-label, unlimited)
- **Target:** Increase ARPU 10-15% YoY via upsells
- **Data Source:** Stripe subscriptions
- **How We Observe:**
  - SQL query: `SELECT SUM(mrr) / COUNT(DISTINCT customer_id) AS arpu FROM subscriptions WHERE status = 'active'`
  - Dashboard: "ARPU by Tier" bar chart

---

### 4. Retention & Churn Metrics

#### 4.1 Monthly Churn Rate
- **Definition:** % of customers who cancel each month
- **Formula:**
  ```
  Monthly Churn Rate = Customers Lost This Month / Customers at Start of Month
  ```
  Example: 100 customers at start, 5 cancel
  ```
  Churn Rate = 5 / 100 = 5%
  ```
- **Breakdown:**
  - **Voluntary Churn:** Customer actively cancels (poor product fit, switched to competitor)
  - **Involuntary Churn:** Payment failed (expired card, insufficient funds)
- **Target:** <5% (startup), <2% (growth), <1% (scale)
- **Data Source:** Stripe subscription cancellations
- **How We Observe:**
  - Stripe webhook: `customer.subscription.deleted`
  - Churn survey (exit survey on cancel page)
  - Dashboard: Monthly churn % trend line

---

#### 4.2 Net Revenue Retention (NRR)
- **Definition:** Revenue retention after accounting for upsells, downgrades, churn
- **Formula:**
  ```
  NRR = (MRR at Start + Expansion - Contraction - Churned) / MRR at Start × 100%
  ```
  Example: $10K MRR start, +$3K expansion, -$500 contraction, -$1K churned
  ```
  NRR = (10K + 3K - 0.5K - 1K) / 10K = 115%
  ```
- **Target:** 100% (retain revenue), 120%+ (best-in-class, 25% valuation premium)
- **Data Source:** Stripe subscriptions (upgrades, downgrades, cancellations)
- **How We Observe:**
  - Monthly NRR calculation (automated script)
  - Dashboard: "NRR: X%" with trend line

---

#### 4.3 Customer Retention (Logo Retention)
- **Definition:** % of customers still active after N months
- **Formula:**
  ```
  Customer Retention (Month N) = Customers Active at Month N / Customers Started at Month 0
  ```
  Example: 100 customers in Jan, 90 still active in Mar (2 months)
  ```
  2-Month Retention = 90 / 100 = 90%
  ```
- **Cohort Analysis:**
  - **Month 1 retention:** 70-80% (onboarding quality)
  - **Month 3 retention:** 60-70% (product stickiness)
  - **Month 12 retention:** 50-60% (long-term value)
- **Target:** >60% 12-month retention
- **Data Source:** Stripe customer cohorts
- **How We Observe:**
  - Cohort retention table (e.g., ChartMogul, Baremetrics)
  - Dashboard: Cohort heatmap (% retained by month)

---

### 5. API & Usage Metrics

#### 5.1 API Call Volume
- **Definition:** Total API requests across all customers
- **Breakdown:**
  - **Total API Calls:** All requests (authenticated + unauthenticated)
  - **Authenticated API Calls:** Requests with valid API key (billable)
  - **Top Endpoints:** Most-used API routes (e.g., `/api/workflows`, `/api/agents/execute`)
- **Growth Target:** 20-30% MoM (early-stage), 40%+ (hypergrowth)
- **Data Source:** API Gateway logs (Cloud Run, AWS API Gateway)
- **How We Observe:**
  - Prometheus metrics: `api_requests_total` counter
  - Grafana dashboard: API call volume by endpoint
  - Daily/weekly API usage report

---

#### 5.2 Active API Keys
- **Definition:** Number of API keys used in the last 30 days
- **Formula:**
  ```
  Active API Keys = COUNT(DISTINCT api_key) WHERE last_used >= NOW() - INTERVAL '30 days'
  ```
- **Target:** 100-500 (early-stage), 1,000+ (growth)
- **Data Source:** API key usage table (database)
- **How We Observe:**
  - SQL query: `SELECT COUNT(DISTINCT api_key) FROM api_usage WHERE timestamp > NOW() - INTERVAL '30 days'`
  - Dashboard: "Active API Keys: X"

---

#### 5.3 API Requests per Key (Average)
- **Definition:** Average monthly API calls per active API key
- **Formula:**
  ```
  Requests per Key = Total API Calls / Active API Keys
  ```
- **Power User Indicator:**
  - **Low usage:** <10K/month (testing, hobby projects)
  - **Medium usage:** 10K-100K/month (production use)
  - **Power user:** 100K+/month (enterprise integration)
- **Target:** Increase avg usage 15-25% YoY via better integrations
- **Data Source:** API usage logs
- **How We Observe:**
  - Dashboard: "Avg API Calls per Key: X/month"
  - Alert: Notify team when key exceeds 1M/month (potential enterprise upsell)

---

#### 5.4 API Error Rate
- **Definition:** % of API requests that return 4xx/5xx errors
- **Formula:**
  ```
  API Error Rate = (4xx Errors + 5xx Errors) / Total Requests × 100%
  ```
- **Target:** <5% (acceptable), <1% (excellent)
- **Breakdown:**
  - **4xx Errors:** Client errors (auth failure, bad request)
  - **5xx Errors:** Server errors (service down, timeout)
- **Data Source:** API Gateway logs, error tracking (Sentry)
- **How We Observe:**
  - Grafana dashboard: Error rate by status code
  - Alert: Slack notification if error rate > 10%

---

#### 5.5 API P95 Latency
- **Definition:** 95th percentile response time (95% of requests faster than this)
- **Formula:**
  ```
  P95 Latency = 95th percentile of all request durations
  ```
- **Target:** <500ms (acceptable), <200ms (excellent)
- **Data Source:** API Gateway metrics, application performance monitoring (APM)
- **How We Observe:**
  - Grafana dashboard: P50, P95, P99 latency line chart
  - Alert: PagerDuty if P95 > 1s (SLA violation)

---

### 6. Product Engagement Metrics

#### 6.1 Monthly Active Users (MAU)
- **Definition:** Unique users who logged in and used product in last 30 days
- **Formula:**
  ```
  MAU = COUNT(DISTINCT user_id) WHERE last_active >= NOW() - INTERVAL '30 days'
  ```
- **Target:** 80% of total users (high engagement)
- **Data Source:** User activity logs (database)
- **How We Observe:**
  - Analytics: Google Analytics, PostHog, Mixpanel
  - Dashboard: "MAU: X users (Y% of total)"

---

#### 6.2 Weekly Active Users (WAU)
- **Definition:** Unique users active in last 7 days
- **Formula:**
  ```
  WAU = COUNT(DISTINCT user_id) WHERE last_active >= NOW() - INTERVAL '7 days'
  ```
- **Target:** 50-60% of MAU (sticky product)
- **Data Source:** User activity logs
- **How We Observe:**
  - Dashboard: "WAU: X users (Y% of MAU)"
  - Trend line: WAU/MAU ratio over time

---

#### 6.3 Feature Adoption Rate
- **Definition:** % of users who used a specific feature in last 30 days
- **Examples:**
  - **Story Generation:** % of AiCan Read users who created ≥1 story
  - **API Access:** % of Pro users who generated ≥1 API key
  - **Team Collaboration:** % of Team tier users who invited ≥1 teammate
- **Target:** >50% adoption for core features within 30 days
- **Data Source:** Feature usage events (analytics)
- **How We Observe:**
  - Analytics funnel: Users → Feature usage
  - Dashboard: "Feature Adoption: Story Generation 75%, API 45%, Teams 60%"

---

### 7. Cost & Margin Metrics

#### 7.1 Cost of Goods Sold (COGS)
- **Definition:** Direct costs to deliver the product (infrastructure, APIs, support)
- **Breakdown:**
  - **Infrastructure:** Cloud Run, Cloud SQL, Cloud Storage ($X/month)
  - **Third-Party APIs:** Google Gemini API ($Y per 1M tokens), Stripe fees (2.9% + $0.30)
  - **Support:** Customer support tools (Intercom, Zendesk)
- **Formula:**
  ```
  COGS = Infrastructure + API Costs + Support + Hosting
  ```
- **Target:** <30% of revenue (70% gross margin)
- **Data Source:** GCP billing, Stripe invoices, API usage logs
- **How We Observe:**
  - Monthly COGS report (automated from billing APIs)
  - Dashboard: "COGS: $X (Y% of revenue)"

---

#### 7.2 Gross Margin
- **Definition:** % of revenue remaining after COGS
- **Formula:**
  ```
  Gross Margin = (Revenue - COGS) / Revenue × 100%
  ```
  Example: $100K revenue, $30K COGS
  ```
  Gross Margin = (100K - 30K) / 100K = 70%
  ```
- **Target:** 60-70% (early-stage), 70-80% (growth), 80%+ (scale)
- **Data Source:** Revenue, COGS
- **How We Observe:**
  - Dashboard: "Gross Margin: X%"
  - Alert if margin < 50% (investigate COGS spike)

---

#### 7.3 Unit Economics
- **Definition:** Profit per customer
- **Formula:**
  ```
  Unit Economics = (LTV × Gross Margin) - CAC
  ```
  Example: LTV $350, Gross Margin 70%, CAC $100
  ```
  Unit Economics = ($350 × 0.70) - $100 = $145 profit per customer
  ```
- **Target:** Positive unit economics (profit > $0)
- **Data Source:** LTV, CAC, gross margin
- **How We Observe:**
  - Dashboard: "Unit Economics: $X profit per customer"
  - Cohort analysis: Unit economics by acquisition channel

---

### 8. Growth Metrics

#### 8.1 Rule of 40
- **Definition:** Sum of revenue growth rate + profit margin
- **Formula:**
  ```
  Rule of 40 = Revenue Growth % + Profit Margin %
  ```
  Example: 30% revenue growth, 15% profit margin
  ```
  Rule of 40 = 30% + 15% = 45% ✅ (>40% is healthy)
  ```
- **Target:** ≥40% (investor benchmark for healthy SaaS)
- **Data Source:** Revenue growth (MRR YoY), profit margin (revenue - expenses)
- **How We Observe:**
  - Monthly Rule of 40 calculation
  - Dashboard: "Rule of 40: X% (Target: ≥40%)"

---

#### 8.2 Month-Over-Month (MoM) Growth
- **Definition:** % increase in key metric from last month
- **Metrics to Track:**
  - **MRR Growth:** % increase in MRR
  - **Customer Growth:** % increase in paying customers
  - **API Call Growth:** % increase in API volume
- **Formula:**
  ```
  MoM Growth = (This Month - Last Month) / Last Month × 100%
  ```
  Example: $10K MRR last month, $12K this month
  ```
  MoM Growth = (12K - 10K) / 10K = 20%
  ```
- **Target:** 8-20% MRR growth (early-stage)
- **Data Source:** MRR, customer count, API logs
- **How We Observe:**
  - Dashboard: "MRR Growth: +X% MoM"
  - Trend chart: MRR growth over last 12 months

---

## Minimal Implementation (v0)

### Start with: 1 Source of Truth Doc

**Option A: Google Sheets**
- **Setup:** Create spreadsheet with tabs for each metric category
- **Pros:** Easy to start, no code required
- **Cons:** Manual data entry, no automation
- **Use When:** <$10K MRR, <100 customers

**Option B: Notion Database**
- **Setup:** Create Notion database with metrics schema
- **Pros:** Flexible, good for team collaboration
- **Cons:** Limited analytics, manual updates
- **Use When:** $10K-50K MRR, 100-500 customers

**Option C: Stripe Sigma + Custom Dashboard** (Recommended)
- **Setup:** Use Stripe Sigma (SQL queries) + custom Next.js dashboard
- **Pros:** Automated billing data, real-time updates
- **Cons:** Requires development
- **Use When:** $50K+ MRR, 500+ customers

---

### 5-10 Fields Per Lead/Pilot

Minimum data to track per customer:

1. **Customer ID** (Stripe customer ID)
2. **Acquisition Channel** (organic, paid, referral, partnership)
3. **Signup Date** (timestamp)
4. **First Payment Date** (activation timestamp)
5. **Current Tier** (Free, Starter, Creator, Pro, Enterprise)
6. **MRR** (monthly recurring revenue from this customer)
7. **Usage This Month** (API calls, stories generated, etc.)
8. **Status** (active, past_due, canceled, churned)
9. **Cancellation Reason** (if churned: exit survey result)
10. **LTV** (calculated: ARPU × tenure)

---

### Plan Upgrade: How We'd Evolve to DB / CRM / Dashboards

**Phase 1 (v0): Manual Spreadsheet** (0-$10K MRR)
- Google Sheets with manual Stripe export
- Weekly manual updates
- Basic formulas for MRR, churn, LTV

**Phase 2 (v1): Automated Dashboard** ($10K-50K MRR)
- Next.js dashboard connected to Stripe API
- Real-time MRR, churn, customer count
- Grafana for API metrics (Prometheus integration)

**Phase 3 (v2): Full Analytics Stack** ($50K-250K MRR)
- ChartMogul or Baremetrics (SaaS analytics platform)
- Segment (customer data platform) → Mixpanel/Amplitude (product analytics)
- Stripe Sigma for custom SQL queries
- Automated weekly reports (email + Slack)

**Phase 4 (v3): Enterprise CRM** ($250K+ MRR)
- Salesforce or HubSpot (CRM for enterprise sales)
- Looker or Tableau (data warehouse + BI)
- Automated forecasting + predictive churn models
- Customer success team dashboard (CSM tools)

---

## Monitoring & Alerting

### Critical Alerts (PagerDuty/Slack)

1. **Revenue Alert:**
   - MRR drops >10% MoM → Investigate churn spike
2. **Churn Alert:**
   - Monthly churn >5% → Exit survey analysis, product fixes
3. **API Alert:**
   - Error rate >10% → Engineering escalation
   - P95 latency >1s → Performance investigation
4. **Cost Alert:**
   - Gross margin <50% → COGS optimization (Gemini API costs)
5. **Growth Alert:**
   - MoM growth <5% for 2 months → Marketing/product review

---

## Implementation Roadmap

### Week 1-2: Foundation
```bash
- [ ] Create Stripe subscription schema (tiers, prices)
- [ ] Add customer metadata fields (acquisition_channel, utm_source)
- [ ] Set up basic Google Sheets tracker (MRR, churn, customer count)
```

### Week 3-4: Automation
```bash
- [ ] Build Next.js metrics dashboard (Stripe API integration)
- [ ] Add Prometheus + Grafana (API metrics)
- [ ] Create weekly metrics email (automated report)
```

### Month 2: Advanced Analytics
```bash
- [ ] Implement cohort retention analysis
- [ ] Add LTV:CAC calculator
- [ ] Build API usage dashboard (per-customer usage)
- [ ] Set up alerts (Slack notifications for critical metrics)
```

### Month 3: Forecasting
```bash
- [ ] Integrate ChartMogul or Baremetrics
- [ ] Build revenue forecast model (12-month projection)
- [ ] Add churn prediction ML model
- [ ] Create investor-ready metrics deck (monthly update)
```

---

## Success Criteria (30 Days)

**Must-Hit Metrics (Launch):**
- ✅ Track MRR, customer count, churn rate (automated)
- ✅ Dashboard shows real-time revenue metrics
- ✅ API usage tracking implemented (billable requests counted)
- ✅ Weekly metrics report sent to team (automated email)

**90-Day Goals:**
- ✅ $10K+ MRR
- ✅ <5% monthly churn
- ✅ LTV:CAC ratio ≥3:1
- ✅ 80% MAU (active users)
- ✅ Cohort retention >60% at 3 months

**180-Day Goals:**
- ✅ $50K+ MRR
- ✅ <2% monthly churn
- ✅ NRR ≥110% (expansion > churn)
- ✅ Rule of 40 ≥40%
- ✅ Investor-ready metrics deck (monthly updates)

---

**Worker:** CCM-α01
**Status:** W12 Complete
**Next Work Unit:** W11 (Issue Backlog – Top 30 Actionable Tasks)
**Implementation Priority:** Start with Stripe Sigma + Google Sheets (Week 1), upgrade to custom dashboard (Month 2)

---

## References

- **SaaS Benchmarks (2025):** LTV:CAC 3:1+, NRR 120%+, <1% churn, Rule of 40 ≥40%
- **API Metrics (2025):** 67% use consumption-based, real-time metering, customer usage visibility
- **Valuation Data:** NRR 120%+ trades at 25% premium (16-25x ARR vs 12-16x)
- **Sources:** ChartMogul, Baremetrics, OpenView SaaS Benchmarks, Maxio Pricing Trends 2025
