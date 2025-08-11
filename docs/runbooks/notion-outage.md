# Notion API Outage Recovery Runbook

## Overview
This runbook provides step-by-step recovery procedures for Notion API failures in the AiCan 2.0 system. Notion is a critical dependency for content management, knowledge storage, and documentation workflows.

**Severity**: High (impacts core agent functionality)  
**Response Time**: 15 minutes  
**Recovery Time Objective (RTO)**: 2 hours  
**Recovery Point Objective (RPO)**: 5 minutes  

## Quick Reference

### Emergency Contacts
- **On-Call Engineer**: Use PagerDuty rotation
- **Notion Status**: https://status.notion.so/
- **Escalation**: Engineering Manager → CTO
- **Incident Channel**: #aican-incidents

### Key Commands
```bash
# Check Notion API status
curl -s https://api.notion.com/v1/users/me \
  -H "Authorization: Bearer $NOTION_TOKEN" \
  -H "Notion-Version: 2022-06-28"

# Switch to fallback mode
kubectl patch deployment aican-agents \
  -p '{"spec":{"template":{"spec":{"containers":[{"name":"aican","env":[{"name":"NOTION_FALLBACK_MODE","value":"true"}]}]}}}}'

# Monitor recovery
kubectl logs -f deployment/aican-agents | grep -i notion
```

## Detection and Triage

### 1. Alert Signals
#### Automated Alerts
- **Prometheus Alert**: `NotionAPIDown`
- **Grafana Dashboard**: Notion Integration Health
- **Log Alert**: High error rate in Notion operations
- **Synthetic Monitor**: Notion API connectivity check

#### Manual Detection Signs
- User reports of missing content updates
- Failed agent operations related to knowledge retrieval
- Timeouts in Notion-dependent workflows
- Error messages in application logs

### 2. Initial Assessment (5 minutes)
#### Step 1: Confirm Outage Scope
```bash
# Check Notion API health
curl -w "@curl-format.txt" -s -o /dev/null \
  https://api.notion.com/v1/users/me \
  -H "Authorization: Bearer $NOTION_TOKEN" \
  -H "Notion-Version: 2022-06-28"

# Expected: HTTP 200 response within 2 seconds
# If timeout or 5xx: Notion API issue
# If 401/403: Authentication issue
# If 429: Rate limiting issue
```

#### Step 2: Check Notion Status
1. Visit https://status.notion.so/
2. Check their official Twitter @NotionHQ
3. Review recent incidents in their status history

#### Step 3: Verify Internal Systems
```bash
# Check if issue is isolated to specific agents
kubectl get pods -l app=aican-agents -o wide

# Check recent deployments
kubectl rollout history deployment/aican-agents

# Review error patterns
kubectl logs deployment/aican-agents --since=15m | grep -i notion | tail -20
```

### 3. Impact Assessment
#### High Impact (Page immediately)
- Core agent functionality completely down
- Multiple user-facing features affected
- Business-critical operations failing

#### Medium Impact (Alert team)
- Degraded performance but core functions work
- Non-critical features affected
- Workarounds available

#### Low Impact (Create ticket)
- Minor functionality affected
- Scheduled maintenance
- Isolated component issues

## Recovery Procedures

### Option 1: Quick Fix (0-15 minutes)

#### 1A. Authentication Issues
```bash
# Regenerate Notion integration token
# 1. Go to https://www.notion.so/my-integrations
# 2. Select AiCan integration
# 3. Regenerate internal integration token
# 4. Update Kubernetes secret

kubectl create secret generic notion-credentials \
  --from-literal=token="$NEW_NOTION_TOKEN" \
  --dry-run=client -o yaml | \
  kubectl apply -f -

# Restart deployments to pick up new token
kubectl rollout restart deployment/aican-agents
kubectl rollout restart deployment/aican-workflows
```

#### 1B. Rate Limiting Issues
```bash
# Enable rate limiting backoff
kubectl patch configmap aican-config \
  -p '{"data":{"NOTION_RATE_LIMIT_BACKOFF":"true"}}'

# Increase retry intervals
kubectl patch configmap aican-config \
  -p '{"data":{"NOTION_RETRY_INTERVAL":"5000"}}'

# Restart services
kubectl rollout restart deployment/aican-agents
```

#### 1C. Network Connectivity Issues
```bash
# Check DNS resolution
nslookup api.notion.com

# Test network connectivity from cluster
kubectl run debug --image=nicolaka/netshoot -it --rm -- \
  curl -v https://api.notion.com/v1/users/me

# Check egress rules
kubectl get networkpolicies -o yaml | grep -A 10 notion
```

### Option 2: Fallback Mode (15-30 minutes)

#### 2A. Enable Cached Mode
```bash
# Switch to cached data mode
kubectl patch deployment aican-agents \
  -p '{"spec":{"template":{"spec":{"containers":[{"name":"aican","env":[{"name":"NOTION_CACHE_MODE","value":"readonly"}]}]}}}}'

# This allows reading from local cache but disables writes
```

