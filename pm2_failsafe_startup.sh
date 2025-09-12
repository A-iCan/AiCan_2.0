#!/usr/bin/env bash
set -euo pipefail

# =============================================================================
# PM2 Fail-Safe Startup System for AiCan Dev Platform
# =============================================================================
# Purpose: Ensure all critical agents survive reboots and failures
# Aligns with cloud-native resilience patterns (GCP, AWS, Azure)
# =============================================================================

echo "⚙️ PM2 Fail-Safe Startup System"
echo "=" | head -c 40 && echo ""

# GPS Context check
GPS_ID="${GPS_ID:-AICAN_DEV}"
echo "📍 GPS Context: $GPS_ID"

# Prerequisites check
if ! command -v pm2 &> /dev/null; then
    echo "❌ PM2 not found - installing..."
    npm install -g pm2
fi

if ! command -v node &> /dev/null; then
    echo "❌ Node.js not found - please install Node.js"
    exit 1
fi

echo "✅ Prerequisites verified"

# Create necessary directories
mkdir -p /Users/nguythe/aican_logs/dev/monitoring
mkdir -p /Users/nguythe/aican_logs/dev/agents
mkdir -p /Users/nguythe/aican_logs/dev/blackbox

# Stop any existing processes to prevent conflicts
echo "🛑 Stopping existing PM2 processes..."
pm2 delete all 2>/dev/null || echo "   No existing processes found"

# Wait for cleanup
sleep 2

# Start critical platform agents with fail-safes
echo "🚀 Starting AiCan Dev platform agents..."

# 1. Primary monitoring system
echo "   Starting primary monitoring..."
pm2 start /Library/Developer/CommandLineTools/Library/Frameworks/Python3.framework/Versions/3.9/Resources/Python.app/Contents/MacOS/Python \
  --name "aican-monitoring-primary" \
  --args "/Users/nguythe/monitoring_alerting_system.py --config /Users/nguythe/.terminal-automation-monitoring/configs/monitoring.json" \
  --max-memory-restart 500M \
  --restart-delay 5000 \
  --max-restarts 10 \
  --env GPS_ID=AICAN_DEV \
  --env GPS_ROLE=platform \
  --log /Users/nguythe/aican_logs/dev/monitoring/primary.log

# 2. Enterprise monitoring (8888)
echo "   Starting enterprise monitoring (8888)..."
pm2 start python3 \
  --name "aican-monitoring-8888" \
  --args "tools/enterprise_monitoring_alternative.py --server-only" \
  --cwd /Users/nguythe/AiCan_2.0 \
  --max-memory-restart 300M \
  --restart-delay 3000 \
  --max-restarts 15 \
  --env GPS_ID=AICAN_DEV \
  --env MONITORING_PORT=8888 \
  --log /Users/nguythe/aican_logs/dev/monitoring/enterprise-8888.log

# 3. Enterprise monitoring (8889)
echo "   Starting enterprise monitoring (8889)..."
pm2 start python3 \
  --name "aican-monitoring-8889" \
  --args "tools/enterprise_monitoring_alternative.py --port 8889 --server-only" \
  --cwd /Users/nguythe/AiCan_2.0 \
  --max-memory-restart 300M \
  --restart-delay 3000 \
  --max-restarts 15 \
  --env GPS_ID=AICAN_DEV \
  --env MONITORING_PORT=8889 \
  --log /Users/nguythe/aican_logs/dev/monitoring/enterprise-8889.log

# 4. Notion integration agent
echo "   Starting Notion integration..."
pm2 start python3 \
  --name "aican-notion-agent" \
  --args "platform/agents/notion_integration.py" \
  --cwd /Users/nguythe/AiCan_2.0 \
  --max-memory-restart 200M \
  --restart-delay 10000 \
  --max-restarts 5 \
  --env GPS_ID=AICAN_DEV \
  --env NOTION_API_KEY=CHANGEME \
  --log /Users/nguythe/aican_logs/dev/agents/notion.log

# 5. GPS Black Box system
echo "   Starting GPS Black Box..."
pm2 start python3 \
  --name "aican-gps-blackbox" \
  --args "gps_black_box.py" \
  --cwd /Users/nguythe/AiCan_2.0 \
  --max-memory-restart 250M \
  --restart-delay 5000 \
  --max-restarts 10 \
  --env GPS_ID=AICAN_DEV \
  --env GPS_ROLE=platform \
  --log /Users/nguythe/aican_logs/dev/blackbox/gps.log

