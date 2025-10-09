# Prometheus Metrics Integration Guide
## S23G Relay System - Phase 2 Deployment

**Version:** 1.0.0
**Date:** 2025-10-06
**Status:** Ready for Deployment Approval

---

## Executive Summary

This guide provides complete instructions for deploying Prometheus monitoring for the S23G Relay System. Implementation follows SOLID principles with Golden Signals metrics (Latency, Errors, Traffic, Saturation) per Google SRE best practices.

## Architecture Overview

```
Agent Execution → agent_metrics.jsonl
                      ↓
              collect_metrics.py
                      ↓
                 metrics.db (SQLite)
                      ↓
           prometheus_exporter.py (:9090)
                      ↓
              Prometheus Server
                      ↓
              Grafana Dashboards
```

## Components

### 1. Prometheus Exporter (`prometheus_exporter.py`)

**Location:** `/Users/nguythe/DevAge/s23g/monitoring/prometheus_exporter.py`
**Port:** 9090
**Endpoint:** `http://localhost:9090/metrics`

**Classes (SOLID-compliant):**
- `PrometheusExporter` - Main orchestrator
- `LatencyCollector` - Latency metrics (P95)
- `ErrorRateCollector` - Error tracking
- `ThroughputCollector` - Traffic metrics (TPM)
- `SaturationCollector` - Resource usage (CPU/Memory/Disk)
- `AgentMonitor` - Active agent tracking
- `SystemHealthChecker` - Health status

**Interfaces:**
- `IMetricsCollector` - Metrics collection protocol
- `IMetricsStorage` - Storage abstraction
- `IHealthChecker` - Health checking protocol

### 2. Metrics Collector (`collect_metrics.py`)

**Location:** `/Users/nguythe/DevAge/s23g/monitoring/collect_metrics.py`
**Purpose:** Transform JSONL metrics to SQLite for Prometheus consumption

**Features:**
- Periodic collection from agent_metrics.jsonl
- SQLite storage with automatic cleanup (7-day retention)
- Metrics summary generation
- Continuous and one-shot modes

---

## Golden Signals Metrics

### 1. Latency (`relay_task_latency_p95`)
- **Type:** Histogram
- **Description:** P95 latency for task execution
- **Unit:** Seconds
- **SLO Target:** < 2.0 seconds
- **Buckets:** [0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0, 60.0]

### 2. Errors (`relay_error_rate`)
- **Type:** Gauge
- **Description:** Percentage of failed tasks
- **Unit:** Percentage (0-100)
- **SLO Target:** < 1.0%

### 3. Traffic (`relay_throughput_tpm`)
- **Type:** Counter
- **Description:** Tasks processed per minute
- **Unit:** Tasks/minute
- **SLO Target:** > 10 TPM

### 4. Saturation (`relay_cpu_percent`)
- **Type:** Gauge
- **Description:** CPU usage percentage
- **Unit:** Percentage (0-100)
- **SLO Target:** < 80%

---

## Additional Metrics

### System Metrics
- `relay_memory_percent` - Memory usage (Gauge)
- `relay_disk_percent` - Disk usage (Gauge)
- `relay_active_agents` - Number of active agents (Gauge)
- `relay_system_health` - Health status 0/1 (Gauge)

### Counters
- `relay_errors_total` - Total errors
- `relay_success_total` - Total successes
- `relay_tasks_total` - Total tasks processed

### System Info
- `relay_system_info` - Version, deployment, features (Info)

---

## Installation

### Prerequisites

```bash
# Install Python dependencies
pip install prometheus-client psutil

# Verify installation
python3 -c "import prometheus_client, psutil; print('Dependencies OK')"
```

### Verify Directory Structure

```bash
ls -la /Users/nguythe/DevAge/s23g/monitoring/
# Should contain:
# - prometheus_exporter.py
# - collect_metrics.py
# - metrics.db (will be created)
# - agent_metrics.jsonl (should exist)
```

---

## Deployment Steps

### Step 1: Test Metrics Collector (One-Shot)

