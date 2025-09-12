#!/usr/bin/env bash
# CPU Agent Monitor - Enterprise Resource Management
# Implements throttling and alerting for developer comfort during heavy AI orchestration

set -euo pipefail

# Configuration
readonly SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly SESSIONS_DIR="$HOME/.aican_sessions"
readonly MONITOR_LOG="$SESSIONS_DIR/cpu-monitor.log"
readonly PID_FILE="$SESSIONS_DIR/cpu-monitor.pid"
readonly LOG_EVENT_SCRIPT="$SCRIPT_DIR/../ecosystem/log_devapp_event.sh"

# Thresholds (enterprise DevEx team standards)
readonly CPU_HIGH_THRESHOLD=75
readonly CPU_CRITICAL_THRESHOLD=90
readonly MEMORY_HIGH_THRESHOLD=4096   # MB
readonly MEMORY_CRITICAL_THRESHOLD=6144 # MB
readonly CHECK_INTERVAL=15             # seconds
readonly COOLDOWN_PERIOD=300           # 5 minutes

# State tracking
declare -g last_throttle_time=0
declare -g throttle_active=false
declare -g high_usage_count=0

# Logging function
log_monitor() {
    local level="$1"
    local message="$2"
    local timestamp
    timestamp=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
    echo "[$timestamp] [$level] $message" | tee -a "$MONITOR_LOG"
    
    # Log to Notion if available
    if [[ -x "$LOG_EVENT_SCRIPT" ]]; then
        "$LOG_EVENT_SCRIPT" log "ResourceMonitor" "$message" "Monitor" "$level" 2>/dev/null || true
    fi
}

# System metrics collection (macOS optimized)
get_cpu_usage() {
    # Average CPU usage over last second
    local cpu_usage
    cpu_usage=$(ps -A -o %cpu | awk '{s+=$1} END {printf "%.0f", s}')
    echo "${cpu_usage:-0}"
}

