#!/usr/bin/env bash
# Pre-execution hook for Tu + Claude Code CLI orchestration
# Validates prerequisites and initializes session

set -euo pipefail

readonly HOOK_NAME="pre-execution"
readonly LOG_DIR="./logs/orchestration"

# Logging
log_hook() { echo "[${HOOK_NAME}] $*" | tee -a "${LOG_DIR}/hooks.log"; }

main() {
    local trace_id="${CLAUDE_TRACE_ID:-$(uuidgen | cut -d'-' -f1)}"
    local stage="${CLAUDE_STAGE:-unknown}"
    
    log_hook "Pre-execution validation started (trace: ${trace_id}, stage: ${stage})"
    
    # 1. Validate environment
    if ! command -v claude &> /dev/null; then
        log_hook "ERROR: Claude Code CLI not found"
        exit 1
    fi
    
    # 2. Check Tu orchestrator availability
    if [[ ! -x "./bin/tu-orchestrator" ]]; then
        log_hook "WARNING: Tu orchestrator not found at ./bin/tu-orchestrator"
    fi
    
    # 3. Ensure log directory exists
    mkdir -p "${LOG_DIR}"
    
    # 4. Validate SOLID compliance requirements
    if [[ "${CLAUDE_STAGE:-}" == "prototype" ]]; then
        log_hook "SOLID compliance validation: MANDATORY for prototype stage"
        export SOLID_VALIDATION_REQUIRED=true
    fi
    
    # 5. Set session variables for orchestration
    export CLAUDE_SESSION_ID="${trace_id}"
    export CLAUDE_SESSION_START="$(date -Iseconds)"
    export CLAUDE_HOOK_CONTEXT="tu-orchestration"
    
    # 6. Initialize session tracking
    cat > "${LOG_DIR}/session-${trace_id}.json" << EOF
{
  "session_id": "${trace_id}",
  "stage": "${stage}",
  "started_at": "$(date -Iseconds)",
  "hook": "pre-execution",
  "status": "initialized"
}
EOF
    
    log_hook "Pre-execution validation completed ✅"
    log_hook "Session initialized: ${trace_id}"
}

main "$@"