#!/usr/bin/env bash

# AiCan Dev Platform - Autonomous Agent Startup
# Starts all required autonomous agents with proper monitoring

PLATFORM_ROOT="/Users/nguythe/AiCan_2.0/aican-dev"
AGENT_DIR="$PLATFORM_ROOT/platform/agents"
LOG_DIR="$PLATFORM_ROOT/logs/agents"
PID_DIR="$PLATFORM_ROOT/.pids"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Create directories
mkdir -p "$LOG_DIR" "$PID_DIR"

# Agent configurations (macOS compatible)
AGENTS="code_quality_researcher:8101:5 workflow_manager:8102:10 general_purpose:8104:1 email_triage_assessor:8105:3 notion_integration:8106:4"

echo -e "${BLUE}🚀 AiCan Dev Platform - Starting Autonomous Agents${NC}"
echo "================================================="

# Function to start an agent
start_agent() {
    local agent_name="$1"
    local port_interval="$2"
    local port="${port_interval%:*}"
    local interval="${port_interval#*:}"

    local script_path="$AGENT_DIR/${agent_name}.py"
    local log_file="$LOG_DIR/${agent_name}.log"
    local pid_file="$PID_DIR/${agent_name}.pid"

    echo -e "${YELLOW}Starting $agent_name on port $port (${interval}min intervals)...${NC}"

    if [[ ! -f "$script_path" ]]; then
        echo -e "${RED}❌ Agent script not found: $script_path${NC}"
        return 1
    fi

    # Kill existing process if running
    if [[ -f "$pid_file" ]]; then
        local old_pid=$(cat "$pid_file")
        if kill -0 "$old_pid" 2>/dev/null; then
            echo "  Stopping existing process (PID: $old_pid)"
            kill "$old_pid"
            sleep 2
        fi
        rm -f "$pid_file"
    fi

    # Start agent
    cd "$AGENT_DIR"
    python3 "$script_path" > "$log_file" 2>&1 &
    local pid=$!

    # Save PID
    echo "$pid" > "$pid_file"

    # Verify startup
    sleep 3
    if kill -0 "$pid" 2>/dev/null; then
        echo -e "${GREEN}✅ $agent_name started successfully (PID: $pid)${NC}"

        # Test health endpoint
        if curl -s "http://localhost:$port/health" >/dev/null 2>&1; then
            echo -e "${GREEN}  Health check: PASS${NC}"
        else
            echo -e "${YELLOW}  Health check: Pending (agent starting up)${NC}"
        fi
    else
        echo -e "${RED}❌ Failed to start $agent_name${NC}"
        rm -f "$pid_file"
        return 1
    fi
}

# Start all agents
for agent_config in $AGENTS; do
    IFS=':' read -r agent_name port interval <<< "$agent_config"
    start_agent "$agent_name" "$port:$interval"
    sleep 1
done

# Summary report
echo
echo -e "${BLUE}📊 Startup Summary${NC}"
echo "=================="

active_count=0
total_agents=5
for agent_config in $AGENTS; do
    IFS=':' read -r agent_name port interval <<< "$agent_config"
    pid_file="$PID_DIR/${agent_name}.pid"
    if [[ -f "$pid_file" ]]; then
        pid=$(cat "$pid_file")
        if kill -0 "$pid" 2>/dev/null; then
            echo -e "${GREEN}✅ $agent_name (PID: $pid)${NC}"
            ((active_count++))
        else
            echo -e "${RED}❌ $agent_name (failed to start)${NC}"
            rm -f "$pid_file"
        fi
    else
        echo -e "${RED}❌ $agent_name (no PID file)${NC}"
    fi
done

echo
echo -e "${BLUE}📈 Agent Status: $active_count/$total_agents active${NC}"

if [[ $active_count -eq $total_agents ]]; then
    echo -e "${GREEN}🎯 All autonomous agents started successfully!${NC}"
    echo
    echo "Next steps:"
    echo "  • Monitor agents: ./platform/scripts/tmux-platform-cockpit.sh"
    echo "  • Check status: ./platform/scripts/check_autonomous_agents.sh"
    echo "  • View logs: tail -f logs/agents/*.log"
else
    echo -e "${YELLOW}⚠️  Some agents failed to start. Check logs for details.${NC}"
    echo "  • View logs: tail -f logs/agents/*.log"
    echo "  • Retry: $0"
fi

# Create status file
cat > "$PLATFORM_ROOT/.agent_status" <<EOF
{
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "active_agents": $active_count,
  "total_agents": $total_agents,
  "status": "$([[ $active_count -eq $total_agents ]] && echo "healthy" || echo "degraded")",
  "agents": {
$(for agent_config in $AGENTS; do
    IFS=':' read -r agent_name port interval <<< "$agent_config"
    pid_file="$PID_DIR/${agent_name}.pid"
    status="offline"
    pid="null"
    if [[ -f "$pid_file" ]]; then
        agent_pid=$(cat "$pid_file")
        if kill -0 "$agent_pid" 2>/dev/null; then
            status="online"
            pid="$agent_pid"
        fi
    fi
    echo "    \"$agent_name\": {\"status\": \"$status\", \"pid\": $pid},"
done | sed '$s/,$//')
  }
}
EOF

echo
echo -e "${BLUE}🔍 Platform status saved to: $PLATFORM_ROOT/.agent_status${NC}"
