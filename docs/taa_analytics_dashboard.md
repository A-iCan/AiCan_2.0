# TAA Agent Analytics Dashboard Specification

**Version:** 1.0.0
**Author:** CC (Claude Code) - Tier 2 Agent
**Date:** 2025-11-16
**Status:** Production Ready

## Overview

The TAA Analytics Dashboard provides real-time visibility into monetization performance, conversion metrics, and A/B test results for the TAA (Test-Analyze-Adapt) Agent system.

## Dashboard Sections

### 1. Key Performance Indicators (KPIs)

**Primary Metrics (Top Row)**

| Metric | Description | Target | Calculation |
|--------|-------------|--------|-------------|
| **Conversion Rate** | % of leads → opportunities | ≥ 10% | `(opportunities / leads) * 100` |
| **Total ARR** | Annual Recurring Revenue pipeline | $50K+ | `SUM(estimated_value_usd)` |
| **Active Opportunities** | Open pipeline count | - | `COUNT WHERE stage NOT IN (closed_*)` |
| **Win Rate** | % opportunities → closed_won | ≥ 25% | `(closed_won / total_opps) * 100` |

**Implementation:**
```sql
SELECT
    ROUND(COUNT(DISTINCT o.id)::NUMERIC / NULLIF(COUNT(DISTINCT l.id), 0) * 100, 2) as conversion_rate,
    SUM(o.estimated_value_usd) as total_arr,
    COUNT(*) FILTER (WHERE o.stage NOT IN ('closed_won', 'closed_lost')) as active_opportunities,
    ROUND(
        COUNT(*) FILTER (WHERE o.stage = 'closed_won')::NUMERIC /
        NULLIF(COUNT(DISTINCT o.id), 0) * 100,
        2
    ) as win_rate
FROM leads l
LEFT JOIN opportunities o ON l.id = o.lead_id;
```

---

### 2. Conversion Funnel Visualization

**Funnel Stages:**
1. **Leads** → Total leads captured
2. **Offers Shown** → Impressions tracked
3. **Clicks** → User engaged with offer
4. **Opportunities** → Converted to pipeline
5. **Closed Won** → Revenue realized

**Metrics to Display:**
- Count at each stage
- Drop-off percentage between stages
- Average time in each stage

**Chart Type:** Funnel chart with percentages

**Data Source:**
```sql
SELECT
    'Leads' as stage, COUNT(DISTINCT l.id) as count, 1 as stage_order
FROM leads l
UNION ALL
SELECT
    'Offers Shown', COUNT(*), 2
FROM offer_impressions WHERE event_type = 'impression'
UNION ALL
SELECT
    'Clicks', COUNT(*), 3
FROM offer_impressions WHERE event_type = 'click'
UNION ALL
SELECT
    'Opportunities', COUNT(DISTINCT id), 4
FROM opportunities
UNION ALL
SELECT
    'Closed Won', COUNT(DISTINCT id), 5
FROM opportunities WHERE stage = 'closed_won'
ORDER BY stage_order;
```

---

### 3. A/B Test Performance

**Purpose:** Compare variant performance to determine winning offers

**Metrics by Variant:**

| Slot ID | Variant | Impressions | CTR | CVR | Revenue | Winner |
|---------|---------|-------------|-----|-----|---------|--------|
| automation_run_success | control | 1,234 | 12.3% | 8.5% | $10,428 | ✅ |
| automation_run_success | variant_a | 1,189 | 15.2% | 10.1% | $12,006 | ⭐ |

**Statistical Significance:**
- Display p-value for each comparison
- Require n ≥ 100 impressions per variant before declaring winner
- Use Chi-square test for conversion rate comparison

**Data Source:** Use `v_offer_performance` view
```sql
SELECT
    slot_id,
    variant_id,
    impressions,
    click_through_rate as ctr,
    conversion_rate as cvr,
    (SELECT SUM(revenue_usd)
     FROM conversion_events ce
     JOIN opportunities o ON ce.opportunity_id = o.id
     JOIN offer_impressions oi ON o.id = oi.opportunity_id
     WHERE oi.variant_id = v_offer_performance.variant_id
    ) as revenue
FROM v_offer_performance
ORDER BY slot_id, impressions DESC;
```

---

### 4. Revenue by Product

**Bar Chart:** Revenue by product SKU

| Product SKU | Opportunities | Conversions | Est. ARR | Actual Revenue | CVR |
|-------------|---------------|-------------|----------|----------------|-----|
| aican-pro-monthly | 87 | 23 | $103,356 | $27,354 | 26.4% |
| aican-enterprise-monthly | 12 | 5 | $71,856 | $29,940 | 41.7% |

**Data Source:** Use `v_revenue_by_product` view

---

### 5. Time Series Trends

**Daily Metrics Chart (Last 30 Days)**

**Metrics to Plot:**
- Impressions (line)
- Clicks (line)
- Conversions (bar)
- CTR (line, secondary axis)
- CVR (line, secondary axis)

**Chart Type:** Combination chart (line + bar)

**Data Source:**
```sql
SELECT
    date,
    impressions,
    clicks,
    conversions,
    ctr,
    cvr
FROM v_daily_metrics
WHERE date >= CURRENT_DATE - INTERVAL '30 days'
ORDER BY date ASC;
```

---

### 6. Lead Source Performance

**Purpose:** Identify highest-converting acquisition channels

| Source | Leads | Opportunities | CVR | Avg ARR | Total ARR |
|--------|-------|---------------|-----|---------|-----------|
| website_trial | 1,234 | 412 | 33.4% | $1,188 | $489,456 |
| gumroad_sale | 892 | 287 | 32.2% | $1,188 | $340,956 |
| email_inbound | 567 | 98 | 17.3% | $1,188 | $116,424 |

