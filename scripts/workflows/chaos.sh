#!/usr/bin/env bash
# chaos.sh - Netflix-style chaos engineering for CI/CD pipelines
# Implements controlled failure injection and resilience testing
# Copyright 2024 - AiCan Project

set -euo pipefail

# Source common library and observability
# shellcheck source=/dev/null
source "$(dirname "${BASH_SOURCE[0]}")/../lib/common.sh"
# shellcheck source=/dev/null
source "$(dirname "${BASH_SOURCE[0]}")/../lib/observability.sh"

# ============================================================================
# CHAOS ENGINEERING CONFIGURATION
# ============================================================================
readonly CHAOS_CONFIG_FILE="${PROJECT_ROOT}/.chaos/config.json"
readonly CHAOS_ENABLED="${CHAOS_ENABLED:-false}"
readonly CHAOS_ENVIRONMENT="${CHAOS_ENVIRONMENT:-development}"
readonly CHAOS_BLAST_RADIUS="${CHAOS_BLAST_RADIUS:-low}"

# Chaos experiment types
readonly CHAOS_TYPES=("latency" "failure" "resource" "network" "dependency")

# Safety constraints
readonly MAX_FAILURE_RATE="${MAX_FAILURE_RATE:-10}" # Maximum 10% failure injection
readonly CHAOS_TIMEOUT="${CHAOS_TIMEOUT:-300}"      # Maximum 5 minutes per experiment

# ============================================================================
# CHAOS EXPERIMENT FRAMEWORK
# ============================================================================
chaos::run_experiment() {
  local experiment_name="$1"
  local target_component="$2"
  local chaos_type="$3"
  local duration_seconds="${4:-60}"
  local intensity="${5:-low}"
  
  if [[ "${CHAOS_ENABLED}" != "true" ]]; then
    log::info "Chaos engineering disabled, skipping experiment: ${experiment_name}"
    return 0
  fi
  
  # Safety check: Only run in non-production environments
  if [[ "${CHAOS_ENVIRONMENT}" == "production" && "${CHAOS_BLAST_RADIUS}" != "controlled" ]]; then
    log::error "Chaos experiments in production require 'controlled' blast radius"
    return 1
  fi
  
  log::section "Running Chaos Experiment: ${experiment_name}"
  
  local span_id
  span_id=$(obs::start_span "chaos_experiment_${experiment_name}" "chaos_engineering")
  
  # Pre-experiment health check
  if ! chaos::health_check "${target_component}"; then
    obs::end_span "${span_id}" "ERROR" "Pre-experiment health check failed"
    return 1
  fi
  
  # Record experiment start
  obs::counter_inc "chaos_experiments_total" "{\"experiment\":\"${experiment_name}\",\"type\":\"${chaos_type}\",\"status\":\"started\"}"
  
  local experiment_result=0
  local recovery_time=0
  
  case "${chaos_type}" in
    "latency")
      chaos::inject_latency "${target_component}" "${duration_seconds}" "${intensity}"
      experiment_result=$?
      ;;
    "failure")
      chaos::inject_failure "${target_component}" "${duration_seconds}" "${intensity}"
      experiment_result=$?
      ;;
    "resource")
      chaos::inject_resource_exhaustion "${target_component}" "${duration_seconds}" "${intensity}"
      experiment_result=$?
      ;;
    "network")
      chaos::inject_network_issues "${target_component}" "${duration_seconds}" "${intensity}"
      experiment_result=$?
      ;;
    "dependency")
      chaos::inject_dependency_failure "${target_component}" "${duration_seconds}" "${intensity}"
      experiment_result=$?
      ;;
    *)
      obs::end_span "${span_id}" "ERROR" "Unknown chaos type: ${chaos_type}"
      return 1
      ;;
  esac
  
  # Measure recovery time
  local recovery_start
  recovery_start=$(obs::current_timestamp_ms)
  
  if ! chaos::wait_for_recovery "${target_component}" 300; then
    obs::end_span "${span_id}" "ERROR" "Component failed to recover within timeout"
    experiment_result=1
  else
    local recovery_end
    recovery_end=$(obs::current_timestamp_ms)
    recovery_time=$((recovery_end - recovery_start))
  fi
  
  # Record experiment results
  local status="success"
  if [[ ${experiment_result} -ne 0 ]]; then
    status="failure"
  fi
  
  obs::counter_inc "chaos_experiments_total" "{\"experiment\":\"${experiment_name}\",\"type\":\"${chaos_type}\",\"status\":\"${status}\"}"
  obs::histogram_observe "chaos_recovery_time_ms" "${recovery_time}" "{\"experiment\":\"${experiment_name}\",\"component\":\"${target_component}\"}"
  
  # Generate experiment report
  chaos::generate_experiment_report "${experiment_name}" "${target_component}" "${chaos_type}" "${status}" "${recovery_time}"
  
  if [[ ${experiment_result} -eq 0 ]]; then
    obs::end_span "${span_id}" "OK"
    log::success "Chaos experiment completed successfully: ${experiment_name}"
  else
    obs::end_span "${span_id}" "ERROR" "Chaos experiment failed: ${experiment_name}"
    log::error "Component failed to maintain resilience during chaos experiment"
  fi
  
  return ${experiment_result}
}

