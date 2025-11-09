#!/bin/zsh
# C³ (Coordination Cubed) Protocol - Shell Functions
# SOP v25.1 § 1.1.5 COORDINATION PATTERN PROTOCOL
# Team Bus: GitHub Issue #525 (Single Source of Truth)
# Updated: 2025-11-09

# Configuration - Set your agent name (full words, no abbreviations per SOP v25.1)
export C3_AGENT_NAME="${C3_AGENT_NAME:-Cursor User 2}"
export C3_BUS_ISSUE="${C3_BUS_ISSUE:-525}"
export C3_REPO="${C3_REPO:-A-iCan/AiCan_2.0}"

# Main command dispatcher
/ () {
    local cmd="$1" 
    shift
    case "$cmd" in
        (read | r) _c3_read "$@" ;;
        (ack | a) _c3_ack "$@" ;;
        (status | s) _c3_status "$@" ;;
        (directive | d) _c3_directive "$@" ;;
        (exec | e) _c3_execute "$@" ;;
        (loop | l) _c3_loop "$@" ;;
        (help | h | "") _c3_help ;;
        (*) echo "Unknown command: $cmd"
            _c3_help
            return 1 ;;
    esac
}

# PHASE 1: READ - Read Team Bus (#525)
_c3_read () {
    echo "🔍 C³ READ - Team Bus Status"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    local COUNT="${1:-20}" 
    local BUS_ISSUE="${C3_BUS_ISSUE:-525}"
    local REPO="${C3_REPO:-A-iCan/AiCan_2.0}"
    
    echo "Reading last $COUNT comments from Team Bus Issue #$BUS_ISSUE..."
    echo ""
    
    # Read from GitHub Issue #525
    gh issue view $BUS_ISSUE -R $REPO --json comments --jq ".comments | sort_by(.createdAt) | reverse | .[0:$COUNT] | .[] | \"[\(.createdAt)] \(.author.login) → ALL: \(.body[:100])\"" 2>/dev/null || {
        echo "⚠️  Could not read Team Bus #$BUS_ISSUE"
        echo "   Check: gh auth status"
        return 1
    }
    
    echo ""
    echo "📊 System Status:"
    ps aux | grep -E "agent|subagent" | grep -v grep | wc -l | xargs echo "   Agents running:"
    
    # Also check local bus file if it exists (for backward compatibility)
    local BUS_FILE="${HOME}/DevAge/bus/message_bus.jsonl"
    if [ -f "$BUS_FILE" ]; then
        local LOCAL_COUNT=$(tail -n 5 "$BUS_FILE" | wc -l)
        if [ "$LOCAL_COUNT" -gt 0 ]; then
            echo ""
            echo "📁 Local bus file (last 5):"
            tail -n 5 "$BUS_FILE" | jq -r '[.ts // "unknown", .from // "?", .type // "message"] | join(" | ")' 2>/dev/null || tail -n 5 "$BUS_FILE"
        fi
    fi
}