```bash
python3 /Users/nguythe/DevAge/s23g/monitoring/collect_metrics.py --once
```

**Expected Output:**
```
Collected: N samples
Stored: N samples

Summary:
{
  "total_metrics": 123,
  "recent_metrics_1h": 45,
  "success_rate_1h": 98.5,
  "avg_duration_1h": 1.2
}
```

**Validation:**
- No errors displayed
- metrics.db file created/updated
- Summary shows reasonable values

### Step 2: Test Prometheus Exporter (Foreground)

```bash
python3 /Users/nguythe/DevAge/s23g/monitoring/prometheus_exporter.py --interval 30
```

**Expected Output:**
```
INFO - PrometheusExporter initialized on port 9090
INFO - Starting Prometheus exporter on port 9090
INFO - Prometheus metrics available at http://localhost:9090/metrics
INFO - Golden Signals - Latency P95: X.XXs, Error Rate: X.X%, Throughput: X.X TPM, CPU: XX.X%
INFO - System - CPU: XX.X%, Memory: XX.X%, Active Agents: N
INFO - System Health: HEALTHY
```

**In Another Terminal:**
```bash
# Test metrics endpoint
curl http://localhost:9090/metrics | grep relay_

# Should show output like:
# relay_task_latency_seconds_bucket{le="0.5"} 10.0
# relay_error_rate 1.5
# relay_throughput_tpm 25.0
# relay_cpu_percent 45.2
# ...
```

**Stop with:** Ctrl+C

### Step 3: Deploy Continuous Collection (Background)

```bash
# Start metrics collector in background
nohup python3 /Users/nguythe/DevAge/s23g/monitoring/collect_metrics.py \
  > /Users/nguythe/DevAge/s23g/monitoring/collector.log 2>&1 &

# Start Prometheus exporter in background
nohup python3 /Users/nguythe/DevAge/s23g/monitoring/prometheus_exporter.py \
  > /Users/nguythe/DevAge/s23g/monitoring/exporter.log 2>&1 &
```

**Record PIDs:**
```bash
# Save PIDs for later management
ps aux | grep collect_metrics | grep -v grep | awk '{print $2}' > /tmp/collector.pid
ps aux | grep prometheus_exporter | grep -v grep | awk '{print $2}' > /tmp/exporter.pid
```

### Step 4: Verify Continuous Operation

```bash
# Check processes are running
ps aux | grep -E '(collect_metrics|prometheus_exporter)' | grep -v grep

# Monitor collector log
tail -f /Users/nguythe/DevAge/s23g/monitoring/collector.log

# Monitor exporter log
tail -f /Users/nguythe/DevAge/s23g/monitoring/exporter.log

# Watch metrics updating
watch -n 5 'curl -s http://localhost:9090/metrics | grep -E "relay_(cpu|error|throughput|latency)"'
```

**Run for 5 minutes** to confirm:
- No errors in logs
- Metrics updating every 60 seconds
- Endpoint responding quickly (< 50ms)

---

## Configuration Options

### Metrics Collector

```bash
# Custom database path
python3 collect_metrics.py --db-path /custom/path/metrics.db

# Custom JSONL source
python3 collect_metrics.py --jsonl-path /custom/path/metrics.jsonl

# Custom interval (seconds)
python3 collect_metrics.py --interval 30

# One-shot mode (no continuous loop)
python3 collect_metrics.py --once
```

### Prometheus Exporter

```bash
# Custom port
python3 prometheus_exporter.py --port 8080

# Custom update interval (seconds)
python3 prometheus_exporter.py --interval 30

# Custom metrics directory
python3 prometheus_exporter.py --metrics-dir /custom/path/monitoring
```

---

## Monitoring the Monitoring

### Health Checks

```bash
# Check exporter process
ps aux | grep prometheus_exporter | grep -v grep

# Check collector process
ps aux | grep collect_metrics | grep -v grep

# Check port 9090 is listening
lsof -i :9090

# Test metrics endpoint
curl -s http://localhost:9090/metrics | head -20
```

### Log Monitoring

