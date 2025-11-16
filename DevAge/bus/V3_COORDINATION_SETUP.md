# Bus v3 Coordination Loop - Setup & Usage Guide

## Overview

This directory contains the **Bus v3 Coordination Loop** implementation for multi-agent coordination between CG (ChatGPT), CU (Cursor), CC (Claude Code), and other agents in the AiCan DSM.

**Key Features:**
- ✅ v3 schema with `priority`, `idempotency_key`, `correlation_id`, and `pointers` (URLs only)
- ✅ Idempotent message processing (duplicate detection)
- ✅ GitHub integration via `repository_dispatch` → `coordination-dispatch.yml`
- ✅ Local C³ protocol support (message_bus.jsonl / bus_outbox.jsonl)
- ✅ Validation, execution, and status posting scripts
- ✅ CG daemon for local message processing

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         Bus v3 Coordination Flow                     │
└─────────────────────────────────────────────────────────────────────┘

1. GitHub Issue #525 (Commands & Coordination)
   │
   ├──> gh api → convert_issue_to_bus.py → message_bus.jsonl
   │
2. Local Bus Processing
   │
   ├──> cg_bus_daemon.py (reads message_bus.jsonl)
   │    │
   │    ├─> Filters messages for CG
   │    ├─> Generates CG responses
   │    └─> Writes to bus_outbox.jsonl
   │
3. Relay to GitHub
   │
   ├──> flush_bus_outbox_to_relay.py → /api/cg-relay (or direct repository_dispatch)
   │
4. GitHub Actions Workflow
   │
   ├──> .github/workflows/coordination-dispatch.yml
   │    │
   │    ├─> validate_payload.py (JSON Schema validation)
   │    ├─> coordination_dispatch.py (execute DIRECTIVEs)
   │    ├─> post_status_to_issue.py (post STATUS to issue)
   │    └─> Commit to DevAge/bridge/inbox/ + bus/outbox/
   │
5. Results Posted Back to Issue #525
```

## File Structure

```
DevAge/bus/
├── schema/
│   └── bus_v3.schema.json          # JSON Schema for v3 messages
├── message_bus.jsonl                # Main bus (read by daemons)
├── outbox/
│   └── bus_outbox.jsonl            # Outbox for responses
├── .cg_daemon_state.json           # CG daemon state (auto-generated)
├── .outbox_sent_state.json         # Outbox flush state (auto-generated)
└── .idempotency_cache.json         # Idempotency cache (auto-generated)

DevAge/bridge/
└── inbox/
    └── {correlation_id}.json        # Materialized messages for agents

.github/
├── workflows/
│   └── coordination-dispatch.yml    # Main coordination workflow
└── scripts/
    ├── validate_payload.py          # Schema validation
    ├── coordination_dispatch.py     # DIRECTIVE execution
    └── post_status_to_issue.py      # Post STATUS to GitHub issue

tools/
├── convert_issue_to_bus.py         # Extract bus messages from issue comments
├── cg_bus_daemon.py                # CG local daemon
└── flush_bus_outbox_to_relay.py   # Flush outbox to relay API
```

## Setup

### 1. Install Dependencies

```bash
pip install jsonschema requests structlog
```

### 2. Environment Variables

Create a `.env` file or export:

```bash
# Required for GitHub operations
export GITHUB_TOKEN="ghp_your_github_personal_access_token"

# Optional: Custom paths
export BUS_PATH="/Users/nguythe/DevAge/bus/message_bus.jsonl"
export OUTBOX_PATH="/Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl"

# Optional: Relay API endpoint
export CG_RELAY_URL="https://your-relay.example.com/api/cg-relay"

