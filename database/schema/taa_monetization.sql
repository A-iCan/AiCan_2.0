-- TAA Agent Monetization Database Schema
-- Production deployment for lead/opportunity tracking and analytics
-- Author: CC (Claude Code) - Tier 2 Agent
-- Date: 2025-11-16
-- Version: 1.0.0

-- ============================================================================
-- LEAD TRACKING
-- ============================================================================

CREATE TABLE IF NOT EXISTS leads (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) NOT NULL UNIQUE,
    name VARCHAR(255),
    source VARCHAR(100),  -- e.g., 'website_trial', 'gumroad_sale', 'email_inbound'
    tags TEXT[],  -- Array of tags for categorization
    metadata JSONB DEFAULT '{}',  -- Flexible metadata storage
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    -- Indexes for performance
    CONSTRAINT valid_email CHECK (email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$')
);

CREATE INDEX idx_leads_email ON leads(email);
CREATE INDEX idx_leads_source ON leads(source);
CREATE INDEX idx_leads_tags ON leads USING GIN(tags);
CREATE INDEX idx_leads_metadata ON leads USING GIN(metadata);
CREATE INDEX idx_leads_created_at ON leads(created_at DESC);


-- ============================================================================
-- OPPORTUNITY TRACKING
-- ============================================================================

CREATE TABLE IF NOT EXISTS opportunities (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lead_id UUID NOT NULL REFERENCES leads(id) ON DELETE CASCADE,
    stage VARCHAR(50) NOT NULL,  -- 'new', 'qualified', 'proposal', 'negotiation', 'closed_won', 'closed_lost'
    product_sku VARCHAR(100),  -- e.g., 'aican-pro-monthly', 'aican-enterprise-annual'
    estimated_value_usd DECIMAL(10, 2),  -- Annual Recurring Revenue (ARR)
    probability DECIMAL(3, 2) CHECK (probability BETWEEN 0 AND 1),  -- 0.00 to 1.00
    notes TEXT DEFAULT '',
    metadata JSONB DEFAULT '{}',  -- Store offer details, conversion context
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    closed_at TIMESTAMP WITH TIME ZONE,

    -- Constraints
    CONSTRAINT valid_stage CHECK (stage IN ('new', 'qualified', 'proposal', 'negotiation', 'closed_won', 'closed_lost'))
);

CREATE INDEX idx_opportunities_lead_id ON opportunities(lead_id);
CREATE INDEX idx_opportunities_stage ON opportunities(stage);
CREATE INDEX idx_opportunities_product_sku ON opportunities(product_sku);
CREATE INDEX idx_opportunities_created_at ON opportunities(created_at DESC);
CREATE INDEX idx_opportunities_closed_at ON opportunities(closed_at DESC) WHERE closed_at IS NOT NULL;
CREATE INDEX idx_opportunities_metadata ON opportunities USING GIN(metadata);


-- ============================================================================
-- OFFER IMPRESSION TRACKING (for A/B testing and analytics)
-- ============================================================================

CREATE TABLE IF NOT EXISTS offer_impressions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    slot_id VARCHAR(100) NOT NULL,  -- e.g., 'automation_run_success'
    variant_id VARCHAR(100) NOT NULL,  -- e.g., 'control', 'variant_a'
    user_id UUID NOT NULL,  -- References lead.id
    opportunity_id UUID REFERENCES opportunities(id) ON DELETE SET NULL,  -- If impression led to opportunity
    event_type VARCHAR(50) NOT NULL,  -- 'impression', 'click', 'dismiss', 'conversion'
    metadata JSONB DEFAULT '{}',  -- Store context, A/B test assignment
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_impressions_slot_id ON offer_impressions(slot_id);
CREATE INDEX idx_impressions_variant_id ON offer_impressions(variant_id);
CREATE INDEX idx_impressions_user_id ON offer_impressions(user_id);
CREATE INDEX idx_impressions_event_type ON offer_impressions(event_type);
CREATE INDEX idx_impressions_created_at ON offer_impressions(created_at DESC);
CREATE INDEX idx_impressions_opportunity_id ON offer_impressions(opportunity_id) WHERE opportunity_id IS NOT NULL;


-- ============================================================================
-- CONVERSION EVENTS (for attribution and revenue tracking)
-- ============================================================================

CREATE TABLE IF NOT EXISTS conversion_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    opportunity_id UUID NOT NULL REFERENCES opportunities(id) ON DELETE CASCADE,
    conversion_event VARCHAR(100) NOT NULL,  -- e.g., 'subscription_created', 'payment_successful'
    revenue_usd DECIMAL(10, 2) NOT NULL,  -- Actual revenue (may differ from estimated)
    payment_provider VARCHAR(50),  -- e.g., 'stripe', 'gumroad'
    payment_id VARCHAR(255),  -- External payment ID for reconciliation
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_conversions_opportunity_id ON conversion_events(opportunity_id);
CREATE INDEX idx_conversions_event ON conversion_events(conversion_event);
CREATE INDEX idx_conversions_created_at ON conversion_events(created_at DESC);
CREATE INDEX idx_conversions_payment_provider ON conversion_events(payment_provider);


-- ============================================================================
-- ANALYTICS VIEWS
-- ============================================================================

