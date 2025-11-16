# BUS Command Templates - Team Bus Agent Control Plane

**Version:** 1.0
**Last Updated:** 2025-11-16
**Authority:** CC (Claude Code)
**SOP Version:** v25.1

## Overview

The Team Bus Agent (GitHub Issue #216) provides a **human control plane** for triggering autonomous agent workflows. This document defines the structured `BUS:` command templates that enforce scientific rigor, traceability, and cost governance.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                   GitHub Issue #216                         │
│                  (Human Control Plane)                      │
└────────────────────────┬────────────────────────────────────┘
                         │
                         │ BUS: TASK_TYPE {"payload"}
                         ▼
┌─────────────────────────────────────────────────────────────┐
│              Team Bus Polling Agent                         │
│          (Parses BUS commands from comments)                │
└────────────────────────┬────────────────────────────────────┘
                         │
                         │ Posts to bus_schema_v3
                         ▼
┌─────────────────────────────────────────────────────────────┐
│           Cloud Run Orchestrator Service                    │
│       (Single Point of Control + H61 Guardrail)             │
└────────────────────────┬────────────────────────────────────┘
                         │
                         │ Executes Task Handlers
                         ▼
┌─────────────────────────────────────────────────────────────┐
│         Worker Agents (H59, H60, H61, H62, H63)             │
│     (Specialized execution: Sales, Product, MLOps)          │
└─────────────────────────────────────────────────────────────┘
                         │
                         │ All runs logged
                         ▼
┌─────────────────────────────────────────────────────────────┐
│          BigQuery: aican_mlops.agent_runs                   │
│    (MLOps Data Plane: Cost, Latency, Traceability)          │
└─────────────────────────────────────────────────────────────┘
```

## Command Syntax

### Format 1: Inline Command

```
BUS: TASK_TYPE {"optional": "payload"}
```

### Format 2: Fenced Block (Multiple Commands)

````markdown
```bus
TASK_TYPE {"optional": "payload"}
ANOTHER_TASK {"another": "payload"}
```
````

## Supported Commands

### 1. MLOps & System Tasks

#### `MLOPS_WEEKLY_REVIEW`

**Purpose:** Executes H61 cost check + Product Agent weekly briefing flow
**Priority:** P1
**Estimated Cost:** $0.50

**Command:**
```
BUS: MLOPS_WEEKLY_REVIEW {"window": "last_7_days"}
```

**Payload Parameters:**
- `window` (optional): Time window for review (default: `last_7_days`)

**Orchestration Flow:**
1. H61 Cost Agent: Analyze spending for the week
2. Product Agent: Generate weekly briefing based on H61 report
3. Post summary to Issue #525

**Example:**
```
BUS: MLOPS_WEEKLY_REVIEW {"window": "last_7_days"}
```

---

#### `PRUNER_H62_RUN`

**Purpose:** Triggers H62 Codebase Pruning Agent to analyze redundancy and generate PR
**Priority:** P1
**Estimated Cost:** $0.25

**Command:**
```
BUS: PRUNER_H62_RUN {"repo": "AiCan_2.0", "target": "redundancy"}
```

**Payload Parameters:**
- `repo` (required): Repository to analyze
- `target` (optional): Pruning target (`redundancy`, `dead_code`, `duplicates`)

**Orchestration Flow:**
1. H62 Agent: Static analysis for code redundancy
2. Generate GitHub PR with refactoring recommendations
3. Delegate to Jules/Copilot/Cursor for execution
4. Wait for CI (Cloud Build) validation

**Example:**
```
BUS: PRUNER_H62_RUN {"repo": "AiCan_2.0", "target": "redundancy"}
```

---

#### `H63_CE_GENERATE_TESTS`

**Purpose:** Continuous Evaluation - Translate alert/error into guardrail test case
**Priority:** P0
**Estimated Cost:** $0.15

**Command:**
```
BUS: H63_CE_GENERATE_TESTS {"alert_id": "ALERT_H61_20251115"}
```

**Payload Parameters:**
- `alert_id` (required): Alert/error identifier to generate test for

**Orchestration Flow:**
1. H63 Agent: Analyze alert/error
2. Generate test case code (H59/H60 guardrail)
3. Create PR with new test
4. Add to regression suite

**Example:**
```
BUS: H63_CE_GENERATE_TESTS {"alert_id": "ALERT_H61_20251115"}
```

---

#### `INFRA_REFRESH`

**Purpose:** Trigger deployment via Cloud Deploy or similar
**Priority:** P2
**Estimated Cost:** $0.10

**Command:**
```
BUS: INFRA_REFRESH {"service": "aican_orchestrator", "image_tag": "v1.2.3"}
```

**Payload Parameters:**
- `service` (required): Service to deploy
- `image_tag` (required): Docker image tag to deploy

**Orchestration Flow:**
1. Deployment Agent: Push deployment instruction
2. Trigger Cloud Deploy or Kubernetes rollout
3. Monitor deployment status
4. Post result to Issue #525

**Example:**
```
BUS: INFRA_REFRESH {"service": "aican_orchestrator", "image_tag": "v1.2.3"}
```

---

### 2. Business & Product Agent Tasks

#### `SALES_DAILY_OUTREACH`

**Purpose:** H60 Sales Agent flow - Draft emails for top leads
**Priority:** P1
**Estimated Cost:** $1.00 (for 50 leads)

**Command:**
```
BUS: SALES_DAILY_OUTREACH {"limit": 50, "campaign_id": "WINTER_2025_LEADS"}
```

**Payload Parameters:**
- `limit` (optional): Number of leads to process (default: 50)
- `campaign_id` (required): Campaign identifier

**Orchestration Flow:**
1. H60 Sales Agent: Fetch top N leads from CRM
2. Draft personalized outreach emails
3. Save drafts to Gmail or CRM
4. Post summary to Issue #525

**Example:**
```
BUS: SALES_DAILY_OUTREACH {"limit": 50, "campaign_id": "WINTER_2025_LEADS"}
```

---

#### `PRODUCT_BRIEF_ADR`

**Purpose:** H59 Product Agent flow - Ingest and synthesize product documentation
**Priority:** P2
**Estimated Cost:** $0.30

**Command:**
```
BUS: PRODUCT_BRIEF_ADR {"doc_url": "https://docs.google.com/document/d/..."}
```

**Payload Parameters:**
- `doc_url` (required): URL to product document (Google Doc, Notion, etc.)

**Orchestration Flow:**
1. H59 Product Agent: Fetch and parse document
2. Synthesize key points and decisions
3. Update Product Registry
4. Post summary to Issue #525

**Example:**
```
BUS: PRODUCT_BRIEF_ADR {"doc_url": "https://docs.google.com/document/d/1a2b3c4d5e6f7g8h9"}
```

---

#### `GMAIL_TRIAGE_MANUAL`

**Purpose:** H59/H60 → Gmail Agent flow - High-priority thread triage
**Priority:** P0
**Estimated Cost:** $0.20

**Command:**
```
BUS: GMAIL_TRIAGE_MANUAL {"label": "customer-escalation", "thread_url": "https://mail.google.com/..."}
```

**Payload Parameters:**
- `label` (required): Gmail label to triage
- `thread_url` (optional): Specific thread URL for immediate triage

**Orchestration Flow:**
1. Gmail Agent: Fetch thread details
2. Analyze urgency and sentiment
3. Draft response
4. Post draft to Issue #525 for approval

**Example:**
```
BUS: GMAIL_TRIAGE_MANUAL {"label": "customer-escalation", "thread_url": "https://mail.google.com/mail/u/0/#inbox/abc123"}
```

---

## Best Practices

### 1. **Idempotency**

Each BUS command generates a unique `task_id` based on the comment ID. Reposting the same command will create a new task. To avoid duplicates, check recent runs in BigQuery:

```sql
SELECT task_id, task_type, status, cost_usd
FROM `gen-lang-client-0749691400.aican_mlops.agent_runs`
WHERE trigger_source = 'TEAM_BUS_ISSUE_216'
ORDER BY started_at_ms DESC
LIMIT 10
```

### 2. **Cost Governance (H61)**

All tasks go through the H61 Cost Guardrail before execution. If estimated cost exceeds the threshold (default: $10.00), the task is blocked and logged to BigQuery with status `COST_GUARDRAIL_BREACHED`.

To override (for authorized tasks):
```bash
export COST_GUARDRAIL_MAX_USD=50.0
```

### 3. **Monitoring Execution**

After posting a BUS command, monitor execution via:

**Option 1: BigQuery (Recommended)**
```sql
SELECT
  task_id,
  task_type,
  status,
  duration_ms,
  cost_usd,
  agents_used,
  models_used,
  error_message
FROM `gen-lang-client-0749691400.aican_mlops.agent_runs`
WHERE task_id = 'YOUR_TASK_ID'
```

**Option 2: Bus Logs**
```bash
tail -f DevAge/bus/message_bus.jsonl | jq 'select(.schema=="v3")'
```

**Option 3: Cloud Trace**
```
https://console.cloud.google.com/traces/list?project=gen-lang-client-0749691400
```

### 4. **Error Handling**

If a task fails:
1. Check BigQuery for `error_message`
2. Review Cloud Trace URL for detailed span analysis
3. Check Team Bus Agent status comment on Issue #216
4. If H61 breach, review cost estimate and adjust payload

### 5. **Priority Levels**

Commands are prioritized based on task type:
- **P0**: Critical (GMAIL_TRIAGE_MANUAL, H63_CE_GENERATE_TESTS)
- **P1**: High (MLOPS_WEEKLY_REVIEW, PRUNER_H62_RUN, SALES_DAILY_OUTREACH)
- **P2**: Normal (PRODUCT_BRIEF_ADR, INFRA_REFRESH)
- **P3**: Low (DOCS_UPDATE, CODE_CLEANUP)

## Scientific Rigor & Traceability

Every BUS command execution is logged to BigQuery with:

- **Idempotency:** Unique `task_id` per execution
- **Cost Tracking:** Actual LLM cost in USD
- **Latency:** Wall-clock duration in milliseconds
- **Agent Tracing:** All agents/sub-agents invoked
- **Model Usage:** All LLM models used
- **Error Context:** Structured error messages
- **Traceability:** Cloud Trace URL for deep debugging

This enables:
- **H61 Guardrail Audits:** Weekly cost reviews
- **H63 Continuous Evaluation:** Test case generation from failures
- **Performance Analysis:** P95 latency tracking
- **Scientific Validation:** Statistical analysis of agent effectiveness (n ≥ 30, p < 0.05)

## Examples

### Example 1: Weekly MLOps Review

**Scenario:** Trigger weekly cost review and product briefing

```
BUS: MLOPS_WEEKLY_REVIEW {"window": "last_7_days"}
```

**Expected Result:**
- H61 agent analyzes costs
- Product agent generates briefing
- Summary posted to Issue #525
- Total cost: ~$0.50

---

### Example 2: Emergency Code Pruning

**Scenario:** Codebase growing too large, trigger immediate pruning

```
BUS: PRUNER_H62_RUN {"repo": "AiCan_2.0", "target": "redundancy"}
```

**Expected Result:**
- H62 agent analyzes codebase
- PR created with refactoring
- Jules/Copilot/Cursor notified
- Total cost: ~$0.25

---

### Example 3: High-Priority Customer Escalation

**Scenario:** Customer escalation requires immediate triage

```
BUS: GMAIL_TRIAGE_MANUAL {"label": "customer-escalation", "thread_url": "https://mail.google.com/mail/u/0/#inbox/abc123"}
```

**Expected Result:**
- Gmail agent fetches thread
- Draft response generated
- Posted to Issue #525 for approval
- Total cost: ~$0.20

---

## References

- **Team Bus Agent:** [aican/agents/team_bus_agent.py](../../aican/agents/team_bus_agent.py)
- **Cloud Run Orchestrator:** [aican/mlops/cloud_run_orchestrator.py](../../aican/mlops/cloud_run_orchestrator.py)
- **BigQuery Logger:** [aican/mlops/bigquery_logger.py](../../aican/mlops/bigquery_logger.py)
- **Bus Schema v3:** [aican/orchestrator/bus_schema_v3.py](../../aican/orchestrator/bus_schema_v3.py)
- **SOP v25.1:** [.claude/CLAUDE.md](../../.claude/CLAUDE.md)

---

## Changelog

### v1.0 (2025-11-16)

- Initial release
- Core MLOps tasks (MLOPS_WEEKLY_REVIEW, PRUNER_H62_RUN, H63_CE_GENERATE_TESTS)
- Business agent tasks (SALES_DAILY_OUTREACH, PRODUCT_BRIEF_ADR, GMAIL_TRIAGE_MANUAL)
- H61 cost guardrail integration
- BigQuery MLOps data plane
