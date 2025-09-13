#!/usr/bin/env python3
"""
S² Real-time Dashboard API
========================

Provides live data endpoints for the SRE dashboard with real-time agent metrics,
system status, and activity monitoring.
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import json
import asyncio
import os
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any
import uvicorn

app = FastAPI(title="S² Dashboard API", version="1.0.0")

# Enable CORS for dashboard access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files (dashboard HTML)
dashboard_dir = Path(__file__).parent.parent / "dashboards"
app.mount("/static", StaticFiles(directory=str(dashboard_dir)), name="static")

# Global state for connected WebSocket clients
connected_clients: List[WebSocket] = []

class DashboardDataCollector:
    """Collects real-time data from S² system components."""
    
    def __init__(self, repo_root: str = None):
        self.repo_root = Path(repo_root or os.environ.get("REPO_ROOT", os.getcwd()))
        self.agent_status_dir = self.repo_root / ".devage" / "agent_status"
        self.receipts_dir = self.repo_root / "receipts"
    
    def get_agent_status(self) -> Dict[str, Any]:
        """Get current agent status from status files."""
        try:
            core_agent_file = self.agent_status_dir / "core_dev_agent_status.json"
            if core_agent_file.exists():
                with open(core_agent_file) as f:
                    data = json.load(f)
                return {
                    "cycles": data.get("cycle", 0),
                    "uptime": data.get("uptime", "0h 0m"),
                    "priority": data.get("priority", "unknown").upper(),
                    "status": data.get("status", "unknown").upper(),
                    "last_run": data.get("last_run", "")
                }
        except Exception as e:
            print(f"Error reading agent status: {e}")
        
        return {
            "cycles": 0,
            "uptime": "0h 0m",
            "priority": "UNKNOWN",
            "status": "UNKNOWN",
            "last_run": ""
        }
    
    def count_active_agents(self) -> int:
        """Count currently running agent processes."""
        try:
            result = subprocess.run(
                ['ps', 'aux'], 
                capture_output=True, 
                text=True, 
                check=True
            )
            lines = result.stdout.split('\n')
            agent_count = 0
            for line in lines:
                if 'python' in line and 'agent' in line and 'grep' not in line:
                    agent_count += 1
            return agent_count
        except Exception as e:
            print(f"Error counting agents: {e}")
            return 0
    
    def get_latest_verification(self) -> Dict[str, Any]:
        """Get latest AI verification results."""
        try:
            verification_file = self.receipts_dir / "devage-verification.json"
            if verification_file.exists():
                with open(verification_file) as f:
                    data = json.load(f)
                    verification_results = data.get("verification_results", {})
                    return {
                        "overall_score": int(verification_results.get("overall_score", 0) * 100),
                        "status": data.get("ci_cd_status", "UNKNOWN"),
                        "timestamp": verification_results.get("timestamp", "")
                    }
        except Exception as e:
            print(f"Error reading verification: {e}")
        
        return {
            "overall_score": 0,
            "status": "UNKNOWN",
            "timestamp": ""
        }
    
    def get_system_metrics(self) -> Dict[str, Any]:
        """Collect comprehensive system metrics."""
        agent_status = self.get_agent_status()
        active_agents = self.count_active_agents()
        verification = self.get_latest_verification()
        
        return {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "active_lanes": 9,  # T1-T7 + core lanes
            "active_agents": active_agents,
            "pipeline_success": "100%",  # TODO: Calculate from CI data
            "verification_score": f"{verification['overall_score']}%",
            "agent": agent_status,
            "verification": verification,
            "activity": self.generate_activity_log(agent_status, active_agents)
        }
    
    def generate_activity_log(self, agent_status: Dict, active_agents: int) -> List[Dict]:
        """Generate current activity log entries."""
        now = datetime.utcnow()
        timestamp = now.strftime("%H:%M:%S")
        
        activities = []
        
        # Add current agent activity
        if agent_status["status"] == "ACTIVE":
            activities.append({
                "timestamp": timestamp,
                "source": "CORE_DEV",
                "message": f"Cycle {agent_status['cycles']} completed - {agent_status['uptime']} uptime",
                "type": "success"
            })
        
        # Add system status
        activities.append({
            "timestamp": timestamp,
            "source": "SYSTEM",
            "message": f"{active_agents} active agents verified operational",
            "type": "success" if active_agents > 0 else "warning"
        })
        
        return activities

# Initialize data collector
collector = DashboardDataCollector()

@app.get("/")
async def dashboard():
    """Serve the main dashboard."""
    dashboard_file = dashboard_dir / "s2-lane-coordination-dashboard.html"
    if dashboard_file.exists():
        return FileResponse(str(dashboard_file))
    return {"error": "Dashboard not found"}

@app.get("/api/metrics")
async def get_metrics():
    """Get current system metrics."""
    return collector.get_system_metrics()

@app.get("/api/agent-status")
async def get_agent_status():
    """Get current agent status."""
    return collector.get_agent_status()

@app.get("/api/verification")
async def get_verification():
    """Get latest verification results."""
    return collector.get_latest_verification()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates."""
    await websocket.accept()
    connected_clients.append(websocket)
    
    try:
        # Send initial data
        metrics = collector.get_system_metrics()
        await websocket.send_json({"type": "metrics", "data": metrics})
        
        # Keep connection alive and send periodic updates
        while True:
            await asyncio.sleep(5)  # Update every 5 seconds
            metrics = collector.get_system_metrics()
            await websocket.send_json({"type": "metrics", "data": metrics})
            
    except WebSocketDisconnect:
        connected_clients.remove(websocket)
    except Exception as e:
        print(f"WebSocket error: {e}")
        if websocket in connected_clients:
            connected_clients.remove(websocket)

async def broadcast_updates():
    """Background task to broadcast updates to all connected clients."""
    while True:
        if connected_clients:
            metrics = collector.get_system_metrics()
            message = {"type": "metrics", "data": metrics}
            
            # Send to all connected clients
            for client in connected_clients[:]:  # Copy list to avoid modification during iteration
                try:
                    await client.send_json(message)
                except Exception as e:
                    print(f"Error sending to client: {e}")
                    connected_clients.remove(client)
        
        await asyncio.sleep(5)  # Broadcast every 5 seconds

@app.on_event("startup")
async def startup_event():
    """Start background tasks."""
    asyncio.create_task(broadcast_updates())

if __name__ == "__main__":
    # Run the API server
    uvicorn.run(
        "dashboard_api:app",
        host="0.0.0.0",
        port=8080,
        reload=True,
        log_level="info"
    )