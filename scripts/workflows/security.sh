#!/usr/bin/env bash
# security.sh - Security scanning and vulnerability detection
# Comprehensive security checks across the codebase
# Copyright 2024 - AiCan Project

# Source common library
# shellcheck source=/dev/null
source "$(dirname "${BASH_SOURCE[0]}")/../lib/common.sh"

# ============================================================================
# CONFIGURATION
# ============================================================================
readonly SCAN_LEVEL="${1:-standard}"  # quick, standard, deep
readonly OUTPUT_FORMAT="${2:-terminal}"  # terminal, json, sarif

# Exit codes
readonly EXIT_SUCCESS=0
readonly EXIT_VULNERABILITIES=1
readonly EXIT_CRITICAL=2

# Vulnerability tracking
declare -i CRITICAL_VULNS=0
declare -i HIGH_VULNS=0
declare -i MEDIUM_VULNS=0
declare -i LOW_VULNS=0

# ============================================================================
# SECRET SCANNING
# ============================================================================
scan::secrets() {
  log::section "Scanning for Secrets and Credentials"
  
  local secrets_found=false
  
  # Trufflehog scan
  if util::command_exists trufflehog; then
    log::info "Running Trufflehog..."
    
    if trufflehog filesystem "${PROJECT_ROOT}" \
      --no-verification \
      --json \
      --exclude-paths="${PROJECT_ROOT}/.gitignore" \
      > /tmp/trufflehog-results.json 2>/dev/null; then
      
      if [[ -s /tmp/trufflehog-results.json ]]; then
        log::error "Potential secrets detected!"
        secrets_found=true
        ((CRITICAL_VULNS++))
        
        # Parse and display findings
        jq -r '.Raw' /tmp/trufflehog-results.json 2>/dev/null | head -5
      else
        log::success "No secrets detected by Trufflehog"
      fi
    fi
  else
    log::warning "Trufflehog not installed (brew install trufflesecurity/trufflehog/trufflehog)"
  fi
  
  # Gitleaks scan
  if util::command_exists gitleaks; then
    log::info "Running Gitleaks..."
    
    if ! gitleaks detect --source="${PROJECT_ROOT}" --verbose --report-format=json --report-path=/tmp/gitleaks-report.json; then
      log::error "Gitleaks found potential secrets"
      secrets_found=true
      ((CRITICAL_VULNS++))
    else
      log::success "No secrets detected by Gitleaks"
    fi
  else
    log::debug "Gitleaks not installed (brew install gitleaks)"
  fi
  
  # Basic pattern matching for common secrets
  log::info "Running pattern-based secret detection..."
  
  local patterns=(
    "AKIA[0-9A-Z]{16}"  # AWS Access Key
    "-----BEGIN RSA PRIVATE KEY-----"
    "-----BEGIN OPENSSH PRIVATE KEY-----"
    "ghp_[a-zA-Z0-9]{36}"  # GitHub Personal Access Token
    "ghs_[a-zA-Z0-9]{36}"  # GitHub Secret
    "sk-[a-zA-Z0-9]{48}"   # OpenAI API Key
  )
  
  for pattern in "${patterns[@]}"; do
    if grep -r -E "${pattern}" "${PROJECT_ROOT}" \
      --exclude-dir=.git \
      --exclude-dir=node_modules \
      --exclude-dir=vendor \
      --exclude-dir=.venv \
      --exclude="*.log" \
      2>/dev/null; then
      log::error "Found potential secret matching pattern: ${pattern}"
      secrets_found=true
      ((CRITICAL_VULNS++))
    fi
  done
  
  if [[ "${secrets_found}" == "false" ]]; then
    log::success "No hardcoded secrets detected"
  fi
}

