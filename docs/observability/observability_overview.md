# AiCan Observability Stack - MLOps Integration

**Date:** 2025-11-17
**Status:** INTEGRATED (Infrastructure Ready, Wiring Required)
**Framework:** Golden Signals (RED) + Agentic Metrics

## Executive Summary

AiCan's observability stack follows industry best practices from Google (SRE), AWS (CloudWatch), Microsoft (Azure Monitor), and Salesforce (Einstein Analytics). The **instrumentation code exists**, but the **monitoring stack integration** (Prometheus/Grafana or Cloud Monitoring) requires final wiring.

## Current State (KEEP)

### Metrics Instrumentation (READY)

**Location:** `aican/monitoring/`

| Component | Purpose | Status |
|-----------|---------|--------|
| `metrics_collector.py` | Token usage, costs, latencies | ✅ Implemented |
| `golden_signals.py` | RED (Requests, Errors, Duration) | ✅ Implemented |
| `agentic_monitoring_2025.py` | Agent-specific monitoring | ✅ Implemented |
| `otel_agent.py` | OpenTelemetry integration | ✅ Implemented |

### Metrics Exposed (Canonical API)

**Endpoint:** `GET /metrics` (Prometheus format)

**Core Metrics:**
```prometheus
# Request rate
aican_requests_total{method="POST", endpoint="/workflow/execute", status="200"}

# Error rate
aican_errors_total{method="POST", endpoint="/agent/execute", error_type="timeout"}

# Duration (histogram)
aican_request_duration_seconds_bucket{endpoint="/health", le="0.1"} 42
aican_request_duration_seconds_bucket{endpoint="/health", le="0.5"} 95
aican_request_duration_seconds_bucket{endpoint="/health", le="1.0"} 100

# Agent-specific
aican_agent_success_rate{agent_id="product_agent_h59"} 0.95
aican_agent_latency_p95_ms{agent_id="email_agent"} 1200
aican_agent_token_usage{agent_id="taa_agent", model="claude-3-opus"} 15420
aican_agent_cost_usd{agent_id="sales_agent"} 0.45
```

### Health Checks (READY)

**Endpoint:** `GET /health`

**Response:**
```json
{
  "status": "ok",
  "timestamp": "2025-11-17T10:00:00Z",
  "version": "1.0.0",
  "uptime_seconds": 3600
}
```

**Dockerfile Health Check:**
```dockerfile
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/health').read()" || exit 1
```

## Integration Patterns (INTEGRATE)

### Option 1: Google Cloud Monitoring (Recommended for Cloud Run)

**Advantages:**
- Native Cloud Run integration (zero-config scraping)
- Built-in dashboards and alerting
- No infrastructure to manage
- Auto-scaling metrics storage

**Setup:**

1. **Enable Prometheus Metrics Export:**
```python
# aican/api.py (already has Prometheus instrumentation)
from prometheus_client import make_asgi_app

# Mount Prometheus metrics at /metrics
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)
```

2. **Cloud Run Configuration:**
```bash
gcloud run services update aican-api \
  --set-env-vars "PROMETHEUS_MULTIPROC_DIR=/tmp/prometheus" \
  --annotation "run.googleapis.com/cpu-throttling=false" \
  --region us-central1
```

3. **Cloud Monitoring Dashboard:**
   - Navigate to Cloud Console → Monitoring → Dashboards
   - Create dashboard with Metrics Explorer
   - Query: `prometheus.googleapis.com/aican_requests_total/counter`

**Cost:** ~$0.50/GB ingestion, ~$2.50/month per Cloud Run service (typical)

### Option 2: Self-Hosted Prometheus + Grafana

**Advantages:**
- Full control over retention and queries
- Advanced visualization (Grafana)
- On-premises or hybrid cloud support

**Setup:**

1. **Deploy Prometheus (Docker Compose):**
```yaml
# docker-compose.prometheus.yml
version: '3.8'
services:
  prometheus:
    image: prom/prometheus:latest
    ports:
      - "9090:9090"
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.retention.time=30d'

  grafana:
    image: grafana/grafana:latest
    ports:
      - "3000:3000"
    volumes:
      - grafana_data:/var/lib/grafana
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin

volumes:
  prometheus_data:
  grafana_data:
```

2. **Prometheus Configuration:**
```yaml
# prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'aican-api'
    static_configs:
      - targets: ['aican-api.run.app:443']
    scheme: https
    metrics_path: /metrics
```

