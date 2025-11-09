# P0 MLOps Loop - Swarm Agent Deployment Guide

**Status:** ✅ Ready for Deployment  
**Updated:** 2025-11-09T06:00:00Z

---

## Overview

The swarm agent (`run_swarm_agent.py`) has been refactored to:
- ✅ **OMIT** file-based JSON outputs
- ✅ **INTEGRATE** BigQuery streaming (Continuous Training pipeline)
- ✅ Stream results directly to `gen-lang-client-0749691400.bsx_analytics.ev_simulation_results`

---

## Deployment Instructions

### Prerequisites

1. **BigQuery API Enabled:** ✅ Complete
2. **BigQuery Dataset/Table Created:** ✅ Complete
3. **Pub/Sub Topics:** ✅ `gg-p0-directives` and `gg-p0-status` exist
4. **Dependencies:** Install `google-cloud-bigquery`:
   ```bash
   pip install google-cloud-bigquery>=3.0.0
   ```

### Deploy Background Agents (Cursor User 2 through Cursor User 8)

Each agent runs `run_swarm_agent.py` with a unique `AGENT_NUMBER`:

```bash
# Agent 2 (Cursor User 2)
AGENT_NUMBER=2 python3 run_swarm_agent.py

# Agent 3 (Cursor User 3)
AGENT_NUMBER=3 python3 run_swarm_agent.py

# ... repeat for Cursor User 4 through Cursor User 8
```

### Environment Variables

- `AGENT_NUMBER`: Agent identifier (2-8 for Cursor User 2 through Cursor User 8)
- `GCP_PROJECT_ID`: Defaults to `gen-lang-client-0749691400`
- `BSX_COACH_SERVICE_URL`: Cloud Run service URL (defaults to production)

### Authentication

Agents use Application Default Credentials (ADC):
```bash
gcloud auth application-default login
```

---

## How It Works

1. **Agent starts** → Creates/verifies Pub/Sub subscription
2. **Listens** → `gg-p0-directives` topic
3. **Receives directive** → Extracts `shard_id`, `hand_pair`, `sims`
4. **Executes simulation** → Calls Cloud Run `/api/v1/simulate`
5. **Streams to BigQuery** → `insert_rows_json()` (non-blocking)
6. **Publishes STATUS** → `gg-p0-status` topic
7. **Acknowledges message** → Removes from queue

---

## Monitoring

### BigQuery Table
```sql
SELECT * FROM `gen-lang-client-0749691400.bsx_analytics.ev_simulation_results`
ORDER BY timestamp DESC
LIMIT 10;
```

### Pub/Sub Status Topic
```bash
gcloud pubsub subscriptions pull gg-p0-status-sub --limit=10
```

### Agent Logs
Each agent logs to stdout with format:
```
[SwarmAgent] TIMESTAMP - LEVEL - MESSAGE
```

---

## Current Status

- ✅ **8 Directives Published:** Shards 101-108 (AA/KK, AA/QQ, AA/JJ, KK/QQ, KK/JJ, QQ/JJ, QQ/TT, JJ/TT)
- ⏳ **Agents:** Ready for deployment (Cursor User 2 through Cursor User 8)
- ✅ **BigQuery:** Table ready, test insert successful
- ✅ **Code:** Refactored, file outputs OMITTED

---

## Next Steps

1. **Deploy 7 background agents** (Cursor User 2 through Cursor User 8) with updated `run_swarm_agent.py`
2. **Monitor BigQuery** for incoming results
3. **Verify results** appear in table within minutes
4. **Future:** Refactor AIS app to query BigQuery (complete MLOps loop)

---

## Troubleshooting

### BigQuery Insert Fails
- Check ADC: `gcloud auth application-default login`
- Verify table exists: `bq show gen-lang-client-0749691400:bsx_analytics.ev_simulation_results`
- Check IAM permissions: Agent needs `roles/bigquery.dataEditor`

### Pub/Sub Not Receiving Messages
- Verify subscription exists: `gcloud pubsub subscriptions list`
- Check topic: `gcloud pubsub topics list`
- Verify message format matches expected schema

### Simulation Fails
- Check Cloud Run service URL
- Verify identity token can be fetched
- Check Cloud Run service is accessible