# ============================================================================
# DEPENDENCY VULNERABILITIES
# ============================================================================
scan::dependencies() {
  log::section "Scanning Dependencies for Vulnerabilities"
  
  # NPM/Node.js
  if [[ -f "${PROJECT_ROOT}/package-lock.json" ]]; then
    log::info "Scanning npm dependencies..."
    
    npm audit --json > /tmp/npm-audit.json 2>/dev/null || true
    
    if [[ -f /tmp/npm-audit.json ]]; then
      local total_vulns
      total_vulns=$(jq '.metadata.vulnerabilities.total // 0' /tmp/npm-audit.json)
      
      if [[ ${total_vulns} -gt 0 ]]; then
        local critical high moderate low
        critical=$(jq '.metadata.vulnerabilities.critical // 0' /tmp/npm-audit.json)
        high=$(jq '.metadata.vulnerabilities.high // 0' /tmp/npm-audit.json)
        moderate=$(jq '.metadata.vulnerabilities.moderate // 0' /tmp/npm-audit.json)
        low=$(jq '.metadata.vulnerabilities.low // 0' /tmp/npm-audit.json)
        
        ((CRITICAL_VULNS += critical))
        ((HIGH_VULNS += high))
        ((MEDIUM_VULNS += moderate))
        ((LOW_VULNS += low))
        
        log::warning "npm audit found ${total_vulns} vulnerabilities"
        echo "  Critical: ${critical}, High: ${high}, Medium: ${moderate}, Low: ${low}"
      else
        log::success "No npm vulnerabilities found"
      fi
    fi
  fi
  
  # Python
  if [[ -f "${PROJECT_ROOT}/requirements.txt" ]]; then
    if util::command_exists safety; then
      log::info "Scanning Python dependencies with Safety..."
      
      if ! safety check --json --file="${PROJECT_ROOT}/requirements.txt" > /tmp/safety-report.json 2>/dev/null; then
        log::warning "Safety found vulnerabilities"
        ((HIGH_VULNS++))
      else
        log::success "No Python vulnerabilities found by Safety"
      fi
    elif util::command_exists pip-audit; then
      log::info "Scanning Python dependencies with pip-audit..."
      
      if ! pip-audit -r "${PROJECT_ROOT}/requirements.txt"; then
        ((HIGH_VULNS++))
      fi
    else
      log::debug "No Python vulnerability scanner installed"
    fi
  fi
  
  # Go
  if [[ -f "${PROJECT_ROOT}/go.mod" ]]; then
    log::info "Scanning Go dependencies..."
    
    if util::command_exists govulncheck; then
      if ! govulncheck ./...; then
        ((HIGH_VULNS++))
      fi
    elif util::command_exists nancy; then
      go list -json -m all | nancy sleuth
    else
      log::debug "No Go vulnerability scanner installed"
    fi
  fi
  
  # Ruby
  if [[ -f "${PROJECT_ROOT}/Gemfile.lock" ]]; then
    if util::command_exists bundle-audit; then
      log::info "Scanning Ruby dependencies..."
      
      if ! bundle-audit check; then
        ((HIGH_VULNS++))
      fi
    else
      log::debug "bundle-audit not installed"
    fi
  fi
}

