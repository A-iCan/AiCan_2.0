#!/usr/bin/env bash
# S² Policy-as-Code Validator
# Enforces enterprise governance standards across all generated applications

set -Eeuo pipefail
source scripts/lib/utils.sh

validate_app_compliance() {
  local app_dir="${1:-}"
  [[ -n "$app_dir" && -d "$app_dir" ]] || fail "POLICY" "Usage: validate_app_compliance <app_directory>"
  
  local app_name="$(basename "$app_dir")"
  log "POLICY" "Validating compliance for: $app_name"
  
  local violations=0
  local checks_passed=0
  
  # Check 1: SRE Endpoints (MANDATORY)
  log "POLICY" "Checking SRE endpoint compliance..."
  local sre_endpoints=("live" "ready" "metrics")
  
  for endpoint in "${sre_endpoints[@]}"; do
    local endpoint_file="$app_dir/src/app/api/sre/$endpoint/route.ts"
    if [[ -f "$endpoint_file" ]]; then
      log "POLICY" "✅ SRE endpoint found: /api/sre/$endpoint"
      ((checks_passed++))
      
      # Validate endpoint implementation
      if grep -q "export async function GET" "$endpoint_file"; then
        log "POLICY" "✅ Proper GET handler implementation"
      else
        log "POLICY" "❌ Invalid endpoint implementation: $endpoint"
        ((violations++))
      fi
    else
      log "POLICY" "❌ Missing mandatory SRE endpoint: /api/sre/$endpoint"
      ((violations++))
    fi
  done
  
  # Check 2: Golden Signals Implementation
  log "POLICY" "Checking Golden Signals implementation..."
  local metrics_file="$app_dir/src/app/api/sre/metrics/route.ts"
  
  if [[ -f "$metrics_file" ]]; then
    local golden_signals=("latency_ms" "traffic_rps" "errors_per_min" "saturation_pct")
    local found_signals=0
    
    for signal in "${golden_signals[@]}"; do
      if grep -q "$signal" "$metrics_file"; then
        log "POLICY" "✅ Golden signal found: $signal"
        ((found_signals++))
      else
        log "POLICY" "⚠️  Missing golden signal: $signal"
      fi
    done
    
    if [[ $found_signals -eq ${#golden_signals[@]} ]]; then
      log "POLICY" "✅ All golden signals implemented"
      ((checks_passed++))
    else
      log "POLICY" "❌ Incomplete golden signals implementation ($found_signals/${#golden_signals[@]})"
      ((violations++))
    fi
  fi
  
  # Check 3: Governance Files
  log "POLICY" "Checking governance files..."
  local governance_files=(".cursorrules" "README.md")
  
  for file in "${governance_files[@]}"; do
    if [[ -f "$app_dir/$file" ]]; then
      log "POLICY" "✅ Governance file found: $file"
      ((checks_passed++))
    else
      log "POLICY" "❌ Missing governance file: $file"
      ((violations++))
    fi
  done
  
  # Check 4: Security Standards
  log "POLICY" "Checking security standards..."
  
  # Check for secrets in code (basic scan)
  if find "$app_dir" -name "*.ts" -o -name "*.js" -o -name "*.json" | xargs grep -l "password\|secret\|key\|token" | grep -v node_modules | head -1 >/dev/null 2>&1; then
    log "POLICY" "⚠️  Potential secrets found in code - manual review required"
  else
    log "POLICY" "✅ No obvious secrets in code"
    ((checks_passed++))
  fi
  
  # Check 5: TypeScript Configuration
  if [[ -f "$app_dir/tsconfig.json" ]] || grep -q '"typescript"' "$app_dir/package.json" 2>/dev/null; then
    log "POLICY" "✅ TypeScript configuration found"
    ((checks_passed++))
  else
    log "POLICY" "❌ Missing TypeScript configuration"
    ((violations++))
  fi
  
  # Summary
  local total_checks=$((checks_passed + violations))
  local compliance_pct=$(( (checks_passed * 100) / total_checks ))
  
  log "POLICY" "Compliance Summary for $app_name:"
  log "POLICY" "  Checks Passed: $checks_passed"
  log "POLICY" "  Violations: $violations"
  log "POLICY" "  Compliance: $compliance_pct%"
  
  # Generate compliance report
  local report_file="receipts/compliance-$(date +%Y%m%d_%H%M%S)-${app_name}.json"
  mkdir -p receipts
  
  cat > "$report_file" <<EOF
{
  "timestamp": "$(date -Iseconds)",
  "app": "$app_name",
  "compliance_pct": $compliance_pct,
  "checks_passed": $checks_passed,
  "violations": $violations,
  "status": "$([ $violations -eq 0 ] && echo "COMPLIANT" || echo "NON_COMPLIANT")",
  "sre_endpoints": {
    "live": $([ -f "$app_dir/src/app/api/sre/live/route.ts" ] && echo "true" || echo "false"),
    "ready": $([ -f "$app_dir/src/app/api/sre/ready/route.ts" ] && echo "true" || echo "false"),
    "metrics": $([ -f "$app_dir/src/app/api/sre/metrics/route.ts" ] && echo "true" || echo "false")
  },
  "governance_files": {
    "cursorrules": $([ -f "$app_dir/.cursorrules" ] && echo "true" || echo "false"),
    "readme": $([ -f "$app_dir/README.md" ] && echo "true" || echo "false")
  }
}
EOF
  
  log "POLICY" "Compliance report saved: $report_file"
  
  # Exit with error if non-compliant
  if [[ $violations -gt 0 ]]; then
    fail "POLICY" "Application $app_name is NOT COMPLIANT - $violations violations found"
  fi
  
  log "POLICY" "✅ Application $app_name is COMPLIANT"
  return 0
}

# Validate all apps in the apps/ directory
validate_all_apps() {
  log "POLICY" "Running compliance validation for all applications..."
  
  local total_apps=0
  local compliant_apps=0
  
  for app_dir in apps/*/; do
    if [[ -d "$app_dir" ]]; then
      ((total_apps++))
      if validate_app_compliance "$app_dir"; then
        ((compliant_apps++))
      fi
    fi
  done
  
  log "POLICY" "Validation Summary:"
  log "POLICY" "  Total Apps: $total_apps"
  log "POLICY" "  Compliant: $compliant_apps"
  log "POLICY" "  Non-Compliant: $((total_apps - compliant_apps))"
  
  if [[ $compliant_apps -eq $total_apps ]]; then
    log "POLICY" "🎉 ALL APPLICATIONS ARE COMPLIANT"
    return 0
  else
    fail "POLICY" "Some applications are not compliant - see logs above"
  fi
}

# Main execution
case "${1:-help}" in
  app)
    shift
    validate_app_compliance "$1"
    ;;
  all)
    validate_all_apps
    ;;
  *)
    echo "Usage: $0 {app <directory>|all}"
    echo ""
    echo "Examples:"
    echo "  $0 app apps/flight-search"
    echo "  $0 all"
    ;;
esac