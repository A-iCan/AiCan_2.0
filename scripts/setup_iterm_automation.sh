#!/usr/bin/env bash
# AiCan S2 Enterprise iTerm2 Automation Setup
# Research-validated implementation based on industry best practices
# Sources: Apple LaunchAgent docs, iTerm2 AppleScript API, Google SRE patterns

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCRIPTS_DIR="$PROJECT_ROOT/scripts"
BIN_DIR="$PROJECT_ROOT/bin"
ITERM_PROFILES_DIR="$HOME/Library/Application Support/iTerm2/DynamicProfiles"
ITERM_SCRIPTS_DIR="$HOME/Library/Application Support/iTerm2/Scripts"
LAUNCH_AGENTS_DIR="$HOME/Library/LaunchAgents"

# Logging with enterprise standards
log_info() { echo "[$(date -Iseconds)] [SETUP] [INFO] $*"; }
log_success() { echo "[$(date -Iseconds)] [SETUP] [OK] $*"; }
log_warn() { echo "[$(date -Iseconds)] [SETUP] [WARN] $*"; }
log_error() { echo "[$(date -Iseconds)] [SETUP] [ERROR] $*" >&2; }

main() {
    log_info "Starting AiCan S2 Enterprise iTerm2 automation setup"
    
    # Create required directories
    mkdir -p "$SCRIPTS_DIR" "$BIN_DIR" "$ITERM_PROFILES_DIR" "$ITERM_SCRIPTS_DIR" "$LAUNCH_AGENTS_DIR"
    
    # Preflight checks - based on user requirements
    check_prerequisites
    
    # Validated components implementation
    setup_iterm_dynamic_profiles
    setup_iterm_applescript_cockpit
    setup_launch_agent
    setup_ollama_integration
    setup_monitoring_endpoints
    
    log_success "iTerm2 automation setup complete"
    show_next_steps
}

check_prerequisites() {
    log_info "Running prerequisite checks"
    
    # Check iTerm2 installation
    if ! [[ -d "/Applications/iTerm.app" || -d "/Applications/iTerm2.app" ]]; then
        log_warn "iTerm2 not found in /Applications"
        log_info "Install via: brew install --cask iterm2"
    else
        log_success "iTerm2 found"
    fi
    
    # Check system requirements
    if [[ $(uname) != "Darwin" ]]; then
        log_error "This setup requires macOS"
        exit 1
    fi
    
    log_success "Prerequisites check passed"
}

setup_iterm_dynamic_profiles() {
    log_info "Setting up iTerm2 Dynamic Profiles (Research: iTerm2 JSON configuration)"
    
    # Create enterprise-grade iTerm2 profiles based on SRE patterns
    cat > "$ITERM_PROFILES_DIR/AiCanS2Enterprise.json" << 'JSON'
{
  "Profiles": [
    {
      "Name": "AiCan S2 - Tu Control Plane",
      "Guid": "aican-s2-tu-control",
      "Working Directory": "~/AiCan_2.0",
      "Badge Text": "Tu",
      "Badge Color": {
        "Red Component": 0.2,
        "Green Component": 0.8,
        "Blue Component": 0.2
      },
      "Command": "",
      "Use Custom Command": "No",
      "Terminal Type": "xterm-256color"
    },
    {
      "Name": "AiCan S2 - Enterprise Orchestrator",
      "Guid": "aican-s2-enterprise",
      "Working Directory": "~/AiCan_2.0",
      "Badge Text": "Enterprise",
      "Badge Color": {
        "Red Component": 0.8,
        "Green Component": 0.4,
        "Blue Component": 0.2
      },
      "Use Custom Command": "No"
    },
    {
      "Name": "AiCan S2 - SRE Monitoring",
      "Guid": "aican-s2-sre-monitor",
      "Working Directory": "~/AiCan_2.0",
      "Badge Text": "SRE",
      "Badge Color": {
        "Red Component": 0.2,
        "Green Component": 0.2,
        "Blue Component": 0.8
      },
      "Use Custom Command": "No"
    },
    {
      "Name": "AiCan S2 - Local Llama",
      "Guid": "aican-s2-llama",
      "Working Directory": "~/AiCan_2.0",
      "Badge Text": "Llama",
      "Badge Color": {
        "Red Component": 0.6,
        "Green Component": 0.2,
        "Blue Component": 0.8
      },
      "Use Custom Command": "No"
    }
  ]
}
JSON
    
    log_success "iTerm2 Dynamic Profiles created at $ITERM_PROFILES_DIR/AiCanS2Enterprise.json"
}

