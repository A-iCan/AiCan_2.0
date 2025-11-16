# AiCan Agent Persistence Deployment

Production-grade deployment configurations for AiCan autonomous agents with systemd and supervisor support.

## Overview

This directory contains production-ready configurations for deploying AiCan agents with:

- **High Durability**: Auto-restart on failures, graceful shutdown handling
- **Security Hardening**: Resource limits, privilege isolation, sandboxing (systemd)
- **Cost Guardrails**: Memory and CPU limits to prevent runaway costs
- **Operational Simplicity**: Easy installation, centralized logging, status monitoring

## Directory Structure

```
deploy/
├── systemd/                          # Systemd service configurations
│   ├── aican-orchestrator-daemon.service
│   └── install_systemd_service.sh
├── supervisor/                       # Supervisor configurations
│   ├── aican-orchestrator-daemon.conf
│   └── install_supervisor_config.sh
└── README.md                         # This file
```

## Quick Start

### Option 1: Systemd (Recommended for modern Linux)

```bash
# Install the service
sudo ./deploy/systemd/install_systemd_service.sh

# Start the service
sudo systemctl start aican-orchestrator-daemon

# Check status
sudo systemctl status aican-orchestrator-daemon

# View logs
sudo journalctl -u aican-orchestrator-daemon -f
```

### Option 2: Supervisor (Alternative for compatibility)

```bash
# Install supervisor first
sudo apt install supervisor  # Ubuntu/Debian
# OR
sudo yum install supervisor  # RHEL/CentOS

# Install the configuration
sudo ./deploy/supervisor/install_supervisor_config.sh

# Start the program
sudo supervisorctl start aican-orchestrator-daemon

# Check status
sudo supervisorctl status aican-orchestrator-daemon

# View logs
sudo tail -f /var/log/aican/orchestrator-daemon.log
```

## Features

### Systemd Service

The systemd service configuration provides:

- **Security Hardening (F²S² SAFE Principle)**:
  - `NoNewPrivileges=true`: Prevents privilege escalation
  - `PrivateTmp=true`: Isolated temporary directories
  - `ProtectSystem=strict`: Read-only system directories
  - `ProtectKernelTunables=true`: Kernel protection
  - `ProtectKernelModules=true`: Prevents module loading
  - `ProtectControlGroups=true`: cgroup protection

- **Resource Limits (Cost Guardrail Compliance)**:
  - `MemoryMax=2G`: Hard memory limit
  - `MemoryHigh=1.5G`: Soft memory threshold
  - `CPUQuota=200%`: CPU limit (2 cores max)
  - `TasksMax=100`: Process/thread limit

- **Durability (F²S² FAST & SCALABLE Principles)**:
  - `Restart=always`: Automatic restart on failures
  - `RestartSec=10s`: Restart delay
  - `KillMode=mixed`: Graceful shutdown with fallback

- **Logging**:
  - Centralized logging via systemd journal
  - `SyslogIdentifier` for easy log filtering

### Supervisor Configuration

The supervisor configuration provides:

- **Auto-Restart**: `autorestart=true`, `startretries=10`
- **Graceful Shutdown**: `stopsignal=TERM`, `stopwaitsecs=30`
- **Log Management**:
  - Separate stdout/stderr logs
  - Automatic log rotation (50MB max, 10 backups)
- **Process Grouping**: `aican-agents` group for managing multiple agents

## Architecture

### Agent Daemon

The daemon (`aican/agents/master_orchestrator_tu_daemon.py`) provides:

