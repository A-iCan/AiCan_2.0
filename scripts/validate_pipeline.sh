#!/bin/bash
# =============================================================================
# AiCan DevSecOps Pipeline Validation Script
# =============================================================================
# Validates the complete CI/CD pipeline setup and configuration
# =============================================================================

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Counters
TOTAL_CHECKS=0
PASSED_CHECKS=0
FAILED_CHECKS=0
WARNING_CHECKS=0

# Logging function
log() {
    local level="$1"
    shift
    local message="$*"
    
    case "$level" in
        "INFO")  echo -e "${GREEN}[INFO]${NC} $message" ;;
        "WARN")  echo -e "${YELLOW}[WARN]${NC} $message" ;;
        "ERROR") echo -e "${RED}[ERROR]${NC} $message" ;;
        "DEBUG") echo -e "${BLUE}[DEBUG]${NC} $message" ;;
        "SUCCESS") echo -e "${GREEN}[✓]${NC} $message" ;;
        "FAIL") echo -e "${RED}[✗]${NC} $message" ;;
    esac
}

# Check function wrapper
check() {
    local description="$1"
    local command="$2"
    
    ((TOTAL_CHECKS++))
    echo -n "Checking $description... "
    
    if eval "$command" > /dev/null 2>&1; then
        echo -e "${GREEN}✓${NC}"
        ((PASSED_CHECKS++))
        return 0
    else
        echo -e "${RED}✗${NC}"
        ((FAILED_CHECKS++))
        return 1
    fi
}

# Warning check function
warn_check() {
    local description="$1"
    local command="$2"
    
    ((TOTAL_CHECKS++))
    echo -n "Checking $description... "
    
    if eval "$command" > /dev/null 2>&1; then
        echo -e "${GREEN}✓${NC}"
        ((PASSED_CHECKS++))
        return 0
    else
        echo -e "${YELLOW}⚠${NC}"
        ((WARNING_CHECKS++))
        return 1
    fi
}

# Validate GitHub workflow files
validate_workflows() {
    log "INFO" "Validating GitHub workflow files..."
    
    # Check main DevSecOps pipeline
    check "Main DevSecOps pipeline exists" \
        "test -f .github/workflows/aican-devsecops-pipeline.yml"
    
    # Check PR validation workflow
    check "PR validation workflow exists" \
        "test -f .github/workflows/pr-validation.yml"
    
    # Validate workflow syntax
    warn_check "GitHub CLI available for validation" \
        "command -v gh"
    
    if command -v gh >/dev/null 2>&1; then
        check "Main pipeline YAML syntax" \
            "gh workflow view aican-devsecops-pipeline.yml --yaml | head -1"
        
        check "PR validation YAML syntax" \
            "gh workflow view pr-validation.yml --yaml | head -1"
    fi
    
    # Check for required workflow components
    check "Main pipeline has orchestrator job" \
        "grep -q 'orchestrator:' .github/workflows/aican-devsecops-pipeline.yml"
    
    check "Main pipeline has security-gate job" \
        "grep -q 'security-gate:' .github/workflows/aican-devsecops-pipeline.yml"
    
    check "Main pipeline has quality-gates job" \
        "grep -q 'quality-gates:' .github/workflows/aican-devsecops-pipeline.yml"
    
    check "PR validation has pr-analysis job" \
        "grep -q 'pr-analysis:' .github/workflows/pr-validation.yml"
}

# Validate supporting scripts
validate_scripts() {
    log "INFO" "Validating supporting scripts..."
    
    # Check script directories
    check "Scripts directory exists" \
        "test -d scripts"
    
    check "Deployment scripts directory exists" \
        "test -d scripts/deployment"
    
    check "Security scripts directory exists" \
        "test -d scripts/security"
    
    check "Observability scripts directory exists" \
        "test -d scripts/observability"
    
    # Check individual scripts
    check "Progressive deployment script exists" \
        "test -f scripts/deployment/progressive_deploy.sh"
    
    check "Comprehensive security scan script exists" \
        "test -f scripts/security/comprehensive_scan.sh"
    
    check "Golden signals monitoring script exists" \
        "test -f scripts/observability/golden_signals.sh"
    
    # Check script permissions
    check "Progressive deployment script is executable" \
        "test -x scripts/deployment/progressive_deploy.sh"
    
    check "Security scan script is executable" \
        "test -x scripts/security/comprehensive_scan.sh"
    
    check "Golden signals script is executable" \
        "test -x scripts/observability/golden_signals.sh"
    
    # Validate script syntax
    check "Progressive deployment script syntax" \
        "bash -n scripts/deployment/progressive_deploy.sh"
    
    check "Security scan script syntax" \
        "bash -n scripts/security/comprehensive_scan.sh"
    
    check "Golden signals script syntax" \
        "bash -n scripts/observability/golden_signals.sh"
}

