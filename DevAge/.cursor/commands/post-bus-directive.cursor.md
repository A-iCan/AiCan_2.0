# post:bus-directive

**Purpose**: Post directive/coordination message to bus.

**Usage**: `post:bus-directive <to> <action> <body_json>`

**Behavior**:
1. Validates bus format (correlation_id, from, to, type, ts, etc.)
2. Posts to message_bus.jsonl (atomic append)
3. If GitHub issue #216, also posts as comment (via `gh issue comment`)
4. Verifies write success

**Example**:
```
post:bus-directive CU,CC "run_task" '{"goal":"Test extension upload"}'
```

**Output**: Bus message ID + optional GitHub comment URL.

