#!/usr/bin/env python3
"""
Workflow execution engine - Auto-generated persistent agent
"""

import os
import sys
import time
import json
import signal
import psutil
from datetime import datetime
from pathlib import Path

class WorkflowOrchestratorAgent:
    def __init__(self):
        self.name = "workflow_orchestrator"
        self.max_memory_mb = 1024
        self.health_interval = 45
        self.running = True
        self.last_heartbeat = datetime.now()
        
        # Setup signal handlers
        signal.signal(signal.SIGTERM, self._shutdown)
        signal.signal(signal.SIGINT, self._shutdown)
        
        # Create heartbeat file
        self.heartbeat_file = Path("/Users/nguythe/AiCan_2.0/data/persistence/heartbeats/workflow_orchestrator.json")
        self.heartbeat_file.parent.mkdir(parents=True, exist_ok=True)
    
    def _shutdown(self, signum, frame):
        """Graceful shutdown"""
        self.running = False
        self.log("Agent shutting down gracefully")
        sys.exit(0)
    
    def log(self, message: str):
        """Log with timestamp"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] workflow_orchestrator: {message}")
    
    def update_heartbeat(self):
        """Update heartbeat file"""
        try:
            heartbeat_data = {
                "timestamp": datetime.now().isoformat(),
                "pid": os.getpid(),
                "memory_mb": psutil.Process().memory_info().rss / 1024 / 1024,
                "status": "active"
            }
            with open(self.heartbeat_file, 'w') as f:
                json.dump(heartbeat_data, f)
        except Exception as e:
            self.log(f"Failed to update heartbeat: {e}")
    
    def check_resource_limits(self):
        """Check if agent exceeds resource limits"""
        try:
            process = psutil.Process()
            memory_mb = process.memory_info().rss / 1024 / 1024
            
            if memory_mb > self.max_memory_mb:
                self.log(f"Memory limit exceeded: {memory_mb:.1f}MB > {self.max_memory_mb}MB")
                return False
            return True
        except Exception as e:
            self.log(f"Resource check failed: {e}")
            return True
    
    def perform_work(self):
        """Main agent work - override in specific agents"""
        # Simulate work
        time.sleep(1)
        
        # Update heartbeat periodically
        if (datetime.now() - self.last_heartbeat).seconds >= 30:
            self.update_heartbeat()
            self.last_heartbeat = datetime.now()
    
    def run(self):
        """Main agent loop"""
        self.log("Agent starting...")
        self.update_heartbeat()
        
        while self.running:
            try:
                # Check resource limits
                if not self.check_resource_limits():
                    self.log("Resource limits exceeded, shutting down")
                    break
                
                # Perform agent-specific work
                self.perform_work()
                
            except Exception as e:
                self.log(f"Error in main loop: {e}")
                time.sleep(5)  # Brief pause before retry
        
        self.log("Agent stopped")

if __name__ == "__main__":
    agent = WorkflowOrchestratorAgent()
    agent.run()
