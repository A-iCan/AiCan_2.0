#!/usr/bin/env python3
"""
Infrastructure Security Agent - Handles security monitoring, compliance, and infrastructure
"""
import time
import sys
import signal
import json
from datetime import datetime

class InfraSecurityAgent:
    def __init__(self):
        self.agent_id = "infra_sec_001"
        self.status = "active"
        self.started_at = datetime.now()
        
    def run(self):
        """Main agent loop"""
        while True:
            try:
                # Agent heartbeat
                status_data = {
                    "agent_id": self.agent_id,
                    "type": "infrastructure_security",
                    "status": "running", 
                    "timestamp": datetime.now().isoformat(),
                    "uptime": str(datetime.now() - self.started_at)
                }
                
                # Write status to file for monitoring
                import os
                os.makedirs("/Users/nguythe/AiCan_2.0/.devage/tmp", exist_ok=True)
                with open("/Users/nguythe/AiCan_2.0/.devage/tmp/infra_sec_status.json", "w") as f:
                    json.dump(status_data, f)
                    
                time.sleep(30)  # Heartbeat every 30 seconds
                
            except KeyboardInterrupt:
                print("Infrastructure Security Agent shutting down...")
                break

if __name__ == "__main__":
    agent = InfraSecurityAgent()
    agent.run()