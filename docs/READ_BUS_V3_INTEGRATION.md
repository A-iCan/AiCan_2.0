---
title: "AiCan Read – Bus v3 Integration Reality Check"
last_updated: "2025-11-20"
owner: "Cursor (CU2)"
status: "IN PROGRESS"
---

## 1. Context

- **Issue:** #2405 “Implement message-bus orchestration for data ingestion”
- **Goal:** Move `/api/generate` off direct Gemini/Imagen calls and into AiCan’s Bus v3 so requests enjoy retries, throttling, usage accounting, and MergeProof guardrails.
- **Directive source:** Team Bus (#2398) and PR description claiming “✅ Read Orchestrator Agent implemented”.

## 2. Repo Audit (2025‑11‑20)

| Claim | Evidence | Reality |
|-------|----------|---------|
| “Read Orchestrator Agent exists” | `ls aican/agents | grep read` → _no matches_ | ❌ No orchestrator module or registry entry |
| “docs/READ_BUS_V3_INTEGRATION.md provided” | `ls docs | grep READ` → only project spec | ❌ Document was missing (created by this change) |
| “Bus v3 wiring implemented” | `apps/read/app/api/generate/route.ts` still calls Gemini/Imagen directly and returns manifest synchronously | ❌ No DIRECTIVE/ACK/STATUS messaging |
| “Tier usage enforced” | No references to tier files or usage store in repo | ❌ Unimplemented |
| “Usage tracking per user” | Only local JSONL append (story_runs.jsonl) | ⚠️ Telemetry exists but not tied to identity or throttling |

## 3. Current Architecture Snapshot

```
Client ──POST /api/generate──▶ Next.js route
   ├─ calls Gemini (planning)
   ├─ calls Imagen (images)
   ├─ returns OpenStoryManifest directly
   └─ (NEW) writes telemetry JSONL locally + accepts feedback
```

No Bus events are produced; orchestrators, guardrails, and OfferSlot gating live outside this path.

## 2.1 Recent Progress (2025‑11‑20)

- ✅ **ReadOrchestrator skeleton implemented** in `aican/agents/read_orchestrator.py` with tier gating + JSONL decision log.
- ✅ **Unit tests** in `tests/agents/test_read_orchestrator.py` verify usage tracking and quota violations.
- ⏳ Still pending: hooking orchestrator into actual Bus v3 traffic + moving story generation work off the Next.js handler.

## 4. Required Work to Close #2405

1. ~~**Implement `ReadOrchestrator` agent**~~ (DONE – see §2.1). Next iteration must connect it to real Bus messages and generation workers.

2. **Publish Bus v3 schema for Read.**
   - Define DIRECTIVE payload (`story_id`, `prompt`, `reading_level`, `pages`, `user_id`, `tier`) and ACK/STATUS semantics.
   - Update `DevAge/projects/read/agents.yaml` with real (non-“planned”) stages once code lands.

3. **Refactor `/api/generate`.**
   - Instead of running Gemini/Imagen inline, emit a Bus DIRECTIVE and return `202 Accepted` with job metadata.
   - Move actual generation to orchestrated workers (could temporarily call existing helpers but must run off the bus).

4. **Persist usage + enforce tiers.**
   - Back the JSONL with a durable store (SQLite/Redis) tied to authenticated user IDs.
   - On each DIRECTIVE, check quotas and either proceed or emit an OfferSlot-triggering STATUS (“upgrade required”).

5. **Telemetry + Monitoring.**
   - Pipe story_runs + feedback JSONL into the main analytics pipeline (e.g., Cloud Run dispatcher → BigQuery) for MergeProof statistics.

## 5. Verification Plan

| Step | Command | Expected |
|------|---------|----------|
| Orchestrator tests | `python -m pytest tests/agents/test_read_orchestrator.py -v` | Pass with real agent behavior |
| Bus round-trip | `python scripts/manual_bus_smoke.py --story-id …` | DIRECTIVE appended, ACK posted, STATUS consumed |
| API acceptance | `curl -X POST /api/generate … -i` | `202 Accepted` with bus correlation_id |
| Tier gate | Integration test creating >10 stories as Starter | First 10 succeed, 11th returns quota error + OfferSlot hint |

## 6. Next Actions (assigned to CU2 unless reassigned)

1. **Code:** Implement agent + API refactor (see §4.1 + §4.3).
2. **Docs:** Update this file as milestones complete; add runbook for operators.
3. **Status:** Post Bus STATUS when orchestrator MVP + tests are in place (before merging #2405).

---

_Prepared by Cursor (CU2) on 2025‑11‑20 after adversarial verification of repository state._

