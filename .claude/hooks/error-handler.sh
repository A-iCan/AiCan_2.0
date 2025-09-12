#!/usr/bin/env bash
# Error handling hook for Tu + Claude Code CLI orchestration
# Provides failure recovery and error reporting

set -euo pipefail

readonly HOOK_NAME="error-handler"
readonly LOG_DIR="./logs/orchestration"

# Logging
log_hook() { echo "[${HOOK_NAME}] $*" | tee -a "${LOG_DIR}/hooks.log"; }

main() {
    local error_code="${CLAUDE_ERROR_CODE:-$?}"
    local stage="${CLAUDE_STAGE:-unknown}"
    local trace_id="${CLAUDE_SESSION_ID:-unknown}"
    local error_message="${CLAUDE_ERROR_MESSAGE:-No error message provided}"
    
    log_hook "Error handler activated (trace: ${trace_id}, stage: ${stage})"
    log_hook "Error code: ${error_code}"
    log_hook "Error message: ${error_message}"
    
    # Create error report
    local error_report="${LOG_DIR}/error-${trace_id}-$(date +%s).json"
    cat > "${error_report}" << EOF
{
  "error_id": "$(uuidgen)",
  "trace_id": "${trace_id}",
  "stage": "${stage}",
  "error_code": ${error_code},
  "error_message": "${error_message}",
  "timestamp": "$(date -Iseconds)",
  "context": {
    "hook": "error-handler",
    "orchestrator": "tu",
    "cli": "claude-code"
  }
}
EOF
    
    # Stage-specific error handling
    case "${stage}" in
        "research")
            log_hook "Research stage error - checking common issues..."
            
            # Check Claude CLI availability
            if ! command -v claude &> /dev/null; then
                log_hook "DIAGNOSIS: Claude Code CLI not found"
                log_hook "SOLUTION: Install Claude Code CLI: brew install claude-code"
            fi
            
            # Check research prompt file
            if ! ls research-prompt.md &> /dev/null; then
                log_hook "DIAGNOSIS: Research prompt file missing"
                log_hook "SOLUTION: Check Tu orchestrator template generation"
            fi
            ;;
            
        "blueprint")
            log_hook "Blueprint stage error - checking dependencies..."
            
            # Check research input exists
            if ! ls research-*.json &> /dev/null; then
                log_hook "DIAGNOSIS: Research output missing for blueprint stage"
                log_hook "SOLUTION: Complete research stage first"
            fi
            ;;
            
        "prototype")
            log_hook "Prototype stage error - checking implementation..."
            
            # Check blueprint input exists
            if ! ls blueprint-*.json &> /dev/null; then
                log_hook "DIAGNOSIS: Blueprint output missing for prototype stage"
                log_hook "SOLUTION: Complete blueprint stage first"
            fi
            
            # Check SOLID compliance issues
            if [[ "${SOLID_VALIDATION_REQUIRED:-false}" == "true" ]]; then
                log_hook "DIAGNOSIS: SOLID compliance validation may have failed"
                log_hook "SOLUTION: Review SOLID principles in prototype code"
            fi
            ;;
            
        "evaluation")
            log_hook "Evaluation stage error - checking assessment criteria..."
            
            # Check prototype exists
            if ! ls -d prototype-* &> /dev/null; then
                log_hook "DIAGNOSIS: Prototype directory missing for evaluation"
                log_hook "SOLUTION: Complete prototype stage first"
            fi
            
            # Check 88/88 test requirement
            log_hook "DIAGNOSIS: 88/88 test requirement may not be met"
            log_hook "SOLUTION: Implement comprehensive test suite with 88/88 coverage"
            ;;
    esac
    
    # Generate recovery suggestions
    generate_recovery_plan "${error_code}" "${stage}" "${trace_id}"
    
    # Tu orchestrator notification
    log_hook "Notifying Tu orchestrator of error condition..."
    if [[ -x "./bin/tu-orchestrator" ]]; then
        echo "ERROR_TRACE_ID=${trace_id}" > "${LOG_DIR}/tu-error-notification.env"
        echo "ERROR_STAGE=${stage}" >> "${LOG_DIR}/tu-error-notification.env"
        echo "ERROR_CODE=${error_code}" >> "${LOG_DIR}/tu-error-notification.env"
        log_hook "Tu notification file created: ${LOG_DIR}/tu-error-notification.env"
    fi
    
    log_hook "Error handling completed - see report: ${error_report}"
}

generate_recovery_plan() {
    local error_code="$1"
    local stage="$2"
    local trace_id="$3"
    
    local recovery_file="${LOG_DIR}/recovery-plan-${trace_id}.md"
    
    log_hook "Generating recovery plan: ${recovery_file}"
    
    cat > "${recovery_file}" << EOF
# Recovery Plan - Error in ${stage} Stage
**Trace ID**: ${trace_id}
**Error Code**: ${error_code}
**Generated**: $(date -Iseconds)

## Immediate Actions
1. **Review Error Report**: \`${LOG_DIR}/error-${trace_id}-*.json\`
2. **Check Session Log**: \`${LOG_DIR}/tu-session-${trace_id}.log\`
3. **Verify Prerequisites**: Run \`tu-orchestrator status\`

## Stage-Specific Recovery

### Research Stage Recovery
- Verify Claude Code CLI installation: \`command -v claude\`
- Check research prompt template exists
- Validate input parameters (idea/topic)

### Blueprint Stage Recovery  
- Ensure research output exists: \`ls research-*.json\`
- Verify research output format is valid JSON
- Check blueprint template accessibility

### Prototype Stage Recovery
- Ensure blueprint output exists: \`ls blueprint-*.json\`
- Verify SOLID compliance requirements
- Check prototype directory creation permissions

### Evaluation Stage Recovery
- Ensure prototype directory exists: \`ls -d prototype-*\`
- Verify 88/88 test suite implementation
- Check evaluation template accessibility

## Recovery Commands
\`\`\`bash
# Restart from failed stage
tu-orchestrator ${stage} <previous-output>

# Full workflow restart (if needed)
tu-orchestrator orchestrate "<original-idea>"

# Check orchestrator status
tu-orchestrator status
\`\`\`

## Prevention Measures
1. Run \`tu-orchestrator status\` before starting
2. Ensure all prerequisites are met
3. Verify SOLID compliance requirements
4. Implement 88/88 test coverage

---
*Generated by Tu Orchestrator error-handler hook*
EOF

    log_hook "Recovery plan generated: ${recovery_file}"
}

main "$@"