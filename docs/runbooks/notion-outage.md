# Notion API Outage Recovery Runbook

## Overview

This runbook provides step-by-step recovery procedures for Notion API outages affecting AiCan 2.0 systems. The Notion integration is critical for content management, documentation generation, and workflow automation.

## Incident Classification

### Severity Levels

- **P0 - Critical**: Complete Notion API unavailability affecting production workflows
- **P1 - High**: Partial Notion API degradation with >50% failure rate
- **P2 - Medium**: Intermittent Notion API issues with <50% failure rate
- **P3 - Low**: Minor Notion API slowness with minimal impact

### Impact Assessment

| Component | Impact | Recovery Priority |
|-----------|--------|------------------|
| Content Generation | High | 1 |
| Documentation Sync | Medium | 2 |
| Workflow Automation | High | 1 |
| User Notifications | Low | 3 |

## Detection and Monitoring

### Automated Detection

1. **Health Check Endpoint**: `GET /health/notion`
   - Tests basic Notion API connectivity
   - Returns status and latency metrics
   - Triggers alerts on failures

2. **Prometheus Metrics**:
   ```promql
   # Notion API success rate
   rate(notion_api_requests_total{status="success"}[5m]) / rate(notion_api_requests_total[5m])
   
   # Notion API latency
   histogram_quantile(0.95, rate(notion_api_request_duration_seconds_bucket[5m]))
   
   # Notion API error rate by type
   rate(notion_api_requests_total{status!="success"}[5m])
   ```

3. **Alert Conditions**:
   - Success rate < 90% for >5 minutes
   - P95 latency > 10 seconds for >5 minutes
   - 5xx error rate > 10% for >2 minutes

### Manual Detection

- User reports of content sync failures
- Dashboard showing Notion integration status
- Slack notifications from automated monitoring

## Response Procedures

### Initial Response (0-15 minutes)

#### 1. Verify Outage Scope

```bash
# Check Notion API status
curl -X GET "https://api.notion.com/v1/users/me" \
  -H "Authorization: Bearer $NOTION_TOKEN" \
  -H "Notion-Version: 2022-06-28"

# Check internal service status
kubectl get pods -n aican | grep notion
kubectl logs -n aican deployment/notion-integration --tail=50

# Verify from multiple locations
for region in us-east us-west eu-central; do
  echo "Testing from $region..."
  curl -s -o /dev/null -w "%{http_code} %{time_total}s\n" \
    "https://api.notion.com/v1/users/me" \
    -H "Authorization: Bearer $NOTION_TOKEN"
done
```

#### 2. Check Notion Status Page

- Visit: https://status.notion.so/
- Check for reported incidents
- Note estimated resolution time
- Subscribe to updates

#### 3. Enable Circuit Breaker

```python
# Activate circuit breaker for Notion operations
import aican.integrations.notion as notion_client

# Set circuit breaker to OPEN state
notion_client.circuit_breaker.force_open()

# Verify circuit breaker status
print(f"Circuit breaker state: {notion_client.circuit_breaker.state}")
```

### Mitigation Actions (15-30 minutes)

#### 1. Activate Fallback Mechanisms

```python
# Enable local content storage fallback
from aican.config import settings

settings.NOTION_FALLBACK_MODE = True
settings.CONTENT_STORAGE_BACKEND = "local"

# Restart affected services
kubectl rollout restart deployment/content-service -n aican
kubectl rollout restart deployment/workflow-engine -n aican
```

#### 2. Queue Management

```bash
# Check queue depth for Notion operations
redis-cli -h redis.aican.svc.cluster.local LLEN notion:pending_operations
redis-cli -h redis.aican.svc.cluster.local LLEN notion:failed_operations

# Implement temporary queue pausing
redis-cli -h redis.aican.svc.cluster.local SET notion:queue_paused true

# Monitor queue growth
watch "redis-cli -h redis.aican.svc.cluster.local LLEN notion:pending_operations"
```

#### 3. User Communication

```bash
# Update status page
curl -X POST "$STATUS_PAGE_API/incidents" \
  -H "Authorization: Bearer $STATUS_PAGE_TOKEN" \
  -d '{
    "incident": {
      "name": "Notion Integration Degraded",
      "status": "investigating",
      "body": "We are experiencing issues with our Notion integration. Content operations may be delayed.",
      "components": ["notion-integration"],
      "component_status": "major_outage"
    }
  }'

# Send Slack notification
curl -X POST "$SLACK_WEBHOOK_URL" \
  -H "Content-Type: application/json" \
  -d '{
    "channel": "#aican-status",
    "text": "🚨 Notion API outage detected. Activating fallback procedures.",
    "username": "AiCan Monitor"
  }'
```

### Recovery Actions (30+ minutes)

#### 1. Gradual Traffic Restoration

```python
# Implement gradual recovery with exponential backoff
import time
from aican.integrations.notion import NotionClient

def gradual_recovery():
    client = NotionClient()
    
    # Start with 10% traffic
    client.set_traffic_percentage(10)
    time.sleep(300)  # Wait 5 minutes
    
    # Monitor success rate
    if client.get_success_rate() > 0.95:
        # Increase to 25%
        client.set_traffic_percentage(25)
        time.sleep(300)
        
        if client.get_success_rate() > 0.95:
            # Increase to 50%
            client.set_traffic_percentage(50)
            time.sleep(600)  # Wait 10 minutes
            
            if client.get_success_rate() > 0.95:
                # Full recovery
                client.set_traffic_percentage(100)
                client.circuit_breaker.close()

gradual_recovery()
```

