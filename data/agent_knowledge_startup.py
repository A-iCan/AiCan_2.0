
import sys
import time
import json
import os
from datetime import datetime
from pathlib import Path
import signal
import psutil

class KnowledgeMaintainerAgentProcess:
    def __init__(self):
        self.agent_id = "knowledge"
        self.name = "Knowledge Maintainer Agent"
        self.port = 8004
        self.running = True
        self.start_time = datetime.now()
        self.data_path = Path("/Users/nguythe/AiCan_2.0/data")
        
        # Setup signal handlers
        signal.signal(signal.SIGTERM, self.signal_handler)
        signal.signal(signal.SIGINT, self.signal_handler)
        
        # Create monitoring directories
        (self.data_path / "agents" / self.agent_id).mkdir(parents=True, exist_ok=True)
    
    def signal_handler(self, signum, frame):
        print(f"Received signal {signum}, shutting down gracefully...")
        self.running = False
    
    def update_status(self):
        status = {
            "agent_id": self.agent_id,
            "name": self.name,
            "pid": os.getpid(),
            "status": "active",
            "uptime": (datetime.now() - self.start_time).total_seconds(),
            "memory_mb": psutil.Process().memory_info().rss / 1024 / 1024,
            "cpu_percent": psutil.Process().cpu_percent(),
            "last_heartbeat": datetime.now().isoformat()
        }
        
        status_file = self.data_path / "agents" / self.agent_id / "status.json"
        with open(status_file, 'w') as f:
            json.dump(status, f, indent=2)
    
    def run(self):
        print(f"Starting {self.name} (PID: {os.getpid()})")
        
        while self.running:
            self.update_status()
            time.sleep(5)  # Update status every 5 seconds
        
        print(f"{self.name} shutting down...")

if __name__ == "__main__":
    agent = KnowledgeMaintainerAgentProcess()
    agent.run()