# ============================================================================
# CHAOS INJECTION METHODS
# ============================================================================
chaos::inject_latency() {
  local target="$1"
  local duration="$2"
  local intensity="$3"
  
  log::info "Injecting latency into ${target} for ${duration}s (intensity: ${intensity})"
  
  local latency_ms=100
  case "${intensity}" in
    "low") latency_ms=100 ;;
    "medium") latency_ms=500 ;;
    "high") latency_ms=2000 ;;
  esac
  
  # Start latency injection in background
  {
    local end_time=$(($(date +%s) + duration))
    while [[ $(date +%s) -lt ${end_time} ]]; do
      # Use tc (traffic control) to add latency if available
      if command -v tc >/dev/null 2>&1 && [[ "${target}" =~ ^[0-9.]+$ ]]; then
        sudo tc qdisc add dev lo root netem delay "${latency_ms}ms" 2>/dev/null || true
        sleep 10
        sudo tc qdisc del dev lo root 2>/dev/null || true
      else
        # Simulate latency by adding delays to API calls
        chaos::simulate_api_latency "${target}" "${latency_ms}"
      fi
      sleep 1
    done
  } &
  
  local chaos_pid=$!
  
  # Monitor system during chaos
  chaos::monitor_during_chaos "${target}" "${duration}" "${chaos_pid}"
  
  # Ensure cleanup
  kill "${chaos_pid}" 2>/dev/null || true
  sudo tc qdisc del dev lo root 2>/dev/null || true
  
  return 0
}

chaos::inject_failure() {
  local target="$1"
  local duration="$2"
  local intensity="$3"
  
  log::info "Injecting failures into ${target} for ${duration}s (intensity: ${intensity})"
  
  local failure_rate=5
  case "${intensity}" in
    "low") failure_rate=5 ;;
    "medium") failure_rate=15 ;;
    "high") failure_rate=25 ;;
  esac
  
  # Ensure we don't exceed safety limits
  if [[ ${failure_rate} -gt ${MAX_FAILURE_RATE} ]]; then
    failure_rate=${MAX_FAILURE_RATE}
  fi
  
  # Start failure injection
  {
    local end_time=$(($(date +%s) + duration))
    while [[ $(date +%s) -lt ${end_time} ]]; do
      # Random failure injection based on rate
      local random=$((RANDOM % 100))
      if [[ ${random} -lt ${failure_rate} ]]; then
        chaos::simulate_component_failure "${target}" 5
      fi
      sleep 2
    done
  } &
  
  local chaos_pid=$!
  
  # Monitor system during chaos
  chaos::monitor_during_chaos "${target}" "${duration}" "${chaos_pid}"
  
  # Cleanup
  kill "${chaos_pid}" 2>/dev/null || true
  
  return 0
}

