#!/usr/bin/env bash
# S² Log Processor - Evidence-Based Implementation
# Safe log processing for ChatGPT analysis
set -euo pipefail

process_logs() {
    local LOG_FILE="$1"
    local OUTPUT_DIR="logs/s2"
    local TIMESTAMP=$(date +%Y%m%d_%H%M%S)
    
    echo "🔍 Processing log file: $LOG_FILE"
    
    # Basic sanitization (remove sensitive patterns)
    sed -E \
        -e 's/sk-[A-Za-z0-9]{48}/[REDACTED-OPENAI-KEY]/g' \
        -e 's/ghp_[A-Za-z0-9]+/[REDACTED-GITHUB-TOKEN]/g' \
        -e 's/Bearer [A-Za-z0-9+/=]+/Bearer [REDACTED-TOKEN]/g' \
        "$LOG_FILE" > "$OUTPUT_DIR/processed_${TIMESTAMP}.log"
    
    echo "✅ Processed log saved: $OUTPUT_DIR/processed_${TIMESTAMP}.log"
    echo "Ready for ChatGPT analysis via 'Work with Apps' integration"
}

# Export function for use by other scripts
export -f process_logs

# CLI interface
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    if [ $# -eq 0 ]; then
        echo "Usage: $0 <log_file>"
        echo "Processes log files for safe ChatGPT analysis"
        exit 1
    fi
    
    process_logs "$1"
fi
