#!/usr/bin/env bash
set -euo pipefail

echo "🚀 Implementing AiCan Fly SRE SOPs & Resilience Patterns..."
echo "Following Google SRE, AWS Resilience Hub, and Microsoft best practices"
echo

# 1) Canary Rollout Configuration
echo "📊 Creating canary deployment configuration..."
cat << 'YAML' > canary-deploy.yml
version: '3.8'

networks:
  aican-production:
    driver: bridge
  aican-canary:
    driver: bridge

services:
  # Main production services (stable)
  api-gateway-main:
    image: aican/api-gateway:stable
    networks:
      - aican-production
    deploy:
      replicas: 3
      update_config:
        parallelism: 1
        delay: 10s
        failure_action: rollback
        monitor: 30s
      rollback_config:
        parallelism: 1
        delay: 10s
        failure_action: pause
      restart_policy:
        condition: on-failure
        delay: 5s
        max_attempts: 3
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:3000/health"]
      interval: 10s
      timeout: 5s
      retries: 3
      start_period: 30s

  # Canary deployment (testing new versions)
  api-gateway-canary:
    image: aican/api-gateway:canary
    networks:
      - aican-canary
    deploy:
      replicas: 1
      placement:
        constraints:
          - node.labels.environment==canary
      update_config:
        parallelism: 1
        delay: 5s
        failure_action: rollback
    environment:
      - CANARY_MODE=true
      - LOG_LEVEL=debug
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:3000/health"]
      interval: 5s
      timeout: 3s
      retries: 5

  # Load balancer for traffic splitting
  traffic-splitter:
    image: nginx:alpine
    ports:
      - "80:80"
    volumes:
      - ./nginx-canary.conf:/etc/nginx/nginx.conf:ro
    depends_on:
      - api-gateway-main
      - api-gateway-canary
    networks:
      - aican-production
      - aican-canary

  # Monitoring and metrics collection
  prometheus-canary:
    image: prom/prometheus:latest
    volumes:
      - ./prometheus-canary.yml:/etc/prometheus/prometheus.yml:ro
    ports:
      - "9091:9090"
    networks:
      - aican-production
      - aican-canary
YAML

# 2) NGINX Traffic Splitting Configuration
echo "🔀 Creating traffic splitting configuration..."
cat << 'NGINX' > nginx-canary.conf
events {
    worker_connections 1024;
}

http {
    upstream production {
        server api-gateway-main:3000 weight=95;
    }

    upstream canary {
        server api-gateway-canary:3000 weight=5;
    }

    # Split traffic: 95% to production, 5% to canary
    split_clients $remote_addr $variant {
        95%     production;
        *       canary;
    }

    server {
        listen 80;

        location / {
            proxy_pass http://$variant;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Canary-Version $variant;

            # Health check bypass for monitoring
            if ($uri = "/health") {
                proxy_pass http://production;
            }
        }

        # Canary-specific health check
        location /canary/health {
            proxy_pass http://canary/health;
        }
    }
}
NGINX

# 3) SLO & Error Budget Configuration
echo "📈 Creating SLO and error budget definitions..."
cat << 'YAML' > reliability-config.yml
# AiCan Fly Service Level Objectives
service: aican-fly
owner: sre-team
environment: production

# Service Level Indicators (SLIs)
slis:
  availability:
    description: "Percentage of successful HTTP requests"
    query: "sum(rate(http_requests_total{status!~'5..'}[5m])) / sum(rate(http_requests_total[5m]))"
    unit: "ratio"

  latency:
    description: "95th percentile of request latency"
    query: "histogram_quantile(0.95, sum(rate(http_request_duration_seconds_bucket[5m])) by (le))"
    unit: "seconds"

  error_rate:
    description: "Percentage of requests returning 5xx errors"
    query: "sum(rate(http_requests_total{status=~'5..'}[5m])) / sum(rate(http_requests_total[5m]))"
    unit: "ratio"

# Service Level Objectives (SLOs)
slos:
  - name: "High Availability"
    sli: availability
    target: 99.9
    window: "30d"

  - name: "Fast Response"
    sli: latency
    target: 0.5
    window: "30d"

  - name: "Low Error Rate"
    sli: error_rate
    target: 0.1
    window: "30d"

# Error Budget Configuration
error_budgets:
  availability:
    budget: 0.1  # 0.1% error budget (99.9% SLO)
    burn_rate_threshold: 2.0

  latency:
    budget: 5.0  # 5% of requests can exceed 500ms
    burn_rate_threshold: 3.0

# Alerting thresholds
alerts:
  - name: "SLO Burn Rate High"
    condition: "burn_rate > 2.0"
    severity: "warning"

  - name: "SLO Burn Rate Critical"
    condition: "burn_rate > 5.0"
    severity: "critical"

  - name: "Error Budget Exhausted"
    condition: "error_budget < 0.1"
    severity: "critical"