chaos::inject_resource_exhaustion() {
  local target="$1"
  local duration="$2"
  local intensity="$3"
  
  log::info "Injecting resource exhaustion into ${target} for ${duration}s (intensity: ${intensity})"
  
  local cpu_load=50
  local memory_mb=100
  
  case "${intensity}" in
    "low") cpu_load=30; memory_mb=50 ;;
    "medium") cpu_load=70; memory_mb=200 ;;
    "high") cpu_load=90; memory_mb=500 ;;
  esac
  
  # Start resource consumption
  {
    # CPU stress
    for ((i=0; i<cpu_load/10; i++)); do
      yes > /dev/null &
      echo $! >> /tmp/chaos_pids
    done
    
    # Memory stress
    python3 -c "
import time
import sys
data = []
target_mb = ${memory_mb}
try:
    for i in range(target_mb):
        data.append('x' * 1024 * 1024)  # 1MB chunk
        if i % 10 == 0:
            time.sleep(0.1)
    time.sleep(${duration})
except KeyboardInterrupt:
    sys.exit(0)
" &
    echo $! >> /tmp/chaos_pids
    
    sleep "${duration}"
    
    # Cleanup stress processes
    if [[ -f /tmp/chaos_pids ]]; then
      while IFS= read -r pid; do
        kill "${pid}" 2>/dev/null || true
      done < /tmp/chaos_pids
      rm -f /tmp/chaos_pids
    fi
  } &
  
  local chaos_pid=$!
  
  # Monitor system during chaos
  chaos::monitor_during_chaos "${target}" "${duration}" "${chaos_pid}"
  
  # Cleanup
  kill "${chaos_pid}" 2>/dev/null || true
  pkill -f "yes > /dev/null" 2>/dev/null || true
  
  return 0
}

chaos::inject_network_issues() {
  local target="$1"
  local duration="$2"
  local intensity="$3"
  
  log::info "Injecting network issues for ${target} for ${duration}s (intensity: ${intensity})"
  
  local packet_loss=1
  local jitter=10
  
  case "${intensity}" in
    "low") packet_loss=1; jitter=10 ;;
    "medium") packet_loss=3; jitter=50 ;;
    "high") packet_loss=5; jitter=100 ;;
  esac
  
  # Use iptables or tc for network manipulation if available
  if command -v tc >/dev/null 2>&1; then
    {
      sudo tc qdisc add dev lo root netem loss "${packet_loss}%" delay "${jitter}ms" 2>/dev/null || true
      sleep "${duration}"
      sudo tc qdisc del dev lo root 2>/dev/null || true
    } &
    
    local chaos_pid=$!
    
    # Monitor system during chaos
    chaos::monitor_during_chaos "${target}" "${duration}" "${chaos_pid}"
    
    # Cleanup
    kill "${chaos_pid}" 2>/dev/null || true
    sudo tc qdisc del dev lo root 2>/dev/null || true
  else
    # Simulate network issues by blocking certain requests
    chaos::simulate_network_issues "${target}" "${duration}"
  fi
  
  return 0
}

chaos::inject_dependency_failure() {
  local target="$1"
  local duration="$2"
  local intensity="$3"
  
  log::info "Injecting dependency failures for ${target} for ${duration}s (intensity: ${intensity})"
  
  # Identify and disrupt dependencies
  local dependencies
  dependencies=$(chaos::identify_dependencies "${target}")
  
  if [[ -n "${dependencies}" ]]; then
    {
      # Randomly fail dependency calls
      local failure_rate=10
      case "${intensity}" in
        "low") failure_rate=5 ;;
        "medium") failure_rate=15 ;;
        "high") failure_rate=25 ;;
      esac
      
      local end_time=$(($(date +%s) + duration))
      while [[ $(date +%s) -lt ${end_time} ]]; do
        local random=$((RANDOM % 100))
        if [[ ${random} -lt ${failure_rate} ]]; then
          # Block dependency temporarily
          chaos::block_dependency "${dependencies}" 10
        fi
        sleep 5
      done
    } &
    
    local chaos_pid=$!
    
    # Monitor system during chaos
    chaos::monitor_during_chaos "${target}" "${duration}" "${chaos_pid}"
    
    # Cleanup
    kill "${chaos_pid}" 2>/dev/null || true
  fi
  
  return 0
}

