# CI/CD Pipeline Troubleshooting Guide

## Common Issues and Solutions

### 1. Workflow Not Triggering After Push
**Symptom:** No workflow run visible in GitHub Actions

**Solutions:**
- Wait 30-60 seconds (GitHub needs time to process)
- Verify GitHub Actions is enabled: Settings > Actions > General > Allow all actions
- Check branch protection rules don't block workflows
- Push to `develop` or `main` branch (not feature branches)

```bash
git push origin develop
```

### 2. Regression Test Failure (CRITICAL)
**Symptom:** Workflow fails at "Run regression prevention tests"

**Cause:** Test suite didn't maintain 91.2% baseline (52/57 tests passing)

**Solution:**
```bash
# Check local test results
npm test

# Fix failing tests, then retry
git add .
git commit -m "fix: resolve failing tests"
git push origin develop
```

### 3. Render Deployment Fails
**Symptom:** Workflow passes tests but deployment fails

**Check:**
1. Render API key is valid
2. Service IDs are correct
3. Render service is not suspended

```bash
# Verify secrets
/tmp/verify-secrets.sh

# Check Render service status
curl -s "https://api.render.com/v1/services/srv-d42tgap5pdvs73df32hg" \
  -H "authorization: Bearer rnd_WCvUxU0xaQXjKJz3WZLjTZrs06tK" | jq '.service.suspended'
```

### 4. Health Check Timeout
**Symptom:** Deployment succeeds but health check fails

**Solution:**
1. Wait for Render to fully boot (30-60 seconds)
2. Check health endpoint is responding:

```bash
curl https://aican-read-prod.onrender.com/api/health
```

### 5. Git Push Rejected
**Symptom:** "remote contains work that you do not have locally"

**Solution:**
```bash
git pull origin main
git push origin main
```

## Monitoring Workflow

```bash
# Watch workflow in real-time
/tmp/monitor-workflow.sh develop

# View all recent runs
gh run list -R teano-uTTu-9788/AiCan_Read --limit 5

# Get detailed logs for a run
gh run view <RUN_ID> --log
```

## Manual Secret Update

If secrets need to be updated:

```bash
# Update individual secret
echo "new-value" | gh secret set RENDER_API_KEY

# Or run full configuration
/tmp/configure-github-secrets.sh
```

## Contact Points

**GitHub Actions Dashboard:**
https://github.com/teano-uTTu-9788/AiCan_Read/actions

**Render Dashboard:**
https://dashboard.render.com/

**Test Results Locally:**
```bash
npm test
npm test -- tests/regression-prevention.test.ts
```

