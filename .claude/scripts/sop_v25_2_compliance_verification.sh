#!/bin/bash

###############################################################################
# SOP v25.2 COMPLIANCE VERIFICATION SCRIPT
#
# Purpose: Verify that all agents comply with SOP v25.2 (Unified AgentOps Protocol)
# Authority: CC (Claude Code) - SOP Manager
# Version: 1.0
# Effective: 2025-11-21
###############################################################################

set -e

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

TIMESTAMP=$(date +"%Y-%m-%dT%H:%M:%SZ")
REPORT_FILE="/tmp/sop_v25_2_compliance_report_${TIMESTAMP}.txt"

# Track compliance metrics
TOTAL_CHECKS=0
PASSED_CHECKS=0
FAILED_CHECKS=0
WARNINGS=0

###############################################################################
# HELPER FUNCTIONS
###############################################################################

log_check() {
    local status=$1
    local message=$2
    TOTAL_CHECKS=$((TOTAL_CHECKS + 1))

    if [ "$status" = "PASS" ]; then
        echo -e "${GREEN}✅ PASS${NC} - $message"
        PASSED_CHECKS=$((PASSED_CHECKS + 1))
    elif [ "$status" = "FAIL" ]; then
        echo -e "${RED}❌ FAIL${NC} - $message"
        FAILED_CHECKS=$((FAILED_CHECKS + 1))
    elif [ "$status" = "WARN" ]; then
        echo -e "${YELLOW}⚠️  WARN${NC} - $message"
        WARNINGS=$((WARNINGS + 1))
    fi
    echo "$status - $message" >> "$REPORT_FILE"
}

log_section() {
    echo -e "\n${BLUE}================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}================================${NC}"
    echo "" >> "$REPORT_FILE"
    echo "=====================================" >> "$REPORT_FILE"
    echo "$1" >> "$REPORT_FILE"
    echo "=====================================" >> "$REPORT_FILE"
}

file_exists_check() {
    local filepath=$1
    local description=$2

    if [ -f "$filepath" ]; then
        log_check "PASS" "$description exists: $filepath"
        return 0
    else
        log_check "FAIL" "$description missing: $filepath"
        return 1
    fi
}

version_check() {
    local filepath=$1
    local expected_version=$2

    if grep -q "$expected_version" "$filepath" 2>/dev/null; then
        log_check "PASS" "Version $expected_version found in $filepath"
        return 0
    else
        log_check "FAIL" "Version $expected_version NOT found in $filepath"
        return 1
    fi
}

###############################################################################
# COMPLIANCE CHECKS
###############################################################################

verify_sop_core_files() {
    log_section "1. SOP v25.2 Core Files"

    file_exists_check "/Users/nguythe/AiCan_2.0/.claude/UNIFIED_SOP_V25_2.md" \
        "Project SOP v25.2 document"

    file_exists_check "/Users/nguythe/.claude/UNIFIED_SOP_V25_2.md" \
        "Home SOP v25.2 document"

    file_exists_check "/Users/nguythe/AiCan_2.0/docs/SOP_CHANGELOG.md" \
        "SOP changelog"

    file_exists_check "/Users/nguythe/AiCan_2.0/DevAge/SOP_V25_2_MIGRATION_SUMMARY.md" \
        "SOP v25.2 migration summary"

    # Check SOP version file
    if [ -f "/Users/nguythe/.claude/SOP_VERSION" ]; then
        local current_version=$(cat /Users/nguythe/.claude/SOP_VERSION)
        if [ "$current_version" = "v25.2" ]; then
            log_check "PASS" "SOP version file correctly set to v25.2"
        else
            log_check "FAIL" "SOP version file is $current_version, expected v25.2"
        fi
    else
        log_check "FAIL" "SOP version file missing: /Users/nguythe/.claude/SOP_VERSION"
    fi
}

verify_agent_claude_code_compliance() {
    log_section "2. Claude Code (CC) Agent Compliance"

    file_exists_check "/Users/nguythe/AiCan_2.0/.claude/CLAUDE.md" \
        "Claude Code session instructions"

    if [ -f "/Users/nguythe/AiCan_2.0/.claude/CLAUDE.md" ]; then
        version_check "/Users/nguythe/AiCan_2.0/.claude/CLAUDE.md" \
            "SOP v25.2 Compliant"
    fi

    # Check for old SOP references
    if grep -r "SOP v25\.1\|SOP_V25_1\|UNIFIED_SOP_V25_1" \
        /Users/nguythe/AiCan_2.0/.claude/ --include="*.md" --include="*.py" \
        2>/dev/null | grep -v "archive\|deprecated" > /dev/null; then
        log_check "FAIL" "Old SOP v25.1 references found in Claude Code configuration"
    else
        log_check "PASS" "No old SOP v25.1 references in Claude Code configuration"
    fi
}

