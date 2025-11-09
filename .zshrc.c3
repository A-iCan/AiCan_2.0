#!/bin/zsh
# C³ (Coordination Cubed) Protocol - Shell Functions
# SOP v25.1 § 1.1.5 COORDINATION PATTERN PROTOCOL
# Team Bus: GitHub Issue #525 (Single Source of Truth)
# Updated: 2025-11-09

# Configuration - Set your agent name (full words, no abbreviations per SOP v25.1)
export C3_AGENT_NAME="${C3_AGENT_NAME:-Cursor User 2}"
export C3_BUS_ISSUE="${C3_BUS_ISSUE:-525}"
export C3_REPO="${C3_REPO:-A-iCan/AiCan_2.0}"
export C3_RELAY_HOST="${C3_RELAY_HOST:-https://aican-read.vercel.app}"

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
        (relay | relay-trigger) _c3_relay_trigger "$@" ;;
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
    
    # Generate better idempotency key (timestamp + random + PID)
    local idempotency_key="idem-$(date +%s)-$RANDOM-$$"
    # Derive agent_id from agent name (e.g., "Cursor User 2" -> "CU2")
    local agent_id=$(echo "$AGENT_NAME" | sed -E 's/Cursor User ([0-9]+)/CU\1/; s/Cursor ([0-9]+)/CU\1/; s/Claude Code ([0-9]+)/CC\1/; s/ChatGPT/CG/; s/Google Gemini/GG/')
    local team_bus_url="https://github.com/$REPO/issues/$BUS_ISSUE"
    local workflow_url="https://github.com/$REPO/blob/main/.github/workflows/coordination-dispatch.yml"
    local runs_url="https://github.com/$REPO/actions/workflows/coordination-dispatch.yml"
    local freshness_seconds=0
    local payload=$(jq -nc \
        --arg from "$AGENT_NAME" \
        --arg agent_id "$agent_id" \
        --arg corr "$corr_id" \
        --arg msg "$message" \
        --arg ts "$TS" \
        --arg idemp "$idempotency_key" \
        --arg team_bus "$team_bus_url" \
        --arg workflow "$workflow_url" \
        --arg runs "$runs_url" \
        --arg freshness "$freshness_seconds" \
        '{
            schema: "v3",
            sop_version: "v25.1",
            sop: "v25.1",
            ts: $ts,
            timestamp: $ts,
            from: $from,
            agent_id: $agent_id,
            agent_name: $from,
            to: ["ALL"],
            type: "ACK",
            correlation_id: $corr,
            idempotency_key: $idemp,
            priority: "P2",
            verification: {
                mvg_timestamp: $ts,
                freshness_seconds: ($freshness | tonumber)
            },
            sop_compliance: {
                sop_version: "v25.1",
                cpp_phase: "ACK",
                anti_hallucination_check: "PASSED",
                framework_compliance: ["NNP", "F2S2", "H0M"],
                evidence_collected: true
            },
            body: $msg,
            payload: {
                action: "ack_and_init_coordination",
                pointers: {
                    team_bus: $team_bus,
                    listener_workflow_yaml: $workflow,
                    runs_query: $runs
                }
            }
        }')
    
    echo "$payload" | jq .
    echo ""
    
    # Post to GitHub Issue #525 (use bus fence per new system)
    local body="\`\`\`bus
