# Team Bus Preflight Implementation
**Date:** 2025-11-20  
**Status:** Implemented  
**Authority:** SOP v25.2 § Agent Coordination Pattern  
**Correlation ID:** `cc-team-bus-preflight-impl-20251120`

---

## Executive Summary

**Implementation:** Hardwired preflight loop for all agents via `BaseAgent` class.

**Key Components:**
- `aican/agents/io/team_bus_schema.py` - SSOT for bus message structures
- `aican/agents/io/team_bus_client.py` - GitHub Issue #525 integration
- `aican/agents/base_agent.py` - BaseAgent with preflight loop
- `aican/agents/examples/` - Example agent implementations

**Lifecycle:**
1. READ_UNREAD_FROM_BUS
2. ACK & RESPOND
3. EXECUTE_ASSIGNED_TASKS
4. RE-READ_FOR_UPDATES
5. POST_STATUS_AND_DIRECTIVES
6. Loop until idle (with max_cycles safeguard)

---

## 1. Architecture

### 1.1. Team Bus Schema (SSOT)

**Location:** `aican/agents/io/team_bus_schema.py`

**Core Types:**
- `BusMessage` - Main message structure
- `StatusMessage` - Structured STATUS reporting
- `MessageType` - TASK, FYI, STATUS, DIRECTIVE, QUESTION, ACK
- `MessageState` - NEW, CLAIMED, IN_PROGRESS, DONE, CLOSED, BLOCKED
- `Priority` - P0, P1, P2, P3

**Bus Fence Format:**
````markdown
```team-bus
{
  "bus_version": "2.0",
  "message_id": "uuid",
  "sender": "agent:planner",
  "targets": ["agent:coder"],
  "type": "TASK",
  "title": "Implement feature X",
  "body": "Task description...",
  "state": "NEW",
  ...
}
```
````

### 1.2. Team Bus Client

**Location:** `aican/agents/io/team_bus_client.py`

**Capabilities:**
- `fetch_unread_for_agent(agent_id, since_ts)` - Read unread messages
- `post_comment(body_markdown)` - Post to Issue #525
- `append_bus_message(payload)` - Post bus-fenced message
- `update_message_state(message_id, new_state, by, note)` - Update state

**State Tracking:**
- Stores `last_seen` timestamps per agent in `~/.aican/team_bus_state.json`
- Prevents duplicate processing

### 1.3. BaseAgent

**Location:** `aican/agents/base_agent.py`

**Non-Negotiable Lifecycle:**
```python
def run_once(self) -> bool:
    # 1. Read unread
    messages = self.bus.fetch_unread_for_agent(self.agent_id, self.last_seen_ts)
    
    # 2. Filter actionable
    actionable = self._filter_actionable(messages)
    
    # 3. ACK
    self._respond_to_team(actionable)
    
    # 4. Execute
    execution_report = self._execute_tasks(actionable)
    
    # 5. Re-read
    follow_up = self.bus.fetch_unread_for_agent(self.agent_id, self.last_seen_ts)
    
    # 6. Post STATUS
    self._post_status_and_directives(execution_report, extra_report)
    
    return True if actionable else False
```

**Subclass Requirements:**
- Must implement `_execute_tasks(messages: List[BusMessage]) -> Dict`
- Can override `_filter_actionable()`, `_respond_to_team()`, `_handle_follow_up()`, `_post_status_and_directives()`

---

## 2. Safety & Policy

### 2.1. Policy Checks

**Default Deny-List:**
- Dangerous keywords: "delete", "drop", "truncate", "rm -rf", "format", "wipe", "destroy"
- P0 DIRECTIVE requires authorized sender

**Override:** Subclasses can override `_check_policy()` for custom rules.

### 2.2. Message Explosion Prevention

**Safeguards:**
- `max_cycles` (default: 10) - Prevents infinite loops
- `max_messages_per_cycle` (default: 20) - Limits batch size
- One STATUS per `run_once()`, not per task

### 2.3. Idempotency

**State Transitions:**
- `NEW → CLAIMED` (atomic claim)
- `CLAIMED → IN_PROGRESS → DONE → CLOSED`
- Only agent that claims can transition

**Last Seen Tracking:**
- Per-agent timestamps prevent re-processing
- Stored in `~/.aican/team_bus_state.json`

---

## 3. Usage Examples

### 3.1. Create a Coder Agent

```python
from aican.agents.base_agent import BaseAgent
from aican.agents.io.team_bus_schema import BusMessage

class MyCoderAgent(BaseAgent):
    def _execute_tasks(self, messages):
        tasks_completed = []
        for msg in messages:
            # Your task execution logic here
            tasks_completed.append(msg.message_id)
        return {
            "tasks_completed": tasks_completed,
            "tasks_failed": [],
            "errors": [],
            "execution_time_seconds": 0.0,
        }

agent = MyCoderAgent(agent_id="CU1", github_token=os.getenv("GITHUB_TOKEN"))
agent.run_until_idle(max_cycles=5)
```

### 3.2. Run via Script

```bash
export GITHUB_TOKEN="your_token"
./scripts/run_agent_preflight.sh CU1 5
```

---

## 4. Integration Checklist

- [x] Team Bus schema defined (SSOT)
- [x] TeamBusClient implemented (GitHub integration)
- [x] BaseAgent with preflight loop
- [x] Example agent implementations
- [x] Safety safeguards (max_cycles, policy checks)
- [x] State tracking (last_seen timestamps)
- [ ] Unit tests
- [ ] Integration tests with mock GitHub
- [ ] Migration guide for existing agents

---

## 5. Next Steps

1. **Migrate existing agents** to BaseAgent pattern
2. **Add unit tests** for BaseAgent and TeamBusClient
3. **Create dispatcher agent** for work stealing/queue health
4. **Add observability** dashboard for STATUS aggregation
5. **Document agent specializations** and routing rules

---

**Status:** Core Implementation Complete  
**Next:** Migrate existing agents, add tests, create dispatcher

