-- ============================================================================
-- P-A Architecture: Persistence Layer - Agent State Schema
-- Team: Persistence Layer (200 Sessions)
-- Goal: Define Cloud SQL schema for agent memory and state tracking
-- ============================================================================

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";

-- ============================================================================
-- Core Agent State Tables
-- ============================================================================

-- Agent execution log: tracks all agent runs with state persistence
CREATE TABLE agent_executions (
    execution_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    agent_type VARCHAR(50) NOT NULL,
    hypothesis_id VARCHAR(20),
    priority VARCHAR(10) DEFAULT 'P2',

    -- State tracking
    state JSONB NOT NULL DEFAULT '{}',
    status VARCHAR(20) NOT NULL DEFAULT 'pending',

    -- Temporal tracking
    started_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMP WITH TIME ZONE,
    duration_seconds INTEGER,

    -- Metadata
    triggered_by VARCHAR(50) NOT NULL, -- 'scheduler', 'event', 'manual'
    trigger_metadata JSONB,

    -- Results
    result JSONB,
    error_message TEXT,

    -- Audit
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),

    -- Constraints
    CHECK (status IN ('pending', 'running', 'completed', 'failed', 'timeout')),
    CHECK (priority IN ('P0', 'P1', 'P2', 'P3'))
);

-- Indexes for performance
CREATE INDEX idx_agent_executions_agent_type ON agent_executions(agent_type);
CREATE INDEX idx_agent_executions_status ON agent_executions(status);
CREATE INDEX idx_agent_executions_started_at ON agent_executions(started_at DESC);
CREATE INDEX idx_agent_executions_hypothesis ON agent_executions(hypothesis_id);
CREATE INDEX idx_agent_executions_state_gin ON agent_executions USING GIN (state);


-- ============================================================================
-- Agent Memory: Persistent storage for agent learnings and context
-- ============================================================================

CREATE TABLE agent_memory (
    memory_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    agent_type VARCHAR(50) NOT NULL,

    -- Memory content
    memory_key VARCHAR(255) NOT NULL,
    memory_value JSONB NOT NULL,

    -- Context and metadata
    context_tags TEXT[],
    confidence_score DECIMAL(3, 2), -- 0.00 to 1.00

    -- Temporal tracking
    last_accessed_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    access_count INTEGER DEFAULT 0,

    -- Audit
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE,

    -- Constraints
    UNIQUE(agent_type, memory_key)
);

CREATE INDEX idx_agent_memory_agent_type ON agent_memory(agent_type);
CREATE INDEX idx_agent_memory_key ON agent_memory(memory_key);
CREATE INDEX idx_agent_memory_tags ON agent_memory USING GIN (context_tags);
CREATE INDEX idx_agent_memory_value_gin ON agent_memory USING GIN (memory_value);


-- ============================================================================
-- H61 Lead Scoring: Monetization-specific tables
-- ============================================================================

CREATE TABLE lead_scores (
    score_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id VARCHAR(255) NOT NULL,

    -- Scoring
    score INTEGER NOT NULL,
    score_category VARCHAR(20) NOT NULL, -- 'hot', 'warm', 'cold'

    -- Signals used in scoring
    engagement_signals JSONB NOT NULL,
    usage_signals JSONB NOT NULL,
    conversion_signals JSONB,

    -- Agent execution reference
    execution_id UUID REFERENCES agent_executions(execution_id),

    -- Temporal tracking
    scored_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    valid_until TIMESTAMP WITH TIME ZONE,

    -- Audit
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),

    -- Constraints
    CHECK (score >= 0 AND score <= 100),
    CHECK (score_category IN ('hot', 'warm', 'cold'))
);

CREATE INDEX idx_lead_scores_user_id ON lead_scores(user_id);
CREATE INDEX idx_lead_scores_category ON lead_scores(score_category);
CREATE INDEX idx_lead_scores_score ON lead_scores(score DESC);
CREATE INDEX idx_lead_scores_scored_at ON lead_scores(scored_at DESC);


-- ============================================================================
-- Usage Tracking: Foundation for all monetization signals
-- ============================================================================