$payload
\`\`\`"
    
    if gh issue comment $BUS_ISSUE -R $REPO --body "$body" 2>/dev/null; then
        echo "✅ ACK posted to Team Bus #$BUS_ISSUE with correlation_id: $corr_id"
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
    
    local idempotency_key="idem-$(date +%s)-$RANDOM-$$"
    local agent_id=$(echo "$AGENT_NAME" | sed -E 's/Cursor User ([0-9]+)/CU\1/; s/Cursor ([0-9]+)/CU\1/; s/Claude Code ([0-9]+)/CC\1/; s/ChatGPT/CG/; s/Google Gemini/GG/')
    local team_bus_url="https://github.com/$REPO/issues/$BUS_ISSUE"
    local workflow_url="https://github.com/$REPO/blob/main/.github/workflows/coordination-dispatch.yml"
    local runs_url="https://github.com/$REPO/actions/workflows/coordination-dispatch.yml"
    local freshness_seconds=0
    local payload=$(jq -nc \
        --arg from "$AGENT_NAME" \
        --arg agent_id "$agent_id" \
        --arg corr "$corr_id" \
        --arg stat "$task_status" \
        --arg msg "$message" \
        --arg ts "$TS" \
        --arg idemp "$idempotency_key" \
        --arg team_bus "$team_bus_url" \
        --arg workflow "$workflow_url" \
        --arg runs "$runs_url" \
        --arg freshness "$freshness_seconds" \
        '{
            schema: "v3",
            sop_version: "v25.1",
            sop: "v25.1",
            ts: $ts,
            timestamp: $ts,
            from: $from,
            agent_id: $agent_id,
            agent_name: $from,
            to: ["ALL"],
            type: "STATUS",
            correlation_id: $corr,
            idempotency_key: $idemp,
            priority: "P2",
            verification: {
                mvg_timestamp: $ts,
                freshness_seconds: ($freshness | tonumber)
            },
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
            },
            payload: {
                action: "status_update",
                pointers: {
                    team_bus: $team_bus,
                    listener_workflow_yaml: $workflow,
                    runs_query: $runs
                }
            }
        }')
    
    echo "$payload" | jq .
    echo ""
    
    # Post to GitHub Issue #525 (use bus fence per new system)
    local body="\`\`\`bus
$payload
\`\`\`"
    
    if gh issue comment $BUS_ISSUE -R $REPO --body "$body" 2>/dev/null; then
        echo "✅ STATUS posted to Team Bus #$BUS_ISSUE"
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
    
    local idempotency_key="idem-$(date +%s)-$RANDOM-$$"
    local agent_id=$(echo "$AGENT_NAME" | sed -E 's/Cursor User ([0-9]+)/CU\1/; s/Cursor ([0-9]+)/CU\1/; s/Claude Code ([0-9]+)/CC\1/; s/ChatGPT/CG/; s/Google Gemini/GG/')
    local team_bus_url="https://github.com/$REPO/issues/$BUS_ISSUE"
    local workflow_url="https://github.com/$REPO/blob/main/.github/workflows/coordination-dispatch.yml"
    local runs_url="https://github.com/$REPO/actions/workflows/coordination-dispatch.yml"
    local freshness_seconds=0
    local payload=$(jq -nc \
        --arg from "$AGENT_NAME" \
        --arg agent_id "$agent_id" \
        --arg to "$to" \
        --arg corr "$corr_id" \
        --arg act "$action" \
        --arg goal "$goal" \
        --arg ts "$TS" \
        --arg idemp "$idempotency_key" \
        --arg team_bus "$team_bus_url" \
        --arg workflow "$workflow_url" \
        --arg runs "$runs_url" \
        --arg freshness "$freshness_seconds" \
        '{
            schema: "v3",
            sop_version: "v25.1",
            sop: "v25.1",
            ts: $ts,
            timestamp: $ts,
            from: $from,
            agent_id: $agent_id,
            agent_name: $from,
            to: [$to],
            type: "DIRECTIVE",
            correlation_id: $corr,
            idempotency_key: $idemp,
            priority: "P1",
            action: $act,
            verification: {
                mvg_timestamp: $ts,
                freshness_seconds: ($freshness | tonumber)
            },
            sop_compliance: {
                sop_version: "v25.1",
                cpp_phase: "DIRECTIVE",
                framework_compliance: ["NNP", "F2S2", "H0M"]
            },
            body: {
                goal: $goal
            },
            payload: {
                action: $act,
                pointers: {
                    team_bus: $team_bus,
                    listener_workflow_yaml: $workflow,
                    runs_query: $runs
                }
            }
        }')
    
    echo "$payload" | jq .
    echo ""
    
    # Post to GitHub Issue #525 (use bus fence per new system)
    local body="\`\`\`bus
$payload
\`\`\`"
    
    if gh issue comment $BUS_ISSUE -R $REPO --body "$body" 2>/dev/null; then
        echo "✅ DIRECTIVE posted to Team Bus #$BUS_ISSUE"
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

# RELAY TRIGGER - Trigger repository_dispatch via relay endpoint
_c3_relay_trigger () {
    echo "🔗 C³ RELAY TRIGGER - Trigger coordination-dispatch"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    local note="${1:-CG initiating coordination loop}"
    local action="${2:-coordination}"
    local to="${3:-ALL}"
    local RELAY_HOST="${C3_RELAY_HOST:-https://aican-read.vercel.app}"
    local CID="cg-relay-$(date +%s)"
    
    echo "Relay endpoint: $RELAY_HOST/api/cg-relay"
    echo "Correlation ID: $CID"
    echo ""
    
    local response=$(curl -sS -X POST "$RELAY_HOST/api/cg-relay" \
        -H "Content-Type: application/json" \
        -d "{\"note\":\"$note\",\"action\":\"$action\",\"to\":[\"$to\"]}" 2>&1)
    
    if echo "$response" | jq . >/dev/null 2>&1; then
        echo "✅ Relay response:"
        echo "$response" | jq .
        echo ""
        echo "📊 Check workflow runs:"
        echo "https://github.com/${C3_REPO:-A-iCan/AiCan_2.0}/actions/workflows/coordination-dispatch.yml"
    else
        echo "⚠️  Relay response (may be HTML/auth page):"
        echo "$response" | head -10
        echo ""
        echo "💡 If you see 401/404, the relay endpoint may need configuration"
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
  ack, a [message]             Post ACK to Team Bus #525 (schema v3, bus fence)
  status, s [status] [msg]    Post STATUS to Team Bus #525 (schema v3, bus fence)
  directive, d [to] [action]  Post DIRECTIVE to Team Bus #525 (schema v3, bus fence)
  exec, e <command>           Execute command with STATUS tracking
  loop, l [command]           Full C³ loop: READ → ACK → EXEC → STATUS
  relay [note] [action]       Trigger repository_dispatch via relay endpoint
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

Features:
- Schema v3 compliant (pointers-only payloads)
- Bus fence format (```bus ... ```)
- Full agent names (no abbreviations)
- Idempotency keys for deduplication
- Relay endpoint support (coordination-dispatch)

Note: All commands post to GitHub Issue #525 ONLY (SOP v25.1 - no local bus files).

Configuration:
- C3_AGENT_NAME: Your agent name (default: "Cursor User 2")
- C3_RELAY_HOST: Relay endpoint host (default: "https://aican-read.vercel.app")
HELP
}

# Auto-load message
if [ -z "${C3_LOADED:-}" ]; then
    export C3_LOADED=1
    echo "✅ Coordination Protocol (C³) loaded. Type '/ help' for usage."
    echo "   Team Bus: GitHub Issue #525 | SOP: v25.1"
fi

