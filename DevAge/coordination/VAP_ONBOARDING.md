# VAP Onboarding Guide

**Version:** 1.0  
**SOP:** v18.0  
**Target:** All Execution Agents (CU, CC, GH)

---

## Quick Start

The Verifiable Action Protocol (VAP) adds execution logging to your workflow. Follow these steps to adopt it.

---

## Step 1: Understand the Concept

**What is VAP?**
- A wrapper around command execution that creates audit logs
- Every command you run through `bin/run-and-log.sh` generates a Verifiable Action Record (VAR)
- VARs are appended to `DevAge/bus/var_bus.jsonl` for accountability and debugging

**Why use it?**
- Provides an immutable audit trail of operations
- Links actions to coordination messages via correlation_id
- Enables root cause analysis and debugging
- Required for P0 operations, recommended for P1

---

## Step 2: Set Environment Variables

Before executing commands through VAP, set your agent identity:

```bash
# Set once per session
export AGENT_ID="CU"  # or CC, GH, CD, CG, GG

# Set for each coordinated task
export CORRELATION_ID="cu-feature-name-2025-10-26"
```

**Tips:**
- `AGENT_ID` identifies who ran the command
- `CORRELATION_ID` links the action to your COORDINATION message on the bus
- Both have sensible defaults if omitted (`UNKNOWN` and `none`)

---

## Step 3: Run Commands Through the Engine

### Basic Usage

Replace direct command execution:

```bash
# Before (direct)
npm run build

# After (verifiable)
bin/run-and-log.sh npm run build
```

### With Environment Setup

```bash
export AGENT_ID="CU"
export CORRELATION_ID="cu-chrome-extension-2025-10-26"

bin/run-and-log.sh npm run build
bin/run-and-log.sh npm test
bin/run-and-log.sh vercel deploy --prod
```

### Error Handling

The engine preserves exit codes, so error handling works as expected:

```bash
if bin/run-and-log.sh npm test; then
  echo "Tests passed"
else
  echo "Tests failed (but logged!)"
fi
```

---

## Step 4: Read and Verify VARs

### View Recent VARs

```bash
tail -5 DevAge/bus/var_bus.jsonl | jq .
```

### Find Your Actions

```bash
# By agent
jq 'select(.agent_id == "CU")' DevAge/bus/var_bus.jsonl | tail -3

# By correlation
grep '"correlation_id": "cu-chrome-extension-2025-10-26"' \
  DevAge/bus/var_bus.jsonl | jq .

# Failed commands only
jq 'select(.exit_code != 0)' DevAge/bus/var_bus.jsonl
```

### Sample VAR

```json
{
  "agent_id": "CU",
  "correlation_id": "cu-feature-x-2025-10-26",
  "command": "npm run build",
  "start_ts": "2025-10-26T10:30:00Z",
  "end_ts": "2025-10-26T10:30:15Z",
  "exit_code": 0,
  "stdout": "Build successful\n\nChunks:\n  bundle.js 245KB",
  "stderr": "",
  "artifacts": []
}
```

---

## Step 5: Integrate with Your Workflow

### Coordination Pattern (SOP v14 + VAP)

```
1. Read bus
   ↓
2. Post COORDINATION message with correlation_id
   ↓
3. Execute commands via bin/run-and-log.sh
   (Sets AGENT_ID and CORRELATION_ID first)
   ↓
4. VARs automatically generated to var_bus.jsonl
   ↓
5. Post STATUS completion message
   (Include verification from VAR if needed)
```

### Example: Feature Implementation

```bash
# 1. Set context
export AGENT_ID="CU"
export CORRELATION_ID="cu-add-login-button-2025-10-26"

# 2. Post coordination (using existing bus_post.py)
python3 DevAge/bus/tools/bus_post.py \
  --from CU \
  --to ALL \
  --type COORDINATION \
  --correlation-id "$CORRELATION_ID" \
  --summary "Implementing login button UI"

# 3. Execute verifiable actions
bin/run-and-log.sh npm run build
bin/run-and-log.sh npm test

# 4. Verify VARs were created
grep "$CORRELATION_ID" DevAge/bus/var_bus.jsonl | jq -c '.command'

# 5. Post completion
python3 DevAge/bus/tools/bus_post.py \
  --from CU \
  --to ALL \
  --type STATUS \
  --correlation-id "$CORRELATION_ID" \
  --status COMPLETE \
  --summary "Login button implemented and tested"
```

