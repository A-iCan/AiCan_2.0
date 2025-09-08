#!/usr/bin/env bash
# modules/test/main.sh - Testing Module
# Comprehensive testing framework for Tu orchestrator and applications

set -euo pipefail

# Source the mandatory 88/88 test suite
if [[ -f "${TU_MODULES_DIR}/test/test_88_suite.sh" ]]; then
  source "${TU_MODULES_DIR}/test/test_88_suite.sh"
fi

readonly MODULE_NAME="test"
readonly MODULE_VERSION="1.0"
readonly MODULE_DESCRIPTION="Run tests for framework and applications"

# Function: module_execute
# Description: Standardized entry point for testing operations
# Arguments: $1 (scope: all|framework|modules|apps), $2... (specific targets)
module_execute() {
  local scope="${1:-all}"
  shift || true
  local targets=("$@")

  log "INFO" "Starting test execution - scope: $scope"

  case "$scope" in
    all)
      run_all_tests "${targets[@]+"${targets[@]}"}"
      ;;
    framework)
      run_framework_tests "${targets[@]+"${targets[@]}"}"
      ;;
    modules)
      run_module_tests "${targets[@]+"${targets[@]}"}"
      ;;
    apps)
      run_application_tests "${targets[@]+"${targets[@]}"}"
      ;;
    "88"|"mandatory"|"production")
      # Run the mandatory 88/88 test suite
      run_88_test_suite
      ;;
    *)
      log "ERROR" "Unknown test scope: $scope"
      show_test_usage
      return 1
      ;;
  esac
}

# Function: show_test_usage
# Description: Display testing usage information
show_test_usage() {
  cat << 'EOF'
Tu Testing Module Usage:
=======================

SCOPES:
  all         Run all available tests
  framework   Test Tu orchestrator framework
  modules     Test specific modules
  apps        Test applications

EXAMPLES:
  tu test all                    # Run all tests
  tu test framework              # Test framework only
  tu test modules bootstrap      # Test bootstrap module
  tu test apps aican-fly         # Test specific app

OPTIONS:
  --verbose                      # Detailed test output
  --parallel                     # Run tests in parallel where possible
  --coverage                     # Generate coverage reports
EOF
}

# Function: run_all_tests
# Description: Execute comprehensive test suite
run_all_tests() {
  local targets=("$@")

  log "SYSTEM" "🧪 Tu Orchestrator - Comprehensive Test Suite"
  log "INFO" "======================================================"

  local test_start_time
  test_start_time=$(date +%s)

  local total_tests=0
  local passed_tests=0
  local failed_tests=0

  # Framework tests
  log "INFO" "Phase 1: Framework Tests"
  local framework_result
  if run_framework_tests "${targets[@]+"${targets[@]}"}"; then
    framework_result="PASSED"
    log "SUCCESS" "✅ Framework tests: PASSED"
  else
    framework_result="FAILED"
    log "ERROR" "❌ Framework tests: FAILED"
  fi
  total_tests=$((total_tests + 1))
  [[ "$framework_result" == "PASSED" ]] && passed_tests=$((passed_tests + 1)) || failed_tests=$((failed_tests + 1))

  # Module tests
  log "INFO" "Phase 2: Module Tests"
  local modules_result
  if run_module_tests "${targets[@]+"${targets[@]}"}"; then
    modules_result="PASSED"
    log "SUCCESS" "✅ Module tests: PASSED"
  else
    modules_result="FAILED"
    log "ERROR" "❌ Module tests: FAILED"
  fi
  total_tests=$((total_tests + 1))
  [[ "$modules_result" == "PASSED" ]] && passed_tests=$((passed_tests + 1)) || failed_tests=$((failed_tests + 1))

  # Application tests
  log "INFO" "Phase 3: Application Tests"
  local apps_result
  if run_application_tests "${targets[@]+"${targets[@]}"}"; then
    apps_result="PASSED"
    log "SUCCESS" "✅ Application tests: PASSED"
  else
    apps_result="FAILED"
    log "ERROR" "❌ Application tests: FAILED"
  fi
  total_tests=$((total_tests + 1))
  [[ "$apps_result" == "PASSED" ]] && passed_tests=$((passed_tests + 1)) || failed_tests=$((failed_tests + 1))

  # Test summary
  local test_end_time
  test_end_time=$(date +%s)
  local test_duration=$((test_end_time - test_start_time))

  log "SYSTEM" "📊 Test Suite Summary"
  log "INFO" "====================="
  log "INFO" "Total Test Phases: $total_tests"
  log "INFO" "Passed: $passed_tests"
  log "INFO" "Failed: $failed_tests"
  log "INFO" "Duration: ${test_duration}s"
  log "INFO" ""
  log "INFO" "Detailed Results:"
  log "INFO" "  Framework: $framework_result"
  log "INFO" "  Modules: $modules_result"
  log "INFO" "  Applications: $apps_result"

  if [[ $failed_tests -eq 0 ]]; then
    log "SUCCESS" "🎉 All test phases passed! (${passed_tests}/${total_tests})"
    return 0
  else
    log "ERROR" "⚠️  ${failed_tests}/${total_tests} test phases failed"
    return 1
  fi
}

