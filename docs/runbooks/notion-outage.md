# Notion API Outage Recovery Runbook

## Overview
This runbook provides step-by-step procedures for detecting, investigating, and recovering from Notion API outages that affect AiCan 2.0 workflows.

## Quick Reference
- **Incident Severity**: High (affects core workflow functionality)
- **Maximum Recovery Time Objective (RTO)**: 30 minutes
- **Recovery Point Objective (RPO)**: 5 minutes
- **Escalation Path**: On-call Engineer → Engineering Manager → CTO

## Detection and Alerting

### Automated Detection Signals
1. **High Error Rate**: Notion API requests returning 4xx/5xx errors > 10%
2. **Timeout Increases**: Request timeouts to Notion API > 30 seconds
3. **Circuit Breaker Activation**: Notion integration circuit breaker trips
4. **User Reports**: Support tickets about workflow failures

### Alert Channels
- **Primary**: PagerDuty alert to on-call engineer
- **Secondary**: Slack #engineering-alerts channel
- **Escalation**: Email to engineering-on-call@company.com

## Investigation Steps

### Step 1: Initial Assessment (5 minutes)
1. **Check Notion Status Page**
   ```bash
   curl -s https://status.notion.so/ | grep -i "operational\|degraded\|outage"
   ```

2. **Verify Internal Metrics**
   - Navigate to AiCan Monitoring Dashboard
   - Check Notion API success rate metrics
   - Review error logs for Notion-related failures

3. **Test Notion API Directly**
   ```bash
   # Test Notion API connectivity
   curl -X GET "https://api.notion.com/v1/users/me" \
     -H "Authorization: Bearer $NOTION_TOKEN" \
     -H "Notion-Version: 2022-06-28"
   ```

### Step 2: Impact Assessment (3 minutes)
1. **Identify Affected Services**
   - Check which AiCan workflows use Notion integration
   - Review active workflow executions in monitoring dashboard
   - Assess number of users impacted

2. **Document Impact Scope**
   - Record affected workflow types
   - Note time of outage start
   - Estimate user impact (number of failed operations)

### Step 3: Root Cause Analysis (5 minutes)
1. **Check Application Logs**
   ```bash
   # Check recent Notion-related errors
   kubectl logs -l app=aican-workflows --since=30m | grep -i notion
   
   # Check specific error patterns
   grep -E "(notion.*error|timeout.*notion|502.*notion)" /var/log/aican/*.log
   ```

2. **Review Network Connectivity**
   ```bash
   # Test DNS resolution
   nslookup api.notion.com
   
   # Test network connectivity
   telnet api.notion.com 443
   ```

3. **Check Authentication Status**
   ```bash
   # Verify Notion token is valid
   curl -X GET "https://api.notion.com/v1/users/me" \
     -H "Authorization: Bearer $NOTION_TOKEN" \
     -H "Notion-Version: 2022-06-28" \
     -w "HTTP Status: %{http_code}\n"
   ```

## Recovery Procedures

### Option A: Temporary Failover (If Notion API is partially functional)

1. **Enable Circuit Breaker Manual Override**
   ```bash
   # Temporarily increase timeout and retry settings
   kubectl patch configmap aican-config --patch '
   data:
     notion_timeout: "60"
     notion_retries: "5"
     notion_backoff: "exponential"
   '
   ```

2. **Route to Secondary Notion Workspace** (if configured)
   ```bash
   # Switch to backup Notion integration
   kubectl set env deployment/aican-workflows NOTION_WORKSPACE_ID=$BACKUP_NOTION_WORKSPACE
   ```

3. **Monitor Recovery**
   - Watch success rate metrics return to normal
   - Verify workflows are completing successfully

### Option B: Graceful Degradation (If Notion API is completely unavailable)

1. **Enable Offline Mode**
   ```bash
   # Enable local caching and queue mode
   kubectl patch configmap aican-config --patch '
   data:
     notion_offline_mode: "true"
     cache_workflow_results: "true"
   '
   ```

2. **Queue Notion Operations**
   ```bash
   # Start Redis queue for failed Notion operations
   kubectl scale deployment/aican-notion-queue --replicas=3
   
   # Verify queue is processing
   kubectl logs -l app=aican-notion-queue --tail=50
   ```

3. **Notify Users**
   ```bash
   # Send status update to users
   curl -X POST "$SLACK_WEBHOOK_URL" \
     -H 'Content-type: application/json' \
     -d '{"text":"⚠️ AiCan workflows temporarily in offline mode due to Notion API issues. Your requests are queued and will be processed when service resumes."}'
   ```

### Option C: Complete Service Bypass (Last Resort)

1. **Disable Notion Integration Temporarily**
   ```bash
   # Disable Notion workflows entirely
   kubectl patch deployment aican-workflows --patch '
   spec:
     template:
       spec:
         containers:
         - name: aican-workflows
           env:
           - name: DISABLE_NOTION_INTEGRATION
             value: "true"
   '
   ```

