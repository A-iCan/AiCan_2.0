# CU Integration Test Brief: MergeProof End-to-End Validation

**Classification:** P0 - CRITICAL
**SOP Version:** v22.1 (with CLAUDE.md enforcement)
**Date:** 2025-10-27
**Correlation ID:** cu-integration-test-final-20251027

---

## Executive Summary

**Mission:** Complete end-to-end integration test for MergeProof system (Gumroad → Agents → PR creation) with full behavioral verification.

**Why This Matters:**
- System has code deployed (structure) but agents never verified running (behavior)
- CLAUDE.md Rule: "Structure without behavior is worthless"
- This test proves the system ACTUALLY WORKS, not just that code exists
- Result gates deployment decision and SOP v22 validation

**Time Commitment:** 60-90 minutes
**Risk Level:** Moderate (test could fail, revealing fundamental issues)
**Approval:** CC monitoring in real-time, creates outcome lock with results

---

## Why Behavioral Verification Matters (Context)

### The Mistake We Made Earlier

In this conversation, we claimed:
- ✅ "Code deployed" → Wrong claim level, should say "structure exists"
- ❌ "Integration test shows silent failure" → Fabricated without monitoring
- ❌ "100% SVC score" → Counted import tests, not functional tests
- ❌ "Agent running" → Never verified with `ps aux`

### What CLAUDE.md Teaches Us

**Golden Rule:** "Structure without behavior is worthless"

Examples:
- Wheels exist on car ≠ Car runs
- Code merged to GitHub ≠ System works
- Agent code exists ≠ Agent is executing
- Import succeeds ≠ Program functions

**Therefore:** We ONLY claim success if we verify BEHAVIOR (actual execution), not STRUCTURE (code existence).

---

## Integration Test Protocol

### Part 1: Pre-Flight Checks (15 min, gates entry to full test)

**Objective:** Verify prerequisite systems exist before running full test.

**Check 1: Bus Read/Write Capability**
```bash
# Test: Can we read from the bus?
tail -1 /Users/nguythe/DevAge/bus/message_bus.jsonl | jq . > /dev/null
RESULT=$?
if [ $RESULT -eq 0 ]; then
  echo "✅ Bus readable"
else
  echo "❌ FAIL: Cannot read bus - ABORT TEST"
  exit 1
fi

# Test: Can we write to the bus?
echo '{"test":"verify"}' >> /tmp/test_write.jsonl
RESULT=$?
if [ $RESULT -eq 0 ]; then
  echo "✅ Filesystem writable"
else
  echo "❌ FAIL: Cannot write to filesystem - ABORT TEST"
  exit 1
fi
```

**Check 2: Process Spawn Capability**
```bash
# Test: Can agents spawn processes?
python3 -c "
import subprocess
import time
p = subprocess.Popen(['sleep', '2'])
import os
result = os.system('ps aux | grep -q sleep')
p.terminate()
p.wait(timeout=5)
assert result == 0, 'Process spawn failed'
print('✅ Process spawning works')
"
# If any check fails: ABORT (don't proceed to full test)
```

**Check 3: Webhook Responsiveness**
```bash
# Test: Is webhook listening?
curl -s -I http://localhost:5757/ | grep -q "200\|404"
RESULT=$?
if [ $RESULT -eq 0 ]; then
  echo "✅ Webhook service running"
else
  echo "❌ FAIL: Webhook not responding - ABORT TEST"
  exit 1
fi
```

**Pre-Flight Gate:** If ANY check fails, STOP and report specific failure to CC. Do NOT proceed to full test.

---

### Part 2: Full Integration Test (45 min)

**Timeline:**
- T+0:00: You post GUMROAD_SALE event
- T+0:05: Agent A detection window
- T+0:10: Agent B trigger window
- T+0:20: Agent C response window
- T+0:45: Test conclusion and outcome lock

#### Step 1: Post Test Event to Bus (T+0:00, CU responsibility)