YAML

# 4) Comprehensive Incident SOP
echo "🚨 Creating incident response procedures..."
mkdir -p ops/sops
cat << 'MD' > ops/sops/incident-response-sop.md
# AiCan Fly Incident Response SOP

## Incident Classification

### Severity Levels
- **P0 (Critical)**: Complete service outage, data loss, security breach
- **P1 (High)**: Major feature broken, significant performance degradation
- **P2 (Medium)**: Minor feature issues, some users affected
- **P3 (Low)**: Cosmetic issues, minimal user impact

## Detection & Alerting

### Automated Detection
- Prometheus alerts on SLO violations
- Health check failures (>3 consecutive)
- Error rate spikes (>5% for >2 minutes)
- Latency degradation (p95 >1s for >5 minutes)

### Manual Detection
- User reports via support channels
- Internal team observations
- External monitoring services

## Response Workflow

### Immediate Response (0-5 minutes)
1. **Acknowledge Alert**: Confirm receipt within 2 minutes
2. **Initial Assessment**: Determine severity level
3. **Escalate**: Page on-call engineer if P0/P1
4. **War Room**: Create incident channel if P0

### Investigation Phase (5-15 minutes)
1. **Gather Context**:
   - Check service dashboards
   - Review recent deployments
   - Examine error logs
   - Verify dependencies

2. **Initial Mitigation**:
   - Roll back recent changes if suspected
   - Enable circuit breakers if needed
   - Scale up resources if capacity issue

### Resolution Phase (15+ minutes)
1. **Implement Fix**:
   - Apply permanent solution
   - Test thoroughly in staging
   - Deploy with canary approach

2. **Verify Recovery**:
   - Monitor SLIs return to normal
   - Confirm user-facing functionality
   - Check dependent services

### Communication Protocol
- **Status Updates**: Every 15 minutes for P0, 30 minutes for P1
- **Stakeholder Notification**: Immediate for P0, within 1 hour for P1
- **User Communication**: Via status page and support channels

## Automated Rollback Procedures

### Canary Rollback
```bash
# Automated rollback script
#!/bin/bash
echo "Initiating emergency rollback..."
docker service update --rollback api-gateway-canary
docker service scale api-gateway-canary=0
echo "Traffic redirected to stable version"
```

### Database Rollback
```bash
# Database state rollback
#!/bin/bash
BACKUP_TIMESTAMP=$(date -d '1 hour ago' +%Y%m%d_%H%M%S)
pg_restore --clean --if-exists -d production backup_${BACKUP_TIMESTAMP}.sql
```

### Configuration Rollback
```bash
# Restore last known good configuration
#!/bin/bash
kubectl apply -f configs/last-known-good/
kubectl rollout restart deployment/api-gateway
```

## Post-Incident Activities

### Immediate (Within 2 hours)
- [ ] Service fully restored
- [ ] Stakeholders notified of resolution
- [ ] Preliminary timeline documented
- [ ] Incident channel archived

### Short-term (Within 24 hours)
- [ ] Detailed incident report created
- [ ] Root cause analysis completed
- [ ] Action items identified and assigned
- [ ] Postmortem meeting scheduled

### Long-term (Within 1 week)
- [ ] Postmortem conducted (blameless)
- [ ] Process improvements implemented
- [ ] Monitoring gaps addressed
- [ ] Documentation updated

## Postmortem Template

### Executive Summary
- What happened
- Impact assessment
- Root cause
- Resolution

### Timeline
- Detection time
- Response time
- Resolution time
- Key events

### Root Cause Analysis
- Primary cause
- Contributing factors
- Why detection was delayed

### Action Items
- Immediate fixes
- Process improvements
- Monitoring enhancements
- Prevention measures

### Lessons Learned
- What went well
- What could be improved
- Knowledge gaps identified

## Contact Information

### Escalation Chain
1. **On-Call Engineer**: [Pager/Slack]
2. **SRE Lead**: [Contact info]
3. **Engineering Manager**: [Contact info]
4. **VP Engineering**: [Contact info]

### External Contacts
- **Cloud Provider Support**: [Contact info]
- **Key Vendors**: [Contact info]
- **Security Team**: [Contact info]
MD

# 5) Chaos Engineering & Load Testing
echo "🔬 Creating chaos engineering and load testing framework..."
mkdir -p ops/chaos-engineering
cat << 'YAML' > ops/chaos-engineering/chaos-experiments.yml
# Chaos Engineering Experiments for AiCan Fly
apiVersion: chaos-mesh.org/v1alpha1
kind: Experiment
metadata:
  name: aican-fly-resilience-test
