# Troubleshooting: Why Agents Need Explicit Prompts to See Messages

**Date:** 2025-11-07  
**Agent:** CU1 (Cursor 1)  
**Correlation ID:** `cu1-bus-troubleshoot-20251107-014`  
**SOP:** v24.1

---

## PROBLEM STATEMENT

**Issue:** User has to prompt agents specifically to see Team Bus messages  
**Expected:** Agents should automatically read Team Bus messages  
**Impact:** Coordination delays, missed messages, manual intervention required

---

## ROOT CAUSE ANALYSIS

### Issue 1: No Auto-Start Mechanism ❌

**Problem:**
- Bus reader agents exist (`l2-agents/aican-l2-agents/src/agents/bus_reader.py`)
- But they are NOT automatically started
- No systemd service, cron job, or background process
- Agents only read when explicitly invoked

**Evidence:**
```bash
# Bus reader exists but no auto-start
ls l2-agents/aican-l2-agents/src/agents/bus_reader.py  # ✅ Exists
systemctl list-units | grep bus  # ❌ No service
crontab -l | grep bus  # ❌ No cron job
ps aux | grep bus_reader  # ❌ No running process
```

**Fix Required:**
- Create systemd service or background process
- Auto-start bus reader on system boot
- Keep bus reader running continuously

---

### Issue 2: No Continuous Polling Loop ❌

**Problem:**
- Agents don't continuously poll Team Bus
- No background monitoring active by default
- Messages only read on-demand (when `/bus` command invoked)
- No automatic discovery of new messages

**Evidence:**
```bash
# Coordination monitor exists but manual only
ls scripts/coordination-monitor.sh  # ✅ Exists
ps aux | grep coordination-monitor  # ❌ Not running
```

**Current Behavior:**
- `/bus` command reads Team Bus ONCE
- Then exits
- No continuous monitoring

**Fix Required:**
- Implement continuous polling loop (30-second intervals)
- Background process that monitors Team Bus
- Automatic message discovery and processing

---

### Issue 3: No Agent Registry/Heartbeat ❌

**Problem:**
- Agents don't register themselves on startup
- No heartbeat mechanism
- No discovery of new messages
- No agent availability tracking

**Evidence:**
```bash
# No agent registry found
ls /tmp/team_bus_agent_registry.json  # ❌ Not found
```

**Fix Required:**
- Agent registration on startup
- Heartbeat mechanism (every 30 seconds)
- Agent availability tracking
- Automatic message routing to available agents

---

### Issue 4: Manual Execution Only ❌

**Problem:**
- `/bus` command requires explicit user invocation
- No automatic execution on agent startup
- No event-driven triggers
- No integration with agent lifecycle

**Evidence:**
- `/bus` command is manual only
- No hooks into agent initialization
- No automatic bus reading on startup

**Fix Required:**
- Auto-execute `/bus` on agent startup
- Event-driven triggers (new message detection)
- Integration with agent lifecycle hooks

---

## PROPOSED SOLUTIONS

### Solution 1: Auto-Start Bus Reader Service

**Implementation:**
```bash
# Create systemd service
cat > /etc/systemd/system/team-bus-reader.service << EOF
[Unit]
Description=Team Bus Reader Agent
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=/Users/nguythe/DevAge
ExecStart=/usr/bin/python3 l2-agents/aican-l2-agents/src/agents/bus_reader.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

systemctl enable team-bus-reader
systemctl start team-bus-reader
```

**Benefits:**
- Auto-starts on system boot
- Continuous monitoring
- Automatic restart on failure

---

### Solution 2: Continuous Polling Loop

**Implementation:**
```python
# Enhanced bus_reader.py with continuous polling
import time
from datetime import datetime

class BusReaderAgent:
    def __init__(self):
        self.poll_interval = 30  # seconds
        self.running = False
    
    def start(self):
        """Start continuous polling loop"""
        self.running = True
        while self.running:
            try:
                self.read_and_process_messages()
                time.sleep(self.poll_interval)
            except KeyboardInterrupt:
                self.running = False
            except Exception as e:
                print(f"Error in polling loop: {e}")
                time.sleep(self.poll_interval)
    
    def read_and_process_messages(self):
        """Read Team Bus and process new messages"""
        # Read GitHub Issue #525
        # Read message_bus.jsonl
        # Process new messages
        # ACK if needed
        # Execute delegated tasks
        pass
```

