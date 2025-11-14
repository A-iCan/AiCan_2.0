# AiCan L2 Agents - Schema v3 Messaging System

## Overview

This directory contains the schema v3 Pydantic models and bus reader for the AiCan L2 agent messaging system. The system provides strict validation, backward compatibility with legacy messages, and structured error logging.

## Components

### 1. Schema v3 Models (`schema_v3.py`)

Pydantic models for four message kinds:
- **DIRECTIVE**: Instructions from one agent to another
- **REPLY**: Responses to previous messages
- **STATUS**: Status updates and health checks
- **MESSAGE**: General purpose messages

#### Required Fields (All Message Types)

All schema v3 messages must include:
- `schema`: Must be `"v3"`
- `kind`: Message type (MESSAGE, DIRECTIVE, REPLY, STATUS)
- `correlation_id`: Unique ID for tracking related messages
- `idempotency_key`: Unique key to prevent duplicate processing
- `from`: Source agent identifier
- `to`: Target agent(s) - string, list, or "ALL"
- `priority`: Message priority (critical, high, medium, low, P0-P3)
- `pointers`: List of reference URLs/paths (can be empty)

#### Message-Specific Fields

**DIRECTIVE:**
- `summary` (required): Brief description
- `details` (optional): Dict with goals, acceptance criteria, etc.

**REPLY:**
- `in_reply_to` (required): correlation_id of original message
- `status` (required): Reply status (ACK, COMPLETE, etc.)
- `content` (optional): Reply details

**STATUS:**
- `status` (required): Status value (HEALTHY, DEGRADED, etc.)
- `details` (optional): Status details and metrics

**MESSAGE:**
- `content` (optional): Message content dict

### 2. Bus Reader (`bus_reader.py`)

Reads and validates messages from the message bus JSONL file.

#### Features

- **Strict Validation**: Validates all messages against Pydantic schema
- **Error Logging**: Structured error logs for invalid messages
- **Backward Compatibility**: Reads and converts legacy messages
- **Filtering**: By correlation_id, kind, or agent
- **Statistics**: Tracks valid/invalid message counts

#### Basic Usage

```python
from src.agents.bus_reader import BusReader, read_bus
from src.agents.schema_v3 import MessageKind

# Create reader
reader = BusReader("/path/to/message_bus.jsonl", strict=False)

# Read all valid messages
messages = list(reader.read_all(skip_invalid=True))

# Filter by correlation_id
filtered = reader.read_by_correlation_id("test-001")

# Filter by message kind
directives = reader.read_by_kind(MessageKind.DIRECTIVE)

# Filter for specific agent
my_messages = reader.read_for_agent("CC")

# Get latest N messages
latest = reader.get_latest(n=10)

# Get statistics
stats = reader.get_stats()
# Returns: {'total_read': 100, 'valid_v3': 80, 'valid_legacy': 15, 'invalid': 5}
```

#### Convenience Function

```python
from src.agents.bus_reader import read_bus

# Read all messages
messages = read_bus("/path/to/bus.jsonl")

# With filters
messages = read_bus(
    "/path/to/bus.jsonl",
    correlation_id="task-001",
    skip_invalid=True,
    convert_legacy=True
)
```

### 3. Legacy Message Support

The system supports backward compatibility with pre-v3 messages:

```python
from src.agents.schema_v3 import LegacyMessage

# Legacy message format
legacy_data = {
    "from": "CC",
    "to": "ALL",
    "priority": "P0",
    "type": "STATUS",  # Old field
    "ts": "2025-11-14T10:00:00Z",
    "correlation_id": "legacy-001",
    "payload": {"status": "HEALTHY"}
}

# Parse legacy message
legacy_msg = LegacyMessage(**legacy_data)

# Convert to v3
v3_msg = legacy_msg.to_v3()
# Returns StatusMessage with schema='v3', kind='STATUS'
```

#### Legacy Type Mapping

| Legacy `type` | v3 `kind` |
|--------------|-----------|
| STATUS | STATUS |
| COORDINATION | DIRECTIVE |
| ASSESSMENT | MESSAGE |
| TELEMETRY | STATUS |

## Examples

### Creating Messages