-- View: Lead conversion funnel
CREATE OR REPLACE VIEW v_lead_conversion_funnel AS
SELECT
    COUNT(DISTINCT l.id) as total_leads,
    COUNT(DISTINCT o.id) as total_opportunities,
    COUNT(DISTINCT CASE WHEN o.stage IN ('closed_won') THEN o.id END) as won_opportunities,
    COUNT(DISTINCT CASE WHEN o.stage IN ('closed_lost') THEN o.id END) as lost_opportunities,
    COUNT(DISTINCT CASE WHEN o.stage NOT IN ('closed_won', 'closed_lost') THEN o.id END) as open_opportunities,
    ROUND(COUNT(DISTINCT o.id)::NUMERIC / NULLIF(COUNT(DISTINCT l.id), 0) * 100, 2) as lead_to_opp_conversion_rate,
    ROUND(COUNT(DISTINCT CASE WHEN o.stage = 'closed_won' THEN o.id END)::NUMERIC / NULLIF(COUNT(DISTINCT o.id), 0) * 100, 2) as opp_to_won_conversion_rate
FROM leads l
LEFT JOIN opportunities o ON l.id = o.lead_id;


-- View: Offer performance by slot/variant
CREATE OR REPLACE VIEW v_offer_performance AS
SELECT
    slot_id,
    variant_id,
    COUNT(*) FILTER (WHERE event_type = 'impression') as impressions,
    COUNT(*) FILTER (WHERE event_type = 'click') as clicks,
    COUNT(*) FILTER (WHERE event_type = 'dismiss') as dismissals,
    COUNT(*) FILTER (WHERE event_type = 'conversion') as conversions,
    ROUND(
        COUNT(*) FILTER (WHERE event_type = 'click')::NUMERIC /
        NULLIF(COUNT(*) FILTER (WHERE event_type = 'impression'), 0) * 100,
        2
    ) as click_through_rate,
    ROUND(
        COUNT(*) FILTER (WHERE event_type = 'conversion')::NUMERIC /
        NULLIF(COUNT(*) FILTER (WHERE event_type = 'impression'), 0) * 100,
        2
    ) as conversion_rate
FROM offer_impressions
GROUP BY slot_id, variant_id
ORDER BY impressions DESC;


-- View: Revenue by product SKU
CREATE OR REPLACE VIEW v_revenue_by_product AS
SELECT
    o.product_sku,
    COUNT(DISTINCT o.id) as opportunities,
    COUNT(DISTINCT ce.id) as conversions,
    SUM(o.estimated_value_usd) as estimated_arr,
    SUM(ce.revenue_usd) as actual_revenue,
    ROUND(
        COUNT(DISTINCT ce.id)::NUMERIC /
        NULLIF(COUNT(DISTINCT o.id), 0) * 100,
        2
    ) as conversion_rate
FROM opportunities o
LEFT JOIN conversion_events ce ON o.id = ce.opportunity_id
WHERE o.product_sku IS NOT NULL
GROUP BY o.product_sku
ORDER BY actual_revenue DESC NULLS LAST;


-- View: Daily metrics for dashboard
CREATE OR REPLACE VIEW v_daily_metrics AS
SELECT
    DATE(created_at) as date,
    COUNT(*) FILTER (WHERE event_type = 'impression') as impressions,
    COUNT(*) FILTER (WHERE event_type = 'click') as clicks,
    COUNT(*) FILTER (WHERE event_type = 'conversion') as conversions,
    COUNT(DISTINCT user_id) as unique_users,
    ROUND(
        COUNT(*) FILTER (WHERE event_type = 'click')::NUMERIC /
        NULLIF(COUNT(*) FILTER (WHERE event_type = 'impression'), 0) * 100,
        2
    ) as ctr,
    ROUND(
        COUNT(*) FILTER (WHERE event_type = 'conversion')::NUMERIC /
        NULLIF(COUNT(*) FILTER (WHERE event_type = 'impression'), 0) * 100,
        2
    ) as cvr
FROM offer_impressions
GROUP BY DATE(created_at)
ORDER BY date DESC;


-- ============================================================================
-- HELPER FUNCTIONS
-- ============================================================================

-- Function: Update updated_at timestamp automatically
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Triggers for auto-updating updated_at
CREATE TRIGGER update_leads_updated_at BEFORE UPDATE ON leads
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_opportunities_updated_at BEFORE UPDATE ON opportunities
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();


-- ============================================================================
-- GRANTS (adjust based on production user roles)
-- ============================================================================

-- Example: Grant read/write to taa_agent role
-- GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO taa_agent;
-- GRANT SELECT ON ALL SEQUENCES IN SCHEMA public TO taa_agent;


-- ============================================================================
-- SAMPLE DATA (for testing - remove in production)
-- ============================================================================

-- Commented out by default - uncomment for local testing
/*
INSERT INTO leads (email, name, source, tags, metadata) VALUES
    ('jane@example.com', 'Jane Smith', 'website_trial', ARRAY['free', 'high_intent'],
     '{"h0m_score": 0.87, "automation_runs_count": 12}'::jsonb),
    ('john@acme.com', 'John Doe', 'gumroad_sale', ARRAY['paying_customer'],
     '{"h0m_score": 0.95, "purchase_amount": 49.99}'::jsonb);

INSERT INTO opportunities (lead_id, stage, product_sku, estimated_value_usd, probability, metadata)
SELECT
    id,
    'qualified',
    'aican-pro-monthly',
    1188.00,
    0.87,
    '{"offer_slot_id": "automation_run_success", "offer_variant_id": "variant_a"}'::jsonb
FROM leads WHERE email = 'jane@example.com';
*/


-- ============================================================================
-- DEPLOYMENT NOTES
-- ============================================================================

-- 1. Run this schema against PostgreSQL 12+ database
-- 2. Ensure uuid-ossp or pgcrypto extension is enabled for UUID generation
-- 3. Configure connection pooling (recommended: PgBouncer)
-- 4. Set up monitoring for slow queries (pg_stat_statements)
-- 5. Configure backups (point-in-time recovery recommended)
-- 6. Review and adjust GRANTS based on actual user roles
-- 7. Consider partitioning offer_impressions by created_at if volume > 10M rows