#### 2B. Enable Alternative Storage
```bash
# Switch to alternative content storage
kubectl patch deployment aican-agents \
  -p '{"spec":{"template":{"spec":{"containers":[{"name":"aican","env":[{"name":"CONTENT_STORE_PROVIDER","value":"postgresql"}]}]}}}}'

# Verify fallback storage is working
kubectl exec deployment/aican-agents -- \
  python -c "from aican.integrations.content import get_content_store; print(get_content_store().health_check())"
```

### Option 3: Degraded Service (30-60 minutes)

#### 3A. Disable Notion-Dependent Features
```bash
# Create feature flag to disable Notion features
kubectl patch configmap aican-feature-flags \
  -p '{"data":{"notion_integration_enabled":"false"}}'

# Update routing to skip Notion-dependent workflows
kubectl patch configmap aican-routing \
  -p '{"data":{"skip_notion_workflows":"true"}}'

# Restart services
kubectl rollout restart deployment/aican-agents
kubectl rollout restart deployment/aican-workflows
```

#### 3B. User Communication
```bash
# Deploy maintenance banner
kubectl apply -f - <<EOF
apiVersion: v1
kind: ConfigMap
metadata:
  name: maintenance-banner
data:
  message: "Knowledge integration temporarily unavailable. Core agent functions continue to operate."
  type: "warning"
  enabled: "true"
EOF
```

### Option 4: Full Recovery (1-2 hours)

#### 4A. Notion Workspace Recreation
If Notion workspace is corrupted:

1. **Backup Current State**
```bash
# Export current data
kubectl exec deployment/aican-agents -- \
  python -m aican.tools.notion_backup --export-all --output /tmp/notion_backup.json

# Copy backup locally
kubectl cp aican-agents:/tmp/notion_backup.json ./notion_backup_$(date +%Y%m%d_%H%M%S).json
```

2. **Create New Workspace**
   - Create new Notion workspace
   - Set up required databases and pages
   - Configure new integration with proper permissions

3. **Migrate Data**
```bash
# Update integration credentials
kubectl create secret generic notion-credentials \
  --from-literal=token="$NEW_WORKSPACE_TOKEN" \
  --from-literal=workspace_id="$NEW_WORKSPACE_ID" \
  --dry-run=client -o yaml | \
  kubectl apply -f -

# Run data migration
kubectl exec deployment/aican-agents -- \
  python -m aican.tools.notion_migrate \
  --source-backup /tmp/notion_backup.json \
  --target-workspace $NEW_WORKSPACE_ID
```

#### 4B. Infrastructure Rebuild
If infrastructure issues require complete rebuild:

1. **Provision New Environment**
```bash
# Deploy to disaster recovery environment
cd infrastructure/terraform/dr
terraform init
terraform plan -var="notion_token=$NEW_NOTION_TOKEN"
terraform apply
```

2. **Data Synchronization**
```bash
# Sync agent state from backup
kubectl apply -f infrastructure/k8s/dr/

# Restore from latest backup
kubectl exec deployment/aican-agents -- \
  python -m aican.tools.restore \
  --backup-location s3://aican-backups/latest \
  --include-notion-data
```

## Monitoring and Validation

### Health Checks During Recovery

#### 1. API Connectivity Test
```bash
#!/bin/bash
# Test script: test_notion_health.sh

NOTION_TOKEN=${NOTION_TOKEN:-$(kubectl get secret notion-credentials -o jsonpath='{.data.token}' | base64 -d)}

response=$(curl -s -w "%{http_code}" -o /tmp/notion_response \
  "https://api.notion.com/v1/users/me" \
  -H "Authorization: Bearer $NOTION_TOKEN" \
  -H "Notion-Version: 2022-06-28")

if [ "$response" -eq 200 ]; then
  echo "✅ Notion API is accessible"
  user_id=$(jq -r '.id' /tmp/notion_response)
  echo "   User ID: $user_id"
  exit 0
else
  echo "❌ Notion API check failed with HTTP $response"
  cat /tmp/notion_response
  exit 1
fi
```

#### 2. Agent Functionality Test
```bash
# Test agent operations that depend on Notion
kubectl exec deployment/aican-agents -- \
  python -c "
from aican.agents.notion_agent import NotionAgent
agent = NotionAgent()
result = agent.health_check()
print('✅ Notion agent healthy' if result.healthy else '❌ Notion agent unhealthy')
print(f'Details: {result.details}')
"
```

#### 3. End-to-End Workflow Test
```bash
# Run a minimal workflow that uses Notion
kubectl exec deployment/aican-agents -- \
  python -m aican.testing.e2e_notion_test \
  --test-case minimal_read_write \
  --timeout 30
```

### Recovery Validation Checklist

