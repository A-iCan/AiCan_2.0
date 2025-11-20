# [A]iCan Agent Bus v1

**Status**: Active  
**Replaces**: Issue #525 Team Bus (locked at 2,500 comments)  
**Note**: Main bus is Issue #2398 (verified 2025-11-20)  
**Purpose**: Typed, scalable coordination for interface-based agents

---

## Files

- `bus/ledger.json` - **State**: Current tasks and their status (single source of truth)
- `bus/events.jsonl` - **Audit Trail**: Append-only event log (who did what, when)
- `bus/PROTOCOL_AGENT_BUS_v1.md` - **This document**: Protocol specification

---

## Architecture Principles

### 1. Orchestrator + Specialist Pattern

- **Orchestrator**: Single primary agent responsible for:
  - Creating new tasks in the ledger
  - Routing tasks to appropriate specialist agents
  - Closing tasks and pruning low-EV experiments
  - Monitoring overall system health

- **Specialist Agents**: Focused agents (e.g., MergeProof agent, Monetization agent, CI gatekeeper) that:
  - Claim tasks matching their `assignee_role`
  - Execute work and log events
  - Update task status on completion

### 2. Typed Messages & Shared State

- **Ledger** = Current state (what needs to be done)
- **Events** = History (what was done, by whom, when)
- **Protocol** = How agents must behave (Preflight → Execute → Postflight)

### 3. Observability Built-In

- All agent actions logged to `events.jsonl`
- Metrics (CI status, monetization EV) embedded in task metadata
- Natural feed for analytics dashboards

---

## Task Status Values

Controlled vocabulary for `task.status`:

- `queued` - Task is ready to be claimed by an agent
- `in_progress` - Task is actively being worked on
- `blocked` - Task cannot proceed (dependency, error, etc.)
- `done` - Task completed successfully
- `pruned` - Task/experiment deemed low-EV and abandoned

---

## Agent Protocol: Preflight → Execute → Postflight

**CRITICAL**: Every interface-based agent MUST implement this loop.

### Preflight (MUST)

1. **Load Ledger**
   - Read `bus/ledger.json` from current branch (typically `main`)
   - Filter tasks where:
     - `status in ["queued", "in_progress"]`
     - `assignee_role` matches agent's role (or is `null` for unassigned tasks the role can claim)

2. **Claim or Resume Task**
   - If no appropriate task → log `no_task_available` event and exit
   - If `in_progress` task with `assignee_agent == self` → resume that task
   - Otherwise, atomically claim a `queued` task by:
     - Setting `status` to `in_progress`
     - Setting `assignee_agent` to agent ID
     - Updating `updated_at_iso` to current timestamp
     - Recording `task_taken` event in `events.jsonl`

3. **Fetch Context** (Optional)
   - Load relevant files from `task.links.docs`
   - Check related issues/PRs from `task.links.issue`
   - This replaces "read all unread comments on #525"

### Execute (DO WORK)

- Perform core operations requested by the task:
  - Edit files in repo
  - Run CI checks
  - Generate templates/scripts
  - Execute experiments

- **Log significant steps as events**:
  - `file_updated` - File modified
  - `pr_created` - Pull request opened
  - `ci_status_checked` - CI status verified
  - `experiment_run` - Experiment executed
  - `monetization_event` - Revenue event logged

- Use **capability-specific schemas** for structured data (e.g., MergeProof experiment spec)

### Postflight (MUST)

1. **Update Task State**
   - If done: `status = "done"`
   - If blocked: `status = "blocked"`, add reason in `metadata.blocked_reason`
   - If pruned: `status = "pruned"`, add rationale in `metadata.prune_reason`

2. **Add Final Event**
   - `event_type`: `task_completed` or `task_blocked` or `task_pruned`
   - Include metrics:
     - Experiment results
     - CI status
     - Monetization EV estimates
     - Time to completion

3. **Update Ledger**
   - Update `task.updated_at_iso`
   - Update `ledger.last_updated_iso`
   - Commit changes atomically

4. **Human-Friendly Summary** (Optional)
   - Instead of Issue #525 (locked), use:
     - Rotating status issue per sprint
     - Markdown changelog in `bus/STATUS_LOG.md`
   - This is pure sugar; ledger + events are source of truth

---

## Event Schema

Each line in `events.jsonl` is a JSON object with this structure:

```json
{
  "event_id": "evt-001",
  "timestamp_iso": "2025-11-20T04:30:00Z",
  "task_id": "MP-EXP-0001",
  "capability": "mergeproof",
  "actor_agent": "CG",
  "actor_role": "research_monetization_lead",
  "event_type": "task_taken",
  "details": {
    "from_status": "queued",
    "to_status": "in_progress"
  }
}
```