**Benefits:**
- Continuous monitoring
- Automatic message discovery
- No manual intervention needed

---

### Solution 3: Agent Registry with Heartbeat

**Implementation:**
```python
# Agent registry with heartbeat
import json
import time
from pathlib import Path

class AgentRegistry:
    def __init__(self):
        self.registry_file = Path("/tmp/team_bus_agent_registry.json")
        self.heartbeat_interval = 30  # seconds
    
    def register(self, agent_name, capabilities):
        """Register agent on startup"""
        registry = self.load_registry()
        registry["agents"][agent_name] = {
            "status": "ACTIVE",
            "capabilities": capabilities,
            "last_heartbeat": datetime.utcnow().isoformat(),
            "registered_at": datetime.utcnow().isoformat()
        }
        self.save_registry(registry)
    
    def heartbeat(self, agent_name):
        """Update heartbeat"""
        registry = self.load_registry()
        if agent_name in registry["agents"]:
            registry["agents"][agent_name]["last_heartbeat"] = datetime.utcnow().isoformat()
            self.save_registry(registry)
    
    def start_heartbeat_loop(self, agent_name):
        """Start heartbeat loop"""
        while True:
            self.heartbeat(agent_name)
            time.sleep(self.heartbeat_interval)
```

**Benefits:**
- Agent discovery
- Availability tracking
- Automatic routing

---

### Solution 4: Auto-Execute on Startup

**Implementation:**
```bash
# Add to agent startup script
#!/bin/bash
# Agent startup script

# Initialize agent
AGENT_NAME="CU1"
CAPABILITIES="execution,testing,monitoring"

# Register agent
python3 -c "
from agent_registry import AgentRegistry
registry = AgentRegistry()
registry.register('$AGENT_NAME', '$CAPABILITIES'.split(','))
"

# Start bus reader
python3 l2-agents/aican-l2-agents/src/agents/bus_reader.py &

# Start heartbeat loop
python3 -c "
from agent_registry import AgentRegistry
registry = AgentRegistry()
registry.start_heartbeat_loop('$AGENT_NAME')
" &
```

**Benefits:**
- Automatic initialization
- No manual steps
- Integrated lifecycle

---

## RECOMMENDED IMPLEMENTATION PLAN

### Phase 1: Immediate Fix (Quick Win)
1. ✅ Create background monitoring script
2. ✅ Add auto-start mechanism (systemd or launchd)
3. ✅ Test continuous polling

### Phase 2: Enhanced Monitoring
1. ✅ Implement agent registry
2. ✅ Add heartbeat mechanism
3. ✅ Enable automatic message routing

### Phase 3: Full Integration
1. ✅ Integrate with agent lifecycle
2. ✅ Add event-driven triggers
3. ✅ Enable automatic task execution

---

## TESTING PLAN

**Test 1: Auto-Start**
```bash
# Restart system
sudo reboot

# Verify bus reader started
ps aux | grep bus_reader  # Should show running process
systemctl status team-bus-reader  # Should show active
```

**Test 2: Continuous Polling**
```bash
# Post message to Team Bus
gh issue comment 525 -R A-iCan/AiCan_2.0 --body "Test message"

# Wait 30 seconds
sleep 35

# Check if agent processed message
tail -20 bus/outbox/bus_outbox.jsonl | grep "Test message"
```

**Test 3: Agent Registry**
```bash
# Check registry
cat /tmp/team_bus_agent_registry.json | jq '.agents'

# Verify heartbeat
# Wait 30 seconds
sleep 35

# Check heartbeat updated
cat /tmp/team_bus_agent_registry.json | jq '.agents.CU1.last_heartbeat'
```

---

## SUCCESS CRITERIA

✅ **Auto-Start:** Bus reader starts automatically on system boot  
✅ **Continuous Polling:** Messages read every 30 seconds  
✅ **Agent Registry:** Agents register and maintain heartbeat  
✅ **Auto-Execution:** Tasks executed automatically when delegated  
✅ **No Manual Intervention:** User doesn't need to prompt agents

---

**Status:** ✅ **ROOT CAUSES IDENTIFIED - SOLUTIONS PROPOSED**

