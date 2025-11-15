# H62 Persistence Layer Blueprint: Autonomous and Persistent Agents

## Executive Summary

Enable stateful, scheduled execution for monetization agents (e.g., H61 Lead Scoring) using GCP native services. This architectural layer transforms the stateless Cloud Run execution model into a persistent, autonomous agent system.

**Current State:** Agents are stateless (request/response only). State is lost between invocations.

**Target State:** Agents maintain persistent state in Cloud SQL, execute on schedule via Cloud Scheduler, and are triggered by Pub/Sub events. This enables true autonomy.

---

## 1. Persistence Layer (State Storage)

### Primary Service: Cloud SQL (PostgreSQL)

**Purpose:** Transactional state storage for agent memory across invocations.

**Required Tables:**
- `agent_executions` - Execution history and results
- `agent_memory` - Key-value state (e.g., "last_lead_scored", "variant_assignments")
- `agent_schedules` - Cron definitions for periodic execution

**Schema Location:** `IaC/schemas/agent_state_schema.sql` (already defined in PR #2097)

**Access Pattern:** Agents authenticate via Cloud SQL IAM (service account), not passwords.

**Mandatory Features:**
- Encrypted at rest (Cloud SQL default)
- Automated backups enabled
- Read replicas for high-concurrency scenarios
- Connection pooling via Cloud SQL Proxy

### Secondary Service: Cloud Storage (GCS)

**Purpose:** Store large artifacts (model results, PDFs, raw data).

**Buckets:**
- `aican-agent-results` - Agent output artifacts
- `aican-agent-logs` - Structured execution logs

---

## 2. Autonomy Layer (Scheduling & Eventing)

### Scheduling Service: Cloud Scheduler + Cloud Run Jobs

**Architecture:**
```
Cloud Scheduler (cron trigger)
    ↓
Cloud Run Job (durable execution)
    ↓
Service Account (authenticated)
    ↓
Cloud SQL (persistent state)
```

**Key Capabilities:**
- Durable execution: Jobs can run for hours (default 3600s timeout, extendable)
- Retry logic: Built-in exponential backoff
- Logging: All execution stderr/stdout captured
- No cold starts: Warm container pools maintained

**Example Schedule:** H61 Lead Scoring Agent runs daily at 2 AM UTC
```
Cloud Scheduler Job: "h61-lead-scoring-scheduled"
  Cron: "0 2 * * *"
  Target: Cloud Run Job "h61-lead-scoring-agent"
  Service Account: aican-autonomy-executor
```

### Event Service: Pub/Sub (Future Eventing)

**Architecture:**
```
External Trigger (webhook, API call)
    ↓
Pub/Sub Topic: "agent_task_created"
    ↓
Cloud Run (push subscription)
    ↓
Agent Implementation
    ↓
Pub/Sub Topic: "agent_result_ready"
    ↓
Downstream Services (analytics, notifications)
```

**Future Use:** Decouple agent tasks from direct API calls. Enable complex workflows (DAG-based orchestration).

**Not Implemented in H62 (Phase E):** Pub/Sub integration is future work. Phase E focuses on Cloud Scheduler.

---

## 3. Agent Design Requirements

### Mandatory Pattern: State-First Agent Execution

All future DevAge agents **must** follow this pattern:

```python
class PersistentAgent:
    def __init__(self, agent_id: str, db_connection: sqlalchemy.Engine):
        self.agent_id = agent_id
        self.db = db_connection
        self.memory = {}

    def load_state(self):
        """Retrieve agent memory from Cloud SQL."""
        rows = self.db.execute(
            f"SELECT memory_key, memory_value FROM agent_memory WHERE agent_id = %s",
            (self.agent_id,)
        )
        self.memory = {row[0]: json.loads(row[1]) for row in rows}

    def save_state(self):
        """Persist agent memory to Cloud SQL."""
        for key, value in self.memory.items():
            self.db.execute(
                f"INSERT INTO agent_memory (agent_id, memory_key, memory_value) "
                f"VALUES (%s, %s, %s) ON CONFLICT (agent_id, memory_key) "
                f"DO UPDATE SET memory_value = EXCLUDED.memory_value",
                (self.agent_id, key, json.dumps(value))
            )

    def execute(self):
        """Main agent logic."""
        self.load_state()
        # ... agent logic that reads/updates self.memory ...
        self.save_state()
        
        # Log execution to agent_executions table
        self.db.execute(
            f"INSERT INTO agent_executions (agent_id, execution_id, status, output_data) "
            f"VALUES (%s, %s, %s, %s)",
            (self.agent_id, str(uuid.uuid4()), "completed", json.dumps(output))
        )
```

### Mandatory Infrastructure: Service Account IAM

All agents must authenticate via service accounts (no hardcoded credentials).

**Permissions Required:**
```
roles/cloudsql.client
roles/logging.logWriter
roles/cloudrun.invoker
roles/pubsub.subscriber (future)
```

---

## 4. Deployment Topology

### GCP Project Structure

```
aican-prod (GCP Project)
├── Cloud SQL Instance: aican-agent-state
│   └── Database: agent_state
│       ├── agent_executions
│       ├── agent_memory
│       └── agent_schedules
├── Cloud Run Jobs
│   ├── h61-lead-scoring-agent
│   ├── h62-offer-slots-persistence-agent
│   └── h62-analytics-aggregator-agent
├── Cloud Scheduler Jobs
│   ├── trigger-h61-daily-2am
│   ├── trigger-offer-slots-hourly
│   └── trigger-analytics-daily-4am
├── Cloud Storage Buckets
│   ├── aican-agent-results
│   └── aican-agent-logs
└── Pub/Sub Topics (Future)
    ├── agent_task_created
    ├── agent_result_ready
    └── agent_error_occurred
```

### Terraform Implementation

**File:** `IaC/terraform/cloud_run_jobs.tf` (PR #2097)

**Current Issues to Fix (Phase E):**
- Cloud Scheduler HTTP target misconfigured (cannot use Cloud Run Job URI directly)
- Service account created but IAM roles not bound
- Missing provider block and default region
- Missing Cloud SQL proxy configuration for agents

**Phase E Task:** Fix Terraform configuration and add `terraform plan` validation step.

---

## 5. Cost & Scaling Implications

### Unit Economics

- **Cloud SQL (db-f1-micro):** ~$35/month (development tier, auto-upgradable)
- **Cloud Run Jobs:** $0.00015 per CPU-second, $0.0000025 per GB-second
- **Cloud Scheduler:** Free (up to 3 jobs per month), then $0.10 per job per month
- **Cloud Storage:** $0.020/GB/month

### Scaling to 600 Sessions

The persistence layer supports:
- 600 concurrent Cloud Run Job invocations (can increase quotas)
- 10,000+ read/write operations per second (Cloud SQL connection pooling)
- Cost breakeven: ~$150/month for full infrastructure

**Guardrail:** Orchestrator enforces 40% margin floor. Agent costs capped at $0.15/execution.

---

## 6. ADSM State & Next Phase

**Current State:** Hypothesis (H) - Architecture defined

**Next Phase:** Experiment Specification (E)
- Define measurable success criteria (latency, state persistence validation, cost)
- Implement H61 agent against this architecture
- Create integration tests

**Phase After:** Experiment Execution (X)
- Deploy H61 to production
- Monitor state persistence, scheduling reliability, cost
- Measure against hypothesis

---

## 7. Migration Path: Stateless → Persistent Agents

### Current (Stateless)
```
API Request → Cloud Run Container → Gemini API → Response
(No state)
```

### Target (Persistent)
```
Cloud Scheduler (cron)
    ↓
Cloud Run Job (durable)
    ↓
Agent Code:
  1. Load state from Cloud SQL
  2. Execute logic (Gemini API calls, data processing)
  3. Save state to Cloud SQL
    ↓
Pub/Sub Topic (optional result broadcast)
    ↓
Downstream Services
```

### Migration Steps

1. **Phase E (Experiment):** Implement H61 using pattern above
2. **Phase X (Execution):** Deploy with Cloud Scheduler trigger
3. **Phase V (Validation):** Verify state persists across runs
4. **Future:** Migrate all agents to this pattern

---

## 8. Success Criteria (For Phase E Specification)

**ADSM Phase E must define:**
- Latency targets: P95 ≤ 5s for state read/write
- Persistence validation: 100% successful state writes
- Cost target: ≤ $0.15 per agent execution (per Orchestrator guardrail)
- Reliability: 99.9% Cloud SQL uptime SLA
- Test coverage: ≥ 80% for agent persistence code

**KIO Threshold:** NNP ≥ 0.70 to proceed to Phase X (execution)

---

## Conclusion

H62 Persistence Layer Blueprint establishes the architectural foundation for autonomous, stateful agents. Phase E will specify the concrete implementation and success metrics. Phase X will deploy the first agent (H61 Lead Scoring) using this architecture, proving the model scales to 600 concurrent sessions with stable unit economics.