```python
from src.agents.schema_v3 import DirectiveMessage, ReplyMessage, StatusMessage, Priority

# Create DIRECTIVE
directive = DirectiveMessage(
    schema="v3",
    kind="DIRECTIVE",
    correlation_id="task-001",
    idempotency_key="task-001-v1",
    from_agent="CG",
    to=["CC", "CU"],
    priority=Priority.HIGH,
    summary="Implement schema v3 models",
    details={
        "goals": ["Define Pydantic models", "Add validation"],
        "acceptance": ["Unit tests pass", "Bus reader validates"]
    },
    pointers=["https://github.com/A-iCan/aican-l2-agents"]
)

# Create REPLY
reply = ReplyMessage(
    schema="v3",
    kind="REPLY",
    correlation_id="task-001-reply",
    idempotency_key="task-001-reply-v1",
    from_agent="CC",
    to="CG",
    priority=Priority.MEDIUM,
    in_reply_to="task-001",
    status="ACK",
    content={"message": "Task acknowledged and in progress"},
    pointers=[]
)

# Create STATUS
status = StatusMessage(
    schema="v3",
    kind="STATUS",
    correlation_id="health-check-001",
    idempotency_key="health-001",
    from_agent="CC",
    to="ALL",
    priority=Priority.LOW,
    status="HEALTHY",
    details={
        "cpu_percent": 45.2,
        "memory_percent": 60.1,
        "uptime_seconds": 3600
    },
    pointers=[]
)
```

### Validation

```python
from src.agents.schema_v3 import validate_message

# Validate message dict
data = {
    "schema": "v3",
    "kind": "STATUS",
    "from": "CC",
    "to": "ALL",
    "priority": "low",
    "correlation_id": "test-001",
    "idempotency_key": "key-001",
    "status": "HEALTHY",
    "pointers": []
}

is_valid, message, error = validate_message(data)

if is_valid:
    print(f"Valid message: {message.kind}")
else:
    print(f"Validation error: {error}")
```

## Testing

Comprehensive unit tests are provided in `tests/agents/`:

- `test_schema_v3.py`: Schema validation tests
  - Valid message construction
  - Invalid message rejection
  - Legacy message parsing and conversion

- `test_bus_reader.py`: Bus reader tests
  - Reading and filtering messages
  - Statistics tracking
  - Error handling

Run tests:
```bash
# Run all tests
python3 -m pytest tests/agents/ -v

# Run specific test file
python3 -m pytest tests/agents/test_schema_v3.py -v
```

## Error Handling

The bus reader provides structured error logging for invalid messages:

```python
# Invalid message in bus
{
    "schema": "v3",
    "kind": "DIRECTIVE",
    "from": "CG"
    # Missing required fields
}

# Logged error:
# bus_message_validation_failed
# line_number=42
# error="5 validation errors: correlation_id (Field required), ..."
# raw_data={...}
```

### Strict vs Non-Strict Mode

```python
# Strict mode: raises on invalid messages
reader = BusReader(bus_path, strict=True)
messages = list(reader.read_all(skip_invalid=False))
# Raises MessageValidationError on first invalid message

# Non-strict mode: logs and skips invalid messages
reader = BusReader(bus_path, strict=False)
messages = list(reader.read_all(skip_invalid=True))
# Returns only valid messages, logs errors for invalid ones
```

## Migration Guide

### From Legacy to v3

When migrating existing code:

1. **Reading messages**: Use BusReader with `convert_legacy=True`
   ```python
   messages = reader.read_all(convert_legacy=True)
   # All messages returned as v3 format
   ```

2. **Writing messages**: Use new schema v3 models
   ```python
   # Old way
   message = {
       "type": "STATUS",
       "payload": {"status": "HEALTHY"}
   }

   # New way
   message = StatusMessage(
       schema="v3",
       kind="STATUS",
       status="HEALTHY",
       ...  # required fields
   )
   ```

3. **Field mappings**:
   - `type` → `kind`
   - Add `schema="v3"`
   - Add `idempotency_key`
   - `payload` → type-specific fields (content, details, etc.)

## Architecture

```
src/agents/
├── __init__.py
├── schema_v3.py           # Pydantic models
├── bus_reader.py          # Message bus reader
└── README.md             # This file

tests/agents/
├── __init__.py
├── test_schema_v3.py     # Schema tests
└── test_bus_reader.py    # Reader tests
```

## License

Part of the AiCan 2.0 project.