# 6. Black box ingestion (scheduled)
echo "   Starting lesson ingestion service..."
pm2 start node \
  --name "aican-lesson-ingest" \
  --args "push_lessons_to_notion.js ingest" \
  --cwd /Users/nguythe/AiCan_2.0 \
  --cron "0 */6 * * *" \
  --no-autorestart \
  --max-memory-restart 150M \
  --env GPS_ID=AICAN_DEV \
  --env NOTION_API_KEY=CHANGEME \
  --log /Users/nguythe/aican_logs/dev/blackbox/ingestion.log

# Wait for startup
echo "⏳ Waiting for services to initialize..."
sleep 5

# Verify all processes started
echo ""
echo "📊 PM2 Process Status:"
pm2 list

# Save PM2 configuration for persistence
echo ""
echo "💾 Saving PM2 configuration..."
pm2 save

# Setup system-level startup (macOS)
if [[ "$OSTYPE" == "darwin"* ]]; then
    echo ""
    echo "🔄 Setting up macOS system startup..."

    # Create launchd plist for system startup
    PLIST_PATH="$HOME/Library/LaunchAgents/com.aican.dev.gps.plist"
    cat > "$PLIST_PATH" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.aican.dev.gps</string>
    <key>ProgramArguments</key>
    <array>
        <string>/Users/nguythe/.nvm/versions/node/v24.4.1/bin/pm2</string>
        <string>resurrect</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <false/>
    <key>StandardOutPath</key>
    <string>/Users/nguythe/aican_logs/dev/pm2-startup.log</string>
    <key>StandardErrorPath</key>
    <string>/Users/nguythe/aican_logs/dev/pm2-startup.error.log</string>
    <key>EnvironmentVariables</key>
    <dict>
        <key>GPS_ID</key>
        <string>AICAN_DEV</string>
        <key>GPS_ROLE</key>
        <string>platform</string>
        <key>PATH</key>
        <string>/Users/nguythe/.nvm/versions/node/v24.4.1/bin:/usr/local/bin:/usr/bin:/bin</string>
    </dict>
</dict>
</plist>
EOF

    # Load the plist
    /bin/launchctl unload "$PLIST_PATH" 2>/dev/null || true
    /bin/launchctl load "$PLIST_PATH"

    echo "   ✅ macOS LaunchAgent configured: $PLIST_PATH"
fi

# Health check function
cat > /Users/nguythe/AiCan_2.0/pm2_health_check.sh << 'EOF'
#!/usr/bin/env bash
# PM2 Health Check Script

echo "🏥 PM2 Health Check - $(date)"

# Check if PM2 daemon is running
if ! pgrep -f "PM2" > /dev/null; then
    echo "❌ PM2 daemon not running - restarting..."
    pm2 kill
    pm2 resurrect
fi

# Check each critical process
CRITICAL_PROCESSES=("aican-monitoring-primary" "aican-monitoring-8888" "aican-gps-blackbox")

for process in "${CRITICAL_PROCESSES[@]}"; do
    if pm2 describe "$process" | grep -q "stopped\|errored"; then
        echo "⚠️  $process is down - restarting..."
        pm2 restart "$process"
    else
        echo "✅ $process is healthy"
    fi
done

# Log system resources
echo "📊 System Resources:"
echo "   CPU: $(top -l 1 | grep "CPU usage" | head -1)"
echo "   Memory: $(vm_stat | head -2 | tail -1)"
echo "   Processes: $(pm2 list | grep online | wc -l | tr -d ' ') online"

echo "🏥 Health check complete"
echo ""
EOF

chmod +x /Users/nguythe/AiCan_2.0/pm2_health_check.sh

# Setup periodic health check
pm2 start /Users/nguythe/AiCan_2.0/pm2_health_check.sh \
  --name "aican-health-check" \
  --cron "*/10 * * * *" \
  --no-autorestart \
  --log /Users/nguythe/aican_logs/dev/health-check.log

echo ""
echo "✅ PM2 Fail-Safe Startup Complete"
echo ""
echo "📊 Status Summary:"
echo "   Active processes: $(pm2 list | grep online | wc -l | tr -d ' ')"
echo "   System startup: Configured"
echo "   Health monitoring: Active (every 10 minutes)"
echo "   Logs directory: /Users/nguythe/aican_logs/dev/"
echo ""
echo "🔧 Management Commands:"
echo "   pm2 list                    # View all processes"
echo "   pm2 logs                    # View live logs"
echo "   pm2 restart all             # Restart all processes"
echo "   pm2 stop all                # Stop all processes"
echo "   ./pm2_health_check.sh       # Manual health check"
echo ""
echo "🎯 GPS Platform Agents: RESILIENT & PERSISTENT"