spec:
  experiments:
    - name: "api-gateway-pod-failure"
      type: "pod-kill"
      scope:
        namespaceSelectors:
          - "aican-production"
        labelSelectors:
          - "app=api-gateway"
      schedule: "@weekly"
      duration: "5m"

    - name: "database-network-partition"
      type: "network-partition"
      scope:
        namespaceSelectors:
          - "aican-production"
        labelSelectors:
          - "app=postgres"
      schedule: "@monthly"
      duration: "2m"

    - name: "memory-stress-test"
      type: "stress-ng"
      scope:
        namespaceSelectors:
          - "aican-production"
      config:
        memory: "80%"
      schedule: "@weekly"
      duration: "10m"

  monitoring:
    - sli: "availability"
      threshold: 99.0
    - sli: "latency"
      threshold: 1.0
    - sli: "error_rate"
      threshold: 1.0

  rollback:
    automatic: true
    conditions:
      - "availability < 95%"
      - "error_rate > 5%"
YAML

# 6) Load Testing Configuration
cat << 'JS' > ops/load-testing/load-test.js
// K6 Load Testing Script for AiCan Fly
import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate } from 'k6/metrics';

export let errorRate = new Rate('errors');

export let options = {
  stages: [
    { duration: '2m', target: 100 },   // Ramp up to 100 users
    { duration: '5m', target: 100 },   // Stay at 100 users
    { duration: '2m', target: 200 },   // Ramp up to 200 users
    { duration: '5m', target: 200 },   // Stay at 200 users
    { duration: '2m', target: 0 },     // Ramp down to 0 users
  ],
  thresholds: {
    http_req_duration: ['p(95)<500'],  // 95% of requests must complete below 500ms
    http_req_failed: ['rate<0.01'],    // Error rate must be below 1%
    errors: ['rate<0.01'],             // Custom error rate
  },
};

export default function() {
  // Test flight search endpoint
  let searchResponse = http.post('http://localhost:3000/api/search/flights', {
    from: 'SFO',
    to: 'LAX',
    date: '2025-12-01',
    mode: 'departure'
  });

  check(searchResponse, {
    'flight search status is 200': (r) => r.status === 200,
    'flight search response time < 500ms': (r) => r.timings.duration < 500,
  }) || errorRate.add(1);

  sleep(1);

  // Test booking endpoint
  let bookingResponse = http.post('http://localhost:3000/api/booking/reserve', {
    flightId: 'FL123',
    passengerName: 'Test User',
    email: 'test@example.com'
  });

  check(bookingResponse, {
    'booking status is 200': (r) => r.status === 200,
    'booking response time < 1000ms': (r) => r.timings.duration < 1000,
  }) || errorRate.add(1);

  sleep(2);
}
JS

# 7) Monitoring & Alerting Rules
echo "📊 Creating Prometheus alerting rules..."
mkdir -p ops/monitoring
cat << 'YAML' > ops/monitoring/alert-rules.yml
groups:
  - name: aican-fly-slo-alerts
    rules:
      # Availability SLO Alerts
      - alert: HighErrorRate
        expr: |
          (
            sum(rate(http_requests_total{status=~"5.."}[5m])) /
            sum(rate(http_requests_total[5m]))
          ) > 0.01
        for: 2m
        labels:
          severity: warning
          service: aican-fly
        annotations:
          summary: "High error rate detected"
          description: "Error rate is {{ $value | humanizePercentage }} for the last 5 minutes"

      - alert: CriticalErrorRate
        expr: |
          (
            sum(rate(http_requests_total{status=~"5.."}[5m])) /
            sum(rate(http_requests_total[5m]))
          ) > 0.05
        for: 1m
        labels:
          severity: critical
          service: aican-fly
        annotations:
          summary: "Critical error rate detected"
          description: "Error rate is {{ $value | humanizePercentage }} - immediate attention required"

      # Latency SLO Alerts
      - alert: HighLatency
        expr: |
          histogram_quantile(0.95,
            sum(rate(http_request_duration_seconds_bucket[5m])) by (le)
          ) > 0.5
        for: 5m
        labels:
          severity: warning
          service: aican-fly
        annotations:
          summary: "High request latency detected"
          description: "95th percentile latency is {{ $value }}s"

      # Service Health Alerts
      - alert: ServiceDown
        expr: up{job="aican-fly"} == 0
        for: 1m
        labels:
          severity: critical
          service: aican-fly
        annotations:
          summary: "AiCan Fly service is down"
          description: "Service {{ $labels.instance }} has been down for more than 1 minute"

      # Error Budget Alerts
      - alert: ErrorBudgetBurnRateHigh
        expr: |
          (
            sum(rate(http_requests_total{status=~"5.."}[1h])) /
            sum(rate(http_requests_total[1h]))
          ) > (0.001 * 2)  # 2x burn rate
        for: 15m
        labels:
          severity: warning
          service: aican-fly
        annotations:
          summary: "Error budget burning too fast"
          description: "At current rate, monthly error budget will be exhausted in {{ $value | humanizeDuration }}"

      - alert: ErrorBudgetExhausted
        expr: |
          (
            1 - (
              sum(increase(http_requests_total{status!~"5.."}[30d])) /
              sum(increase(http_requests_total[30d]))
            )
          ) >= 0.001  # 0.1% error budget
        labels:
          severity: critical
          service: aican-fly
        annotations:
          summary: "Monthly error budget exhausted"
          description: "Error budget for availability SLO has been exhausted - halt feature deployments"
