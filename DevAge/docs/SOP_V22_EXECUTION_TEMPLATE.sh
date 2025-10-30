#!/bin/bash

################################################################################
# SOP v22 §4-COMPLIANT EXECUTION TEMPLATE FOR CURSOR IDE TERMINAL
#
# This template ensures 100% SOP v22 adherence by following the 5-step protocol:
# 1. Read bus (last 20 messages)
# 2. Post STATUS:ACK with correlation_id, dependencies, plan
# 3. Execute task
# 4. Re-read bus (check blockers)
# 5. Post STATUS:COMPLETE with outcome lock JSON
#
# Framework: AiDSM (AI Development Scientific Method)
# - NNP (No Nonsense Protocol): Skip ceremony, do work
# - F2S2 (Fast2 Scientific 2): Hypothesis → Test → Measure → Iterate
# - H0M (Hypothesis Zero Maintenance): Prove or disprove, no fluff
#
# Usage: Copy this template, replace [TASK_NAME] and [TASK_COMMAND], run in Cursor terminal
################################################################################

set -e

# ============================================================================
# CONFIGURATION (USER MUST FILL IN)
# ============================================================================

TASK_NAME="[REPLACE_WITH_TASK_NAME]"
TASK_COMMAND="[REPLACE_WITH_TASK_COMMAND]"
ESTIMATED_DURATION_MINS="[REPLACE_WITH_DURATION_ESTIMATE]"
CORRELATION_ID="task_${TASK_NAME}_$(date +%s)"
SESSION_ID="CC1"  # Change to CU1, CD, etc. if different agent
PRIORITY="P1"
SOP_VERSION="v22.0"
BUS_FILE="/Users/nguythe/DevAge/bus/message_bus.jsonl"
OUTCOME_LOCKS_DIR="/Users/nguythe/DevAge/outcome_locks"

echo "════════════════════════════════════════════════════════════════════════════════"
echo "🚀 SOP v22 §4-COMPLIANT TASK EXECUTION"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""
echo "Task: $TASK_NAME"
echo "Correlation ID: $CORRELATION_ID"
echo "Estimated Duration: $ESTIMATED_DURATION_MINS minutes"
echo ""

# ============================================================================
# STEP 1: READ BUS (LAST 20 MESSAGES)
# ============================================================================

echo "════════════════════════════════════════════════════════════════════════════════"
echo "STEP 1: Read bus (last 20 messages)"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

if [ -f "$BUS_FILE" ]; then
    echo "Last 20 bus messages:"
    tail -20 "$BUS_FILE" | jq -r '.correlation_id // .from // "unknown"' 2>/dev/null | sort | uniq -c || echo "(JSON parsing failed, showing raw tail)"
    tail -20 "$BUS_FILE"
    echo ""
else
    echo "⚠️ Bus file not found at $BUS_FILE"
fi

# ============================================================================
# STEP 2: POST STATUS:ACK WITH PLAN
# ============================================================================

echo "════════════════════════════════════════════════════════════════════════════════"
echo "STEP 2: Post STATUS:ACK with correlation_id, dependencies, plan"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

ACK_MESSAGE=$(cat <<EOMSG
{
  "from":"$SESSION_ID",
  "session_id":"${SESSION_ID}_session_flow",
  "to":["USER"],
  "type":"STATUS",
  "priority":"$PRIORITY",
  "sop":"$SOP_VERSION",
  "stream":"coordination",
  "ts":"$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "correlation_id":"$CORRELATION_ID",
  "payload":{
    "action":"TASK_ACK",
    "status":"ACK_RECEIVED",
    "task_name":"$TASK_NAME",
    "task_command":"$TASK_COMMAND",
    "estimated_duration_mins":$ESTIMATED_DURATION_MINS,
    "plan":"Execute task and post outcome lock with verification command + output",
    "dependencies":"None identified from bus read",
    "tier":"1",
    "interface_required":"true"
  }
}
EOMSG
)

echo "$ACK_MESSAGE" | tee -a "$BUS_FILE"
echo ""
echo "✅ STATUS:ACK posted to bus"
echo ""

# ============================================================================
# STEP 3: EXECUTE TASK
# ============================================================================

echo "════════════════════════════════════════════════════════════════════════════════"
echo "STEP 3: Execute task"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

# Check if task duration exceeds Tier 1 limit (15 min)
if [ "$ESTIMATED_DURATION_MINS" -gt 15 ]; then
    echo "⚠️ TASK DURATION >15 MINUTES"
    echo ""
    echo "SOP v22 §2 requires tasks >15min to be delegated to Tier 2 subagents."
    echo "Current task estimated at $ESTIMATED_DURATION_MINS minutes."
    echo ""
    echo "IFF (If and only if) user action available, ask user:"
    echo "────────────────────────────────────────────────────────────────────────────────"
    echo "REQUEST: Delegate this $ESTIMATED_DURATION_MINS-min task to AutonomousCodeImprover?"
    echo ""
    echo "IFF user says YES:"
    echo "  - Create delegation message on bus with task details"
    echo "  - Mark this task as BLOCKED with remediation path"
    echo "  - Exit without executing"
    echo ""
    echo "IFF user says NO:"
    echo "  - User accepts responsibility for Tier 1 constraint violation"
    echo "  - Proceed with execution at user's risk"
    echo "  - Post outcome lock noting user override"
    echo "────────────────────────────────────────────────────────────────────────────────"
    echo ""
    read -p "Continue with execution? (yes/no): " CONTINUE_CHOICE
    if [ "$CONTINUE_CHOICE" != "yes" ]; then
        echo "Task delegation requested. Exiting."
        exit 0
    fi