get_memory_usage() {
    # Memory usage in MB
    local memory_mb
    memory_mb=$(vm_stat | awk '
        /Pages active/ { active = $3 }
        /Pages wired down/ { wired = $4 }
        /Pages occupied by compressor/ { compressed = $5 }
        END { 
            gsub(/\./, "", active)
            gsub(/\./, "", wired) 
            gsub(/\./, "", compressed)
            total = (active + wired + compressed) * 4096 / 1024 / 1024
            printf "%.0f", total
        }')
    echo "${memory_mb:-0}"
}

get_load_average() {
    uptime | awk -F'load average:' '{print $2}' | awk '{gsub(/,/, ""); print $1}'
}

# Process identification and management
get_heavy_processes() {
    # Find processes using >20% CPU
    ps -eo pid,pcpu,pmem,comm --sort=-pcpu | awk 'NR>1 && $2>20.0 {printf "%s:%s%% ", $4, $2}' | head -5
}

get_aican_processes() {
    # Find AiCan-related processes
    pgrep -l -f "(node|npm|next|aican)" | head -5 | awk '{printf "%s:%s ", $2, $1}'
}

# Throttling actions
throttle_non_critical_services() {
    if [[ "$throttle_active" == "true" ]]; then
        return 0
    fi
    
    log_monitor "WARN" "Initiating throttling due to high resource usage"
    throttle_active=true
    last_throttle_time=$(date +%s)
    
    # Lower priority of non-critical Node.js processes
    pgrep -f "npm run dev" | while read -r pid; do
        if kill -0 "$pid" 2>/dev/null; then
            renice +10 "$pid" 2>/dev/null || true
            log_monitor "INFO" "Reduced priority for process $pid"
        fi
    done
    
    # Pause non-essential background tasks
    pkill -STOP -f "(webpack|babel|typescript)" 2>/dev/null || true
    
    log_monitor "WARN" "Throttling activated - non-critical services paused/deprioritized"
}

restore_normal_operation() {
    if [[ "$throttle_active" != "true" ]]; then
        return 0
    fi
    
    log_monitor "INFO" "Restoring normal operation - resource usage stabilized"
    throttle_active=false
    high_usage_count=0
    
    # Restore normal priority
    pgrep -f "npm run dev" | while read -r pid; do
        if kill -0 "$pid" 2>/dev/null; then
            renice 0 "$pid" 2>/dev/null || true
        fi
    done
    
    # Resume background tasks
    pkill -CONT -f "(webpack|babel|typescript)" 2>/dev/null || true
    
    log_monitor "INFO" "Normal operation restored"
}

# Alert mechanisms
send_critical_alert() {
    local cpu="$1"
    local memory="$2"
    local message="CRITICAL: CPU ${cpu}%, Memory ${memory}MB - System under extreme load"
    
    log_monitor "CRITICAL" "$message"
    
    # Visual terminal alert
    echo -e "\n\033[1;31m⚠️  RESOURCE ALERT ⚠️\033[0m"
    echo -e "\033[1;33mCPU: ${cpu}% | Memory: ${memory}MB\033[0m"
    echo -e "\033[1;32mThrottling in progress...\033[0m\n"
    
    # macOS notification
    osascript -e "display notification \"$message\" with title \"AiCan Resource Monitor\"" 2>/dev/null || true
}

# Main monitoring loop
monitor_resources() {
    log_monitor "INFO" "Starting CPU agent monitor (PID: $$)"
    echo $$ > "$PID_FILE"
    
    while true; do
        local cpu memory load_avg heavy_processes aican_processes
        cpu=$(get_cpu_usage)
        memory=$(get_memory_usage)
        load_avg=$(get_load_average)
        heavy_processes=$(get_heavy_processes)
        aican_processes=$(get_aican_processes)
        
        # Log current state
        log_monitor "DEBUG" "CPU: ${cpu}%, Memory: ${memory}MB, Load: ${load_avg}, Heavy: [$heavy_processes], AiCan: [$aican_processes]"
        
        # Check for critical conditions
        if [[ $cpu -gt $CPU_CRITICAL_THRESHOLD ]] || [[ $memory -gt $MEMORY_CRITICAL_THRESHOLD ]]; then
            ((high_usage_count++))
            send_critical_alert "$cpu" "$memory"
            throttle_non_critical_services
            
        # Check for high conditions
        elif [[ $cpu -gt $CPU_HIGH_THRESHOLD ]] || [[ $memory -gt $MEMORY_HIGH_THRESHOLD ]]; then
            ((high_usage_count++))
            
            if [[ $high_usage_count -gt 3 ]]; then
                log_monitor "WARN" "Sustained high usage detected (count: $high_usage_count)"
                throttle_non_critical_services
            fi
            
        # Normal conditions
        else
            # Check cooldown period before restoring
            local current_time
            current_time=$(date +%s)
            if [[ $((current_time - last_throttle_time)) -gt $COOLDOWN_PERIOD ]]; then
                restore_normal_operation
            fi
        fi
        
        sleep "$CHECK_INTERVAL"
    done
}

# Cleanup function
cleanup() {
    log_monitor "INFO" "Shutting down CPU monitor"
    restore_normal_operation
    rm -f "$PID_FILE"
    exit 0
}

# Signal handlers
trap cleanup SIGTERM SIGINT

# Command line interface
case "${1:-start}" in
    "start")
        if [[ -f "$PID_FILE" ]] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
            echo "CPU monitor already running (PID: $(cat "$PID_FILE"))"
            exit 1
        fi
        
        mkdir -p "$SESSIONS_DIR"
        monitor_resources
        ;;
        
    "stop")
        if [[ -f "$PID_FILE" ]]; then
            local pid
            pid=$(cat "$PID_FILE")
            if kill -0 "$pid" 2>/dev/null; then
                kill "$pid"
                log_monitor "INFO" "Stopped CPU monitor (PID: $pid)"
            else
                log_monitor "INFO" "CPU monitor was not running"
            fi
            rm -f "$PID_FILE"
        else
            echo "No PID file found - CPU monitor not running"
        fi
        ;;
        
    "status")
        if [[ -f "$PID_FILE" ]] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
            local pid cpu memory load_avg
            pid=$(cat "$PID_FILE")
            cpu=$(get_cpu_usage)
            memory=$(get_memory_usage)  
            load_avg=$(get_load_average)
            
            echo "CPU Monitor Status: RUNNING (PID: $pid)"
            echo "Current Metrics: CPU ${cpu}%, Memory ${memory}MB, Load ${load_avg}"
            echo "Throttling: $([[ "$throttle_active" == "true" ]] && echo "ACTIVE" || echo "INACTIVE")"
            echo "Log: $MONITOR_LOG"
        else
            echo "CPU Monitor Status: NOT RUNNING"
        fi
        ;;
        
    "help"|*)
        cat << EOF
CPU Agent Monitor - Enterprise Resource Management

USAGE:
    $0 <command>

COMMANDS:
    start    Start the CPU monitoring agent
    stop     Stop the monitoring agent  
    status   Show current monitor status
    help     Show this help message

FEATURES:
    - Continuous CPU and memory monitoring
    - Automatic throttling of non-critical services
    - macOS notification alerts
    - Notion integration for observability
    - Cooldown periods to prevent oscillation

THRESHOLDS:
    CPU High: ${CPU_HIGH_THRESHOLD}%    Memory High: ${MEMORY_HIGH_THRESHOLD}MB
    CPU Critical: ${CPU_CRITICAL_THRESHOLD}%  Memory Critical: ${MEMORY_CRITICAL_THRESHOLD}MB

LOG FILES:
    Monitor log: $MONITOR_LOG
    PID file: $PID_FILE

EOF
        ;;
esac

exit 0