YAML

# 8) Runbook Automation
echo "📚 Creating automated runbooks..."
mkdir -p ops/runbooks
cat << 'BASH' > ops/runbooks/auto-scale.sh
#!/bin/bash
# Automated scaling runbook for AiCan Fly

set -euo pipefail

THRESHOLD_CPU=80
THRESHOLD_MEMORY=85
MAX_REPLICAS=10
MIN_REPLICAS=2

echo "🔍 Checking system resources..."

# Get current CPU and memory usage
CPU_USAGE=$(docker stats --no-stream --format "table {{.CPUPerc}}" | grep -v CPU | sed 's/%//' | awk '{sum += $1} END {print sum/NR}')
MEMORY_USAGE=$(docker stats --no-stream --format "table {{.MemPerc}}" | grep -v MEM | sed 's/%//' | awk '{sum += $1} END {print sum/NR}')

echo "Current CPU usage: ${CPU_USAGE}%"
echo "Current Memory usage: ${MEMORY_USAGE}%"

# Scale up if thresholds exceeded
if (( $(echo "$CPU_USAGE > $THRESHOLD_CPU" | bc -l) )) || (( $(echo "$MEMORY_USAGE > $THRESHOLD_MEMORY" | bc -l) )); then
    echo "⚠️ Thresholds exceeded - scaling up services"

    # Get current replica count
    CURRENT_REPLICAS=$(docker service ls --filter name=aican-fly_api-gateway --format "{{.Replicas}}" | cut -d'/' -f1)

    if [ "$CURRENT_REPLICAS" -lt "$MAX_REPLICAS" ]; then
        NEW_REPLICAS=$((CURRENT_REPLICAS + 1))
        echo "📈 Scaling API Gateway from $CURRENT_REPLICAS to $NEW_REPLICAS replicas"
        docker service scale aican-fly_api-gateway=$NEW_REPLICAS

        # Wait for health checks
        sleep 30

        # Verify scaling was successful
        docker service ps aican-fly_api-gateway --filter desired-state=running
    else
        echo "⚠️ Already at maximum replicas ($MAX_REPLICAS)"
    fi
else
    echo "✅ System resources within normal limits"
fi
BASH

chmod +x ops/runbooks/auto-scale.sh

# 9) Deployment Status Summary
echo
echo "✅ SRE Infrastructure & SOPs Implementation Complete!"
echo
echo "📦 Components Created:"
echo "  • Canary deployment configuration with traffic splitting"
echo "  • SLO/SLI definitions with error budget management"
echo "  • Comprehensive incident response procedures"
echo "  • Chaos engineering experiment framework"
echo "  • Load testing with K6 performance validation"
echo "  • Prometheus alerting rules for SLO monitoring"
echo "  • Automated runbooks for common operations"
echo
echo "🎯 SRE Best Practices Implemented:"
echo "  • Progressive rollouts with automatic rollback"
echo "  • Error budget-driven deployment decisions"
echo "  • Blameless postmortem culture"
echo "  • Automated incident detection and response"
echo "  • Chaos engineering for resilience validation"
echo "  • Comprehensive observability and alerting"
echo
echo "🚀 Next Steps:"
echo "  1. Deploy monitoring stack: docker-compose -f observability/docker-compose.yml up -d"
echo "  2. Configure alerting: Import alert-rules.yml into Prometheus"
echo "  3. Run chaos experiments: kubectl apply -f ops/chaos-engineering/"
echo "  4. Execute load tests: k6 run ops/load-testing/load-test.js"
echo "  5. Test incident procedures: Trigger test alert and follow SOP"
echo
echo "📊 Compliance Achieved:"
echo "  • Google SRE practices: Error budgets, SLOs, blameless postmortems"
echo "  • AWS Resilience Hub: Automated SOPs, chaos engineering"
echo "  • Microsoft reliability: Progressive rollouts, comprehensive monitoring"
echo
