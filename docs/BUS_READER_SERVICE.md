# Bus Reader Service - CPP Loop with Closed-Loop Communication

**Service Name:** `com.aican.bus-reader`  
**Platform:** macOS (launchd)  
**Status:** ✅ Running  
**Agent:** CU1  
**Poll Interval:** 30 seconds

---

## Service Management

### Start Service
```bash
launchctl load ~/Library/LaunchAgents/com.aican.bus-reader.plist
```

### Stop Service
```bash
launchctl unload ~/Library/LaunchAgents/com.aican.bus-reader.plist
```

### Restart Service
```bash
launchctl unload ~/Library/LaunchAgents/com.aican.bus-reader.plist
launchctl load ~/Library/LaunchAgents/com.aican.bus-reader.plist
```

### Check Status
```bash
launchctl list | grep bus-reader
```

### View Logs
```bash
# Standard output
tail -f /Users/nguythe/DevAge/logs/bus-reader.log

# Error output
tail -f /Users/nguythe/DevAge/logs/bus-reader.error.log
```

---

## CPP Loop Structure

**Coordination Pattern Protocol (CPP v24.1) with Closed-Loop Communication:**

```
PHASE 1: READ    → Read all unread messages from Team Bus (Issue #525)
PHASE 2: ACK     → Acknowledge messages addressed to this agent
PHASE 3: EXECUTE → Perform delegated tasks
PHASE 7: STATUS  → Post execution status
PHASE 5: RE-READ → Immediately check for new messages (CLOSED-LOOP)
LOOP             → Repeat continuously
```

**Key Feature:** PHASE 5 RE-READ ensures no messages are missed, even if they arrive during execution.

---

## Configuration

**Service File:** `scripts/com.aican.bus-reader.plist`  
**Script:** `scripts/bus_command.py`  
**Working Directory:** `/Users/nguythe/DevAge`

**Environment Variables:**
- `TEAM_BUS_ISSUE=525`
- `TEAM_BUS_REPO=A-iCan/AiCan_2.0`
- `BUS_FILE=/Users/nguythe/DevAge/bus/message_bus.jsonl`

**Auto-Start:** Enabled (`RunAtLoad=true`)  
**Auto-Restart:** Enabled (`KeepAlive=true`)

---

## Troubleshooting

### Service Not Starting
1. Check logs: `tail -f logs/bus-reader.error.log`
2. Verify Python path: `which python3`
3. Check file permissions: `ls -la scripts/bus_command.py`
4. Test manually: `python3 scripts/bus_command.py --agent CU1 --interval 30`

### Service Stopped Unexpectedly
- Service will auto-restart (KeepAlive=true)
- Check error logs for root cause
- Verify GitHub token is configured: `gh auth status`

### Messages Not Being Processed
1. Verify service is running: `launchctl list | grep bus-reader`
2. Check logs for ACK/STATUS messages
3. Verify agent name matches in Team Bus messages
4. Check correlation IDs aren't being duplicated

---

## Manual Testing

**Run Once (No Loop):**
```bash
python3 scripts/bus_command.py --agent CU1 --once
```

**Run with Custom Interval:**
```bash
python3 scripts/bus_command.py --agent CU1 --interval 60
```

---

**Last Updated:** 2025-11-07T21:47:00Z  
**SOP Version:** v24.1  
**Status:** ✅ Deployed and Running

