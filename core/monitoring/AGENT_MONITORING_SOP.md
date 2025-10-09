# Agent Monitoring & Observability - Master SOP

**Version:** 1.0.0
**Last Updated:** 2025-10-06
**Owner:** AiCan Platform Team
**H₀M Protocol:** Compliant (<5% overhead requirement)

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [System Architecture](#system-architecture)
3. [Monitoring Layers](#monitoring-layers)
4. [Golden Signals](#golden-signals)
5. [H₀M Protocol](#h0m-protocol)
6. [Operational Procedures](#operational-procedures)
7. [Alert Management](#alert-management)
8. [Dashboard Access](#dashboard-access)
9. [Troubleshooting](#troubleshooting)
10. [Maintenance](#maintenance)

---

## Executive Summary

The AiCan Agent Monitoring & Observability System provides comprehensive, production-grade monitoring for all autonomous agents with <5% performance overhead per H₀M protocol requirements.

### Key Capabilities

- **6-Layer Monitoring Architecture**: System, Health, Behavior, Trace, Drift, Safety
- **Golden Signals Tracking**: Latency P95, Error Rate, Throughput, CPU Saturation
- **Prometheus Integration**: Standard metrics format with HTTP endpoints
- **Real-time Dashboards**: P2 terminal dashboard with 5-second refresh
- **Intelligent Alerting**: Threshold-based alerts with notification routing
- **H₀M Compliance**: Validated <5% monitoring overhead
- **Audit Trail**: Immutable event logging for compliance

### Monitored Agents

| Agent Name               | PID    | Prometheus Port | Status     |
|-------------------------|--------|-----------------|------------|
| email_learning_loop     | 79153  | 9101           | Active     |
| scientist_agent         | 68710  | 9102           | Active     |
| email_triage_assessor   | 68536  | 9103           | Active     |
| watchdog_agent          | 64213  | 9104           | Active     |
| agent_monitor_guardian  | -      | 9105           | Active     |
| cc_command_relay        | 34959  | 9106           | Active     |
| instagram_agent         | -      | 9107           | Pending    |

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     AiCan Agents                             │
│  (email_learning, scientist, triage, watchdog, relay, etc)  │
└─────────────────┬───────────────────────────────────────────┘
                  │ Monitoring instrumentation
                  ▼
┌─────────────────────────────────────────────────────────────┐
│              aican_monitoring.py Module                      │
│  • 6-Layer Metrics Collection                               │
│  • Optimized for <5% overhead                               │
│  • Asynchronous I/O                                         │
│  • Sampling strategy (10% default)                          │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ├─────────► Prometheus Endpoints (9101-9107)
                  │            • /metrics HTTP endpoint
                  │            • Scrape interval: 15s
                  │
                  ├─────────► Metrics Log (JSONL)
                  │            • agent_metrics.jsonl
                  │            • Batched writes
                  │
                  └─────────► Audit Trail (Immutable)
                               • audit_trail.jsonl
                               • Event log for compliance

┌─────────────────────────────────────────────────────────────┐
│                    Observability Layer                       │
├─────────────────────────────────────────────────────────────┤
│  P2 Dashboard          Alert Manager       H₀M Validator    │
│  • Terminal UI         • Rule evaluation   • Overhead test  │
│  • 5s refresh          • Notifications     • <5% validation │
│  • Golden Signals      • Slack/Email/PD    • Statistical   │
└─────────────────────────────────────────────────────────────┘
```

---

## Monitoring Layers

### Layer 1: System Metrics

**Purpose:** Track resource utilization and process health

**Metrics:**
- `aican_cpu_percent` - CPU usage percentage
- `aican_memory_mb` - Memory usage in MB
- `aican_memory_percent` - Memory usage percentage
- `aican_uptime_seconds` - Agent uptime
- `aican_threads` - Thread count
- `aican_open_files` - Open file descriptors

**Collection Frequency:** Every 60 seconds (background thread)

### Layer 2: Health Metrics

**Purpose:** Monitor agent availability and responsiveness

**Metrics:**
- `aican_health_score` - Overall health (0.0-1.0)
- `aican_heartbeat_ok` - Heartbeat status (1=OK, 0=failed)
- `aican_consecutive_failures` - Failure count

**Collection Frequency:** Every 30 seconds (heartbeat)

### Layer 3: Behavior Metrics

**Purpose:** Track task execution and performance

**Metrics:**
- `aican_task_latency_ms` - Task execution time
- `aican_total_tasks` - Total tasks executed
- `aican_successful_tasks` - Successful completions
- `aican_failed_tasks` - Failed tasks
- `aican_task_retries` - Retry count
- `aican_task_cost_usd` - Estimated cost

**Collection:** Per-task (with 10% sampling)

### Layer 4: Trace Metrics

**Purpose:** Distributed tracing and correlation

**Metrics:**
- `trace_id` - Distributed trace identifier
- `span_id` - Operation span identifier
- OpenTelemetry-compatible format

**Status:** Framework ready, instrumentation pending

### Layer 5: Drift Detection

**Purpose:** Identify statistical anomalies in agent behavior

**Metrics:**
- `aican_drift_zscore` - Z-score from baseline
- `aican_drift_detected` - Drift alert (1=detected)
- Baseline mean and standard deviation

**Algorithm:**
- 100-sample rolling window
- 3-sigma threshold (z-score > 3.0)
- Statistical significance testing

### Layer 6: Safety Metrics

**Purpose:** Track guardrail violations and safety events

**Metrics:**
- `aican_guardrail_violation` - Violation flag
- Severity levels: low, medium, high, critical
- Violation type and details

**Collection:** Per-check (no sampling)

---

## Golden Signals

The four essential metrics for service health monitoring:

### 1. Latency (P95)

**Metric:** `aican_latency_p95_ms`
**Target:** <1000ms
**Alert Thresholds:**
- Warning: >1000ms (5 minutes)
- Critical: >2000ms (2 minutes)

**Interpretation:**
- <500ms: Excellent
- 500-1000ms: Good
- 1000-2000ms: Degraded (investigate)
- >2000ms: Critical (immediate action)

### 2. Error Rate

**Metric:** `aican_error_rate`
**Target:** <1%
**Alert Thresholds:**
- Warning: >1% (5 minutes)
- Critical: >5% (2 minutes)

**Interpretation:**
- <1%: Healthy
- 1-5%: Degraded
- >5%: Critical (service impact)

### 3. Throughput

**Metric:** `aican_throughput_tps`
**Target:** Agent-specific
**Monitoring:** Trend analysis (no hard thresholds)

**Interpretation:**
- Sustained drops indicate capacity issues
- Sudden spikes may indicate retry storms

### 4. Saturation (CPU)

**Metric:** `aican_cpu_saturation`
**Target:** <80%
**Alert Thresholds:**
- Warning: >80% (10 minutes)
- Critical: >90% (5 minutes)

**Interpretation:**
- <70%: Healthy headroom
- 70-80%: Monitor closely
- 80-90%: Scale or optimize
- >90%: Performance degraded

---

## H₀M Protocol

### Hypothesis

**Null Hypothesis (H₀):** Monitoring introduces <5% overhead to agent performance

**Method:** Controlled experiment comparing agent performance with and without monitoring

### Validation Process

1. **Control Group (No Monitoring)**
   - Run agent tasks without monitoring instrumentation
   - Measure baseline latency (n=100 samples)
   - Record: mean, std, min, max, P95

2. **Treatment Group (With Monitoring)**
   - Run identical tasks WITH full monitoring
   - Measure instrumented latency (n=100 samples)
   - Record: mean, std, min, max, P95

3. **Statistical Analysis**
   - Calculate overhead: `(treatment_mean - control_mean) / control_mean`
   - Perform t-test for significance
   - Validate overhead <5%

### Run H₀M Validation

```bash
cd /Users/nguythe/DevAge/s23g/monitoring
python3 h0m_validation_experiment.py --samples 100
```

**Expected Output:**
```
H₀M PROTOCOL: PASS
Overhead X.XX% is below 5.0% limit
```

### Optimization Strategies (if overhead >5%)

1. **Increase sampling rate**: Default 10%, can reduce to 5% or 1%
2. **Async I/O batching**: Increase batch size (default: 50)
3. **Reduce collection frequency**: Increase intervals
4. **Disable expensive layers**: Trade visibility for performance

---

## Operational Procedures

### Starting the Monitoring System

#### 1. Start Prometheus Endpoints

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

#### 2. Launch P2 Dashboard

```bash
cd /Users/nguythe/DevAge/s23g/monitoring
python3 p2_dashboard.py
```

**Dashboard Features:**
- Real-time Golden Signals for all agents
- Task statistics and success rates
- Agent health scores and uptime
- Auto-refresh every 5 seconds
- Color-coded thresholds (green/yellow/red)

#### 3. Start Alert Manager (Optional)

```bash
cd /Users/nguythe/DevAge/s23g/monitoring
python3 alert_manager.py
```

**Alert Channels:**
- Slack: `#aican-monitoring` (configure webhook)
- Email: SMTP configuration required
- PagerDuty: Integration key required

### Verifying System Health

#### Quick Health Check

```bash
# Check all Prometheus endpoints
for port in 9101 9102 9103 9104 9105 9106; do
  echo "Port $port:"
  curl -s http://localhost:$port/metrics | grep aican_uptime_seconds
done
```

#### Single Agent Metrics

```bash
# View specific agent metrics
curl http://localhost:9101/metrics

# Golden Signals only
curl -s http://localhost:9101/metrics | grep -E "(latency_p95|error_rate|throughput|cpu_saturation)"
```

### Stopping the Monitoring System

```bash
# Stop monitoring endpoints
pkill -f start_monitoring.py

# Stop dashboard
pkill -f p2_dashboard.py

# Stop alert manager
pkill -f alert_manager.py
```

---

## Alert Management

### Alert Rules

Alerts are defined in `p2_dashboard_config.json` with the following structure:

```json
{
  "name": "alert_name",
  "condition": "metric_name > threshold",
  "severity": "warning|critical",
  "message": "Template with {{placeholders}}",
  "duration": "5m",
  "notify": ["slack", "email", "pagerduty"]
}
```

### Standard Alerts

| Alert Name             | Condition                    | Severity | Duration |
|-----------------------|------------------------------|----------|----------|
| high_latency          | latency_p95 > 1000ms        | Warning  | 5m       |
| critical_latency      | latency_p95 > 2000ms        | Critical | 2m       |
| high_error_rate       | error_rate > 1%             | Warning  | 5m       |
| critical_error_rate   | error_rate > 5%             | Critical | 2m       |
| cpu_saturation_high   | cpu_saturation > 80%        | Warning  | 10m      |
| agent_down            | heartbeat_ok == 0           | Critical | 2m       |
| drift_detected        | drift_detected == 1         | Warning  | 1m       |
| guardrail_violation   | guardrail_violation == 1    | Critical | 0m       |

### Alert States

1. **Pending**: Condition met but duration threshold not reached
2. **Firing**: Duration threshold met, notifications sent
3. **Resolved**: Condition no longer met, recovery notification sent

### Notification Channels

#### Slack Configuration

```bash
export SLACK_WEBHOOK_URL="https://hooks.slack.com/services/YOUR/WEBHOOK/URL"
```

Edit `p2_dashboard_config.json`:
```json
"slack": {
  "enabled": true,
  "webhook_url": "${SLACK_WEBHOOK_URL}",
  "channel": "#aican-monitoring"
}
```

#### Email Configuration

```json
"email": {
  "enabled": true,
  "smtp_server": "smtp.gmail.com:587",
  "from": "monitoring@aican.dev",
  "to": ["team@aican.dev"]
}
```

### Silencing Alerts

To temporarily silence an alert:

```bash
# Edit alert_state.json and remove the alert entry
vim /Users/nguythe/DevAge/s23g/monitoring/alert_state.json
```

---

## Dashboard Access

### Terminal Dashboard (P2)

**Location:** `/Users/nguythe/DevAge/s23g/monitoring/p2_dashboard.py`

**Features:**
- Color-coded Golden Signals
- Real-time task statistics
- Agent health overview
- Auto-refresh (5s)

**Controls:**
- `Ctrl+C`: Exit dashboard
- No interaction required (view-only)

### Prometheus Web UI (Optional)

Install Prometheus:
```bash
brew install prometheus
```

Configuration file:
```bash
cp /Users/nguythe/DevAge/s23g/monitoring/p2_dashboard_config.json prometheus.yml
```

Start Prometheus:
```bash
prometheus --config.file=prometheus.yml
```

Access: http://localhost:9090

### Grafana Integration (Advanced)

1. Install Grafana:
```bash
brew install grafana
```

2. Configure Prometheus datasource:
   - URL: http://localhost:9090
   - Scrape interval: 15s

3. Import dashboard template:
   - File: `p2_dashboard_config.json`
   - Convert to Grafana JSON format

---

## Troubleshooting

### Problem: Prometheus endpoint returns empty metrics

**Symptoms:**
```bash
curl http://localhost:9101/metrics
# Returns: (empty)
```

**Diagnosis:**
```bash
# Check if monitoring is running
ps aux | grep start_monitoring.py

# Check agent process
ps -p 79153
```

**Solution:**
1. Restart monitoring: `python3 start_monitoring.py`
2. Verify agent is running
3. Check for port conflicts: `lsof -i :9101`

### Problem: High monitoring overhead (>5%)

**Symptoms:**
- H₀M validation fails
- Agent performance degraded
- High CPU usage from monitoring

**Solution:**
1. Reduce sampling rate:
```python
monitor = create_optimized_monitor("agent", sampling_rate=0.05)  # 5% instead of 10%
```

2. Increase batch size:
```python
BATCH_SIZE = 100  # Default: 50
```

3. Use optimized monitoring:
```python
from aican_monitoring_optimized import OptimizedMonitoredAgent
```

### Problem: Alerts not firing

**Diagnosis:**
```bash
# Check alert manager logs
python3 alert_manager.py

# Check alert state
cat alert_state.json
```

**Solution:**
1. Verify metrics are being collected
2. Check alert rule conditions
3. Ensure duration thresholds are reasonable

### Problem: Dashboard shows "OFFLINE" for agent

**Diagnosis:**
```bash
# Test endpoint directly
curl http://localhost:9101/metrics

# Check firewall/port blocking
lsof -i :9101
```

**Solution:**
1. Restart monitoring system
2. Check agent PID is correct
3. Verify network connectivity

---

## Maintenance

### Daily Tasks

- [ ] Check P2 dashboard for anomalies
- [ ] Review alert history: `tail -100 alert_history.jsonl`
- [ ] Verify all agents show "heartbeat: ✓"

### Weekly Tasks

- [ ] Run H₀M validation: `python3 h0m_validation_experiment.py`
- [ ] Review drift detection alerts
- [ ] Analyze latency trends
- [ ] Update alert thresholds if needed

### Monthly Tasks

- [ ] Audit trail review and archival
- [ ] Metrics log rotation
- [ ] Baseline recalibration
- [ ] Performance optimization review

### Metrics Rotation

Metrics logs can grow large. Rotate monthly:

```bash
cd /Users/nguythe/DevAge/s23g/monitoring

# Archive current logs
tar -czf archive_$(date +%Y%m).tar.gz agent_metrics.jsonl audit_trail.jsonl

# Start fresh
> agent_metrics.jsonl
> audit_trail.jsonl
```

### Baseline Updates

Recalibrate drift detection baselines:

```bash
# Clear existing baselines
rm -f drift_baselines.json

# System will rebuild from new data over 100 samples
```

---

## Integration with Agents

### Option 1: Inheritance-Based (Recommended)

```python
from monitoring.agent_monitoring_wrapper import MonitoredAgent, monitored_function

class MyAgent(MonitoredAgent):
    def __init__(self):
        super().__init__("my_agent", prometheus_port=9108)

    @monitored_function(task_type="process", cost_usd=0.001)
    def process_data(self, data):
        # Your code here
        return result

    def run(self):
        while True:
            self.process_data(data)
```

### Option 2: Standalone Wrapper

```python
from monitoring.agent_monitoring_wrapper import StandaloneMonitor

monitor = StandaloneMonitor("my_agent", prometheus_port=9108)

while True:
    with monitor.task("task_id", "task_type"):
        # Your code here
        result = do_work()

    monitor.heartbeat()
```

### Option 3: Manual Instrumentation

```python
from monitoring.aican_monitoring import create_monitor

monitor = create_monitor("my_agent", prometheus_port=9108)

# Record task
monitor.record_task(
    task_id="task_1",
    task_type="process",
    latency_ms=125.5,
    success=True
)

# Heartbeat
monitor.heartbeat()

# Get summary
summary = monitor.get_summary()
```

---

## File Locations

### Core Modules

- `/Users/nguythe/DevAge/s23g/monitoring/aican_monitoring.py` - Main monitoring module
- `/Users/nguythe/DevAge/s23g/monitoring/aican_monitoring_optimized.py` - Optimized version (<5% overhead)
- `/Users/nguythe/DevAge/s23g/monitoring/agent_monitoring_wrapper.py` - Easy integration wrappers

### Configuration

- `/Users/nguythe/DevAge/s23g/monitoring/agent_monitoring_config.json` - Agent configuration
- `/Users/nguythe/DevAge/s23g/monitoring/p2_dashboard_config.json` - Dashboard and alerts

### Tools

- `/Users/nguythe/DevAge/s23g/monitoring/start_monitoring.py` - Start Prometheus endpoints
- `/Users/nguythe/DevAge/s23g/monitoring/p2_dashboard.py` - Terminal dashboard
- `/Users/nguythe/DevAge/s23g/monitoring/alert_manager.py` - Alert evaluation and dispatch
- `/Users/nguythe/DevAge/s23g/monitoring/h0m_validation_experiment.py` - H₀M protocol validation

### Data Files

- `/Users/nguythe/DevAge/s23g/monitoring/agent_metrics.jsonl` - Metrics log (append-only)
- `/Users/nguythe/DevAge/s23g/monitoring/audit_trail.jsonl` - Audit events (immutable)
- `/Users/nguythe/DevAge/s23g/monitoring/alert_state.json` - Active alert states
- `/Users/nguythe/DevAge/s23g/monitoring/alert_history.jsonl` - Historical alerts
- `/Users/nguythe/DevAge/s23g/monitoring/monitoring_pids.json` - Running process tracking

---

## Metrics Reference

### System Metrics

| Metric Name | Type | Unit | Description |
|------------|------|------|-------------|
| aican_cpu_percent | Gauge | % | CPU usage percentage |
| aican_memory_mb | Gauge | MB | Memory usage in megabytes |
| aican_memory_percent | Gauge | % | Memory usage percentage |
| aican_uptime_seconds | Counter | seconds | Agent uptime |
| aican_threads | Gauge | count | Active thread count |
| aican_open_files | Gauge | count | Open file descriptors |

### Task Metrics

| Metric Name | Type | Unit | Description |
|------------|------|------|-------------|
| aican_task_latency_ms | Histogram | ms | Task execution latency |
| aican_total_tasks | Counter | count | Total tasks executed |
| aican_successful_tasks | Counter | count | Successful task completions |
| aican_failed_tasks | Counter | count | Failed tasks |
| aican_task_retries | Counter | count | Task retry attempts |
| aican_task_cost_usd | Counter | USD | Cumulative task cost |

### Golden Signal Metrics

| Metric Name | Type | Unit | Description |
|------------|------|------|-------------|
| aican_latency_p95_ms | Gauge | ms | 95th percentile latency |
| aican_error_rate | Gauge | ratio | Error rate (0.0-1.0) |
| aican_throughput_tps | Gauge | tasks/s | Tasks per second |
| aican_cpu_saturation | Gauge | ratio | CPU saturation (0.0-1.0) |

### Health Metrics

| Metric Name | Type | Unit | Description |
|------------|------|------|-------------|
| aican_health_score | Gauge | ratio | Overall health (0.0-1.0) |
| aican_heartbeat_ok | Gauge | boolean | Heartbeat status (0/1) |
| aican_consecutive_failures | Gauge | count | Consecutive failure count |

### Drift Metrics

| Metric Name | Type | Unit | Description |
|------------|------|------|-------------|
| aican_drift_zscore | Gauge | z-score | Statistical z-score from baseline |
| aican_drift_detected | Gauge | boolean | Drift alert (0/1) |

### Safety Metrics

| Metric Name | Type | Unit | Description |
|------------|------|------|-------------|
| aican_guardrail_violation | Gauge | boolean | Guardrail violation (0/1) |

---

## Best Practices

### 1. Always Use Optimized Monitoring in Production

```python
from monitoring.aican_monitoring_optimized import OptimizedMonitoredAgent
```

### 2. Set Appropriate Sampling Rates

- High-frequency tasks (>100/s): 1-5% sampling
- Medium-frequency tasks (10-100/s): 10% sampling
- Low-frequency tasks (<10/s): 100% sampling

### 3. Monitor the Monitors

- Regularly run H₀M validation
- Check monitoring system resource usage
- Verify Prometheus endpoint response times

### 4. Use Async I/O

- Never block agent execution for monitoring
- Use background threads for I/O operations
- Batch writes for efficiency

### 5. Establish Baselines

- Run agents for 1 week to establish drift baselines
- Use 95th percentile, not average, for latency thresholds
- Review and adjust thresholds monthly

### 6. Alert Fatigue Prevention

- Set appropriate duration thresholds
- Use severity levels correctly (warning vs critical)
- Route notifications appropriately
- Review and tune alert rules regularly

---

## Support and Contact

**Documentation:** `/Users/nguythe/DevAge/s23g/monitoring/AGENT_MONITORING_SOP.md`
**Issue Tracker:** GitHub Issues (configure)
**Slack Channel:** `#aican-monitoring` (configure)

---

**END OF MASTER SOP**
