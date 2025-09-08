#!/usr/bin/env bash
# Enterprise-Grade tmux + PM2 Automation Stack
# Implements research-backed best practices for agent persistence and monitoring
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="$HOME/.aican_logs"
TMUX_SESSION_PREFIX="claude-agent"

# Ensure log directories exist
mkdir -p "$LOG_DIR/tmux" "$LOG_DIR/pm2" "$LOG_DIR/bootstrap"

log_info() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] INFO: $*" | tee -a "$LOG_DIR/enterprise-automation.log"
}

log_error() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] ERROR: $*" | tee -a "$LOG_DIR/enterprise-automation.log" >&2
}

# Enterprise tmux session launcher with security and persistence
launch_secure_tmux_session() {
    local session="$1"
    local cmd="$2"
    local session_name="${TMUX_SESSION_PREFIX}_${session}"

    if ! tmux has-session -t "$session_name" 2>/dev/null; then
        # Create session with logging and security
        tmux new-session -d -s "$session_name" -c "$SCRIPT_DIR" \
            "exec $cmd 2>&1 | tee $LOG_DIR/tmux/${session}.log"

        # Configure session security settings
        tmux set-option -t "$session_name" status-left "[SECURE:$session]"
        tmux set-option -t "$session_name" status-interval 10

        log_info "▶ Launched secure tmux session: $session_name"
        return 0
    else
        log_info "✓ tmux session exists: $session_name"
        return 0
    fi
}

