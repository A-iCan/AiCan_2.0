# 🚀 PM2 Enterprise Startup Configuration

## 📋 Overview

**Objective**: Configure PM2 to automatically start AiCan Dev Platform processes after system reboot, ensuring 99.9% uptime and enterprise-grade resilience.

**Why It Matters**: Following Google/AWS/Microsoft patterns for service durability and automatic recovery.

---

## 🔧 Quick Setup

### **One-Command Configuration**
```bash
./platform/scripts/pm2-enable-startup.sh
```

This script automatically:
- Generates OS-specific startup configuration
- Saves current process list for resurrection
- Applies macOS optimizations (ProcessType: Interactive)
- Creates verification tools for post-reboot testing

---

## 📊 Enterprise Benefits

### **Uptime & Reliability**
- ✅ **Automatic Recovery**: All processes restart after system reboot
- ✅ **Zero Downtime**: Services resume without manual intervention
- ✅ **Process Resurrection**: PM2 remembers exact process configurations
- ✅ **Resource Optimization**: macOS performance throttling bypassed

### **Operational Excellence**
- 🔍 **Monitoring Integration**: Full logging and verification tools
- 🛡️ **Enterprise Standards**: Mirrors production infrastructure patterns
- 📈 **Scalability**: Ready for multi-server deployment
- 🔄 **Self-Healing**: Automatic restart on process failures

---

## 🖥️ Platform-Specific Features

### **macOS Optimizations**
- **ProcessType: Interactive** added to launchd plist
- **Resource Throttling Bypass** for full CPU/GPU access
- **PATH Resolution** handles complex environment variables
- **Launch Agent Integration** with system services

### **Linux Compatibility**
- **systemd Integration** for modern Linux distributions
- **Service Management** through standard system tools
- **User Session** and system-wide startup options
- **Resource Control** via systemd unit files

---

## 🧪 Testing & Verification

### **Reboot Test Protocol**
```bash
# 1. Configure startup
./platform/scripts/pm2-enable-startup.sh

# 2. Test with reboot
sudo reboot now

# 3. After reboot, verify
./platform/scripts/verify-startup.sh

# 4. Check individual agents
curl http://localhost:8101/health  # Code Quality Researcher
curl http://localhost:8102/health  # Workflow Manager
curl http://localhost:8104/health  # General Purpose Agent
```

### **Monitoring Commands**
```bash
pm2 list                    # View all processes
pm2 logs                    # Stream all logs
pm2 logs agent-name         # Specific agent logs
pm2 restart all             # Restart all processes
pm2 save                    # Save current configuration
```

---

## 🔍 Troubleshooting Guide

### **Common Issues & Solutions**

**Issue**: PM2 processes don't start after reboot
**Solution**:
```bash
# Check if startup is configured
pm2 startup

# Re-run the generated command with sudo
sudo [generated command]

# Save process list again
pm2 save
```

**Issue**: macOS resource throttling (slow performance)
**Solution**:
```bash
# Verify ProcessType in plist
grep -A1 ProcessType ~/Library/LaunchAgents/pm2.*.plist

# Should show: <string>Interactive</string>
```

**Issue**: PATH issues on startup
**Solution**:
```bash
# Use explicit PATH in startup command
sudo env PATH="$PATH:/usr/local/bin" pm2 startup launchd -u $USER --hp $HOME
```

---

## 📈 Monitoring Dashboard Integration

### **System Metrics to Track**
| Metric | Target | Alert Threshold |
|--------|--------|-----------------|
| Process Uptime | >99.9% | <95% |
| Restart Frequency | <1/day | >5/day |
| Memory Usage | <500MB | >1GB |
| CPU Usage | <20% | >50% |
| Response Time | <200ms | >1000ms |

### **Alert Configuration**
```javascript
// PM2 ecosystem file with monitoring
module.exports = {
  apps: [{
    name: 'aican-agents',
    script: './start-agents.js',
    instances: 1,
    exec_mode: 'fork',
    watch: false,
    max_memory_restart: '500M',
    error_file: './logs/err.log',
    out_file: './logs/out.log',
    log_file: './logs/combined.log',
    time: true
  }]
}
```

---

## 🏢 Enterprise Integration Patterns

### **Multi-Environment Setup**
```bash
# Development
pm2 start ecosystem.dev.config.js

# Staging
pm2 start ecosystem.staging.config.js

# Production
pm2 start ecosystem.prod.config.js
```

### **CI/CD Integration**
```yaml
# GitHub Actions example
- name: Deploy with PM2 Startup
  run: |
    npm install -g pm2
    pm2 start ecosystem.config.js
    pm2 startup
    sudo env PATH=$PATH:/usr/bin pm2 startup systemd -u $USER --hp $HOME
    pm2 save
```

### **Health Check Endpoints**
```bash
# Automated health monitoring
curl -f http://localhost:8101/health || alert_ops_team
curl -f http://localhost:8102/health || alert_ops_team
curl -f http://localhost:8104/health || alert_ops_team
```

---

## 💡 Best Practices

### **Configuration Management**
- ✅ Use ecosystem files for consistent deployments
- ✅ Version control PM2 configurations
- ✅ Test startup configuration in staging first
- ✅ Monitor restart patterns and optimize accordingly

### **Security Considerations**
- 🔒 Run with minimal required privileges
- 🔒 Secure log file permissions
- 🔒 Use environment-specific configurations
- 🔒 Regular security updates for PM2

### **Performance Optimization**
- ⚡ Set appropriate memory limits
- ⚡ Configure log rotation to prevent disk issues
- ⚡ Use clustering for CPU-intensive processes
- ⚡ Monitor and tune based on actual usage patterns

---

## 🔗 Related Documentation

- **Resource Monitoring**: `/NOTION_SMART_BLOCKS.md`
- **Agent Architecture**: `/platform/agents/README.md`
- **ML Optimization**: `/platform/automation/README.md`
- **tmux Cockpit**: `/platform/scripts/tmux-optimize.sh`

---

## 📞 Support & Escalation

### **Self-Service Diagnostics**
1. Check PM2 status: `pm2 list`
2. Review logs: `pm2 logs --lines 50`
3. Test health endpoints manually
4. Run verification script: `./platform/scripts/verify-startup.sh`

### **Escalation Triggers**
- Multiple process failures (>3 in 1 hour)
- System resource exhaustion (>90% memory/CPU)
- Health check failures (>5 minute outage)
- Startup configuration corruption

---

*Enterprise-ready process management with automatic recovery and 99.9% uptime target*
*Optimized for AiCan Dev Platform autonomous agents and ML workflows*
