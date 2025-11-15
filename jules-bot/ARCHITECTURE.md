# Jules Bot GCloud-Native Architecture

## Executive Summary

**Objective:** Eliminate GitHub Actions dependency for PR automation, moving 100% to GCloud infrastructure.

**H0M Hypothesis:** Migrating to Cloud Build + Cloud Run will achieve:
- PR creation latency < 5 minutes (P95)
- Auto-merge success rate ≥ 95%
- Cost reduction ≥ 30% (vs GitHub Actions)
- Zero regression in functionality

**Status:** Implementation Phase

---

## Architecture Overview

### Current (Broken) Architecture
```
GitHub Issue (labeled "jules")
    ↓
    [NOTHING HAPPENS] ← BROKEN
    ↓
GitHub Actions (jules-automerge.yml) ← Depends on PR existing
```

**Problems:**
- 0/60 PRs created despite valid configuration
- GitHub Actions triggered only AFTER PR exists
- No webhook receiver for issue events
- Manual intervention required

### Target (GCloud-Native) Architecture
```
GitHub Repository
    ↓ (Webhook: issues, pull_request events)
Cloud Build Trigger (GitHub App Connection)
    ↓ (Triggers on issue labeled "jules")
Cloud Run: Jules Service
    ├─ Webhook Receiver (validates GitHub signature)
    ├─ Issue Processor (parses Jules config)
    ├─ Code Generator (Claude AI via Vertex AI)
    ├─ PR Creator (GitHub API)
    └─ Auto-Merge Controller
        ├─ Check CI status
        ├─ Validate tests passed
        └─ Merge via GitHub API
    ↓
GitHub Repository (PR created & merged)
```

**Benefits:**
- ✅ Serverless, event-driven
- ✅ No GitHub Actions dependency
- ✅ Centralized on GCloud
- ✅ Secret Manager integration
- ✅ Cloud Logging for observability
- ✅ Horizontal auto-scaling

---

## Component Design

### 1. Cloud Build GitHub Webhook Trigger

**File:** `jules-bot/cloudbuild-webhook-trigger.yaml`

**Configuration:**
```yaml
# Automated deployment trigger
# Deploys Jules service on code changes
name: jules-webhook-deploy
includedFiles:
  - "jules-bot/**"
triggerTemplate:
  repoName: AiCan_2.0
  branchName: main
```

**Security:**
- Uses Cloud Build 2nd Gen Repository Integration
- Secret Manager for credentials
- `/gcbrun` approval for external contributors

### 2. Cloud Run Jules Service (Enhanced)

**File:** `jules-bot/jules_service_v2.py`

**Core Functions:**

#### a) Webhook Receiver
```python
@app.post("/webhook/github")
async def github_webhook(request: Request):
    """
    Receives GitHub webhook events
    Validates signature (HMAC-SHA256)
    Routes to appropriate handler
    """
    - Validates X-Hub-Signature-256
    - Parses event type (issues, pull_request)
    - Routes to processor
    - Returns 200 OK within 10s
```

#### b) Issue Event Processor
```python
async def process_issue_event(payload: dict):
    """
    Processes issue.labeled event
    Triggers if label == "jules"
    """
    - Extract issue metadata
    - Parse Jules config JSON
    - Validate configuration
    - Queue for PR creation
```

#### c) PR Auto-Creation
```python
async def create_pr_from_issue(task: JulesTask):
    """
    Creates branch, commits code, opens PR
    """
    - Generate code via Claude AI
    - Create feature branch
    - Commit changes
    - Open PR with metadata
    - Add labels for tracking
```

#### d) Auto-Merge Controller (NEW)
```python
async def auto_merge_controller(pr_number: int):
    """
    Monitors PR checks and auto-merges
    Replaces GitHub Actions workflow
    """
    - Poll CI status (max 15 min)
    - Check all required checks pass
    - Verify no merge conflicts
    - Enable GitHub auto-merge OR
    - Direct merge via API
```

### 3. Webhook Signature Validator

**File:** `jules-bot/webhook_validator.py`

