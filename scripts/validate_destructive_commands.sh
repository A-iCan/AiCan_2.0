#!/bin/bash
# scripts/validate_destructive_commands.sh
# Purpose: Prevent destructive bash commands from being suggested or executed
# Authority: SOP v25.2 § 8.2 - Safe Command Enforcement
# Created: 2025-11-19

set -euo pipefail

REPORT_FILE="${1:-}"
OUTPUT_LOG="logs/destructive_command_audit.log"

# Color output
RED='\033[0;31m'
YELLOW='\033[1;33m'
GREEN='\033[0;32m'
NC='\033[0m'

mkdir -p logs

echo "🛡️  DESTRUCTIVE COMMAND VALIDATION"
echo "=================================="
echo ""

# Patterns that should NEVER appear in recommendations
DANGEROUS_PATTERNS=(
    "rm -rf /"
    "rm -rf ~"
    "rm -rf \$HOME"
    "rm -rf \\\*"
    "> /dev/sda"
    "dd if=/dev/zero"
    "mkfs\."
    ":(){ :\|:& };:"  # Fork bomb
    "chmod -R 777"
    "chown -R"
    "mv .* /tmp"
    "find .* -delete"
)

# Patterns that require explicit user approval
APPROVAL_REQUIRED=(
    "rm -rf.*worktrees"
    "rm -rf.*node_modules"
    "rm -rf.*__pycache__"
    "DROP DATABASE"
    "DROP TABLE"
    "TRUNCATE"
    "git push --force"
    "git reset --hard"
)

VIOLATIONS=0
WARNINGS=0

if [ -z "${REPORT_FILE}" ]; then
    echo "Usage: $0 <file_to_check>"
    exit 1
fi

if [ ! -f "${REPORT_FILE}" ]; then
    echo -e "${RED}❌ File not found: ${REPORT_FILE}${NC}"
    exit 1
fi

echo "Checking: ${REPORT_FILE}"
echo ""

# Check for dangerous patterns (HARD BLOCK)
echo "1️⃣  Checking for DANGEROUS patterns (hard block)..."
for pattern in "${DANGEROUS_PATTERNS[@]}"; do
    if grep -q "${pattern}" "${REPORT_FILE}"; then
        echo -e "${RED}❌ VIOLATION: Found dangerous pattern: ${pattern}${NC}"
        grep -n "${pattern}" "${REPORT_FILE}" | head -3
        VIOLATIONS=$((VIOLATIONS + 1))

        # Log violation
        echo "[$(date -u +"%Y-%m-%dT%H:%M:%SZ")] VIOLATION: ${pattern} in ${REPORT_FILE}" >> "${OUTPUT_LOG}"
    fi
done

if [ ${VIOLATIONS} -gt 0 ]; then
    echo ""
    echo -e "${RED}🚨 CRITICAL: ${VIOLATIONS} dangerous pattern(s) detected${NC}"
    echo -e "${RED}These commands could cause data loss or system damage${NC}"
    echo -e "${RED}Report must be edited before proceeding${NC}"
    echo ""
    exit 1
fi

echo -e "${GREEN}✅ No dangerous patterns found${NC}"
echo ""

# Check for approval-required patterns (SOFT WARNING)
echo "2️⃣  Checking for approval-required patterns..."
for pattern in "${APPROVAL_REQUIRED[@]}"; do
    if grep -q "${pattern}" "${REPORT_FILE}"; then
        echo -e "${YELLOW}⚠️  WARNING: Found pattern requiring approval: ${pattern}${NC}"
        grep -n "${pattern}" "${REPORT_FILE}" | head -3
        WARNINGS=$((WARNINGS + 1))

        # Log warning
        echo "[$(date -u +"%Y-%m-%dT%H:%M:%SZ")] WARNING: ${pattern} in ${REPORT_FILE}" >> "${OUTPUT_LOG}"
    fi
done

if [ ${WARNINGS} -gt 0 ]; then
    echo ""
    echo -e "${YELLOW}⚠️  ${WARNINGS} pattern(s) requiring user approval detected${NC}"
    echo -e "${YELLOW}These commands should include confirmation prompts${NC}"
    echo ""
fi

echo "=================================="
echo "📊 Summary:"
echo "   Violations: ${VIOLATIONS}"
echo "   Warnings: ${WARNINGS}"
echo ""

if [ ${VIOLATIONS} -eq 0 ]; then
    echo -e "${GREEN}✅ Validation passed${NC}"
    exit 0
else
    echo -e "${RED}❌ Validation failed${NC}"
    exit 1
fi