2. **Route to Alternative Outputs**
   ```bash
   # Enable alternative storage (S3, local files)
   kubectl set env deployment/aican-workflows FALLBACK_STORAGE=s3
   ```

## Post-Recovery Procedures

### Step 1: Verify Full Recovery (10 minutes)
1. **Test End-to-End Workflow**
   ```bash
   # Run test workflow to verify Notion integration
   curl -X POST "$AICAN_API_URL/test/notion-workflow" \
     -H "Authorization: Bearer $TEST_TOKEN" \
     -d '{"test_data": "notion_recovery_test"}'
   ```

2. **Process Queued Operations**
   ```bash
   # Check queue length
   kubectl exec -it redis-0 -- redis-cli llen notion_operations_queue
   
   # Process queued items
   kubectl scale deployment/aican-notion-processor --replicas=5
   ```

3. **Validate Data Integrity**
   - Compare queued operations with successful completions
   - Verify no data loss occurred during outage
   - Check for any partial updates that need cleanup

### Step 2: Communication and Documentation
1. **Update Incident Status**
   ```bash
   # Update status page
   curl -X PUT "$STATUS_PAGE_API/incidents/$INCIDENT_ID" \
     -H "Authorization: Bearer $STATUS_TOKEN" \
     -d '{"status": "resolved", "message": "Notion integration fully restored"}'
   ```

2. **Send Resolution Notification**
   ```bash
   # Notify users of resolution
   curl -X POST "$SLACK_WEBHOOK_URL" \
     -H 'Content-type: application/json' \
     -d '{"text":"✅ AiCan Notion integration fully restored. All queued operations have been processed."}'
   ```

3. **Document Incident**
   - Record total downtime duration
   - Note number of affected workflows/users
   - Document recovery actions taken

## Monitoring and Validation Commands

### Real-time Monitoring
```bash
# Monitor Notion API success rate
watch -n 10 'curl -s "$METRICS_ENDPOINT/api/v1/query?query=notion_api_success_rate" | jq ".data.result[0].value[1]"'

# Check active Notion operations
kubectl get pods -l app=aican-notion-processor -o wide

# Monitor error logs in real-time
kubectl logs -f -l app=aican-workflows | grep -i notion
```

### Health Check Commands
```bash
# Comprehensive Notion integration health check
curl -X GET "$AICAN_API_URL/health/notion" -H "Authorization: Bearer $ADMIN_TOKEN"

# Check queue status
kubectl exec -it redis-0 -- redis-cli info replication

# Validate configuration
kubectl get configmap aican-config -o yaml | grep notion
```

## Escalation Procedures

### Level 1: Self-Service Recovery (0-15 minutes)
- Follow automated recovery procedures
- Check common issues (network, auth, quotas)
- Attempt graceful degradation

### Level 2: Engineering Team (15-30 minutes)
- Escalate to engineering manager
- Contact Notion support if external issue
- Consider emergency deployment of fixes

### Level 3: Executive Leadership (30+ minutes)
- Escalate to CTO for major business impact
- Coordinate with customer success team
- Prepare public communication if needed

## Common Issues and Quick Fixes

### Issue: Rate Limiting
```bash
# Check current rate limit status
curl -I "https://api.notion.com/v1/users/me" \
  -H "Authorization: Bearer $NOTION_TOKEN"

# Implement exponential backoff
kubectl patch deployment aican-workflows --patch '
spec:
  template:
    spec:
      containers:
      - name: aican-workflows
        env:
        - name: NOTION_RATE_LIMIT_BACKOFF
          value: "exponential"
'
```

### Issue: Authentication Expiry
```bash
# Rotate Notion token
kubectl create secret generic notion-token \
  --from-literal=token=$NEW_NOTION_TOKEN \
  --dry-run=client -o yaml | kubectl apply -f -

# Restart services to pick up new token
kubectl rollout restart deployment/aican-workflows
```

### Issue: Workspace Permission Changes
```bash
# Test workspace access
curl -X GET "https://api.notion.com/v1/databases" \
  -H "Authorization: Bearer $NOTION_TOKEN" \
  -H "Notion-Version: 2022-06-28"

# Update workspace configuration if needed
kubectl patch configmap aican-config --patch '
data:
  notion_workspace_id: "$UPDATED_WORKSPACE_ID"
'
```

## Prevention and Monitoring

### Proactive Monitoring
- Set up alerts for Notion API rate limit approaching
- Monitor Notion status page via RSS/API
- Implement health checks every 60 seconds
- Track error patterns and trends

### Resilience Improvements
- Implement circuit breaker with configurable thresholds
- Add retry logic with jitter and exponential backoff
- Cache frequently accessed Notion data
- Implement graceful degradation for non-critical operations

---

*Last Updated: January 2025*
*Review Schedule: Monthly or after each incident*
*Owner: Site Reliability Engineering Team*