3. **Grafana Dashboard:**
   - Import Dashboard ID: 1860 (Node Exporter) or create custom
   - Add Prometheus datasource: `http://prometheus:9090`
   - Create panels for `aican_*` metrics

**Cost:** ~$50/month (2 vCPU, 4GB RAM VM for Prometheus + Grafana)

### Option 3: OpenTelemetry Collector (Enterprise)

**Advantages:**
- Vendor-agnostic (export to any backend: Prometheus, Datadog, New Relic, Honeycomb)
- Distributed tracing (spans across agents)
- Advanced sampling and filtering

**Setup:**

1. **Deploy OTel Collector:**
```yaml
# otel-collector-config.yaml
receivers:
  prometheus:
    config:
      scrape_configs:
        - job_name: 'aican-api'
          scrape_interval: 10s
          static_configs:
            - targets: ['aican-api:8080']

exporters:
  prometheus:
    endpoint: "0.0.0.0:8889"
  googlecloud:
    project: "your-gcp-project"

service:
  pipelines:
    metrics:
      receivers: [prometheus]
      exporters: [prometheus, googlecloud]
```

2. **Agent Integration:**
```python
# aican/monitoring/otel_agent.py (already exists)
from opentelemetry import metrics
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader

# Configure OTel
meter_provider = MeterProvider(
    metric_readers=[
        PeriodicExportingMetricReader(exporter=OTLPMetricExporter())
    ]
)
metrics.set_meter_provider(meter_provider)
```

**Cost:** Variable ($0-500/month depending on backend and volume)

## Golden Signals Implementation (Google SRE)

### RED Metrics (Requests, Errors, Duration)

**1. Request Rate:**
```python
# aican/monitoring/golden_signals.py
from prometheus_client import Counter

requests_total = Counter(
    'aican_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

@app.middleware("http")
async def track_requests(request: Request, call_next):
    response = await call_next(request)
    requests_total.labels(
        method=request.method,
        endpoint=request.url.path,
        status=response.status_code
    ).inc()
    return response
```

**2. Error Rate:**
```python
errors_total = Counter(
    'aican_errors_total',
    'Total errors',
    ['method', 'endpoint', 'error_type']
)

@app.exception_handler(Exception)
async def handle_exception(request: Request, exc: Exception):
    errors_total.labels(
        method=request.method,
        endpoint=request.url.path,
        error_type=type(exc).__name__
    ).inc()
    raise
```

**3. Duration (Latency):**
```python
from prometheus_client import Histogram

request_duration = Histogram(
    'aican_request_duration_seconds',
    'Request duration in seconds',
    ['endpoint'],
    buckets=[0.1, 0.5, 1.0, 2.5, 5.0, 10.0]
)

@app.middleware("http")
async def track_duration(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    duration = time.time() - start_time
    request_duration.labels(endpoint=request.url.path).observe(duration)
    return response
```

## Agentic Metrics (2025 Best Practices)

### Per-Agent Success Rate

**Use Case:** Track which agents are performing well

**Implementation:**
```python
# aican/monitoring/agentic_monitoring_2025.py
agent_success_rate = Gauge(
    'aican_agent_success_rate',
    'Agent success rate (0-1)',
    ['agent_id']
)

def track_agent_execution(agent_id: str, success: bool):
    current_rate = agent_success_rate.labels(agent_id=agent_id)._value.get() or 0.0
    # Exponential moving average (alpha=0.1)
    new_rate = 0.9 * current_rate + 0.1 * (1.0 if success else 0.0)
    agent_success_rate.labels(agent_id=agent_id).set(new_rate)
```

### Token Usage & Cost

**Use Case:** Monitor LLM costs and enforce budgets

**Implementation:**
```python
# aican/monitoring/metrics_collector.py
agent_token_usage = Counter(
    'aican_agent_token_usage',
    'Total tokens consumed',
    ['agent_id', 'model']
)

agent_cost_usd = Counter(
    'aican_agent_cost_usd',
    'Total cost in USD',
    ['agent_id', 'model']
)

def track_llm_call(agent_id: str, model: str, tokens: int, cost: float):
    agent_token_usage.labels(agent_id=agent_id, model=model).inc(tokens)
    agent_cost_usd.labels(agent_id=agent_id, model=model).inc(cost)
```

### Workflow Phase Durations

**Use Case:** Identify bottlenecks in multi-step workflows

