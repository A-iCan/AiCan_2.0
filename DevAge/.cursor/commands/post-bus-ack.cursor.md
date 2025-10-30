# post:bus-ack

**Purpose**: Post acknowledgment message to coordination bus.

**Usage**: `post:bus-ack <correlation_id> <message>`

**Behavior**:
1. Reads latest 20 bus messages
2. Posts ACK with correlation_id linking to directive
3. Uses `cc_bus_append.sh` or direct JSONL append
4. Verifies message written (<5min freshness)

**Example**:
```
post:bus-ack cg-cursor20-bind-20251029 "CU ACK: Binding Multi-Agents to SOP v23"
```

**Output**: Message ID + bus location (message_bus.jsonl line number).

