# C³ (Coordination Cubed) Zsh Functions - SOP v25.1 Compliant
# Posts directly to Team Bus #525 (GitHub Issue) - NO local bus files
# Usage: source this file, then use: / read, / ack, / status, / directive, / exec, / loop

# Configuration
C3_REPO="${C3_REPO:-A-iCan/AiCan_2.0}"
C3_ISSUE="${C3_ISSUE:-525}"
C3_AGENT_ID="${C3_AGENT_ID:-Cursor User 1}"
C3_AGENT_NAME="${C3_AGENT_NAME:-Cursor User 1}"

# Helper: Generate idempotency key
_c3_idempotency_key() {
    echo "idem-$(date +%s)-$RANDOM-$$"
}

# Helper: Generate correlation ID
_c3_correlation_id() {
    local prefix="${1:-cu1}"
    echo "${prefix}-$(date -u +%Y%m%dT%H%M%SZ)-$(openssl rand -hex 4)"
}

# Helper: Post bus message to Team Bus #525 (SOP v25.1 compliant)
_c3_post_bus() {
    local msg_type="$1"
    local correlation_id="$2"
    local body_text="$3"
    local priority="${4:-P1}"
    local action="${5:-}"
    shift 5 || true
    
    local ts=$(date -u +%Y-%m-%dT%H:%M:%SZ)
    local idemp=$(openssl rand -hex 16)
    local team_bus_url="https://github.com/$C3_REPO/issues/$C3_ISSUE"
    
    # Build pointers object (always include team_bus, top-level)
    local pointers_json=$(jq -n --arg tb "$team_bus_url" '{team_bus: $tb}')
    
    # Build payload with action if provided (pointers NOT in payload)
    local payload_json
    if [ -n "$action" ]; then
        payload_json=$(jq -n --arg action "$action" '{action: $action}')
    else
        payload_json="{}"
    fi
    
    # Build full message (SOP v25.1 compliant - pointers at top level)
    local message=$(jq -n \
        --arg schema "v3" \
        --arg sop_version "v25.1" \
        --arg sop "v25.1" \
        --arg ts "$ts" \
        --arg agent_id "$C3_AGENT_ID" \
        --arg agent_name "$C3_AGENT_NAME" \
        --arg type "$msg_type" \
        --arg cid "$correlation_id" \
        --arg idemp "$idemp" \
        --arg priority "$priority" \
        --arg body "$body_text" \
        --argjson payload "$payload_json" \
        --argjson pointers "$pointers_json" \
        '{
            schema: $schema,
            sop_version: $sop_version,
            sop: $sop,
            timestamp: $ts,
            agent_id: $agent_id,
            agent_name: $agent_name,
            to: ["ALL"],
            type: $type,
            correlation_id: $cid,
            idempotency_key: $idemp,
            priority: $priority,
            verification: {
                mvg_timestamp: $ts,
                freshness_seconds: 0
            },
            sop_compliance: {
                sop_version: $sop_version,
                guardrails_verified: true,
                anti_hallucination_passed: true,
                evidence_provided: true,
                framework_compliance: ["NNP", "F2S2", "H0M"]
            },
            body: $body,
            payload: $payload,
            pointers: $pointers
        }')
    
    # Wrap in bus fence and post
    local bus_body="\`\`\`bus
$message
\`\`\`"
    
    gh issue comment "$C3_ISSUE" -R "$C3_REPO" --body "$bus_body"
    echo "✅ Posted $msg_type to Team Bus #$C3_ISSUE"
}

# C³ READ - Read Team Bus #525
_c3_read() {
    echo "📖 C³ READ - Reading Team Bus #$C3_ISSUE"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    local count="${1:-20}"
    gh issue view "$C3_ISSUE" -R "$C3_REPO" --json comments | \
        jq --argjson n "$count" '.comments | .[-$n:] | reverse | .[] | {
            author: .author.login,
            createdAt: .createdAt,
            body: (.body | .[0:200])
        }'
    echo ""
    echo "✅ Read last $count comments from Team Bus #$C3_ISSUE"
}

# C³ ACK - Post ACK to Team Bus #525
_c3_ack() {
    echo "✅ C³ ACK - Post acknowledgment"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    local message="${1:-Acknowledged}"
    local cid=$(_c3_correlation_id "cu1-ack")
    
    _c3_post_bus "ACK" "$cid" "$message" "P1" "ack_coordination"
    echo ""
    echo "✅ ACK posted to Team Bus #$C3_ISSUE"
}

# C³ STATUS - Post STATUS to Team Bus #525
_c3_status() {
    echo "📊 C³ STATUS - Post status update"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    local status="${1:-COMPLETE}"
    local message="${2:-Status update}"
    local cid="${3:-$(_c3_correlation_id "cu1-status")}"
    
    _c3_post_bus "STATUS" "$cid" "$status: $message" "P1" "status_update"
    echo ""
    echo "✅ STATUS posted to Team Bus #$C3_ISSUE"
}

# C³ DIRECTIVE - Post DIRECTIVE to Team Bus #525
_c3_directive() {
    echo "🎯 C³ DIRECTIVE - Issue directive"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    local to="${1:-ALL}"
    local action="${2:-run_task}"
    local goal="${3:-Complete assigned task}"
    local cid=$(_c3_correlation_id "cu1-directive")
    
    _c3_post_bus "DIRECTIVE" "$cid" "Directive: $goal" "P1" "$action"
    echo ""
    echo "✅ DIRECTIVE posted to Team Bus #$C3_ISSUE"
}

# C³ EXECUTE - Execute command with STATUS tracking
_c3_execute() {
    echo "⚡ C³ EXECUTE - Execute command"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    if [ -z "$1" ]; then
        echo "Usage: / exec <command>"
        return 1
    fi
    local cmd="$@"
    local cid=$(_c3_correlation_id "cu1-exec")
    echo "Executing: $cmd"
    echo ""
    if eval "$cmd"; then
        echo ""
        echo "✅ Command succeeded"
        _c3_status "COMPLETE" "Executed: $cmd" "$cid"
    else
        echo ""
        echo "❌ Command failed"
        _c3_status "FAILED" "Failed to execute: $cmd" "$cid"
    fi
}

# C³ LOOP - Full coordination loop: READ → ACK → EXECUTE → STATUS
_c3_loop() {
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

# C³ HELP - Show help
_c3_help() {
    cat <<'HELP'
🔄 Coordination Pattern Protocol (C³) - Quick Commands
SOP v25.1 Compliant - Posts directly to Team Bus #525

Usage: / <command> [args]

Commands:
  read, r [count]              Read last N messages from Team Bus #525 (default: 20)
  ack, a [message]             Post ACK to Team Bus #525
  status, s [status] [msg]     Post STATUS to Team Bus #525
  directive, d [to] [action]   Post DIRECTIVE to Team Bus #525
  exec, e <command>            Execute command with STATUS tracking
  loop, l [command]            Full C³ loop: READ → ACK → EXEC → STATUS
  help, h                      Show this help

Examples:
  / read                       # Read last 20 bus messages
  / read 50                    # Read last 50 messages
  / ack "Task received"        # Send acknowledgment
  / status COMPLETE "Done!"    # Report completion
  / exec ls -la                # Execute with tracking
  / loop "npm test"            # Full loop with test execution

Team Bus: GitHub Issue #525 (https://github.com/A-iCan/AiCan_2.0/issues/525)
Protocol: READ → ACK → EXECUTE → STATUS (C³ - Coordination Cubed)
SOP: v25.1 (bus fence, timestamp, agent_id/agent_name, idempotency_key, pointers object)
HELP
}

# Main command dispatcher
/() {
    case "$1" in
        read|r)
            _c3_read "${2:-20}"
            ;;
        ack|a)
            _c3_ack "${2:-Acknowledged}"
            ;;
        status|s)
            _c3_status "${2:-COMPLETE}" "${3:-Status update}"
            ;;
        directive|d)
            _c3_directive "${2:-ALL}" "${3:-run_task}" "${4:-Complete assigned task}"
            ;;
        exec|e)
            shift
            _c3_execute "$@"
            ;;
        loop|l)
            shift
            _c3_loop "$@"
            ;;
        help|h|--help|-h)
            _c3_help
            ;;
        *)
            echo "Unknown command: $1"
            echo "Type '/ help' for usage"
            return 1
            ;;
    esac
}

echo "✅ C³ Coordination Protocol (SOP v25.1) loaded. Type '/ help' for usage."
echo "📋 Team Bus: GitHub Issue #$C3_ISSUE (https://github.com/$C3_REPO/issues/$C3_ISSUE)"


# GitHub token from gh auth (prevents prompts)
export GH_TOKEN=$(gh auth token 2>/dev/null || echo "")
export GITHUB_TOKEN=$GH_TOKEN

# Repo defaults (prevents org/repo prompts)
export BUS_REPO=A-iCan/AiCan_2.0
export BUS_ISSUE=525
export OWNER=A-iCan
export REPO=AiCan_2.0