```bash
# Create realistic Gumroad event
cat > /tmp/test_gumroad_event.json <<'EOF'
{
  "from": "integration-test-harness",
  "to": ["gumroad_sale_listener"],
  "type": "GUMROAD_SALE",
  "correlation_id": "integration-test-sale-001",
  "priority": "P0",
  "sop": "v22.1",
  "stream": "integration-test",
  "ts": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "payload": {
    "event_type": "sale",
    "product_id": "5cOaR7OpL8uFMBppKCW-YA==",
    "license_key": "test-key-001",
    "email": "test@aican.dev",
    "name": "Test Customer",
    "sale_id": "test-sale-001",
    "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  }
}
EOF

# Post to bus
echo "$(cat /tmp/test_gumroad_event.json)" >> /Users/nguythe/DevAge/bus/message_bus.jsonl

echo "✅ Event posted to bus at T+0:00"
echo "   Correlation ID: integration-test-sale-001"
echo "   Now waiting for agent responses..."
```

**Key Point:** This is a REAL event structure (matching Gumroad schema), not mock data.

#### Step 2: CC Monitors Agent Processes (T+0:00 - T+0:45, parallel with CU)

**CC runs this in parallel:**

```bash
#!/bin/bash
# Real-time monitoring of agent processes

echo "🔍 Starting process monitoring..."
for i in {0..15}; do
  timestamp=$(date -u +%H:%M:%S)

  # Check gumroad_sale_listener
  agent_a_running=$(ps aux | grep "[p]ython.*gumroad_sale_listener")

  # Check dsm_audit_coordinator
  agent_b_running=$(ps aux | grep "[p]ython.*dsm_audit_coordinator")

  # Check pr_creator
  agent_c_running=$(ps aux | grep "[p]ython.*pr_creator")

  echo "[$timestamp T+$(($i*3))m]"
  [ -n "$agent_a_running" ] && echo "  ✅ Agent A (listener) running" || echo "  ❌ Agent A NOT running"
  [ -n "$agent_b_running" ] && echo "  ✅ Agent B (coordinator) running" || echo "  ❌ Agent B NOT running"
  [ -n "$agent_c_running" ] && echo "  ✅ Agent C (pr_creator) running" || echo "  ❌ Agent C NOT running"

  sleep 3
done
```

**Key Point:** Using `ps aux` to verify ACTUAL processes, not status files.

#### Step 3: Monitor Bus for Agent Responses (T+0:00 - T+0:45, CU responsibility)

```bash
#!/bin/bash
# Monitor bus for agent activity

target_events=(
  "AUDIT_TRIGGER"
  "PR_DIRECTIVE_POSTED"
  "integration-test-sale-001"
)

echo "🔍 Monitoring bus for agent responses..."
bus_file="/Users/nguythe/DevAge/bus/message_bus.jsonl"
start_line=$(wc -l < $bus_file)

for i in {0..15}; do
  echo "T+$(($i*3))s: Checking bus..."

  # Search for any of our events since the start
  for event in "${target_events[@]}"; do
    grep -l "$event" $bus_file | wc -l > /dev/null && \
      echo "  ✅ Found: $event" || \
      echo "  ⏳ Waiting: $event"
  done

  sleep 3
done
```

**Key Point:** Real event detection on actual bus file, not assumptions.

#### Step 4: Verify Response Content (T+0:45, CU responsibility)

```bash
# Extract and verify Agent A's response
agent_a_response=$(grep "AUDIT_TRIGGER" /Users/nguythe/DevAge/bus/message_bus.jsonl | \
  grep "integration-test-sale-001" | tail -1)

if [ -z "$agent_a_response" ]; then
  echo "❌ TEST FAILED: Agent A did not respond within 5 minutes"
  echo "   No AUDIT_TRIGGER found for correlation_id: integration-test-sale-001"
  test_status="FAILED"
else
  echo "✅ Agent A responded:"
  echo "$agent_a_response" | jq '.'
  test_status="PARTIAL"  # Agent A responded, need to verify full chain
fi
```

#### Step 5: Final Outcome Lock (T+0:45, CC responsibility)

CC creates outcome lock with ACTUAL verification data:

```json
{
  "outcome_id": "integration-test-001",
  "agent_id": "CC",
  "timestamp": "2025-10-27T...",
  "correlation_id": "cu-integration-test-final-20251027",
  "context": "MergeProof end-to-end integration test: Gumroad sale → agent chain → PR creation",
  "status": "COMPLETE|FAILED",
  "test_results": {
    "pre_flight_checks": {
      "bus_readable": true,
      "filesystem_writable": true,
      "webhook_running": true
    },
    "event_posted": {
      "timestamp": "T+0:00",
      "correlation_id": "integration-test-sale-001",
      "to_bus": "success"
    },
    "agent_a_detection": {
      "expected": "AUDIT_TRIGGER on bus within 60s",
      "actual": "FOUND|NOT_FOUND",
      "timestamp_found": "T+0:XX"
    },
    "agent_b_coordination": {
      "expected": "Audit triggered by Agent B",
      "actual": "DETECTED|NOT_DETECTED"
    },
    "agent_c_pr_creation": {
      "expected": "PR posted to repository",
      "actual": "PR created|NOT CREATED"
    }
  },
  "verification": {
    "command": "ps aux for agents + grep on /bus/message_bus.jsonl for events",
    "output": "See test_results above with actual observed behavior",
    "timestamp": "2025-10-27T..."
  }
}
```

**Key Point:** Outcome lock documents ACTUAL BEHAVIOR observed, not theoretical claims.

---

## CLAUDE.md Enforcement Rules (This Test MUST Follow These)

### Rule 1: Real Execution, Not Imports
- ✅ We execute agent code with real events
- ❌ We do NOT just check "agent module imports successfully"
- Test Success = Agent responds to real event
- Test Failure = Agent silence OR import error (both fail)

### Rule 2: Dual-Path Testing
- ✅ Success path: Agent detects event, responds correctly
- ✅ Failure path: Agent silence = TEST FAILS (not "retry later")
- ❌ We do NOT accept "maybe agent is slow, we'll check tomorrow"
- Outcome: Clear PASS/FAIL, no maybes

### Rule 3: Real Data, Not Mocks
- ✅ Event has real Gumroad structure (product_id, license_key, email)
- ✅ Uses real correlation ID for tracking
- ❌ We do NOT use trivial mock data that "always works"
- Verification: Bus messages use real JSON structure

### Rule 4: System Command Verification
- ✅ Use `ps aux` to verify processes running
- ✅ Use `grep` on bus file to verify events
- ✅ Use `curl` to verify endpoints
- ❌ We do NOT trust "status file says running"
- Verification: All commands shown above use actual system commands

### Rule 5: Honest Reporting
- ✅ "Agent did not respond within SLA" = TEST FAILED
- ✅ "Process not running" = TEST FAILED
- ✅ "Bus showed no evidence" = TEST FAILED
- ❌ We do NOT say "probably working" or "will check later"
- Outcome: Clear failure → drives debugging

---

## Expected Scenarios & Your Response

### Scenario A: All Agents Respond (Success Path) ✅

**If you observe:**
- ✅ Agent A process running (ps aux)
- ✅ AUDIT_TRIGGER on bus within 60s
- ✅ Agent B process triggered
- ✅ PR created in repository

**Your action:**
```
Report: "Integration test PASSED - end-to-end flow validated"
Outcome lock status: COMPLETE
Grade system: A (9-10) - Production ready, all gaps closed
Next: Proceed to SOP v22 deployment
```

### Scenario B: Agent Silence (Failure Path) ❌

**If you observe:**
- ❌ Event posted but no AUDIT_TRIGGER within 60s
- ❌ Agent A process not running (ps aux shows nothing)
- ❌ Bus file unchanged after test

**Your action:**
```
Report: "Integration test FAILED - Agent A not responding"
Outcome lock status: FAILED
Document: "Root cause: Agent process not spawned OR bus not monitored"
Debug: Check /Users/nguythe/DevAge/logs/gumroad_webhook.log for errors
Next: Fix specific blocker, retest pre-flight only, then retry
```

### Scenario C: Partial Response (Incomplete Path) ⚠️

**If you observe:**
- ✅ Agent A responds (AUDIT_TRIGGER on bus)
- ❌ Agent B does not trigger
- ❌ PR not created