verify_agent_cursor_compliance() {
    log_section "3. Cursor Agent (CU) Compliance"

    file_exists_check "/Users/nguythe/AiCan_2.0/DevAge/.cursorrules" \
        "Cursor rules file"

    file_exists_check "/Users/nguythe/AiCan_2.0/DevAge/.cursorignore" \
        "Cursor ignore file"

    # Check .cursorrules for SOP compliance
    if [ -f "/Users/nguythe/AiCan_2.0/DevAge/.cursorrules" ]; then
        if grep -q "SOP v25.2\|SOP v25.2" "/Users/nguythe/AiCan_2.0/DevAge/.cursorrules" 2>/dev/null; then
            log_check "PASS" "Cursor rules reference SOP v25.2"
        else
            log_check "WARN" "Cursor rules may not explicitly reference SOP v25.2"
        fi
    fi
}

verify_agent_github_copilot_compliance() {
    log_section "4. GitHub Copilot (GH) Agent Compliance"

    file_exists_check "/Users/nguythe/AiCan_2.0/.github/copilot-instructions.md" \
        "GitHub Copilot instructions" || true

    # Check for Copilot configs
    if find /Users/nguythe/.github -name "*copilot*" 2>/dev/null | grep -q .; then
        log_check "PASS" "GitHub Copilot configuration files found"
    else
        log_check "WARN" "No explicit GitHub Copilot configuration found (may use defaults)"
    fi
}

verify_agent_startup_scripts() {
    log_section "5. Agent Startup Scripts Compliance"

    # Check shell startup scripts
    for startup_file in ~/.bash_profile ~/.bashrc ~/.zshrc ~/.zprofile; do
        if [ -f "$startup_file" ]; then
            if grep -q "claude\|SOP" "$startup_file" 2>/dev/null; then
                log_check "PASS" "Agent initialization found in $startup_file"
            else
                log_check "WARN" "No agent initialization in $startup_file"
            fi
        fi
    done

    # Check for agent startup scripts in project
    if find /Users/nguythe/AiCan_2.0/.claude/hooks -name "*.sh" 2>/dev/null | grep -q .; then
        log_check "PASS" "Agent initialization hooks found in .claude/hooks"
    else
        log_check "WARN" "No agent initialization hooks found"
    fi
}

verify_no_old_sop_references() {
    log_section "6. Old SOP v25.1 References (Should be 0)"

    local v25_1_count=$(find /Users/nguythe/AiCan_2.0 \
        -type f \( -name "*.py" -o -name "*.md" -o -name "*.sh" -o -name "*.yaml" \) \
        -exec grep -l "SOP v25\.1\|SOP_V25_1\|UNIFIED_SOP_V25_1" {} \; 2>/dev/null | \
        grep -v "archive\|deprecated\|SOP_V25_2_MIGRATION_SUMMARY" | wc -l)

    if [ "$v25_1_count" -eq 0 ]; then
        log_check "PASS" "No active v25.1 references found"
    elif [ "$v25_1_count" -lt 5 ]; then
        log_check "WARN" "Found $v25_1_count v25.1 references (mostly acceptable)"
    else
        log_check "FAIL" "Found $v25_1_count v25.1 references - migration incomplete"
    fi
}

verify_agent_framework_compliance() {
    log_section "7. Agent Framework Compliance"

    # Check agent base classes
    if grep -q "SOP v25.2" /Users/nguythe/AiCan_2.0/aican/agents/base.py 2>/dev/null; then
        log_check "PASS" "Agent base classes reference SOP v25.2"
    else
        log_check "WARN" "Agent base classes may not reference SOP v25.2"
    fi

    # Check orchestrator compliance
    if [ -f "/Users/nguythe/AiCan_2.0/aican/orchestrator/core.py" ]; then
        if grep -q "IFF\|execution.*hierarchy\|SOP" \
            /Users/nguythe/AiCan_2.0/aican/orchestrator/core.py 2>/dev/null; then
            log_check "PASS" "Orchestrator implements IFF protocol"
        else
            log_check "WARN" "Orchestrator may not implement SOP v25.2 IFF protocol"
        fi
    fi
}

