#!/usr/bin/env python3
"""
Terminal 3 Coordination Setup for AiCan Fly Deployment
Establishes s2 collaboration protocol between terminals
"""

import json
import time
import os
from datetime import datetime

class Terminal3Coordinator:
    def __init__(self):
        self.s2_path = "/Users/nguythe/AiCan_2.0/apps/aican-fly/.claude/s2"
        self.message_bus = f"{self.s2_path}/message_bus.jsonl"
        self.task_board = f"{self.s2_path}/task_board.json"
        self.terminal_registry = f"{self.s2_path}/terminal_registry.json"
        
    def register_terminal3(self):
        """Register Terminal 3 in the coordination system"""
        print("🚀 Registering Terminal 3 for AiCan Fly coordination...")
        
        # Update terminal registry
        registry = self.load_json_file(self.terminal_registry, {})
        registry["terminal-3"] = {
            "role": "local_cleanup_specialist",
            "capabilities": [
                "import_path_fixes",
                "local_development_cleanup",
                "process_management",
                "build_coordination"
            ],
            "status": "active",
            "last_seen": datetime.now().isoformat(),
            "priority_tasks": [
                "fix_import_paths",
                "cleanup_local_servers",
                "coordinate_rebuild"
            ]
        }
        
        with open(self.terminal_registry, 'w') as f:
            json.dump(registry, f, indent=2)
        
        print("✅ Terminal 3 registered successfully")
        
    def setup_priority_tasks_for_terminal3(self):
        """Set up high-priority tasks specifically for Terminal 3"""
        print("📋 Setting up priority tasks for Terminal 3...")
        
        tasks = self.load_json_file(self.task_board, {})
        
        # Add import path fix task
        tasks["fix_import_path_issue"] = {
            "task_id": "fix_import_path_issue",
            "description": "Fix import path in purchase/confirm/route.ts line 125",
            "assigned_to": "terminal-3",
            "role_required": "local_cleanup_specialist",
            "status": "assigned",
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
            "details": {
                "file_path": "/Users/nguythe/AiCan_2.0/apps/aican-fly/app/api/purchase/confirm/route.ts",
                "line_number": 125,
                "current_import": "../../../../src/lib/duffel-client",
                "correct_import": "../../../src/lib/duffel-client",
                "priority": 10,
                "blocking": True
            }
        }
        
        # Update cleanup task to be assigned to terminal-3
        if "cleanup_local_servers" in tasks:
            tasks["cleanup_local_servers"]["assigned_to"] = "terminal-3"
            tasks["cleanup_local_servers"]["status"] = "assigned"
            tasks["cleanup_local_servers"]["details"]["priority"] = 9
            tasks["cleanup_local_servers"]["details"]["blocking"] = True
            tasks["cleanup_local_servers"]["updated_at"] = datetime.now().isoformat()
        
        # Add rebuild coordination task
        tasks["coordinate_clean_rebuild"] = {
            "task_id": "coordinate_clean_rebuild",
            "description": "Coordinate clean rebuild of local development environment",
            "assigned_to": "terminal-3",
            "role_required": "local_cleanup_specialist",
            "status": "assigned",
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
            "details": {
                "dependencies": ["fix_import_path_issue", "cleanup_local_servers"],
                "steps": [
                    "Kill all conflicting processes",
                    "Clear build cache",
                    "Fix import paths",
                    "Clean npm install",
                    "Rebuild from clean state"
                ],
                "priority": 8,
                "coordination_required": True
            }
        }
        
        with open(self.task_board, 'w') as f:
            json.dump(tasks, f, indent=2)
        
        print("✅ Priority tasks assigned to Terminal 3")
        
    def send_coordination_message(self, message_type, content, priority=5):
        """Send coordination message to message bus"""
        message = {
            "terminal_id": "terminal-1",
            "target_terminal": "terminal-3",
            "role": "coordinator",
            "timestamp": datetime.now().isoformat(),
            "message_type": message_type,
            "content": content,
            "priority": priority
        }
        
        with open(self.message_bus, 'a') as f:
            f.write(json.dumps(message) + '\n')
    
    def create_coordination_handoff(self):
        """Create detailed handoff instructions for Terminal 3"""
        print("📝 Creating Terminal 3 handoff instructions...")
        
        handoff_content = """# TERMINAL 3 COORDINATION HANDOFF

## IMMEDIATE PRIORITY TASKS (Execute in Order):

### 1. Fix Import Path Issue (CRITICAL)
**File**: `/Users/nguythe/AiCan_2.0/apps/aican-fly/app/api/purchase/confirm/route.ts`
**Line**: 125
**Current**: `../../../../src/lib/duffel-client`
**Fix to**: `../../../src/lib/duffel-client`

**Command to execute**:
```bash
cd /Users/nguythe/AiCan_2.0/apps/aican-fly
sed -i '' 's|../../../../src/lib/duffel-client|../../../src/lib/duffel-client|g' app/api/purchase/confirm/route.ts
```

### 2. Clean Up Local Development Servers (HIGH PRIORITY)
**Problem**: Multiple conflicting processes on ports 3007, 3008
**Processes to terminate**:
- npm run dev
- next dev  
- fly/start scripts

**Commands**:
```bash
# Kill processes by port
lsof -ti:3007 | xargs kill -9 2>/dev/null || true
lsof -ti:3008 | xargs kill -9 2>/dev/null || true
lsof -ti:3000 | xargs kill -9 2>/dev/null || true
lsof -ti:3001 | xargs kill -9 2>/dev/null || true

# Kill by process name
pkill -f "npm run dev" 2>/dev/null || true
pkill -f "next dev" 2>/dev/null || true
pkill -f "fly/start" 2>/dev/null || true
```

### 3. Coordinate Clean Rebuild
**Steps**:
```bash
cd /Users/nguythe/AiCan_2.0/apps/aican-fly
rm -rf .next/
rm -rf node_modules/.cache/
npm run build:clean 2>/dev/null || npm run build
```

## COORDINATION PROTOCOL:

### Message Bus Communication
- **Location**: `/Users/nguythe/AiCan_2.0/apps/aican-fly/.claude/s2/message_bus.jsonl`
- **Format**: Append JSON messages with status updates
- **Report completion of each task**

### Status Updates Required:
1. Before starting each task
2. After completing each task  
3. Any errors or blockers encountered
4. Final handoff confirmation

### Current Production Status:
- ✅ Vercel deployment: https://aican-9a0szfo04-theanhbach-6594s-projects.vercel.app
- ✅ JWT authentication working
- ✅ Duffel API integration functional
- ⚠️ Local development needs cleanup

## SUCCESS CRITERIA:
- [ ] Import path fixed and verified
- [ ] All conflicting local processes terminated
- [ ] Clean local development environment running
- [ ] No build errors
- [ ] Coordination messages sent confirming completion

Execute tasks and report status via message bus.
"""
        
        handoff_file = f"{self.s2_path}/TERMINAL3_HANDOFF_TASKS.md"
        with open(handoff_file, 'w') as f:
            f.write(handoff_content)
        
        print(f"✅ Terminal 3 handoff created: {handoff_file}")
        
    def send_initial_coordination_messages(self):
        """Send initial coordination messages to establish communication"""
        print("📨 Sending initial coordination messages...")
        
        # Welcome message
        self.send_coordination_message(
            "terminal_handoff",
            {
                "action": "establish_coordination",
                "message": "Terminal 3 coordination established for AiCan Fly deployment",
                "priority_tasks": [
                    "fix_import_path_issue",
                    "cleanup_local_servers", 
                    "coordinate_clean_rebuild"
                ],
                "production_status": "OPERATIONAL",
                "production_url": "https://aican-9a0szfo04-theanhbach-6594s-projects.vercel.app"
            },
            priority=10
        )
        
        # Critical import path fix message
        self.send_coordination_message(
            "critical_fix_required",
            {
                "action": "fix_import_path",
                "file": "app/api/purchase/confirm/route.ts",
                "line": 125,
                "issue": "Import path has too many '../' causing module resolution failure",
                "fix": "Change ../../../../src/lib/duffel-client to ../../../src/lib/duffel-client",
                "blocking": True
            },
            priority=10
        )
        
        # Local cleanup coordination
        self.send_coordination_message(
            "cleanup_coordination",
            {
                "action": "cleanup_local_development",
                "conflicting_ports": [3007, 3008, 3000, 3001],
                "processes_to_kill": ["npm run dev", "next dev", "fly/start"],
                "rebuild_required": True,
                "coordination_with": "terminal-1"
            },
            priority=9
        )
        
        print("✅ Initial coordination messages sent")
    
    def load_json_file(self, filepath, default=None):
        """Load JSON file with error handling"""
        try:
            with open(filepath, 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return default if default is not None else {}
    
    def run_coordination_setup(self):
        """Execute complete Terminal 3 coordination setup"""
        print("🚀 Starting Terminal 3 Coordination Setup for AiCan Fly...")
        print("=" * 60)
        
        try:
            self.register_terminal3()
            self.setup_priority_tasks_for_terminal3()
            self.create_coordination_handoff()
            self.send_initial_coordination_messages()
            
            print("\n" + "=" * 60)
            print("✅ Terminal 3 Coordination Setup COMPLETE")
            print("\n📋 NEXT STEPS FOR TERMINAL 3:")
            print("1. Execute import path fix immediately")
            print("2. Clean up conflicting local processes")
            print("3. Coordinate clean rebuild")
            print("4. Report status via message bus")
            print("\n🔗 Production deployment operational at:")
            print("https://aican-9a0szfo04-theanhbach-6594s-projects.vercel.app")
            
        except Exception as e:
            print(f"❌ Error during coordination setup: {e}")
            raise

if __name__ == "__main__":
    coordinator = Terminal3Coordinator()
    coordinator.run_coordination_setup()