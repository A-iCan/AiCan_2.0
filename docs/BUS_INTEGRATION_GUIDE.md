# Bus Integration Guide

**Status:** Phase 1 Complete (Bus Client Adapter Created)
**Next Phase:** Integrate into orchestrator (non-breaking)
**Timeline:** Week 2-3

---

## Overview

AiCan 2.0 currently uses **direct method calls** for agent coordination:
```python
result = await agent.execute(state)  # Synchronous, blocking
```

Industry standard (2025) uses **event-driven message bus**:
```python
await bus.post_message(...)  # Async, non-blocking
result = await bus.wait_for_response(...)
```

**Benefits:**
- ✅ Non-blocking async coordination
- ✅ Audit trail (all messages logged)
- ✅ Retry/replay capability
- ✅ Multi-agent coordination (broadcast)
- ✅ Matches Google A2A, AWS EventBridge, MS AutoGen patterns

---

## Phase 1: Bus Client Adapter (✅ COMPLETE)

**Created:** `aican/orchestrator/bus_client.py`

**Features:**
- Atomic message posting
- Async message listening
- Correlation ID tracking
- Filtering by agent/correlation
- Singleton pattern for shared use

**Usage Example:**
```python
from aican.orchestrator.bus_client import get_bus_client

bus = get_bus_client(agent_id="CC")

# Post task to bus
await bus.post_message(
    from_agent="CC",
    to="code_agent",
    priority="P1",
    msg_type="COORDINATION",
    correlation_id="task-123",
    payload={
        "action": "generate_code",
        "spec": "Create REST API endpoint"
    }
)

# Wait for response
response = await bus.wait_for_response(
    correlation_id="task-123",
    expected_from="code_agent",
    timeout=30.0
)

print(response["payload"])
```

---

## Phase 2: Orchestrator Integration (PENDING)

### Option A: Hybrid Approach (Recommended)

Add bus support **alongside** existing direct calls:

```python
# aican/orchestrator/core.py

from aican.orchestrator.bus_client import get_bus_client

class AiCanOrchestrator(BaseOrchestrator):
    def __init__(self):
        super().__init__()
        self.bus = get_bus_client(agent_id="orchestrator")
        # ... existing initialization

    async def execute_via_bus(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        New bus-based execution path.
        Does NOT modify existing execute() method.
        """
        correlation_id = f"exec-{datetime.now().timestamp()}"

        # Post task to bus
        await self.bus.post_message(
            from_agent="orchestrator",
            to=config.get("agent_type", "ALL"),
            priority=config.get("priority", "P2"),
            msg_type="COORDINATION",
            correlation_id=correlation_id,
            payload=config
        )

        # Wait for agent response
        response = await self.bus.wait_for_response(
            correlation_id=correlation_id,
            timeout=config.get("timeout", 60.0)
        )

        return response
```

**Migration Path:**
1. New workflows use `execute_via_bus()`
2. Legacy workflows use `execute()` (unchanged)
3. Gradually migrate workflows one at a time
4. Monitor both paths for 2 weeks
5. Deprecate direct calls after validation

---

### Option B: Agent-Level Integration

Agents listen to bus and respond:

```python
# aican/agents/base.py

from aican.orchestrator.bus_client import get_bus_client

class BaseSpecializedAgent:
    def __init__(self, agent_type: str, llm_model=None):
        # ... existing initialization
        self.bus = get_bus_client(agent_id=agent_type)
        self._start_bus_listener()

    async def _start_bus_listener(self):
        """
        Background task listening for bus messages.
        """
        async for message in self.bus.listen(to_agent=self.agent_type):
            # Process message
            result = await self.execute(message["payload"])

            # Post response
            await self.bus.post_message(
                from_agent=self.agent_type,
                to=message["from"],
                priority=message["priority"],
                msg_type="STATUS",
                correlation_id=message["correlation_id"],
                payload={"result": result, "status": "complete"}
            )
```

---

## Phase 3: Monitoring & Metrics (PENDING)

### Bus Health Dashboard

```python
from aican.orchestrator.bus_client import BusClient

class BusMonitor:
    def __init__(self):
        self.bus = BusClient()

    async def get_metrics(self):
        """
        Analyze bus health.
        """
        messages = await self.bus._read_new_messages()

        return {
            "total_messages": len(messages),
            "messages_by_priority": self._count_by_priority(messages),
            "messages_by_agent": self._count_by_agent(messages),
            "average_response_time": self._calc_avg_response_time(messages)
        }
```

### Prometheus Metrics

```python
from prometheus_client import Counter, Histogram

bus_messages_total = Counter(
    "bus_messages_total",
    "Total bus messages posted",
    ["from_agent", "to_agent", "priority"]
)

bus_response_time = Histogram(
    "bus_response_time_seconds",
    "Time to receive bus response",
    ["agent"]
)
```

---

## Testing Bus Integration

### Unit Tests

```python
# tests/test_bus_client.py

import pytest
from aican.orchestrator.bus_client import BusClient

@pytest.mark.asyncio
async def test_post_message():
    bus = BusClient(bus_path="/tmp/test_bus.jsonl")

    message = await bus.post_message(
        from_agent="CC",
        to="code_agent",
        priority="P2",
        msg_type="COORDINATION",
        correlation_id="test-001",
        payload={"action": "test"}
    )

    assert message["correlation_id"] == "test-001"
    assert message["from"] == "CC"

@pytest.mark.asyncio
async def test_wait_for_response():
    bus = BusClient(bus_path="/tmp/test_bus.jsonl")

    # Post message
    await bus.post_message(
        from_agent="CC",
        to="agent",
        priority="P2",
        msg_type="COORDINATION",
        correlation_id="test-002",
        payload={}
    )

    # Simulate agent response (separate task)
    asyncio.create_task(
        bus.post_message(
            from_agent="agent",
            to="CC",
            priority="P2",
            msg_type="STATUS",
            correlation_id="test-002",
            payload={"status": "done"}
        )
    )

    # Wait for response
    response = await bus.wait_for_response(
        correlation_id="test-002",
        timeout=5.0
    )

    assert response is not None
    assert response["payload"]["status"] == "done"
```

---

## Migration Checklist

- [x] Phase 1: Create BusClient adapter
- [ ] Phase 2A: Add `execute_via_bus()` to orchestrator
- [ ] Phase 2B: Add bus listeners to agents
- [ ] Phase 3A: Create BusMonitor class
- [ ] Phase 3B: Add Prometheus metrics
- [ ] Testing: Unit tests for BusClient
- [ ] Testing: Integration tests for bus flow
- [ ] Documentation: Update architecture diagrams
- [ ] Rollout: Canary deployment with 5% traffic
- [ ] Monitor: 2 weeks observation period
- [ ] Deprecate: Remove direct calls after validation

---

## Industry Alignment

| Company | Pattern | Status |
|---------|---------|--------|
| **Google ADK** | A2A protocol, event-driven | 🟡 BusClient ready |
| **AWS** | EventBridge routing | 🟡 BusClient ready |
| **Microsoft** | AutoGen actor model, async messages | 🟡 BusClient ready |
| **Salesforce** | MCP + A2A protocols | 🟡 BusClient ready |

**Current Status:** Bus client adapter created, ready for orchestrator integration.

**Next Step:** Add `execute_via_bus()` method to `AiCanOrchestrator` (4 hours work).

---

**Questions?** File issue or see SOP v25.1 § IV (Communication Protocol)