- [ ] **API Connectivity**: Notion API returns 200 OK
- [ ] **Authentication**: Valid API token with proper permissions
- [ ] **Database Access**: Can read from required Notion databases
- [ ] **Write Operations**: Can create/update pages successfully
- [ ] **Agent Health**: All Notion-dependent agents report healthy
- [ ] **Workflow Tests**: End-to-end workflows complete successfully
- [ ] **User Validation**: Test user confirms functionality restored
- [ ] **Monitoring**: All alerts cleared, metrics back to normal

## Post-Incident Activities

### 1. Service Restoration Confirmation (30 minutes)
```bash
# Monitor for 30 minutes to ensure stability
watch -n 60 '
echo "=== $(date) ==="
kubectl get pods -l app=aican-agents | grep -v Running | wc -l | xargs echo "Unhealthy pods:"
kubectl exec deployment/aican-agents -- python -c "from aican.integrations.notion import health_check; print(health_check())"
echo "Recent errors:" && kubectl logs deployment/aican-agents --since=5m | grep -i error | wc -l
echo ""
'
```

### 2. Post-Mortem Data Collection
```bash
# Collect logs from incident period
kubectl logs deployment/aican-agents \
  --since="$(date -d '2 hours ago' -Iseconds)" \
  --until="$(date -Iseconds)" > notion_incident_logs.txt

# Collect metrics snapshots
curl -g 'http://prometheus:9090/api/v1/query_range?query=notion_api_requests_total&start='$(date -d '2 hours ago' +%s)'&end='$(date +%s)'&step=60' \
  > notion_incident_metrics.json

# Collect infrastructure events
kubectl get events --sort-by='.lastTimestamp' \
  --field-selector involvedObject.name=aican-agents \
  -o yaml > notion_incident_events.yaml
```

### 3. Documentation Updates
1. **Update Runbook**: Note any new failure modes or recovery steps
2. **Update Monitoring**: Add any missing alerts discovered during incident
3. **Update Architecture**: Document any temporary changes that should be permanent

### 4. Follow-up Actions
- [ ] Schedule post-mortem meeting within 24 hours
- [ ] Create improvement tickets based on lessons learned
- [ ] Update disaster recovery plan if needed
- [ ] Review and update SLO targets if appropriate
- [ ] Conduct chaos engineering test to validate improvements

## Prevention and Hardening

### 1. Monitoring Improvements
```yaml
# Enhanced Notion monitoring alerts
groups:
- name: notion-integration
  rules:
  - alert: NotionAPIHighLatency
    expr: notion_api_request_duration_p95 > 5000
    for: 2m
    annotations:
      summary: "Notion API latency is high"
      
  - alert: NotionAPIErrorRate
    expr: rate(notion_api_requests_failed[5m]) / rate(notion_api_requests_total[5m]) > 0.1
    for: 1m
    annotations:
      summary: "Notion API error rate is elevated"
      
  - alert: NotionRateLimitApproaching
    expr: notion_api_rate_limit_remaining < 100
    for: 1m
    annotations:
      summary: "Notion API rate limit approaching"
```

### 2. Resilience Improvements
```python
# Enhanced retry and circuit breaker configuration
NOTION_CONFIG = {
    "retry_policy": {
        "max_attempts": 5,
        "backoff_multiplier": 2.0,
        "max_backoff_seconds": 30,
        "retryable_errors": [408, 429, 500, 502, 503, 504]
    },
    "circuit_breaker": {
        "failure_threshold": 10,
        "recovery_timeout": 60,
        "expected_exception": NotionAPIError
    },
    "cache_policy": {
        "enabled": True,
        "ttl_seconds": 300,
        "max_size": 1000
    }
}
```

### 3. Backup Strategy
```bash
# Automated Notion backup script
#!/bin/bash
# Schedule: 0 */6 * * * (every 6 hours)

backup_dir="/backups/notion/$(date +%Y/%m/%d/%H)"
mkdir -p "$backup_dir"

kubectl exec deployment/aican-agents -- \
  python -m aican.tools.notion_backup \
  --export-all \
  --include-attachments \
  --output "$backup_dir/notion_backup.json"

# Upload to S3
aws s3 cp "$backup_dir/notion_backup.json" \
  "s3://aican-backups/notion/$(date +%Y/%m/%d)/notion_backup_$(date +%H%M%S).json"

# Cleanup old backups (keep 30 days)
find /backups/notion -type f -mtime +30 -delete
```

---

**Runbook Version**: 1.0  
**Last Updated**: {{ now }}  
**Next Review**: {{ add_days now 90 }}  
**Owner**: SRE Team  
**Tested**: {{ add_days now -7 }} (Chaos Engineering)  

**Emergency Escalation Path**:
1. On-call Engineer (0-15 min)
2. SRE Team Lead (15-30 min)  
3. Engineering Manager (30-60 min)
4. CTO (60+ min or business impact)