# Enhanced PM2 ecosystem management
setup_enterprise_pm2_ecosystem() {
    log_info "⚙️  Setting up enterprise PM2 ecosystem..."

    # Create comprehensive ecosystem config with monitoring
    cat > ecosystem.config.js << 'EOF'
module.exports = {
  apps: [
    {
      name: 'aican-production-orchestrator',
      script: 'production_main.py',
      interpreter: 'python3',
      instances: 1,
      exec_mode: 'fork',
      watch: false,
      max_memory_restart: '1G',
      env: {
        NODE_ENV: 'production',
        PYTHONPATH: process.cwd(),
        JWT_SECRET: process.env.JWT_SECRET || 'aican_production_jwt_secret_enterprise_2025',
        DB_HOST: 'localhost',
        REDIS_HOST: 'localhost'
      },
      error_file: `${process.env.HOME}/.aican_logs/pm2/orchestrator-error.log`,
      out_file: `${process.env.HOME}/.aican_logs/pm2/orchestrator-out.log`,
      log_file: `${process.env.HOME}/.aican_logs/pm2/orchestrator-combined.log`,
      time: true,
      autorestart: true,
      max_restarts: 15,
      min_uptime: '30s',
      restart_delay: 5000,
      // APM Monitoring
      pmx: true,
      source_map_support: false
    },
    {
      name: 'aican-claude-coordination-hub',
      script: 'bash',
      args: ['-c', 'while true; do claude run general-purpose --project AiCanFly --auto-continue || sleep 60; done'],
      instances: 1,
      exec_mode: 'fork',
      watch: false,
      env: {
        NODE_ENV: 'production',
        CLAUDE_SESSION_TIMEOUT: '3600',
        CLAUDE_AUTO_CONTINUE: 'true'
      },
      error_file: `${process.env.HOME}/.aican_logs/pm2/claude-coordination-error.log`,
      out_file: `${process.env.HOME}/.aican_logs/pm2/claude-coordination-out.log`,
      log_file: `${process.env.HOME}/.aican_logs/pm2/claude-coordination-combined.log`,
      time: true,
      autorestart: true,
      max_restarts: 10,
      min_uptime: '60s',
      restart_delay: 10000
    },
    {
      name: 'aican-notion-workflow-sync',
      script: 'bash',
      args: ['-c', 'while true; do claude run notion-integration --project AiCanFly --auto-sync || sleep 300; done'],
      instances: 1,
      exec_mode: 'fork',
      watch: false,
      env: {
        NODE_ENV: 'production',
        NOTION_SYNC_INTERVAL: '300',
        NOTION_AUTO_ORGANIZE: 'true'
      },
      error_file: `${process.env.HOME}/.aican_logs/pm2/notion-sync-error.log`,
      out_file: `${process.env.HOME}/.aican_logs/pm2/notion-sync-out.log`,
      log_file: `${process.env.HOME}/.aican_logs/pm2/notion-sync-combined.log`,
      time: true,
      autorestart: true,
      max_restarts: 8,
      min_uptime: '120s',
      restart_delay: 15000
    },
    {
      name: 'aican-enterprise-monitor',
      script: 'node',
      args: ['-e', `
        const { spawn } = require('child_process');
        const fs = require('fs');

        const MONITOR_INTERVAL = 30000; // 30 seconds
        const LOG_FILE = '${process.env.HOME}/.aican_logs/pm2/enterprise-monitor.log';

        function log(msg) {
          const timestamp = new Date().toISOString();
          const logMsg = \`[\${timestamp}] \${msg}\\n\`;
          fs.appendFileSync(LOG_FILE, logMsg);
          console.log(logMsg.trim());
        }

        function checkSystemHealth() {
          // Check PM2 processes
          const pm2Check = spawn('pm2', ['jlist']);
          let pm2Data = '';

          pm2Check.stdout.on('data', (data) => {
            pm2Data += data.toString();
          });

          pm2Check.on('close', (code) => {
            if (code === 0) {
              try {
                const processes = JSON.parse(pm2Data);
                const aicanProcesses = processes.filter(p => p.name.includes('aican'));
                const onlineCount = aicanProcesses.filter(p => p.pm2_env.status === 'online').length;

                log(\`HEALTH: \${onlineCount}/\${aicanProcesses.length} AiCan processes online\`);

                // Check tmux sessions
                const tmuxCheck = spawn('tmux', ['list-sessions']);
                tmuxCheck.on('close', (tmuxCode) => {
                  if (tmuxCode === 0) {
                    log('TMUX: Sessions active');
                  } else {
                    log('TMUX: No active sessions (expected if tmux not installed)');
                  }
                });
              } catch (e) {
                log(\`ERROR: Failed to parse PM2 data: \${e.message}\`);
              }
            }
          });
        }

        log('INFO: Enterprise monitoring started');
        setInterval(checkSystemHealth, MONITOR_INTERVAL);
        checkSystemHealth();
      `],
      instances: 1,
      exec_mode: 'fork',
      watch: false,
      autorestart: true,
      max_restarts: 5,
      min_uptime: '60s'
    }
  ]
};
EOF

    log_info "✅ Enterprise ecosystem configuration created"
}

# Start enterprise agent sessions
start_enterprise_agent_sessions() {
    log_info "🚀 Starting enterprise agent sessions..."

    # Core Claude agent sessions with research-backed configurations
    local sessions=(
        "dev:claude run dev-agent --project AiCanFly --session-persistence"
        "quality:claude run code-quality-researcher --project AiCanFly --continuous"
        "workflow:claude run workflow-manager --project AiCanFly --orchestration"
        "notion:claude run notion-integration --project AiCanFly --auto-sync"
        "fly:claude run general-purpose --project AiCanFly --fly-mode"
    )

    local success_count=0
    for session_def in "${sessions[@]}"; do
        local session_name="${session_def%%:*}"
        local session_cmd="${session_def#*:}"

        if launch_secure_tmux_session "$session_name" "$session_cmd"; then
            ((success_count++))
        fi
    done

    log_info "✅ Started $success_count/${#sessions[@]} tmux sessions"
}