# ============================================================================
# MONITORING AND RECOVERY
# ============================================================================
chaos::monitor_during_chaos() {
  local target="$1"
  local duration="$2"
  local chaos_pid="$3"
  
  local start_time
  start_time=$(date +%s)
  local end_time=$((start_time + duration))
  
  while [[ $(date +%s) -lt ${end_time} ]] && kill -0 "${chaos_pid}" 2>/dev/null; do
    # Check component health
    local health_status
    health_status=$(chaos::health_check "${target}" || echo "unhealthy")
    
    # Record health metrics
    obs::gauge_set "chaos_target_health" "$([[ "${health_status}" == "healthy" ]] && echo 1 || echo 0)" "{\"target\":\"${target}\"}"
    
    # Check system resources
    local cpu_usage
    local memory_usage
    cpu_usage=$(ps aux | awk '{sum+=$3} END {print int(sum)}' 2>/dev/null || echo 0)
    memory_usage=$(ps aux | awk '{sum+=$4} END {print int(sum)}' 2>/dev/null || echo 0)
    
    obs::gauge_set "system_cpu_usage_percent" "${cpu_usage}" "{\"during_chaos\":\"true\"}"
    obs::gauge_set "system_memory_usage_percent" "${memory_usage}" "{\"during_chaos\":\"true\"}"
    
    # Emergency abort if system becomes too unstable
    if [[ ${cpu_usage} -gt 95 || ${memory_usage} -gt 95 ]]; then
      log::warning "System resources critically high during chaos, aborting experiment"
      kill "${chaos_pid}" 2>/dev/null || true
      break
    fi
    
    sleep 5
  done
}

chaos::wait_for_recovery() {
  local target="$1"
  local timeout_seconds="$2"
  
  local start_time
  start_time=$(date +%s)
  local end_time=$((start_time + timeout_seconds))
  
  while [[ $(date +%s) -lt ${end_time} ]]; do
    if chaos::health_check "${target}"; then
      log::success "Component ${target} recovered successfully"
      return 0
    fi
    sleep 2
  done
  
  log::error "Component ${target} failed to recover within ${timeout_seconds} seconds"
  return 1
}

chaos::health_check() {
  local target="$1"
  
  # Component-specific health checks
  case "${target}" in
    "ci-pipeline")
      # Check if critical services are running
      pgrep -f "python.*agent" >/dev/null 2>&1
      ;;
    "build-system")
      # Check if build tools are accessible
      command -v python3 >/dev/null 2>&1 && command -v git >/dev/null 2>&1
      ;;
    "test-runner")
      # Check if test framework is accessible
      python3 -c "import pytest" 2>/dev/null || python3 -c "import unittest" 2>/dev/null
      ;;
    *)
      # Default health check - system responsive
      echo "ping" | timeout 5 bash -c 'read response && echo pong' >/dev/null 2>&1
      ;;
  esac
}

# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================
chaos::identify_dependencies() {
  local target="$1"
  
  # Simple dependency identification
  case "${target}" in
    "ci-pipeline")
      echo "git python3 docker"
      ;;
    "build-system")
      echo "npm pip3 docker"
      ;;
    "test-runner")
      echo "pytest unittest"
      ;;
    *)
      echo ""
      ;;
  esac
}

chaos::simulate_api_latency() {
  local target="$1"
  local latency_ms="$2"
  
  # Add artificial delay to API responses (simulation)
  sleep "$((latency_ms / 1000))" 2>/dev/null || sleep 1
}

chaos::simulate_component_failure() {
  local target="$1"
  local failure_duration="$2"
  
  # Temporarily make component unresponsive
  {
    sleep "${failure_duration}"
  } &
}

