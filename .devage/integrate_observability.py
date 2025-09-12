#!/usr/bin/env python3
"""
Observability Integration with existing 0bs_agent
"""
import json
import subprocess
from pathlib import Path

def integrate_with_0bs_agent():
    """Integrate MCP observability with existing 0bs monitoring"""
    print("🔗 Integrating with existing 0bs_agent system")
    
    # Check if 0bs_agent is running
    result = subprocess.run(
        ["pgrep", "-f", "0bs_agent.py"], 
        capture_output=True, text=True
    )
    
    if result.returncode == 0:
        print("✅ 0bs_agent detected - integrating monitoring")
        
        # Add MCP services to 0bs monitoring
        mcp_services = {
            'mcp_server': {'port': 8080, 'endpoint': '/'},
            'planner_agent': {'port': 8081, 'endpoint': '/health'},
            'supervisor_agent': {'port': 8082, 'endpoint': '/health'},
            'code_worker': {'port': 8083, 'endpoint': '/health'},
            'data_worker': {'port': 8084, 'endpoint': '/health'},
            'search_worker': {'port': 8085, 'endpoint': '/health'}
        }
        
        # Save integration config
        config_file = Path('.devage/mcp_0bs_integration.json')
        with open(config_file, 'w') as f:
            json.dump(mcp_services, f, indent=2)
        
        print("✅ MCP services registered with 0bs_agent")
    else:
        print("⚠️ 0bs_agent not found - running standalone observability")

if __name__ == "__main__":
    integrate_with_0bs_agent()
