#!/usr/bin/env python3
import subprocess
import json
from datetime import datetime
from pathlib import Path

def check_agent_status():
    """
    Check agent status

Returns:
    Result of operation
    """
    status = {
        "timestamp": datetime.now().isoformat(),
        "agents": {}
    }
    
    # Check for running processes
    try:
        ps_output = subprocess.check_output(['ps', 'aux'], text=True)
        
        status["agents"]["tu_orchestrator"] = "run_tu_orchestrator.py" in ps_output
        status["agents"]["notion_agent"] = "run_notion_agent.py" in ps_output
        
        # Count active agents
        active_count = sum(1 for active in status["agents"].values() if active)
        status["active_agents"] = active_count
        status["health"] = "operational" if active_count == 2 else "degraded"
        
    except Exception as e:
        status["error"] = str(e)
        status["health"] = "error"
    
    # Save status
    status_path = Path("/Users/nguythe/AiCan_2.0/data/refactored_status.json")
    status_path.write_text(json.dumps(status, indent=2))
    
    # Print summary
    print(f"🔍 Refactored Architecture Status")
    print(f"   Tu Orchestrator: {'✅ Running' if status['agents'].get('tu_orchestrator') else '❌ Not Running'}")
    print(f"   Notion Agent: {'✅ Running' if status['agents'].get('notion_agent') else '❌ Not Running'}")
    print(f"   Overall Health: {status['health']}")
    
    return status

if __name__ == "__main__":
    check_agent_status()
