#!/usr/bin/env bash
# modules/agents/main.sh - Platform Agents Module
# Manages AiCan Dev platform agents lifecycle

set -euo pipefail

# Source retry utilities for robust error handling
if [[ -f "${TU_LIB_DIR}/retry_utils.sh" ]]; then
  source "${TU_LIB_DIR}/retry_utils.sh"
fi

readonly MODULE_NAME="agents"
readonly MODULE_VERSION="1.0"
readonly MODULE_DESCRIPTION="Manage AiCan Dev platform agents"

# Function: module_execute
# Description: Standardized entry point for agent management
# Arguments: $1 (action: start|stop|restart|status), $2... (specific agents or 'all')
module_execute() {
  local action="${1:-status}"
  shift || true
  local targets=("$@")

  if [[ ${#targets[@]} -eq 0 ]]; then
    targets=("all")
  fi

  log "INFO" "Executing agents module: action=$action, targets=${targets[*]}"

  case "$action" in
    start)   start_agents "${targets[@]}" ;;
    stop)    stop_agents "${targets[@]}" ;;
    restart) restart_agents "${targets[@]}" ;;
    status)  show_agents_status "${targets[@]}" ;;
    health)  check_agents_health "${targets[@]}" ;;
    *)
      log "ERROR" "Unknown action: $action"
      log "INFO" "Available actions: start, stop, restart, status, health"
      return 1 ;;
  esac
}

# Function: get_agent_definitions
# Description: Define all platform agents with their configurations
get_agent_definitions() {
  cat << 'EOF'
llm-orchestrator:8110:/Users/nguythe/AiCan_2.0/aican-dev/platform/agents/llm_orchestrator.py:LLM Orchestrator
general-purpose:8104:/Users/nguythe/AiCan_2.0/aican-dev/platform/agents/general_purpose.py:General Purpose (Tu Proxy)
workflow-manager:8103:/Users/nguythe/AiCan_2.0/aican-dev/platform/agents/workflow_manager.py:Workflow Manager
code-quality:8101:/Users/nguythe/AiCan_2.0/aican-dev/platform/agents/code_quality.py:Code Quality
email-triage:8105:/Users/nguythe/AiCan_2.0/aican-dev/platform/agents/email_triage.py:Email Triage
EOF
}

# Function: start_agents
# Description: Start specified agents or all agents
start_agents() {
  local targets=("$@")

  log "INFO" "Starting platform agents..."

  while IFS=':' read -r agent_name port script_path display_name; do
    if should_process_agent "$agent_name" "${targets[@]}"; then
      start_single_agent "$agent_name" "$port" "$script_path" "$display_name"
    fi
  done < <(get_agent_definitions)

  log "SUCCESS" "Agent startup process completed"
}

# Function: start_single_agent
# Description: Start a single agent with health monitoring and security
start_single_agent() {
  local agent_name="$1"
  local port="$2"
  local script_path="$3"
  local display_name="$4"

  # SECURITY: Sanitize agent_name to prevent path traversal and command injection
  local agent_name_safe
  agent_name_safe=$(echo "$agent_name" | tr -cd '[:alnum:]_-' | head -c 50)

  if [[ -z "$agent_name_safe" ]]; then
    log "ERROR" "Invalid agent name after sanitization: $agent_name"
    return 1
  fi

  # SECURITY: Validate port range
  if [[ ! "$port" =~ ^[0-9]+$ ]] || [[ "$port" -lt 1024 ]] || [[ "$port" -gt 65535 ]]; then
    log "ERROR" "Invalid port number: $port (must be 1024-65535)"
    return 1
  fi

  # SECURITY: Validate script path is absolute and exists
  if [[ ! "$script_path" =~ ^/.*\.py$ ]] || [[ ! -f "$script_path" ]]; then
    log "ERROR" "Invalid or missing script path: $script_path"
    return 1
  fi

  # Check if port is already in use
  if lsof -i ":$port" >/dev/null 2>&1; then
    log "WARN" "Port $port already in use for $display_name"
    return 0
  fi

  log "INFO" "Starting $display_name on port $port..."

  # SECURITY: Set resource limits per persistence protocol
  ulimit -m 2097152      # 2GB memory limit
  ulimit -t 3600         # 1 hour CPU time limit
  ulimit -f 1048576      # 1GB file size limit
  ulimit -n 1024         # Max 1024 open files

  # Start agent with security constraints and sanitized names
  nice -n 10 nohup python3 "$script_path" > "/tmp/${agent_name_safe}.log" 2>&1 &
  local pid=$!

  # Wait briefly and verify it's still running
  sleep 2
  if kill -0 "$pid" 2>/dev/null; then
    log "SUCCESS" "✅ $display_name started (PID: $pid, Port: $port)"
  else
    log "ERROR" "❌ $display_name failed to start"
    return 1
  fi
}

# Function: stop_agents
# Description: Stop specified agents or all agents
stop_agents() {
  local targets=("$@")

  log "INFO" "Stopping platform agents..."

  while IFS=':' read -r agent_name port script_path display_name; do
    if should_process_agent "$agent_name" "${targets[@]}"; then
      stop_single_agent "$agent_name" "$port" "$display_name"
    fi
  done < <(get_agent_definitions)

  log "SUCCESS" "Agent shutdown process completed"
}