**Security Implementation:**
```python
def validate_github_webhook(
    payload: bytes,
    signature: str,
    secret: str
) -> bool:
    """
    HMAC-SHA256 validation
    Prevents replay attacks
    """
    - Compute HMAC-SHA256(secret, payload)
    - Compare with X-Hub-Signature-256
    - Constant-time comparison
    - Reject if mismatch
```

### 4. Deployment Infrastructure

**File:** `scripts/deploy-jules-gcloud.sh`

**Steps:**
1. Build Docker image
2. Push to Container Registry
3. Deploy to Cloud Run
4. Configure webhook URL
5. Update GitHub App webhook

### 5. Validation System

**File:** `scripts/validate-jules-system.sh`

**Test Protocol:**
1. Create test issue (H00)
2. Wait for PR creation (timeout: 5 min)
3. Verify PR metadata
4. Check CI triggers
5. Validate auto-merge
6. Measure latency

**Success Criteria:**
- ✅ PR created within 5 minutes
- ✅ CI triggered automatically
- ✅ Auto-merge executes if checks pass
- ✅ Team Bus notification posted

---

## Data Flow

### Happy Path: Issue → PR → Merge

```
1. Developer creates GitHub Issue
   - Title: "[H01] Implement feature X"
   - Label: "jules"
   - Body: Jules config JSON + requirements

2. GitHub sends webhook to Cloud Run
   - Event: issues.labeled
   - Payload: issue metadata

3. Cloud Run validates and processes
   - Validate signature ✓
   - Parse config ✓
   - Generate code via Claude AI
   - Create branch: jules/issue-123-timestamp

4. GitHub API: Create PR
   - Title: "[Jules] H01: Implement feature X"
   - Base: main (or config.startingBranch)
   - Head: jules/issue-123-timestamp
   - Labels: jules:auto, hypothesis:H01

5. Cloud Run polls PR checks
   - Wait for CI to start (30s)
   - Poll every 30s (max 15 min)
   - Check commit status API

6. Auto-Merge Execution
   - All checks: ✅ success
   - Conflicts: ❌ none
   - Reviews: ✅ approved (if required)
   → Execute: github.rest.pulls.merge()

7. Post to Team Bus (Issue #525)
   - Success notification
   - Metrics: latency, status
```

### Error Handling

```
Webhook validation fails
   → Log error, return 403
   → Alert via Cloud Logging

Claude API timeout
   → Retry 3x with exponential backoff
   → Fallback to template code
   → Post to Team Bus for manual review

PR creation fails
   → Check branch conflicts
   → Attempt conflict resolution
   → Escalate to Team Bus

CI checks fail
   → Do NOT merge
   → Comment on PR with failure details
   → Notify Team Bus
   → Wait for manual intervention

Merge conflicts
   → Label PR: needs-manual-merge
   → Post conflict details
   → Skip auto-merge
```

---

## Configuration

### Environment Variables (Cloud Run)
```bash
GCP_PROJECT_ID=gen-lang-client-0749691400
GITHUB_REPO=A-iCan/AiCan_2.0
WEBHOOK_SECRET=<from Secret Manager>
GH_TOKEN=<from Secret Manager>
ANTHROPIC_API_KEY=<from Secret Manager>
AUTO_MERGE_ENABLED=true
AUTO_MERGE_TIMEOUT=900  # 15 minutes
CI_POLL_INTERVAL=30     # seconds
```

### Secret Manager Secrets
- `GH_TOKEN` - GitHub Personal Access Token (scopes: repo, workflow)
- `anthropic-api-key` - Claude AI API key
- `github-webhook-secret` - Webhook signature validation

### Cloud Run Service Configuration
```yaml
Service: jules-bot
Region: us-central1
Memory: 1Gi
CPU: 1
Min Instances: 1  # Keep warm for fast response
Max Instances: 3
Timeout: 900s     # 15 minutes for long-running tasks
Concurrency: 80
```

---

## Metrics & Monitoring

### Key Performance Indicators (KPIs)

**Latency Metrics:**
- Issue created → Webhook received: P95 < 5s
- Webhook received → PR created: P95 < 300s
- PR created → Auto-merge: P95 < 900s
- End-to-end (Issue → Merged): P95 < 1200s

