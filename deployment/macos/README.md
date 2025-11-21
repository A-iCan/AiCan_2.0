# macOS Agent Deployment Guide

**Platform:** macOS (Darwin)  
**Process Manager:** Manual daemon management with PID files  
**Alternative:** Launchd (see below)

---

## Quick Start

### Start Persistent Agents

```bash
./deployment/macos/start_persistent_agents.sh
```

This will start:
- **Master TAA Agent** (lead processing)
- **Master Tu Orchestrator** (CEO-level tasks)

### Check Status

```bash
./deployment/macos/status_persistent_agents.sh
```

### Stop Agents

```bash
./deployment/macos/stop_persistent_agents.sh
```

---

## Manual Process Management

### Start Individual Agents

```bash
# Master TAA Agent
python3 aican/agents/master_taa_daemon.py --daemon &

# Master Tu Orchestrator
python3 aican/agents/master_orchestrator_tu_daemon.py --daemon &
```

### Check Running Processes

```bash
ps aux | grep -E "taa_daemon|tu_daemon"
```

### View Logs

```bash
tail -f logs/taa_daemon.log
tail -f logs/tu_orchestrator_daemon.log
```

---

## Launchd (Native macOS Process Manager)

For production deployments on macOS, consider using Launchd (macOS native process manager).

### Create Launchd Plist Files

**Location:** `~/Library/LaunchAgents/` (user) or `/Library/LaunchAgents/` (system)

**Example:** `com.aican.taa-agent.plist`

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.aican.taa-agent</string>
    <key>ProgramArguments</key>
    <array>
        <string>/usr/bin/python3</string>
        <string>/path/to/AiCan_2.0/aican/agents/master_taa_daemon.py</string>
        <string>--daemon</string>
    </array>
    <key>WorkingDirectory</key>
    <string>/path/to/AiCan_2.0</string>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>/path/to/AiCan_2.0/logs/taa_daemon.log</string>
    <key>StandardErrorPath</key>
    <string>/path/to/AiCan_2.0/logs/taa_daemon.error.log</string>
</dict>
</plist>
```

### Load Launchd Service

```bash
launchctl load ~/Library/LaunchAgents/com.aican.taa-agent.plist
launchctl start com.aican.taa-agent
```

### Check Status

```bash
launchctl list | grep aican
```

### Unload Service

```bash
launchctl unload ~/Library/LaunchAgents/com.aican.taa-agent.plist
```

---

## Docker (Alternative)

If Docker Desktop is installed, you can use Supervisor:

```bash
# Build and run with Supervisor
docker build -f deployment/docker/Dockerfile.persistence -t aican-agents .
docker run -d --name aican-agents aican-agents
```

---

## Troubleshooting

### Agents Not Starting

1. Check Python version:
   ```bash
   python3 --version  # Should be 3.10+
   ```

2. Check dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Check logs:
   ```bash
   tail -f logs/taa_daemon.log
   ```

### Agents Stopping Unexpectedly

1. Check for errors in logs
2. Verify PID files are not stale
3. Check system resources (memory, CPU)

### Port Conflicts

If agents use ports, check for conflicts:
```bash
lsof -i :8080  # Example port
```

---

## Notes

- **macOS Limitations:** No systemd (Linux-only)
- **Recommended:** Use Launchd for production, manual scripts for development
- **Persistence:** Agents will stop on logout unless using Launchd or screen/tmux
- **Auto-restart:** Launchd provides KeepAlive, manual scripts require monitoring

---

**Last Updated:** 2025-11-18  
**SOP Version:** v25.1
