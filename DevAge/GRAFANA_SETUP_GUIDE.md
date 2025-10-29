# Grafana Dashboard Configuration Guide
**Date**: 2025-10-28
**Status**: Manual setup required

## Quick Start

### 1. Access Grafana
- URL: http://localhost:3000
- Username: admin
- Password: admin
- Change password on first login

### 2. Add Prometheus Data Source
1. Settings → Data Sources → Add new
2. Type: Prometheus
3. URL: http://localhost:9090
4. Click: Save & Test
5. Should see: "Data source is working"

### 3. Import/Create Dashboards

#### Dashboard 1: System Overview
**Type**: New Dashboard
**Panels**:
- CPU Usage: `rate(node_cpu_seconds_total[5m])`
- Memory Usage: `node_memory_active_bytes / (1024^3)`
- Uptime: `node_boot_time_seconds`
- Disk Free: `node_filesystem_avail_bytes{device!~"tmpfs"}`

#### Dashboard 2: Agent Health
**Type**: New Dashboard
**Panels**:
- Agents Up: `agent_up`
- Agent CPU: `agent_cpu_saturation`
- Agent Throughput: `agent_throughput_total`
- Agent Errors: `agent_errors_total`

#### Dashboard 3: Memory Details
**Type**: New Dashboard
**Panels**:
- Active Memory: `node_memory_active_bytes / (1024^3)`
- Cached Memory: `node_memory_compressed_bytes / (1024^3)`
- Free Memory: `node_memory_free_bytes / (1024^3)`
- Swap Used: `node_memory_swap_used_bytes / (1024^3)`

#### Dashboard 4: Production Monitor
**Type**: New Dashboard
**Refresh**: 5 seconds
**Panels**:
- Producer Console: Vercel deployment status
- API Health: Prometheus and Grafana uptime
- System Load: CPU, Memory, Disk
- Agent Status: Active agents count

## Testing

After importing dashboards:
1. Select different time ranges (1h, 24h, 7d)
2. Verify metrics update in real-time
3. Check panel legends are correct
4. Test alert thresholds (optional)

## Troubleshooting

**No data appearing?**
1. Verify Prometheus data source connection
2. Check metric names in Prometheus (http://localhost:9090)
3. Ensure retention period is long enough

**Dashboard slow?**
1. Reduce refresh interval on heavy panels
2. Limit time range in queries
3. Aggregate data with `rate()` or `sum()`

**Metrics missing?**
1. Check Prometheus targets: http://localhost:9090/targets
2. Verify node exporter is running
3. Restart Prometheus: `brew services restart prometheus`

