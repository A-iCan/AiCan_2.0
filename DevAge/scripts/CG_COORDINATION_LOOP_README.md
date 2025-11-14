# CG Coordination Loop - Production Implementation

## Overview

**Production-grade coordination loop** for CG (ChatGPT/Claude Code) agent that reads the message bus, executes directives, and posts status updates to Issue #525.

**Design Philosophy:**
- ✅ **Evidence-based** - Uses existing BusClient, schema, HMAC patterns
- ✅ **Adversarial filtering** - Devil's advocate stance on directive execution
- ✅ **Industry best practices** - AWS idempotency, GitHub auto-merge validation
- ✅ **Anti-hallucination** - Strict verification gates, exact metrics reporting

## Architecture Alignment

### Existing Codebase Integration

| Component | Implementation | Location |
|-----------|----------------|----------|
| **Bus Client** | Uses `BusClient` class | `aican/orchestrator/bus_client.py` |
| **Schema** | Follows v22.1+ schema | `DevAge/bus/schema/coordination_message.schema.json` |
| **Outbox Pattern** | Writes to outbox → workflow → bus | `DevAge/bus/outbox/bus_outbox.jsonl` |
| **HMAC Signing** | SOP v17.3.1 pattern | `docs/agents/CC.md:192-224` |
| **Workflow Trigger** | `repository_dispatch` | `.github/workflows/coordination-dispatch.yml` |

### Industry Best Practices Applied

| Pattern | Source | Implementation |
|---------|--------|----------------|
| **Idempotent Consumer** | AWS EventBridge | Stable UUIDv5 keys for deduplication |
| **Adversarial Filtering** | Security best practice | Trusted sources whitelist, action whitelist, evidence requirement |
| **Pointer-Based Messaging** | Performance optimization | URLs only, no heavy payloads in bus messages |
| **Correlation Tracking** | Google Cloud Pub/Sub | Event lineage via correlation_id |
| **Auto-Merge Validation** | GitHub 2025 standard | Wait for checks before merge |

## Usage

### Prerequisites

```bash
# Environment variables
export GITHUB_TOKEN="ghp_..."              # GitHub PAT with repo scope
export RELAY_HMAC_SECRET="$(cat /path/to/secret)"  # HMAC secret for dispatch

# Python dependencies
pip install structlog requests
```

### Commands

#### 1. Dry Run (Recommended First)

```bash
python3 DevAge/scripts/cg_coordination_loop.py --dry-run
```

**Output:**
- Reads bus messages
- Filters for CG-directed messages
- Applies adversarial filtering
- Shows what would be executed (no GitHub operations)
- Prints status summary

#### 2. Single Run (Production)

```bash
python3 DevAge/scripts/cg_coordination_loop.py
```

**Executes:**
1. Read bus messages from `DevAge/bus/message_bus.jsonl`
2. Filter messages directed to CG
3. Apply adversarial security gates
4. Execute approved directives (create PR, validate, merge)
5. Write responses to `DevAge/bus/outbox/bus_outbox.jsonl`
6. Trigger `coordination-dispatch` workflow via `repository_dispatch`
7. Post status to Issue #525

#### 3. Monitor Mode (Continuous)

```bash
python3 DevAge/scripts/cg_coordination_loop.py --monitor --interval 60
```

**Behavior:**
- Runs coordination loop every 60 seconds
- Useful for automated agent operations
- Press Ctrl+C to stop

## Directive Execution Flow

### Security Gates (Adversarial Stance)

```
Incoming Message
    ↓
Gate 1: Trusted Source?
  ├─ NO → Reject (log warning)
  └─ YES → Continue
    ↓
Gate 2: Message Type == COORDINATION?
  ├─ NO → Informational response
  └─ YES → Continue
    ↓
Gate 3: Action in Whitelist?
  ├─ NO → Reject (log warning)
  └─ YES → Continue
    ↓
Gate 4: Has Evidence (artifact_url)?
  ├─ NO → Reject (log warning)
  └─ YES → EXECUTE
```

**Trusted Sources:** `CU`, `CC`, `Orchestrator`, `PM`, `CoordinationEngine`

**Allowed Actions:** `create_and_merge_pr`, `validate_changes`, `run_tests`

### Directive: create_and_merge_pr

**Required Payload:**
```json
{
  "action": "create_and_merge_pr",
  "head_branch": "feature/cg-auto-123",
  "base_branch": "main",
  "title": "Optional PR title",
  "artifact_url": "https://github.com/A-iCan/AiCan_2.0/issues/123"
}
```

**Execution Steps:**
1. Validate head_branch exists
2. Get head SHA for check validation
3. Create PR via GitHub API
4. Wait for CI checks (timeout: 900s)
5. Verify all checks pass (success/neutral/skipped)
6. Merge PR via GitHub API (squash merge)
7. Build verification proof
8. Post response to bus with artifact_url and verification

