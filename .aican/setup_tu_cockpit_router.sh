#!/usr/bin/env bash
set -euo pipefail
echo "=== Setup: iTerm2 Router for AiCan Tu Cockpit ==="

BASE="$HOME/.aican"
RELAY="$BASE/relay"
mkdir -p "$RELAY"

# 1. lanes.json mapping lane names to tab indices
cat > "$RELAY/lanes.json" << 'JSON'
{
  "lanes": {
    "tu": 1,
    "devage": 2,
    "ops": 3,
    "cost": 4,
    "cursor": 5,
    "devarch": 6,
    "devhub": 7,
    "devdata": 8,
    "devbox": 9
  },
  "governance": {
    "max_concurrent": 3,
    "rate_limit_per_minute": 10,
    "allowed_origins": ["127.0.0.1", "localhost"]
  }
}
JSON

# 2. router_iterm.py using iTerm2 Python API with telemetry
cat > "$RELAY/router_iterm.py" << 'PY'
#!/usr/bin/env python3
import json, asyncio, os, time, uuid
import iterm2
from pathlib import Path
import logging

# Setup telemetry logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

LANES = json.loads(Path(os.path.expanduser("~/.aican/relay/lanes.json")).read_text())["lanes"]
GOVERNANCE = json.loads(Path(os.path.expanduser("~/.aican/relay/lanes.json")).read_text())["governance"]

class TelemetryLogger:
    def __init__(self):
        self.telemetry_file = Path(os.path.expanduser("~/.aican/telemetry/router.jsonl"))
        self.telemetry_file.parent.mkdir(exist_ok=True)
    
    def log_command(self, trace_id, lane, cmd, status, duration=None, error=None):
        entry = {
            "timestamp": time.time(),
            "trace_id": trace_id,
            "lane": lane,
            "command": cmd,
            "status": status,
            "duration_ms": duration,
            "error": error
        }
        with open(self.telemetry_file, "a") as f:
            f.write(json.dumps(entry) + "\n")

telemetry = TelemetryLogger()

async def send_command(connection, lane_name, cmd, trace_id=None):
    start_time = time.time()
    trace_id = trace_id or str(uuid.uuid4())[:8]
    
    try:
        tab_idx = LANES.get(lane_name, 1)
        app = await iterm2.async_get_app(connection)
        win = app.current_window or await iterm2.Window.async_create(connection)
        
        # Ensure we have enough tabs
        while len(win.tabs) < tab_idx:
            await win.async_create_tab()
        
        session = win.tabs[tab_idx-1].current_session
        
        # Add trace ID to command for correlation
        traced_cmd = f"# TRACE_ID={trace_id}\n{cmd}"
        await session.async_send_text(traced_cmd + "\n")
        
        duration = (time.time() - start_time) * 1000
        telemetry.log_command(trace_id, lane_name, cmd, "success", duration)
        logger.info(f"Command dispatched to {lane_name}: {cmd[:50]}... [TRACE={trace_id}]")
        
    except Exception as e:
        duration = (time.time() - start_time) * 1000
        telemetry.log_command(trace_id, lane_name, cmd, "error", duration, str(e))
        logger.error(f"Failed to dispatch to {lane_name}: {e} [TRACE={trace_id}]")
        raise

def dispatch(lane, cmd, trace_id=None):
    asyncio.run(iterm2.Connection.async_create_and_run(
        lambda c: send_command(c, lane, cmd, trace_id)
    ))

if __name__ == "__main__":
    import sys
    lane = sys.argv[1]
    cmd = " ".join(sys.argv[2:])
    trace_id = sys.argv[-1] if sys.argv[-1].startswith("TRACE=") else None
    dispatch(lane, cmd, trace_id)
PY
chmod +x "$RELAY/router_iterm.py"

# 3. Enhanced relay server with policy enforcement
cat > "$RELAY/relay.py" << 'PY'
#!/usr/bin/env python3
import os, json, subprocess, time, uuid, hashlib
from fastapi import FastAPI, HTTPException, Request, Depends
from pydantic import BaseModel
from starlette.responses import JSONResponse
import uvicorn
from pathlib import Path
from collections import defaultdict, deque
import asyncio
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TOKEN = os.getenv("AICAN_RELAY_TOKEN", "change-me-secure-token")
TELEMETRY_DIR = Path.home() / ".aican/telemetry"
TELEMETRY_DIR.mkdir(exist_ok=True)

