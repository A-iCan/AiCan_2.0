#!/usr/bin/env bash
# lint.sh - Code linting and style checking workflow
# Runs various linters based on detected languages and frameworks
# Copyright 2024 - AiCan Project

# Source common library
# shellcheck source=/dev/null
source "$(dirname "${BASH_SOURCE[0]}")/../lib/common.sh"

# ============================================================================
# CONFIGURATION
# ============================================================================
readonly FIX_MODE="${1:-check}"  # 'check' or '--fix'
readonly LINT_PARALLEL="${PARALLEL:-true}"
readonly MAX_WARNINGS="${MAX_WARNINGS:-10}"

# Exit codes
readonly EXIT_SUCCESS=0
readonly EXIT_LINT_ERRORS=1
readonly EXIT_TOOL_MISSING=2

# Track overall status
LINT_FAILED=false

# ============================================================================
# SHELL SCRIPT LINTING
# ============================================================================
lint::shell() {
  log::section "Shell Scripts"
  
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
  
  # Run ShellCheck
  if util::command_exists shellcheck; then
    log::info "Running ShellCheck..."
    if ! shellcheck -x -S warning "${shell_files[@]}"; then
      LINT_FAILED=true
      log::error "ShellCheck found issues"
    else
      log::success "ShellCheck passed"
    fi
  else
    log::warning "ShellCheck not installed (brew install shellcheck)"
  fi
  
  # Run shfmt
  if util::command_exists shfmt; then
    log::info "Running shfmt..."
    if [[ "${FIX_MODE}" == "--fix" ]]; then
      shfmt -w -i 2 -ci -bn "${shell_files[@]}"
      log::success "Shell scripts formatted"
    else
      if ! shfmt -d -i 2 -ci -bn "${shell_files[@]}"; then
        LINT_FAILED=true
        log::error "shfmt found formatting issues (run with --fix to auto-format)"
      else
        log::success "shfmt passed"
      fi
    fi
  else
    log::warning "shfmt not installed (brew install shfmt)"
  fi
}

# ============================================================================
# PYTHON LINTING
# ============================================================================
lint::python() {
  log::section "Python"
  
  # Check if Python files exist
  if ! compgen -G "${PROJECT_ROOT}/**/*.py" > /dev/null 2>&1; then
    log::info "No Python files found"
    return 0
  fi
  
  # Run Black
  if util::command_exists black; then
    log::info "Running Black..."
    if [[ "${FIX_MODE}" == "--fix" ]]; then
      black "${PROJECT_ROOT}"
      log::success "Python files formatted"
    else
      if ! black --check "${PROJECT_ROOT}"; then
        LINT_FAILED=true
        log::error "Black found formatting issues (run with --fix to auto-format)"
      else
        log::success "Black passed"
      fi
    fi
  else
    log::debug "Black not installed"
  fi
  
  # Run flake8
  if util::command_exists flake8; then
    log::info "Running flake8..."
    if ! flake8 "${PROJECT_ROOT}" --max-line-length=100 --ignore=E203,W503; then
      LINT_FAILED=true
      log::error "flake8 found issues"
    else
      log::success "flake8 passed"
    fi
  else
    log::debug "flake8 not installed"
  fi
  
  # Run mypy
  if util::command_exists mypy; then
    log::info "Running mypy..."
    if ! mypy "${PROJECT_ROOT}" --ignore-missing-imports; then
      LINT_FAILED=true
      log::error "mypy found type issues"
    else
      log::success "mypy passed"
    fi
  else
    log::debug "mypy not installed"
  fi
}