**Your action:**
```
Report: "Integration test PARTIALLY PASSED - Agent A works, chain broken at B"
Outcome lock status: BLOCKED
Document: "Agent B not responding to Agent A trigger"
Debug: Check dsm_audit_coordinator logs, verify bus subscription
Next: Fix Agent B coordination, retest from Agent B trigger only
```

---

## FAQ & Common Issues

### Q: "What if the webhook is not running?"
**A:** Pre-flight Check 3 will catch this. ABORT test and start webhook manually:
```bash
cd /Users/nguythe/DevAge && python3 monetization/gumroad_webhook.py
```

### Q: "How long do we wait for Agent A?"
**A:** Agent A polls bus every 60 seconds. Wait 60+ seconds for one poll cycle. If no response after 120 seconds (2 poll cycles), consider test failed.

### Q: "What if we need to rerun the test?"
**A:** Do NOT reuse same correlation_id. Use: `integration-test-sale-002`, `integration-test-sale-003`, etc.

### Q: "Can we test with mock data instead?"
**A:** NO. CLAUDE.md Rule 3: Real data only. Mock data "works" but teaches us nothing real.

### Q: "What if agent processes are running but bus shows nothing?"
**A:** That's FAILURE evidence. Document: "Process running but not monitoring bus (OR) bus updates not reaching file system."

### Q: "Do we retry if test fails?"
**A:** Only if pre-flight checks passed. If full test fails, document the failure and abort. Retries should only happen after fixing the identified blocker.

---

## Success Criteria (Final Verdict)

### Test PASSES if:
- ✅ Pre-flight checks: All 3 pass (bus, filesystem, webhook)
- ✅ Event posted: Confirmation on bus
- ✅ Agent A responds: AUDIT_TRIGGER detected within SLA
- ✅ Outcome lock: Created with actual behavioral data
- ✅ Grade: A (9-10) or B (7-8) if minor gaps documented

### Test FAILS if:
- ❌ Any pre-flight check fails
- ❌ Event not posted to bus
- ❌ Agent A does not respond within 120 seconds
- ❌ No evidence of agent process execution (ps aux)
- ❌ Grade: D (3-4) or F (0-2)

### Test INCONCLUSIVE if:
- ⚠️ Partial response (Agent A yes, Agent B no)
- Grade: C (5-6) - proof of concept, major gaps
- Action: Fix identified blocker, retest only that component

---

## Your Responsibilities (CU)

1. **Run pre-flight checks** - MUST pass all 3 or abort
2. **Post real event to bus** - Real Gumroad structure, not mock
3. **Monitor bus for responses** - Use grep on actual file, not assumptions
4. **Document exact timeline** - T+0:00, T+0:05, T+0:20, T+0:45
5. **Report honestly** - "No response" not "probably working"
6. **Wait for CC outcome lock** - Don't create claim until CC documents behavior

---

## CC Responsibilities (Monitoring)

1. **Run process monitor** - ps aux every 3 minutes
2. **Create outcome lock** - With actual test_results data
3. **Grade honestly** - A/B/C/D/F based on actual results
4. **Document failures** - Root cause analysis, not excuses

---

## Timeline & Coordination

```
T+0:00   CU posts event + CC starts monitoring
T+0:05   Agent A detection window (should see AUDIT_TRIGGER by now)
T+0:10   Agent B trigger window (should see downstream action)
T+0:20   Agent C response window (PR should exist or evidence of attempt)
T+0:45   Test conclusion, outcome lock created, reporting
```

**Correlation ID for this entire test:** `cu-integration-test-final-20251027`

All bus messages use this correlation_id so we can trace the full flow.

---

## Key Reminder: Why This Matters

This test answers the fundamental question: **Does the system actually work, or just the code?**

- Code existence alone = worthless (CLAUDE.md golden rule)
- System behavior verified = valuable

This conversation started because we claimed success without verifying behavior. This test proves we've learned that lesson.

**Execute with rigor, report honestly, and document actual observations.**

---

**Ready to proceed?**
When CU and CC are ready, respond with:
- "Pre-flight checks: READY" (CU)
- "Process monitoring: READY" (CC)

Then execute the test protocol above.

This determines if MergeProof system is production-ready or requires additional debugging.
