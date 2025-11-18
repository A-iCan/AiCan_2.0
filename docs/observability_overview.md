# AiCan Observability Overview

**Version:** 1.0.0
**Last Updated:** 2025-11-17
**Status:** Production Ready

## Executive Summary

AiCan API exposes comprehensive observability through:
- **Prometheus metrics** at `/metrics` endpoint
- **Structured JSON logging** via structlog
- **OpenTelemetry distributed tracing** integration
- **Health checks** at `/health` endpoint

This document describes how to integrate these with production monitoring stacks.

---

## Table of Contents

1. [Metrics Exposition](#metrics-exposition)
2. [Prometheus Integration](#prometheus-integration)
3. [Cloud Monitoring (GCP)](#cloud-monitoring-gcp)
4. [Grafana Dashboards](#grafana-dashboards)
5. [Health Checks](#health-checks)
6. [Distributed Tracing](#distributed-tracing)
7. [Logging](#logging)

---

## Metrics Exposition

### Available Metrics

The `/metrics` endpoint exposes Prometheus-format metrics including:

**Request Metrics:**
- `http_requests_total` - Total HTTP requests (counter)
  - Labels: `method`, `endpoint`, `status_code`
- `http_request_duration_seconds` - Request latency (histogram)
  - Labels: `method`, `endpoint`
- `http_requests_in_flight` - Active requests (gauge)

**Agent Metrics:**
- `agent_executions_total` - Total agent executions (counter)
  - Labels: `agent_id`, `status`
- `agent_execution_duration_seconds` - Agent execution time (histogram)
  - Labels: `agent_id`
- `agent_errors_total` - Agent errors (counter)
  - Labels: `agent_id`, `error_type`

**Workflow Metrics:**
- `workflow_executions_total` - Total workflow executions (counter)
  - Labels: `workflow_id`, `status`
- `workflow_duration_seconds` - Workflow execution time (histogram)
  - Labels: `workflow_id`

**Cost Metrics:**
- `llm_tokens_total` - Total LLM tokens consumed (counter)
  - Labels: `model`, `operation`
- `llm_cost_usd_total` - Total LLM cost in USD (counter)
  - Labels: `model`

**System Metrics:**
- `python_info` - Python runtime information
- `process_cpu_seconds_total` - CPU time
- `process_resident_memory_bytes` - Memory usage

### Accessing Metrics

**Curl:**
```bash
curl https://aican-api-1074481787419.us-central1.run.app/metrics
```

**Python:**
```python
import requests

response = requests.get("https://aican-api.run.app/metrics")
print(response.text)
```

**SDK:**
```python
from aican_client import AicanClient

client = AicanClient(base_url="https://aican-api.run.app")
metrics = client.metrics()
print(metrics)
```

---

## Prometheus Integration

### Option 1: Prometheus Scrape Configuration

Add to `prometheus.yml`:

```yaml
scrape_configs:
  - job_name: 'aican-api'
    scrape_interval: 30s
    scrape_timeout: 10s
    metrics_path: '/metrics'
    scheme: https
    static_configs:
      - targets:
          - 'aican-api-1074481787419.us-central1.run.app'
    # Optional: Add authentication
    bearer_token: 'your-api-key-here'
```

### Option 2: Prometheus in Kubernetes

Deploy Prometheus operator with ServiceMonitor:

```yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: aican-api
  namespace: monitoring
spec:
  selector:
    matchLabels:
      app: aican-api
  endpoints:
    - port: http
      path: /metrics
      interval: 30s
```

### Example Prometheus Queries

**Request Rate (RPS):**
```promql
rate(http_requests_total{job="aican-api"}[5m])
```

**Error Rate:**
```promql
rate(http_requests_total{job="aican-api",status_code=~"5.."}[5m])
```

**P95 Latency:**
```promql
histogram_quantile(0.95,
  rate(http_request_duration_seconds_bucket{job="aican-api"}[5m])
)
```

**Agent Success Rate:**
```promql
sum(rate(agent_executions_total{status="success"}[5m]))
/
sum(rate(agent_executions_total[5m]))
```

---

## Cloud Monitoring (GCP)

### Option 1: Cloud Run Metrics

Cloud Run automatically exports metrics to Cloud Monitoring:
- Request count
- Request latency
- Container CPU/Memory utilization
- Instance count

**Access:** https://console.cloud.google.com/monitoring → Metrics Explorer

### Option 2: Custom Metrics via OpenTelemetry

Export custom metrics to Cloud Monitoring using OpenTelemetry:

1. **Enable Cloud Monitoring API:**
```bash
gcloud services enable monitoring.googleapis.com
```

2. **Configure in aican/api.py:**

The API already has OpenTelemetry SDK installed. To export to Cloud Monitoring, add:

```python
from opentelemetry.exporter.cloud_monitoring import CloudMonitoringMetricsExporter
from opentelemetry.sdk.metrics import MeterProvider

# In startup event:
exporter = CloudMonitoringMetricsExporter(
    project_id="your-gcp-project-id"
)
provider = MeterProvider(metric_readers=[PeriodicExportingMetricReader(exporter)])
```

3. **View in Cloud Console:**

Navigate to: Cloud Console → Monitoring → Metrics Explorer → Select custom metrics

### Alerting Policies

Create Cloud Monitoring alerts:

**High Error Rate:**
```yaml
displayName: "AiCan API - High Error Rate"
conditions:
  - displayName: "Error rate > 5%"
    conditionThreshold:
      filter: 'metric.type="run.googleapis.com/request_count" AND resource.type="cloud_run_revision" AND metric.label.response_code_class="5xx"'
      aggregations:
        - alignmentPeriod: 60s
          perSeriesAligner: ALIGN_RATE
      comparison: COMPARISON_GT
      thresholdValue: 0.05
      duration: 300s
```

**High Latency:**
```yaml
displayName: "AiCan API - High Latency"
conditions:
  - displayName: "P95 latency > 5s"
    conditionThreshold:
      filter: 'metric.type="run.googleapis.com/request_latencies" AND resource.type="cloud_run_revision"'
      aggregations:
        - alignmentPeriod: 60s
          perSeriesAligner: ALIGN_DELTA
          crossSeriesReducer: REDUCE_PERCENTILE_95
      comparison: COMPARISON_GT
      thresholdValue: 5000  # milliseconds
      duration: 300s
```

---

## Grafana Dashboards

### Sample Dashboard JSON

Create a Grafana dashboard for AiCan API:

**Key Panels:**
1. **Request Rate (RPS)** - Time series of `rate(http_requests_total[5m])`
2. **Error Rate** - Time series of error % by status code
3. **P50/P95/P99 Latency** - Histogram quantiles
4. **Agent Executions** - Success vs failure rate
5. **LLM Costs** - Time series of `rate(llm_cost_usd_total[1h])`
6. **Active Requests** - Gauge of `http_requests_in_flight`

**Example Panel Query (PromQL):**
```json
{
  "targets": [
    {
      "expr": "rate(http_requests_total{job=\"aican-api\"}[5m])",
      "legendFormat": "{{method}} {{endpoint}}",
      "refId": "A"
    }
  ],
  "title": "Request Rate (RPS)",
  "type": "graph"
}
```

### Import Pre-built Dashboard

(Future: Publish Grafana dashboard JSON to `docs/grafana/aican-api-dashboard.json`)

---

## Health Checks

### Endpoint: GET /health

**Response Format:**
```json
{
  "status": "healthy",
  "timestamp": "2025-11-17T12:00:00Z",
  "version": "0.1.0",
  "uptime_seconds": 3600
}
```

### Kubernetes Liveness/Readiness Probes

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: aican-api
spec:
  containers:
    - name: api
      image: aican-api:latest
      livenessProbe:
        httpGet:
          path: /health
          port: 8080
        initialDelaySeconds: 30
        periodSeconds: 10
        timeoutSeconds: 5
        failureThreshold: 3
      readinessProbe:
        httpGet:
          path: /health
          port: 8080
        initialDelaySeconds: 10
        periodSeconds: 5
        timeoutSeconds: 3
        failureThreshold: 2
```

### Cloud Run Health Checks

Cloud Run automatically uses the container's health check (defined in Dockerfile.production).

To customize:
```bash
gcloud run services update aican-api \
  --startup-cpu-boost \
  --port 8080 \
  --http2
```

---

## Distributed Tracing

### OpenTelemetry Integration

AiCan API uses OpenTelemetry SDK for distributed tracing.

**Current Status:** OpenTelemetry SDK installed, not yet exporting traces.

**To Enable (Future Work):**

1. **Add OTLP Exporter:**
```python
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

# Configure tracer
provider = TracerProvider()
processor = BatchSpanProcessor(OTLPSpanExporter(
    endpoint="https://your-collector:4317"
))
provider.add_span_processor(processor)
trace.set_tracer_provider(provider)
```

2. **Instrument FastAPI:**
```python
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

FastAPIInstrumentor.instrument_app(app)
```

3. **Export to:**
   - Google Cloud Trace (GCP)
   - Jaeger
   - Zipkin
   - Datadog APM

### Example Trace Visualization

A typical request trace would show:
```
HTTP Request (5.2s)
├─ Agent Execution (4.8s)
│  ├─ LLM Call to Claude (3.5s)
│  ├─ Database Query (0.2s)
│  └─ Response Processing (1.1s)
└─ Response Serialization (0.4s)
```

---

## Logging

### Structured JSON Logging

AiCan API uses `structlog` for structured logging.

**Log Format:**
```json
{
  "event": "workflow_executed",
  "level": "info",
  "timestamp": "2025-11-17T12:00:00.123456Z",
  "workflow_id": "w-12345",
  "duration_ms": 4500,
  "status": "success",
  "correlation_id": "req-abc123"
}
```

### Log Aggregation

**Option 1: Cloud Logging (GCP)**

Cloud Run automatically sends logs to Cloud Logging. View at:
```
https://console.cloud.google.com/logs/query
```

**Example Query:**
```
resource.type="cloud_run_revision"
resource.labels.service_name="aican-api"
jsonPayload.level="error"
```

**Option 2: ELK Stack (Elasticsearch/Logstash/Kibana)**

Forward logs to Logstash:
```conf
input {
  http {
    port => 5000
    codec => json
  }
}

filter {
  # Parse structlog JSON
  json {
    source => "message"
  }
}

output {
  elasticsearch {
    hosts => ["elasticsearch:9200"]
    index => "aican-logs-%{+YYYY.MM.dd}"
  }
}
```

**Option 3: Datadog Logs**

Install Datadog Agent and configure log forwarding.

---

## Quick Start Checklist

- [ ] Confirm `/metrics` endpoint is accessible
- [ ] Set up Prometheus scraping (or Cloud Monitoring)
- [ ] Create Grafana dashboard (or Cloud Monitoring dashboard)
- [ ] Configure health check alerts (uptime monitoring)
- [ ] Set up log aggregation (Cloud Logging or ELK)
- [ ] (Optional) Enable distributed tracing with OTLP exporter

---

## Recommended Alerts

1. **Error Rate > 5%** for 5 minutes
2. **P95 Latency > 5s** for 5 minutes (violates F²S² principle)
3. **Health Check Failures** (3 consecutive failures)
4. **LLM Cost Spike** (>2x daily average)
5. **Agent Failure Rate > 10%** for 10 minutes

---

## References

- FastAPI Metrics: https://prometheus.io/docs/guides/go-application/
- Cloud Monitoring: https://cloud.google.com/monitoring/docs
- OpenTelemetry: https://opentelemetry.io/docs/instrumentation/python/
- Grafana Dashboards: https://grafana.com/grafana/dashboards/

---

## Next Steps

1. **Deploy Prometheus** (or use Cloud Monitoring) to scrape `/metrics`
2. **Create dashboards** with key RED metrics (Requests, Errors, Duration)
3. **Set up alerting** for SLO violations
4. **Enable tracing** for debugging complex workflows
5. **Integrate logs** with centralized logging system

For questions or support, contact the DevOps team or file an issue.