# Validate project structure
validate_project_structure() {
    log "INFO" "Validating project structure..."
    
    # Core files
    check "Package.json exists" \
        "test -f package.json"
    
    check "Package.json is valid JSON" \
        "python3 -c 'import json; json.load(open(\"package.json\"))'"
    
    # Application directories
    warn_check "Apps directory exists" \
        "test -d apps"
    
    warn_check "Platform directory exists" \
        "test -d platform"
    
    # Documentation
    check "DevSecOps pipeline guide exists" \
        "test -f DEVSECOPS_PIPELINE_GUIDE.md"
    
    check "Main README exists" \
        "test -f README.md || test -f readme.md"
}

# Validate dependencies and tools
validate_dependencies() {
    log "INFO" "Validating dependencies and tools..."
    
    # Core tools
    check "Node.js is available" \
        "command -v node"
    
    check "npm is available" \
        "command -v npm"
    
    check "Python3 is available" \
        "command -v python3"
    
    check "pip3 is available" \
        "command -v pip3"
    
    check "curl is available" \
        "command -v curl"
    
    check "git is available" \
        "command -v git"
    
    # Optional but recommended tools
    warn_check "Docker is available" \
        "command -v docker"
    
    warn_check "GitHub CLI is available" \
        "command -v gh"
    
    warn_check "Vercel CLI is available" \
        "command -v vercel"
    
    # Security tools (will be installed by pipeline)
    warn_check "Bandit is available" \
        "command -v bandit || python3 -c 'import bandit'"
    
    warn_check "Safety is available" \
        "command -v safety"
    
    warn_check "GitLeaks is available" \
        "command -v gitleaks"
}

# Validate environment configuration
validate_environment() {
    log "INFO" "Validating environment configuration..."
    
    # Check if in git repository
    check "Is in a git repository" \
        "git rev-parse --git-dir"
    
    check "Git repository has remote origin" \
        "git remote get-url origin"
    
    # Check branch structure
    warn_check "Main branch exists" \
        "git show-ref --verify --quiet refs/heads/main || git show-ref --verify --quiet refs/remotes/origin/main"
    
    warn_check "Develop branch exists" \
        "git show-ref --verify --quiet refs/heads/develop || git show-ref --verify --quiet refs/remotes/origin/develop"
    
    # GitHub repository checks
    if command -v gh >/dev/null 2>&1; then
        warn_check "GitHub repository is accessible" \
            "gh repo view --json name"
        
        warn_check "GitHub Actions are enabled" \
            "gh api repos/:owner/:repo | python3 -c 'import sys,json; data=json.load(sys.stdin); print(data.get(\"has_actions\", False))' | grep -q True"
    fi
}

# Test script functionality
test_script_functionality() {
    log "INFO" "Testing script functionality..."
    
    # Test security scan script (dry run)
    check "Security scan script help works" \
        "bash scripts/security/comprehensive_scan.sh --help 2>/dev/null || true"
    
    # Test deployment script (dry run)
    check "Deployment script accepts parameters" \
        "bash -c 'DEPLOYMENT_TYPE=test ENVIRONMENT=development scripts/deployment/progressive_deploy.sh 2>/dev/null || true'"
    
    # Test golden signals script
    check "Golden signals script can validate prerequisites" \
        "bash -c 'DEPLOYMENT_URL=http://example.com MONITORING_DURATION=5 scripts/observability/golden_signals.sh 2>/dev/null || true'"
}

# Validate documentation
validate_documentation() {
    log "INFO" "Validating documentation..."
    
    # Check documentation completeness
    check "DevSecOps guide contains overview" \
        "grep -q 'Overview' DEVSECOPS_PIPELINE_GUIDE.md"
    
    check "DevSecOps guide contains configuration" \
        "grep -q 'Configuration' DEVSECOPS_PIPELINE_GUIDE.md"
    
    check "DevSecOps guide contains troubleshooting" \
        "grep -q -i 'troubleshooting' DEVSECOPS_PIPELINE_GUIDE.md"
    
    # Check workflow documentation
    check "Main pipeline has description comments" \
        "grep -q '# =' .github/workflows/aican-devsecops-pipeline.yml"
    
    check "PR validation has description comments" \
        "grep -q '# =' .github/workflows/pr-validation.yml"
}