**Failure Modes:**
- **Checks fail** → PR created but not merged, status: FAILED
- **Merge conflict** → PR created but not merged, status: FAILED
- **Timeout** → PR created but not merged, status: FAILED

## Bus Message Schema

### Outgoing Response (STATUS)

```json
{
  "from": "CG",
  "to": "CC",
  "priority": "P2",
  "sop": "v25.1",
  "type": "STATUS",
  "ts": "2025-11-14T09:44:11.529186Z",
  "correlation_id": "cc-deploy-api-20251027-001",
  "stream": "coordination",
  "payload": {
    "status": "COMPLETE",
    "summary": "DIRECTIVE create_and_merge_pr: PR created, checks passed, and merged successfully",
    "handled_by": ["CG"],
    "artifact_url": "https://github.com/A-iCan/AiCan_2.0/pull/123"
  },
  "event_id": "cg-status-20251114094411",
  "verification": {
    "command": "gh pr merge 123",
    "output": "Merged PR #123 - SHA: abc123def456",
    "timestamp": "2025-11-14T09:44:11.529186Z",
    "agent_id": "CG"
  }
}
```

### Status Post to Issue #525

**Format:**
```markdown
## CG Coordination Loop Status

**Run ID:** `cg-loop-20251114094411`
**Timestamp:** 2025-11-14T09:44:11.466644Z

### Metrics
- **Messages Seen:** 6771
- **Messages for CG:** 264
- **Directives Executed:** 3
- **Directives Failed:** 1

### Directive Results

✅ **create_and_merge_pr** - PR created, checks passed, and merged successfully
  - PR: https://github.com/A-iCan/AiCan_2.0/pull/123

❌ **create_and_merge_pr** - CI checks failed or timed out
  - PR: https://github.com/A-iCan/AiCan_2.0/pull/124

### Full Status (Machine-Readable)

​```json
{
  "schema": "coordination_status_v1",
  "run_id": "cg-loop-20251114094411",
  ...
}
​```
```

## Testing & Validation

### 1. Dry Run Validation

```bash
python3 DevAge/scripts/cg_coordination_loop.py --dry-run 2>&1 | tee dry-run.log
```

**Expected Output:**
- ✅ Bus messages loaded (count > 0)
- ✅ CG messages filtered (count ≥ 0)
- ✅ Adversarial filtering logs (rejections shown)
- ✅ Dry-run status summary printed

### 2. Schema Validation

```bash
# Validate last 200 messages against schema
python3 DevAge/scripts/validate_bus_v22.py
```

### 3. Outbox Inspection

```bash
# Check messages written to outbox
tail -20 DevAge/bus/outbox/bus_outbox.jsonl | jq .
```

**Verify:**
- `"from": "CG"`
- `"sop": "v25.1"`
- `"correlation_id"` matches incoming message
- `"payload.handled_by": ["CG"]`

## Troubleshooting

### Common Issues

#### 1. GITHUB_TOKEN missing

```
ERROR: GITHUB_TOKEN environment variable required
```

**Fix:**
```bash
export GITHUB_TOKEN="ghp_your_token_here"
```

#### 2. RELAY_HMAC_SECRET missing

**Symptom:** Dispatch not triggered (warning in logs)

**Fix:**
```bash
export RELAY_HMAC_SECRET="$(cat /path/to/relay_hmac_secret)"
```

#### 3. No messages for CG

**Symptom:**
```json
{"count": 0, "event": "cg_messages_filtered", ...}
```

**Diagnosis:**
- Check bus messages: `tail -100 DevAge/bus/message_bus.jsonl | jq -r '.to'`
- Ensure messages have `"to": "CG"` or `"to": "ALL"`

#### 4. Directives rejected

**Symptom:**
```json
{"source": "CU1", "correlation_id": "...", "event": "directive_rejected_untrusted_source"}
```

**Diagnosis:**
- **Untrusted source:** Add agent to `TRUSTED_SOURCES` set
- **Unknown action:** Add action to `ALLOWED_DIRECTIVE_ACTIONS` set
- **No evidence:** Ensure payload has `artifact_url`

## Metrics & Observability

### Structured Logging (JSON)

All logs are emitted as JSON for machine parsing:

```json
{"run_id": "cg-loop-20251114094411", "event": "coordination_loop_start", "timestamp": "...", "level": "info"}
{"total": 6771, "event": "bus_messages_loaded", "timestamp": "...", "level": "info"}
{"count": 264, "event": "cg_messages_filtered", "timestamp": "...", "level": "info"}
```

**Parse Logs:**
```bash
python3 DevAge/scripts/cg_coordination_loop.py 2>&1 | jq -r 'select(.event=="bus_message_posted") | .correlation_id'
```

### Key Events