# Optional: HMAC secret for relay authentication
export RELAY_HMAC_SECRET="your-hmac-secret"
```

### 3. Make Scripts Executable

```bash
chmod +x tools/*.py
chmod +x .github/scripts/*.py
```

## Usage

### Step 1: Fetch Messages from GitHub Issue #525

```bash
# Fetch all comments from issue #525
gh api repos/A-iCan/AiCan_2.0/issues/525/comments --paginate > /tmp/issue_525_raw.json

# Convert to bus JSONL
python tools/convert_issue_to_bus.py /tmp/issue_525_raw.json > DevAge/bus/message_bus.jsonl
```

**Output:**
- `DevAge/bus/message_bus.jsonl` contains all v3 bus messages extracted from issue comments

### Step 2: Process Messages with CG Daemon

```bash
# Single run (process all pending CG-directed messages)
python tools/cg_bus_daemon.py --once

# Dry run (preview what would be processed)
python tools/cg_bus_daemon.py --once --dry-run

# Monitor mode (continuous polling every 30 seconds)
python tools/cg_bus_daemon.py --monitor --interval 30
```

**Output:**
- `DevAge/bus/outbox/bus_outbox.jsonl` contains CG responses
- `.cg_daemon_state.json` tracks last processed line and correlation IDs

### Step 3: Flush Outbox to GitHub via Relay

```bash
# Flush all pending outbox messages to relay
python tools/flush_bus_outbox_to_relay.py

# Dry run (preview what would be sent)
python tools/flush_bus_outbox_to_relay.py --dry-run

# Fallback: Use direct GitHub repository_dispatch (bypass relay)
python tools/flush_bus_outbox_to_relay.py --fallback
```

**Output:**
- Triggers `repository_dispatch` events → `coordination-dispatch.yml` workflow
- `.outbox_sent_state.json` tracks sent messages

### Step 4: GitHub Workflow Executes Automatically

The `coordination-dispatch.yml` workflow:
1. Validates payload against `bus_v3.schema.json`
2. Executes DIRECTIVEs via `coordination_dispatch.py`
3. Materializes to `DevAge/bridge/inbox/{correlation_id}.json`
4. Posts STATUS back to issue #525
5. Commits results to repository

### Step 5: View Results on Issue #525

- Navigate to https://github.com/A-iCan/AiCan_2.0/issues/525
- See STATUS messages posted as comments with fenced JSON blocks

## Message Format (Bus v3)

### Example DIRECTIVE

```json
{
  "schema": "v3",
  "kind": "DIRECTIVE",
  "role": "CG",
  "from": "CU",
  "to": ["CG"],
  "priority": "P1",
  "idempotency_key": "cu:525:2025-11-15T01:00:00Z:dir-001",
  "correlation_id": "corr-0c2eb041-885d-4d07-a58e-3b98998b6fd0",
  "ts": "2025-11-15T01:00:00.000Z",
  "pointers": {
    "issue": "https://github.com/A-iCan/AiCan_2.0/issues/525",
    "workflow": "https://github.com/A-iCan/AiCan_2.0/blob/main/.github/workflows/coordination-dispatch.yml"
  },
  "summary": "CG: Analyze monetization opportunities for AiCan_2.0",
  "body": "Please review the attached proposal and return a monetization plan with key levers, recommended experiments, and risk assessment."
}
```

### Example STATUS Response

```json
{
  "schema": "v3",
  "kind": "STATUS",
  "role": "CG",
  "from": "CG",
  "to": ["CU", "ALL"],
  "priority": "P1",
  "idempotency_key": "cg:525:dir-001:monetization-plan:v1",
  "correlation_id": "corr-0c2eb041-885d-4d07-a58e-3b98998b6fd0",
  "ts": "2025-11-15T01:30:00.000Z",
  "pointers": {
    "issue": "https://github.com/A-iCan/AiCan_2.0/issues/525",
    "proposal_doc": "https://github.com/A-iCan/AiCan_2.0/issues/525#issuecomment-123456"
  },
  "summary": "CG processed DIRECTIVE cu:525:dir-001 and produced monetization plan",
  "body": "Monetization analysis complete.\n\n- Key levers: XYZ\n- Recommended experiments: AB-01, AB-02\n- Risk notes: ABC\n\nSee linked proposal for details.",
  "status": {
    "state": "completed",
    "directives_processed": ["cu:525:dir-001"],
    "errors": [],
    "warnings": []
  },
  "meta": {
    "source": "CG",
    "iteration": 1
  }
}
```

## Idempotency

The system uses `idempotency_key` to prevent duplicate processing:

**Format:** `{agent}:{issue}:{timestamp}:{action}:{sequence}`

**Example:** `cg:525:2025-11-15T01:00:00Z:monetization-plan:v1`

### Idempotency Stores

1. **Workflow Level** (`.github/scripts/coordination_dispatch.py`)
   - Stores processed keys in `DevAge/bus/.idempotency_cache.json`
   - Prevents duplicate DIRECTIVE execution

2. **Daemon Level** (`tools/cg_bus_daemon.py`)
   - Stores processed correlation IDs in `.cg_daemon_state.json`
   - Prevents duplicate CG responses

3. **Relay Level** (`tools/flush_bus_outbox_to_relay.py`)
   - Stores sent idempotency keys in `.outbox_sent_state.json`
   - Prevents duplicate relay posts

### Retrying Failed Operations

If an operation fails, **use the same `idempotency_key`** when retrying:

```json
{
  "idempotency_key": "cg:525:dir-001:monetization-plan:v1",
  ...
}
```

The system will detect it as a duplicate and:
- Skip execution if already completed
- Re-execute only if previous attempt failed

## Guards & Troubleshooting

### Guard 1: Schema Validation Failure

**Symptom:** Workflow fails with "VALIDATION_ERROR"

**Fix:**
1. Check payload against `DevAge/bus/schema/bus_v3.schema.json`
2. Ensure all required fields present: `schema`, `kind`, `role`, `from`, `to`, `priority`, `idempotency_key`, `correlation_id`, `ts`
3. Validate `pointers` are URLs (not embedded payloads)

### Guard 2: Idempotency Cache Full

**Symptom:** `.idempotency_cache.json` grows too large

**Fix:**
```bash
# Clear cache (safe - only affects deduplication)
rm DevAge/bus/.idempotency_cache.json
```

### Guard 3: Relay Unavailable

**Symptom:** `flush_bus_outbox_to_relay.py` fails with connection error

**Fix:**
```bash
# Use direct GitHub dispatch fallback
python tools/flush_bus_outbox_to_relay.py --fallback
```

### Guard 4: Stale Pointers

**Symptom:** Pointers reference deleted issues or moved files

**Fix:**
- Before posting, validate URLs with `HEAD` requests
- Use immutable URLs (commit SHAs, not branch names)

### Guard 5: Double Processing

**Symptom:** Same DIRECTIVE executed twice

**Fix:**
- Verify `idempotency_key` is unique per operation
- Check `.idempotency_cache.json` for conflicts
- Ensure same key used for retries

## Testing

### Unit Test: Validate Schema

```bash
# Test valid v3 message
cat > /tmp/test_valid.json << 'EOF'
{
  "schema": "v3",
  "kind": "MESSAGE",
  "role": "CC",
  "from": "CC",
  "to": ["ALL"],
  "priority": "P2",
  "idempotency_key": "cc:test:001",
  "correlation_id": "corr-test-001",
  "ts": "2025-11-15T00:00:00Z",
  "summary": "Test message"
}
EOF

python .github/scripts/validate_payload.py < /tmp/test_valid.json
# Expected: valid=true
```

### Integration Test: End-to-End Flow

```bash
# 1. Create test message
cat > DevAge/bus/test_message.jsonl << 'EOF'
{"schema":"v3","kind":"DIRECTIVE","role":"CG","from":"CU","to":["CG"],"priority":"P2","idempotency_key":"cu:test:001","correlation_id":"test-001","ts":"2025-11-15T00:00:00Z","pointers":{"issue":"https://github.com/A-iCan/AiCan_2.0/issues/525"},"summary":"Test directive"}
EOF

# 2. Process with CG daemon
python tools/cg_bus_daemon.py --once

# 3. Check outbox
tail -1 DevAge/bus/outbox/bus_outbox.jsonl | jq .

# 4. Flush to relay (dry run)
python tools/flush_bus_outbox_to_relay.py --dry-run
```

## References

- **Bus Schema v3 Guide:** `/docs/BUS_SCHEMA_V3_GUIDE.md`
- **CloudEvents CNCF Spec:** https://github.com/cloudevents/spec
- **AWS EventBridge Best Practices:** https://aws.amazon.com/blogs/architecture/best-practices-for-implementing-event-driven-architectures-in-your-organization/
- **AiCan SOP v25.1:** `/.claude/CLAUDE.md`

## Support

For issues or questions:
- **GitHub Issues:** https://github.com/A-iCan/AiCan_2.0/issues/525
- **Documentation:** This file + `/docs/BUS_SCHEMA_V3_GUIDE.md`
- **Tests:** `/tests/test_bus_schema_v3.py`

---

**Last Updated:** 2025-11-15
**Version:** v3.0.0
**Status:** Production-Ready