CREATE TABLE usage_events (
    event_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id VARCHAR(255) NOT NULL,

    -- Event details
    event_type VARCHAR(50) NOT NULL,
    event_data JSONB NOT NULL,

    -- Context
    session_id VARCHAR(255),
    feature_name VARCHAR(100),

    -- Temporal
    event_timestamp TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),

    -- Audit
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- Partitioning strategy: by month (for high-volume data)
-- TODO (Team Persistence): Implement table partitioning
CREATE INDEX idx_usage_events_user_id ON usage_events(user_id);
CREATE INDEX idx_usage_events_type ON usage_events(event_type);
CREATE INDEX idx_usage_events_timestamp ON usage_events(event_timestamp DESC);
CREATE INDEX idx_usage_events_data_gin ON usage_events USING GIN (event_data);


-- ============================================================================
-- Subscription Token (ST) Tracking
-- ============================================================================

CREATE TABLE subscription_tokens (
    token_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id VARCHAR(255) NOT NULL,

    -- Token economics
    balance INTEGER NOT NULL DEFAULT 0,
    total_earned INTEGER DEFAULT 0,
    total_spent INTEGER DEFAULT 0,

    -- Subscription details
    subscription_tier VARCHAR(50),
    subscription_status VARCHAR(20),

    -- Temporal
    last_transaction_at TIMESTAMP WITH TIME ZONE,

    -- Audit
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),

    -- Constraints
    CHECK (balance >= 0),
    UNIQUE(user_id)
);

CREATE INDEX idx_subscription_tokens_user_id ON subscription_tokens(user_id);
CREATE INDEX idx_subscription_tokens_tier ON subscription_tokens(subscription_tier);


-- ============================================================================
-- Token Transaction Log
-- ============================================================================

CREATE TABLE token_transactions (
    transaction_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id VARCHAR(255) NOT NULL,
    token_id UUID REFERENCES subscription_tokens(token_id),

    -- Transaction details
    transaction_type VARCHAR(20) NOT NULL, -- 'earn', 'spend', 'refund'
    amount INTEGER NOT NULL,
    description TEXT,

    -- Context
    related_execution_id UUID REFERENCES agent_executions(execution_id),
    metadata JSONB,

    -- Temporal
    transaction_timestamp TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),

    -- Audit
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),

    -- Constraints
    CHECK (transaction_type IN ('earn', 'spend', 'refund', 'adjustment'))
);

CREATE INDEX idx_token_transactions_user_id ON token_transactions(user_id);
CREATE INDEX idx_token_transactions_type ON token_transactions(transaction_type);
CREATE INDEX idx_token_transactions_timestamp ON token_transactions(transaction_timestamp DESC);


-- ============================================================================
-- Auto-update triggers for timestamp maintenance
-- ============================================================================

CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_agent_executions_updated_at BEFORE UPDATE ON agent_executions
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_agent_memory_updated_at BEFORE UPDATE ON agent_memory
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_lead_scores_updated_at BEFORE UPDATE ON lead_scores
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_subscription_tokens_updated_at BEFORE UPDATE ON subscription_tokens
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();


-- ============================================================================
-- Views for monitoring and analytics
-- ============================================================================

-- Agent performance summary
CREATE VIEW agent_performance_summary AS
SELECT
    agent_type,
    hypothesis_id,
    COUNT(*) as total_executions,
    COUNT(*) FILTER (WHERE status = 'completed') as successful_executions,
    COUNT(*) FILTER (WHERE status = 'failed') as failed_executions,
    AVG(duration_seconds) as avg_duration_seconds,
    MAX(started_at) as last_execution
FROM agent_executions
GROUP BY agent_type, hypothesis_id;

-- Lead scoring summary
CREATE VIEW lead_scoring_summary AS
SELECT
    score_category,
    COUNT(*) as lead_count,
    AVG(score) as avg_score,
    MAX(scored_at) as last_scored
FROM lead_scores
WHERE valid_until > NOW() OR valid_until IS NULL
GROUP BY score_category;


-- ============================================================================
-- Initial data: Agent type registry
-- ============================================================================

-- This would be better as a separate table, but for the stub we'll document here
-- Registered agent types:
-- - lead_scoring (H61)
-- - usage_tracking
-- - retention_analysis
-- - churn_prediction (future)
-- - conversion_optimizer (future)
