#!/usr/bin/env bash
# Post-execution hook for Tu + Claude Code CLI orchestration
# Validates outputs and updates session tracking

set -euo pipefail

readonly HOOK_NAME="post-execution"
readonly LOG_DIR="./logs/orchestration"

# Logging
log_hook() { echo "[${HOOK_NAME}] $*" | tee -a "${LOG_DIR}/hooks.log"; }

main() {
    local trace_id="${CLAUDE_SESSION_ID:-unknown}"
    local stage="${CLAUDE_STAGE:-unknown}"
    local exit_code="${CLAUDE_EXIT_CODE:-$?}"
    
    log_hook "Post-execution validation started (trace: ${trace_id}, stage: ${stage})"
    
    # 1. Update session tracking
    local session_file="${LOG_DIR}/session-${trace_id}.json"
    if [[ -f "${session_file}" ]]; then
        # Update session with completion status
        local status="success"
        if [[ "${exit_code}" -ne 0 ]]; then
            status="failed"
        fi
        
        # Create updated session record
        cat > "${session_file}.tmp" << EOF
{
  "session_id": "${trace_id}",
  "stage": "${stage}",
  "started_at": "$(jq -r .started_at "${session_file}" 2>/dev/null || echo "$(date -Iseconds)")",
  "completed_at": "$(date -Iseconds)",
  "hook": "post-execution",
  "status": "${status}",
  "exit_code": ${exit_code}
}
EOF
        mv "${session_file}.tmp" "${session_file}"
    fi
    
    # 2. Stage-specific validation
    case "${stage}" in
        "research")
            log_hook "Validating research output..."
            # Check for research output file
            if ls research-*.json &> /dev/null; then
                log_hook "Research output found ✅"
            else
                log_hook "WARNING: No research output files found"
            fi
            ;;
            
        "blueprint")
            log_hook "Validating blueprint output..."
            if ls blueprint-*.json &> /dev/null; then
                log_hook "Blueprint output found ✅"
            else
                log_hook "WARNING: No blueprint output files found"
            fi
            ;;
            
        "prototype")
            log_hook "Validating prototype output..."
            if ls prototype-* &> /dev/null; then
                log_hook "Prototype directory found ✅"
                
                # SOLID compliance validation if required
                if [[ "${SOLID_VALIDATION_REQUIRED:-false}" == "true" ]]; then
                    log_hook "SOLID compliance check: MANDATORY"
                    # Note: Actual SOLID validation would run here
                    log_hook "SOLID validation: PENDING (implement solid_compliance_validator.py)"
                fi
            else
                log_hook "WARNING: No prototype output found"
            fi
            ;;
            
        "evaluation")
            log_hook "Validating evaluation output..."
            if ls evaluation-*.json &> /dev/null; then
                log_hook "Evaluation report found ✅"
                
                # Check for 88/88 test requirement
                local eval_file
                eval_file=$(ls evaluation-*.json | head -1)
                if [[ -f "${eval_file}" ]]; then
                    local test_results
                    test_results=$(jq -r '.test_results // "unknown"' "${eval_file}" 2>/dev/null || echo "unknown")
                    log_hook "Test results: ${test_results}"
                    
                    if [[ "${test_results}" != *"88/88"* && "${test_results}" != *"100%"* ]]; then
                        log_hook "WARNING: 88/88 test requirement not met"
                    fi
                fi
            else
                log_hook "WARNING: No evaluation output found"
            fi
            ;;
    esac
    
    # 3. Generate session summary
    log_hook "Session summary:"
    log_hook "  Trace ID: ${trace_id}"
    log_hook "  Stage: ${stage}"
    log_hook "  Status: $([ "${exit_code}" -eq 0 ] && echo "SUCCESS" || echo "FAILED")"
    log_hook "  Exit Code: ${exit_code}"
    
    # 4. Tu orchestration notification
    if [[ "${exit_code}" -eq 0 ]]; then
        log_hook "Stage completed successfully - ready for next Tu orchestration step"
    else
        log_hook "Stage failed - Tu orchestration may need intervention"
    fi
    
    log_hook "Post-execution validation completed"
}

main "$@"