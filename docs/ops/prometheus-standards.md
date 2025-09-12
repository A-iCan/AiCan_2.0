# Prometheus Metrics Standards

## Naming Conventions
- **Counters**: Use `_total` suffix (e.g., `s2_flows_completed_total`)
- **Histograms**: Use `_seconds` for time (e.g., `s2_flow_duration_seconds`)
- **Gauges**: No suffix (e.g., `s2_active_flows`)

## Cardinality Control
- Keep labels low-cardinality (< 1000 unique values)
- Avoid user-generated content in labels
- Use consistent label naming across metrics

## Current S² Metrics
```
# Counters
s2_flows_started_total{status="initiated"}
s2_flows_completed_total{status="success|failure"}

# Histograms  
s2_flow_duration_seconds{phase="t1|t2|t3"}

# Gauges
s2_active_flows
s2_agent_processes
```
