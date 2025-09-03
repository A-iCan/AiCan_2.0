#!/usr/bin/env bash
# test.sh - Test execution workflow
# Runs all test suites with optional coverage reporting
# Copyright 2024 - AiCan Project

# Source common library
# shellcheck source=/dev/null
source "$(dirname "${BASH_SOURCE[0]}")/../lib/common.sh"

# ============================================================================
# CONFIGURATION
# ============================================================================
readonly COVERAGE_ENABLED="${1:-false}"
readonly TEST_PATTERN="${TEST_PATTERN:-*}"
readonly PARALLEL_TESTS="${PARALLEL_TESTS:-true}"
readonly TEST_TIMEOUT="${TEST_TIMEOUT:-300}"  # 5 minutes default

# Exit codes
readonly EXIT_SUCCESS=0
readonly EXIT_TEST_FAILED=1
readonly EXIT_NO_TESTS=2

# Test results tracking
declare -i TESTS_RUN=0
declare -i TESTS_PASSED=0
declare -i TESTS_FAILED=0
declare -i TESTS_SKIPPED=0

# ============================================================================
# SHELL SCRIPT TESTING (BATS)
# ============================================================================
test::shell() {
  log::section "Shell Script Tests (BATS)"
  
  if ! util::command_exists bats; then
    log::warning "BATS not installed - skipping shell tests (brew install bats-core)"
    return 0
  fi
  
  # Find BATS test files
  local test_files=()
  while IFS= read -r -d '' file; do
    test_files+=("${file}")
  done < <(find "${PROJECT_ROOT}" \
    -type f \
    -name "*.bats" \
    -not -path "*/node_modules/*" \
    -not -path "*/.git/*" \
    -print0)
  
  if [[ ${#test_files[@]} -eq 0 ]]; then
    log::info "No BATS test files found"
    return 0
  fi
  
  log::info "Running ${#test_files[@]} BATS test files..."
  
  # Run BATS tests
  if bats "${test_files[@]}"; then
    log::success "BATS tests passed"
    ((TESTS_PASSED++))
  else
    log::error "BATS tests failed"
    ((TESTS_FAILED++))
    return 1
  fi
  
  ((TESTS_RUN++))
  return 0
}

# ============================================================================
# PYTHON TESTING
# ============================================================================
test::python() {
  log::section "Python Tests"
  
  # Check for Python test files
  if [[ ! -d "${PROJECT_ROOT}/tests" ]] && [[ ! -d "${PROJECT_ROOT}/test" ]]; then
    log::info "No Python test directory found"
    return 0
  fi
  
  if ! util::command_exists python3; then
    log::warning "Python 3 not found - skipping Python tests"
    return 0
  fi
  
  # Detect test framework
  local test_cmd=""
  local coverage_cmd=""
  
  if python3 -m pytest --version &>/dev/null; then
    test_cmd="python3 -m pytest"
    coverage_cmd="python3 -m pytest --cov=${PROJECT_ROOT} --cov-report=term-missing"
    log::info "Using pytest"
  elif python3 -m unittest --version &>/dev/null; then
    test_cmd="python3 -m unittest discover"
    coverage_cmd="python3 -m coverage run -m unittest discover && python3 -m coverage report"
    log::info "Using unittest"
  else
    log::warning "No Python test framework found"
    return 0
  fi
  
  # Run tests
  log::info "Running Python tests..."
  
  if [[ "${COVERAGE_ENABLED}" == "--coverage" ]] || [[ "${COVERAGE_ENABLED}" == "true" ]]; then
    if eval "${coverage_cmd}"; then
      log::success "Python tests passed with coverage"
      ((TESTS_PASSED++))
    else
      log::error "Python tests failed"
      ((TESTS_FAILED++))
      return 1
    fi
  else
    if eval "${test_cmd}"; then
      log::success "Python tests passed"
      ((TESTS_PASSED++))
    else
      log::error "Python tests failed"
      ((TESTS_FAILED++))
      return 1
    fi
  fi
  
  ((TESTS_RUN++))
  return 0
}

# ============================================================================
# JAVASCRIPT/TYPESCRIPT TESTING
# ============================================================================
test::javascript() {
  log::section "JavaScript/TypeScript Tests"
  
  # Check for package.json
  if [[ ! -f "${PROJECT_ROOT}/package.json" ]]; then
    log::info "No package.json found"
    return 0
  fi
  
  # Check for test script in package.json
  if ! jq -e '.scripts.test' "${PROJECT_ROOT}/package.json" &>/dev/null; then
    log::info "No test script defined in package.json"
    return 0
  fi
  
  # Install dependencies if needed
  if [[ ! -d "${PROJECT_ROOT}/node_modules" ]]; then
    log::info "Installing Node.js dependencies..."
    npm install
  fi
  
  # Run tests
  log::info "Running JavaScript/TypeScript tests..."
  
  if [[ "${COVERAGE_ENABLED}" == "--coverage" ]] || [[ "${COVERAGE_ENABLED}" == "true" ]]; then
    # Check for coverage script
    if jq -e '.scripts["test:coverage"]' "${PROJECT_ROOT}/package.json" &>/dev/null; then
      if npm run test:coverage; then
        log::success "JavaScript/TypeScript tests passed with coverage"
        ((TESTS_PASSED++))
      else
        log::error "JavaScript/TypeScript tests failed"
        ((TESTS_FAILED++))
        return 1
      fi
    else
      log::warning "No coverage script found, running regular tests"
      if npm test; then
        log::success "JavaScript/TypeScript tests passed"
        ((TESTS_PASSED++))
      else
        log::error "JavaScript/TypeScript tests failed"
        ((TESTS_FAILED++))
        return 1
      fi
    fi
  else
    if npm test; then
      log::success "JavaScript/TypeScript tests passed"
      ((TESTS_PASSED++))
    else
      log::error "JavaScript/TypeScript tests failed"
      ((TESTS_FAILED++))
      return 1
    fi
  fi
  
  ((TESTS_RUN++))
  return 0
}

# ============================================================================
# GO TESTING
# ============================================================================
test::go() {
  log::section "Go Tests"
  
  # Check for Go files
  if ! compgen -G "${PROJECT_ROOT}/**/*.go" > /dev/null 2>&1; then
    log::info "No Go files found"
    return 0
  fi
  
  if ! util::command_exists go; then
    log::warning "Go not found - skipping Go tests"
    return 0
  fi
  
  log::info "Running Go tests..."
  
  local test_cmd="go test ./..."
  if [[ "${COVERAGE_ENABLED}" == "--coverage" ]] || [[ "${COVERAGE_ENABLED}" == "true" ]]; then
    test_cmd="go test -cover ./..."
  fi
  
  if eval "${test_cmd}"; then
    log::success "Go tests passed"
    ((TESTS_PASSED++))
  else
    log::error "Go tests failed"
    ((TESTS_FAILED++))
    return 1
  fi
  
  ((TESTS_RUN++))
  return 0
}

# ============================================================================
# INTEGRATION TESTS
# ============================================================================
test::integration() {
  log::section "Integration Tests"
  
  # Check for integration test directory
  if [[ ! -d "${PROJECT_ROOT}/tests/integration" ]] && [[ ! -d "${PROJECT_ROOT}/integration-tests" ]]; then
    log::info "No integration test directory found"
    return 0
  fi
  
  log::info "Running integration tests..."
  
  # Look for docker-compose test file
  if [[ -f "${PROJECT_ROOT}/docker-compose.test.yml" ]]; then
    log::info "Using docker-compose for integration tests"
    
    if docker-compose -f docker-compose.test.yml up --abort-on-container-exit --exit-code-from tests; then
      log::success "Integration tests passed"
      ((TESTS_PASSED++))
    else
      log::error "Integration tests failed"
      ((TESTS_FAILED++))
      docker-compose -f docker-compose.test.yml down
      return 1
    fi
    
    docker-compose -f docker-compose.test.yml down
  else
    log::info "No docker-compose test configuration found"
  fi
  
  ((TESTS_RUN++))
  return 0
}

# ============================================================================
# TEST REPORT
# ============================================================================
generate_report() {
  log::section "Test Report"
  
  local total_tests=$((TESTS_PASSED + TESTS_FAILED + TESTS_SKIPPED))
  local pass_rate=0
  
  if [[ ${TESTS_RUN} -gt 0 ]]; then
    pass_rate=$((TESTS_PASSED * 100 / TESTS_RUN))
  fi
  
  cat <<EOF
${COLOR_CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${COLOR_RESET}
  Test Results Summary
${COLOR_CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${COLOR_RESET}

  Test Suites Run:     ${TESTS_RUN}
  Tests Passed:        ${COLOR_GREEN}${TESTS_PASSED}${COLOR_RESET}
  Tests Failed:        ${COLOR_RED}${TESTS_FAILED}${COLOR_RESET}
  Tests Skipped:       ${COLOR_YELLOW}${TESTS_SKIPPED}${COLOR_RESET}
  
  Pass Rate:           ${pass_rate}%
  
${COLOR_CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${COLOR_RESET}
EOF
  
  # Set GitHub Actions output if in CI
  if [[ "${IS_GITHUB_ACTIONS}" == "true" ]]; then
    github::set_output "tests-run" "${TESTS_RUN}"
    github::set_output "tests-passed" "${TESTS_PASSED}"
    github::set_output "tests-failed" "${TESTS_FAILED}"
    github::set_output "pass-rate" "${pass_rate}"
  fi
}

# ============================================================================
# MAIN EXECUTION
# ============================================================================
main() {
  log::info "Starting test workflow..."
  
  # Parse arguments
  local coverage_flag=""
  for arg in "$@"; do
    case "${arg}" in
      --coverage|-c)
        coverage_flag="--coverage"
        log::info "Coverage reporting enabled"
        ;;
    esac
  done
  
  # Run all test suites
  local test_failed=false
  
  test::shell || test_failed=true
  test::python || test_failed=true
  test::javascript || test_failed=true
  test::go || test_failed=true
  
  # Run integration tests only if unit tests pass
  if [[ "${test_failed}" == "false" ]]; then
    test::integration || test_failed=true
  else
    log::warning "Skipping integration tests due to unit test failures"
    ((TESTS_SKIPPED++))
  fi
  
  # Generate report
  generate_report
  
  # Exit with appropriate code
  if [[ "${test_failed}" == "true" ]]; then
    log::error "Test suite failed"
    exit ${EXIT_TEST_FAILED}
  elif [[ ${TESTS_RUN} -eq 0 ]]; then
    log::warning "No tests were run"
    exit ${EXIT_NO_TESTS}
  else
    log::success "All tests passed!"
    exit ${EXIT_SUCCESS}
  fi
}

# Run main function
main "$@"