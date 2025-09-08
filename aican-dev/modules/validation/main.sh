#!/usr/bin/env bash
# modules/validation/main.sh - System Validation Module
# Comprehensive validation of Tu orchestrator framework components

set -euo pipefail

readonly MODULE_NAME="validation"
readonly MODULE_VERSION="1.0"
readonly MODULE_DESCRIPTION="Validate Tu orchestrator framework integrity"

# Function: module_execute
# Description: Standardized entry point for system validation
# Arguments: $1 (scope: all|framework|modules|agents), $2... (specific targets)
module_execute() {
  local scope="${1:-all}"
  shift || true
  local targets=("$@")

  log "INFO" "Starting system validation - scope: $scope"

  local validation_passed=true

  case "$scope" in
    all)
      validate_framework || validation_passed=false
      validate_modules || validation_passed=false
      validate_agents || validation_passed=false
      ;;
    framework)
      validate_framework || validation_passed=false
      ;;
    modules)
      validate_modules "${targets[@]}" || validation_passed=false
      ;;
    agents)
      validate_agents "${targets[@]}" || validation_passed=false
      ;;
    *)
      log "ERROR" "Unknown validation scope: $scope"
      log "INFO" "Available scopes: all, framework, modules, agents"
      return 1
      ;;
  esac

  if [[ "$validation_passed" == true ]]; then
    log "SUCCESS" "🎉 All validations passed"
    return 0
  else
    log "ERROR" "⚠️  Some validations failed"
    return 1
  fi
}

# Function: validate_framework
# Description: Validate core framework structure and dependencies
validate_framework() {
  log "INFO" "Validating Tu orchestrator framework..."

  local framework_passed=true

  # Check framework directories
  local required_dirs=(
    "$TU_ROOT_DIR"
    "$TU_LIB_DIR"
    "$TU_MODULES_DIR"
    "$TU_ROOT_DIR/bin"
  )

  log "INFO" "Checking framework directory structure..."
  for dir in "${required_dirs[@]}"; do
    if [[ -d "$dir" ]]; then
      log "SUCCESS" "✅ Directory exists: $dir"
    else
      log "ERROR" "❌ Missing directory: $dir"
      framework_passed=false
    fi
  done

  # Check core files
  local required_files=(
    "$TU_ROOT_DIR/bin/tu"
    "$TU_LIB_DIR/core.sh"
  )

  log "INFO" "Checking core framework files..."
  for file in "${required_files[@]}"; do
    if [[ -f "$file" ]]; then
      log "SUCCESS" "✅ File exists: $file"

      # Check if tu is executable
      if [[ "$file" == "$TU_ROOT_DIR/bin/tu" && -x "$file" ]]; then
        log "SUCCESS" "✅ Tu orchestrator is executable"
      elif [[ "$file" == "$TU_ROOT_DIR/bin/tu" ]]; then
        log "ERROR" "❌ Tu orchestrator is not executable"
        framework_passed=false
      fi
    else
      log "ERROR" "❌ Missing file: $file"
      framework_passed=false
    fi
  done

  # Validate core library functions
  log "INFO" "Validating core library functions..."
  if validate_core_library; then
    log "SUCCESS" "✅ Core library functions validated"
  else
    log "ERROR" "❌ Core library validation failed"
    framework_passed=false
  fi

  # Check system prerequisites
  log "INFO" "Checking system prerequisites..."
  if check_prerequisites; then
    log "SUCCESS" "✅ System prerequisites satisfied"
  else
    log "ERROR" "❌ Missing system prerequisites"
    framework_passed=false
  fi

  return $([ "$framework_passed" == true ])
}

# Function: validate_core_library
# Description: Test core library functions are working
validate_core_library() {
  # Test log function (it's being used here, so if this runs, it works)
  log "DEBUG" "Testing log function - if you see this, it works"

  # Test list_available_modules function
  if declare -f list_available_modules >/dev/null; then
    local modules
    modules=$(list_available_modules)
    log "DEBUG" "Found $(echo "$modules" | wc -l) modules via list_available_modules"
  else
    log "ERROR" "list_available_modules function not available"
    return 1
  fi

  # Test module_exists function
  if declare -f module_exists >/dev/null; then
    log "DEBUG" "module_exists function available"
  else
    log "ERROR" "module_exists function not available"
    return 1
  fi

  return 0
}

