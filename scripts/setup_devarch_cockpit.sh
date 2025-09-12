#!/usr/bin/env bash
# DevArch 10/80/10 Four-Terminal Cockpit Setup
# Implements research-validated iTerm2 automation with LaunchAgent persistence

set -euo pipefail

USER_HOME="$HOME"
SCRIPT_PATH="$USER_HOME/Library/Application Support/iTerm2/Scripts/DevArchCockpit.scpt"
PLIST_PATH="$USER_HOME/Library/LaunchAgents/com.aican.devarch.cockpit.plist"
PROJECT_ROOT="/Users/nguythe/AiCan_2.0"

echo "🚀 Setting up DevArch 10/80/10 Four-Terminal Cockpit"
echo "================================================="

# Create iTerm2 Scripts directory
mkdir -p "$(dirname "$SCRIPT_PATH")"

# Create AppleScript for four-terminal layout
cat > "$SCRIPT_PATH" <<'OSA'
#!/usr/bin/env osascript
-- DevArch 10/80/10 Four-Terminal Cockpit
-- Research-validated workflow based on Miller's Rule and IDP best practices

tell application "iTerm2"
    activate
    set w to (create window with default profile)
    
    -- T1: Orchestrator (Tu Control Plane) - 10% Human Strategic Oversight
    tell current session of w
        set name to "T1 – Orchestrator (Tu Control)"
        write text "cd /Users/nguythe/AiCan_2.0"
        write text "echo '🎯 T1: ORCHESTRATOR - Tu Control Plane'"
        write text "echo 'Role: Strategic oversight, policy monitoring, SRE dashboards'"
        write text "./bin/aican-s2-enhanced status"
        write text "echo 'Monitoring: /live, /ready, /metrics endpoints'"
    end tell
    
    -- T2: DevAge / Multi-Model Tasking - 80% AI Automation Core
    tell w
        create tab with default profile
        tell current session of second tab
            set name to "T2 – DevAge/Multi-Model (80% AI)"
            write text "cd /Users/nguythe/AiCan_2.0"
            write text "echo '🤖 T2: DEVAGE - Multi-Model AI Orchestration'"
            write text "echo 'Models: Claude 3.5 Sonnet | Gemini 1.5 Pro | GPT-4o | Ollama Local'"
            write text "echo 'Role: Dynamic routing, code generation, agent coordination'"
            write text "ps aux | grep -E '(devage|agent)' | grep -v grep | wc -l | xargs echo 'Active Agents:'"
        end tell
        
        -- T3: Logs & CI / AIOps Oversight - Monitoring & Alerts  
        create tab with default profile
        tell current session of third tab
            set name to "T3 – Logs/CI/AIOps"
            write text "cd /Users/nguythe/AiCan_2.0"
            write text "echo '📊 T3: LOGS & CI - AIOps Monitoring'"
            write text "echo 'Role: Real-time logs, CI feedback, anomaly detection'"
            write text "echo 'SRE Golden Signals: Latency | Traffic | Errors | Saturation'"
            write text "curl -s http://localhost:9004/metrics | head -3 || echo 'S2-Core metrics unavailable'"
            write text "tail -f logs/s2-core.log 2>/dev/null || echo 'Log monitoring ready...'"
        end tell
        
        -- T4: AI Review / Copilot Agent Interface - 10% Human Approval
        create tab with default profile
        tell current session of fourth tab
            set name to "T4 – AI Review/Copilot (10% Human)"
            write text "cd /Users/nguythe/AiCan_2.0"
            write text "echo '🔍 T4: AI REVIEW - Copilot Mission Control'"
            write text "echo 'Role: PR review, GitHub Copilot Agent, human approval gate'"
            write text "echo 'GitHub Copilot: Issue-to-PR automation with MCP integration'"
            write text "echo 'Human Gate: Final approval, merge decisions, quality assurance'"
            write text "gh auth status 2>/dev/null || echo 'GitHub CLI setup required for full integration'"
        end tell
    end tell
end tell
OSA

# Make AppleScript executable
chmod +x "$SCRIPT_PATH"

# Create LaunchAgent plist for auto-startup
cat > "$PLIST_PATH" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.aican.devarch.cockpit</string>
    <key>RunAtLoad</key>
    <true/>
    <key>ProgramArguments</key>
    <array>
        <string>/usr/bin/osascript</string>
        <string>$SCRIPT_PATH</string>
    </array>
    <key>StandardOutPath</key>
    <string>/tmp/devarch.cockpit.out.log</string>
    <key>StandardErrorPath</key>
    <string>/tmp/devarch.cockpit.err.log</string>
    <key>WorkingDirectory</key>
    <string>$PROJECT_ROOT</string>
</dict>
</plist>
PLIST

# Load LaunchAgent
echo "📦 Installing DevArch Cockpit LaunchAgent..."
/bin/launchctl unload "$PLIST_PATH" 2>/dev/null || true
/bin/launchctl load "$PLIST_PATH"

echo "✅ DevArch 10/80/10 Four-Terminal Cockpit installed successfully!"
echo
echo "📋 Terminal Layout:"
echo "  T1: Orchestrator (Tu Control Plane) - Strategic oversight & SRE monitoring"
echo "  T2: DevAge/Multi-Model - 80% AI automation with agent coordination"  
echo "  T3: Logs/CI/AIOps - Real-time monitoring & anomaly detection"
echo "  T4: AI Review/Copilot - 10% human approval & GitHub integration"
echo
echo "🚀 The cockpit will auto-launch on login via LaunchAgent."
echo "📖 Manual launch: osascript '$SCRIPT_PATH'"
echo "🔧 Configuration: $PROJECT_ROOT/DEVARCH_10_80_10_ARCHITECTURE.md"
echo
echo "🎯 DevArch Workflow: 10% Human Strategy | 80% AI Automation | 10% Human Approval"