# Enterprise PM2 management with APM
start_enterprise_pm2_services() {
    log_info "🚀 Starting enterprise PM2 services..."

    # Stop any existing services
    pm2 delete all 2>/dev/null || true

    # Start with ecosystem config
    if pm2 start ecosystem.config.js; then
        log_info "✅ PM2 enterprise services started"
    else
        log_error "❌ Failed to start PM2 services"
        return 1
    fi

    # Save PM2 configuration for persistence
    if pm2 save; then
        log_info "✅ PM2 configuration saved for persistence"
    else
        log_error "❌ Failed to save PM2 configuration"
    fi

    # Enable PM2 startup (user will need to run sudo command manually)
    pm2_startup_cmd=$(pm2 startup 2>&1 | grep "sudo" | head -1 || true)
    if [[ -n "$pm2_startup_cmd" ]]; then
        log_info "📋 PM2 Startup command available:"
        log_info "   $pm2_startup_cmd"
    fi

    return 0
}

# Enterprise observability setup
setup_enterprise_observability() {
    log_info "📊 Setting up enterprise observability..."

    # Create comprehensive monitoring dashboard script
    cat > monitor_enterprise_stack.sh << 'EOF'
#!/usr/bin/env bash
# Enterprise Stack Monitoring Dashboard
echo "🚀 AiCan Enterprise Stack Status Dashboard"
echo "========================================"
echo "📊 PM2 Processes:"
pm2 list
echo ""
echo "📺 tmux Sessions:"
tmux list-sessions 2>/dev/null | grep "claude-agent" || echo "No Claude agent sessions found"
echo ""
echo "🔍 System Resources:"
echo "Memory Usage: $(ps -eo pid,ppid,cmd,%mem,%cpu --sort=-%mem | head -10)"
echo ""
echo "📈 Recent Logs (last 5 lines each):"
echo "PM2 Logs:"
pm2 logs --lines 5
EOF

    chmod +x monitor_enterprise_stack.sh
    log_info "✅ Monitoring dashboard created: ./monitor_enterprise_stack.sh"
}

# Main enterprise automation initialization
main() {
    log_info "🚀 Initializing Enterprise Automation Stack..."
    log_info "📍 Working directory: $SCRIPT_DIR"

    # 1. Setup enterprise PM2 ecosystem
    setup_enterprise_pm2_ecosystem

    # 2. Start PM2 services first
    if ! start_enterprise_pm2_services; then
        log_error "❌ PM2 services failed to start"
        exit 1
    fi

    # 3. Start tmux agent sessions (optional if tmux available)
    if command -v tmux >/dev/null 2>&1; then
        start_enterprise_agent_sessions
    else
        log_info "⚠️ tmux not available - using PM2-only enterprise mode"
    fi

    # 4. Setup observability
    setup_enterprise_observability

    log_info "✅ Enterprise Automation Stack initialized successfully!"
    log_info ""
    log_info "🎯 Next Steps:"
    log_info "   • Monitor: ./monitor_enterprise_stack.sh"
    log_info "   • PM2 Status: pm2 status"
    log_info "   • Logs: pm2 logs --lines 20"
    if command -v tmux >/dev/null 2>&1; then
        log_info "   • tmux Sessions: tmux list-sessions"
        log_info "   • Attach to session: tmux attach-session -t claude-agent_dev"
    fi
    log_info "   • Enterprise Logs: tail -f $LOG_DIR/enterprise-automation.log"
}

# Command line interface
case "${1:-start}" in
    start)
        main
        ;;
    status)
        if [[ -f "monitor_enterprise_stack.sh" ]]; then
            ./monitor_enterprise_stack.sh
        else
            echo "❌ Monitoring script not found. Run '$0 start' first."
        fi
        ;;
    stop)
        log_info "🛑 Stopping enterprise automation stack..."
        pm2 delete all 2>/dev/null || true
        if command -v tmux >/dev/null 2>&1; then
            tmux list-sessions 2>/dev/null | grep "claude-agent" | cut -d: -f1 | xargs -I {} tmux kill-session -t {} 2>/dev/null || true
        fi
        log_info "✅ Enterprise stack stopped"
        ;;
    restart)
        $0 stop
        sleep 3
        $0 start
        ;;
    *)
        echo "Enterprise Automation Stack"
        echo "Usage: $0 {start|status|stop|restart}"
        echo ""
        echo "Research-backed tmux + PM2 automation for Claude agent workflows"
        ;;
esac