# Function: validate_modules
# Description: Validate module structure and implementation
validate_modules() {
  local targets=("$@")

  log "INFO" "Validating Tu orchestrator modules..."

  local modules_passed=true
  local available_modules
  available_modules=($(list_available_modules))

  if [[ ${#available_modules[@]} -eq 0 ]]; then
    log "ERROR" "No modules found in $TU_MODULES_DIR"
    return 1
  fi

  local modules_to_validate=()
  if [[ ${#targets[@]} -eq 0 ]]; then
    modules_to_validate=("${available_modules[@]}")
  else
    modules_to_validate=("${targets[@]}")
  fi

  for module in "${modules_to_validate[@]}"; do
    log "INFO" "Validating module: $module"

    if validate_single_module "$module"; then
      log "SUCCESS" "✅ Module valid: $module"
    else
      log "ERROR" "❌ Module invalid: $module"
      modules_passed=false
    fi
  done

  return $([ "$modules_passed" == true ])
}

# Function: validate_single_module
# Description: Validate structure and implementation of a single module
validate_single_module() {
  local module_name="$1"
  local module_dir="$TU_MODULES_DIR/$module_name"
  local module_main="$module_dir/main.sh"

  # Check module directory exists
  if [[ ! -d "$module_dir" ]]; then
    log "ERROR" "Module directory not found: $module_dir"
    return 1
  fi

  # Check main.sh exists and is executable
  if [[ ! -f "$module_main" ]]; then
    log "ERROR" "Module main.sh not found: $module_main"
    return 1
  fi

  # Source the module and check for required functions
  if ! source "$module_main" 2>/dev/null; then
    log "ERROR" "Failed to source module: $module_main"
    return 1
  fi

  # Check for required module_execute function
  if ! declare -f module_execute >/dev/null; then
    log "ERROR" "Module missing required 'module_execute' function: $module_name"
    return 1
  fi

  # Check for optional module_test function
  if declare -f module_test >/dev/null; then
    log "DEBUG" "Module has test function: $module_name"
  fi

  # Check shell script syntax
  if ! bash -n "$module_main"; then
    log "ERROR" "Module has syntax errors: $module_main"
    return 1
  fi

  log "DEBUG" "Module validation passed: $module_name"
  return 0
}

# Function: validate_agents
# Description: Validate platform agents availability and health
validate_agents() {
  local targets=("$@")

  log "INFO" "Validating platform agents..."

  # Use the agents module to check agent health
  if module_exists "agents"; then
    local agents_module="$TU_MODULES_DIR/agents/main.sh"
    source "$agents_module"

    if [[ ${#targets[@]} -eq 0 ]]; then
      # Validate all agents
      if check_agents_health "all"; then
        log "SUCCESS" "✅ All platform agents validated"
        return 0
      else
        log "ERROR" "❌ Some platform agents failed validation"
        return 1
      fi
    else
      # Validate specific agents
      if check_agents_health "${targets[@]}"; then
        log "SUCCESS" "✅ Specified platform agents validated"
        return 0
      else
        log "ERROR" "❌ Some specified agents failed validation"
        return 1
      fi
    fi
  else
    log "ERROR" "Agents module not found - cannot validate platform agents"
    return 1
  fi
}

# Function: generate_validation_report
# Description: Generate comprehensive validation report
generate_validation_report() {
  local report_file="${TU_ROOT_DIR}/validation_report.txt"

  log "INFO" "Generating validation report: $report_file"

  {
    echo "Tu Orchestrator Framework Validation Report"
    echo "==========================================="
    echo "Generated: $(date)"
    echo "Framework Root: $TU_ROOT_DIR"
    echo ""

    echo "Framework Status:"
    if validate_framework >/dev/null 2>&1; then
      echo "  ✅ Framework: PASSED"
    else
      echo "  ❌ Framework: FAILED"
    fi

    echo ""
    echo "Module Status:"
    local available_modules
    available_modules=($(list_available_modules))
    for module in "${available_modules[@]}"; do
      if validate_single_module "$module" >/dev/null 2>&1; then
        echo "  ✅ Module $module: PASSED"
      else
        echo "  ❌ Module $module: FAILED"
      fi
    done

    echo ""
    echo "System Information:"
    echo "  OS: $(uname -s)"
    echo "  Shell: $SHELL"
    echo "  User: $(whoami)"
    echo "  Available Modules: ${#available_modules[@]}"

  } > "$report_file"

  log "SUCCESS" "Validation report generated: $report_file"
}

# Module self-test function
module_test() {
  log "INFO" "Running validation module self-test..."

  # Test framework validation (this will test many components)
  if validate_framework >/dev/null 2>&1; then
    log "SUCCESS" "Framework validation test passed"
  else
    log "ERROR" "Framework validation test failed"
    return 1
  fi

  # Test module validation on self
  if validate_single_module "validation" >/dev/null 2>&1; then
    log "SUCCESS" "Self-validation test passed"
  else
    log "ERROR" "Self-validation test failed"
    return 1
  fi

  log "SUCCESS" "Validation module self-test completed"
}

# Export functions
export -f module_execute module_test generate_validation_report
