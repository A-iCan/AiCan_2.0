#!/bin/bash
# Day 2 Execution Automation Script
# Purpose: Streamline execution and logging for CU 1 & CU 2

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE_DIR="$(cd "$SCRIPT_DIR/../../.." && pwd)"
cd "$BASE_DIR"

echo "=== DAY 2 EXECUTION AUTOMATION ==="
echo ""

# Check if we're in the right directory
if [ ! -f "scripts/log_outcome.py" ]; then
    echo "❌ Error: scripts/log_outcome.py not found. Are you in the right directory?"
    exit 1
fi

# Function to log outcome
log_outcome() {
    local task_id=$1
    local time_spent=$2
    local contacted=$3
    local responded=$4
    local calls=$5
    local deals=$6
    local revenue=$7
    local notes=$8
    
    echo "📊 Logging outcome for $task_id..."
    python3 scripts/log_outcome.py \
        --id "$task_id" \
        --time "$time_spent" \
        --contacted "$contacted" \
        --responded "$responded" \
        --calls "$calls" \
        --deals "$deals" \
        --revenue "$revenue" \
        --notes "$notes"
    
    if [ $? -eq 0 ]; then
        echo "✅ Outcome logged successfully"
    else
        echo "❌ Failed to log outcome"
        return 1
    fi
}

# Function to post status to Team Bus
post_to_bus() {
    local message=$1
    local bus_script="/Users/nguythe/DevAge/bus/cc_bus_append.sh"
    
    if [ -f "$bus_script" ]; then
        echo "📨 Posting status to Team Bus..."
        "$bus_script" "$message" && echo "✅ Status posted" || echo "⚠️ Failed to post status"
    else
        echo "⚠️ Team Bus script not found, skipping status update"
    fi
}

# Main menu
echo "Select task to log:"
echo "1. CU 1 - LINKEDIN_DMS_WARM"
echo "2. CU 2 - HN_SHOW_MERGEPROOF"
echo "3. View execution guides"
echo "4. Exit"
echo ""
read -p "Enter choice [1-4]: " choice

case $choice in
    1)
        echo ""
        echo "=== CU 1: LINKEDIN_DMS_WARM ==="
        echo ""
        read -p "Number of contacts contacted [20]: " contacted
        contacted=${contacted:-20}
        read -p "Number of responses: " responded
        responded=${responded:-0}
        read -p "Number of calls booked: " calls
        calls=${calls:-0}
        read -p "Number of deals closed: " deals
        deals=${deals:-0}
        read -p "Total revenue (\$): " revenue
        revenue=${revenue:-0.0}
        read -p "Notes: " notes
        notes=${notes:-"Day 2 execution complete. CU 1 - LinkedIn DMs to warm contacts."}
        
        log_outcome "LINKEDIN_DMS_WARM" 1.5 "$contacted" "$responded" "$calls" "$deals" "$revenue" "$notes"
        
        # Post to bus
        bus_msg=$(cat <<EOF
{"schema":"v3","kind":"STATUS","from":"CU1","role":"Human-Operator","to":["CC","GG","ALL"],"priority":"P0","idempotency_key":"cu1-linkedin-outcome-$(date +%Y%m%d)","correlation_id":"day2-execution","ts":"$(date -u +%Y-%m-%dT%H:%M:%SZ)","summary":"CU1: LinkedIn DMs execution complete - Outcome logged","body":"STATUS: CU1 completed LINKEDIN_DMS_WARM execution. Outcome logged: contacted=$contacted, responded=$responded, calls=$calls, deals=$deals, revenue=\$$revenue.","pointers":{"task":"LINKEDIN_DMS_WARM"}}
EOF
        )
        post_to_bus "$bus_msg"
        ;;
        
    2)
        echo ""
        echo "=== CU 2: HN_SHOW_MERGEPROOF ==="
        echo ""
        read -p "Number of leads contacted (from post): " contacted
        contacted=${contacted:-0}
        read -p "Number of responses/comments: " responded
        responded=${responded:-0}
        read -p "Number of calls booked: " calls
        calls=${calls:-0}
        read -p "Number of deals closed: " deals
        deals=${deals:-0}
        read -p "Total revenue (\$): " revenue
        revenue=${revenue:-0.0}
        read -p "Notes: " notes
        notes=${notes:-"Day 2 execution complete. CU 2 - HN Show HN post."}
        
        log_outcome "HN_SHOW_MERGEPROOF" 2.0 "$contacted" "$responded" "$calls" "$deals" "$revenue" "$notes"
        
        # Post to bus
        bus_msg=$(cat <<EOF
{"schema":"v3","kind":"STATUS","from":"CU2","role":"Human-Operator","to":["CC","GG","ALL"],"priority":"P0","idempotency_key":"cu2-hn-outcome-$(date +%Y%m%d)","correlation_id":"day2-execution","ts":"$(date -u +%Y-%m-%dT%H:%M:%SZ)","summary":"CU2: HN Show HN execution complete - Outcome logged","body":"STATUS: CU2 completed HN_SHOW_MERGEPROOF execution. Outcome logged: contacted=$contacted, responded=$responded, calls=$calls, deals=$deals, revenue=\$$revenue.","pointers":{"task":"HN_SHOW_MERGEPROOF"}}
EOF
        )
        post_to_bus "$bus_msg"
        ;;
        
    3)
        echo ""
        echo "=== EXECUTION GUIDES ==="
        echo ""
        echo "CU 1 Guide: DevAge/monetization/_generated/P0_CU1_LINKEDIN_DM_GUIDE.md"
        echo "CU 2 Guide: DevAge/monetization/_generated/P0_CU2_HN_SHOW_GUIDE.md"
        echo "HN Content: DevAge/monetization/_generated/hn_post_mergeproof.md"
        echo "HN Instructions: DevAge/monetization/_generated/HN_POSTING_INSTRUCTIONS.md"
        echo "Status Dashboard: DevAge/monetization/_generated/DAY2_EXECUTION_STATUS.md"
        echo ""
        echo "Opening guides..."
        if command -v open &> /dev/null; then
            open "DevAge/monetization/_generated/P0_CU1_LINKEDIN_DM_GUIDE.md" 2>/dev/null || true
            open "DevAge/monetization/_generated/P0_CU2_HN_SHOW_GUIDE.md" 2>/dev/null || true
        fi
        ;;
        
    4)
        echo "Exiting..."
        exit 0
        ;;
        
    *)
        echo "Invalid choice"
        exit 1
        ;;
esac

echo ""
echo "✅ Execution logging complete!"
echo ""
echo "🔄 Next: CC Async will execute LEARN phase after both CU agents log outcomes"