**Data Source:**
```sql
SELECT
    l.source,
    COUNT(DISTINCT l.id) as leads,
    COUNT(DISTINCT o.id) as opportunities,
    ROUND(
        COUNT(DISTINCT o.id)::NUMERIC / NULLIF(COUNT(DISTINCT l.id), 0) * 100,
        2
    ) as cvr,
    ROUND(AVG(o.estimated_value_usd), 2) as avg_arr,
    SUM(o.estimated_value_usd) as total_arr
FROM leads l
LEFT JOIN opportunities o ON l.id = o.lead_id
GROUP BY l.source
ORDER BY total_arr DESC NULLS LAST;
```

---

### 7. Pipeline Health

**Opportunity Stage Distribution**

| Stage | Count | % of Pipeline | Avg Age (Days) | Est. ARR |
|-------|-------|---------------|----------------|----------|
| new | 45 | 18% | 3 | $53,460 |
| qualified | 112 | 45% | 7 | $133,056 |
| proposal | 58 | 23% | 14 | $68,904 |
| negotiation | 23 | 9% | 21 | $27,324 |
| closed_won | 12 | 5% | 32 | $14,256 |

**Data Source:**
```sql
SELECT
    stage,
    COUNT(*) as count,
    ROUND(COUNT(*)::NUMERIC / SUM(COUNT(*)) OVER () * 100, 0) as pct_of_pipeline,
    ROUND(AVG(EXTRACT(DAY FROM NOW() - created_at)), 0) as avg_age_days,
    SUM(estimated_value_usd) as est_arr
FROM opportunities
WHERE stage NOT IN ('closed_lost')
GROUP BY stage
ORDER BY
    CASE stage
        WHEN 'new' THEN 1
        WHEN 'qualified' THEN 2
        WHEN 'proposal' THEN 3
        WHEN 'negotiation' THEN 4
        WHEN 'closed_won' THEN 5
        ELSE 6
    END;
```

---

## Dashboard Filters

**Global Filters (Apply to All Sections):**
- Date Range (default: Last 30 days)
- Lead Source
- Product SKU
- Offer Slot ID

**Implementation:** Add WHERE clauses to all queries based on filter selection

---

## Technology Stack Recommendations

### Option 1: Metabase (Open Source)
- **Pros:** Free, easy setup, supports PostgreSQL natively
- **Cons:** Limited customization
- **Setup Time:** ~2 hours

### Option 2: Grafana + PostgreSQL Plugin
- **Pros:** Free, highly customizable, beautiful visualizations
- **Cons:** Requires more configuration
- **Setup Time:** ~4 hours

### Option 3: Custom React Dashboard
- **Pros:** Full control, branded experience
- **Cons:** Development time
- **Setup Time:** ~2 weeks
- **Stack:** React + Recharts + PostgreSQL API

---

## Refresh Strategy

**Real-Time Metrics (refresh every 5 seconds):**
- Active Opportunities
- Total ARR

**Near Real-Time (refresh every 1 minute):**
- Conversion Rate
- Daily Metrics

**Batch Updates (refresh every 15 minutes):**
- A/B Test Performance
- Revenue by Product
- Lead Source Performance

**Implementation:** Use PostgreSQL materialized views with refresh cron jobs

```sql
-- Create materialized view for heavy queries
CREATE MATERIALIZED VIEW mv_offer_performance AS
SELECT * FROM v_offer_performance;

-- Refresh every 15 minutes (in cron)
-- */15 * * * * psql -d aican -c "REFRESH MATERIALIZED VIEW CONCURRENTLY mv_offer_performance;"
```

---

## Alerts and Notifications

**Critical Alerts (Slack/Email):**
1. Conversion rate drops below 10% for 24 hours
2. Win rate drops below 20% for 7 days
3. No new opportunities created in 48 hours

**Implementation:**
```sql
-- Query to detect conversion rate alert
SELECT
    CASE
        WHEN cvr < 10 THEN 'ALERT: Conversion rate below threshold'
        ELSE 'OK'
    END as alert_status,
    cvr
FROM (
    SELECT
        ROUND(
            COUNT(*) FILTER (WHERE event_type = 'conversion')::NUMERIC /
            NULLIF(COUNT(*) FILTER (WHERE event_type = 'impression'), 0) * 100,
            2
        ) as cvr
    FROM offer_impressions
    WHERE created_at >= NOW() - INTERVAL '24 hours'
) metrics
WHERE cvr < 10;
```

---

## Access Control

**Roles:**
- **Admin:** Full access to all dashboards and raw data
- **Sales:** View-only access to pipeline and revenue metrics
- **Marketing:** View-only access to conversion funnel and lead sources
- **Product:** View-only access to A/B test results

**Implementation:** Database-level row-level security (RLS) if using custom dashboard

---

## Deployment Checklist

- [ ] Create PostgreSQL views from schema
- [ ] Set up dashboard tool (Metabase/Grafana)
- [ ] Configure data source connection
- [ ] Build dashboard sections
- [ ] Set up refresh strategy
- [ ] Configure alerts
- [ ] Test with production data
- [ ] Set up access control
- [ ] Document for team
- [ ] Launch to stakeholders

---

## Success Metrics

**Dashboard Adoption:**
- ≥ 80% of team views dashboard weekly
- ≥ 50% of decisions reference dashboard data

**Business Impact:**
- Conversion rate optimization: +5% improvement in 90 days
- A/B test velocity: ≥ 2 tests per month
- Pipeline visibility: 100% of opportunities tracked

