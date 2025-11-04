# Emergency Rollback Procedures

## Critical Situation Assessment

**Trigger Points for Emergency Rollback**:
1. **API Errors**: Unhandled exceptions in license verification or payment processing
2. **Database Issues**: Migrations failed or data corruption detected
3. **Authentication Failures**: > 5% of requests getting 401/403
4. **Revenue Loss**: Payment processing failures affecting customer purchases
5. **Service Unavailability**: API responding with 500 > 2 consecutive times

---

## Immediate Response Protocol (< 1 minute)

### Step 1: Stop New Deployments
```bash
# Cancel any running deployments
gh workflow run cancel -R teano-uTTu-9788/AiCan_Read

# Halt incoming traffic if possible (load balancer)
# Contact infrastructure team immediately
```

### Step 2: Assess Current State
```bash
# Check which version is running
curl https://aican-read-prod.onrender.com/api/health
# Response should include version info

# Check recent logs
gh run view -R teano-uTTu-9788/AiCan_Read --log | tail -100
```

### Step 3: Make Rollback Decision

**DO ROLLBACK IF**:
- Core functionality broken (license verification failing)
- Payment processing errors (Gumroad webhook not working)
- Database migrations failed
- Authentication system down

**DO NOT ROLLBACK IF**:
- Only test failures (6 ADSM failures are non-critical)
- Specific feature broken but core systems operational
- Minor performance issues

---

## Rollback Execution (< 5 minutes)

### Option A: Render Service Rollback

**Fastest method** - Roll back to previous working deployment

```bash
# 1. Connect to Render dashboard
# 2. Go to: Services → AiCan-Read (Production)
# 3. Go to: Deployments tab
# 4. Find last SUCCESSFUL deployment (before broken one)
# 5. Click "Redeploy" button

# Estimated time: 2-3 minutes for full rollback
```

### Option B: Git Revert + Redeploy

**When Render UI not available**:

```bash
# Identify problematic commit
git log --oneline | head -5

# Revert to last known good commit
LAST_GOOD_COMMIT="625d798"  # manifest fix
git revert HEAD

# Create emergency commit
git commit -m "EMERGENCY ROLLBACK: Reverting to stable version

Reason: [describe issue]
Previous commit: $(git rev-parse HEAD^)
Stable version: $LAST_GOOD_COMMIT

🚨 Emergency rollback procedure
Emergency timestamp: $(date)"

# Push rollback
git push origin main

# Monitor deployment
gh run watch -R teano-uTTu-9788/AiCan_Read
```

### Option C: Database Rollback (If Migrations Failed)

```bash
# Only if database schema is corrupted
# CRITICAL: Must have backups!

# 1. Stop API server (prevents ongoing damage)
# Kill all running instances

# 2. Restore from backup
psql $DATABASE_URL < /backups/pre-deployment-backup.sql

# 3. Verify data integrity
psql $DATABASE_URL -c "
  SELECT COUNT(*) as license_count FROM licenses;
  SELECT COUNT(*) as sales_count FROM sales;
"

# 4. Restart API
# Re-deploy previous version
```

---

## Recovery Validation (Parallel Execution)

Run these checks in parallel - first one to fail triggers escalation:

```bash
#!/bin/bash

echo "🚨 EMERGENCY RECOVERY VALIDATION"
echo "================================="
echo ""

# Check 1: API Health
echo "CHECK 1: API Health"
if curl -s https://aican-read-prod.onrender.com/api/health | grep -q '"status":"ok"'; then
  echo "✅ API responding"
else
  echo "❌ API NOT responding - escalate immediately"
  exit 1
fi

# Check 2: License Verification
echo "CHECK 2: License Verification"
curl -s -X POST https://aican-read-prod.onrender.com/api/verify-license \
  -H "Content-Type: application/json" \
  -d '{"licenseKey":"test"}' | grep -q "error"
if [ $? -eq 0 ]; then
  echo "✅ License verification working"
else
  echo "❌ License verification broken"
  exit 1
fi

# Check 3: Database Connectivity
echo "CHECK 3: Database Connectivity"
if psql $DATABASE_URL -c "SELECT 1" > /dev/null 2>&1; then
  echo "✅ Database accessible"
else
  echo "❌ Database NOT accessible"
  exit 1
fi

# Check 4: Critical Tables
echo "CHECK 4: Critical Tables"
psql $DATABASE_URL -c "
  SELECT 'licenses'   as table_name, COUNT(*) as count FROM licenses
  UNION ALL
  SELECT 'sales'      as table_name, COUNT(*) as count FROM sales
  UNION ALL
  SELECT 'users'      as table_name, COUNT(*) as count FROM users;
" | grep -v "^-" | tail -n +2

echo ""
echo "✅ All checks passed - Recovery successful"
```