#### 2. Queue Processing Recovery

```bash
# Resume queue processing gradually
redis-cli -h redis.aican.svc.cluster.local DEL notion:queue_paused

# Process backlog with rate limiting
python3 -c "
from aican.queue import NotionQueueProcessor
processor = NotionQueueProcessor(rate_limit=10)  # 10 ops/minute
processor.process_backlog()
"

# Monitor queue drain rate
watch "redis-cli -h redis.aican.svc.cluster.local LLEN notion:pending_operations"
```

#### 3. Data Consistency Check

```python
# Verify data synchronization post-recovery
from aican.notion.sync import DataSyncValidator

validator = DataSyncValidator()

# Check for missing documents
missing_docs = validator.find_missing_documents()
print(f"Missing documents: {len(missing_docs)}")

# Check for stale content
stale_content = validator.find_stale_content(max_age_hours=24)
print(f"Stale content items: {len(stale_content)}")

# Trigger resync if needed
if missing_docs or stale_content:
    validator.trigger_full_resync()
```

## Validation and Testing

### Recovery Validation Checklist

- [ ] Notion API responding with <2s latency
- [ ] Success rate >99% for 15 minutes
- [ ] Queue depth returning to normal levels
- [ ] No new error alerts firing
- [ ] Content sync operations completing successfully
- [ ] User-facing features working normally

### Post-Recovery Testing

```bash
# Test content creation
curl -X POST "$AICAN_API/content/create" \
  -H "Authorization: Bearer $API_TOKEN" \
  -d '{
    "title": "Recovery Test Document",
    "content": "This is a test document created post-recovery",
    "notion_sync": true
  }'

# Test document retrieval
curl -X GET "$AICAN_API/documents?notion_sync=true" \
  -H "Authorization: Bearer $API_TOKEN"

# Test workflow automation
curl -X POST "$AICAN_API/workflows/trigger" \
  -H "Authorization: Bearer $API_TOKEN" \
  -d '{
    "workflow_id": "notion-sync-test",
    "test_mode": true
  }'
```

## Preventive Measures

### Resilience Improvements

1. **Circuit Breaker Tuning**:
   ```python
   # Optimized circuit breaker configuration
   CIRCUIT_BREAKER_CONFIG = {
       "failure_threshold": 5,
       "recovery_timeout": 30,
       "expected_exception": NotionAPIException,
       "name": "notion_api"
   }
   ```

2. **Retry Strategy**:
   ```python
   # Exponential backoff with jitter
   @retry(
       stop=stop_after_attempt(5),
       wait=wait_exponential(multiplier=1, min=4, max=60) + wait_random(0, 1),
       retry=retry_if_exception_type(NotionRateLimitException)
   )
   def call_notion_api(operation, **kwargs):
       return notion_client.execute(operation, **kwargs)
   ```

3. **Local Caching**:
   ```python
   # Implement aggressive caching for read operations
   @cache_with_ttl(ttl=300)  # 5 minute cache
   def get_notion_page(page_id):
       return notion_client.pages.retrieve(page_id)
   ```

### Monitoring Enhancements

1. **Synthetic Monitoring**:
   - Create/read/update operations every 5 minutes
   - Cross-region monitoring from multiple locations
   - Alert on synthetic transaction failures

2. **Rate Limit Monitoring**:
   ```promql
   # Track rate limit headers
   notion_api_rate_limit_remaining
   notion_api_rate_limit_reset_time
   
   # Alert when approaching limits
   notion_api_rate_limit_remaining < 10
   ```

3. **Dependency Health**:
   - Monitor Notion workspace health
   - Track integration token validity
   - Monitor permission changes

## Escalation Contacts

### Internal Team

- **Primary On-Call**: @aican-oncall-primary
- **Secondary On-Call**: @aican-oncall-secondary  
- **Engineering Lead**: @aican-engineering-lead
- **Product Manager**: @aican-product-manager

### External Contacts

- **Notion Support**: support@notion.so
- **Notion Status Updates**: https://status.notion.so/
- **Notion Developer Discord**: #api-support

## Post-Incident Activities

### Immediate (Within 24 hours)

1. **Incident Report**:
   - Timeline of events
   - Impact assessment
   - Response actions taken
   - Resolution time

2. **Metrics Collection**:
   - MTTR (Mean Time To Recovery)
   - MTBF (Mean Time Between Failures)
   - Error budget consumption
   - User impact metrics

### Follow-up (Within 1 week)

1. **Root Cause Analysis**:
   - Technical analysis of failure
   - Process review
   - Prevention recommendations

2. **Action Items**:
   - Technical improvements
   - Process enhancements
   - Documentation updates
   - Training needs

### Long-term (Within 1 month)

1. **Resilience Review**:
   - Architecture improvements
   - Dependency reduction
   - Alternative solutions evaluation

2. **SLO Adjustment**:
   - Review error budget allocation
   - Adjust alerting thresholds
   - Update escalation procedures

## Related Documentation

- [SLO Documentation](../slo.md)
- [Monitoring Playbook](./monitoring-playbook.md)
- [Incident Response Guide](./incident-response.md)
- [Notion Integration Architecture](../architecture/notion-integration.md)