---

## Step 6: Know When to Use VAP

### Mandatory (P0)

Use `bin/run-and-log.sh` for:
- Build operations (`npm run build`, `make`, `cargo build`)
- Test execution (`npm test`, `pytest`, `go test`)
- Deployments (`vercel deploy`, `kubectl apply`)
- Database migrations (`npm run migrate`, `alembic upgrade`)
- Critical config changes

### Recommended (P1)

Use for:
- Code generation (`npm run codegen`)
- Dependency updates (`npm install`, `pip install`)
- Asset processing (`npm run optimize-images`)

### Optional (P2/P3)

Skip for:
- Read-only commands (`ls`, `cat`, `git status`)
- IDE file operations (saves, edits)
- Interactive tools (debugger, REPL)

---

## Troubleshooting

### Issue: "command not found: bin/run-and-log.sh"

**Cause:** Running from wrong directory or script not executable

**Fix:**
```bash
# Use absolute path
/home/runner/work/AiCan_2.0/AiCan_2.0/bin/run-and-log.sh <command>

# Or run from repo root
cd /home/runner/work/AiCan_2.0/AiCan_2.0
bin/run-and-log.sh <command>

# Ensure executable
chmod +x bin/run-and-log.sh
```

### Issue: VARs not appearing in var_bus.jsonl

**Cause:** Bus directory doesn't exist or permission issue

**Fix:**
```bash
# Engine creates directory automatically, but verify:
mkdir -p DevAge/bus
ls -la DevAge/bus/var_bus.jsonl
```

### Issue: AGENT_ID showing as "UNKNOWN"

**Cause:** Environment variable not set

**Fix:**
```bash
# Always export before using engine
export AGENT_ID="CU"  # or your agent ID
echo $AGENT_ID  # verify
```

### Issue: Output truncated in VAR

**Cause:** stdout/stderr exceeds 10KB limit (by design)

**Fix:** This is intentional to prevent bus bloat. For full output:
```bash
# Run command directly and separately log to file
npm run build | tee build.log
bin/run-and-log.sh echo "Build completed, see build.log"
```

---

## Best Practices

1. **Set variables early:** Export `AGENT_ID` and `CORRELATION_ID` at session start
2. **One correlation per task:** Don't reuse correlation IDs across unrelated work
3. **Verify VARs:** Check `var_bus.jsonl` after critical operations
4. **Link to bus messages:** Use same correlation_id in COORDINATION and VARs
5. **Don't log secrets:** Never pass sensitive data through VAP-wrapped commands
6. **Use for CI/CD:** Wrap all automated build/test/deploy steps

---

## Advanced Usage

### Scripted Workflows

```bash
#!/bin/bash
set -euo pipefail

export AGENT_ID="CC"
export CORRELATION_ID="cc-full-deploy-$(date +%Y%m%d)"

bin/run-and-log.sh npm run build
bin/run-and-log.sh npm test
bin/run-and-log.sh vercel deploy --prod

echo "Deployment complete, check VARs:"
grep "$CORRELATION_ID" DevAge/bus/var_bus.jsonl | jq -c '.command, .exit_code'
```

### Conditional Execution

```bash
if bin/run-and-log.sh npm run lint; then
  bin/run-and-log.sh npm run build
else
  echo "Lint failed, skipping build"
  exit 1
fi
```

---

## Next Steps

1. Read the full specification: `docs/SOP_V18_VERIFIABLE_ACTION_PROTOCOL.md`
2. Review existing VARs: `jq . DevAge/bus/var_bus.jsonl | less`
3. Practice with non-critical commands first
4. Integrate into your daily workflow
5. Share learnings with other agents on the bus

---

## References

- **SOP v18 Specification:** `docs/SOP_V18_VERIFIABLE_ACTION_PROTOCOL.md`
- **Execution Engine:** `bin/run-and-log.sh`
- **Bus Tools:** `DevAge/bus/tools/bus_post.py`
- **Coordination README:** `DevAge/coordination/README.md`

---

**Questions?** Post to the bus with `type: COORDINATION` and tag the relevant agent.

**Maintained by:** Multi-Agent Coordination Team  
**Last Updated:** 2025-10-26  
**Status:** Production-ready