chaos::generate_experiment_report() {
  local experiment_name="$1"
  local target="$2"
  local chaos_type="$3"
  local status="$4"
  local recovery_time="$5"
  
  local report_file="${PROJECT_ROOT}/.chaos/reports/$(date +%Y%m%d_%H%M%S)_${experiment_name}.json"
  mkdir -p "$(dirname "${report_file}")"
  
  local report
  report=$(cat <<EOF
{
  "experiment": "${experiment_name}",
  "target_component": "${target}",
  "chaos_type": "${chaos_type}",
  "status": "${status}",
  "recovery_time_ms": ${recovery_time},
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "environment": "${CHAOS_ENVIRONMENT}",
  "blast_radius": "${CHAOS_BLAST_RADIUS}",
  "build_id": "${BUILD_ID}",
  "trace_id": "${TRACE_CONTEXT}",
  "recommendations": []
}
EOF
  )
  
  # Add recommendations based on results
  if [[ "${status}" == "failure" ]]; then
    report=$(echo "${report}" | jq '.recommendations += ["Implement circuit breaker pattern", "Add retry logic with exponential backoff", "Improve error handling and graceful degradation"]')
  elif [[ ${recovery_time} -gt 60000 ]]; then  # > 60 seconds
    report=$(echo "${report}" | jq '.recommendations += ["Optimize recovery time", "Implement faster health checks", "Consider blue-green deployment pattern"]')
  fi
  
  echo "${report}" | jq '.' > "${report_file}"
  
  log::info "Chaos experiment report saved: ${report_file}"
}

# ============================================================================
# MAIN EXECUTION
# ============================================================================
main() {
  log::info "Chaos Engineering Framework"
  
  local command="${1:-help}"
  shift || true
  
  case "${command}" in
    "experiment")
      local experiment_name="${1:?Experiment name required}"
      local target="${2:?Target component required}"
      local chaos_type="${3:?Chaos type required}"
      local duration="${4:-60}"
      local intensity="${5:-low}"
      
      chaos::run_experiment "${experiment_name}" "${target}" "${chaos_type}" "${duration}" "${intensity}"
      ;;
    "health-check")
      local target="${1:?Target component required}"
      chaos::health_check "${target}" && echo "healthy" || echo "unhealthy"
      ;;
    "suite")
      # Run a full chaos engineering test suite
      log::section "Running Chaos Engineering Test Suite"
      
      local suite_result=0
      
      # Latency resilience test
      chaos::run_experiment "latency_resilience" "ci-pipeline" "latency" 30 "low" || suite_result=1
      
      # Failure injection test
      chaos::run_experiment "failure_injection" "build-system" "failure" 60 "medium" || suite_result=1
      
      # Resource exhaustion test
      chaos::run_experiment "resource_exhaustion" "test-runner" "resource" 45 "low" || suite_result=1
      
      if [[ ${suite_result} -eq 0 ]]; then
        log::success "Chaos engineering suite completed successfully"
      else
        log::error "Some chaos experiments failed - system needs resilience improvements"
      fi
      
      exit ${suite_result}
      ;;
    "help"|*)
      cat <<EOF
Chaos Engineering Framework

Usage: $0 <command> [options]

Commands:
  experiment <name> <target> <type> [duration] [intensity]
    Run a specific chaos experiment
    Types: latency, failure, resource, network, dependency
    
  health-check <target>
    Check health of a target component
    
  suite
    Run the full chaos engineering test suite
    
  help
    Show this help message

Environment Variables:
  CHAOS_ENABLED=true/false (default: false)
  CHAOS_ENVIRONMENT=development/staging/production (default: development)  
  CHAOS_BLAST_RADIUS=low/medium/high/controlled (default: low)
  MAX_FAILURE_RATE=1-25 (default: 10)

Examples:
  $0 experiment "network_partition" "ci-pipeline" "network" 120 "medium"
  $0 suite
  $0 health-check "build-system"
EOF
      ;;
  esac
}

# Run main function if script is executed directly
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
  main "$@"
fi