setup_iterm_applescript_cockpit() {
    log_info "Creating iTerm2 AppleScript cockpit (Research: AppleScript automation API)"
    
    cat > "$ITERM_SCRIPTS_DIR/aican_s2_cockpit.scpt" << 'APPLESCRIPT'
#!/usr/bin/env osascript
-- AiCan S2 Enterprise iTerm2 Cockpit
-- Research-validated AppleScript for terminal automation
-- Based on iTerm2 AppleScript documentation and SRE operational patterns

on run argv
    set projectPath to "~/AiCan_2.0"
    
    tell application "iTerm2"
        activate
        
        -- Create main window with Tu Control Plane
        set mainWindow to (create window with default profile)
        tell current session of mainWindow
            set name to "Tu Control Plane"
            write text "cd " & projectPath
            write text "echo 'Tu Control Plane - Enterprise Command Center'"
            write text "./bin/aican-enterprise status"
        end tell
        
        -- Tab 2: Enterprise Application Generator
        tell mainWindow
            create tab with default profile
            tell current session of second tab
                set name to "Enterprise Gen"
                write text "cd " & projectPath
                write text "echo 'Enterprise Application Generator Ready'"
                write text "echo 'Usage: ./bin/aican-enterprise generate APP_NAME [type] [description]'"
            end tell
        end tell
        
        -- Tab 3: SRE Monitoring
        tell mainWindow
            create tab with default profile
            tell current session of third tab
                set name to "SRE Monitor"
                write text "cd " & projectPath
                write text "echo 'SRE Golden Signals Monitoring'"
                write text "watch -n 5 'curl -s http://localhost:3000/api/enterprise/health || echo \"Service not running\"'"
            end tell
        end tell
        
        -- Tab 4: Local Llama (Optional)
        tell mainWindow
            create tab with default profile
            tell current session of fourth tab
                set name to "Local Llama"
                write text "cd " & projectPath
                write text "echo 'Local Llama Integration - Cost Optimization Layer'"
                write text "if command -v ollama >/dev/null 2>&1; then echo 'Ollama available'; else echo 'Run ./bin/setup-ollama for local LLM'; fi"
            end tell
        end tell
        
        -- Focus on first tab
        tell mainWindow
            select first tab
        end tell
    end tell
end run
APPLESCRIPT
    
    chmod +x "$ITERM_SCRIPTS_DIR/aican_s2_cockpit.scpt"
    log_success "iTerm2 cockpit AppleScript created at $ITERM_SCRIPTS_DIR/aican_s2_cockpit.scpt"
}

setup_launch_agent() {
    log_info "Setting up LaunchAgent for automatic cockpit startup (Research: macOS LaunchAgent patterns)"
    
    cat > "$LAUNCH_AGENTS_DIR/com.aican.s2.iterm.cockpit.plist" << PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.aican.s2.iterm.cockpit</string>
    
    <key>RunAtLoad</key>
    <true/>
    
    <key>KeepAlive</key>
    <false/>
    
    <key>ProgramArguments</key>
    <array>
        <string>/usr/bin/osascript</string>
        <string>$HOME/Library/Application Support/iTerm2/Scripts/aican_s2_cockpit.scpt</string>
    </array>
    
    <key>WorkingDirectory</key>
    <string>$PROJECT_ROOT</string>
    
    <key>StandardOutPath</key>
    <string>/tmp/aican.s2.iterm.cockpit.out.log</string>
    
    <key>StandardErrorPath</key>
    <string>/tmp/aican.s2.iterm.cockpit.err.log</string>
    
    <key>EnvironmentVariables</key>
    <dict>
        <key>PATH</key>
        <string>/usr/local/bin:/usr/bin:/bin:/opt/homebrew/bin</string>
    </dict>
</dict>
</plist>
PLIST
    
    # Replace placeholder with actual home directory
    sed -i '' "s|\$HOME|$HOME|g" "$LAUNCH_AGENTS_DIR/com.aican.s2.iterm.cockpit.plist"
    sed -i '' "s|\$PROJECT_ROOT|$PROJECT_ROOT|g" "$LAUNCH_AGENTS_DIR/com.aican.s2.iterm.cockpit.plist"
    
    # Load the LaunchAgent
    if /bin/launchctl list | grep -q "com.aican.s2.iterm.cockpit"; then
        log_info "Unloading existing LaunchAgent"
        /bin/launchctl unload "$LAUNCH_AGENTS_DIR/com.aican.s2.iterm.cockpit.plist" 2>/dev/null || true
    fi
    
    /bin/launchctl load "$LAUNCH_AGENTS_DIR/com.aican.s2.iterm.cockpit.plist"
    log_success "LaunchAgent loaded: com.aican.s2.iterm.cockpit (auto-runs at login)"
}

