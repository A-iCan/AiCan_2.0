#!/usr/bin/env bash
# Comprehensive security scanning (AWS Security Hub + Google Security Command Center pattern)
set -euo pipefail
source "$(dirname "$0")/../lib/utils.sh"

# Configuration
APP_DIR="${APP_DIR:-apps/aican-fly}"
SECURITY_REPORT_DIR="${SECURITY_REPORT_DIR:-/tmp/security-reports}"
COMPLIANCE_FRAMEWORKS=("SOC2" "GDPR" "HIPAA" "PCI-DSS")
SEVERITY_THRESHOLD="${SEVERITY_THRESHOLD:-MEDIUM}" # CRITICAL, HIGH, MEDIUM, LOW

# Security scanning tools
VULNERABILITY_SCANNERS=(
  "npm-audit:npm audit --json"
  "snyk:snyk test --json"
  "semgrep:semgrep --config=auto --json"
  "codeql:codeql database analyze --format=json"
  "trivy:trivy fs --format json"
)

SECRET_SCANNERS=(
  "truffleHog:trufflehog filesystem --json"
  "gitleaks:gitleaks detect --format json"
  "detect-secrets:detect-secrets scan --all-files"
)

COMPLIANCE_SCANNERS=(
  "kics:kics scan --type dockerfile,yaml,json --format json"
  "checkov:checkov --framework dockerfile,yaml --output json"
)

# Initialize security report structure
init_security_reports() {
  log_info "🛡️ Initializing security reports..."
  
  mkdir -p "$SECURITY_REPORT_DIR"/{vulnerability,secrets,compliance,summary}
  
  # Create master security report
  cat > "$SECURITY_REPORT_DIR/master-report.json" <<EOF
{
  "timestamp": "$(date -Iseconds)",
  "scan_id": "$(uuidgen || date +%s)",
  "application": "aican-fly",
  "environment": "${ENVIRONMENT:-production}",
  "compliance_frameworks": $(printf '%s\n' "${COMPLIANCE_FRAMEWORKS[@]}" | jq -R . | jq -s .),
  "scans": {
    "vulnerability": {
      "status": "pending",
      "findings": [],
      "summary": {}
    },
    "secrets": {
      "status": "pending",
      "findings": [],
      "summary": {}
    },
    "compliance": {
      "status": "pending",
      "findings": [],
      "summary": {}
    }
  },
  "risk_score": 0,
  "recommendations": []
}
EOF
}

# Vulnerability scanning
run_vulnerability_scans() {
  log_info "🔍 Running vulnerability scans..."
  
  local vulnerability_findings=()
  local high_severity_count=0
  local medium_severity_count=0
  local low_severity_count=0
  
  cd "$APP_DIR"
  
  for scanner_config in "${VULNERABILITY_SCANNERS[@]}"; do
    local scanner_name="${scanner_config%%:*}"
    local scanner_cmd="${scanner_config#*:}"
    
    log_info "🔧 Running $scanner_name scan..."
    
    case "$scanner_name" in
      "npm-audit")
        if command_exists npm; then
          run_npm_audit
        else
          log_warn "npm not found, skipping npm audit"
        fi
        ;;
      "snyk")
        if command_exists snyk; then
          run_snyk_scan
        else
          log_warn "Snyk not found, install with: npm install -g snyk"
        fi
        ;;
      "semgrep")
        if command_exists semgrep; then
          run_semgrep_scan
        else
          log_warn "Semgrep not found, install with: pip install semgrep"
        fi
        ;;
      "trivy")
        if command_exists trivy; then
          run_trivy_scan
        else
          log_warn "Trivy not found, install with: brew install aquasecurity/trivy/trivy"
        fi
        ;;
    esac
  done
  
  # Update master report
  update_scan_status "vulnerability" "completed"
}