# Golden Paths - opinionated workflows
GOLDEN_PATHS = {
    "status": "./bin/aican infra:status",
    "health": "./bin/aican health",
    "orchestrate": "./bin/aican orchestrate {arg}",
    "deploy": "./bin/aican deploy {arg}",
    "audit": "./bin/aican audit {arg}",
    "rollback": "./bin/aican rollback {arg}",
    # New golden paths for common workflows
    "idea_to_pr": "./bin/devage idea-to-pr --idea='{arg}' --trace={trace_id}",
    "hotfix": "./bin/aican hotfix --issue='{arg}' --trace={trace_id}",
    "compliance_check": "./bin/devarch compliance --check='{arg}'"
}

LANES_CONFIG = json.loads((Path.home()/".aican/relay/lanes.json").read_text())
LANES = LANES_CONFIG["lanes"]
GOVERNANCE = LANES_CONFIG["governance"]

# Rate limiting and governance
request_history = defaultdict(deque)
active_requests = defaultdict(int)

class PolicyEngine:
    def __init__(self):
        self.policies_file = TELEMETRY_DIR / "policies.json"
        self.load_policies()
    
    def load_policies(self):
        default_policies = {
            "max_concurrent_per_lane": 2,
            "rate_limit_window": 60,
            "max_requests_per_window": 10,
            "high_risk_actions": ["deploy", "rollback", "hotfix"],
            "require_approval": ["deploy", "rollback"]
        }
        
        if self.policies_file.exists():
            with open(self.policies_file) as f:
                self.policies = {**default_policies, **json.load(f)}
        else:
            self.policies = default_policies
            with open(self.policies_file, "w") as f:
                json.dump(self.policies, f, indent=2)
    
    def check_rate_limit(self, client_ip: str) -> bool:
        now = time.time()
        window = self.policies["rate_limit_window"]
        max_requests = self.policies["max_requests_per_window"]
        
        # Clean old requests
        while (request_history[client_ip] and 
               request_history[client_ip][0] < now - window):
            request_history[client_ip].popleft()
        
        return len(request_history[client_ip]) < max_requests
    
    def check_concurrent_limit(self, lane: str) -> bool:
        return active_requests[lane] < self.policies["max_concurrent_per_lane"]
    
    def requires_approval(self, action: str) -> bool:
        return action in self.policies["require_approval"]

policy_engine = PolicyEngine()

class Cmd(BaseModel):
    action: str
    arg: str | None = None
    lane: str | None = "tu"
    trace_id: str | None = None
    approval_token: str | None = None

class TelemetryLogger:
    def __init__(self):
        self.file = TELEMETRY_DIR / "relay.jsonl"
    
    def log(self, event_type: str, data: dict):
        entry = {
            "timestamp": time.time(),
            "event_type": event_type,
            **data
        }
        with open(self.file, "a") as f:
            f.write(json.dumps(entry) + "\n")

telemetry = TelemetryLogger()

app = FastAPI(title="AiCan S² Relay", version="1.0.0")

def verify_token(req: Request):
    if req.headers.get("x-relay-token") != TOKEN:
        raise HTTPException(status_code=403, detail="Unauthorized")
    return True

def verify_approval(action: str, approval_token: str | None) -> bool:
    if not policy_engine.requires_approval(action):
        return True
    
    if not approval_token:
        return False
    
    # Simple approval validation (in production, use JWT or similar)
    expected = hashlib.sha256(f"{action}{TOKEN}".encode()).hexdigest()[:16]
    return approval_token == expected

