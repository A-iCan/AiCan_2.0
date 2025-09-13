import os, subprocess, shlex
from datetime import datetime
from fastapi import FastAPI, Request, HTTPException
from pydantic import BaseModel
from starlette.responses import JSONResponse

TOKEN = os.environ.get("AICAN_RELAY_TOKEN", "super-secret-token")
ROOT_DIR = os.environ.get("REPO_ROOT", ".")
ALLOWED_PREFIXES = ["bin/tu", "bin/tu-claude", "bin/tu-claude-yes"]

app = FastAPI()

class Command(BaseModel):
    lane: str
    command: str

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/ready")
def ready():
    # naive ready check
    return {"status": "ready"}

def send_to_tmux(lane: str, command: str):
    full_cmd = f"cd {shlex.quote(ROOT_DIR)} && {command}"
    subprocess.run(["tmux","send-keys","-t", lane, full_cmd, "C-m"], check=True)

@app.post("/run")
async def run(cmd: Command, req: Request):
    if req.headers.get("X-AICAN-TOKEN") != TOKEN:
        raise HTTPException(status_code=403, detail="Invalid token")
    if not any(cmd.command.strip().startswith(p) for p in ALLOWED_PREFIXES):
        raise HTTPException(status_code=400, detail="Command not allowed")
    send_to_tmux(cmd.lane, cmd.command)
    return JSONResponse({"status":"ok","sent_to":cmd.lane,"command":cmd.command})

@app.get("/driver/config")
async def driver_config():
    """Driver configuration endpoint for system integration"""
    return {
        "driver_type": "tmux_relay",
        "version": "2.0", 
        "capabilities": ["tmux_integration", "webhook_triggers", "flow_automation"],
        "status": "active",
        "tmux_sessions": ["1.Tu", "3.DevAge", "4.DevOps"],
        "iterm2_api": os.path.exists("/Applications/iTerm.app"),
        "timestamp": datetime.now().isoformat()
    }

@app.get("/status")
async def system_status():
    """Synergy system status endpoint"""
    try:
        # Check tmux sessions
        result = subprocess.run(["tmux", "list-sessions"], capture_output=True, text=True)
        sessions_active = result.returncode == 0
        
        # Check iTerm2 availability
        iterm_available = os.path.exists("/Applications/iTerm.app")
        
        return {
            "status": "healthy" if sessions_active else "degraded",
            "tmux_sessions_active": sessions_active,
            "iterm2_api_available": iterm_available,
            "driver_configured": True,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }

# Flight Booking Integration Endpoints
@app.post("/api/services/register")
async def register_service(service_data: dict, req: Request):
    """Register a service with S² Relay"""
    if req.headers.get("X-AICAN-TOKEN") != TOKEN:
        raise HTTPException(status_code=403, detail="Invalid token")
    
    # Store service registration (simplified for demo)
    service_name = service_data.get("service_name", "unknown")
    return {
        "status": "registered",
        "service_id": f"s2-{service_name}-{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "registered_at": datetime.now().isoformat(),
        "endpoints_registered": len(service_data.get("endpoints", {}))
    }

@app.post("/api/workflows/register") 
async def register_workflow(workflow_data: dict, req: Request):
    """Register a workflow with S² Relay"""
    if req.headers.get("X-AICAN-TOKEN") != TOKEN:
        raise HTTPException(status_code=403, detail="Invalid token")
    
    workflow_name = workflow_data.get("workflow_name", "unknown")
    return {
        "status": "registered",
        "workflow_id": f"wf-{workflow_name}-{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "registered_at": datetime.now().isoformat(),
        "steps_count": len(workflow_data.get("steps", []))
    }

@app.post("/api/monitoring/configure")
async def configure_monitoring(monitoring_config: dict, req: Request):
    """Configure monitoring for a service"""
    if req.headers.get("X-AICAN-TOKEN") != TOKEN:
        raise HTTPException(status_code=403, detail="Invalid token")
    
    service_name = monitoring_config.get("service", "unknown")
    return {
        "status": "configured",
        "service": service_name,
        "metrics_configured": len(monitoring_config.get("metrics", {}).get("business_kpis", [])),
        "alerts_configured": len(monitoring_config.get("alerting", {}).get("critical_alerts", [])),
        "configured_at": datetime.now().isoformat()
    }