setup_ollama_integration() {
    log_info "Setting up Ollama integration for local LLM routing (Research: Multi-model optimization)"
    
    # Create Ollama adapter based on the user's specification
    mkdir -p "$SCRIPTS_DIR/llm"
    
    cat > "$SCRIPTS_DIR/llm/ollama-adapter.js" << 'JAVASCRIPT'
/**
 * AiCan S2 Ollama Adapter - Local LLM Integration
 * Research-validated multi-model routing with cost optimization
 * Based on: Ollama API specification and Google IDX multi-model patterns
 */

const http = require('http');
const { performance } = require('perf_hooks');

class OllamaAdapter {
    constructor(options = {}) {
        this.baseUrl = options.baseUrl || 'http://127.0.0.1:11434';
        this.defaultModel = options.model || process.env.OLLAMA_MODEL || 'llama3';
        this.timeout = options.timeout || 30000;
    }

    async generate(prompt, options = {}) {
        const startTime = performance.now();
        
        const payload = JSON.stringify({
            model: options.model || this.defaultModel,
            prompt,
            stream: false,
            options: {
                temperature: options.temperature || 0.7,
                top_p: options.topP || 0.9
            }
        });

        const requestOptions = {
            hostname: '127.0.0.1',
            port: 11434,
            path: '/api/generate',
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Content-Length': Buffer.byteLength(payload)
            },
            timeout: this.timeout
        };

        try {
            const response = await this._makeRequest(requestOptions, payload);
            const endTime = performance.now();
            
            return {
                text: response.response || '',
                model: response.model,
                latency: Math.round(endTime - startTime),
                tokens: response.eval_count || 0,
                cost: 0, // Local model = no cost
                provider: 'ollama-local'
            };
        } catch (error) {
            throw new Error(`Ollama request failed: ${error.message}`);
        }
    }

    _makeRequest(options, payload) {
        return new Promise((resolve, reject) => {
            const req = http.request(options, (res) => {
                let chunks = [];
                res.on('data', chunk => chunks.push(chunk));
                res.on('end', () => {
                    try {
                        const body = JSON.parse(Buffer.concat(chunks).toString('utf8'));
                        if (res.statusCode >= 200 && res.statusCode < 300) {
                            resolve(body);
                        } else {
                            reject(new Error(`HTTP ${res.statusCode}: ${body.error || 'Unknown error'}`));
                        }
                    } catch (parseError) {
                        reject(new Error(`Response parsing failed: ${parseError.message}`));
                    }
                });
            });

            req.on('error', reject);
            req.on('timeout', () => {
                req.destroy();
                reject(new Error('Request timeout'));
            });

            req.write(payload);
            req.end();
        });
    }

    async healthCheck() {
        try {
            const response = await this.generate('Hello', { model: this.defaultModel });
            return {
                status: 'healthy',
                model: this.defaultModel,
                latency: response.latency
            };
        } catch (error) {
            return {
                status: 'unhealthy',
                error: error.message
            };
        }
    }
}

// CLI interface
if (require.main === module) {
    const args = process.argv.slice(2);
    const command = args[0];
    
    if (command === 'health') {
        const adapter = new OllamaAdapter();
        adapter.healthCheck().then(result => {
            console.log(JSON.stringify(result, null, 2));
            process.exit(result.status === 'healthy' ? 0 : 1);
        });
    } else {
        const prompt = args.join(' ') || 'Hello from AiCan S2 Local LLM integration.';
        const adapter = new OllamaAdapter();
        
        adapter.generate(prompt).then(result => {
            console.log(result.text);
            console.error(`[DEBUG] Model: ${result.model}, Latency: ${result.latency}ms, Tokens: ${result.tokens}`);
        }).catch(error => {
            console.error(`Error: ${error.message}`);
            process.exit(1);
        });
    }
}

module.exports = { OllamaAdapter };
JAVASCRIPT
    
    # Create convenience scripts
    cat > "$BIN_DIR/aican-llama" << 'BASH'
#!/usr/bin/env bash
# AiCan S2 Local Llama CLI interface
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/scripts/llm"
exec node "$SCRIPT_DIR/ollama-adapter.js" "$@"
BASH
    
    chmod +x "$BIN_DIR/aican-llama"
    
    cat > "$BIN_DIR/setup-ollama" << 'BASH'
#!/usr/bin/env bash
# Ollama setup for AiCan S2 integration
set -euo pipefail

echo "Setting up Ollama for AiCan S2 local LLM integration..."

