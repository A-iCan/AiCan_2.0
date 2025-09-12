#!/usr/bin/env bash
# Progressive deployment with feature flags (Microsoft Azure DevOps pattern)
set -euo pipefail
source "$(dirname "$0")/../lib/utils.sh"

# Configuration
APP_DIR="${APP_DIR:-apps/aican-fly}"
FEATURE_FLAGS_SERVICE="${FEATURE_FLAGS_SERVICE:-launchdarkly}" # or split.io, unleash
CANARY_PERCENTAGE="${CANARY_PERCENTAGE:-5}" # Start with 5% traffic
ROLLOUT_STAGES=(5 25 50 100) # Progressive rollout percentages
HEALTH_CHECK_TIMEOUT=300 # 5 minutes
ERROR_THRESHOLD="5" # 5% error rate threshold

# Feature flag management
manage_feature_flags() {
  local environment="$1"
  local feature_key="$2"
  local enabled="$3"
  local percentage="$4"
  
  log_info "🏳️ Managing feature flag: $feature_key (${percentage}% rollout)"
  
  case "$FEATURE_FLAGS_SERVICE" in
    "launchdarkly")
      manage_launchdarkly_flag "$environment" "$feature_key" "$enabled" "$percentage"
      ;;
    "split.io")
      manage_split_flag "$environment" "$feature_key" "$enabled" "$percentage"
      ;;
    "unleash")
      manage_unleash_flag "$environment" "$feature_key" "$enabled" "$percentage"
      ;;
    *)
      log_warn "Using local feature flags (no external service)"
      manage_local_flags "$environment" "$feature_key" "$enabled" "$percentage"
      ;;
  esac
}

# LaunchDarkly integration
manage_launchdarkly_flag() {
  local environment="$1"
  local feature_key="$2"
  local enabled="$3"
  local percentage="$4"
  
  if [[ -z "${LAUNCHDARKLY_API_TOKEN:-}" ]]; then
    log_error "LAUNCHDARKLY_API_TOKEN not set"
    return 1
  fi
  
  local project_key="aican-fly"
  
  # Update feature flag via API
  curl -X PATCH "https://app.launchdarkly.com/api/v2/flags/$project_key/$feature_key" \
    -H "Authorization: $LAUNCHDARKLY_API_TOKEN" \
    -H "Content-Type: application/json" \
    -d "{
      \"environments\": {
        \"$environment\": {
          \"on\": $enabled,
          \"rules\": [
            {
              \"variation\": 0,
              \"rollout\": {
                \"variations\": [
                  {\"variation\": 0, \"weight\": $((percentage * 1000))},
                  {\"variation\": 1, \"weight\": $(((100 - percentage) * 1000))}
                ]
              }
            }
          ]
        }
      }
    }" || log_error "Failed to update LaunchDarkly flag"
}

# Local feature flags fallback
manage_local_flags() {
  local environment="$1"
  local feature_key="$2"
  local enabled="$3"
  local percentage="$4"
  
  local flags_file="$APP_DIR/.feature-flags-$environment.json"
  
  # Create flags file if it doesn't exist
  if [[ ! -f "$flags_file" ]]; then
    echo '{}' > "$flags_file"
  fi
  
  # Update flag
  jq --arg key "$feature_key" --argjson enabled "$enabled" --argjson percentage "$percentage" \
    '.[$key] = {"enabled": $enabled, "percentage": $percentage, "updatedAt": now}' \
    "$flags_file" > "${flags_file}.tmp" && mv "${flags_file}.tmp" "$flags_file"
    
  log_info "Updated local feature flag: $feature_key"
}

# Health check with detailed metrics
perform_health_check() {
  local deployment_url="$1"
  local timeout="$2"
  
  log_info "💚 Performing health check on $deployment_url"
  
  local start_time
  start_time=$(date +%s)
  local end_time=$((start_time + timeout))
  
  local health_metrics=(
    "response_time:0"
    "error_rate:0" 
    "success_count:0"
    "error_count:0"
  )
  
  while [[ $(date +%s) -lt $end_time ]]; do
    local response_time
    local status_code
    
    # Measure response time and status
    response_time=$(curl -w "%{time_total}" -s -o /dev/null \
      "$deployment_url/api/health" || echo "0")
    status_code=$(curl -w "%{http_code}" -s -o /dev/null \
      "$deployment_url/api/health" || echo "000")
    
    if [[ "$status_code" == "200" ]]; then
      ((health_metrics[2]++)) # success_count
      log_debug "✅ Health check passed (${response_time}s)"
    else
      ((health_metrics[3]++)) # error_count
      log_warn "⚠️ Health check failed: $status_code"
    fi
    
    sleep 5
  done
  
  # Calculate error rate
  local total_checks=$((health_metrics[2] + health_metrics[3]))
  local error_rate=0
  if [[ $total_checks -gt 0 ]]; then
    error_rate=$(echo "scale=2; ${health_metrics[3]} * 100 / $total_checks" | bc)
  fi
  
  log_info "📊 Health check results: Success: ${health_metrics[2]}, Errors: ${health_metrics[3]}, Error Rate: ${error_rate}%"
  
  # Check if error rate exceeds threshold
  if (( $(echo "$error_rate > $ERROR_THRESHOLD" | bc -l) )); then
    log_error "🚨 Error rate ${error_rate}% exceeds threshold ${ERROR_THRESHOLD}%"
    return 1
  fi
  
  return 0
}