# ============================================================================
# JAVASCRIPT/TYPESCRIPT LINTING
# ============================================================================
lint::javascript() {
  log::section "JavaScript/TypeScript"
  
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
  
  # Run ESLint
  if [[ -f "${PROJECT_ROOT}/.eslintrc.json" ]] || [[ -f "${PROJECT_ROOT}/.eslintrc.js" ]]; then
    log::info "Running ESLint..."
    if [[ "${FIX_MODE}" == "--fix" ]]; then
      npx eslint . --fix
      log::success "JavaScript/TypeScript files formatted"
    else
      if ! npx eslint .; then
        LINT_FAILED=true
        log::error "ESLint found issues"
      else
        log::success "ESLint passed"
      fi
    fi
  else
    log::debug "ESLint configuration not found"
  fi
  
  # Run Prettier
  if [[ -f "${PROJECT_ROOT}/.prettierrc" ]] || [[ -f "${PROJECT_ROOT}/.prettierrc.json" ]]; then
    log::info "Running Prettier..."
    if [[ "${FIX_MODE}" == "--fix" ]]; then
      npx prettier --write .
      log::success "Code formatted with Prettier"
    else
      if ! npx prettier --check .; then
        LINT_FAILED=true
        log::error "Prettier found formatting issues"
      else
        log::success "Prettier passed"
      fi
    fi
  else
    log::debug "Prettier configuration not found"
  fi
}

# ============================================================================
# YAML LINTING
# ============================================================================
lint::yaml() {
  log::section "YAML Files"
  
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
  
  # Run yamllint
  if util::command_exists yamllint; then
    log::info "Running yamllint..."
    if ! yamllint -c "${PROJECT_ROOT}/.yamllint" "${yaml_files[@]}" 2>/dev/null; then
      # Fallback to default config if custom not found
      if ! yamllint "${yaml_files[@]}"; then
        LINT_FAILED=true
        log::error "yamllint found issues"
      else
        log::success "yamllint passed"
      fi
    else
      log::success "yamllint passed"
    fi
  else
    log::warning "yamllint not installed (brew install yamllint)"
  fi
}

# ============================================================================
# DOCKERFILE LINTING
# ============================================================================
lint::docker() {
  log::section "Dockerfiles"
  
  # Find Dockerfiles
  local docker_files=()
  while IFS= read -r -d '' file; do
    docker_files+=("${file}")
  done < <(find "${PROJECT_ROOT}" \
    -type f \
    \( -name "Dockerfile" -o -name "Dockerfile.*" -o -name "*.dockerfile" \) \
    -not -path "*/node_modules/*" \
    -not -path "*/.git/*" \
    -print0)
  
  if [[ ${#docker_files[@]} -eq 0 ]]; then
    log::info "No Dockerfiles found"
    return 0
  fi
  
  log::info "Found ${#docker_files[@]} Dockerfiles"
  
  # Run hadolint
  if util::command_exists hadolint; then
    log::info "Running hadolint..."
    local failed=false
    for dockerfile in "${docker_files[@]}"; do
      if ! hadolint "${dockerfile}"; then
        failed=true
        log::error "hadolint found issues in ${dockerfile}"
      fi
    done
    
    if [[ "${failed}" == "false" ]]; then
      log::success "hadolint passed"
    else
      LINT_FAILED=true
    fi
  else
    log::warning "hadolint not installed (brew install hadolint)"
  fi
}

# ============================================================================
# MARKDOWN LINTING
# ============================================================================
lint::markdown() {
  log::section "Markdown Files"
  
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
  
  # Run markdownlint
  if util::command_exists markdownlint; then
    log::info "Running markdownlint..."
    if [[ "${FIX_MODE}" == "--fix" ]]; then
      markdownlint --fix "${md_files[@]}"
      log::success "Markdown files formatted"
    else
      if ! markdownlint "${md_files[@]}"; then
        LINT_FAILED=true
        log::error "markdownlint found issues"
      else
        log::success "markdownlint passed"
      fi
    fi
  else
    log::warning "markdownlint not installed (brew install markdownlint-cli)"
  fi
}

# ============================================================================
# MAIN EXECUTION
# ============================================================================
main() {
  log::info "Starting lint workflow..."
  
  # Parse arguments
  local fix_flag=""
  for arg in "$@"; do
    case "${arg}" in
      --fix|-f)
        fix_flag="--fix"
        log::info "Running in fix mode"
        ;;
    esac
  done
  
  # Run all linters
  lint::shell
  lint::python
  lint::javascript
  lint::yaml
  lint::docker
  lint::markdown
  
  # Report results
  echo ""
  if [[ "${LINT_FAILED}" == "true" ]]; then
    log::error "Linting failed - issues found"
    exit ${EXIT_LINT_ERRORS}
  else
    log::success "All linting checks passed!"
    exit ${EXIT_SUCCESS}
  fi
}

# Run main function
main "$@"