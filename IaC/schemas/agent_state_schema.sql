-- Agent State Persistence Schema
-- Authority: GG (Lead Strategist)
-- Purpose: Persistent memory for autonomous agents across Cloud Run Job invocations

CREATE TABLE IF NOT EXISTS agent_executions (
    id BIGSERIAL PRIMARY KEY,
    agent_id VARCHAR(255) NOT NULL,
    execution_id VARCHAR(255) UNIQUE NOT NULL,
    started_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    status VARCHAR(50),  -- pending, running, completed, failed
    input_data JSONB,
    output_data JSONB,
    error_message TEXT
);

CREATE TABLE IF NOT EXISTS agent_memory (
    id BIGSERIAL PRIMARY KEY,
    agent_id VARCHAR(255) NOT NULL,
    memory_key VARCHAR(255) NOT NULL,
    memory_value JSONB NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ttl_seconds INT  -- Optional: expire memory after TTL
);

CREATE TABLE IF NOT EXISTS agent_schedules (
    id BIGSERIAL PRIMARY KEY,
    agent_id VARCHAR(255) NOT NULL UNIQUE,
    cron_expression VARCHAR(255) NOT NULL,
    enabled BOOLEAN DEFAULT TRUE,
    next_execution TIMESTAMP,
    last_execution TIMESTAMP,
    last_execution_status VARCHAR(50)
);

CREATE INDEX idx_agent_executions_agent_id ON agent_executions(agent_id);
CREATE INDEX idx_agent_executions_status ON agent_executions(status);
CREATE INDEX idx_agent_memory_agent_id ON agent_memory(agent_id, memory_key);
CREATE INDEX idx_agent_schedules_next_execution ON agent_schedules(next_execution);