# ============================================================================
# CONTAINER SCANNING
# ============================================================================
scan::containers() {
  log::section "Scanning Container Images"
  
  # Find Dockerfiles
  local dockerfiles=()
  while IFS= read -r -d '' file; do
    dockerfiles+=("${file}")
  done < <(find "${PROJECT_ROOT}" \
    -type f \
    \( -name "Dockerfile" -o -name "Dockerfile.*" -o -name "*.dockerfile" \) \
    -not -path "*/node_modules/*" \
    -not -path "*/.git/*" \
    -print0)
  
  if [[ ${#dockerfiles[@]} -eq 0 ]]; then
    log::info "No Dockerfiles found"
    return 0
  fi
  
  # Trivy scan
  if util::command_exists trivy; then
    log::info "Running Trivy container scan..."
    
    for dockerfile in "${dockerfiles[@]}"; do
      local dir
      dir=$(dirname "${dockerfile}")
      
      log::info "Scanning ${dockerfile}..."
      
      if ! trivy config "${dockerfile}" --severity HIGH,CRITICAL --format json > /tmp/trivy-dockerfile.json; then
        log::warning "Trivy found issues in ${dockerfile}"
        ((MEDIUM_VULNS++))
      fi
    done
    
    # Scan built images if they exist
    if util::command_exists docker && docker images --format "{{.Repository}}:{{.Tag}}" | grep -v "<none>"; then
      local images
      images=$(docker images --format "{{.Repository}}:{{.Tag}}" | grep -v "<none>")
      
      while IFS= read -r image; do
        log::info "Scanning Docker image: ${image}"
        
        if ! trivy image "${image}" --severity HIGH,CRITICAL; then
          ((HIGH_VULNS++))
        fi
      done <<< "${images}"
    fi
  else
    log::debug "Trivy not installed (brew install aquasecurity/trivy/trivy)"
  fi
  
  # Hadolint for Dockerfile best practices
  if util::command_exists hadolint; then
    log::info "Running Hadolint on Dockerfiles..."
    
    for dockerfile in "${dockerfiles[@]}"; do
      if ! hadolint "${dockerfile}"; then
        ((LOW_VULNS++))
      fi
    done
  fi
}

# ============================================================================
# CODE SECURITY ANALYSIS
# ============================================================================
scan::code() {
  log::section "Analyzing Code Security"
  
  # Semgrep
  if util::command_exists semgrep; then
    log::info "Running Semgrep security analysis..."
    
    if ! semgrep --config=auto \
      --json \
      --output=/tmp/semgrep-results.json \
      "${PROJECT_ROOT}" 2>/dev/null; then
      
      local findings
      findings=$(jq '.results | length' /tmp/semgrep-results.json 2>/dev/null || echo "0")
      
      if [[ ${findings} -gt 0 ]]; then
        log::warning "Semgrep found ${findings} security issues"
        ((MEDIUM_VULNS += findings))
      fi
    else
      log::success "No issues found by Semgrep"
    fi
  else
    log::debug "Semgrep not installed (brew install semgrep)"
  fi
  
  # Language-specific security scanners
  
  # Python - Bandit
  if compgen -G "${PROJECT_ROOT}/**/*.py" > /dev/null 2>&1; then
    if util::command_exists bandit; then
      log::info "Running Bandit for Python..."
      
      if ! bandit -r "${PROJECT_ROOT}" -f json -o /tmp/bandit-report.json 2>/dev/null; then
        ((MEDIUM_VULNS++))
      fi
    fi
  fi
  
  # JavaScript - ESLint security plugin
  if [[ -f "${PROJECT_ROOT}/package.json" ]]; then
    if grep -q "eslint-plugin-security" "${PROJECT_ROOT}/package.json" 2>/dev/null; then
      log::info "Running ESLint security checks..."
      npx eslint . --plugin security || ((LOW_VULNS++))
    fi
  fi
  
  # Go - Gosec
  if compgen -G "${PROJECT_ROOT}/**/*.go" > /dev/null 2>&1; then
    if util::command_exists gosec; then
      log::info "Running Gosec for Go..."
      
      if ! gosec -fmt=json -out=/tmp/gosec-report.json ./...; then
        ((MEDIUM_VULNS++))
      fi
    fi
  fi
}

# ============================================================================
# INFRASTRUCTURE SCANNING
# ============================================================================
scan::infrastructure() {
  log::section "Scanning Infrastructure as Code"
  
  # Terraform
  if compgen -G "${PROJECT_ROOT}/**/*.tf" > /dev/null 2>&1; then
    if util::command_exists tfsec; then
      log::info "Running tfsec on Terraform files..."
      
      if ! tfsec "${PROJECT_ROOT}" --format=json --out=/tmp/tfsec-report.json; then
        ((MEDIUM_VULNS++))
      fi
    elif util::command_exists checkov; then
      log::info "Running Checkov on Terraform files..."
      
      if ! checkov -d "${PROJECT_ROOT}" --framework terraform --output json > /tmp/checkov-tf.json; then
        ((MEDIUM_VULNS++))
      fi
    else
      log::debug "No Terraform scanner installed"
    fi
  fi
  
  # Kubernetes
  if compgen -G "${PROJECT_ROOT}/**/*.yaml" > /dev/null 2>&1 | xargs grep -l "apiVersion:" 2>/dev/null; then
    if util::command_exists kubesec; then
      log::info "Running kubesec on Kubernetes manifests..."
      
      find "${PROJECT_ROOT}" -name "*.yaml" -o -name "*.yml" | while read -r file; do
        if grep -q "apiVersion:" "${file}" 2>/dev/null; then
          kubesec scan "${file}" || ((LOW_VULNS++))
        fi
      done
    fi
  fi
}

# ============================================================================
# SLSA FRAMEWORK COMPLIANCE
# ============================================================================
scan::slsa_compliance() {
  log::section "SLSA Framework Compliance Check"
  
  local slsa_level=0
  local slsa_requirements=()
  
  # SLSA Level 1 - Source
  log::info "Checking SLSA Level 1 requirements..."
  
  if [[ -f "${PROJECT_ROOT}/.github/workflows"* ]] || [[ -f "${PROJECT_ROOT}/.gitlab-ci.yml" ]] || [[ -f "${PROJECT_ROOT}/Jenkinsfile" ]]; then
    slsa_requirements+=("✓ Build scripted")
    ((slsa_level++))
  else
    slsa_requirements+=("✗ Build not scripted")
    ((MEDIUM_VULNS++))
  fi
  
  # SLSA Level 2 - Build
  log::info "Checking SLSA Level 2 requirements..."
  
  # Check for build provenance
  if find "${PROJECT_ROOT}" -name "*.provenance" -o -name "provenance.json" | grep -q "."; then
    slsa_requirements+=("✓ Build service generates provenance")
  else
    slsa_requirements+=("✗ No build provenance found")
    ((MEDIUM_VULNS++))
  fi
  
  # Check for hermetic builds
  if [[ -f "${PROJECT_ROOT}/Dockerfile" ]] && grep -q "FROM.*@sha256:" "${PROJECT_ROOT}/Dockerfile"; then
    slsa_requirements+=("✓ Hermetic build environment")
  elif [[ -f "${PROJECT_ROOT}/package-lock.json" ]] || [[ -f "${PROJECT_ROOT}/poetry.lock" ]] || [[ -f "${PROJECT_ROOT}/go.sum" ]]; then
    slsa_requirements+=("✓ Dependency pinning detected")
  else
    slsa_requirements+=("✗ No hermetic builds or dependency pinning")
    ((HIGH_VULNS++))
  fi
  
  # SLSA Level 3 - Source integrity
  log::info "Checking SLSA Level 3 requirements..."
  
  # Check for signed commits
  if git log --show-signature -1 2>/dev/null | grep -q "gpg:"; then
    slsa_requirements+=("✓ Source integrity verification")
  else
    slsa_requirements+=("✗ No signed commits found")
    ((MEDIUM_VULNS++))
  fi
  
  # SLSA Level 4 - Two-person review
  if [[ -f "${PROJECT_ROOT}/.github/CODEOWNERS" ]] || grep -r "required_reviews" "${PROJECT_ROOT}/.github/" 2>/dev/null; then
    slsa_requirements+=("✓ Two-person review process")
  else
    slsa_requirements+=("✗ No mandatory review process")
    ((LOW_VULNS++))
  fi
  
  # Generate SLSA provenance if possible
  generate_slsa_provenance
  
  log::info "SLSA Compliance Summary:"
  for requirement in "${slsa_requirements[@]}"; do
    echo "  ${requirement}"
  done
  
  log::info "Estimated SLSA Level: ${slsa_level}/4"
}

generate_slsa_provenance() {
  log::info "Generating SLSA provenance metadata..."
  
  local build_id="${BUILD_ID:-$(date +%s)}"
  local git_sha="${GITHUB_SHA:-$(git rev-parse HEAD 2>/dev/null || echo 'unknown')}"
  local git_ref="${GITHUB_REF:-$(git branch --show-current 2>/dev/null || echo 'unknown')}"
  local builder_id="${GITHUB_WORKFLOW:-local-build}"
  
  cat > "${PROJECT_ROOT}/provenance.json" <<EOF
{
  "_type": "https://in-toto.io/Statement/v0.1",
  "predicateType": "https://slsa.dev/provenance/v0.2",
  "subject": [
    {
      "name": "$(basename "${PROJECT_ROOT}")",
      "digest": {
        "sha256": "$(find "${PROJECT_ROOT}" -type f -name "*.sh" -o -name "*.py" -o -name "*.js" -o -name "*.go" | head -10 | xargs cat | sha256sum | cut -d' ' -f1)"
      }
    }
  ],
  "predicate": {
    "builder": {
      "id": "${builder_id}"
    },
    "buildType": "https://github.com/actions/runner",
    "invocation": {
      "configSource": {
        "uri": "git+https://github.com/user/repo@refs/heads/${git_ref}",
        "digest": {
          "sha1": "${git_sha}"
        }
      }
    },
    "buildConfig": {
      "build_id": "${build_id}",
      "timestamp": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")"
    },
    "metadata": {
      "buildInvocationId": "${build_id}",
      "buildStartedOn": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
      "completeness": {
        "parameters": true,
        "environment": false,
        "materials": true
      },
      "reproducible": false
    }
  }
}
EOF
  
  log::success "SLSA provenance generated at provenance.json"
}

# ============================================================================
# SUPPLY CHAIN SECURITY
# ============================================================================
scan::supply_chain() {
  log::section "Supply Chain Security Analysis"
  
  # Check for software bill of materials (SBOM)
  if find "${PROJECT_ROOT}" -name "*.sbom" -o -name "sbom.json" -o -name "bom.xml" | grep -q "."; then
    log::success "Software Bill of Materials (SBOM) found"
  else
    log::warning "No SBOM found - consider generating one"
    ((LOW_VULNS++))
  fi
  
  # Analyze dependency sources
  log::info "Analyzing dependency sources..."
  
  # Check for internal/trusted registries
  if [[ -f "${PROJECT_ROOT}/.npmrc" ]] && grep -q "registry=" "${PROJECT_ROOT}/.npmrc"; then
    log::info "Custom npm registry configured"
  fi
  
  if [[ -f "${PROJECT_ROOT}/pip.conf" ]] && grep -q "index-url" "${PROJECT_ROOT}/pip.conf"; then
    log::info "Custom pip index configured"
  fi
  
  # Check for dependency confusion risks
  check_dependency_confusion
  
  # License compliance
  check_license_compliance
}

check_dependency_confusion() {
  log::info "Checking for dependency confusion risks..."
  
  # Check for internal package naming patterns
  if [[ -f "${PROJECT_ROOT}/package.json" ]]; then
    # Look for packages that might conflict with public packages
    local internal_packages
    internal_packages=$(jq -r '.dependencies,.devDependencies | keys[]?' "${PROJECT_ROOT}/package.json" 2>/dev/null | grep -E '^@[^/]+/|^[a-z-]+$' || true)
    
    if [[ -n "${internal_packages}" ]]; then
      log::warning "Found packages that could be vulnerable to dependency confusion:"
      echo "${internal_packages}" | head -5
      ((LOW_VULNS++))
    fi
  fi
}

check_license_compliance() {
  log::info "Checking license compliance..."
  
  # Check for license files
  if find "${PROJECT_ROOT}" -maxdepth 1 -name "LICENSE*" -o -name "COPYING*" | grep -q "."; then
    log::success "License file found"
  else
    log::warning "No license file found"
    ((LOW_VULNS++))
  fi
  
  # Check package.json for license field
  if [[ -f "${PROJECT_ROOT}/package.json" ]] && ! jq -e '.license' "${PROJECT_ROOT}/package.json" >/dev/null 2>&1; then
    log::warning "No license specified in package.json"
    ((LOW_VULNS++))
  fi
}

# ============================================================================
# COMPLIANCE CHECKS
# ============================================================================
scan::compliance() {
  log::section "Compliance and Best Practices"
  
  # Check for security headers in web applications
  if [[ -f "${PROJECT_ROOT}/package.json" ]] && grep -q "express\|koa\|fastify" "${PROJECT_ROOT}/package.json"; then
    log::info "Checking for security headers..."
    
    local headers_to_check=(
      "helmet"
      "Content-Security-Policy"
      "X-Frame-Options"
      "X-Content-Type-Options"
      "Strict-Transport-Security"
    )
    
    for header in "${headers_to_check[@]}"; do
      if ! grep -r "${header}" "${PROJECT_ROOT}" --include="*.js" --include="*.ts" > /dev/null 2>&1; then
        log::warning "Missing security header implementation: ${header}"
        ((LOW_VULNS++))
      fi
    done
  fi
  
  # Check for .env files in repository
  if find "${PROJECT_ROOT}" -name ".env" -not -path "*/.git/*" | grep -q ".env"; then
    log::error ".env files found in repository - should be gitignored"
    ((CRITICAL_VULNS++))
  fi
  
  # Check for proper .gitignore
  if [[ ! -f "${PROJECT_ROOT}/.gitignore" ]]; then
    log::warning "No .gitignore file found"
    ((MEDIUM_VULNS++))
  else
    # Check for common security patterns in .gitignore
    local required_patterns=(".env" "*.key" "*.pem" "*.p12" "*.pfx")
    for pattern in "${required_patterns[@]}"; do
      if ! grep -q "${pattern}" "${PROJECT_ROOT}/.gitignore"; then
        log::warning ".gitignore should include: ${pattern}"
        ((LOW_VULNS++))
      fi
    done
  fi
}

# ============================================================================
# GENERATE REPORT
# ============================================================================
generate_report() {
  log::section "Security Scan Report"
  
  local total_vulns=$((CRITICAL_VULNS + HIGH_VULNS + MEDIUM_VULNS + LOW_VULNS))
  local status="PASSED"
  local color="${COLOR_GREEN}"
  
  if [[ ${CRITICAL_VULNS} -gt 0 ]]; then
    status="CRITICAL"
    color="${COLOR_RED}"
  elif [[ ${HIGH_VULNS} -gt 0 ]]; then
    status="HIGH RISK"
    color="${COLOR_RED}"
  elif [[ ${MEDIUM_VULNS} -gt 0 ]]; then
    status="MEDIUM RISK"
    color="${COLOR_YELLOW}"
  elif [[ ${LOW_VULNS} -gt 0 ]]; then
    status="LOW RISK"
    color="${COLOR_YELLOW}"
  fi
  
  cat <<EOF
${COLOR_CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${COLOR_RESET}
  Security Scan Results
${COLOR_CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${COLOR_RESET}

  Status:              ${color}${status}${COLOR_RESET}
  Total Issues:        ${total_vulns}
  
  Critical:            ${COLOR_RED}${CRITICAL_VULNS}${COLOR_RESET}
  High:                ${COLOR_RED}${HIGH_VULNS}${COLOR_RESET}
  Medium:              ${COLOR_YELLOW}${MEDIUM_VULNS}${COLOR_RESET}
  Low:                 ${LOW_VULNS}
  
${COLOR_CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${COLOR_RESET}
EOF
  
  if [[ "${OUTPUT_FORMAT}" == "json" ]]; then
    cat <<EOF > security-report.json
{
  "status": "${status}",
  "total_vulnerabilities": ${total_vulns},
  "critical": ${CRITICAL_VULNS},
  "high": ${HIGH_VULNS},
  "medium": ${MEDIUM_VULNS},
  "low": ${LOW_VULNS},
  "scan_level": "${SCAN_LEVEL}",
  "timestamp": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")"
}
EOF
    log::info "JSON report saved to security-report.json"
  fi
}

# ============================================================================
# MAIN EXECUTION
# ============================================================================
main() {
  log::info "Starting security scan (level: ${SCAN_LEVEL})..."
  
  # Run scans based on level
  case "${SCAN_LEVEL}" in
    quick)
      scan::secrets
      scan::dependencies
      scan::slsa_compliance
      ;;
    deep)
      scan::secrets
      scan::dependencies
      scan::containers
      scan::code
      scan::infrastructure
      scan::slsa_compliance
      scan::supply_chain
      scan::compliance
      ;;
    *)  # standard
      scan::secrets
      scan::dependencies
      scan::code
      scan::slsa_compliance
      scan::supply_chain
      scan::compliance
      ;;
  esac
  
  # Generate report
  generate_report
  
  # Exit with appropriate code
  if [[ ${CRITICAL_VULNS} -gt 0 ]]; then
    log::error "Critical vulnerabilities found!"
    exit ${EXIT_CRITICAL}
  elif [[ $((HIGH_VULNS + MEDIUM_VULNS)) -gt 0 ]]; then
    log::warning "Vulnerabilities found that need attention"
    exit ${EXIT_VULNERABILITIES}
  else
    log::success "Security scan complete"
    exit ${EXIT_SUCCESS}
  fi
}

# Run main function
main "$@"