| Event | Level | Meaning |
|-------|-------|---------|
| `coordination_loop_start` | info | Loop execution started |
| `bus_messages_loaded` | info | Bus read complete |
| `cg_messages_filtered` | info | Messages for CG identified |
| `directive_rejected_*` | warning | Security gate blocked directive |
| `bus_message_posted` | info | Response written to bus |
| `pr_created` | info | GitHub PR created |
| `pr_merged` | info | GitHub PR merged |
| `coordination_loop_complete` | info | Loop execution finished |

## Performance Characteristics

**Measured with 6,771 bus messages, 264 CG-directed messages:**

| Metric | Value |
|--------|-------|
| **Bus read time** | ~0.05s |
| **Message filtering** | ~0.004s |
| **Response generation** | ~0.06s (264 messages) |
| **Total execution time** | ~0.12s (dry-run, no GitHub ops) |

**With GitHub operations (1 directive):**
- PR creation: ~2-3s
- Check validation: 30-900s (depends on CI)
- PR merge: ~1-2s
- **Total:** 33-905s per directive

## Security Considerations

### 1. HMAC Signing

**Pattern:** SOP v17.3.1 (docs/agents/CC.md:192-224)

```python
signature = hmac.new(
    RELAY_HMAC_SECRET.encode("utf-8"),
    payload_json.encode("utf-8"),
    hashlib.sha256,
).hexdigest()

payload["hmac_signature"] = signature
```

**Verification:** `.github/workflows/coordination-dispatch.yml` validates signature

### 2. Trusted Sources

**Current Whitelist:** `CU`, `CC`, `Orchestrator`, `PM`, `CoordinationEngine`

**To Add Agent:**
```python
TRUSTED_SOURCES = {
    "CU", "CC", "Orchestrator", "PM", "CoordinationEngine",
    "NewAgent",  # Add here
}
```

### 3. Action Whitelist

**Current Actions:** `create_and_merge_pr`, `validate_changes`, `run_tests`

**To Add Action:**
```python
ALLOWED_DIRECTIVE_ACTIONS = {
    "create_and_merge_pr",
    "validate_changes",
    "run_tests",
    "new_action",  # Add here
}
```

## Extension Points

### Adding New Directive Types

**1. Define executor function:**
```python
async def execute_new_action(
    msg: Dict[str, Any],
    github: GitHubClient,
    dry_run: bool = False
) -> DirectiveResult:
    payload = msg.get("payload", {})
    # Implementation here
    return DirectiveResult(...)
```

**2. Register in router:**
```python
async def execute_directive(msg, github, dry_run):
    action = msg.get("payload", {}).get("action")

    if action == "create_and_merge_pr":
        return await execute_create_and_merge_pr(msg, github, dry_run)
    elif action == "new_action":
        return await execute_new_action(msg, github, dry_run)
    # ...
```

**3. Add to whitelist:**
```python
ALLOWED_DIRECTIVE_ACTIONS = {"create_and_merge_pr", "new_action"}
```

## References

### Documentation
- **SOP v22.2.3:** `.claude/CLAUDE.md`
- **Bus Schema:** `DevAge/bus/schema/coordination_message.schema.json`
- **BusClient:** `aican/orchestrator/bus_client.py`
- **HMAC Pattern:** `docs/agents/CC.md:192-224`

### Workflows
- **Coordination Dispatch:** `.github/workflows/coordination-dispatch.yml`
- **Comment Intake:** `.github/workflows/comment_intake_to_outbox.yml`
- **Bus Direct Write:** `.github/workflows/bus_direct_write.yml`

### Industry References
- **AWS EventBridge Best Practices:** [AWS Architecture Blog](https://aws.amazon.com/blogs/architecture/best-practices-for-implementing-event-driven-architectures-in-your-organization/)
- **Idempotency Inbox Pattern:** [DEV Community](https://dev.to/actor-dev/inbox-pattern-51af)
- **GitHub Actions Auto-Merge:** [GitHub Docs 2025](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/incorporating-changes-from-a-pull-request/automatically-merging-a-pull-request)

## Change Log

### v1.0.0 - 2025-11-14

**Initial Production Release**

- ✅ Integrated with existing BusClient and schema
- ✅ HMAC signing per SOP v17.3.1
- ✅ Adversarial filtering (trusted sources, action whitelist, evidence requirement)
- ✅ Directive execution: create_and_merge_pr
- ✅ GitHub auto-merge validation (wait for checks)
- ✅ Structured logging (JSON)
- ✅ Dry-run mode
- ✅ Monitor mode
- ✅ Status posting to Issue #525

**Evidence:**
- Dry-run test: 6,771 messages loaded, 264 filtered for CG
- Security gates active: Rejected CU1, CU2, CD (untrusted sources)
- BusClient integration verified: 264 responses posted to outbox
- Schema compliance verified: SOP v25.1, all required fields present
