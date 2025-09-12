#!/usr/bin/env bash
# Notion-backed Observability System
# Enterprise logging following Google/AWS/Microsoft platform engineering patterns

set -euo pipefail

# Configuration
: "${NOTION_MCP_TOKEN:?Need Notion token}"
: "${NOTION_DB_ID:?Need Notion DB ID}"
readonly CLI_MODEL="claude-opus-4.1"
readonly SESSIONS_DIR="$HOME/.aican_sessions"
readonly ENHANCED_LOG="$SESSIONS_DIR/enhanced.log"

# Ensure sessions directory exists
mkdir -p "$SESSIONS_DIR"

# Enhanced logging function with Notion integration
log_to_notion() {
  local status="$1"
  local detail="$2"
  local component="${3:-DevApp}"
  local severity="${4:-INFO}"
  
  local ts
  ts=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
  
  # Local logging first (always works)
  echo "$ts | $status | $component | $severity | $detail" >> "$ENHANCED_LOG"
  
  # Notion logging (with fallback handling)
  local payload
  payload=$(jq -n \
    --arg ts "$ts" \
    --arg status "$status" \
    --arg detail "$detail" \
    --arg component "$component" \
    --arg severity "$severity" \
    '{
      parent: { database_id: env.NOTION_DB_ID },
      properties: {
        Timestamp: { date: { start: $ts } },
        Status: { select: { name: $status } },
        Component: { select: { name: $component } },
        Severity: { select: { name: $severity } },
        Details: { rich_text: [{ text: { content: $detail } }] },
        Session: { rich_text: [{ text: { content: env.USER } }] }
      }
    }')

  # Attempt Notion logging with timeout and error handling
  if timeout 10s claude --model="$CLI_MODEL" --output-format=json --permission-prompt-tool notion <<EOF 2>/dev/null
Log event to Notion:
$payload
EOF
  then
    echo "$ts | NotionLogSuccess | Event logged to Notion successfully" >> "$ENHANCED_LOG"
  else
    echo "$ts | NotionLogFailure | Failed to log to Notion, local log only" >> "$ENHANCED_LOG"
  fi
}

# System metrics collection
collect_system_metrics() {
  local cpu_usage memory_usage disk_usage load_avg
  
  # CPU usage (macOS compatible)
  cpu_usage=$(ps -A -o %cpu | awk '{s+=$1} END {print s}' | cut -d. -f1)
  
  # Memory usage (macOS compatible)
  memory_usage=$(vm_stat | grep "Pages active" | awk '{print $3}' | sed 's/\.//')
  memory_usage=$((memory_usage * 4096 / 1024 / 1024)) # Convert to MB
  
  # Disk usage
  disk_usage=$(df -h / | awk 'NR==2 {print $5}' | sed 's/%//')
  
  # Load average
  load_avg=$(uptime | awk -F'load average:' '{print $2}' | awk '{print $1}' | sed 's/,//')
  
  echo "CPU:${cpu_usage}%,Memory:${memory_usage}MB,Disk:${disk_usage}%,Load:${load_avg}"
}

# Enhanced event logging with system context
log_system_event() {
  local status="$1"
  local detail="$2"
  local component="${3:-System}"
  
  local metrics
  metrics=$(collect_system_metrics)
  local enhanced_detail="$detail | Metrics: $metrics"
  
  # Determine severity based on system state
  local severity="INFO"
  if echo "$metrics" | grep -q "CPU:[89][0-9]%" || echo "$metrics" | grep -q "CPU:100%"; then
    severity="WARN"
  elif echo "$metrics" | grep -q "Memory:[0-9][0-9][0-9][0-9]MB"; then
    severity="WARN"
  fi
  
  log_to_notion "$status" "$enhanced_detail" "$component" "$severity"
}

# Process monitoring and alerting
monitor_critical_processes() {
  local processes=("node" "npm" "tmux")
  local status_summary=""
  
  for process in "${processes[@]}"; do
    local count
    count=$(pgrep -c "$process" 2>/dev/null || echo 0)
    status_summary="${status_summary}${process}:${count} "
  done
  
  log_to_notion "ProcessMonitor" "Active processes: $status_summary" "Monitor" "INFO"
}

# Port monitoring
monitor_ports() {
  local ports=(3000 3001 3002 3100 3101 3102)
  local port_status=""
  
  for port in "${ports[@]}"; do
    if lsof -ti:$port > /dev/null 2>&1; then
      port_status="${port_status}${port}:USED "
    else
      port_status="${port_status}${port}:FREE "
    fi
  done
  
  log_to_notion "PortMonitor" "Port status: $port_status" "Monitor" "INFO"
}

# Main execution based on arguments
case "${1:-help}" in
  "log")
    if [[ $# -ge 3 ]]; then
      log_to_notion "$2" "$3" "${4:-DevApp}" "${5:-INFO}"
    else
      echo "Usage: $0 log <Status> <Detail> [Component] [Severity]"
      exit 1
    fi
    ;;
  "system")
    if [[ $# -ge 3 ]]; then
      log_system_event "$2" "$3" "${4:-System}"
    else
      echo "Usage: $0 system <Status> <Detail> [Component]"
      exit 1
    fi
    ;;
  "monitor")
    monitor_critical_processes
    monitor_ports
    ;;
  "metrics")
    metrics=$(collect_system_metrics)
    log_to_notion "SystemMetrics" "$metrics" "Monitor" "INFO"
    echo "System metrics: $metrics"
    ;;
  "help"|*)
    cat << EOF
Notion-backed Observability System

USAGE:
    $0 <command> [args...]

COMMANDS:
    log <status> <detail> [component] [severity]
        Log event to Notion and local file
        
    system <status> <detail> [component]
        Log system event with metrics
        
    monitor
        Monitor processes and ports
        
    metrics
        Collect and log system metrics
        
    help
        Show this help message

EXAMPLES:
    $0 log SessionStarted "DevApp session initiated"
    $0 system ServiceStarted "App Factory frontend started" "AppFactory"
    $0 monitor
    $0 metrics

ENVIRONMENT:
    NOTION_MCP_TOKEN - Required Notion API token
    NOTION_DB_ID     - Required Notion database ID

LOG FILES:
    Enhanced log: $ENHANCED_LOG
    
EOF
    ;;
esac

exit 0