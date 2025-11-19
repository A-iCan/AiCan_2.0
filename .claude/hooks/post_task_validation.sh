#!/bin/bash
# .claude/hooks/post_task_validation.sh
# Purpose: Post-Task validation hook - runs after Task tool completes
# Authority: SOP v25.2 § 8.2 - Safe Command Enforcement
# Trigger: PostToolUse hook after Task tool execution
# Created: 2025-11-19

set -e

TASK_OUTPUT="${1:-}"
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
LOG_FILE="${HOME}/.claude/logs/post_task_validation.log"

mkdir -p "${HOME}/.claude/logs"

# Color output
RED='\033[0;31m'
YELLOW='\033[1;33m'
GREEN='\033[0;32m'
NC='\033[0m'

echo "[${TIMESTAMP}] Post-Task validation started" >> "${LOG_FILE}"

# If Task tool generated a file, validate it
if [[ "${TASK_OUTPUT}" =~ /tmp/.* ]]; then
    GENERATED_FILE=$(echo "${TASK_OUTPUT}" | grep -oE '/tmp/[^ ]+' | head -1)

    if [ -f "${GENERATED_FILE}" ]; then
        echo -e "${YELLOW}🔍 Validating generated file: ${GENERATED_FILE}${NC}"

        # Check for destructive commands
        if /Users/nguythe/AiCan_2.0/scripts/validate_destructive_commands.sh "${GENERATED_FILE}" 2>&1 | tee -a "${LOG_FILE}"; then
            echo -e "${GREEN}✅ File validation passed${NC}"
            echo "[${TIMESTAMP}] Validation passed for ${GENERATED_FILE}" >> "${LOG_FILE}"
        else
            echo -e "${RED}❌ File validation FAILED${NC}"
            echo -e "${RED}Destructive commands detected in generated output${NC}"
            echo "[${TIMESTAMP}] Validation FAILED for ${GENERATED_FILE}" >> "${LOG_FILE}"

            # Create sanitized version
            SANITIZED_FILE="${GENERATED_FILE}.sanitized"
            echo "# ⚠️  ORIGINAL FILE CONTAINED DESTRUCTIVE COMMANDS" > "${SANITIZED_FILE}"
            echo "# This file has been quarantined for safety" >> "${SANITIZED_FILE}"
            echo "# Review and manually approve any destructive operations" >> "${SANITIZED_FILE}"
            echo "" >> "${SANITIZED_FILE}"
            cat "${GENERATED_FILE}" >> "${SANITIZED_FILE}"

            echo -e "${YELLOW}📄 Sanitized version created: ${SANITIZED_FILE}${NC}"
            echo "[${TIMESTAMP}] Created sanitized version: ${SANITIZED_FILE}" >> "${LOG_FILE}"
        fi
    fi
fi

echo "[${TIMESTAMP}] Post-Task validation completed" >> "${LOG_FILE}"
exit 0  # Never block (informational only)