verify_anti_hallucination_protocol() {
    log_section "8. Anti-Hallucination Protocol Compliance"

    file_exists_check "/Users/nguythe/.claude/ANTI_HALLUCINATION_SYSTEM.md" \
        "Anti-hallucination system documentation"

    file_exists_check "/Users/nguythe/AiCan_2.0/.claude/hooks/verify_claims.py" \
        "Claim verification script"

    # Check for guard scripts
    local guard_count=$(find /Users/nguythe/AiCan_2.0/.claude/hooks -name "*guard*.sh" 2>/dev/null | wc -l)
    if [ "$guard_count" -ge 3 ]; then
        log_check "PASS" "Found $guard_count guard scripts for anti-hallucination"
    else
        log_check "WARN" "Only found $guard_count guard scripts (recommended: 3+)"
    fi
}

verify_documentation() {
    log_section "9. Documentation & Training Compliance"

    file_exists_check "/Users/nguythe/AiCan_2.0/CLAUDE.md" \
        "Project CLAUDE.md documentation"

    file_exists_check "/Users/nguythe/AiCan_2.0/ADVERSARIAL_ANALYSIS_COMPREHENSIVE_KIO_20251121.md" \
        "Adversarial analysis with KIO framework"

    # Check for agent-specific documentation
    if [ -f "/Users/nguythe/AiCan_2.0/DevAge/docs/TEAM_BUS_CONTEXT_README.md" ]; then
        log_check "PASS" "Team Bus documentation exists"
    else
        log_check "WARN" "Team Bus documentation not found"
    fi
}

print_summary() {
    log_section "SOP v25.2 COMPLIANCE SUMMARY"

    local pass_rate=$((PASSED_CHECKS * 100 / TOTAL_CHECKS))

    echo -e "\n${BLUE}Compliance Metrics:${NC}"
    echo "  Total Checks: $TOTAL_CHECKS"
    echo -e "  Passed: ${GREEN}$PASSED_CHECKS${NC}"
    echo -e "  Failed: ${RED}$FAILED_CHECKS${NC}"
    echo -e "  Warnings: ${YELLOW}$WARNINGS${NC}"
    echo -e "  Pass Rate: ${BLUE}${pass_rate}%${NC}"

    echo "" >> "$REPORT_FILE"
    echo "SUMMARY" >> "$REPORT_FILE"
    echo "Total Checks: $TOTAL_CHECKS" >> "$REPORT_FILE"
    echo "Passed: $PASSED_CHECKS" >> "$REPORT_FILE"
    echo "Failed: $FAILED_CHECKS" >> "$REPORT_FILE"
    echo "Warnings: $WARNINGS" >> "$REPORT_FILE"
    echo "Pass Rate: ${pass_rate}%" >> "$REPORT_FILE"

    echo -e "\n${BLUE}Report saved to: $REPORT_FILE${NC}"

    # Exit with error if critical failures exist
    if [ $FAILED_CHECKS -gt 0 ]; then
        return 1
    fi
    return 0
}

###############################################################################
# MAIN EXECUTION
###############################################################################

main() {
    echo -e "${BLUE}╔════════════════════════════════════════════════════════╗${NC}"
    echo -e "${BLUE}║     SOP v25.2 COMPLIANCE VERIFICATION SCRIPT          ║${NC}"
    echo -e "${BLUE}║     Authority: CC (Claude Code) - SOP Manager         ║${NC}"
    echo -e "${BLUE}║     Effective: 2025-11-21                            ║${NC}"
    echo -e "${BLUE}╚════════════════════════════════════════════════════════╝${NC}"

    # Create report file
    echo "SOP v25.2 COMPLIANCE VERIFICATION REPORT" > "$REPORT_FILE"
    echo "Timestamp: $TIMESTAMP" >> "$REPORT_FILE"
    echo "Authority: CC (Claude Code)" >> "$REPORT_FILE"
    echo "" >> "$REPORT_FILE"

    # Run all verification checks
    verify_sop_core_files
    verify_agent_claude_code_compliance
    verify_agent_cursor_compliance
    verify_agent_github_copilot_compliance
    verify_agent_startup_scripts
    verify_no_old_sop_references
    verify_agent_framework_compliance
    verify_anti_hallucination_protocol
    verify_documentation

    # Print summary and exit
    print_summary
}

# Execute main function
main
exit $?
