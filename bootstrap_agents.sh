#!/usr/bin/env bash
set -euo pipefail

# AiCan Bootstrap Agent System
# Combines PM2 + TMUX for enterprise-grade agent management

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="$HOME/.aican_logs/bootstrap"
ECOSYSTEM_CONFIG="$SCRIPT_DIR/ecosystem.config.js"

# Ensure log directory
mkdir -p "$LOG_DIR"

log_info() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] INFO: $*" | tee -a "$LOG_DIR/bootstrap.log"
}

log_error() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] ERROR: $*" | tee -a "$LOG_DIR/bootstrap.log" >&2
}

check_dependencies() {
    log_info "🔍 Checking dependencies..."

    local missing_deps=()

    # Check Node.js and PM2
    if ! command -v node >/dev/null 2>&1; then
        missing_deps+=("node")
    fi

    if ! command -v pm2 >/dev/null 2>&1; then
        if command -v npm >/dev/null 2>&1; then
            log_info "📦 Installing PM2 globally..."
            npm install -g pm2
        else
            missing_deps+=("pm2")
        fi
    fi

    # Check tmux (optional - will use PM2-only mode if not available)
    if ! command -v tmux >/dev/null 2>&1; then
        log_info "⚠️ tmux not available - using PM2-only mode"
    fi

    # Check Claude Code CLI
    if ! command -v claude >/dev/null 2>&1; then
        log_info "📦 Installing Claude Code CLI..."
        if command -v npm >/dev/null 2>&1; then
            npm install -g @anthropic-ai/claude-code
        else
            missing_deps+=("claude")
        fi
    fi

    if [ ${#missing_deps[@]} -gt 0 ]; then
        log_error "❌ Missing dependencies: ${missing_deps[*]}"
        log_error "Please install the missing dependencies manually"
        return 1
    fi

    log_info "✅ All dependencies are available"
    return 0
}

setup_pm2_ecosystem() {
    log_info "⚙️  Setting up PM2 ecosystem..."

    # Create enhanced PM2 ecosystem config
    cat > "$ECOSYSTEM_CONFIG" << 'EOF'
module.exports = {
  apps: [
    {
      name: 'aican-production-core',
      script: 'simple_production.py',
      interpreter: 'python3',
      cwd: process.cwd(),
      instances: 1,
      exec_mode: 'fork',
      watch: false,
      max_memory_restart: '500M',
      env: {
        NODE_ENV: 'production',
        PYTHONPATH: process.cwd()
      },
      error_file: `${process.env.HOME}/.aican_logs/pm2/production-error.log`,
      out_file: `${process.env.HOME}/.aican_logs/pm2/production-out.log`,
      log_file: `${process.env.HOME}/.aican_logs/pm2/production-combined.log`,
      time: true,
      autorestart: true,
      max_restarts: 10,
      min_uptime: '10s',
      restart_delay: 4000
    },
    {
      name: 'aican-agent-coordinator',
      script: 'bash',
      args: ['-c', 'while true; do ./start_tmux_agents.sh monitor || sleep 60; done'],
      cwd: process.cwd(),
      instances: 1,
      exec_mode: 'fork',
      watch: false,
      env: {
        NODE_ENV: 'production'
      },
      error_file: `${process.env.HOME}/.aican_logs/pm2/coordinator-error.log`,
      out_file: `${process.env.HOME}/.aican_logs/pm2/coordinator-out.log`,
      log_file: `${process.env.HOME}/.aican_logs/pm2/coordinator-combined.log`,
      time: true,
      autorestart: true,
      max_restarts: 5,
      min_uptime: '30s',
      restart_delay: 10000
    },
    {
      name: 'aican-health-monitor',
      script: 'node',
      args: ['-e', `
        const { exec } = require('child_process');
        const fs = require('fs');

        const HEALTH_INTERVAL = 60000; // 1 minute
        const LOG_FILE = '${process.env.HOME}/.aican_logs/pm2/health-monitor.log';

        function log(msg) {
          const timestamp = new Date().toISOString();
          const logMsg = \`[\${timestamp}] \${msg}\\n\`;
          fs.appendFileSync(LOG_FILE, logMsg);
          console.log(logMsg.trim());
        }

        function checkHealth() {
          exec('pm2 jlist', (error, stdout) => {
            if (error) {
              log(\`ERROR: PM2 health check failed: \${error.message}\`);
              return;
            }

            try {
              const processes = JSON.parse(stdout);
              const online = processes.filter(p => p.pm2_env.status === 'online').length;
              const total = processes.length;

              log(\`INFO: PM2 Health: \${online}/\${total} processes online\`);

              if (online < total) {
                log(\`WARNING: Some processes are not online, checking TMUX sessions...\`);
                exec('tmux list-sessions | grep aican', (tmuxError, tmuxOut) => {
                  if (!tmuxError) {
                    const sessions = tmuxOut.trim().split('\\n').length;
                    log(\`INFO: TMUX: \${sessions} AiCan sessions active\`);
                  }
                });
              }
            } catch (parseError) {
              log(\`ERROR: Failed to parse PM2 output: \${parseError.message}\`);
            }
          });
        }

        log('INFO: Starting AiCan health monitor...');
        setInterval(checkHealth, HEALTH_INTERVAL);
        checkHealth(); // Initial check
      `],
      instances: 1,
      exec_mode: 'fork',
      watch: false,
      autorestart: true,
      max_restarts: 3,
      min_uptime: '30s'
    }
  ]
};
EOF

    log_info "✅ PM2 ecosystem configuration created"
}

start_pm2_services() {
    log_info "🚀 Starting PM2 services..."

    # Ensure PM2 log directory exists
    mkdir -p "$HOME/.aican_logs/pm2"

    # Start ecosystem
    if pm2 start "$ECOSYSTEM_CONFIG"; then
        log_info "✅ PM2 services started successfully"
    else
        log_error "❌ Failed to start PM2 services"
        return 1
    fi

    # Save PM2 configuration
    if pm2 save; then
        log_info "✅ PM2 configuration saved"
    else
        log_error "❌ Failed to save PM2 configuration"
    fi

    return 0
}

setup_startup_persistence() {
    log_info "🔄 Setting up startup persistence..."

    # Setup PM2 startup
    log_info "Setting up PM2 startup script..."
    pm2_startup_output=$(pm2 startup 2>&1 || true)

    if echo "$pm2_startup_output" | grep -q "sudo"; then
        log_info "📋 PM2 startup command generated. You may need to run it manually:"
        echo "$pm2_startup_output" | grep "sudo" | head -1
    fi

    # Create launch agent for TMUX sessions (macOS)
    if [[ "$OSTYPE" == "darwin"* ]]; then
        local plist_path="$HOME/Library/LaunchAgents/com.aican.tmux-agents.plist"

        log_info "📝 Creating macOS LaunchAgent for TMUX persistence..."

        cat > "$plist_path" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.aican.tmux-agents</string>
    <key>ProgramArguments</key>
    <array>
        <string>/bin/bash</string>
        <string>$SCRIPT_DIR/start_tmux_agents.sh</string>
        <string>start</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>WorkingDirectory</key>
    <string>$SCRIPT_DIR</string>
    <key>StandardOutPath</key>
    <string>$LOG_DIR/launchd-out.log</string>
    <key>StandardErrorPath</key>
    <string>$LOG_DIR/launchd-error.log</string>
</dict>
</plist>
EOF

        # Load the launch agent
        if /bin/launchctl load "$plist_path" 2>/dev/null; then
            log_info "✅ LaunchAgent loaded successfully"
        else
            log_info "⚠️  LaunchAgent created but may need manual loading"
        fi
    fi

    log_info "✅ Startup persistence configured"
}

start_tmux_sessions() {
    log_info "📺 Starting TMUX sessions..."

    # Make TMUX script executable
    chmod +x "$SCRIPT_DIR/start_tmux_agents.sh"

    # Start TMUX sessions
    if "$SCRIPT_DIR/start_tmux_agents.sh" start; then
        log_info "✅ TMUX sessions started successfully"
    else
        log_error "❌ Failed to start TMUX sessions"
        return 1
    fi

    return 0
}

show_status() {
    log_info "📊 System Status Summary:"

    echo ""
    echo "🔶 PM2 Processes:"
    pm2 list 2>/dev/null | grep -E "(online|stopped|errored)" || echo "No PM2 processes found"

    echo ""
    echo "🔶 TMUX Sessions:"
    tmux list-sessions 2>/dev/null | grep "aican" || echo "No AiCan TMUX sessions found"

    echo ""
    echo "🔶 System Health:"
    if pgrep -f "simple_production.py" >/dev/null; then
        echo "  ✅ Production core: RUNNING"
    else
        echo "  ❌ Production core: STOPPED"
    fi

    if tmux list-sessions 2>/dev/null | grep -q "aican"; then
        echo "  ✅ TMUX agents: ACTIVE"
    else
        echo "  ❌ TMUX agents: INACTIVE"
    fi

    echo ""
    echo "🔶 Recent Logs:"
    echo "  PM2 logs: pm2 logs --lines 20"
    echo "  TMUX logs: $LOG_DIR/bootstrap.log"
    echo "  Production logs: tail -f $HOME/.aican_logs/pm2/production-combined.log"
}

main() {
    log_info "🚀 AiCan Bootstrap Agent System Starting..."

    # Check dependencies
    if ! check_dependencies; then
        exit 1
    fi

    # Setup PM2 ecosystem
    setup_pm2_ecosystem

    # Start PM2 services
    if ! start_pm2_services; then
        log_error "❌ Bootstrap failed at PM2 startup"
        exit 1
    fi

    # Start TMUX sessions
    if ! start_tmux_sessions; then
        log_error "❌ Bootstrap failed at TMUX startup"
        exit 1
    fi

    # Setup persistence
    setup_startup_persistence

    log_info "✅ AiCan Bootstrap completed successfully!"

    # Show status
    show_status

    log_info "🎯 All systems operational. Use './bootstrap_agents.sh status' to check health."
}

# Command line interface
case "${1:-start}" in
    start)
        main
        ;;
    status)
        show_status
        ;;
    stop)
        log_info "🛑 Stopping all AiCan services..."
        pm2 delete all 2>/dev/null || true
        "$SCRIPT_DIR/start_tmux_agents.sh" stop
        log_info "✅ All services stopped"
        ;;
    restart)
        log_info "🔄 Restarting all AiCan services..."
        "$0" stop
        sleep 5
        "$0" start
        ;;
    help|*)
        echo "AiCan Bootstrap Agent System"
        echo "Usage: $0 [command]"
        echo ""
        echo "Commands:"
        echo "  start     - Bootstrap all services (default)"
        echo "  status    - Show system status"
        echo "  stop      - Stop all services"
        echo "  restart   - Restart all services"
        echo "  help      - Show this help"
        ;;
esac
