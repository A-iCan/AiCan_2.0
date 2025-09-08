# 🚀 AiCan Dev Platform - Enterprise Startup Guide

## Overview
Complete hands-free macOS terminal startup with automatic tmuxinator cockpit, PM2-managed services, and Synergy integration following Google/AWS/Microsoft enterprise standards.

## What Automatically Launches

### 1. Terminal Startup Flow
```mermaid
flowchart LR
    Terminal["New Terminal Window"] --> zshrc["~/.zshrc"]
    zshrc --> tmuxinator["tmuxinator start aican-synergy-cockpit"]
    tmuxinator --> cockpit["Tmux Cockpit with Synergy"]
    launchd["macOS launchd"] --> pm2["PM2 Daemon Restart"]
    cockpit --> monitoring["Live Monitoring Dashboard"]
```

### 2. Auto-Started Components
- **tmuxinator cockpit** - Centralized monitoring control panel
- **PM2-managed services** - Auto-resurrect on login via launchd
- **Synergy Hub & Agents** - Visible in dedicated tmux panes
- **Resource monitoring** - CPU/GPU/Memory tracking
- **Agent health checks** - Continuous service validation

## Setup Instructions

### 1. Enable PM2 Auto-Startup (One-time Setup)
```bash
cd /Users/nguythe/AiCan_2.0/aican-dev
./platform/scripts/pm2-enable-startup-macos.sh
```

### 2. Install tmuxinator (if not already installed)
```bash
gem install tmuxinator
```

### 3. Verify Configuration Files
- ✅ `~/.zshrc` - Auto-start configuration added
- ✅ `.tmuxinator.yml` - Synergy cockpit configuration
- ✅ `platform/scripts/synergy_agents.json` - PM2 ecosystem config

## Automatic Terminal Startup

### What Happens When You Open a New Terminal:
1. **Zsh** reads `~/.zshrc`
2. **If not in tmux** (`$TMUX` empty), `tmuxinator start aican-synergy-cockpit` runs
3. **Cockpit launches** with Synergy, app logs, PM2 agents visible
4. **PM2 processes** auto-restart thanks to launchd setup at system login

### Terminal Windows Layout
```
Window 1: platform
├── Pane 1: AiCan Platform Hub Monitor
├── Pane 2: AiCan Fly Application Monitor
├── Pane 3: Synergy Hub Monitor
├── Pane 4: Synergy Collab Monitor
├── Pane 5: Synergy Sidecars Monitor
└── Pane 6: Resource Monitor (GPU/CPU/Memory)

Window 2: agents
├── Pane 1: Agent Development Environment
└── Pane 2: Agent Health Monitor

Window 3: analytics
├── Pane 1: Performance Analytics Dashboard
└── Pane 2: ML Task Scheduler

Window 4: synergy_logs
├── Pane 1: Synergy Hub Logs
├── Pane 2: Synergy Collab Logs
└── Pane 3: Synergy Sidecar Logs
```

## PM2 Enterprise Configuration

### Services Managed by PM2:
- **AiCan Agents** (ports 8101-8106)
  - code-quality-researcher
  - workflow-manager
  - general-purpose
  - email-triage-assessor
  - notion-integration

- **Synergy System** (ports 8201-8204)
  - aican-hub
  - aican-collab
  - aican-sidecar-1
  - aican-sidecar-2

### macOS Optimizations Applied:
- **ProcessType: Interactive** - Prevents resource throttling
- **PATH optimization** - Handles spaces in paths properly
- **launchd integration** - Native macOS service management
- **Auto-restart** - Max 10 restarts, 10s minimum uptime

## Commands Reference

### Quick Access
```bash
# Enter existing cockpit
tmux attach -t aican-synergy-cockpit

# Kill and restart cockpit
tmux kill-session -t aican-synergy-cockpit
tmuxinator start aican-synergy-cockpit

# Check PM2 status
pm2 list
pm2 status

# View logs
pm2 logs aican-hub
pm2 logs aican-collab
```

### Troubleshooting
```bash
# If tmuxinator fails
bash platform/scripts/tmux-optimize.sh

# If PM2 not starting
pm2 resurrect
launchctl list | grep pm2

# Reset PM2 startup
pm2 unstartup
./platform/scripts/pm2-enable-startup-macos.sh
```

## File Locations

### Configuration Files
- `~/.zshrc` - Auto-start configuration
- `.tmuxinator.yml` - Cockpit layout definition
- `platform/scripts/synergy_agents.json` - PM2 ecosystem config
- `~/Library/LaunchAgents/pm2.$USER.plist` - macOS service config

### Scripts
- `platform/scripts/pm2-enable-startup-macos.sh` - PM2 setup
- `platform/scripts/tmux-optimize.sh` - Manual tmux launcher
- `platform/automation/task_scheduler.py` - ML task scheduler
- `platform/scripts/performance_monitor.py` - Performance analytics

### Logs
- `logs/synergy-*.log` - Synergy system logs
- `~/.aioke_sessions/` - GPS tracking logs
- PM2 logs via `pm2 logs [process-name]`

## Enterprise Features

### 1. Zero-Downtime Operation
- Automatic process resurrection
- Health monitoring with restart on failure
- Resource-aware task scheduling
- Circuit breaker patterns

### 2. Observability
- Real-time performance monitoring
- Structured logging with timestamps
- GPS session tracking with anomaly detection
- Multi-layer monitoring (logs, metrics, traces)

### 3. Scalability
- Horizontal process scaling via PM2
- Resource threshold monitoring
- Intelligent queue management
- Load balancing across instances

### 4. Security
- Process isolation via PM2
- Resource limits and monitoring
- Anomaly detection in GPS system
- Secure key management

## Testing the Setup

### 1. Test Auto-Startup
```bash
# Open new terminal window (should auto-start cockpit)
⌘+T

# Or test manually
source ~/.zshrc
```

### 2. Test PM2 Resurrection
```bash
# Reboot system and verify processes restart
sudo reboot now
# After reboot: pm2 list (should show processes)
```

### 3. Test Synergy Integration
```bash
# Check Synergy logs are visible in cockpit
tmux attach -t aican-synergy-cockpit
# Navigate to synergy_logs window (Ctrl+B, 4)
```

## Performance Benefits

### Before Integration:
- Manual process management
- Scattered monitoring across terminals
- No automatic startup
- Limited observability

### After Integration:
- **100% hands-free startup**
- **Centralized monitoring dashboard**
- **Automatic service resurrection**
- **Real-time performance tracking**
- **Enterprise-grade reliability**

## Support

### Common Issues:
1. **tmuxinator not found** - Install with `gem install tmuxinator`
2. **PM2 processes not starting** - Run PM2 setup script
3. **Cockpit layout broken** - Check .tmuxinator.yml syntax
4. **Resource monitoring empty** - Verify system tools available

### Debugging:
```bash
# Check tmuxinator config
tmuxinator doctor

# Verify PM2 startup
pm2 startup
pm2 list

# Test Synergy endpoints
curl -s http://localhost:8201/health
curl -s http://localhost:8202/health
```

---

## TL;DR

**One-time setup:**
1. Run `./platform/scripts/pm2-enable-startup-macos.sh`
2. Install tmuxinator: `gem install tmuxinator`
3. Restart terminal

**Result:**
- Every new terminal auto-launches comprehensive monitoring cockpit
- All services auto-start on macOS login
- Zero manual intervention required
- Enterprise-grade reliability and observability

**Experience:** Seamless DevOps powerhouse with full control from the moment you open a terminal window.