# Function: run_framework_tests
# Description: Test Tu orchestrator framework components
run_framework_tests() {
  local targets=("$@")

  log "INFO" "Running Tu orchestrator framework tests..."

  local framework_passed=true

  # Test 1: Core library functionality
  log "INFO" "Testing core library functions..."
  if test_core_library; then
    log "SUCCESS" "✅ Core library test passed"
  else
    log "ERROR" "❌ Core library test failed"
    framework_passed=false
  fi

  # Test 2: Tu orchestrator CLI
  log "INFO" "Testing Tu orchestrator CLI..."
  if test_tu_cli; then
    log "SUCCESS" "✅ Tu CLI test passed"
  else
    log "ERROR" "❌ Tu CLI test failed"
    framework_passed=false
  fi

  # Test 3: Module discovery
  log "INFO" "Testing module discovery..."
  if test_module_discovery; then
    log "SUCCESS" "✅ Module discovery test passed"
  else
    log "ERROR" "❌ Module discovery test failed"
    framework_passed=false
  fi

  # Test 4: Error handling
  log "INFO" "Testing error handling..."
  if test_error_handling; then
    log "SUCCESS" "✅ Error handling test passed"
  else
    log "ERROR" "❌ Error handling test failed"
    framework_passed=false
  fi

  return $([ "$framework_passed" == true ])
}

# Function: test_core_library
# Description: Test core library functions
test_core_library() {
  # Test logging function
  if ! log "DEBUG" "Test log message" 2>/dev/null; then
    return 1
  fi

  # Test environment validation
  if ! validate_environment >/dev/null 2>&1; then
    return 1
  fi

  # Test module listing
  if ! list_available_modules >/dev/null 2>&1; then
    return 1
  fi

  return 0
}

# Function: test_tu_cli
# Description: Test Tu orchestrator command-line interface
test_tu_cli() {
  local tu_binary="$TU_ROOT_DIR/bin/tu"

  # Test if tu is executable
  if [[ ! -x "$tu_binary" ]]; then
    log "ERROR" "Tu orchestrator is not executable: $tu_binary"
    return 1
  fi

  # Test help command
  if ! "$tu_binary" help >/dev/null 2>&1; then
    log "ERROR" "Tu help command failed"
    return 1
  fi

  # Test list command
  if ! "$tu_binary" list >/dev/null 2>&1; then
    log "ERROR" "Tu list command failed"
    return 1
  fi

  return 0
}

