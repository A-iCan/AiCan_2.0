#!/usr/bin/env bash
# format.sh - Auto-format all code across the project
# Applies consistent formatting using language-specific tools
# Copyright 2024 - AiCan Project

# Source common library
# shellcheck source=/dev/null
source "$(dirname "${BASH_SOURCE[0]}")/../lib/common.sh"

# ============================================================================
# CONFIGURATION
# ============================================================================
# Parse arguments for CI mode
CI_MODE=false
CHECK_ONLY=false
DRY_RUN=false

for arg in "$@"; do
  case "$arg" in
    --ci)
      CI_MODE=true
      CHECK_ONLY=true
      ;;
    --check)
      CHECK_ONLY=true
      ;;
    --dry-run)
      DRY_RUN=true
      ;;
  esac
done

readonly CI_MODE
readonly CHECK_ONLY
readonly DRY_RUN
readonly VERBOSE="${VERBOSE:-false}"

# Exit codes
readonly EXIT_SUCCESS=0
readonly EXIT_FORMAT_FAILED=1

# Track formatting status
FORMAT_FAILED=false
FILES_FORMATTED=0

# ============================================================================
# SHELL SCRIPT FORMATTING
# ============================================================================
format::shell() {
  log::section "Formatting Shell Scripts"
  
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
    -not -path "*/.venv/*" \
    -print0)
  
  if [[ ${#shell_files[@]} -eq 0 ]]; then
    log::info "No shell scripts found"
    return 0
  fi
  
  log::info "Found ${#shell_files[@]} shell scripts"
  
  # Format with shfmt
  if util::command_exists shfmt; then
    if [[ "${CHECK_ONLY}" == "true" ]]; then
      log::info "Checking shell script formatting (CI mode)..."
      if ! shfmt -d -i 2 -ci -bn "${shell_files[@]}"; then
        log::error "Shell scripts need formatting (run without --check to fix)"
        FORMAT_FAILED=true
      else
        log::success "Shell scripts properly formatted"
      fi
    elif [[ "${DRY_RUN}" == "true" ]]; then
      log::info "[DRY RUN] Would format shell scripts"
      shfmt -d -i 2 -ci -bn "${shell_files[@]}"
    else
      log::info "Formatting with shfmt..."
      shfmt -w -i 2 -ci -bn "${shell_files[@]}"
      ((FILES_FORMATTED += ${#shell_files[@]}))
      log::success "Formatted ${#shell_files[@]} shell scripts"
    fi
  else
    log::warning "shfmt not installed (brew install shfmt)"
  fi
}

# ============================================================================
# PYTHON FORMATTING
# ============================================================================
format::python() {
  log::section "Formatting Python Code"
  
  # Check if Python files exist
  if ! compgen -G "${PROJECT_ROOT}/**/*.py" > /dev/null 2>&1; then
    log::info "No Python files found"
    return 0
  fi
  
  local formatted=0
  
  # Format with Black
  if util::command_exists black; then
    if [[ "${CHECK_ONLY}" == "true" ]]; then
      log::info "Checking Python formatting with Black (CI mode)..."
      if ! black --check --diff "${PROJECT_ROOT}" 2>/dev/null; then
        log::error "Python files need formatting (run without --check to fix)"
        FORMAT_FAILED=true
      else
        log::success "Python files properly formatted (Black)"
      fi
    elif [[ "${DRY_RUN}" == "true" ]]; then
      log::info "[DRY RUN] Would format Python files with Black"
      black --check --diff "${PROJECT_ROOT}"
    else
      log::info "Formatting with Black..."
      black "${PROJECT_ROOT}"
      ((formatted++))
    fi
  else
    log::debug "Black not installed (pip install black)"
  fi
  
  # Sort imports with isort
  if util::command_exists isort; then
    if [[ "${CHECK_ONLY}" == "true" ]]; then
      log::info "Checking import sorting with isort (CI mode)..."
      if ! isort --check-only --diff "${PROJECT_ROOT}" 2>/dev/null; then
        log::error "Imports need sorting (run without --check to fix)"
        FORMAT_FAILED=true
      else
        log::success "Imports properly sorted (isort)"
      fi
    elif [[ "${DRY_RUN}" == "true" ]]; then
      log::info "[DRY RUN] Would sort imports with isort"
      isort --check-only --diff "${PROJECT_ROOT}"
    else
      log::info "Sorting imports with isort..."
      isort "${PROJECT_ROOT}"
      ((formatted++))
    fi
  else
    log::debug "isort not installed (pip install isort)"
  fi
  
  # Apply autopep8 for additional fixes
  if util::command_exists autopep8; then
    if [[ "${CHECK_ONLY}" == "true" ]]; then
      log::info "Checking Python code with autopep8 (CI mode)..."
      # autopep8 doesn't have a proper check mode, so we use diff
      if autopep8 --diff -r "${PROJECT_ROOT}" 2>/dev/null | grep -q '^[+-]'; then
        log::error "Python code needs autopep8 fixes (run without --check to fix)"
        FORMAT_FAILED=true
      else
        log::success "Python code passes autopep8 checks"
      fi
    elif [[ "${DRY_RUN}" == "true" ]]; then
      log::info "[DRY RUN] Would apply autopep8 fixes"
      autopep8 --diff -r "${PROJECT_ROOT}"
    else
      log::info "Applying autopep8 fixes..."
      autopep8 --in-place --aggressive --aggressive -r "${PROJECT_ROOT}"
      ((formatted++))
    fi
  else
    log::debug "autopep8 not installed (pip install autopep8)"
  fi
  
  if [[ "${CHECK_ONLY}" != "true" ]] && [[ ${formatted} -gt 0 ]]; then
    ((FILES_FORMATTED++))
    log::success "Python formatting complete"
  fi
}

# ============================================================================
# JAVASCRIPT/TYPESCRIPT FORMATTING
# ============================================================================
format::javascript() {
  log::section "Formatting JavaScript/TypeScript"
  
  # Check for package.json
  if [[ ! -f "${PROJECT_ROOT}/package.json" ]]; then
    log::info "No package.json found"
    return 0
  fi
  
  # Check if node_modules exists
  if [[ ! -d "${PROJECT_ROOT}/node_modules" ]]; then
    log::warning "node_modules not found - run 'npm install' first"
    return 0
  fi
  
  local formatted=0
  
  # Format with Prettier
  if [[ -f "${PROJECT_ROOT}/.prettierrc" ]] || [[ -f "${PROJECT_ROOT}/.prettierrc.json" ]]; then
    if [[ "${CHECK_ONLY}" == "true" ]]; then
      log::info "Checking JavaScript/TypeScript formatting with Prettier (CI mode)..."
      if ! npx prettier --check . 2>/dev/null; then
        log::error "JavaScript/TypeScript files need formatting (run without --check to fix)"
        FORMAT_FAILED=true
      else
        log::success "JavaScript/TypeScript files properly formatted (Prettier)"
      fi
    elif [[ "${DRY_RUN}" == "true" ]]; then
      log::info "[DRY RUN] Would format with Prettier"
      npx prettier --check .
    else
      log::info "Formatting with Prettier..."
      npx prettier --write .
      ((formatted++))
    fi
  else
    log::debug "Prettier configuration not found"
  fi
  
  # Format with ESLint
  if [[ -f "${PROJECT_ROOT}/.eslintrc.json" ]] || [[ -f "${PROJECT_ROOT}/.eslintrc.js" ]]; then
    if [[ "${CHECK_ONLY}" == "true" ]]; then
      log::info "Checking JavaScript/TypeScript with ESLint (CI mode)..."
      if ! npx eslint . 2>/dev/null; then
        log::error "JavaScript/TypeScript files have ESLint issues (run without --check to fix)"
        FORMAT_FAILED=true
      else
        log::success "JavaScript/TypeScript files pass ESLint checks"
      fi
    elif [[ "${DRY_RUN}" == "true" ]]; then
      log::info "[DRY RUN] Would fix with ESLint"
      npx eslint . --fix-dry-run
    else
      log::info "Fixing with ESLint..."
      npx eslint . --fix
      ((formatted++))
    fi
  else
    log::debug "ESLint configuration not found"
  fi
  
  if [[ "${CHECK_ONLY}" != "true" ]] && [[ ${formatted} -gt 0 ]]; then
    ((FILES_FORMATTED++))
    log::success "JavaScript/TypeScript formatting complete"
  fi
}

# ============================================================================
# GO FORMATTING
# ============================================================================
format::go() {
  log::section "Formatting Go Code"
  
  # Check for Go files
  if ! compgen -G "${PROJECT_ROOT}/**/*.go" > /dev/null 2>&1; then
    log::info "No Go files found"
    return 0
  fi
  
  if ! util::command_exists go; then
    log::warning "Go not found - skipping Go formatting"
    return 0
  fi
  
  if [[ "${CHECK_ONLY}" == "true" ]]; then
    log::info "Checking Go formatting (CI mode)..."
    local format_needed=false
    
    # Check gofmt formatting
    if gofmt -d . 2>/dev/null | grep -q '^diff'; then
      log::error "Go files need gofmt formatting (run without --check to fix)"
      FORMAT_FAILED=true
      format_needed=true
    fi
    
    # Check goimports if available
    if util::command_exists goimports; then
      if goimports -d . 2>/dev/null | grep -q '^diff'; then
        log::error "Go files need goimports formatting (run without --check to fix)"
        FORMAT_FAILED=true
        format_needed=true
      fi
    fi
    
    if [[ "${format_needed}" != "true" ]]; then
      log::success "Go files properly formatted"
    fi
  elif [[ "${DRY_RUN}" == "true" ]]; then
    log::info "[DRY RUN] Would format Go files"
    gofmt -d .
    if util::command_exists goimports; then
      goimports -d .
    fi
  else
    log::info "Formatting Go code..."
    gofmt -w .
    go fmt ./...
    
    # Run goimports if available
    if util::command_exists goimports; then
      goimports -w .
    fi
    
    ((FILES_FORMATTED++))
    log::success "Go formatting complete"
  fi
}

# ============================================================================
# YAML FORMATTING
# ============================================================================
format::yaml() {
  log::section "Formatting YAML Files"
  
  # Find YAML files
  local yaml_files=()
  while IFS= read -r -d '' file; do
    yaml_files+=("${file}")
  done < <(find "${PROJECT_ROOT}" \
    -type f \
    \( -name "*.yml" -o -name "*.yaml" \) \
    -not -path "*/node_modules/*" \
    -not -path "*/.git/*" \
    -not -path "*/vendor/*" \
    -print0)
  
  if [[ ${#yaml_files[@]} -eq 0 ]]; then
    log::info "No YAML files found"
    return 0
  fi
  
  log::info "Found ${#yaml_files[@]} YAML files"
  
  # Format with prettier if available
  if util::command_exists prettier; then
    if [[ "${CHECK_ONLY}" == "true" ]]; then
      log::info "Checking YAML formatting with Prettier (CI mode)..."
      if ! prettier --check "${yaml_files[@]}" 2>/dev/null; then
        log::error "YAML files need formatting (run without --check to fix)"
        FORMAT_FAILED=true
      else
        log::success "YAML files properly formatted (${#yaml_files[@]} files)"
      fi
    elif [[ "${DRY_RUN}" == "true" ]]; then
      log::info "[DRY RUN] Would format YAML files"
      prettier --check "${yaml_files[@]}"
    else
      log::info "Formatting YAML files..."
      prettier --write "${yaml_files[@]}"
      ((FILES_FORMATTED += ${#yaml_files[@]}))
      log::success "Formatted ${#yaml_files[@]} YAML files"
    fi
  else
    log::debug "Prettier not installed for YAML formatting"
  fi
}

# ============================================================================
# MARKDOWN FORMATTING
# ============================================================================
format::markdown() {
  log::section "Formatting Markdown Files"
  
  # Find Markdown files
  local md_files=()
  while IFS= read -r -d '' file; do
    md_files+=("${file}")
  done < <(find "${PROJECT_ROOT}" \
    -type f \
    -name "*.md" \
    -not -path "*/node_modules/*" \
    -not -path "*/.git/*" \
    -not -path "*/vendor/*" \
    -print0)
  
  if [[ ${#md_files[@]} -eq 0 ]]; then
    log::info "No Markdown files found"
    return 0
  fi
  
  log::info "Found ${#md_files[@]} Markdown files"
  
  # Format with prettier if available
  if util::command_exists prettier; then
    if [[ "${CHECK_ONLY}" == "true" ]]; then
      log::info "Checking Markdown formatting with Prettier (CI mode)..."
      if ! prettier --check "${md_files[@]}" 2>/dev/null; then
        log::error "Markdown files need formatting (run without --check to fix)"
        FORMAT_FAILED=true
      else
        log::success "Markdown files properly formatted (${#md_files[@]} files)"
      fi
    elif [[ "${DRY_RUN}" == "true" ]]; then
      log::info "[DRY RUN] Would format Markdown files"
      prettier --check "${md_files[@]}"
    else
      log::info "Formatting Markdown files..."
      prettier --write "${md_files[@]}"
      ((FILES_FORMATTED += ${#md_files[@]}))
      log::success "Formatted ${#md_files[@]} Markdown files"
    fi
  elif util::command_exists markdownlint; then
    if [[ "${CHECK_ONLY}" == "true" ]]; then
      log::info "Checking Markdown with markdownlint (CI mode)..."
      if ! markdownlint "${md_files[@]}" 2>/dev/null; then
        log::error "Markdown files have linting issues (run without --check to fix)"
        FORMAT_FAILED=true
      else
        log::success "Markdown files pass linting checks (${#md_files[@]} files)"
      fi
    elif [[ "${DRY_RUN}" == "true" ]]; then
      log::info "[DRY RUN] Would fix Markdown files"
      markdownlint "${md_files[@]}"
    else
      log::info "Fixing Markdown with markdownlint..."
      markdownlint --fix "${md_files[@]}"
      ((FILES_FORMATTED += ${#md_files[@]}))
      log::success "Fixed ${#md_files[@]} Markdown files"
    fi
  else
    log::debug "No Markdown formatter installed"
  fi
}

# ============================================================================
# JSON FORMATTING
# ============================================================================
format::json() {
  log::section "Formatting JSON Files"
  
  # Find JSON files
  local json_files=()
  while IFS= read -r -d '' file; do
    json_files+=("${file}")
  done < <(find "${PROJECT_ROOT}" \
    -type f \
    -name "*.json" \
    -not -path "*/node_modules/*" \
    -not -path "*/.git/*" \
    -not -path "*/vendor/*" \
    -not -path "*/package-lock.json" \
    -print0)
  
  if [[ ${#json_files[@]} -eq 0 ]]; then
    log::info "No JSON files found"
    return 0
  fi
  
  log::info "Found ${#json_files[@]} JSON files"
  
  # Format with jq
  if util::command_exists jq; then
    if [[ "${CHECK_ONLY}" == "true" ]]; then
      log::info "Checking JSON formatting with jq (CI mode)..."
      local format_needed=false
      for file in "${json_files[@]}"; do
        # Check if formatting would change the file
        if ! jq '.' "${file}" 2>/dev/null | cmp -s "${file}" -; then
          log::error "JSON file needs formatting: ${file}"
          FORMAT_FAILED=true
          format_needed=true
        fi
      done
      
      if [[ "${format_needed}" != "true" ]]; then
        log::success "JSON files properly formatted (${#json_files[@]} files)"
      fi
    elif [[ "${DRY_RUN}" == "true" ]]; then
      log::info "[DRY RUN] Would format JSON files"
      for file in "${json_files[@]}"; do
        echo "Would format: ${file}"
        jq '.' "${file}" >/dev/null 2>&1 || log::warning "Invalid JSON: ${file}"
      done
    else
      log::info "Formatting JSON files..."
      local formatted_count=0
      for file in "${json_files[@]}"; do
        # Format and preserve original if successful
        if jq '.' "${file}" > "${file}.tmp" 2>/dev/null; then
          mv "${file}.tmp" "${file}"
          ((formatted_count++))
        else
          rm -f "${file}.tmp"
          log::warning "Failed to format: ${file}"
        fi
      done
      ((FILES_FORMATTED += formatted_count))
      log::success "Formatted ${formatted_count}/${#json_files[@]} JSON files"
    fi
  else
    log::debug "jq not installed for JSON formatting"
  fi
}

# ============================================================================
# SUMMARY REPORT
# ============================================================================
generate_report() {
  log::section "Format Summary"
  
  cat <<EOF
${COLOR_CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${COLOR_RESET}
  Formatting Complete
${COLOR_CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${COLOR_RESET}

  Files Formatted:     ${COLOR_GREEN}${FILES_FORMATTED}${COLOR_RESET}
  Dry Run:            ${DRY_RUN}
  
${COLOR_CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${COLOR_RESET}
EOF
}

# ============================================================================
# MAIN EXECUTION
# ============================================================================
main() {
  log::info "Starting code formatting..."
  
  # Parse arguments
  local dry_run=""
  for arg in "$@"; do
    case "${arg}" in
      --dry-run|-n)
        dry_run="--dry-run"
        log::info "Running in dry-run mode"
        ;;
    esac
  done
  
  # Run all formatters
  format::shell
  format::python
  format::javascript
  format::go
  format::yaml
  format::markdown
  format::json
  
  # Generate report
  generate_report
  
  # Exit status
  if [[ "${FORMAT_FAILED}" == "true" ]]; then
    log::error "Some formatting operations failed"
    exit ${EXIT_FORMAT_FAILED}
  else
    log::success "All formatting complete!"
    exit ${EXIT_SUCCESS}
  fi
}

# Run main function
main "$@"