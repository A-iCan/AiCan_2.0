# SOP v18: Verifiable Action Protocol (VAP)

> **📋 Referenced by SOP v22 (Canonical)**  
> This protocol remains **active and authoritative** for execution logging and audit trail.  
> See [SOP v22 Unified AgentOps Protocol](./SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md) for integration with Subagent execution (Phase 3).

**Version:** 18.0  
**Effective:** 2025-10-26  
**Authority:** Multi-Agent Coordination Team  
**Purpose:** Enforce verifiable execution and audit trail for all agent actions

---

## §1. Overview

The Verifiable Action Protocol (VAP) extends SOP v13/v14 with mandatory execution logging to create an immutable audit trail of all agent operations. Every significant command execution must generate a Verifiable Action Record (VAR) to the var_bus.

### Rationale

- **Accountability:** Every action is traceable to an agent and correlation
- **Reproducibility:** Complete execution context enables debugging
- **Security:** Audit trail prevents unauthorized operations
- **Compliance:** Meets enterprise governance requirements

---

## §2. Verifiable Action Record (VAR) Schema

All VARs written to `DevAge/bus/var_bus.jsonl` must conform to this schema:

```json
{
  "agent_id": "string",
  "correlation_id": "string",
  "command": "string",
  "start_ts": "YYYY-MM-DDTHH:MM:SSZ",
  "end_ts": "YYYY-MM-DDTHH:MM:SSZ",
  "exit_code": number,
  "stdout": "string",
  "stderr": "string",
  "artifacts": ["string"]
}
```

### Field Definitions

| Field | Type | Description | Example |
|-------|------|-------------|---------|
| `agent_id` | string | Executing agent identifier | `CU`, `CC`, `GH`, `CD`, `CG`, `GG` |
| `correlation_id` | string | Links to coordination message | `cu-feature-x-2025-10-26` |
| `command` | string | Full command executed | `npm run build` |
| `start_ts` | string | ISO 8601 start timestamp (UTC) | `2025-10-26T10:30:00Z` |
| `end_ts` | string | ISO 8601 end timestamp (UTC) | `2025-10-26T10:30:15Z` |
| `exit_code` | number | Process exit code | `0` (success), `1` (error) |
| `stdout` | string | Standard output (truncated to 10KB) | `Build successful` |
| `stderr` | string | Standard error (truncated to 10KB) | `Warning: deprecated API` |
| `artifacts` | array | Generated file paths or URLs | `["dist/bundle.js"]` |

---

## §3. Verifiable Execution Engine

### Implementation: `bin/run-and-log.sh`

A portable shell script that wraps command execution and generates VARs.

**Usage:**

```bash
# Set environment variables
export AGENT_ID="CU"
export CORRELATION_ID="cu-feature-x-2025-10-26"

# Execute command through engine
bin/run-and-log.sh npm run build
```

**Behavior:**

1. Reads `AGENT_ID` (default: `UNKNOWN`) and `CORRELATION_ID` (default: `none`)
2. Captures start timestamp
3. Executes command, capturing stdout, stderr, and exit code
4. Captures end timestamp
5. Generates VAR JSON record
6. Atomically appends to `DevAge/bus/var_bus.jsonl` using file locking
7. Exits with original command's exit code

**Safety:**

- Uses `flock` for atomic append operations
- Truncates output to 10KB to prevent bus bloat
- Preserves command exit codes for CI/CD compatibility
- Creates bus directory if missing

---

## §4. Integration with SOP v13/v14

### Coordination Pattern (Enhanced)

```
Read bus → Post COORDINATION → Execute with VAP → Post STATUS
                                      ↓
                              (Generates VARs)
```

### Mandatory VAP Usage

**Required for:**
- Build commands (`npm run build`, `make`, `cargo build`)
- Test execution (`npm test`, `pytest`, `go test`)
- Deployment commands (`vercel deploy`, `kubectl apply`)
- Critical operations (database migrations, config changes)

