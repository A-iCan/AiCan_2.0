# Quick Start Guide - AiCan Agent Monitoring

**5-Minute Setup for Production Monitoring**

---

## Prerequisites

- All AiCan agents running
- Python 3.9+ installed
- Required packages: `psutil`, `requests`

```bash
pip3 install psutil requests
```

---

## Step 1: Start Monitoring (30 seconds)

```bash
cd /Users/nguythe/DevAge/s23g/monitoring
python3 start_monitoring.py
```

**Expected Output:**
```
======================================================================
AiCan Agent Monitoring System - Startup
======================================================================

✓ email_learning_loop       Port 9101  PID 79153
✓ scientist_agent           Port 9102  PID 68710
✓ email_triage_assessor     Port 9103  PID 68536
✓ watchdog_agent            Port 9104  PID 64213
✓ agent_monitor_guardian    Port 9105  PID N/A
✓ cc_command_relay          Port 9106  PID 34959

Active Agents: 6/7
```

**Prometheus endpoints now active:** http://localhost:9101-9106/metrics

---

## Step 2: View Dashboard (5 seconds)

Open a new terminal:

```bash
cd /Users/nguythe/DevAge/s23g/monitoring
python3 p2_dashboard.py
```

**You'll see:**
```
================================================================================
  AiCan Agent Monitoring Dashboard - 2025-10-06 13:45:23
================================================================================

GOLDEN SIGNALS
--------------------------------------------------------------------------------
Agent                     Latency P95     Error Rate      Throughput      CPU
--------------------------------------------------------------------------------
email_learning_loop       45.2ms          0.0%            2.5 t/s         12.3%
scientist_agent           123.5ms         0.5%            0.8 t/s         8.7%
email_triage_assessor     89.3ms          0.0%            1.2 t/s         5.4%
watchdog_agent            34.1ms          0.0%            0.5 t/s         3.2%
agent_monitor_guardian    52.8ms          0.0%            1.8 t/s         4.1%
cc_command_relay          156.2ms         1.2%            0.3 t/s         6.5%

TASK STATISTICS
--------------------------------------------------------------------------------
Total Tasks:           12,456
Successful:            12,301
Failed:                  155
Success Rate:           98.8%

AGENT HEALTH
--------------------------------------------------------------------------------
Agent                     Uptime          Health      Heartbeat
--------------------------------------------------------------------------------
email_learning_loop       12.5h           0.99        ✓
scientist_agent           15.2h           0.95        ✓
email_triage_assessor     18.7h           0.98        ✓
watchdog_agent            18.8h           1.00        ✓
agent_monitor_guardian    4.3h            0.97        ✓
cc_command_relay          4.5h            0.94        ✓
```

**Auto-refreshes every 5 seconds**

Press `Ctrl+C` to exit dashboard (monitoring continues in background)

---

## Step 3: Test Metrics (15 seconds)

```bash
# Test email_learning_loop metrics
curl http://localhost:9101/metrics

# View Golden Signals only
curl -s http://localhost:9101/metrics | grep -E "(latency_p95|error_rate|throughput|cpu_saturation)"
```

**Expected Output:**
```
aican_latency_p95_ms{agent="email_learning_loop"} 45.2
aican_error_rate{agent="email_learning_loop"} 0.0
aican_throughput_tps{agent="email_learning_loop"} 2.5
aican_cpu_saturation{agent="email_learning_loop"} 0.123
```

---

## Step 4: Enable Alerts (Optional, 2 minutes)

### Configure Slack Notifications

1. Get Slack webhook URL from your workspace
2. Export environment variable:

```bash
export SLACK_WEBHOOK_URL="https://hooks.slack.com/services/YOUR/WEBHOOK/URL"
```

3. Edit configuration:

```bash
vim /Users/nguythe/DevAge/s23g/monitoring/p2_dashboard_config.json
```

Change:
```json
"slack": {
  "enabled": true,
  "webhook_url": "${SLACK_WEBHOOK_URL}",
  "channel": "#aican-monitoring"
}
```

4. Start alert manager:

```bash
python3 alert_manager.py
```

**Alerts will now fire to Slack when thresholds are exceeded**

---

## Step 5: Run H₀M Validation (2 minutes)