- CEO-level task orchestration
- Team Bus integration (Issue #525)
- Task queue monitoring
- Graceful shutdown on SIGTERM
- State persistence and recovery

### Deployment Flow

```
User Request
    ↓
Team Bus (GitHub Issue #525)
    ↓
CEO Task Queue (.aican/ceo_task_queue.jsonl)
    ↓
Master Orchestrator Tu Daemon
    ↓
Agent Execution (H-Series Agents)
    ↓
Result Logging & Persistence
```

## Testing

Unit tests validate configuration syntax and structure:

```bash
# Run persistence configuration tests
pytest tests/unit/test_agent_persistence_config.py -v

# Expected output:
# ✅ Systemd service file validation
# ✅ Supervisor config validation
# ✅ Security hardening checks
# ✅ Resource limit verification
# ✅ Restart policy validation
```

**Note**: These tests validate STRUCTURE and SYNTAX, not runtime behavior. Integration testing with actual systemd/supervisor execution is required for full durability validation (n ≥ 30 restart cycles, p < 0.05 per SOP v25.1).

## Monitoring

### Systemd

```bash
# Real-time logs
sudo journalctl -u aican-orchestrator-daemon -f

# Last 100 lines
sudo journalctl -u aican-orchestrator-daemon -n 100

# Since specific time
sudo journalctl -u aican-orchestrator-daemon --since "1 hour ago"

# Service status
sudo systemctl status aican-orchestrator-daemon
```

### Supervisor

```bash
# Real-time logs
sudo tail -f /var/log/aican/orchestrator-daemon.log

# Error logs
sudo tail -f /var/log/aican/orchestrator-daemon-error.log

# Status
sudo supervisorctl status aican-orchestrator-daemon

# Restart
sudo supervisorctl restart aican-orchestrator-daemon
```

## Troubleshooting

### Service Won't Start

**Systemd:**
```bash
# Check service status
sudo systemctl status aican-orchestrator-daemon

# View detailed logs
sudo journalctl -u aican-orchestrator-daemon -n 100 --no-pager

# Validate service file syntax
sudo systemd-analyze verify /etc/systemd/system/aican-orchestrator-daemon.service
```

**Supervisor:**
```bash
# Check supervisor status
sudo supervisorctl status

# View error logs
sudo tail -n 100 /var/log/aican/orchestrator-daemon-error.log

# Reload config
sudo supervisorctl reread
sudo supervisorctl update
```

### High Memory Usage

The daemon is limited to 2GB memory by default. If this is insufficient:

**Systemd:**
Edit `/etc/systemd/system/aican-orchestrator-daemon.service`:
```ini
MemoryMax=4G
MemoryHigh=3G
```

Then reload:
```bash
sudo systemctl daemon-reload
sudo systemctl restart aican-orchestrator-daemon
```

**Supervisor:**
Note: Supervisor has limited built-in resource limit support. Consider using systemd for strict resource enforcement.

### Permission Issues

Ensure the `aican` user has correct permissions:
```bash
sudo chown -R aican:aican /opt/aican/logs
sudo chown -R aican:aican /opt/aican/.aican
```

## Production Deployment Checklist

- [ ] Configure environment variables in `/etc/aican/orchestrator.env` (systemd) or supervisor config
- [ ] Set up API keys using Google Secret Manager (not in config files!)
- [ ] Configure log rotation
- [ ] Set up monitoring alerts (memory, CPU, restart count)
- [ ] Test graceful shutdown: `sudo systemctl stop aican-orchestrator-daemon`
- [ ] Test auto-restart: `sudo systemctl restart aican-orchestrator-daemon`
- [ ] Verify logs are being written correctly
- [ ] Set up firewall rules if daemon exposes network ports
- [ ] Configure backup for `.aican/` state directory

## References

- [Systemd Service Documentation](https://www.freedesktop.org/software/systemd/man/systemd.service.html)
- [Supervisor Documentation](http://supervisord.org/configuration.html)
- [F²S² Framework (Fast, Safe, Simple, Scalable)](../../CLAUDE.md)
- [SOP v25.1 Anti-Hallucination Protocol](../../CLAUDE.md)

## Support

For issues or questions:
- Team Bus: [GitHub Issue #525](https://github.com/A-iCan/AiCan_2.0/issues/525)
- Test Results: `tests/unit/test_agent_persistence_config.py`
- Daemon Source: `aican/agents/master_orchestrator_tu_daemon.py`

---

**Last Updated**: 2025-11-16
**Author**: CC (Claude Code)
**SOP Version**: v25.1
**Priority**: P1 (Persistence & Scalability)
