# Observability and Monitoring

This document describes how AiCan implements comprehensive observability to meet audit and SLA requirements. All services are instrumented with OpenTelemetry and integrated into a centralized monitoring stack.

## OpenTelemetry Instrumentation

- Use the OpenTelemetry SDK for logging, metrics and tracing in every service.
- Propagate a unique `trace_id` and `tenant_id` across all agent workflows to correlate events.
- Expose metrics via Prometheus exporters (e.g. request durations, error counts, queue depth).

## Centralized Observability Stack

- Deploy a monitoring stack (Prometheus, Grafana, Tempo/Loki) for scraping, storing and visualizing metrics, logs and traces.
- Dashboards provide real-time views of agent success rates, latency distributions, KRI drift and resource utilization.
- Alerts are defined for SLO breaches (e.g. p95 latency > 2 s, error rate > 1%) and anomaly detection.

## Service‑Level Objectives (SLOs)

- Define SLOs per service (e.g. 99.5% successful orchestrations, < 2 s p95 latency).
- Track error budgets and trigger investigation playbooks when budgets are exhausted.
- Publish SLO dashboards for stakeholders and review them regularly.

## Distributed Tracing

- End-to-end traces capture spans across the orchestrator, agents, connectors and external services.
- Use `trace_id` and `span_id` to correlate logs and metrics for root-cause analysis.
- Export traces to Tempo or Jaeger for sampling and analysis.

## Logging

- Use structured logging (JSON) with fields for `tenant_id`, `risk_id`, `actor_id` and correlation identifiers.
- Send logs to a central log aggregation system (e.g. Loki or Elasticsearch) with appropriate retention and searchable indexes.
- Avoid logging sensitive data; ensure secrets are redacted and compliance requirements are met.

## Audit Reporting

- Observability data supports compliance reporting. Audit exports include timestamps, actors, actions, and event metadata.
- Retain logs and traces according to the retention policy and ensure they are tamper‑evident.