**Implementation:**
```python
workflow_phase_duration = Histogram(
    'aican_workflow_phase_duration_seconds',
    'Duration of each workflow phase',
    ['workflow_id', 'phase'],
    buckets=[1, 5, 10, 30, 60, 120]
)

async def execute_workflow_phase(workflow_id: str, phase: str):
    start_time = time.time()
    try:
        result = await phase_logic()
    finally:
        duration = time.time() - start_time
        workflow_phase_duration.labels(
            workflow_id=workflow_id,
            phase=phase
        ).observe(duration)
```

## Alerting Rules (Example)

### High Error Rate Alert

**Prometheus Alert:**
```yaml
# alerts.yml
groups:
  - name: aican_alerts
    rules:
      - alert: HighErrorRate
        expr: |
          rate(aican_errors_total[5m]) > 0.05
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High error rate detected"
          description: "Error rate is {{ $value }} errors/sec"
```

### Agent Failure Alert

```yaml
- alert: AgentFailureRate
  expr: |
    aican_agent_success_rate < 0.8
  for: 10m
  labels:
    severity: critical
  annotations:
    summary: "Agent {{ $labels.agent_id }} success rate below 80%"
```

### Budget Overrun Alert

```yaml
- alert: CostOverrun
  expr: |
    increase(aican_agent_cost_usd[1h]) > 10.0
  labels:
    severity: critical
  annotations:
    summary: "LLM cost exceeded $10/hour"
```

## Next Steps (USER ACTION)

### Immediate (P0)

1. **Choose Monitoring Backend:**
   - Cloud Monitoring (easiest for Cloud Run)
   - Prometheus + Grafana (most flexible)
   - OpenTelemetry (enterprise/multi-cloud)

2. **Wire /metrics Endpoint:**
   - Verify `GET https://aican-api-XXX.run.app/metrics` returns Prometheus format
   - If not, add `prometheus_client` middleware to `aican/api.py`

3. **Create Initial Dashboard:**
   - Requests/sec, Error rate, P95 latency (Golden Signals)
   - Agent success rate, Token usage, Cost tracking

### Short-term (P1)

4. **Set Up Alerting:**
   - High error rate (>5% over 5 minutes)
   - Agent failure (success rate < 80%)
   - Cost overrun (>$10/hour)

5. **Add Distributed Tracing:**
   - Instrument agent-to-agent calls with OpenTelemetry spans
   - Visualize full request flow (API → Orchestrator → Agent → LLM)

6. **Create Runbooks:**
   - Document alert response procedures
   - Define SLOs (Service Level Objectives): 99.5% uptime, P95 < 5s, etc.

### Long-term (P2)

7. **Advanced Analytics:**
   - Anomaly detection (ML-based alerting)
   - Cost attribution (per-customer, per-workflow)
   - A/B test result visualization (H0M experiment outcomes)

8. **Compliance Logging:**
   - Audit logs for agent decisions (GDPR/SOC2)
   - Retention policies (30 days hot, 1 year cold)

## Industry Alignment

### Google SRE (Site Reliability Engineering)

- **Golden Signals:** RED metrics (Requests, Errors, Duration) implemented
- **Health Checks:** Liveness and readiness probes configured
- **SLIs/SLOs:** Framework ready (need to define targets)

### AWS CloudWatch / Azure Monitor

- **Unified Logging:** stdout/stderr captured by Cloud Run → Cloud Logging
- **Metrics Namespace:** `aican.*` prefix for all custom metrics
- **Log Correlation:** Trace IDs for distributed request tracking

### Meta Gatekeeper / Salesforce Einstein

- **Feature Flags + Metrics:** Agent-specific success rates enable gradual rollout
- **Real-time Dashboards:** Prometheus + Grafana for live system state
- **Automated Remediation:** Future: Auto-scale agents based on queue depth

## References

- **Canonical API:** `/home/user/AiCan_2.0/aican/api.py:120-140` (metrics endpoint)
- **Monitoring Code:** `/home/user/AiCan_2.0/aican/monitoring/`
- **CLAUDE.md:** § 7. Monitoring & Observability
- **Prometheus Best Practices:** https://prometheus.io/docs/practices/naming/
- **Google SRE Book:** Chapter 6 - Monitoring Distributed Systems

## Appendix: Quick Start Commands

```bash
# 1. Verify /metrics endpoint exists
curl https://aican-api-XXX.run.app/metrics

# 2. Local Prometheus + Grafana (Docker Compose)
docker-compose -f docker-compose.prometheus.yml up -d

# 3. Access Grafana
open http://localhost:3000
# Login: admin / admin

# 4. Add Prometheus datasource
# URL: http://prometheus:9090

# 5. Create dashboard
# Query: rate(aican_requests_total[5m])
```