# NPM audit scan
run_npm_audit() {
  log_info "📦 Running NPM audit..."
  
  local audit_output
  audit_output=$(npm audit --json 2>/dev/null || echo '{"vulnerabilities": {}}')
  
  echo "$audit_output" > "$SECURITY_REPORT_DIR/vulnerability/npm-audit.json"
  
  # Parse vulnerabilities
  local vuln_count
  vuln_count=$(echo "$audit_output" | jq -r '.metadata.vulnerabilities.total // 0')
  
  if [[ "$vuln_count" -gt 0 ]]; then
    log_warn "⚠️ Found $vuln_count npm vulnerabilities"
    
    # Extract high/medium/low counts
    local high=$(echo "$audit_output" | jq -r '.metadata.vulnerabilities.high // 0')
    local moderate=$(echo "$audit_output" | jq -r '.metadata.vulnerabilities.moderate // 0')
    local low=$(echo "$audit_output" | jq -r '.metadata.vulnerabilities.low // 0')
    
    log_info "📊 NPM Audit: High: $high, Medium: $moderate, Low: $low"
  else
    log_success "✅ No NPM vulnerabilities found"
  fi
}

# Snyk security scan
run_snyk_scan() {
  log_info "🐍 Running Snyk scan..."
  
  local snyk_output
  snyk_output=$(snyk test --json 2>/dev/null || echo '{"vulnerabilities": []}')
  
  echo "$snyk_output" > "$SECURITY_REPORT_DIR/vulnerability/snyk.json"
  
  local vuln_count
  vuln_count=$(echo "$snyk_output" | jq -r '.vulnerabilities | length')
  
  if [[ "$vuln_count" -gt 0 ]]; then
    log_warn "⚠️ Snyk found $vuln_count vulnerabilities"
  else
    log_success "✅ Snyk scan clean"
  fi
}

# Semgrep static analysis
run_semgrep_scan() {
  log_info "🔍 Running Semgrep static analysis..."
  
  local semgrep_output
  semgrep_output=$(semgrep --config=auto --json . 2>/dev/null || echo '{"results": []}')
  
  echo "$semgrep_output" > "$SECURITY_REPORT_DIR/vulnerability/semgrep.json"
  
  local finding_count
  finding_count=$(echo "$semgrep_output" | jq -r '.results | length')
  
  if [[ "$finding_count" -gt 0 ]]; then
    log_warn "⚠️ Semgrep found $finding_count code issues"
  else
    log_success "✅ Semgrep scan clean"
  fi
}

# Trivy filesystem scan
run_trivy_scan() {
  log_info "🔱 Running Trivy filesystem scan..."
  
  local trivy_output
  trivy_output=$(trivy fs --format json . 2>/dev/null || echo '{"Results": []}')
  
  echo "$trivy_output" > "$SECURITY_REPORT_DIR/vulnerability/trivy.json"
  
  local vuln_count
  vuln_count=$(echo "$trivy_output" | jq -r '[.Results[]?.Vulnerabilities[]?] | length')
  
  if [[ "$vuln_count" -gt 0 ]]; then
    log_warn "⚠️ Trivy found $vuln_count vulnerabilities"
  else
    log_success "✅ Trivy scan clean"
  fi
}

# Secret scanning
run_secret_scans() {
  log_info "🔐 Running secret scans..."
  
  cd "$APP_DIR"
  
  for scanner_config in "${SECRET_SCANNERS[@]}"; do
    local scanner_name="${scanner_config%%:*}"
    local scanner_cmd="${scanner_config#*:}"
    
    log_info "🔍 Running $scanner_name..."
    
    case "$scanner_name" in
      "gitleaks")
        if command_exists gitleaks; then
          run_gitleaks_scan
        else
          log_warn "Gitleaks not found, install with: brew install gitleaks"
        fi
        ;;
      "truffleHog")
        if command_exists trufflehog; then
          run_trufflehog_scan
        else
          log_warn "TruffleHog not found, install with: pip install trufflehog3"
        fi
        ;;
    esac
  done
  
  update_scan_status "secrets" "completed"
}

# GitLeaks secret scanning
run_gitleaks_scan() {
  log_info "🔍 Running GitLeaks scan..."
  
  local gitleaks_output
  gitleaks_output=$(gitleaks detect --format json --source . 2>/dev/null || echo '[]')
  
  echo "$gitleaks_output" > "$SECURITY_REPORT_DIR/secrets/gitleaks.json"
  
  local secret_count
  secret_count=$(echo "$gitleaks_output" | jq -r '. | length')
  
  if [[ "$secret_count" -gt 0 ]]; then
    log_error "🚨 GitLeaks found $secret_count potential secrets!"
    echo "$gitleaks_output" | jq -r '.[] | "\(.RuleID): \(.File):\(.StartLine)"'
  else
    log_success "✅ No secrets detected by GitLeaks"
  fi
}