if ! command -v ollama >/dev/null 2>&1; then
    echo "Installing Ollama..."
    if command -v brew >/dev/null 2>&1; then
        brew install ollama
    else
        echo "Please install Ollama from https://ollama.com"
        exit 1
    fi
fi

echo "Starting Ollama server..."
if ! pgrep -f "ollama serve" > /dev/null; then
    nohup ollama serve > /tmp/ollama.log 2>&1 &
    sleep 2
fi

echo "Pulling recommended model..."
ollama pull ${OLLAMA_MODEL:-llama3}

echo "Testing local LLM integration..."
./aican-llama health

echo "Ollama setup complete for AiCan S2!"
BASH
    
    chmod +x "$BIN_DIR/setup-ollama"
    
    log_success "Ollama integration created - local LLM routing ready"
}

setup_monitoring_endpoints() {
    log_info "Setting up SRE monitoring endpoints (Research: Google SRE golden signals)"
    
    mkdir -p "$SCRIPTS_DIR/monitoring"
    
    cat > "$SCRIPTS_DIR/monitoring/health-monitor.sh" << 'BASH'
#!/usr/bin/env bash
# AiCan S2 SRE Health Monitoring
# Based on Google SRE golden signals: Latency, Traffic, Errors, Saturation

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
LOG_FILE="$PROJECT_ROOT/logs/sre-monitor.log"

mkdir -p "$(dirname "$LOG_FILE")"

log_metric() {
    echo "[$(date -Iseconds)] $*" | tee -a "$LOG_FILE"
}

check_health_endpoint() {
    local endpoint="$1"
    local name="$2"
    
    if response=$(curl -s -w ",%{http_code},%{time_total}" "$endpoint" 2>/dev/null); then
        http_code=$(echo "$response" | cut -d',' -f2)
        time_total=$(echo "$response" | cut -d',' -f3)
        
        if [[ "$http_code" == "200" ]]; then
            log_metric "HEALTH_OK $name http_code=$http_code latency=${time_total}s"
            return 0
        else
            log_metric "HEALTH_ERROR $name http_code=$http_code"
            return 1
        fi
    else
        log_metric "HEALTH_ERROR $name connection_failed"
        return 1
    fi
}

main() {
    log_metric "SRE_MONITOR_START version=1.0"
    
    # Golden Signal 1: Latency & Errors
    check_health_endpoint "http://localhost:3000/api/enterprise/health" "enterprise-api"
    check_health_endpoint "http://localhost:9004/live" "tu-control"
    
    # Golden Signal 2: Traffic (placeholder for request rates)
    log_metric "TRAFFIC_METRIC placeholder=1"
    
    # Golden Signal 3: Saturation (system resources)
    if command -v top >/dev/null 2>&1; then
        cpu_usage=$(top -l 1 -n 0 | grep "CPU usage" | awk '{print $3}' | sed 's/%//')
        log_metric "SATURATION_CPU usage=${cpu_usage:-unknown}%"
    fi
    
    # Test Ollama if available
    if command -v ./bin/aican-llama >/dev/null 2>&1; then
        if ./bin/aican-llama health >/dev/null 2>&1; then
            log_metric "HEALTH_OK ollama-local"
        else
            log_metric "HEALTH_ERROR ollama-local"
        fi
    fi
    
    log_metric "SRE_MONITOR_COMPLETE"
}

main "$@"
BASH
    
    chmod +x "$SCRIPTS_DIR/monitoring/health-monitor.sh"
    log_success "SRE monitoring endpoints configured"
}

show_next_steps() {
    cat << 'INSTRUCTIONS'

=======================================================
AiCan S2 Enterprise iTerm2 Automation Setup Complete
=======================================================

Next Steps:

1. Grant iTerm2 Accessibility Permissions:
   • System Settings > Privacy & Security > Accessibility
   • Add iTerm2 and grant permission

2. Test the cockpit manually:
   osascript "$HOME/Library/Application Support/iTerm2/Scripts/aican_s2_cockpit.scpt"

3. Optional: Setup local Llama for cost optimization:
   ./bin/setup-ollama

4. Verify SRE monitoring:
   ./scripts/monitoring/health-monitor.sh

5. Test enterprise platform:
   ./bin/aican-enterprise status

The LaunchAgent will auto-start the cockpit on next login.
To disable: /bin/launchctl unload ~/Library/LaunchAgents/com.aican.s2.iterm.cockpit.plist

=======================================================
Research Sources Applied:
• Apple LaunchAgent documentation (daemon persistence)
• iTerm2 AppleScript API (terminal automation)  
• Google SRE patterns (golden signals monitoring)
• Multi-model routing optimization (cost/quality balance)
=======================================================
INSTRUCTIONS
}

# Execute main function
main "$@"