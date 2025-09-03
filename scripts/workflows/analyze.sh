#!/usr/bin/env bash
# analyze.sh - Static analysis and code quality checks
# Runs various static analysis tools to identify potential issues
# Copyright 2024 - AiCan Project

# Source common library
# shellcheck source=/dev/null
source "$(dirname "${BASH_SOURCE[0]}")/../lib/common.sh"

# ============================================================================
# CONFIGURATION
# ============================================================================
readonly OUTPUT_FORMAT="${1:-terminal}"  # terminal, json, sarif
readonly SEVERITY_THRESHOLD="${SEVERITY:-warning}"  # error, warning, info

# Exit codes
readonly EXIT_SUCCESS=0
readonly EXIT_ISSUES_FOUND=1
readonly EXIT_CRITICAL_ISSUES=2

# Issue tracking
declare -i TOTAL_ISSUES=0
declare -i CRITICAL_ISSUES=0
declare -i WARNINGS=0
declare -i INFO_ISSUES=0

# ============================================================================
# SHELL SCRIPT ANALYSIS
# ============================================================================
analyze::shell() {
  log::section "Analyzing Shell Scripts"
  
  # Find all shell scripts
  local shell_files=()
  while IFS= read -r -d '' file; do
    shell_files+=("${file}")
  done < <(find "${PROJECT_ROOT}" \
    -type f \
    \( -name "*.sh" -o -name "*.bash" \) \
    -not -path "*/node_modules/*" \
    -not -path "*/.git/*" \
    -not -path "*/vendor/*" \
    -print0)
  
  if [[ ${#shell_files[@]} -eq 0 ]]; then
    log::info "No shell scripts found"
    return 0
  fi
  
  log::info "Analyzing ${#shell_files[@]} shell scripts"
  
  # ShellCheck analysis
  if util::command_exists shellcheck; then
    log::info "Running ShellCheck..."
    local issues=0
    
    for file in "${shell_files[@]}"; do
      if ! shellcheck -S "${SEVERITY_THRESHOLD}" -f gcc "${file}" 2>/dev/null; then
        ((issues++))
      fi
    done
    
    if [[ ${issues} -gt 0 ]]; then
      ((TOTAL_ISSUES += issues))
      log::warning "ShellCheck found issues in ${issues} files"
    else
      log::success "ShellCheck: No issues found"
    fi
  else
    log::warning "ShellCheck not installed (brew install shellcheck)"
  fi
  
  # Check for common security issues
  log::info "Checking for security issues..."
  local security_issues=0
  
  for file in "${shell_files[@]}"; do
    # Check for eval usage
    if grep -q 'eval ' "${file}"; then
      log::warning "Potential security issue: eval usage in ${file}"
      ((security_issues++))
    fi
    
    # Check for unquoted variables
    if grep -E '\$[A-Za-z_][A-Za-z0-9_]*(?!["\047])' "${file}" > /dev/null; then
      log::debug "Potential issue: unquoted variables in ${file}"
    fi
  done
  
  if [[ ${security_issues} -gt 0 ]]; then
    ((CRITICAL_ISSUES += security_issues))
  fi
}

# ============================================================================
# PYTHON ANALYSIS
# ============================================================================
analyze::python() {
  log::section "Analyzing Python Code"
  
  # Check if Python files exist
  if ! compgen -G "${PROJECT_ROOT}/**/*.py" > /dev/null 2>&1; then
    log::info "No Python files found"
    return 0
  fi
  
  # Pylint analysis
  if util::command_exists pylint; then
    log::info "Running Pylint..."
    if ! pylint "${PROJECT_ROOT}" --exit-zero --output-format=parseable; then
      ((TOTAL_ISSUES++))
    fi
  else
    log::debug "Pylint not installed (pip install pylint)"
  fi
  
  # Bandit security analysis
  if util::command_exists bandit; then
    log::info "Running Bandit security analysis..."
    if ! bandit -r "${PROJECT_ROOT}" -f json -o /tmp/bandit-report.json 2>/dev/null; then
      log::warning "Bandit found security issues"
      ((CRITICAL_ISSUES++))
    else
      log::success "Bandit: No security issues found"
    fi
  else
    log::debug "Bandit not installed (pip install bandit)"
  fi
  
  # Mypy type checking
  if util::command_exists mypy; then
    log::info "Running Mypy type checking..."
    if ! mypy "${PROJECT_ROOT}" --ignore-missing-imports; then
      ((WARNINGS++))
    fi
  else
    log::debug "Mypy not installed (pip install mypy)"
  fi
  
  # Radon complexity analysis
  if util::command_exists radon; then
    log::info "Running complexity analysis..."
    radon cc "${PROJECT_ROOT}" -s -n C
    radon mi "${PROJECT_ROOT}" -s
  else
    log::debug "Radon not installed (pip install radon)"
  fi
}

# ============================================================================
# JAVASCRIPT/TYPESCRIPT ANALYSIS
# ============================================================================
analyze::javascript() {
  log::section "Analyzing JavaScript/TypeScript"
  
  # Check for package.json
  if [[ ! -f "${PROJECT_ROOT}/package.json" ]]; then
    log::info "No package.json found"
    return 0
  fi
  
  # ESLint analysis
  if [[ -f "${PROJECT_ROOT}/.eslintrc.json" ]] || [[ -f "${PROJECT_ROOT}/.eslintrc.js" ]]; then
    log::info "Running ESLint..."
    if ! npx eslint . --format=unix; then
      ((TOTAL_ISSUES++))
    fi
  else
    log::debug "ESLint configuration not found"
  fi
  
  # TypeScript compiler check
  if [[ -f "${PROJECT_ROOT}/tsconfig.json" ]]; then
    log::info "Running TypeScript compiler checks..."
    if ! npx tsc --noEmit; then
      ((TOTAL_ISSUES++))
    fi
  fi
  
  # JSHint if available
  if util::command_exists jshint || [[ -f "${PROJECT_ROOT}/node_modules/.bin/jshint" ]]; then
    log::info "Running JSHint..."
    npx jshint . || ((WARNINGS++))
  fi
}

# ============================================================================
# GO ANALYSIS
# ============================================================================
analyze::go() {
  log::section "Analyzing Go Code"
  
  # Check for Go files
  if ! compgen -G "${PROJECT_ROOT}/**/*.go" > /dev/null 2>&1; then
    log::info "No Go files found"
    return 0
  fi
  
  if ! util::command_exists go; then
    log::warning "Go not found - skipping Go analysis"
    return 0
  fi
  
  # Go vet
  log::info "Running go vet..."
  if ! go vet ./...; then
    ((TOTAL_ISSUES++))
  fi
  
  # Staticcheck if available
  if util::command_exists staticcheck; then
    log::info "Running staticcheck..."
    if ! staticcheck ./...; then
      ((TOTAL_ISSUES++))
    fi
  else
    log::debug "Staticcheck not installed (go install honnef.co/go/tools/cmd/staticcheck@latest)"
  fi
  
  # Gosec security analysis
  if util::command_exists gosec; then
    log::info "Running gosec security analysis..."
    if ! gosec -fmt=json -out=/tmp/gosec-report.json ./...; then
      ((CRITICAL_ISSUES++))
    fi
  else
    log::debug "Gosec not installed (go install github.com/securego/gosec/v2/cmd/gosec@latest)"
  fi
}

# ============================================================================
# DEPENDENCY ANALYSIS
# ============================================================================
analyze::dependencies() {
  log::section "Analyzing Dependencies"
  
  # NPM audit for JavaScript
  if [[ -f "${PROJECT_ROOT}/package-lock.json" ]]; then
    log::info "Running npm audit..."
    npm audit --json > /tmp/npm-audit.json 2>/dev/null || true
    
    local vulns
    vulns=$(jq '.metadata.vulnerabilities.total' /tmp/npm-audit.json 2>/dev/null || echo "0")
    if [[ ${vulns} -gt 0 ]]; then
      log::warning "npm audit found ${vulns} vulnerabilities"
      ((CRITICAL_ISSUES += vulns))
    else
      log::success "npm audit: No vulnerabilities"
    fi
  fi
  
  # pip-audit for Python
  if [[ -f "${PROJECT_ROOT}/requirements.txt" ]] && util::command_exists pip-audit; then
    log::info "Running pip-audit..."
    if ! pip-audit -r "${PROJECT_ROOT}/requirements.txt"; then
      ((CRITICAL_ISSUES++))
    fi
  fi
  
  # Go mod vulnerabilities
  if [[ -f "${PROJECT_ROOT}/go.mod" ]]; then
    log::info "Checking Go module vulnerabilities..."
    if util::command_exists nancy; then
      go list -json -m all | nancy sleuth
    elif util::command_exists govulncheck; then
      govulncheck ./...
    fi
  fi
}

# ============================================================================
# CODE METRICS
# ============================================================================
analyze::metrics() {
  log::section "Code Metrics"
  
  # Count lines of code
  if util::command_exists cloc; then
    log::info "Analyzing code statistics..."
    cloc "${PROJECT_ROOT}" --exclude-dir=node_modules,vendor,.git,.venv
  elif util::command_exists tokei; then
    log::info "Analyzing code statistics..."
    tokei "${PROJECT_ROOT}"
  else
    log::debug "No code counter installed (brew install cloc or tokei)"
  fi
  
  # Git statistics
  if [[ -d "${PROJECT_ROOT}/.git" ]]; then
    log::info "Git repository statistics:"
    echo "  Total commits: $(git rev-list --all --count)"
    echo "  Contributors: $(git shortlog -sn | wc -l)"
    echo "  Active branches: $(git branch -r | wc -l)"
  fi
}

# ============================================================================
# GENERATE REPORT
# ============================================================================
generate_report() {
  log::section "Analysis Report"
  
  local status="PASSED"
  local color="${COLOR_GREEN}"
  
  if [[ ${CRITICAL_ISSUES} -gt 0 ]]; then
    status="FAILED"
    color="${COLOR_RED}"
  elif [[ ${TOTAL_ISSUES} -gt 0 ]]; then
    status="NEEDS ATTENTION"
    color="${COLOR_YELLOW}"
  fi
  
  cat <<EOF
${COLOR_CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${COLOR_RESET}
  Static Analysis Results
${COLOR_CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${COLOR_RESET}

  Status:              ${color}${status}${COLOR_RESET}
  
  Critical Issues:     ${COLOR_RED}${CRITICAL_ISSUES}${COLOR_RESET}
  Total Issues:        ${COLOR_YELLOW}${TOTAL_ISSUES}${COLOR_RESET}
  Warnings:           ${COLOR_YELLOW}${WARNINGS}${COLOR_RESET}
  Info:               ${INFO_ISSUES}
  
${COLOR_CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${COLOR_RESET}
EOF
  
  if [[ "${OUTPUT_FORMAT}" == "json" ]]; then
    cat <<EOF > analysis-report.json
{
  "status": "${status}",
  "critical_issues": ${CRITICAL_ISSUES},
  "total_issues": ${TOTAL_ISSUES},
  "warnings": ${WARNINGS},
  "info": ${INFO_ISSUES},
  "timestamp": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")"
}
EOF
    log::info "JSON report saved to analysis-report.json"
  fi
}

# ============================================================================
# MAIN EXECUTION
# ============================================================================
main() {
  log::info "Starting static analysis..."
  
  # Run all analyzers
  analyze::shell
  analyze::python
  analyze::javascript
  analyze::go
  analyze::dependencies
  analyze::metrics
  
  # Generate report
  generate_report
  
  # Exit with appropriate code
  if [[ ${CRITICAL_ISSUES} -gt 0 ]]; then
    log::error "Critical issues found"
    exit ${EXIT_CRITICAL_ISSUES}
  elif [[ ${TOTAL_ISSUES} -gt 0 ]]; then
    log::warning "Issues found that need attention"
    exit ${EXIT_ISSUES_FOUND}
  else
    log::success "Analysis complete - no issues found!"
    exit ${EXIT_SUCCESS}
  fi
}

# Run main function
main "$@"