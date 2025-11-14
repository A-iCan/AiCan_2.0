# Observability & Golden Signals

## Golden Signals (from Google SRE)

Every service must track these four metrics:

### 1. Latency

**What**: Time to service a request

**Metrics**:
- P50, P95, P99 latency
- Breakdown by endpoint/operation
- Separate success vs error latency

**SLO Target**: P95 ≤ 5 seconds

**Implementation**:
```python
from opentelemetry import trace
from aican.common.obs import init_observability

tracer, meter = init_observability(service_name="aican-agent")

# Record latency
latency_histogram = meter.create_histogram(
    name="agent.operation.latency",
    description="Agent operation latency in seconds",
    unit="s"
)

with tracer.start_as_current_span("execute_directive") as span:
    start = time.time()
    result = execute_directive(directive)
    latency = time.time() - start

    latency_histogram.record(latency, {"operation": "execute_directive"})
    span.set_attribute("latency_ms", latency * 1000)
```

### 2. Traffic

**What**: Demand on the system (requests/second)

**Metrics**:
- Requests per second
- Breakdown by agent type
- Breakdown by operation type

**SLO Target**: Support 10 RPS per agent

**Implementation**:
```python
# Record traffic
request_counter = meter.create_counter(
    name="agent.requests.total",
    description="Total number of agent requests",
    unit="1"
)

request_counter.add(1, {
    "agent_type": "CC",
    "operation": "execute_directive",
    "status": "success"
})
```

### 3. Errors

**What**: Rate of failed requests

**Metrics**:
- Error rate (errors per second)
- Error ratio (errors / total requests)
- Breakdown by error type

**SLO Target**: Error rate < 1%

**Implementation**:
```python
# Record errors
error_counter = meter.create_counter(
    name="agent.errors.total",
    description="Total number of agent errors",
    unit="1"
)

try:
    result = execute_directive(directive)
except Exception as e:
    error_counter.add(1, {
        "error_type": type(e).__name__,
        "operation": "execute_directive"
    })
    span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
    raise
```

### 4. Saturation

**What**: How "full" the service is (resource utilization)

**Metrics**:
- CPU utilization (%)
- Memory utilization (%)
- Queue depth
- Thread pool utilization

**SLO Target**: < 80% utilization at P95

**Implementation**:
```python
import psutil

# Record saturation
cpu_gauge = meter.create_observable_gauge(
    name="system.cpu.utilization",
    description="CPU utilization percentage",
    unit="%"
)

memory_gauge = meter.create_observable_gauge(
    name="system.memory.utilization",
    description="Memory utilization percentage",
    unit="%"
)

def observe_saturation(options):
    yield Observation(psutil.cpu_percent(), {})

meter.register_callback([observe_saturation], [cpu_gauge])
```

## Service Level Objectives (SLOs)

### Tier 1 Services (Critical Path)

| Metric | SLO | Measurement Window |
|--------|-----|-------------------|
| Availability | 99.9% | 30 days |
| P95 Latency | ≤ 5s | 30 days |
| Error Rate | < 0.1% | 30 days |

### Tier 2 Services (Background)

| Metric | SLO | Measurement Window |
|--------|-----|-------------------|
| Availability | 99.0% | 30 days |
| P95 Latency | ≤ 30s | 30 days |
| Error Rate | < 1% | 30 days |

## Alerting Strategy

### Critical Alerts (Page On-Call)

- Error rate > 5% for 5 minutes
- P95 latency > 10s for 5 minutes
- Service down (0 requests for 2 minutes)

### Warning Alerts (Slack/Email)

- Error rate > 1% for 15 minutes
- P95 latency > 5s for 15 minutes
- CPU utilization > 80% for 10 minutes

### Info Alerts (Dashboard Only)

- Error rate > 0.1% for 30 minutes
- P95 latency > 3s for 30 minutes

## OpenTelemetry Collector Configuration

```yaml
# otel-collector-config.yaml
receivers:
  otlp:
    protocols:
      http:
        endpoint: 0.0.0.0:4318
      grpc:
        endpoint: 0.0.0.0:4317

processors:
  batch:
    timeout: 10s
    send_batch_size: 1024

  resource:
    attributes:
      - key: service.environment
        value: production
        action: insert

exporters:
  prometheus:
    endpoint: 0.0.0.0:9090

  jaeger:
    endpoint: jaeger:14250

  logging:
    loglevel: info

service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [batch, resource]
      exporters: [jaeger, logging]

    metrics:
      receivers: [otlp]
      processors: [batch, resource]
      exporters: [prometheus, logging]
```

## Grafana Dashboard

Key panels:

1. **Request Rate** (line chart)
   - Query: `rate(agent_requests_total[5m])`

2. **Error Rate** (line chart)
   - Query: `rate(agent_errors_total[5m]) / rate(agent_requests_total[5m])`

3. **Latency Percentiles** (line chart)
   - Query: `histogram_quantile(0.95, agent_operation_latency_bucket)`

4. **Resource Utilization** (gauge)
   - Query: `system_cpu_utilization`, `system_memory_utilization`

## References

- [Google SRE Book - Monitoring](https://sre.google/sre-book/monitoring-distributed-systems/)
- [OpenTelemetry Python](https://opentelemetry.io/docs/languages/python/)
- [Prometheus Best Practices](https://prometheus.io/docs/practices/)