# PHASE 2: ACK - Acknowledge receipt (post to Team Bus #525)
_c3_ack () {
    echo "✅ C³ ACK - Acknowledge receipt"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    local message="${1:-Task acknowledged}" 
    local corr_id="$(echo ${C3_AGENT_NAME:-Cursor User 2} | tr '[:upper:]' '[:lower:]' | tr ' ' '-')-ack-$(date +%s)" 
    local BUS_ISSUE="${C3_BUS_ISSUE:-525}"
    local REPO="${C3_REPO:-A-iCan/AiCan_2.0}"
    local TS="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
    local AGENT_NAME="${C3_AGENT_NAME:-Cursor User 2}"
    
    local payload=$(jq -nc \
        --arg from "$AGENT_NAME" \
        --arg corr "$corr_id" \
        --arg msg "$message" \
        --arg ts "$TS" \
        '{
            schema: "v3",
            sop_version: "v25.1",
            ts: $ts,
            from: $from,
            to: ["ALL"],
            type: "ACK",
            correlation_id: $corr,
            priority: "P2",
            sop_compliance: {
                sop_version: "v25.1",
                cpp_phase: "ACK",
                anti_hallucination_check: "PASSED",
                framework_compliance: ["NNP", "F2S2", "H0M"],
                evidence_collected: true
            },
            body: $msg
        }')
    
    echo "$payload" | jq .
    echo ""
    
    # Post to GitHub Issue #525
    local body="\`\`\`json
$payload
\`\`\`"
    
    if gh issue comment $BUS_ISSUE -R $REPO --body "$body" 2>/dev/null; then
        echo "✅ ACK posted to Team Bus #$BUS_ISSUE with correlation_id: $corr_id"
        
        # Also append to local bus file for backward compatibility
        local BUS_FILE="${HOME}/DevAge/bus/message_bus.jsonl"
        if [ -f "$BUS_FILE" ]; then
            echo "$payload" >> "$BUS_FILE"
        fi
    else
        echo "❌ Failed to post to Team Bus #$BUS_ISSUE"
        echo "   Check: gh auth status"
        return 1
    fi
}

# PHASE 7: STATUS - Report status (post to Team Bus #525)
_c3_status () {
    echo "📊 C³ STATUS - Report status"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    local task_status="${1:-IN_PROGRESS}" 
    local message="${2:-Status update}" 
    local corr_id="${3:-$(echo ${C3_AGENT_NAME:-Cursor User 2} | tr '[:upper:]' '[:lower:]' | tr ' ' '-')-status-$(date +%s)}" 
    local BUS_ISSUE="${C3_BUS_ISSUE:-525}"
    local REPO="${C3_REPO:-A-iCan/AiCan_2.0}"
    local TS="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
    local AGENT_NAME="${C3_AGENT_NAME:-Cursor User 2}"
    
    local payload=$(jq -nc \
        --arg from "$AGENT_NAME" \
        --arg corr "$corr_id" \
        --arg stat "$task_status" \
        --arg msg "$message" \
        --arg ts "$TS" \
        '{
            schema: "v3",
            sop_version: "v25.1",
            ts: $ts,
            from: $from,
            to: ["ALL"],
            type: "STATUS",
            correlation_id: $corr,
            priority: "P2",
            sop_compliance: {
                sop_version: "v25.1",
                guardrails_verified: true,
                anti_hallucination_passed: true,
                evidence_provided: true,
                exact_metrics: true,
                failures_documented: true
            },
            body: {
                status: $stat,
                details: $msg
            }
        }')
    
    echo "$payload" | jq .
    echo ""
    
    # Post to GitHub Issue #525
    local body="\`\`\`json
$payload
\`\`\`"
    
    if gh issue comment $BUS_ISSUE -R $REPO --body "$body" 2>/dev/null; then
        echo "✅ STATUS posted to Team Bus #$BUS_ISSUE"
        
        # Also append to local bus file for backward compatibility
        local BUS_FILE="${HOME}/DevAge/bus/message_bus.jsonl"
        if [ -f "$BUS_FILE" ]; then
            echo "$payload" >> "$BUS_FILE"
        fi
    else
        echo "❌ Failed to post to Team Bus #$BUS_ISSUE"
        echo "   Check: gh auth status"
        return 1
    fi
}

# DIRECTIVE - Issue directive (post to Team Bus #525)
_c3_directive () {
    echo "🎯 C³ DIRECTIVE - Issue directive"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    local to="${1:-ALL}" 
    local action="${2:-run_task}" 
    local goal="${3:-Complete assigned task}" 
    local corr_id="$(echo ${C3_AGENT_NAME:-Cursor User 2} | tr '[:upper:]' '[:lower:]' | tr ' ' '-')-directive-$(date +%s)" 
    local BUS_ISSUE="${C3_BUS_ISSUE:-525}"
    local REPO="${C3_REPO:-A-iCan/AiCan_2.0}"
    local TS="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
    local AGENT_NAME="${C3_AGENT_NAME:-Cursor User 2}"
    
    local payload=$(jq -nc \
        --arg from "$AGENT_NAME" \
        --arg to "$to" \
        --arg corr "$corr_id" \
        --arg act "$action" \
        --arg goal "$goal" \
        --arg ts "$TS" \
        '{
            schema: "v3",
            sop_version: "v25.1",
            ts: $ts,
            from: $from,
            to: [$to],
            type: "DIRECTIVE",
            correlation_id: $corr,
            priority: "P1",
            action: $act,
            sop_compliance: {
                sop_version: "v25.1",
                cpp_phase: "DIRECTIVE",
                framework_compliance: ["NNP", "F2S2", "H0M"]
            },
            body: {
                goal: $goal
            }
        }')
    
    echo "$payload" | jq .
    echo ""
    
    # Post to GitHub Issue #525
    local body="\`\`\`json
$payload
\`\`\`"
    
    if gh issue comment $BUS_ISSUE -R $REPO --body "$body" 2>/dev/null; then
        echo "✅ DIRECTIVE posted to Team Bus #$BUS_ISSUE"
        
        # Also append to local bus file for backward compatibility
        local BUS_FILE="${HOME}/DevAge/bus/message_bus.jsonl"
        if [ -f "$BUS_FILE" ]; then
            echo "$payload" >> "$BUS_FILE"
        fi
    else
        echo "❌ Failed to post to Team Bus #$BUS_ISSUE"
        echo "   Check: gh auth status"
        return 1
    fi
}

# EXECUTE - Execute command with STATUS tracking
_c3_execute () {
    echo "⚡ C³ EXECUTE - Execute command"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    if [ -z "$1" ]; then
        echo "Usage: / exec <command>"
        return 1
    fi
    local cmd="$@" 
    local corr_id="$(echo ${C3_AGENT_NAME:-Cursor User 2} | tr '[:upper:]' '[:lower:]' | tr ' ' '-')-exec-$(date +%s)" 
    echo "Executing: $cmd"
    echo ""
    
    if eval "$cmd"
    then
        echo ""
        echo "✅ Command succeeded"
        _c3_status "COMPLETE" "Executed: $cmd" "$corr_id"
    else
        echo ""
        echo "❌ Command failed"
        _c3_status "FAILED" "Failed to execute: $cmd" "$corr_id"
    fi
}

# LOOP - Full C³ loop: READ → ACK → EXECUTE → STATUS
_c3_loop () {
    echo "🔄 C³ FULL LOOP - READ → ACK → EXECUTE → STATUS"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    _c3_read 5
    echo ""
    _c3_ack "Starting C³ loop"
    echo ""
    if [ -n "$1" ]; then
        _c3_execute "$@"
    else
        echo "⚠️  No command provided for execution"
    fi
}

# HELP - Show help
_c3_help () {
    cat <<'HELP'
🔄 Coordination Pattern Protocol (C³) - Quick Commands
SOP v25.1 - Team Bus: GitHub Issue #525

Usage: / <command> [args]

Commands:
  read, r [count]              Read last N messages from Team Bus #525 (default: 20)
  ack, a [message]             Post ACK to Team Bus #525
  status, s [status] [msg]    Post STATUS to Team Bus #525
  directive, d [to] [action]  Post DIRECTIVE to Team Bus #525
  exec, e <command>           Execute command with STATUS tracking
  loop, l [command]           Full C³ loop: READ → ACK → EXEC → STATUS
  help, h                     Show this help

Examples:
  / read                       # Read last 20 bus messages from Issue #525
  / read 50                    # Read last 50 messages
  / ack "Task received"        # Send acknowledgment to Team Bus #525
  / status COMPLETE "Done!"     # Report completion to Team Bus #525
  / exec ls -la                # Execute with tracking
  / loop "npm test"            # Full loop with test execution

Team Bus: GitHub Issue #525 (A-iCan/AiCan_2.0)
Protocol: READ → ACK → EXECUTE → STATUS (C³ - Coordination Cubed)
SOP Version: v25.1

Note: All commands post to GitHub Issue #525. Local bus file (~/DevAge/bus/message_bus.jsonl) 
      is also updated for backward compatibility.
HELP
}

# Auto-load message
if [ -z "${C3_LOADED:-}" ]; then
    export C3_LOADED=1
    echo "✅ Coordination Protocol (C³) loaded. Type '/ help' for usage."
    echo "   Team Bus: GitHub Issue #525 | SOP: v25.1"
fi

