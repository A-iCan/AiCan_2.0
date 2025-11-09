# Cursor Bridge

**Goal:** When a strategist (ChatGPT, Google Gemini, Claude Code 1) or the User posts a **schema v3** `DIRECTIVE` on Team Bus **#525**, the bridge creates a Cursor-ready task file and posts a STATUS with pointers-only.

## How to trigger

Post a bus-fenced comment on #525:

```bus
{
  "schema": "v3",
  "sop_version": "v25.1",
  "type": "DIRECTIVE",
  "priority": "P1",
  "correlation_id": "your-directive-<UTC>-<rand>",
  "idempotency_key": "ignored-by-bridge",
  "timestamp": "2025-11-08T00:00:00Z",
  "agent_id": "ChatGPT",
  "agent_name": "ChatGPT",
  "to": ["Cursor User 1","Cursor User 2","ALL"],
  "payload": {
    "action": "execute_plan"
  },
  "pointers": {
    "plan_doc": "https://…/docs/your_plan.md",
    "primary_pr": "https://github.com/A-iCan/AiCan_2.0/pull/123",
    "tests": "https://…/actions/runs/00000000"
  }
}
```

## What the bridge produces

- `docs/cursor_tasks/cursor_task_<correlation_id>.md`  
- STATUS back to #525 with pointers to: the task file, workflow run, and Team Bus.

## Notes

- **Team Bus is SSOT**; keep messages short with pointers-only.
- Use **full agent names**; no abbreviations (e.g., "Cursor User 1", not "CU1").
- Bridge does not parse payload bodies; it trusts **pointers** and lets Cursor agents execute per linked specs.
