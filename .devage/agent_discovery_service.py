#!/usr/bin/env python3
"""
Agent Discovery and Registration System
Automatic agent discovery with service registration
"""
import json
import time
import subprocess
from datetime import datetime
from typing import Dict, List

class AgentDiscoveryService:
    def __init__(self):
        self.agent_registry = {}
        self.discovery_interval = 30  # seconds
        
    def discover_agents(self) -> Dict[str, Any]:
        """Discover and register active agents"""
        discovered_agents = []
        
        try:
            # Discover Python agent processes
            result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
            lines = result.stdout.split('\n')
            
            for line in lines:
                if 'python' in line and any(term in line.lower() for term in ['agent', 'monitor', 'relay']):
                    parts = line.split()
                    if len(parts) >= 2:
                        pid = parts[1]
                        command = ' '.join(parts[10:]) if len(parts) > 10 else 'unknown'
                        
                        agent_info = {
                            "pid": pid,
                            "command": command,
                            "discovery_time": datetime.now().isoformat(),
                            "status": "active",
                            "agent_type": self._classify_agent(command)
                        }
                        
                        discovered_agents.append(agent_info)
                        self.agent_registry[pid] = agent_info
            
            return {
                "discovery_timestamp": datetime.now().isoformat(),
                "agents_discovered": len(discovered_agents),
                "total_registered": len(self.agent_registry),
                "discovered_agents": discovered_agents,
                "registry_status": "active"
            }
            
        except Exception as e:
            return {
                "discovery_timestamp": datetime.now().isoformat(),
                "error": str(e),
                "agents_discovered": 0
            }
    
    def _classify_agent(self, command: str) -> str:
        """Classify agent type based on command"""
        command_lower = command.lower()
        
        if 'relay' in command_lower:
            return "relay_service"
        elif 'monitor' in command_lower:
            return "monitoring_agent"
        elif 'agent' in command_lower:
            return "coordination_agent"
        else:
            return "system_process"
    
    def get_registry_status(self) -> Dict[str, Any]:
        """Get current registry status"""
        agent_types = {}
        for agent_info in self.agent_registry.values():
            agent_type = agent_info.get('agent_type', 'unknown')
            agent_types[agent_type] = agent_types.get(agent_type, 0) + 1
        
        return {
            "total_agents": len(self.agent_registry),
            "agent_types": agent_types,
            "registry_timestamp": datetime.now().isoformat()
        }

if __name__ == "__main__":
    discovery_service = AgentDiscoveryService()
    result = discovery_service.discover_agents()
    status = discovery_service.get_registry_status()
    
    combined_result = {
        "discovery_result": result,
        "registry_status": status
    }
    
    print(json.dumps(combined_result, indent=2))