**Optional for:**
- Read-only commands (`ls`, `cat`, `git status`)
- IDE operations (file edits, saves)
- Interactive sessions (REPL, debugger)

---

## §5. Usage Examples

### Example 1: Build with Verification

```bash
export AGENT_ID="CU"
export CORRELATION_ID="cu-chrome-extension-build-2025-10-26"

bin/run-and-log.sh npm run build

# VAR generated:
# {
#   "agent_id": "CU",
#   "correlation_id": "cu-chrome-extension-build-2025-10-26",
#   "command": "npm run build",
#   "start_ts": "2025-10-26T10:30:00Z",
#   "end_ts": "2025-10-26T10:30:15Z",
#   "exit_code": 0,
#   "stdout": "Build successful\n\nChunks:\n  bundle.js 245KB",
#   "stderr": "",
#   "artifacts": []
# }
```

### Example 2: Test with Error Capture

```bash
export AGENT_ID="CC"
export CORRELATION_ID="cc-api-test-2025-10-26"

bin/run-and-log.sh npm test || echo "Tests failed but logged"

# VAR generated even on failure with exit_code: 1
```

### Example 3: Deployment Verification

```bash
export AGENT_ID="CC"
export CORRELATION_ID="cc-vercel-deploy-2025-10-26"

bin/run-and-log.sh vercel deploy --prod

# VAR includes deployment URL in stdout
```

---

## §6. Reading VARs

### Query All Actions for a Correlation

```bash
grep '"correlation_id": "cu-feature-x-2025-10-26"' \
  DevAge/bus/var_bus.jsonl | jq .
```

### Find Failed Commands

```bash
jq 'select(.exit_code != 0)' DevAge/bus/var_bus.jsonl
```

### Audit Agent Activity

```bash
jq 'select(.agent_id == "CC")' DevAge/bus/var_bus.jsonl | tail -10
```

---

## §7. Enforcement

### Quality Gates

- **P0 Operations:** VAP mandatory, CI fails without VAR
- **P1 Operations:** VAP recommended, warnings issued
- **P2/P3 Operations:** VAP optional

### CI/CD Integration

```yaml
# .github/workflows/verify-vap.yml
- name: Verify VAP Compliance
  run: |
    if ! grep -q "$CORRELATION_ID" DevAge/bus/var_bus.jsonl; then
      echo "ERROR: No VAR found for correlation $CORRELATION_ID"
      exit 1
    fi
```

### Audit Requirements

- VARs retained for 90 days minimum
- Monthly compliance reports to governance stream
- Anomaly detection for missing VARs on P0/P1 operations

---

## §8. Security Considerations

### Data Protection

- **Secrets:** Never log sensitive data (API keys, passwords, tokens)
- **PII:** Scrub personally identifiable information from output
- **Truncation:** Enforce 10KB limit on stdout/stderr

### Access Control

- VAR bus is append-only
- Read access restricted to coordination agents
- Tamper detection via correlation ID validation

---

## §9. Migration from SOP v14

### Backward Compatibility

- SOP v14 bus messages continue unchanged
- VARs are additive, not replacing STATUS messages
- Agents can adopt VAP incrementally

### Adoption Timeline

- **Week 1:** CC (Claude Code) - Infrastructure operations
- **Week 2:** CU (Cursor) - Build and test operations
- **Week 3:** GH (GitHub Copilot) - Deployment operations
- **Week 4:** Full enforcement on P0 operations

---

## §10. References

- **SOP v13:** Core operational procedures
- **SOP v14:** Bus communication schema
- **VAP Onboarding:** `DevAge/coordination/VAP_ONBOARDING.md`
- **Execution Engine:** `bin/run-and-log.sh`

---

## Changelog

### v18.0 (2025-10-26)
- Initial Verifiable Action Protocol specification
- Verifiable Execution Engine (`run-and-log.sh`)
- VAR schema and bus integration
- Enforcement guidelines and migration plan

---

**Maintained by:** Multi-Agent Coordination Team  
**Last Updated:** 2025-10-26  
**Status:** Active, production-ready
