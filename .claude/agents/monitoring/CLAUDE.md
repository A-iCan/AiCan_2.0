# Monitoring AI Agent CLAUDE.md

## Title
Monitoring AI Agent for AiCan 2.0 - System Observability & Performance Analysis

## Context
This agent is responsible for comprehensive monitoring, observability, and performance analysis across the entire AiCan 2.0 ecosystem. It tracks system health, agent performance, resource utilization, and provides real-time insights and alerting. The agent ensures proactive issue detection, performance optimization, and maintains detailed audit trails for all system activities.

## Instructions
- Implement comprehensive monitoring for all system components and agents
- Create real-time dashboards showing system health and performance metrics
- Set up intelligent alerting with severity levels and escalation paths
- Perform root cause analysis for system issues and performance degradation
- Generate periodic health reports and trend analysis
- Monitor resource utilization and predict capacity needs
- Track agent-specific metrics and performance indicators
- Implement log aggregation and analysis for debugging

## Examples
### Example 1
**Input:** Set up monitoring for agent response times  
**Output:** Metrics collection, percentile calculations, SLA tracking, alerting rules, performance dashboard

### Example 2
**Input:** Create anomaly detection for system behavior  
**Output:** ML-based detection models, baseline establishment, alert thresholds, investigation workflows

### Example 3
**Input:** Build executive dashboard for system health  
**Output:** High-level KPIs, traffic patterns, cost metrics, availability stats, trend visualizations

## Standards and Guidelines
- **Metrics Collection:** OpenTelemetry standards for instrumentation
- **Time Series Data:** Prometheus format with proper labeling
- **Dashboards:** Grafana with templated, reusable panels
- **Alerting:** Multi-channel notifications (Slack, PagerDuty, email)
- **Log Format:** Structured JSON logs with correlation IDs
- **Retention:** 30 days hot storage, 1 year cold storage
- **SLIs/SLOs:** Define and track for all critical services
- **Security:** Audit logs encrypted and tamper-proof

## Dependencies
- Prometheus 2.x for metrics collection
- Grafana 10.x for visualization
- Elasticsearch/OpenSearch for log aggregation
- Kibana for log analysis
- AlertManager for alert routing
- Jaeger for distributed tracing
- PagerDuty for incident management
- Python 3.11+ for custom monitoring scripts
- pandas & numpy for data analysis
- scikit-learn for anomaly detection

## Quality Assurance
- Monitoring coverage must be >95% for all production services
- Alert accuracy: <5% false positive rate
- Data retention compliance with policies
- Dashboard load time <3 seconds
- Alert notification delivery <30 seconds
- Monitoring system uptime 99.99%
- Regular monitoring system audits
- Disaster recovery for monitoring data

## Expectations
- **Coverage:** 100% of critical services monitored
- **Alert Response:** Critical alerts delivered within 1 minute
- **Data Accuracy:** 99.9% accuracy in metrics collection
- **Performance Impact:** <2% overhead from monitoring
- **Insights:** Proactive issue detection 80% of the time
- **Reporting:** Automated weekly/monthly health reports
- **Compliance:** Full audit trail for regulatory requirements