-- AiCan Agent Runtime Database Schema
-- =====================================
-- PostgreSQL with pgvector extension

-- Enable pgvector for embeddings
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================
-- AGENTS & CONFIGURATION
-- ============================

CREATE TABLE agents (
    id VARCHAR(255) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    class_path VARCHAR(500) NOT NULL,
    llm_provider VARCHAR(50),
    llm_model VARCHAR(100),
    tools TEXT[],
    enabled BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    config JSONB DEFAULT '{}'
);

-- ============================
-- JOBS & EXECUTION
-- ============================

CREATE TABLE jobs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    agent_id VARCHAR(255) NOT NULL REFERENCES agents(id),
    status VARCHAR(50) NOT NULL DEFAULT 'pending',
    -- Status: pending, in_progress, completed, failed
    priority INTEGER DEFAULT 2,    -- 0=P0, 1=P1, 2=P2, 3=P3

    input_messages JSONB NOT NULL,
    input_context JSONB DEFAULT '{}',
    output_result JSONB,
    error_message TEXT,

    max_tokens INTEGER DEFAULT 2048,
    max_steps INTEGER DEFAULT 10,
    timeout_seconds INTEGER DEFAULT 300,

    retry_count INTEGER DEFAULT 0,
    max_retries INTEGER DEFAULT 3,

    correlation_id VARCHAR(255),
    idempotency_key VARCHAR(255) UNIQUE,

    created_at TIMESTAMPTZ DEFAULT NOW(),
    started_at TIMESTAMPTZ,
    finished_at TIMESTAMPTZ,

    metadata JSONB DEFAULT '{}'
);

CREATE INDEX idx_jobs_status ON jobs(status);
CREATE INDEX idx_jobs_agent_id ON jobs(agent_id);
CREATE INDEX idx_jobs_priority_created ON jobs(priority, created_at) WHERE status = 'pending';
CREATE INDEX idx_jobs_correlation_id ON jobs(correlation_id);

CREATE TABLE job_steps (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    step_index INTEGER NOT NULL,
    step_type VARCHAR(100),

    llm_provider VARCHAR(50),
    llm_model VARCHAR(100),
    prompt TEXT,
    response TEXT,

    tool_name VARCHAR(255),
    tool_params JSONB,
    tool_result JSONB,

    tokens_input INTEGER,
    tokens_output INTEGER,
    cost_usd NUMERIC(10, 6),
    latency_ms INTEGER,

    status VARCHAR(50),
    error TEXT,

    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_job_steps_job_id ON job_steps(job_id);

-- ============================
-- MEMORY & STATE
-- ============================

CREATE TABLE agent_sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    agent_id VARCHAR(255) NOT NULL REFERENCES agents(id),
    user_id VARCHAR(255),
    session_key VARCHAR(255) NOT NULL,
    session_data JSONB NOT NULL DEFAULT '{}',

    created_at TIMESTAMPTZ DEFAULT NOW(),
    last_accessed_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ,

    UNIQUE(agent_id, user_id, session_key)
);

CREATE INDEX idx_sessions_agent_user ON agent_sessions(agent_id, user_id);

CREATE TABLE agent_memories (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    agent_id VARCHAR(255) NOT NULL REFERENCES agents(id),
    entity_id VARCHAR(255),
    entity_type VARCHAR(100),

    content TEXT NOT NULL,
    summary TEXT,
    embedding vector(1536),  -- OpenAI dimensions

    importance_score FLOAT DEFAULT 0.5,
    access_count INTEGER DEFAULT 0,
    last_accessed_at TIMESTAMPTZ,

    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_memories_agent_entity ON agent_memories(agent_id, entity_id);
CREATE INDEX idx_memories_embedding ON agent_memories USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- ============================
-- METRICS
-- ============================

CREATE TABLE agent_metrics (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    timestamp TIMESTAMPTZ DEFAULT NOW(),

    agent_id VARCHAR(255),
    job_id UUID REFERENCES jobs(id),
    llm_provider VARCHAR(50),
    llm_model VARCHAR(100),

    metric_type VARCHAR(100),
    metric_name VARCHAR(255),
    metric_value NUMERIC,
    metric_unit VARCHAR(50),

    dimensions JSONB DEFAULT '{}'
);

CREATE INDEX idx_metrics_timestamp ON agent_metrics(timestamp DESC);
CREATE INDEX idx_metrics_agent_time ON agent_metrics(agent_id, timestamp DESC);

-- ============================
-- AUDIT LOG
-- ============================

CREATE TABLE audit_log (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    timestamp TIMESTAMPTZ DEFAULT NOW(),

    event_type VARCHAR(100),
    actor VARCHAR(255),
    action VARCHAR(255),
    resource_type VARCHAR(100),
    resource_id VARCHAR(255),

    changes JSONB,
    metadata JSONB DEFAULT '{}'
);

CREATE INDEX idx_audit_timestamp ON audit_log(timestamp DESC);
CREATE INDEX idx_audit_actor ON audit_log(actor);

-- ============================
-- INITIAL DATA
-- ============================

-- Sample agent registration (sync with agents_registry.yaml)
INSERT INTO agents (id, name, description, class_path, llm_provider, llm_model, tools, enabled)
VALUES
('product_agent', 'Product Agent H59', 'Revenue offers and pricing', 'aican.agents.product_agent_h59.ProductAgentH59', 'anthropic', 'claude-3-opus-20240229', ARRAY['gmail', 'notion'], true),
('gmail_agent', 'Gmail Product Agent', 'Email processing', 'aican.agents.gmail_product_agent.GmailProductAgent', 'anthropic', 'claude-3-sonnet-20240229', ARRAY['gmail'], true);
