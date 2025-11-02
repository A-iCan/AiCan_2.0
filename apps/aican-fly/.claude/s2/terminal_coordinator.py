#!/usr/bin/env python3
"""
S2 Terminal Coordination System for AiCan Fly Development
Manages collaboration between multiple terminals working on the same project
"""

import json
import os
import time
import asyncio
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
from enum import Enum

class TerminalRole(Enum):
    PRODUCTION_VALIDATOR = "production_validator"
    LOCAL_CLEANUP = "local_cleanup" 
    COORDINATOR = "coordinator"
    TESTER = "tester"

class TaskStatus(Enum):
    AVAILABLE = "available"
    CLAIMED = "claimed"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"

@dataclass
class S2Message:
    terminal_id: str
    role: TerminalRole
    timestamp: datetime
    message_type: str
    content: Dict
    priority: int = 5

@dataclass
class TaskAssignment:
    task_id: str
    description: str
    assigned_to: str
    role_required: TerminalRole
    status: TaskStatus
    created_at: datetime
    updated_at: datetime
    details: Dict

class S2TerminalCoordinator:
    def __init__(self, terminal_id: str, role: TerminalRole):
        self.terminal_id = terminal_id
        self.role = role
        self.base_path = Path("/Users/nguythe/AiCan_2.0/apps/aican-fly/.claude/s2")
        self.base_path.mkdir(parents=True, exist_ok=True)
        
        # S2 communication files
        self.message_bus = self.base_path / "message_bus.jsonl"
        self.task_board = self.base_path / "task_board.json"
        self.terminal_registry = self.base_path / "terminal_registry.json"
        self.status_file = self.base_path / f"terminal_{terminal_id}_status.json"
        
        self.initialize()

    def initialize(self):
        """Initialize S2 coordination system"""
        # Register this terminal
        self.register_terminal()
        
        # Create initial task board if not exists
        if not self.task_board.exists():
            self.create_initial_tasks()
            
        # Start status heartbeat
        self.update_status("initialized")

    def register_terminal(self):
        """Register this terminal in the coordination system"""
        registry = self.load_json(self.terminal_registry, {})
        registry[self.terminal_id] = {
            "role": self.role.value,
            "registered_at": datetime.now().isoformat(),
            "last_heartbeat": datetime.now().isoformat(),
            "status": "active"
        }
        self.save_json(self.terminal_registry, registry)

    def create_initial_tasks(self):
        """Create initial coordination tasks for AiCan Fly development"""
        tasks = {
            "cleanup_local_servers": TaskAssignment(
                task_id="cleanup_local_servers",
                description="Clean up conflicting local development servers",
                assigned_to="",
                role_required=TerminalRole.LOCAL_CLEANUP,
                status=TaskStatus.AVAILABLE,
                created_at=datetime.now(),
                updated_at=datetime.now(),
                details={
                    "ports_to_check": [3000, 3001, 3007, 3008],
                    "processes_to_kill": ["npm run dev", "next dev", "fly/start"],
                    "priority": 8
                }
            ),
            "validate_production": TaskAssignment(
                task_id="validate_production",
                description="Test production deployment on Vercel",
                assigned_to="",
                role_required=TerminalRole.PRODUCTION_VALIDATOR,
                status=TaskStatus.AVAILABLE,
                created_at=datetime.now(),
                updated_at=datetime.now(),
                details={
                    "url": "https://aican-9a0szfo04-theanhbach-6594s-projects.vercel.app",
                    "endpoints_to_test": ["/api/flights/search", "/api/bookings", "/auth"],
                    "priority": 9
                }
            ),
            "coordinate_development": TaskAssignment(
                task_id="coordinate_development",
                description="Coordinate between terminals and prevent duplicate work",
                assigned_to="",
                role_required=TerminalRole.COORDINATOR,
                status=TaskStatus.AVAILABLE,
                created_at=datetime.now(),
                updated_at=datetime.now(),
                details={
                    "terminals_to_monitor": [],
                    "status_sync_interval": 30,
                    "priority": 7
                }
            ),
            "monitor_api_endpoints": TaskAssignment(
                task_id="monitor_api_endpoints",
                description="Continuous monitoring of API endpoints and booking flow",
                assigned_to="",
                role_required=TerminalRole.TESTER,
                status=TaskStatus.AVAILABLE,
                created_at=datetime.now(),
                updated_at=datetime.now(),
                details={
                    "endpoints": [
                        "/api/flights/search",
                        "/api/bookings/create",
                        "/api/auth/verify"
                    ],
                    "test_frequency": 60,
                    "priority": 6
                }
            )
        }
        
        # Convert dataclasses to dict for JSON serialization
        tasks_dict = {k: asdict(v) for k, v in tasks.items()}
        for task in tasks_dict.values():
            task['created_at'] = task['created_at'].isoformat()
            task['updated_at'] = task['updated_at'].isoformat()
            task['role_required'] = task['role_required'].value
            task['status'] = task['status'].value
            
        self.save_json(self.task_board, tasks_dict)

    def send_message(self, message_type: str, content: Dict, priority: int = 5):
        """Send message to S2 bus"""
        message = S2Message(
            terminal_id=self.terminal_id,
            role=self.role,
            timestamp=datetime.now(),
            message_type=message_type,
            content=content,
            priority=priority
        )
        
        # Convert to dict for JSON serialization
        message_dict = asdict(message)
        message_dict['timestamp'] = message_dict['timestamp'].isoformat()
        message_dict['role'] = message_dict['role'].value
        
        # Append to message bus
        with open(self.message_bus, 'a') as f:
            f.write(json.dumps(message_dict) + '\n')

    def receive_messages(self, since: Optional[datetime] = None) -> List[S2Message]:
        """Receive messages from S2 bus"""
        messages = []
        if not self.message_bus.exists():
            return messages
            
        with open(self.message_bus, 'r') as f:
            for line in f:
                try:
                    msg_dict = json.loads(line.strip())
                    msg_time = datetime.fromisoformat(msg_dict['timestamp'])
                    
                    if since and msg_time <= since:
                        continue
                        
                    messages.append(msg_dict)
                except Exception as e:
                    continue
                    
        return messages

    def claim_task(self, task_id: str) -> bool:
        """Claim a task for this terminal"""
        tasks = self.load_json(self.task_board, {})
        
        if task_id not in tasks:
            return False
            
        task = tasks[task_id]
        
        # Check if task is available and role matches
        if (task['status'] == TaskStatus.AVAILABLE.value and 
            task['role_required'] == self.role.value):
            
            task['assigned_to'] = self.terminal_id
            task['status'] = TaskStatus.CLAIMED.value
            task['updated_at'] = datetime.now().isoformat()
            
            self.save_json(self.task_board, tasks)
            
            # Broadcast task claim
            self.send_message("task_claimed", {
                "task_id": task_id,
                "description": task['description']
            }, priority=8)
            
            return True
            
        return False

    def update_task_status(self, task_id: str, status: TaskStatus, details: Dict = None):
        """Update task status"""
        tasks = self.load_json(self.task_board, {})
        
        if task_id in tasks and tasks[task_id]['assigned_to'] == self.terminal_id:
            tasks[task_id]['status'] = status.value
            tasks[task_id]['updated_at'] = datetime.now().isoformat()
            
            if details:
                tasks[task_id]['details'].update(details)
                
            self.save_json(self.task_board, tasks)
            
            # Broadcast status update
            self.send_message("task_status_update", {
                "task_id": task_id,
                "status": status.value,
                "details": details or {}
            }, priority=7)

    def get_my_tasks(self) -> List[Dict]:
        """Get tasks assigned to this terminal"""
        tasks = self.load_json(self.task_board, {})
        return [task for task in tasks.values() 
                if task['assigned_to'] == self.terminal_id]

    def get_available_tasks(self) -> List[Dict]:
        """Get tasks available for this terminal's role"""
        tasks = self.load_json(self.task_board, {})
        return [task for task in tasks.values() 
                if (task['status'] == TaskStatus.AVAILABLE.value and 
                    task['role_required'] == self.role.value)]

    def update_status(self, status: str, details: Dict = None):
        """Update terminal status"""
        status_data = {
            "terminal_id": self.terminal_id,
            "role": self.role.value,
            "status": status,
            "last_update": datetime.now().isoformat(),
            "details": details or {}
        }
        
        self.save_json(self.status_file, status_data)
        
        # Update registry heartbeat
        registry = self.load_json(self.terminal_registry, {})
        if self.terminal_id in registry:
            registry[self.terminal_id]["last_heartbeat"] = datetime.now().isoformat()
            registry[self.terminal_id]["status"] = status
            self.save_json(self.terminal_registry, registry)

    def get_terminal_status(self) -> Dict:
        """Get status of all terminals"""
        return self.load_json(self.terminal_registry, {})

    def load_json(self, filepath: Path, default=None):
        """Safely load JSON file"""
        try:
            if filepath.exists():
                with open(filepath, 'r') as f:
                    return json.load(f)
        except Exception:
            pass
        return default or {}

    def save_json(self, filepath: Path, data):
        """Safely save JSON file"""
        try:
            with open(filepath, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Error saving {filepath}: {e}")

    async def start_coordination_loop(self):
        """Start the coordination loop"""
        print(f"🚀 S2 Terminal Coordinator started - Role: {self.role.value}")
        print(f"📍 Terminal ID: {self.terminal_id}")
        
        last_message_check = datetime.now()
        
        while True:
            try:
                # Check for new messages
                new_messages = self.receive_messages(since=last_message_check)
                for message in new_messages:
                    await self.handle_message(message)
                
                last_message_check = datetime.now()
                
                # Check for available tasks
                available_tasks = self.get_available_tasks()
                if available_tasks:
                    # Claim the highest priority task
                    task = max(available_tasks, key=lambda t: t['details'].get('priority', 0))
                    if self.claim_task(task['task_id']):
                        print(f"📋 Claimed task: {task['description']}")
                        await self.execute_task(task)
                
                # Update heartbeat
                self.update_status("active", {
                    "last_loop": datetime.now().isoformat(),
                    "available_tasks": len(available_tasks)
                })
                
                await asyncio.sleep(5)  # Check every 5 seconds
                
            except Exception as e:
                print(f"❌ Error in coordination loop: {e}")
                await asyncio.sleep(10)

    async def handle_message(self, message: Dict):
        """Handle incoming S2 messages"""
        msg_type = message.get('message_type')
        content = message.get('content', {})
        sender = message.get('terminal_id')
        
        if sender == self.terminal_id:
            return  # Ignore own messages
            
        print(f"📨 Received {msg_type} from {sender}: {content}")
        
        # Handle different message types
        if msg_type == "task_claimed":
            print(f"ℹ️  Task claimed by {sender}: {content.get('description')}")
        elif msg_type == "task_status_update":
            print(f"📊 Task {content.get('task_id')} updated to: {content.get('status')}")
        elif msg_type == "coordination_request":
            await self.handle_coordination_request(content, sender)

    async def execute_task(self, task: Dict):
        """Execute a claimed task based on terminal role"""
        task_id = task['task_id']
        self.update_task_status(task_id, TaskStatus.IN_PROGRESS)
        
        try:
            if self.role == TerminalRole.LOCAL_CLEANUP:
                await self.execute_cleanup_task(task)
            elif self.role == TerminalRole.PRODUCTION_VALIDATOR:
                await self.execute_validation_task(task)
            elif self.role == TerminalRole.COORDINATOR:
                await self.execute_coordination_task(task)
            elif self.role == TerminalRole.TESTER:
                await self.execute_testing_task(task)
                
            self.update_task_status(task_id, TaskStatus.COMPLETED)
            print(f"✅ Completed task: {task['description']}")
            
        except Exception as e:
            print(f"❌ Task failed: {e}")
            self.update_task_status(task_id, TaskStatus.FAILED, {"error": str(e)})

    async def execute_cleanup_task(self, task: Dict):
        """Execute local cleanup tasks"""
        print("🧹 Starting local cleanup...")
        details = task.get('details', {})
        
        # Check and kill conflicting processes
        import subprocess
        
        # Check running processes
        result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
        lines = result.stdout.split('\n')
        
        fly_processes = [line for line in lines if 'fly/start' in line or 'npm run dev' in line]
        
        print(f"📋 Found {len(fly_processes)} processes to clean up")
        
        # Send status update
        self.send_message("cleanup_status", {
            "processes_found": len(fly_processes),
            "action": "cleanup_in_progress"
        })

    async def execute_validation_task(self, task: Dict):
        """Execute production validation tasks"""
        print("🔍 Starting production validation...")
        details = task.get('details', {})
        
        # Test production URL
        import aiohttp
        
        url = details.get('url')
        if url:
            async with aiohttp.ClientSession() as session:
                try:
                    async with session.get(url) as response:
                        status = response.status
                        print(f"🌐 Production URL status: {status}")
                        
                        self.send_message("validation_result", {
                            "url": url,
                            "status": status,
                            "success": status == 200
                        })
                except Exception as e:
                    print(f"❌ Production validation failed: {e}")

    async def execute_coordination_task(self, task: Dict):
        """Execute coordination tasks"""
        print("🎯 Starting coordination...")
        
        # Monitor other terminals
        terminals = self.get_terminal_status()
        active_terminals = {k: v for k, v in terminals.items() 
                           if v.get('status') == 'active'}
        
        print(f"📊 Active terminals: {len(active_terminals)}")
        
        self.send_message("coordination_status", {
            "active_terminals": len(active_terminals),
            "terminal_roles": {k: v.get('role') for k, v in active_terminals.items()}
        })

    async def execute_testing_task(self, task: Dict):
        """Execute testing tasks"""
        print("🧪 Starting API testing...")
        # Implement API testing logic here
        pass

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python terminal_coordinator.py <terminal_id> [role]")
        print("Roles: production_validator, local_cleanup, coordinator, tester")
        sys.exit(1)
    
    terminal_id = sys.argv[1]
    role_str = sys.argv[2] if len(sys.argv) > 2 else "coordinator"
    
    try:
        role = TerminalRole(role_str)
    except ValueError:
        print(f"Invalid role: {role_str}")
        print("Valid roles:", [r.value for r in TerminalRole])
        sys.exit(1)
    
    coordinator = S2TerminalCoordinator(terminal_id, role)
    
    try:
        asyncio.run(coordinator.start_coordination_loop())
    except KeyboardInterrupt:
        print("\n🛑 S2 Coordinator stopped")
        coordinator.update_status("stopped")