fi

# Execute the task
echo "Executing: $TASK_COMMAND"
echo ""

TASK_START_TIME=$(date +%s)
TASK_OUTPUT_FILE="/tmp/${TASK_NAME}_output_${TASK_START_TIME}.txt"

if eval "$TASK_COMMAND" 2>&1 | tee "$TASK_OUTPUT_FILE"; then
    TASK_STATUS="SUCCESS"
    TASK_EXIT_CODE=0
else
    TASK_STATUS="FAILED"
    TASK_EXIT_CODE=$?
fi

TASK_END_TIME=$(date +%s)
TASK_DURATION=$((TASK_END_TIME - TASK_START_TIME))

echo ""
echo "Task execution completed in $TASK_DURATION seconds"
echo ""

# ============================================================================
# STEP 4: RE-READ BUS (CHECK FOR BLOCKERS)
# ============================================================================

echo "════════════════════════════════════════════════════════════════════════════════"
echo "STEP 4: Re-read bus (check for blockers)"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

if [ -f "$BUS_FILE" ]; then
    echo "Checking last 5 messages for blockers..."
    RECENT_BLOCKERS=$(tail -5 "$BUS_FILE" | grep -i "BLOCKED\|ERROR\|FAILED" || echo "No recent blockers found")
    echo "$RECENT_BLOCKERS"
    echo ""
else
    echo "⚠️ Bus file not found for re-read"
fi

# ============================================================================
# STEP 5: POST STATUS:COMPLETE WITH OUTCOME LOCK
# ============================================================================

echo "════════════════════════════════════════════════════════════════════════════════"
echo "STEP 5: Post STATUS:COMPLETE with outcome lock JSON"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

# Create outcome lock JSON
OUTCOME_LOCK=$(cat <<EOLOCK
{
  "outcome_id":"outcome_${CORRELATION_ID}",
  "agent_id":"$SESSION_ID",
  "timestamp":"$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "correlation_id":"$CORRELATION_ID",
  "context":"SOP v22 task execution: $TASK_NAME",
  "status":"$TASK_STATUS",
  "task_command":"$TASK_COMMAND",
  "duration_seconds":$TASK_DURATION,
  "exit_code":$TASK_EXIT_CODE,
  "verification":{
    "command":"cat $TASK_OUTPUT_FILE",
    "output":"$(cat $TASK_OUTPUT_FILE 2>/dev/null | head -50)",
    "timestamp":"$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  },
  "artifacts":[
    "$TASK_OUTPUT_FILE"
  ]
}
EOLOCK
)

# Save outcome lock to file
OUTCOME_LOCK_FILE="$OUTCOME_LOCKS_DIR/TASK_${TASK_NAME^^}_$(date +%Y%m%d_%H%M%S).json"
mkdir -p "$OUTCOME_LOCKS_DIR"
echo "$OUTCOME_LOCK" | tee "$OUTCOME_LOCK_FILE"
echo ""
echo "✅ Outcome lock saved to: $OUTCOME_LOCK_FILE"
echo ""

# Post completion message to bus
COMPLETE_MESSAGE=$(cat <<EOMSG
{
  "from":"$SESSION_ID",
  "session_id":"${SESSION_ID}_session_flow",
  "to":["USER"],
  "type":"STATUS",
  "priority":"$PRIORITY",
  "sop":"$SOP_VERSION",
  "stream":"coordination",
  "ts":"$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "correlation_id":"$CORRELATION_ID",
  "payload":{
    "action":"TASK_COMPLETE",
    "status":"$TASK_STATUS",
    "task_name":"$TASK_NAME",
    "duration_seconds":$TASK_DURATION,
    "exit_code":$TASK_EXIT_CODE,
    "outcome_lock_file":"$OUTCOME_LOCK_FILE",
    "verification_command":"cat $TASK_OUTPUT_FILE"
  }
}
EOMSG
)

echo "$COMPLETE_MESSAGE" | tee -a "$BUS_FILE"
echo ""
echo "✅ STATUS:COMPLETE posted to bus"
echo ""

# ============================================================================
# SUMMARY
# ============================================================================

echo "════════════════════════════════════════════════════════════════════════════════"
echo "✅ TASK EXECUTION COMPLETE (100% SOP v22 COMPLIANT)"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""
echo "Summary:"
echo "  Task: $TASK_NAME"
echo "  Status: $TASK_STATUS"
echo "  Duration: $TASK_DURATION seconds"
echo "  Correlation ID: $CORRELATION_ID"
echo "  Outcome Lock: $OUTCOME_LOCK_FILE"
echo "  Output: $TASK_OUTPUT_FILE"
echo ""
echo "Verification command:"
echo "  cat $OUTCOME_LOCK_FILE"
echo ""
