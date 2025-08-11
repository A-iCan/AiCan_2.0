# Service Level Objectives (SLO) for AiCan 2.0

## Service Level Indicators (SLIs)

### 1. Success Rate
- **Definition**: Percentage of successful agent operations within a time period
- **Measurement**: `successful_operations / total_operations * 100`
- **Collection**: Prometheus metrics from `aican.monitoring.metrics`
- **Query**: `rate(aican_operation_success_total[5m]) / rate(aican_operation_total[5m]) * 100`

### 2. P95 Latency (ms)
- **Definition**: 95th percentile of agent operation response times
- **Measurement**: Time from operation start to completion
- **Collection**: OpenTelemetry spans and Prometheus histograms
- **Query**: `histogram_quantile(0.95, rate(aican_operation_duration_seconds_bucket[5m])) * 1000`

### 3. Cost Per Run (USD)
- **Definition**: Average cost per agent operation execution
- **Measurement**: Total operational costs divided by number of runs
- **Collection**: Cost tracking metrics from providers (OpenAI, infrastructure)
- **Query**: `rate(aican_operation_cost_usd_total[1h]) / rate(aican_operation_total[1h])`

## Service Level Objectives (SLOs)

### Production SLO Targets

| SLI | Target | Time Window | Error Budget |
|-----|--------|-------------|--------------|
| Success Rate | ≥ 99.5% | 30 days | 0.5% (3.6 hours/month) |
| P95 Latency | ≤ 2000ms | 7 days | 5% above threshold |
| Cost Per Run | ≤ $0.50 | 24 hours | 10% above threshold |

### Development SLO Targets

| SLI | Target | Time Window | Error Budget |
|-----|--------|-------------|--------------|
| Success Rate | ≥ 95% | 7 days | 5% (8.4 hours/week) |
| P95 Latency | ≤ 5000ms | 24 hours | 10% above threshold |
| Cost Per Run | ≤ $1.00 | 24 hours | 20% above threshold |

## Error Budget Policy

### Error Budget Calculation
```
Error Budget = (1 - SLO) × Time Window
Remaining Budget = Error Budget - Actual Errors
Budget Burn Rate = Current Error Rate / Error Budget × 100%
```

### Burn Rate Thresholds

#### Fast Burn (Alert immediately)
- **Condition**: >14.4% of error budget consumed in 1 hour
- **Action**: Page on-call, immediate investigation
- **Escalation**: If not resolved in 30 minutes

#### Medium Burn (Alert within hours)
- **Condition**: >6% of error budget consumed in 6 hours
- **Action**: Create high-priority issue, notify team
- **Escalation**: If not resolved in 4 hours

#### Slow Burn (Alert within days)
- **Condition**: >1% of error budget consumed in 24 hours
- **Action**: Create issue, schedule fix in next sprint
- **Escalation**: If trend continues for 3 days

## Alerting Policies

### Success Rate Alerts

#### Critical Alert
```yaml
alert: AiCanSuccessRateCritical
expr: |
  (
    rate(aican_operation_success_total[5m]) / 
    rate(aican_operation_total[5m])
  ) < 0.985
for: 2m
severity: critical
summary: "AiCan success rate below SLO threshold"
description: |
  Success rate is {{ $value | humanizePercentage }} over the last 5 minutes.
  This is below our 99.5% SLO target.
  Error budget burn rate: {{ $labels.burn_rate }}%
```

#### Warning Alert
```yaml
alert: AiCanSuccessRateWarning
expr: |
  (
    rate(aican_operation_success_total[30m]) / 
    rate(aican_operation_total[30m])
  ) < 0.99
for: 5m
severity: warning
summary: "AiCan success rate approaching SLO threshold"
```

### Latency Alerts

#### Critical Alert
```yaml
alert: AiCanLatencyCritical
expr: |
  histogram_quantile(0.95, 
    rate(aican_operation_duration_seconds_bucket[5m])
  ) > 2.0
for: 3m
severity: critical
summary: "AiCan P95 latency above SLO threshold"
description: |
  P95 latency is {{ $value }}s over the last 5 minutes.
  This exceeds our 2000ms SLO target.
```

#### Warning Alert
```yaml
alert: AiCanLatencyWarning
expr: |
  histogram_quantile(0.95, 
    rate(aican_operation_duration_seconds_bucket[15m])
  ) > 1.5
for: 5m
severity: warning
summary: "AiCan P95 latency elevated"
```

### Cost Alerts