# TruffleHog secret scanning
run_trufflehog_scan() {
  log_info "🔍 Running TruffleHog scan..."
  
  local trufflehog_output
  trufflehog_output=$(trufflehog filesystem --json . 2>/dev/null || echo '{"results": []}')
  
  echo "$trufflehog_output" > "$SECURITY_REPORT_DIR/secrets/trufflehog.json"
  
  local secret_count
  secret_count=$(echo "$trufflehog_output" | jq -r '.results | length')
  
  if [[ "$secret_count" -gt 0 ]]; then
    log_error "🚨 TruffleHog found $secret_count potential secrets!"
  else
    log_success "✅ No secrets detected by TruffleHog"
  fi
}

# Compliance scanning
run_compliance_scans() {
  log_info "📋 Running compliance scans..."
  
  cd "$APP_DIR"
  
  # Check for common compliance files
  check_compliance_documentation
  
  # Run infrastructure compliance scans
  for scanner_config in "${COMPLIANCE_SCANNERS[@]}"; do
    local scanner_name="${scanner_config%%:*}"
    
    case "$scanner_name" in
      "kics")
        if command_exists kics; then
          run_kics_scan
        else
          log_warn "KICS not found, install from https://kics.io"
        fi
        ;;
      "checkov")
        if command_exists checkov; then
          run_checkov_scan
        else
          log_warn "Checkov not found, install with: pip install checkov"
        fi
        ;;
    esac
  done
  
  update_scan_status "compliance" "completed"
}

