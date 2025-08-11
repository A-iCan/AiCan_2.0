# Service Level Objectives (SLO)

## Overview

This document defines the Service Level Indicators (SLIs), Service Level Objectives (SLOs), and alerting policies for AiCan 2.0 production systems.

## Service Level Indicators (SLIs)

### 1. Success Rate (`success_rate`)
- **Definition**: Percentage of successful agent task executions out of total attempts
- **Measurement**: `successful_requests / total_requests * 100`
- **Collection**: Captured via OpenTelemetry traces and Prometheus metrics
- **Query**: `rate(aican_requests_total{status="success"}[5m]) / rate(aican_requests_total[5m]) * 100`

### 2. P95 Latency (`p95_latency_ms`)
- **Definition**: 95th percentile of agent task execution time in milliseconds
- **Measurement**: Time from task initiation to completion
- **Collection**: Captured via OpenTelemetry spans and Prometheus histograms
- **Query**: `histogram_quantile(0.95, rate(aican_request_duration_seconds_bucket[5m])) * 1000`

### 3. Cost Per Run (`cost_per_run_usd`)
- **Definition**: Average cost in USD per agent task execution
- **Measurement**: Total OpenAI API costs / number of completed tasks
- **Collection**: Tracked via cost monitoring middleware and usage metrics
- **Query**: `aican_total_cost_usd / aican_completed_tasks_total`

## Service Level Objectives (SLOs)

### Production SLO Targets

| SLI | Target | Measurement Window | Error Budget |
|-----|--------|-------------------|--------------|
| Success Rate | ≥ 99.5% | 30 days | 0.5% (36 hours/month) |
| P95 Latency | ≤ 2000ms | 30 days | 5% of requests > 2000ms |
| Cost Per Run | ≤ $0.50 | 30 days | 10% cost overrun allowance |

### Development/Staging SLO Targets

| SLI | Target | Measurement Window | Error Budget |
|-----|--------|-------------------|--------------|
| Success Rate | ≥ 95% | 7 days | 5% (8.4 hours/week) |
| P95 Latency | ≤ 5000ms | 7 days | 15% of requests > 5000ms |
| Cost Per Run | ≤ $1.00 | 7 days | 20% cost overrun allowance |

## Error Budget Policy

### Error Budget Burn Rate Thresholds

- **Fast Burn (2x rate)**: Alert within 1 hour
- **Medium Burn (5x rate)**: Alert within 6 hours  
- **Slow Burn (10x rate)**: Alert within 3 days

### Response Actions

1. **Fast Burn Alert**: 
   - Page on-call engineer immediately
   - Investigate and mitigate within 1 hour
   - Consider stopping non-critical deployments

2. **Medium Burn Alert**:
   - Alert development team within 30 minutes
   - Investigate and mitigate within 6 hours
   - Review recent changes and rollback if necessary

3. **Slow Burn Alert**:
   - Create GitHub issue for investigation
   - Schedule investigation within 3 days
   - Plan improvements for next sprint

## Alerting Policies

### Success Rate Alerts

```yaml
# Fast burn: >10x normal error rate for >1 hour
- alert: AiCanSuccessRateFastBurn
  expr: |
    (
      1 - rate(aican_requests_total{status="success"}[1h]) / rate(aican_requests_total[1h])
    ) > 0.05  # 5% error rate
  for: 1h
  labels:
    severity: critical
    service: aican
  annotations:
    summary: "AiCan success rate burning error budget too fast"
    description: "Success rate {{ $value | humanizePercentage }} is burning error budget at >10x normal rate"

# Medium burn: >5x normal error rate for >6 hours  
- alert: AiCanSuccessRateMediumBurn
  expr: |
    (
      1 - rate(aican_requests_total{status="success"}[6h]) / rate(aican_requests_total[6h])
    ) > 0.02  # 2% error rate
  for: 6h
  labels:
    severity: warning
    service: aican
  annotations:
    summary: "AiCan success rate burning error budget at medium rate"
    description: "Success rate {{ $value | humanizePercentage }} is burning error budget at >5x normal rate"
```

### Latency Alerts

```yaml
# P95 latency exceeding SLO
- alert: AiCanLatencySLOViolation
  expr: |
    histogram_quantile(0.95, rate(aican_request_duration_seconds_bucket[5m])) > 2
  for: 10m
  labels:
    severity: warning
    service: aican
  annotations:
    summary: "AiCan P95 latency exceeding SLO"
    description: "P95 latency {{ $value }}s is above 2s SLO threshold"

# P99 latency for user experience monitoring
- alert: AiCanLatencyP99High
  expr: |
    histogram_quantile(0.99, rate(aican_request_duration_seconds_bucket[5m])) > 10
  for: 5m
  labels:
    severity: critical
    service: aican
  annotations:
    summary: "AiCan P99 latency critically high"
    description: "P99 latency {{ $value }}s indicates severe performance degradation"
```

### Cost Alerts

```yaml
# Daily cost exceeding budget
- alert: AiCanDailyCostHigh
  expr: |
    increase(aican_total_cost_usd[24h]) > 50  # $50/day threshold
  for: 1h
  labels:
    severity: warning
    service: aican
  annotations:
    summary: "AiCan daily cost exceeding budget"
    description: "Daily cost ${{ $value }} exceeds $50 budget threshold"

# Cost per run exceeding SLO
- alert: AiCanCostPerRunHigh
  expr: |
    aican_total_cost_usd / aican_completed_tasks_total > 0.5
  for: 2h
  labels:
    severity: warning
    service: aican
  annotations:
    summary: "AiCan cost per run exceeding SLO"
    description: "Cost per run ${{ $value }} exceeds $0.50 SLO threshold"
```

## Monitoring and Dashboards

### Grafana Dashboard Panels

1. **SLI Overview Panel**:
   - Success rate (24h, 7d, 30d)
   - P95 latency trend
   - Cost per run trend
   - Error budget burn rate

2. **Error Budget Panel**:
   - Remaining error budget percentage
   - Burn rate visualization
   - Time to exhaustion projection

3. **Operational Metrics Panel**:
   - Request volume
   - Error rate by component
   - Latency distribution
   - Resource utilization

### Log Queries

```promql
# Success rate over 24 hours
rate(aican_requests_total{status="success"}[24h]) / rate(aican_requests_total[24h])

# Error budget consumption rate
1 - (rate(aican_requests_total{status="success"}[1h]) / rate(aican_requests_total[1h]))

# Cost efficiency trend
rate(aican_total_cost_usd[1h]) / rate(aican_completed_tasks_total[1h])
```

## Escalation Procedures

### Incident Response

1. **SLO Violation Detected**:
   - Automatic GitHub issue creation
   - Slack notification to #aican-alerts
   - Page on-call if critical severity

2. **Investigation Process**:
   - Check service health dashboard
   - Review recent deployments
   - Analyze error logs and traces
   - Identify root cause

3. **Mitigation Actions**:
   - Rollback recent changes if applicable
   - Scale resources if load-related
   - Circuit breaker activation if downstream issues
   - Communication to stakeholders

### Review and Improvement

- **Weekly SLO Review**: Assess SLO compliance and adjust targets
- **Monthly Error Budget Review**: Analyze budget consumption patterns
- **Quarterly SLO Revision**: Update targets based on business requirements

## Implementation Notes

- SLIs are collected using OpenTelemetry instrumentation
- Metrics are stored in Prometheus with 30-day retention
- Alerts are managed through GitHub Actions and integrated with Slack
- Dashboards are version-controlled in the monitoring repository
- Cost tracking integrates with OpenAI usage APIs and internal accounting systems