Verify monitoring overhead is <5%:

```bash
python3 h0m_validation_experiment.py --samples 100
```

**Expected Output (with optimized monitoring):**
```
======================================================================
H₀M Protocol Validation Results
======================================================================

Control Group (No Monitoring):
  Mean Latency:   6.41ms

Treatment Group (With Monitoring):
  Mean Latency:   6.73ms

Overhead Analysis:
  Absolute:       0.32ms
  Relative:       4.98%

✓ H₀M PROTOCOL: PASS
  Overhead 4.98% is below 5.0% limit
```

If overhead >5%, use optimized monitoring (see SOP)

---

## Common Commands

### Check System Status

```bash
# All Prometheus endpoints
for port in 9101 9102 9103 9104 9105 9106; do
  curl -s http://localhost:$port/metrics | grep aican_uptime_seconds
done

# View monitoring process
ps aux | grep start_monitoring.py

# Check monitoring state
cat /Users/nguythe/DevAge/s23g/monitoring/monitoring_pids.json
```

### Stop Monitoring

```bash
pkill -f start_monitoring.py
pkill -f p2_dashboard.py
pkill -f alert_manager.py
```

### Restart Monitoring

```bash
cd /Users/nguythe/DevAge/s23g/monitoring
python3 start_monitoring.py
```

### View Recent Metrics

```bash
# Last 20 metrics
tail -20 /Users/nguythe/DevAge/s23g/monitoring/agent_metrics.jsonl

# Last 20 audit events
tail -20 /Users/nguythe/DevAge/s23g/monitoring/audit_trail.jsonl

# Recent alerts
tail -20 /Users/nguythe/DevAge/s23g/monitoring/alert_history.jsonl
```

---

## Troubleshooting

### Problem: "Cannot connect to monitoring endpoints"

**Solution:**
```bash
# Check if monitoring is running
ps aux | grep start_monitoring.py

# Restart if needed
cd /Users/nguythe/DevAge/s23g/monitoring
python3 start_monitoring.py
```

### Problem: Dashboard shows "OFFLINE" for agent

**Solution:**
```bash
# Verify agent is running
ps -p <PID>

# Test endpoint directly
curl http://localhost:9101/metrics

# Restart monitoring
pkill -f start_monitoring.py
python3 start_monitoring.py
```

### Problem: High monitoring overhead (>5%)

**Solution:** Use optimized monitoring implementation

See: `/Users/nguythe/DevAge/s23g/monitoring/AGENT_MONITORING_SOP.md` Section: "H₀M Protocol Optimization"

---

## Next Steps

1. **Configure Notifications**
   - Set up Slack webhook
   - Configure SMTP for email
   - Optional: PagerDuty integration

2. **Establish Baselines**
   - Run monitoring for 1 week
   - Allows drift detection to calibrate
   - Review and adjust thresholds

3. **Integrate with New Agents**
   - Use `MonitoredAgent` base class
   - Add to `agent_monitoring_config.json`
   - Assign Prometheus port (9107+)

4. **Review SOP**
   - Read full documentation: `AGENT_MONITORING_SOP.md`
   - Understand 6-layer architecture
   - Learn alert management

---

## Documentation

- **Quick Start:** `QUICK_START.md` (this file)
- **Master SOP:** `AGENT_MONITORING_SOP.md` (comprehensive guide)
- **Deployment Summary:** `DEPLOYMENT_SUMMARY.md` (deployment details)
- **Configuration:** `p2_dashboard_config.json` (all settings)

---

## Support

**File Locations:** `/Users/nguythe/DevAge/s23g/monitoring/`

**Test Commands:**
```bash
# Health check
curl http://localhost:9101/metrics | grep aican_health_score

# Golden Signals
curl -s http://localhost:9101/metrics | grep -E "(latency|error|throughput|saturation)"

# System metrics
curl -s http://localhost:9101/metrics | grep -E "(cpu|memory|uptime)"
```

**Configuration Files:**
- Agent config: `agent_monitoring_config.json`
- Dashboard config: `p2_dashboard_config.json`
- Alert state: `alert_state.json`

---

**You're now monitoring all AiCan agents! 🚀**

For detailed operational procedures, see `AGENT_MONITORING_SOP.md`