#### Critical Alert
```yaml
alert: AiCanCostCritical
expr: |
  (
    rate(aican_operation_cost_usd_total[1h]) / 
    rate(aican_operation_total[1h])
  ) > 0.55
for: 5m
severity: critical
summary: "AiCan cost per run above SLO threshold"
description: |
  Cost per run is ${{ $value }} over the last hour.
  This exceeds our $0.50 SLO target.
```

## Monitoring Dashboards

### Executive Dashboard
- **URL**: `/dashboards/aican-executive`
- **Metrics**: SLO compliance, error budget status, cost trends
- **Update Frequency**: Real-time
- **Audience**: Leadership, product management

### Operations Dashboard
- **URL**: `/dashboards/aican-operations`
- **Metrics**: Detailed SLIs, alert status, system health
- **Update Frequency**: Real-time
- **Audience**: SRE, DevOps, on-call engineers

### Business Dashboard
- **URL**: `/dashboards/aican-business`
- **Metrics**: Usage patterns, cost efficiency, user satisfaction
- **Update Frequency**: Hourly
- **Audience**: Business stakeholders, finance

## SLO Review Process

### Weekly SLO Review
- **When**: Every Monday 10:00 AM UTC
- **Attendees**: SRE lead, Product owner, Engineering lead
- **Agenda**:
  1. Previous week SLO performance
  2. Error budget consumption analysis
  3. Incident post-mortems
  4. SLO target adjustments if needed

### Monthly SLO Business Review
- **When**: First Tuesday of each month
- **Attendees**: Director level and above
- **Agenda**:
  1. Monthly SLO trends
  2. Business impact analysis
  3. Investment prioritization
  4. Customer impact metrics

## SLO Implementation

### Metrics Collection
```python
# Example metrics in aican/monitoring/slo_metrics.py
from prometheus_client import Counter, Histogram, Gauge

# Success rate metrics
operation_total = Counter(
    'aican_operation_total',
    'Total number of agent operations',
    ['agent_type', 'operation', 'environment']
)

operation_success_total = Counter(
    'aican_operation_success_total', 
    'Total number of successful agent operations',
    ['agent_type', 'operation', 'environment']
)

# Latency metrics
operation_duration = Histogram(
    'aican_operation_duration_seconds',
    'Duration of agent operations',
    ['agent_type', 'operation', 'environment'],
    buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0]
)

# Cost metrics
operation_cost = Counter(
    'aican_operation_cost_usd_total',
    'Total cost of agent operations in USD',
    ['agent_type', 'operation', 'provider', 'environment']
)

# Error budget metrics
error_budget_remaining = Gauge(
    'aican_error_budget_remaining',
    'Remaining error budget percentage',
    ['sli_type', 'time_window']
)
```

### Alert Manager Configuration
```yaml
# alertmanager.yml
global:
  slack_api_url: '{{ .SlackWebhookURL }}'

route:
  group_by: ['alertname', 'severity']
  group_wait: 10s
  group_interval: 10s
  repeat_interval: 12h
  receiver: 'aican-slo-alerts'
  routes:
  - match:
      severity: critical
    receiver: 'aican-critical'
  - match:
      severity: warning
    receiver: 'aican-warning'

receivers:
- name: 'aican-critical'
  slack_configs:
  - channel: '#aican-alerts'
    title: 'CRITICAL: AiCan SLO Violation'
    text: '{{ range .Alerts }}{{ .Annotations.description }}{{ end }}'
    actions:
    - type: button
      text: 'View Dashboard'
      url: 'https://monitoring.aican.ai/dashboards/aican-operations'
    - type: button
      text: 'Create Incident'
      url: 'https://incidents.aican.ai/create'

- name: 'aican-warning'
  slack_configs:
  - channel: '#aican-monitoring'
    title: 'WARNING: AiCan SLO Alert'
    text: '{{ range .Alerts }}{{ .Annotations.description }}{{ end }}'
```

## Compliance and Reporting

### Monthly SLO Report
- **Format**: Automated PDF/email report
- **Recipients**: All stakeholders
- **Content**: 
  - SLO compliance percentage
  - Error budget consumption
  - Incident summaries
  - Improvement recommendations

### Quarterly SLO Review
- **Format**: Executive presentation
- **Content**:
  - SLO performance trends
  - Business impact analysis
  - SLO target recommendations
  - Investment proposals for reliability improvements

---

**Version**: 1.0  
**Last Updated**: {{ now }}  
**Next Review**: {{ add_days now 30 }}  
**Owner**: SRE Team  
**Approver**: Engineering Director