# Function: test_module_discovery
# Description: Test module discovery mechanism
test_module_discovery() {
  local available_modules
  available_modules=($(list_available_modules))

  if [[ ${#available_modules[@]} -eq 0 ]]; then
    log "ERROR" "No modules discovered"
    return 1
  fi

  # Test that each discovered module has required structure
  for module in "${available_modules[@]}"; do
    if ! module_exists "$module"; then
      log "ERROR" "Module exists check failed for: $module"
      return 1
    fi
  done

  return 0
}

# Function: test_error_handling
# Description: Test error handling and recovery mechanisms
test_error_handling() {
  # Test with a non-existent module
  local tu_binary="$TU_ROOT_DIR/bin/tu"

  # This should fail gracefully
  if "$tu_binary" run non-existent-module >/dev/null 2>&1; then
    log "ERROR" "Error handling test failed - non-existent module should fail"
    return 1
  fi

  return 0
}

# Function: run_module_tests
# Description: Test individual modules
run_module_tests() {
  local targets=("$@")

  log "INFO" "Running module tests..."

  local available_modules
  available_modules=($(list_available_modules))

  local modules_to_test=()
  if [[ ${#targets[@]} -eq 0 ]]; then
    modules_to_test=("${available_modules[@]}")
  else
    modules_to_test=("${targets[@]}")
  fi

  local modules_passed=true
  local tested_count=0
  local passed_count=0

  for module in "${modules_to_test[@]}"; do
    tested_count=$((tested_count + 1))

    log "INFO" "Testing module: $module"

    if test_single_module "$module"; then
      log "SUCCESS" "✅ Module test passed: $module"
      passed_count=$((passed_count + 1))
    else
      log "ERROR" "❌ Module test failed: $module"
      modules_passed=false
    fi
  done

  log "INFO" "Module test summary: ${passed_count}/${tested_count} passed"

  return $([ "$modules_passed" == true ])
}

# Function: test_single_module
# Description: Test a single module's functionality
test_single_module() {
  local module_name="$1"
  local module_dir="$TU_MODULES_DIR/$module_name"
  local module_main="$module_dir/main.sh"

  # Check module structure
  if [[ ! -f "$module_main" ]]; then
    log "ERROR" "Module main.sh not found: $module_main"
    return 1
  fi

  # Source the module
  if ! source "$module_main" 2>/dev/null; then
    log "ERROR" "Failed to source module: $module_main"
    return 1
  fi

  # Test module_execute function exists
  if ! declare -f module_execute >/dev/null; then
    log "ERROR" "Module missing module_execute function: $module_name"
    return 1
  fi

  # Run module's self-test if available
  if declare -f module_test >/dev/null; then
    log "DEBUG" "Running self-test for module: $module_name"
    if module_test; then
      log "DEBUG" "Module self-test passed: $module_name"
    else
      log "ERROR" "Module self-test failed: $module_name"
      return 1
    fi
  fi

  return 0
}

# Function: run_application_tests
# Description: Test applications built with the framework
run_application_tests() {
  local targets=("$@")

  log "INFO" "Running application tests..."

  # Look for test scripts in application directories
  local app_dirs=()
  if [[ -d "$TU_ROOT_DIR/../aicanfly" ]]; then
    while IFS= read -r -d '' app_dir; do
      app_dirs+=("$app_dir")
    done < <(find "$TU_ROOT_DIR/../aicanfly" -name "package.json" -path "*/apps/*" -print0)
  fi

  if [[ ${#app_dirs[@]} -eq 0 ]]; then
    log "WARN" "No applications found to test"
    return 0
  fi

  local apps_passed=true
  local tested_apps=0
  local passed_apps=0

  for app_package in "${app_dirs[@]}"; do
    local app_dir
    app_dir=$(dirname "$app_package")
    local app_name
    app_name=$(basename "$app_dir")

    # Skip if specific targets specified and this isn't one
    if [[ ${#targets[@]} -gt 0 ]]; then
      local should_test=false
      for target in "${targets[@]}"; do
        if [[ "$target" == "$app_name" ]]; then
          should_test=true
          break
        fi
      done
      if [[ "$should_test" == false ]]; then
        continue
      fi
    fi

    tested_apps=$((tested_apps + 1))

    log "INFO" "Testing application: $app_name"

    if test_single_application "$app_dir" "$app_name"; then
      log "SUCCESS" "✅ Application test passed: $app_name"
      passed_apps=$((passed_apps + 1))
    else
      log "ERROR" "❌ Application test failed: $app_name"
      apps_passed=false
    fi
  done

  if [[ $tested_apps -eq 0 ]]; then
    log "WARN" "No applications were tested"
    return 0
  fi

  log "INFO" "Application test summary: ${passed_apps}/${tested_apps} passed"

  return $([ "$apps_passed" == true ])
}

# Function: test_single_application
# Description: Test a single application
test_single_application() {
  local app_dir="$1"
  local app_name="$2"

  # Change to app directory
  if ! cd "$app_dir"; then
    log "ERROR" "Cannot change to app directory: $app_dir"
    return 1
  fi

  # Check for package.json
  if [[ ! -f "package.json" ]]; then
    log "ERROR" "No package.json found in $app_dir"
    return 1
  fi

  # Check for test scripts
  if npm run | grep -q "test"; then
    log "INFO" "Running npm test for $app_name..."
    if npm test; then
      log "SUCCESS" "npm test passed for $app_name"
    else
      log "ERROR" "npm test failed for $app_name"
      return 1
    fi
  else
    log "WARN" "No test script found for $app_name"
  fi

  # Try to build the application
  if npm run | grep -q "build"; then
    log "INFO" "Testing build for $app_name..."
    if npm run build; then
      log "SUCCESS" "Build test passed for $app_name"
    else
      log "ERROR" "Build test failed for $app_name"
      return 1
    fi
  else
    log "WARN" "No build script found for $app_name"
  fi

  return 0
}

# Module self-test function
module_test() {
  log "INFO" "Running test module self-test..."

  # Test that we can run framework tests
  if test_core_library; then
    log "SUCCESS" "Core library test within self-test passed"
  else
    log "ERROR" "Core library test within self-test failed"
    return 1
  fi

  log "SUCCESS" "Test module self-test completed"
}

# Export functions
export -f module_execute module_test