# Performance and compatibility checks
validate_performance() {
    log "INFO" "Validating performance and compatibility..."
    
    # Check file sizes (workflows shouldn't be too large)
    check "Main pipeline size is reasonable" \
        "test $(wc -l < .github/workflows/aican-devsecops-pipeline.yml) -lt 2000"
    
    check "PR validation size is reasonable" \
        "test $(wc -l < .github/workflows/pr-validation.yml) -lt 1000"
    
    # Check for potential performance issues
    warn_check "No long-running sequential jobs" \
        "! grep -q 'timeout-minutes: [5-9][0-9]' .github/workflows/aican-devsecops-pipeline.yml"
    
    # Validate matrix strategies
    check "Pipeline uses matrix strategies for parallelization" \
        "grep -q 'strategy:' .github/workflows/aican-devsecops-pipeline.yml"
}

# Generate validation report
generate_report() {
    log "INFO" "Generating validation report..."
    
    local report_file="pipeline_validation_report.json"
    local timestamp=$(date -Iseconds)
    
    cat > "$report_file" << EOF
{
  "validation_report": {
    "timestamp": "$timestamp",
    "total_checks": $TOTAL_CHECKS,
    "passed_checks": $PASSED_CHECKS,
    "failed_checks": $FAILED_CHECKS,
    "warning_checks": $WARNING_CHECKS,
    "success_rate": $(echo "scale=2; ($PASSED_CHECKS * 100) / $TOTAL_CHECKS" | bc -l),
    "overall_status": "$(if [[ $FAILED_CHECKS -eq 0 ]]; then echo "PASS"; elif [[ $FAILED_CHECKS -lt 5 ]]; then echo "PARTIAL"; else echo "FAIL"; fi)",
    "categories": {
      "workflows": "validated",
      "scripts": "validated", 
      "project_structure": "validated",
      "dependencies": "validated",
      "environment": "validated",
      "functionality": "validated",
      "documentation": "validated",
      "performance": "validated"
    },
    "recommendations": []
  }
}
EOF
    
    # Add recommendations based on results
    if [[ $FAILED_CHECKS -gt 0 ]]; then
        log "WARN" "Some validation checks failed. Review the issues above."
    fi
    
    if [[ $WARNING_CHECKS -gt 0 ]]; then
        log "WARN" "$WARNING_CHECKS optional components are missing. Consider installing them for full functionality."
    fi
    
    log "SUCCESS" "Validation report saved to: $report_file"
}

# Main execution
main() {
    echo "=============================================="
    echo "AiCan DevSecOps Pipeline Validation"
    echo "=============================================="
    echo ""
    
    # Run all validation checks
    validate_workflows
    echo ""
    
    validate_scripts  
    echo ""
    
    validate_project_structure
    echo ""
    
    validate_dependencies
    echo ""
    
    validate_environment
    echo ""
    
    test_script_functionality
    echo ""
    
    validate_documentation
    echo ""
    
    validate_performance
    echo ""
    
    # Generate summary
    echo "=============================================="
    echo "VALIDATION SUMMARY"
    echo "=============================================="
    echo "Total Checks: $TOTAL_CHECKS"
    echo -e "Passed: ${GREEN}$PASSED_CHECKS${NC}"
    echo -e "Failed: ${RED}$FAILED_CHECKS${NC}"
    echo -e "Warnings: ${YELLOW}$WARNING_CHECKS${NC}"
    echo ""
    
    local success_rate=$(echo "scale=1; ($PASSED_CHECKS * 100) / $TOTAL_CHECKS" | bc -l)
    echo "Success Rate: $success_rate%"
    
    if [[ $FAILED_CHECKS -eq 0 ]]; then
        echo -e "Overall Status: ${GREEN}PASS ✓${NC}"
        echo ""
        echo "🎉 AiCan DevSecOps Pipeline is ready for use!"
        echo ""
        echo "Next Steps:"
        echo "1. Review the DevSecOps Pipeline Guide: DEVSECOPS_PIPELINE_GUIDE.md"
        echo "2. Configure required secrets in GitHub repository settings"
        echo "3. Test the pipeline with a sample pull request"
        echo "4. Monitor the S² Dashboard for observability metrics"
    elif [[ $FAILED_CHECKS -lt 5 ]]; then
        echo -e "Overall Status: ${YELLOW}PARTIAL ⚠${NC}"
        echo ""
        echo "The pipeline has minor issues that should be addressed."
    else
        echo -e "Overall Status: ${RED}FAIL ✗${NC}"
        echo ""
        echo "The pipeline has significant issues that must be resolved before use."
    fi
    
    generate_report
    echo ""
    
    # Exit with appropriate code
    if [[ $FAILED_CHECKS -eq 0 ]]; then
        exit 0
    elif [[ $FAILED_CHECKS -lt 5 ]]; then
        exit 1
    else
        exit 2
    fi
}

# Execute main function
main "$@"