# Canary deployment
deploy_canary() {
  local feature_key="$1"
  local environment="$2"
  
  log_info "🐥 Starting canary deployment for $feature_key"
  
  # Deploy with feature flag at 0% (disabled)
  manage_feature_flags "$environment" "$feature_key" "true" "0"
  
  # Deploy application
  cd "$APP_DIR"
  local deployment_url
  deployment_url=$(vercel --prod --yes | awk '/https?:\/\/.*\.vercel\.app/ {u=$0} END{print u}')
  
  if [[ -z "$deployment_url" ]]; then
    log_error "Deployment failed"
    return 1
  fi
  
  log_success "✅ Application deployed to $deployment_url"
  
  # Progressive rollout
  for percentage in "${ROLLOUT_STAGES[@]}"; do
    log_info "📈 Rolling out to ${percentage}% of users"
    
    # Update feature flag
    manage_feature_flags "$environment" "$feature_key" "true" "$percentage"
    
    # Wait for rollout
    sleep 30
    
    # Perform health check
    if ! perform_health_check "$deployment_url" "$HEALTH_CHECK_TIMEOUT"; then
      log_error "🚨 Health check failed at ${percentage}% rollout - initiating rollback"
      rollback_deployment "$feature_key" "$environment"
      return 1
    fi
    
    # Monitor error rates and business metrics
    if ! monitor_business_metrics "$deployment_url" "$percentage"; then
      log_error "🚨 Business metrics degraded at ${percentage}% rollout - initiating rollback"
      rollback_deployment "$feature_key" "$environment"
      return 1
    fi
    
    log_success "✅ ${percentage}% rollout successful"
  done
  
  log_success "🎉 Canary deployment completed successfully"
}

# Monitor business metrics during rollout
monitor_business_metrics() {
  local deployment_url="$1"
  local rollout_percentage="$2"
  
  log_info "📊 Monitoring business metrics at ${rollout_percentage}% rollout"
  
  # Simulate API calls to measure conversion rates
  local search_requests=0
  local successful_searches=0
  local booking_attempts=0
  local successful_bookings=0
  
  for i in {1..20}; do # Sample 20 requests
    # Test flight search
    local search_status
    search_status=$(curl -s -w "%{http_code}" -o /dev/null \
      -X POST "$deployment_url/api/arrivals" \
      -H "Content-Type: application/json" \
      -d '{"origin":"LAX","destination":"JFK","arriveByLocal":"2025-12-01T18:00"}' || echo "000")
    
    ((search_requests++))
    if [[ "$search_status" == "200" ]]; then
      ((successful_searches++))
    fi
    
    sleep 1
  done
  
  # Calculate metrics
  local search_success_rate=0
  if [[ $search_requests -gt 0 ]]; then
    search_success_rate=$(echo "scale=2; $successful_searches * 100 / $search_requests" | bc)
  fi
  
  log_info "🎯 Business Metrics: Search Success Rate: ${search_success_rate}%"
  
  # Check business metric thresholds
  if (( $(echo "$search_success_rate < 90" | bc -l) )); then
    log_error "Search success rate ${search_success_rate}% below threshold 90%"
    return 1
  fi
  
  return 0
}

# Rollback deployment
rollback_deployment() {
  local feature_key="$1"
  local environment="$2"
  
  log_error "⏪ Initiating rollback for $feature_key"
  
  # Disable feature flag immediately
  manage_feature_flags "$environment" "$feature_key" "false" "0"
  
  # Send alert
  send_rollback_alert "$feature_key" "$environment"
  
  log_success "✅ Rollback completed"
}

# Send rollback alerts
send_rollback_alert() {
  local feature_key="$1"
  local environment="$2"
  
  local message="🚨 ROLLBACK ALERT\nFeature: $feature_key\nEnvironment: $environment\nTime: $(date)\nReason: Health check or business metrics failure"
  
  if [[ -n "${SLACK_WEBHOOK:-}" ]]; then
    curl -X POST "$SLACK_WEBHOOK" \
      -H 'Content-type: application/json' \
      --data "{\"text\": \"$message\"}" || true
  fi
  
  # Log to monitoring system
  echo "{\"timestamp\": \"$(date -Iseconds)\", \"level\": \"CRITICAL\", \"event\": \"rollback\", \"feature\": \"$feature_key\", \"environment\": \"$environment\"}" >> /var/log/aican-fly/rollbacks.log
}

# Main execution
main() {
  local feature_key="${1:-new-flight-search}"
  local environment="${2:-production}"
  
  log_info "🚀 Starting progressive deployment"
  log_info "Feature: $feature_key"
  log_info "Environment: $environment"
  log_info "Canary Percentage: $CANARY_PERCENTAGE%"
  
  # Ensure logging directory exists
  mkdir -p /var/log/aican-fly
  
  # Validate prerequisites
  command_exists vercel || { log_error "vercel CLI not found"; exit 1; }
  command_exists jq || { log_error "jq not found"; exit 1; }
  command_exists bc || { log_error "bc not found"; exit 1; }
  
  # Start deployment
  if deploy_canary "$feature_key" "$environment"; then
    log_success "🎉 Progressive deployment completed successfully"
    exit 0
  else
    log_error "🚨 Progressive deployment failed"
    exit 1
  fi
}

if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
  main "$@"
fi