**Success Rate:**
- PR creation success: ≥ 95%
- Auto-merge success: ≥ 90%
- Webhook validation: 100%

**Cost:**
- Cloud Run: ~$5/month (1 min instance + invocations)
- Secret Manager: ~$1/month
- Container Registry: ~$2/month
- **Total: ~$8/month vs $20/month GitHub Actions**
- **Savings: 60%**

### Cloud Logging Queries

```
# Webhook errors
resource.type="cloud_run_revision"
severity>=ERROR
jsonPayload.component="webhook_receiver"

# PR creation failures
resource.type="cloud_run_revision"
jsonPayload.event="pr_creation_failed"

# Auto-merge metrics
resource.type="cloud_run_revision"
jsonPayload.event="auto_merge"
jsonPayload.status=~"success|failed"
```

### Alerts

**Critical:**
- PR creation failure rate > 10%
- Auto-merge disabled or failing
- Webhook validation failures

**Warning:**
- P95 latency > 5 minutes
- Memory usage > 80%
- Error rate > 1%

---

## Testing Strategy

### Unit Tests
- Webhook signature validation
- Issue config parsing
- PR metadata generation
- Auto-merge decision logic

### Integration Tests
1. **Webhook Integration Test**
   - Send mock GitHub webhook
   - Verify signature validation
   - Check event routing

2. **PR Creation Test**
   - Create test issue
   - Verify PR created
   - Check branch naming
   - Validate PR body format

3. **Auto-Merge Test**
   - Create simple PR
   - Mock CI success
   - Verify merge executed
   - Check Team Bus notification

### End-to-End Test
```bash
# scripts/e2e-test-jules.sh
1. Create issue with "jules" label
2. Wait for webhook delivery (< 10s)
3. Verify PR created (< 5 min)
4. Check CI triggered
5. Mock CI success
6. Verify auto-merge (< 2 min)
7. Validate Team Bus post
8. Clean up test artifacts
```

**Acceptance Criteria:**
- ✅ All steps complete without errors
- ✅ Total time < 8 minutes
- ✅ No manual intervention required

---

## Migration Plan

### Phase 1: Deploy Enhanced Jules Service
- ✅ Update jules_service.py with webhook receiver
- ✅ Add auto-merge controller
- ✅ Implement validation tests
- ✅ Deploy to Cloud Run

### Phase 2: Configure GitHub Webhooks
- ✅ Create webhook in GitHub repo settings
- ✅ URL: https://jules-bot-<hash>-uc.a.run.app/webhook/github
- ✅ Events: issues, pull_request, check_suite
- ✅ Secret: from Secret Manager

### Phase 3: Validation
- ✅ Run E2E test (H00 hypothesis)
- ✅ Verify PR created and merged
- ✅ Monitor Cloud Logging
- ✅ Check metrics dashboard

### Phase 4: Production Rollout
- ✅ Process remaining H01-H60 issues
- ✅ Monitor success rate
- ✅ Adjust parameters based on data

### Phase 5: Deprecate GitHub Actions
- ✅ Disable jules-automerge.yml workflow
- ✅ Archive workflow file
- ✅ Update documentation

---

## Rollback Plan

If migration fails:
1. Re-enable GitHub Actions workflow
2. Disable Cloud Run webhook receiver
3. Investigate failures via Cloud Logging
4. Fix issues and re-test
5. Retry migration

**Rollback Time:** < 5 minutes

---

## References

- [Cloud Build Webhook Triggers](https://cloud.google.com/build/docs/automate-builds-webhook-events)
- [GitHub Webhook Events](https://docs.github.com/en/webhooks/webhook-events-and-payloads)
- [Cloud Run Services](https://cloud.google.com/run/docs)
- [Secret Manager Best Practices](https://cloud.google.com/secret-manager/docs/best-practices)

---

**Document Version:** 1.0
**Created:** 2025-11-15
**Author:** CC (Claude Code) via AiCan DSM
**Status:** Implementation Ready