```bash
# Follow collector log
tail -f /Users/nguythe/DevAge/s23g/monitoring/collector.log

# Follow exporter log
tail -f /Users/nguythe/DevAge/s23g/monitoring/exporter.log

# Check for errors
grep ERROR /Users/nguythe/DevAge/s23g/monitoring/*.log
```

### Metrics Validation

```bash
# Verify Golden Signals present
curl -s http://localhost:9090/metrics | grep -E "relay_(task_latency|error_rate|throughput|cpu_percent)"

# Check metrics freshness (timestamps should be recent)
curl -s http://localhost:9090/metrics | grep "relay_system_info"
```

---

## Troubleshooting

### Issue: Port 9090 Already in Use

```bash
# Find process using port
lsof -i :9090

# Kill if necessary
kill -9 <PID>

# Or use different port
python3 prometheus_exporter.py --port 9091
```

### Issue: No Metrics Displayed

```bash
# Check if agent_metrics.jsonl exists and has data
ls -lh /Users/nguythe/DevAge/s23g/monitoring/agent_metrics.jsonl
tail /Users/nguythe/DevAge/s23g/monitoring/agent_metrics.jsonl

# Check if collector is running
ps aux | grep collect_metrics

# Check SQLite database
sqlite3 /Users/nguythe/DevAge/s23g/monitoring/metrics.db \
  "SELECT COUNT(*) FROM agent_metrics;"
```

### Issue: High Memory Usage

```bash
# Check process memory
ps aux | grep -E '(collect_metrics|prometheus_exporter)'

# If > 100MB, restart processes
pkill -f prometheus_exporter.py
pkill -f collect_metrics.py

# Clear old metrics
python3 -c "
from collect_metrics import MetricsCollector
collector = MetricsCollector()
removed = collector.cleanup_old_metrics(days=1)
print(f'Removed {removed} old metrics')
"
```

---

## Integration with Prometheus Server

### Prometheus Configuration (`prometheus.yml`)

```yaml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

scrape_configs:
  - job_name: 's23g_relay'
    static_configs:
      - targets: ['localhost:9090']
        labels:
          environment: 'production'
          service: 's23g_relay'
```

### Start Prometheus Server

```bash
# Assuming Prometheus installed
prometheus --config.file=prometheus.yml
```

### Verify Prometheus Scraping

```bash
# Check Prometheus targets
curl http://localhost:9090/api/v1/targets

# Query specific metric
curl 'http://localhost:9090/api/v1/query?query=relay_cpu_percent'
```

---

## Grafana Dashboard Setup (Phase 3)

### Add Prometheus Data Source

1. Open Grafana: `http://localhost:3000`
2. Configuration → Data Sources → Add data source
3. Select "Prometheus"
4. URL: `http://localhost:9090`
5. Save & Test

### Create Dashboard

**Suggested Panels:**

1. **Latency P95** (Time Series)
   - Query: `histogram_quantile(0.95, relay_task_latency_seconds_bucket)`

2. **Error Rate** (Gauge)
   - Query: `relay_error_rate`
   - Thresholds: Green (0-1%), Yellow (1-5%), Red (>5%)

3. **Throughput** (Graph)
   - Query: `rate(relay_tasks_total[5m]) * 60`
   - Unit: tasks/min

4. **CPU Saturation** (Time Series)
   - Query: `relay_cpu_percent`
   - Thresholds: Green (0-70%), Yellow (70-85%), Red (>85%)

5. **Active Agents** (Stat)
   - Query: `relay_active_agents`

---

## SOLID Compliance Validation

### Single Responsibility ✅
- Each collector class handles ONE metric type
- Storage, collection, and export are separate concerns
- No god classes or multi-purpose modules

### Open/Closed ✅
- New collectors can be added without modifying existing code
- IMetricsCollector protocol allows extension
- Storage backends swappable via IMetricsStorage

### Liskov Substitution ✅
- SQLiteMetricsStorage fully implements IMetricsStorage
- All collectors implement IMetricsCollector protocol
- Substitutable implementations maintain contracts

