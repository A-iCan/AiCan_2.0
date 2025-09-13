#!/usr/bin/env python3
"""
Agent Scaling and Management System
Automatic scaling based on demand and performance
"""
import json
import time
import subprocess
import os
from datetime import datetime
from typing import Dict, List

class AgentScalingSystem:
    def __init__(self):
        self.target_agent_count = 80
        self.min_agent_count = 20
        self.max_agent_count = 120
        self.scaling_policies = {
            "scale_up_threshold": 0.8,   # Scale up when 80% capacity
            "scale_down_threshold": 0.3,  # Scale down when 30% capacity
            "scale_up_count": 5,         # Add 5 agents at a time
            "scale_down_count": 3,       # Remove 3 agents at a time
            "cooldown_period": 300       # 5 minutes between scaling operations
        }
    
    def assess_scaling_needs(self) -> Dict[str, Any]:
        """Assess current scaling needs"""
        try:
            # Get current agent count
            result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
            current_agents = len([line for line in result.stdout.split('\n') 
                                if 'python' in line and 'agent' in line.lower()])
            
            # Calculate capacity utilization
            capacity_utilization = current_agents / self.target_agent_count
            
            # Determine scaling action needed
            scaling_action = "none"
            if capacity_utilization < self.scaling_policies["scale_down_threshold"]:
                scaling_action = "scale_up"
            elif capacity_utilization > self.scaling_policies["scale_up_threshold"]:
                scaling_action = "scale_down"
            
            scaling_assessment = {
                "assessment_timestamp": datetime.now().isoformat(),
                "current_agent_count": current_agents,
                "target_agent_count": self.target_agent_count,
                "capacity_utilization": capacity_utilization,
                "scaling_action_needed": scaling_action,
                "scaling_recommendation": self._get_scaling_recommendation(current_agents, scaling_action)
            }
            
            return scaling_assessment
            
        except Exception as e:
            return {
                "assessment_timestamp": datetime.now().isoformat(),
                "error": str(e),
                "scaling_action_needed": "error"
            }
    
    def _get_scaling_recommendation(self, current_count: int, action: str) -> str:
        """Get scaling recommendation based on current state"""
        if action == "scale_up":
            needed = max(self.min_agent_count, self.target_agent_count - current_count)
            return f"Scale up by {min(needed, self.scaling_policies['scale_up_count'])} agents"
        elif action == "scale_down":
            excess = current_count - self.target_agent_count
            return f"Scale down by {min(excess, self.scaling_policies['scale_down_count'])} agents"
        else:
            return "No scaling action needed - capacity within optimal range"
    
    def get_scaling_status(self) -> Dict[str, Any]:
        """Get current scaling system status"""
        return {
            "scaling_system_active": True,
            "target_agent_count": self.target_agent_count,
            "scaling_policies": self.scaling_policies,
            "system_timestamp": datetime.now().isoformat()
        }

if __name__ == "__main__":
    scaling_system = AgentScalingSystem()
    assessment = scaling_system.assess_scaling_needs()
    status = scaling_system.get_scaling_status()
    
    combined_result = {
        "scaling_assessment": assessment,
        "scaling_status": status
    }
    
    print(json.dumps(combined_result, indent=2))
