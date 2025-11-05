# Performance Monitoring Dashboard

**Started**: 2025-11-05T04:14:00Z  
**Purpose**: Monitor system and internet performance during zero-touch automation  
**Authority**: User directive (monitor performance during activation)

---

## Active Monitors

### 1. Bus Autopilot Monitor

**PID**: 51704  
**Log**: `/tmp/bus_autopilot.log`  
**Check**:
```bash
ps -p 51704
tail -f /tmp/bus_autopilot.log
```

**Expected Behavior**:
- CPU: < 5% (lightweight polling)
- Memory: < 50 MB (minimal state)
- Status: R (running) or S (sleeping)

---

### 2. System Performance Monitor

**PID**: Check `/tmp/system_monitor.pid`  
**Log**: `/tmp/system_performance.log`  
**Check**:
```bash
tail -f /tmp/system_performance.log
```

**Metrics Tracked** (every 60 seconds):
- Bus autopilot CPU/Memory usage
- System-wide CPU percentage
- System-wide memory usage
- Bus outbox message count

**Internet Metrics** (every 5 minutes):
- GitHub API latency
- Gemini API latency
- Alert if latency > 2.0 seconds

---

## Real-Time Monitoring Commands

### Quick Status Check
```bash
# All active processes
echo "Bus Autopilot:" && ps -p $(cat /tmp/bus_autopilot.pid) -o %cpu,%mem,etime
echo "System Monitor:" && ps -p $(cat /tmp/system_monitor.pid) -o %cpu,%mem,etime

# Latest metrics
tail -5 /tmp/system_performance.log

# Bus activity
tail -5 /Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl
```

---

### Detailed Performance View
```bash
# Last 10 minutes of monitoring
tail -10 /tmp/system_performance.log

# Bus autopilot logs
tail -20 /tmp/bus_autopilot.log

# Network connectivity
ping -c 3 api.github.com
ping -c 3 generativelanguage.googleapis.com
```

---

## Alert Conditions

### System Alerts

**CPU > 80%**: High system load
```bash
top -l 1 | grep "CPU usage"
```

**Memory > 90%**: Memory pressure
```bash
top -l 1 | grep "PhysMem"
```

**Bus Autopilot Stopped**: Process died
```bash
ps -p $(cat /tmp/bus_autopilot.pid) || echo "ALERT: Autopilot stopped"
```

---

### Internet Alerts

**Latency > 2.0s**: Slow connection
- Check system_performance.log for "HIGH LATENCY" warnings

**Timeout**: Connection failed
- Check system_performance.log for "TIMEOUT" entries

**Rate Limiting**: Too many requests
- Check autopilot logs for HTTP 429 errors

---

## Performance Thresholds

| Metric | Normal | Warning | Critical |
|--------|--------|---------|----------|
| Autopilot CPU | < 5% | 5-10% | > 10% |
| Autopilot Memory | < 50 MB | 50-100 MB | > 100 MB |
| System CPU | < 60% | 60-80% | > 80% |
| System Memory | < 70% | 70-90% | > 90% |
| GitHub Latency | < 0.5s | 0.5-2.0s | > 2.0s |
| Gemini Latency | < 1.0s | 1.0-2.0s | > 2.0s |

---

## Stop Automation If

**Performance Issues**:
- Autopilot CPU > 10% sustained
- System memory > 90%
- Internet latency > 5 seconds sustained
- Autopilot crashes repeatedly

**Functional Issues**:
- Error rate > 10% in logs
- Duplicate ACKs detected
- STATUS messages malformed

---

## Cleanup Commands

```bash
# Stop bus autopilot
kill $(cat /tmp/bus_autopilot.pid)
rm /tmp/bus_autopilot.pid

# Stop system monitor
kill $(cat /tmp/system_monitor.pid)
rm /tmp/system_monitor.pid

# View final logs
tail -50 /tmp/bus_autopilot.log
tail -50 /tmp/system_performance.log
```

---

## Current Status

**Bus Autopilot**: ✅ RUNNING (PID: 51704)  
**System Monitor**: ✅ RUNNING (check PID file)  
**Performance**: Being tracked every 60 seconds  
**Internet**: Checked every 5 minutes

**Monitor for**: 24-48 hours (per zero-touch validation plan)

---

**All monitoring active. Logs: /tmp/system_performance.log and /tmp/bus_autopilot.log**