### Interface Segregation ✅
- IMetricsCollector: Specific to collection
- IMetricsStorage: Specific to storage
- IHealthChecker: Specific to health
- No forced unused methods

### Dependency Inversion ✅
- PrometheusExporter depends on abstractions (IMetricsStorage)
- Collectors receive dependencies via injection
- No hardcoded concrete implementations

---

## Performance Benchmarks

**Expected Performance:**
- Exporter response time: < 50ms
- Collector processing: < 100ms per iteration
- Memory usage: < 50MB per process
- CPU overhead: < 5%

**Validation:**
```bash
# Measure endpoint response time
time curl -s http://localhost:9090/metrics > /dev/null

# Check memory usage
ps aux | grep prometheus_exporter | awk '{print $6/1024 " MB"}'
ps aux | grep collect_metrics | awk '{print $6/1024 " MB"}'
```

---

## Rollback Procedure

```bash
# 1. Stop all processes
pkill -f prometheus_exporter.py
pkill -f collect_metrics.py

# 2. Verify port freed
lsof -i :9090  # Should show nothing

# 3. Archive logs
mkdir -p /Users/nguythe/DevAge/s23g/monitoring/logs/rollback_$(date +%Y%m%d_%H%M%S)
mv /Users/nguythe/DevAge/s23g/monitoring/*.log \
   /Users/nguythe/DevAge/s23g/monitoring/logs/rollback_$(date +%Y%m%d_%H%M%S)/

# 4. Optional: Restore database backup
# cp /path/to/backup/metrics.db /Users/nguythe/DevAge/s23g/monitoring/metrics.db
```

---

## Next Steps (Phase 3)

1. **Prometheus Server Installation**
   - Install Prometheus binary or Docker container
   - Configure scraping for localhost:9090
   - Set up retention policies

2. **Grafana Dashboard Creation**
   - Design Golden Signals dashboard
   - Create system health overview
   - Set up task analytics views

3. **Alerting Rules**
   - Error rate > 5%: Critical alert
   - Latency P95 > 5s: Warning alert
   - CPU > 90%: Warning alert
   - Active agents = 0: Critical alert

4. **Enhanced Metrics**
   - Business KPIs tracking
   - Custom agent metrics
   - Distributed tracing integration

---

## Support and Maintenance

### Routine Maintenance

**Daily:**
- Check logs for errors
- Verify metrics updating
- Confirm endpoint accessible

**Weekly:**
- Review metrics retention (7 days default)
- Check disk usage growth
- Validate metric accuracy

**Monthly:**
- Performance benchmarking
- Dependency updates
- Security audit

### Contact

**Code Review:** code-quality-researcher agent
**Approval:** Tu (general-purpose agent)
**Deployment:** Awaiting approval

---

## Appendix: File Locations

```
/Users/nguythe/DevAge/s23g/monitoring/
├── prometheus_exporter.py          # Main exporter (port 9090)
├── collect_metrics.py              # Metrics collector
├── metrics.db                      # SQLite storage
├── agent_metrics.jsonl             # Source metrics
├── collector.log                   # Collector logs
├── exporter.log                    # Exporter logs
└── PROMETHEUS_INTEGRATION_GUIDE.md # This guide

/Users/nguythe/DevAge/s23g/outcomes/
└── PROMETHEUS_DEPLOYMENT_PLAN_20251006.json  # Deployment plan
```

---

## Validation Checklist

Before deployment approval:

- [ ] Python dependencies installed (`prometheus-client`, `psutil`)
- [ ] Scripts have execute permissions
- [ ] Syntax validation passed
- [ ] One-shot collection test successful
- [ ] Exporter test shows metrics on :9090
- [ ] SOLID compliance verified
- [ ] Code review completed (pending)
- [ ] Tu approval obtained (pending)

**Deployment Status:** Ready for approval, awaiting Code and Tu review

---

**Document Version:** 1.0.0
**Last Updated:** 2025-10-06T07:35:00Z
**Author:** Claude Code
**Review Status:** Awaiting Code and Tu approval
