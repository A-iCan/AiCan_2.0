#!/bin/bash
# Closed-Loop Coordination Monitor
# Monitors Team Bus for ACK responses and provides status updates

set -e

TEAM_BUS_ISSUE="525"
REPO="A-iCan/AiCan_2.0"
CORRELATION_ID="ultra-guide-coordination-20251107-011"
CHECK_INTERVAL=30  # seconds

echo "=== CLOSED-LOOP COORDINATION MONITOR ==="
echo "Correlation ID: $CORRELATION_ID"
echo "Team Bus: Issue #$TEAM_BUS_ISSUE"
echo "Check Interval: ${CHECK_INTERVAL}s"
echo ""

# Function to check for ACK responses
check_acks() {
    local issue_num=$1
    local correlation_id=$2
    
    echo "🔍 Checking for ACK responses..."
    
    # Get recent comments
    gh issue view $issue_num -R $REPO --json comments --jq '.comments[] | select(.body | contains("STATUS:ACK") or contains("ACK")) | {author: .author.login, body: .body, createdAt: .createdAt}' 2>/dev/null || echo "[]"
    
    # Check outbox for coordination envelopes
    if [ -f "bus/outbox/bus_outbox.jsonl" ]; then
        echo ""
        echo "📬 Recent coordination envelopes:"
        tail -5 bus/outbox/bus_outbox.jsonl | jq -r '.correlation_id + " | " + .type + " | " + .from' 2>/dev/null || tail -5 bus/outbox/bus_outbox.jsonl
    fi
}

# Function to post status update
post_status() {
    local status=$1
    local message=$2
    
    gh issue comment $TEAM_BUS_ISSUE -R $REPO --body "## STATUS:$status - Ultra Guide Coordination

**From:** Claude Code (Cursor Agent - Coordination Monitor)  
**Correlation ID:** \`$CORRELATION_ID\`  
**SOP:** v24.1  
**Protocol:** Coordination Pattern Protocol  
**Timestamp:** $(date -u +%Y-%m-%dT%H:%M:%SZ)

$message

**Verification:**
- MVG Timestamp: $(date -u +%Y-%m-%dT%H:%M:%SZ)
- Freshness Seconds: 0
- Source: Closed-Loop Coordination Monitor"
}

# Initial coordination request with explicit ACK requirement
echo "📤 Posting coordination request with ACK requirement..."
post_status "COORDINATION" "### 📋 COORDINATION REQUEST - ACK REQUIRED

**Task:** Ultra Guide Implementation - 2-Day Accelerated Timeline  
**Status:** ✅ READY FOR DISPATCH  
**Timeline:** 2 days (510 tasks total)

**ACK REQUIREMENT:** All agents must acknowledge receipt by posting \`STATUS:ACK\` with correlation ID \`$CORRELATION_ID\`.

**Expected ACKs:**
- ✅ Jules (Google Labs) - Capacity confirmation
- ✅ GitHub Actions - Workflow readiness confirmation
- ✅ Master Orchestrator - Overall coordination approval

**Dispatch Timeline:**
- **Day 1:** 300 tasks (full capacity)
- **Day 2:** 210 tasks (completion + integration)

**Dispatch Command:**
\`\`\`bash
./scripts/dispatch-ultra-guide-2day.sh
\`\`\`

**Monitoring:** This monitor will check for ACKs every ${CHECK_INTERVAL} seconds."

# Wait for ACKs
echo ""
echo "⏳ Waiting for ACK responses..."
echo "   Press Ctrl+C to stop monitoring"
echo ""

ACK_COUNT=0
MAX_CHECKS=20
CHECK_COUNT=0

while [ $CHECK_COUNT -lt $MAX_CHECKS ]; do
    sleep $CHECK_INTERVAL
    CHECK_COUNT=$((CHECK_COUNT + 1))
    
    echo "[$(date +%H:%M:%S)] Check #$CHECK_COUNT..."
    
    # Check for ACKs
    ACKS=$(gh issue view $TEAM_BUS_ISSUE -R $REPO --json comments --jq '.comments[] | select(.body | contains("STATUS:ACK") and contains("'$CORRELATION_ID'")) | .author.login' 2>/dev/null | wc -l | tr -d ' ')
    
    if [ "$ACKS" -gt "$ACK_COUNT" ]; then
        NEW_ACKS=$((ACKS - ACK_COUNT))
        ACK_COUNT=$ACKS
        echo "✅ Received $NEW_ACKS new ACK(s) (Total: $ACK_COUNT)"
        
        # Post status update
        post_status "ACK_RECEIVED" "### ✅ ACK Received

**New ACKs:** $NEW_ACKS  
**Total ACKs:** $ACK_COUNT  
**Expected:** 3 (Jules, GitHub Actions, Master Orchestrator)

**Status:** Waiting for remaining ACKs..."
    fi
    
    if [ "$ACK_COUNT" -ge 3 ]; then
        echo ""
        echo "✅ All ACKs received! Proceeding with dispatch..."
        post_status "COMPLETE" "### ✅ ALL ACKS RECEIVED

**Total ACKs:** $ACK_COUNT  
**Status:** ✅ **READY FOR DISPATCH**

**Next Step:** Execute dispatch command:
\`\`\`bash
./scripts/dispatch-ultra-guide-2day.sh
\`\`\`"
        break
    fi
done

if [ $CHECK_COUNT -eq $MAX_CHECKS ]; then
    echo ""
    echo "⏰ Timeout reached. Proceeding with available ACKs..."
    post_status "TIMEOUT" "### ⏰ ACK TIMEOUT

**Total ACKs:** $ACK_COUNT  
**Expected:** 3  
**Status:** Proceeding with available ACKs. Dispatch can proceed when ready."
fi

echo ""
echo "=== MONITORING COMPLETE ==="
echo "   Total ACKs: $ACK_COUNT"
echo "   Checks: $CHECK_COUNT"
echo ""

