# Agent State Persistence Model

## Purpose
Enable autonomous agents to maintain state across Cloud Run Job invocations.

## Key Tables

### agent_executions
Tracks every autonomous agent execution (input, output, status, errors).

### agent_memory
Key-value store for agent state (e.g., H61 Lead Scoring Agent remembers past evaluations).

### agent_schedules
Defines when agents should execute (e.g., H61 recalculates lead scores daily at 2 AM).

## Guardrails
- All agent data encrypted at rest
- Access via service account authentication
- Audit logging of all state changes
- TTL support for temporary memory

## Usage Example (H61 Agent)
```sql
-- H61 Agent stores last evaluation timestamp
INSERT INTO agent_memory (agent_id, memory_key, memory_value)
VALUES ('h61-lead-scoring', 'last_evaluation_timestamp', '"2025-11-15T12:00:00Z"');

-- H61 Agent retrieves past evaluations to avoid duplicate scoring
SELECT memory_value FROM agent_memory
WHERE agent_id = 'h61-lead-scoring' AND memory_key = 'evaluated_leads';
```