### Event Types

- `task_taken` - Agent claimed a task
- `task_completed` - Task finished successfully
- `task_blocked` - Task cannot proceed
- `task_pruned` - Task/experiment abandoned
- `file_updated` - File modified
- `pr_created` - Pull request opened
- `ci_status_checked` - CI status verified
- `experiment_run` - Experiment executed
- `monetization_event` - Revenue event logged
- `no_task_available` - Agent found no tasks to claim

---

## Task Schema

Tasks in `ledger.json` follow this structure:

```json
{
  "task_id": "MP-EXP-0001",
  "title": "Wire MergeProof experiment harness into CI",
  "capability": "mergeproof",
  "description": "Create run_experiments.py, connect to aican-scientific-gate workflow, and output JSONL metrics.",
  "status": "queued",
  "priority": "p0",
  "assignee_role": "mergeproof_engineer",
  "assignee_agent": null,
  "created_by": "orchestrator",
  "created_at_iso": "2025-11-20T04:30:00Z",
  "updated_at_iso": "2025-11-20T04:30:00Z",
  "links": {
    "issue": 525,
    "docs": ["DevAge/monetization/EXPERIMENTS_MERGEPROOF_v2_SCHEMA.md"]
  },
  "metadata": {
    "experiment_id": "mergeproof_v2",
    "loss_function": "ci_green && monetization_ev > 0"
  }
}
```

### Field Descriptions

- `task_id`: Unique identifier (format: `{CAPABILITY}-{TYPE}-{NUMBER}`)
- `capability`: Which capability this task belongs to (e.g., "mergeproof", "monetization")
- `assignee_role`: Role that should handle this task (e.g., "mergeproof_engineer", "dev_ide")
- `assignee_agent`: Actual agent ID currently working on it (null if unclaimed)
- `priority`: p0 (critical), p1 (high), p2 (medium), p3 (low)
- `metadata`: Capability-specific data (experiment IDs, loss functions, etc.)

---

## Atomic Operations

**CRITICAL**: Ledger updates must be atomic to prevent race conditions.

### Claiming a Task

```python
# Pseudocode
1. Read ledger.json
2. Find task with status="queued" and matching assignee_role
3. Lock (if using file locks) or use git-based atomic update
4. Update task: status="in_progress", assignee_agent=self, updated_at_iso=now
5. Update ledger.last_updated_iso=now
6. Write ledger.json atomically
7. Append task_taken event to events.jsonl
```

### Completing a Task

```python
# Pseudocode
1. Read ledger.json
2. Find task with task_id and assignee_agent==self
3. Update task: status="done", updated_at_iso=now
4. Update ledger.last_updated_iso=now
5. Write ledger.json atomically
6. Append task_completed event to events.jsonl
```

---

## Integration with MergeProof Monetization Engine

The Agent Bus coordinates MergeProof experiments:

1. **Orchestrator creates task** for new experiment
2. **MergeProof agent claims task** (assignee_role="mergeproof_engineer")
3. **Agent executes** experiment, logs events
4. **Agent completes task** with results
5. **Orchestrator prunes** if low-EV, or creates follow-up tasks

Events from MergeProof experiments can be logged to both:
- `bus/events.jsonl` (agent-level coordination)
- `experiments/mergeproof/results.jsonl` (experiment-level metrics)

---

## Migration from Issue-Based Bus

**Status**: 
- Issue #525 is locked (2,500+ comments, GitHub disabled new comments)
- Issue #2398 is the active main bus (verified 2025-11-20)

**Migration Path**:
1. ✅ Agent Bus v1 implemented (this protocol)
2. 🔄 Agents migrate to Preflight → Execute → Postflight loop
3. 🔄 Issue #525 becomes read-only historical reference
4. 🔄 Issue #2398 remains active for human coordination
5. 🔄 New agent coordination happens via `bus/ledger.json` + `bus/events.jsonl`

**Integration with Existing Bus Infrastructure**:
- Existing `DevAge/bus/message_bus.jsonl` continues for agent-to-agent messaging
- Agent Bus v1 (`bus/ledger.json`) handles task coordination
- Both systems can coexist: message_bus for events, ledger for tasks

---

## References

- **Industry Patterns**: Salesforce Agentforce (orchestrator + specialists), MuleSoft Agent2Agent, Cougaar/JADE (blackboard architecture)
- **Related Docs**: `capabilities/mergeproof_monetization/charter.yaml`, `experiments/mergeproof/EXPERIMENTS.yaml`
- **Legacy**: Issue #525 (Team Bus v0, deprecated)

---

**Version**: 1.0  
**Last Updated**: 2025-11-20  
**Maintainer**: Orchestrator