---

## Communication During Rollback

### Immediate (< 1 min)
```bash
# Post to GitHub Issue #216
gh issue comment 216 -R teano-uTTu-9788/AiCan_2.0 \
  -b "🚨 EMERGENCY ROLLBACK INITIATED
  
Reason: [describe issue]
Affected systems: [list systems]
Customer impact: [estimate downtime]
ETA for recovery: [estimate]

Status: Rolling back to commit $LAST_GOOD_COMMIT"
```

### Updates (Every 2 minutes)
```bash
gh issue comment 216 -R teano-uTTu-9788/AiCan_2.0 \
  -b "⏳ ROLLBACK IN PROGRESS

Step: [current step]
Progress: [percentage]
ETA: [remaining time]
Latest status: [latest info]"
```

### Completion
```bash
gh issue comment 216 -R teano-uTTu-9788/AiCan_2.0 \
  -b "✅ ROLLBACK COMPLETE

New version: $ROLLED_BACK_COMMIT
Downtime: [total duration]
Systems recovered: [list all systems]
Root cause: [brief explanation]
Next steps: [investigation plan]"
```

---

## Post-Rollback Investigation

### Immediate (< 1 hour)
1. Collect all error logs
2. Identify specific failure cause
3. Create incident issue for tracking
4. Notify relevant team members

### Short-term (< 1 day)
1. Root cause analysis
2. Unit tests for failure scenario
3. Code review of problematic changes
4. Deploy fix to staging

### Long-term (< 1 week)
1. Add monitoring/alerting for similar issues
2. Update deployment procedures
3. Incident post-mortem
4. Knowledge base documentation

---

## Automation for Key Scenarios

### Automatic Rollback Trigger (Optional)
```bash
# Monitor for critical failures and auto-rollback
# Only if you have confidence in rollback process

while true; do
  HEALTH=$(curl -s https://aican-read-prod.onrender.com/api/health)
  
  if ! echo "$HEALTH" | grep -q '"status":"ok"'; then
    echo "❌ Health check failed - INITIATING AUTO-ROLLBACK"
    
    # Get last good commit
    LAST_GOOD=$(git log --oneline --all --grep="SUCCESS\|PASS" | head -1 | awk '{print $1}')
    
    # Trigger rollback
    git revert HEAD
    git push origin main
    
    # Alert team
    gh issue comment 216 -R teano-uTTu-9788/AiCan_2.0 -b "🚨 AUTO-ROLLBACK TRIGGERED"
    
    break
  fi
  
  sleep 300  # Check every 5 minutes
done
```

---

## Critical Contacts & Resources

**If rollback fails**:
1. Contact Render support
2. Escalate to DevOps lead
3. Begin manual database recovery from backups

**Key documentation**:
- Render deployment dashboard: https://dashboard.render.com
- GitHub deployment logs: Actions tab
- Database backup location: [specify]
- Previous working versions: Git tags

---

## Success Criteria for Rollback

✅ **Rollback successful when**:
- API health check passing
- License verification working
- All critical tables accessible
- No pending errors in logs
- Customer-facing functionality restored
- All checks pass > 5 minutes continuously

❌ **Rollback FAILED if**:
- Health check fails > 2 consecutive times
- Database still inaccessible
- Critical errors in logs
- Customer-facing features still broken