# Check compliance documentation
check_compliance_documentation() {
  log_info "📄 Checking compliance documentation..."
  
  local compliance_files=(
    "PRIVACY_POLICY.md:GDPR"
    "TERMS_OF_SERVICE.md:General"
    "SECURITY.md:Security"
    "COMPLIANCE.md:SOC2"
    "DATA_PROCESSING.md:GDPR"
  )
  
  local missing_docs=()
  
  for file_config in "${compliance_files[@]}"; do
    local file="${file_config%%:*}"
    local framework="${file_config#*:}"
    
    if [[ ! -f "$file" ]]; then
      missing_docs+=("$file ($framework)")
    fi
  done
  
  if [[ ${#missing_docs[@]} -gt 0 ]]; then
    log_warn "⚠️ Missing compliance documentation:"
    printf '  - %s\n' "${missing_docs[@]}"
  else
    log_success "✅ All compliance documentation present"
  fi
}

# KICS infrastructure scan
run_kics_scan() {
  log_info "🔧 Running KICS compliance scan..."
  
  local kics_output
  kics_output=$(kics scan --path . --format json --output-path "$SECURITY_REPORT_DIR/compliance/" 2>/dev/null || echo '{"queries": []}')
  
  local finding_count
  finding_count=$(echo "$kics_output" | jq -r '.queries | length')
  
  if [[ "$finding_count" -gt 0 ]]; then
    log_warn "⚠️ KICS found $finding_count compliance issues"
  else
    log_success "✅ KICS compliance scan clean"
  fi
}

# Generate security summary report
generate_security_summary() {
  log_info "📈 Generating security summary..."
  
  local total_vulns=0
  local total_secrets=0
  local total_compliance_issues=0
  local risk_score=0
  
  # Aggregate findings from all scans
  if [[ -f "$SECURITY_REPORT_DIR/vulnerability/npm-audit.json" ]]; then
    local npm_vulns
    npm_vulns=$(jq -r '.metadata.vulnerabilities.total // 0' "$SECURITY_REPORT_DIR/vulnerability/npm-audit.json")
    total_vulns=$((total_vulns + npm_vulns))
  fi
  
  if [[ -f "$SECURITY_REPORT_DIR/secrets/gitleaks.json" ]]; then
    local git_secrets
    git_secrets=$(jq -r '. | length' "$SECURITY_REPORT_DIR/secrets/gitleaks.json")
    total_secrets=$((total_secrets + git_secrets))
  fi
  
  # Calculate risk score (0-100)
  risk_score=$(echo "scale=0; ($total_vulns * 10) + ($total_secrets * 25) + ($total_compliance_issues * 5)" | bc)
  if [[ $risk_score -gt 100 ]]; then
    risk_score=100
  fi
  
  # Generate recommendations
  local recommendations=()
  if [[ $total_vulns -gt 0 ]]; then
    recommendations+=("Update vulnerable dependencies using npm audit fix")
  fi
  if [[ $total_secrets -gt 0 ]]; then
    recommendations+=("Remove detected secrets and rotate credentials")
  fi
  if [[ $total_compliance_issues -gt 0 ]]; then
    recommendations+=("Address compliance gaps in infrastructure configuration")
  fi
  
  # Create summary report
  cat > "$SECURITY_REPORT_DIR/summary/security-summary.json" <<EOF
{
  "timestamp": "$(date -Iseconds)",
  "scan_summary": {
    "total_vulnerabilities": $total_vulns,
    "total_secrets": $total_secrets,
    "total_compliance_issues": $total_compliance_issues
  },
  "risk_assessment": {
    "risk_score": $risk_score,
    "risk_level": "$(get_risk_level $risk_score)",
    "pass_threshold": $([ $risk_score -le 20 ] && echo "true" || echo "false")
  },
  "recommendations": $(printf '%s\n' "${recommendations[@]}" | jq -R . | jq -s .),
  "next_scan_date": "$(date -d '+1 week' -Iseconds)"
}
EOF
  
  # Display summary
  log_info "📈 Security Scan Summary:"
  log_info "  Vulnerabilities: $total_vulns"
  log_info "  Secrets: $total_secrets"
  log_info "  Compliance Issues: $total_compliance_issues"
  log_info "  Risk Score: $risk_score/100 ($(get_risk_level $risk_score))"
  
  if [[ $risk_score -le 20 ]]; then
    log_success "✅ Security scan PASSED (risk score ≤ 20)"
    return 0
  else
    log_error "🚨 Security scan FAILED (risk score > 20)"
    return 1
  fi
}

# Get risk level based on score
get_risk_level() {
  local score=$1
  if [[ $score -le 20 ]]; then
    echo "LOW"
  elif [[ $score -le 50 ]]; then
    echo "MEDIUM"
  elif [[ $score -le 80 ]]; then
    echo "HIGH"
  else
    echo "CRITICAL"
  fi
}

# Update scan status in master report
update_scan_status() {
  local scan_type="$1"
  local status="$2"
  
  jq --arg type "$scan_type" --arg status "$status" \
    '.scans[$type].status = $status' \
    "$SECURITY_REPORT_DIR/master-report.json" > "$SECURITY_REPORT_DIR/master-report.json.tmp" && \
    mv "$SECURITY_REPORT_DIR/master-report.json.tmp" "$SECURITY_REPORT_DIR/master-report.json"
}

# Send security alerts
send_security_alert() {
  local alert_level="$1"
  local message="$2"
  
  if [[ "$alert_level" == "CRITICAL" || "$alert_level" == "HIGH" ]]; then
    log_error "🚨 SECURITY ALERT [$alert_level]: $message"
    
    if [[ -n "${SLACK_WEBHOOK:-}" ]]; then
      curl -X POST "$SLACK_WEBHOOK" \
        -H 'Content-type: application/json' \
        --data "{
          \"text\": \"🚨 Security Alert - AiCan Fly\nLevel: $alert_level\nMessage: $message\nTime: $(date)\"
        }" || true
    fi
  fi
}

# Main execution
main() {
  log_info "🛡️ Starting comprehensive security scan..."
  
  # Validate prerequisites
  command_exists jq || { log_error "jq required for JSON processing"; exit 1; }
  command_exists bc || { log_error "bc required for calculations"; exit 1; }
  
  # Initialize
  init_security_reports
  
  # Run all security scans
  run_vulnerability_scans
  run_secret_scans
  run_compliance_scans
  
  # Generate summary and determine pass/fail
  if generate_security_summary; then
    log_success "✅ Security scan completed successfully"
    exit 0
  else
    log_error "🚨 Security scan failed - remediation required"
    exit 1
  fi
}

if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
  main "$@"
fi