@app.post("/dispatch")
async def dispatch_cmd(cmd: Cmd, req: Request, _: bool = Depends(verify_token)):
    client_ip = req.client.host
    trace_id = cmd.trace_id or str(uuid.uuid4())[:8]
    
    # Policy enforcement
    if not policy_engine.check_rate_limit(client_ip):
        telemetry.log("rate_limit_exceeded", {"client_ip": client_ip, "trace_id": trace_id})
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    
    if not policy_engine.check_concurrent_limit(cmd.lane or "tu"):
        telemetry.log("concurrent_limit_exceeded", {"lane": cmd.lane, "trace_id": trace_id})
        raise HTTPException(status_code=503, detail="Lane concurrent limit exceeded")
    
    if cmd.action not in GOLDEN_PATHS:
        telemetry.log("invalid_action", {"action": cmd.action, "trace_id": trace_id})
        raise HTTPException(status_code=400, detail="Action not in golden paths")
    
    if not verify_approval(cmd.action, cmd.approval_token):
        telemetry.log("approval_required", {"action": cmd.action, "trace_id": trace_id})
        raise HTTPException(status_code=403, detail="Approval required for this action")
    
    # Track request
    request_history[client_ip].append(time.time())
    active_requests[cmd.lane or "tu"] += 1
    
    try:
        command = GOLDEN_PATHS[cmd.action].format(
            arg=cmd.arg or "", 
            trace_id=trace_id
        )
        lane = cmd.lane or "tu"
        
        # Dispatch via router
        result = subprocess.run([
            "python3", 
            str(Path.home()/".aican/relay/router_iterm.py"), 
            lane, 
            command,
            f"TRACE={trace_id}"
        ], capture_output=True, text=True, check=True)
        
        telemetry.log("command_dispatched", {
            "action": cmd.action,
            "lane": lane,
            "command": command,
            "trace_id": trace_id,
            "client_ip": client_ip
        })
        
        return JSONResponse({
            "ok": True, 
            "dispatched": command, 
            "lane": lane,
            "trace_id": trace_id,
            "timestamp": time.time()
        })
        
    except subprocess.CalledProcessError as e:
        telemetry.log("dispatch_error", {
            "action": cmd.action,
            "error": str(e),
            "stderr": e.stderr,
            "trace_id": trace_id
        })
        raise HTTPException(status_code=500, detail=f"Dispatch failed: {e.stderr}")
    
    finally:
        active_requests[cmd.lane or "tu"] -= 1

@app.get("/status")
async def status():
    return {
        "lanes": LANES,
        "governance": GOVERNANCE,
        "active_requests": dict(active_requests),
        "golden_paths": list(GOLDEN_PATHS.keys()),
        "telemetry_dir": str(TELEMETRY_DIR)
    }

@app.get("/telemetry")
async def get_telemetry(limit: int = 100):
    try:
        with open(TELEMETRY_DIR / "relay.jsonl") as f:
            lines = f.readlines()
            recent = [json.loads(line) for line in lines[-limit:]]
            return {"entries": recent}
    except FileNotFoundError:
        return {"entries": []}

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=5100, log_level="info")
PY
chmod +x "$RELAY/relay.py"

# 4. Enhanced LaunchAgent plist with environment
PLIST="$HOME/Library/LaunchAgents/com.aican.relay.plist"
cat > "$PLIST" << XML
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.aican.relay</string>
  <key>ProgramArguments</key><array>
    <string>/usr/bin/env</string>
    <string>python3</string>
    <string>$RELAY/relay.py</string>
  </array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>WorkingDirectory</key><string>$HOME/AiCan_2.0</string>
  <key>StandardOutPath</key><string>$RELAY/relay.log</string>
  <key>StandardErrorPath</key><string>$RELAY/relay.err</string>
  <key>EnvironmentVariables</key><dict>
    <key>PATH</key><string>/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin</string>
    <key>PYTHONPATH</key><string>$HOME/AiCan_2.0</string>
    <key>AICAN_RELAY_TOKEN</key><string>$(openssl rand -hex 16)</string>
  </dict>
</dict></plist>
XML

# Install dependencies
echo "Installing Python dependencies..."
pip3 install fastapi uvicorn iterm2 pydantic || echo "Some packages may need manual installation"

# Load LaunchAgent
launchctl bootout gui/$UID "$PLIST" 2>/dev/null || true
launchctl bootstrap gui/$UID "$PLIST"

echo "✓ Enhanced S² Router installed with:"
echo "  - Python iTerm2 API routing"
echo "  - Policy-as-Code enforcement"
echo "  - Telemetry logging"
echo "  - Golden Paths workflow"
echo "  - Rate limiting & governance"
echo ""
echo "LaunchAgent started on port 5100"
echo "Token stored in LaunchAgent environment"
echo ""
echo "Usage examples:"
echo "curl -X POST http://127.0.0.1:5100/dispatch \\"
echo "  -H 'x-relay-token: your-token' \\"
echo "  -H 'Content-Type: application/json' \\"
echo "  -d '{\"action\":\"idea_to_pr\",\"arg\":\"Add user authentication\",\"lane\":\"devage\"}'"
echo ""
echo "curl -X GET http://127.0.0.1:5100/status"