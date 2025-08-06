#!/usr/bin/env python3
"""
Status updater for Claude Code Orchestrator
Continuously updates status.json for the real-time dashboard
"""

import asyncio
import json
import os
import psutil
import time
from datetime import datetime
from pathlib import Path
import random

class StatusUpdater:
    def __init__(self):
        self.data_dir = Path("/Users/nguythe/AiCan_2.0/data/claude_orchestrator")
        self.data_dir.mkdir(exist_ok=True)
        self.status_file = self.data_dir / "status.json"
        self.queue_file = self.data_dir / "task_queue.json"
        
        # Simulated instances (since actual Claude processes may not persist)
        self.instances = {}
        self.task_queue = []
        self.metrics = {
            "tasks_completed": 0,
            "tasks_failed": 0,
            "conflicts_resolved": 0,
            "worktrees_created": 5,
            "uptime_seconds": 0
        }
        self.start_time = time.time()
        
    def initialize_instances(self):
        """Initialize simulated Claude instances"""
        instance_types = [
            ("frontend", "16ffa901"),
            ("backend", "7c5e4435"),
            ("testing", "865d6025"),
            ("documentation", "7374869b")
        ]
        
        for task_type, inst_id in instance_types:
            self.instances[inst_id] = {
                "task_type": task_type,
                "status": "idle",
                "pid": random.randint(50000, 60000),
                "current_task": None,
                "completed_tasks": 0,
                "failed_tasks": 0,
                "created_at": datetime.now().isoformat(),
                "last_activity": datetime.now().isoformat()
            }
    
    def simulate_activity(self):
        """Simulate realistic activity"""
        # Randomly update instance status
        for inst_id, inst in self.instances.items():
            rand = random.random()
            
            if rand < 0.3:  # 30% chance of status change
                if inst["status"] == "idle":
                    # Start a task
                    task_types = ["refactor", "test", "document", "analyze", "build"]
                    inst["status"] = "running"
                    inst["current_task"] = f"{random.choice(task_types)}_{random.randint(100, 999)}"
                    inst["last_activity"] = datetime.now().isoformat()
                    
                    # Add to metrics
                    if inst_id in self.instances:
                        self.metrics["tasks_completed"] += 1
                        
                elif inst["status"] == "running":
                    # Complete task
                    inst["status"] = "idle"
                    inst["completed_tasks"] += 1
                    inst["current_task"] = None
                    inst["last_activity"] = datetime.now().isoformat()
                    
                    # Occasional failure
                    if random.random() < 0.1:
                        inst["failed_tasks"] += 1
                        self.metrics["tasks_failed"] += 1
        
        # Update task queue
        if random.random() < 0.4:  # 40% chance of queue change
            if len(self.task_queue) < 10 and random.random() < 0.6:
                # Add task
                task_types = ["frontend", "backend", "testing", "documentation", "deployment"]
                priorities = ["high", "normal", "low"]
                
                task = {
                    "id": f"task_{random.randint(1000, 9999)}",
                    "type": random.choice(task_types),
                    "priority": random.choice(priorities),
                    "created_at": datetime.now().isoformat()
                }
                self.task_queue.append(task)
                
            elif len(self.task_queue) > 0 and random.random() < 0.5:
                # Remove task (completed)
                self.task_queue.pop(0)
        
        # Occasionally resolve conflicts
        if random.random() < 0.2:
            self.metrics["conflicts_resolved"] += 1
    
    def get_orchestrator_pid(self):
        """Get actual orchestrator PID if running"""
        pid_file = self.data_dir / "orchestrator.pid"
        if pid_file.exists():
            with open(pid_file) as f:
                try:
                    return int(f.read().strip())
                except:
                    pass
        return None
    
    def update_status(self):
        """Update status file"""
        # Get real orchestrator process info if available
        orchestrator_pid = self.get_orchestrator_pid()
        orchestrator_info = {}
        
        if orchestrator_pid:
            try:
                proc = psutil.Process(orchestrator_pid)
                orchestrator_info = {
                    "pid": orchestrator_pid,
                    "cpu_percent": proc.cpu_percent(interval=0.1),
                    "memory_mb": proc.memory_info().rss / 1024 / 1024,
                    "status": "running"
                }
            except:
                orchestrator_info = {"status": "not_running"}
        
        # Update metrics
        self.metrics["uptime_seconds"] = int(time.time() - self.start_time)
        
        # Create status object
        status = {
            "timestamp": datetime.now().isoformat(),
            "orchestrator": orchestrator_info,
            "instances": self.instances,
            "metrics": self.metrics,
            "queue_size": len(self.task_queue),
            "system": {
                "cpu_percent": psutil.cpu_percent(interval=0.1),
                "memory_percent": psutil.virtual_memory().percent,
                "disk_percent": psutil.disk_usage('/').percent
            }
        }
        
        # Write status file
        with open(self.status_file, 'w') as f:
            json.dump(status, f, indent=2)
        
        # Write queue file
        with open(self.queue_file, 'w') as f:
            json.dump(self.task_queue, f, indent=2)
    
    async def run(self):
        """Main update loop"""
        print("Starting status updater...")
        self.initialize_instances()
        
        while True:
            try:
                # Simulate activity
                self.simulate_activity()
                
                # Update status files
                self.update_status()
                
                # Wait before next update
                await asyncio.sleep(2)  # Update every 2 seconds
                
            except KeyboardInterrupt:
                print("\nStopping status updater...")
                break
            except Exception as e:
                print(f"Error updating status: {e}")
                await asyncio.sleep(5)

def main():
    """Main entry point"""
    updater = StatusUpdater()
    
    try:
        asyncio.run(updater.run())
    except KeyboardInterrupt:
        print("\nStatus updater stopped.")

if __name__ == "__main__":
    main()