# Function: stop_single_agent
# Description: Stop a single agent gracefully
stop_single_agent() {
  local agent_name="$1"
  local port="$2"
  local display_name="$3"

  # Find processes using the port
  local pids
  pids=$(lsof -ti ":$port" 2>/dev/null || true)

  if [[ -z "$pids" ]]; then
    log "INFO" "$display_name not running on port $port"
    return 0
  fi

  log "INFO" "Stopping $display_name (PIDs: $pids)..."

  # Send TERM signal first (graceful shutdown)
  echo "$pids" | xargs -r kill -TERM 2>/dev/null || true

  # Wait for graceful shutdown
  sleep 3

  # Check if still running, force kill if necessary
  local remaining_pids
  remaining_pids=$(lsof -ti ":$port" 2>/dev/null || true)

  if [[ -n "$remaining_pids" ]]; then
    log "WARN" "Force killing $display_name (PIDs: $remaining_pids)..."
    echo "$remaining_pids" | xargs -r kill -KILL 2>/dev/null || true
    sleep 1
  fi

  log "SUCCESS" "✅ $display_name stopped"
}

# Function: show_agents_status
# Description: Display status of all or specified agents
show_agents_status() {
  local targets=("$@")

  log "INFO" "Platform Agent Status Report"
  log "INFO" "============================"

  while IFS=':' read -r agent_name port script_path display_name; do
    if should_process_agent "$agent_name" "${targets[@]}"; then
      check_single_agent_status "$agent_name" "$port" "$display_name"
    fi
  done < <(get_agent_definitions)
}

# Function: check_single_agent_status
# Description: Check status of a single agent with circuit breaker
check_single_agent_status() {
  local agent_name="$1"
  local port="$2"
  local display_name="$3"

  # Check if process is running on port
  if lsof -i ":$port" >/dev/null 2>&1; then
    # Try health check via HTTP with circuit breaker
    if health_check_with_circuit_breaker "$agent_name" "http://localhost:$port/health" 5; then
      log "SUCCESS" "✅ $display_name (localhost:$port) - Healthy"
    else
      log "WARN" "⚠️  $display_name (localhost:$port) - Running but unhealthy"
    fi
  else
    log "ERROR" "❌ $display_name (localhost:$port) - Not running"
  fi
}

# Function: check_agents_health
# Description: Perform detailed health checks on agents
check_agents_health() {
  local targets=("$@")

  log "INFO" "Performing detailed health checks..."

  local total_agents=0
  local healthy_agents=0

  while IFS=':' read -r agent_name port script_path display_name; do
    if should_process_agent "$agent_name" "${targets[@]}"; then
      total_agents=$((total_agents + 1))

      if perform_health_check "$agent_name" "$port" "$display_name"; then
        healthy_agents=$((healthy_agents + 1))
      fi
    fi
  done < <(get_agent_definitions)

  log "INFO" "Health Check Summary: $healthy_agents/$total_agents agents healthy"

  if [[ $healthy_agents -eq $total_agents ]]; then
    log "SUCCESS" "🎉 All agents are healthy"
    return 0
  else
    log "ERROR" "⚠️  Some agents require attention"
    return 1
  fi
}

# Function: perform_health_check
# Description: Detailed health check for a single agent
perform_health_check() {
  local agent_name="$1"
  local port="$2"
  local display_name="$3"

  # Check port binding
  if ! lsof -i ":$port" >/dev/null 2>&1; then
    log "ERROR" "❌ $display_name - Not bound to port $port"
    return 1
  fi

  # Check HTTP health endpoint
  local health_response
  if health_response=$(curl -s --max-time 5 "http://localhost:$port/health" 2>/dev/null); then
    log "SUCCESS" "✅ $display_name - Health endpoint responsive"

    # Try to parse health response if it's JSON
    if echo "$health_response" | jq . >/dev/null 2>&1; then
      local status
      status=$(echo "$health_response" | jq -r '.status // "unknown"' 2>/dev/null)
      log "DEBUG" "  Status: $status"
    fi

    return 0
  else
    log "ERROR" "❌ $display_name - Health endpoint unresponsive"
    return 1
  fi
}

# Function: restart_agents
# Description: Restart specified agents
restart_agents() {
  local targets=("$@")

  log "INFO" "Restarting agents: ${targets[*]}"
  stop_agents "${targets[@]}"
  sleep 2
  start_agents "${targets[@]}"
}

# Function: should_process_agent
# Description: Check if agent should be processed based on targets
should_process_agent() {
  local agent_name="$1"
  shift
  local targets=("$@")

  # If targets contains "all", process all agents
  for target in "${targets[@]}"; do
    if [[ "$target" == "all" || "$target" == "$agent_name" ]]; then
      return 0
    fi
  done

  return 1
}

# Module self-test function
module_test() {
  log "INFO" "Running agents module self-test..."
  log "INFO" "Available agent definitions:"
  get_agent_definitions | while IFS=':' read -r agent_name port script_path display_name; do
    log "INFO" "  $agent_name ($display_name) - $script_path:$port"
  done
}

# Export functions
export -f module_execute module_test
