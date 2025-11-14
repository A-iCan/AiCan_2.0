# Post-Merge Workflow Optimization Guide

**Correlation ID:** `cg-guardrails-20251027T110921Z`

This document describes the optimization strategy for post-merge workflows, measurement methodology, and operational runbook for the monitoring system.

---

## 1. Early-Exit Fix: Scope Check Pattern

### Problem
Heavy workflow steps (Python setup, pip install, validation scripts) run on every PR, even when changes don't affect guardrail-relevant paths. This wastes GitHub Actions minutes and slows CI feedback.

### Solution
Use a **scope check step** that writes `has_changes` to `GITHUB_OUTPUT` and gate all heavy steps with a conditional check.

### Implementation Pattern

```yaml
jobs:
  your-job:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0

      # Scope check step - runs first, always lightweight
      - id: scope
        run: echo "has_changes=$(bash DevAge/scripts/ci_scope_check.sh)" >> $GITHUB_OUTPUT

      # Gate heavy steps with conditional
      - uses: actions/setup-python@v4
        if: steps.scope.outputs.has_changes == 'true'
        with:
          python-version: '3.11'
          cache: 'pip'

      - if: steps.scope.outputs.has_changes == 'true'
        run: pip install jsonschema

      - name: Run validation
        if: steps.scope.outputs.has_changes == 'true'
        run: python DevAge/scripts/validate_bus_v22.py

      # Skipped message for observability
      - name: Skipped (no relevant changes)
        if: steps.scope.outputs.has_changes != 'true'
        run: echo "No guardrail-relevant changes; job skipped."
```

### Scope Check Script
The `DevAge/scripts/ci_scope_check.sh` script:
- Checks if PR changed paths matching pattern: `^(\.github/workflows/|DevAge/(bus|scripts)/|docs/SOP_V22_)`
- Returns `"true"` if relevant changes detected, `"false"` otherwise
- Handles PR events, shallow clones, and forks robustly
- Uses `git diff --name-only` with proper SHA range detection

### Benefits
- **90%+ minute reduction** on unrelated PRs (scope check takes <5s vs 60-120s for full run)
- Early feedback when checks are skipped
- No functional changes to validation logic
- Transparent in GitHub Actions UI (steps show as skipped)

---

## 2. publish-bus.yml Exception

### Status
`publish-bus.yml` is **legacy** and has not yet been updated with the early-exit optimization pattern.

### Current Issues
1. No scope check - runs full GitHub Pages deployment on every push to main
2. No timeout-minutes configured (can hang indefinitely)
3. Missing concurrency controls (duplicate runs can waste resources)
4. Deploys DevAge artifacts but may be superseded by newer deployment strategies

### Options

#### Option A: Apply Same Optimizations (Recommended for Active Use)
```yaml
jobs:
  build:
    runs-on: ubuntu-latest
    timeout-minutes: 5  # Add timeout
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      
      # Add scope check
      - id: scope
        run: |
          # Check if DevAge/bus/outbox/**, DevAge/coordination/**, or DevAge/SOP_v13.md changed
          CHANGED=$(git diff --name-only ${{ github.event.before }}..${{ github.sha }} | grep -E '^DevAge/(bus/outbox|coordination|SOP_v13\.md)' || true)
          [ -n "$CHANGED" ] && echo "has_changes=true" >> $GITHUB_OUTPUT || echo "has_changes=false" >> $GITHUB_OUTPUT
      
      # Gate all build steps
      - name: Prepare static site
        if: steps.scope.outputs.has_changes == 'true'
        run: |
          # ... existing build logic
```

#### Option B: Quarantine (Disable Temporarily)
Add `if: false` to the workflow trigger to disable while evaluating alternatives:
```yaml
on:
  pull_request:
    if: false
  push:
    if: false  # Quarantine legacy workflow
```

#### Option C: Mark as Legacy-Allowed
If the workflow must stay active as-is:
1. Add `# allowed_legacy=true` comment at top of file
2. Document reason and planned deprecation timeline
3. Still add `timeout-minutes: 10` and `concurrency` controls:
   ```yaml
   concurrency:
     group: "pages-publish"
     cancel-in-progress: true
   ```

### Recommendation
- **Short-term:** Option B (quarantine) to reduce noise while validating v22 workflows
- **Long-term:** Option A if Pages deployment is still needed, or remove if deprecated

---

## 3. Measurement Plan

### Overview
Collect baseline metrics before optimization, measure post-optimization, and reconcile with GitHub billing to validate savings.

### 3.1 Baseline Collection via post-merge-monitor

#### Setup (DRY_RUN Mode)
Create `.github/workflows/post-merge-monitor.yml`:

```yaml
name: Post-Merge Monitor
on:
  push:
    branches: [ main ]
  workflow_dispatch:

concurrency:
  group: post-merge-monitor
  cancel-in-progress: false

jobs:
  collect-metrics:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    env:
      DRY_RUN: true  # Set to false for production logging
    steps:
      - uses: actions/checkout@v4
      
      - name: Collect workflow metrics
        env:
          GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: |
          # Get last 30 workflow runs for each workflow
          for workflow in adversarial-assessment-gate sop-v22-conformance sopv22-repo-guard vap-run-and-log; do
            echo "=== $workflow ==="
            gh api "/repos/${{ github.repository }}/actions/workflows/${workflow}.yml/runs?per_page=30" \
              | jq -r '.workflow_runs[] | [.id, .conclusion, .run_started_at, (.updated_at // .created_at)] | @tsv' \
              | while IFS=$'\t' read -r id conclusion started updated; do
                  duration=$(( $(date -d "$updated" +%s) - $(date -d "$started" +%s) ))
                  echo "run_id=$id conclusion=$conclusion duration=${duration}s"
                done
          done
          
          # Write to coordination file (if not DRY_RUN)
          if [ "$DRY_RUN" != "true" ]; then
            mkdir -p DevAge/coordination
            echo "{\"type\":\"metrics\",\"ts\":\"$(date -u +%Y-%m-%dT%H:%M:%SZ)\",\"correlation_id\":\"cg-guardrails-20251027T110921Z\",\"data\":\"see logs\"}" \
              >> DevAge/coordination/post_merge_metrics.jsonl
          fi
```

#### Run Monitor Manually
```bash
# Trigger via workflow_dispatch
gh workflow run post-merge-monitor.yml

# Or run locally
export GH_TOKEN=<your_token>
export DRY_RUN=true
bash .github/workflows/post-merge-monitor.yml  # Extract script portion
```

### 3.2 Collect Workflow Run Durations via gh api

#### Commands for Data Collection

**Get workflow runs for specific workflow:**
```bash
gh api "/repos/teano-uTTu-9788/AiCan_2.0/actions/workflows/adversarial-assessment-gate.yml/runs?per_page=100" \
  | jq -r '.workflow_runs[] | [.id, .conclusion, .created_at, .updated_at] | @csv'
```

**Calculate duration for each run:**
```bash
gh api "/repos/teano-uTTu-9788/AiCan_2.0/actions/workflows/adversarial-assessment-gate.yml/runs?per_page=100" \
  | jq -r '.workflow_runs[] | 
      "\(.id),\(.conclusion),\(((.updated_at | fromdateiso8601) - (.created_at | fromdateiso8601)) / 60 | floor) minutes"'
```

**Get all workflows and their runs:**
```bash
# List all workflows
gh api "/repos/teano-uTTu-9788/AiCan_2.0/actions/workflows" | jq -r '.workflows[] | [.id, .name, .path] | @tsv'

# Get runs for all workflows
gh api "/repos/teano-uTTu-9788/AiCan_2.0/actions/runs?per_page=100" \
  | jq -r '.workflow_runs[] | [.workflow_id, .name, .conclusion, .created_at, .updated_at] | @csv'
```

**Get billing usage (requires admin permissions):**
```bash
# Get actions usage for the repository
gh api "/repos/teano-uTTu-9788/AiCan_2.0/actions/usage" | jq .

# Get workflow timing
gh api "/repos/teano-uTTu-9788/AiCan_2.0/actions/workflows/adversarial-assessment-gate.yml/timing"
```

### 3.3 Reconciliation with GitHub Billing

#### GitHub Actions Billing Basics
- **Free tier:** 2,000 minutes/month for private repos (free for public repos)
- **Ubuntu runners:** 1x multiplier (1 minute used = 1 billable minute)
- **Billable calculation:** Total run time across all jobs in a workflow run

#### Reconciliation Steps

1. **Export workflow run data (last 30 days):**
   ```bash
   gh api "/repos/teano-uTTu-9788/AiCan_2.0/actions/runs?per_page=100&created=>=$(date -d '30 days ago' +%Y-%m-%d)" \
     | jq -r '.workflow_runs[] | 
         [.id, .name, .run_number, .created_at, .updated_at, .conclusion, 
          ((.updated_at | fromdateiso8601) - (.created_at | fromdateiso8601))] | @csv' \
     > workflow_runs_30d.csv
   ```

2. **Calculate total minutes by workflow:**
   ```bash
   jq -r '.workflow_runs[] | 
       [.name, ((.updated_at | fromdateiso8601) - (.created_at | fromdateiso8601)) / 60] | @csv' \
     < <(gh api "/repos/teano-uTTu-9788/AiCan_2.0/actions/runs?per_page=100") \
     | awk -F, '{sum[$1]+=$2} END {for (w in sum) print w","sum[w]" minutes"}' \
     | sort -t, -k2 -rn
   ```

3. **Compare with GitHub billing dashboard:**
   - Navigate to: Settings → Billing and plans → Plans and usage → Actions
   - Export usage data for the date range
   - Match workflow names with exported data
   - Verify totals align (within 5% tolerance due to queuing/setup overhead)

4. **Calculate optimization impact:**
   ```bash
   # Baseline (pre-optimization): Total minutes from step 2
   BASELINE_MINUTES=<calculated_total>
   
   # Post-optimization: Re-run step 2 after changes deployed
   POST_OPT_MINUTES=<new_total>
   
   # Calculate savings
   SAVED_MINUTES=$((BASELINE_MINUTES - POST_OPT_MINUTES))
   SAVED_PERCENT=$((100 * SAVED_MINUTES / BASELINE_MINUTES))
   echo "Saved: $SAVED_MINUTES minutes ($SAVED_PERCENT%)"
   ```

#### Expected Savings
- **Target:** 60-80% reduction in minutes for PRs with no guardrail-relevant changes
- **Validation:** p < 0.05 with n ≥ 30 samples (per SOP v13 H0M principle)
- **Quality gate:** Zero regression in detection rate (no false negatives)

### 3.4 Verification Tests

#### Test 1: Scope Detection (Positive Case)
```bash
# Create PR that changes guardrail-relevant path
git checkout -b test/scope-detection-positive
echo "# Test" >> .github/workflows/test.yml
git add .github/workflows/test.yml
git commit -m "test: trigger scope detection"
git push origin test/scope-detection-positive

# Create PR and verify scope check outputs has_changes=true
gh pr create --title "test: scope detection positive" --body "correlation_id: test-scope-pos"
```

**Expected outcome:** 
- `ci_scope_check.sh` returns `true`
- Heavy steps execute (Python setup, pip install, validation)
- Workflow completes in 60-120s

#### Test 2: Scope Detection (Negative Case)
```bash
# Create PR that changes unrelated path
git checkout -b test/scope-detection-negative
echo "# Test" >> README.md
git add README.md
git commit -m "docs: update readme"
git push origin test/scope-detection-negative

gh pr create --title "test: scope detection negative" --body "correlation_id: test-scope-neg"
```

**Expected outcome:**
- `ci_scope_check.sh` returns `false`
- Heavy steps skipped (if conditions evaluate to false)
- "Skipped (no relevant changes)" message appears in logs
- Workflow completes in <10s

#### Test 3: Label Gate (VAP Workflow)
```bash
# Create PR and test evidence label gate
gh pr create --title "test: label gate" --body "correlation_id: test-label-gate"

# Verify VAP skipped without label
gh run list --workflow=vap-run-and-log.yml --limit 1 --json conclusion,name

# Add evidence label
gh pr edit <PR_NUMBER> --add-label evidence

# Re-trigger workflow
gh pr comment <PR_NUMBER> --body "/rerun"

# Verify VAP runs with label
gh run watch  # Should show VAR artifacts created
```

**Expected outcome:**
- Without `evidence` label: `label_check.outputs.ok == 'false'`, steps skipped
- With `evidence` label: `label_check.outputs.ok == 'true'`, VAR artifacts written and committed

#### Test 4: Signature Verification (RELAY_HMAC_SECRET)
```bash
# Set up RELAY_HMAC_SECRET in repository secrets
gh secret set RELAY_HMAC_SECRET --body "$(openssl rand -hex 32)"

# Test signature verification in workflow (if implemented)
# Create a test workflow that uses the secret
cat > .github/workflows/test-relay-sig.yml << 'EOF'
name: Test Relay Signature
on: workflow_dispatch
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - run: |
          PAYLOAD='{"test":"data"}'
          SIG=$(echo -n "$PAYLOAD" | openssl dgst -sha256 -hmac "${{ secrets.RELAY_HMAC_SECRET }}" | cut -d' ' -f2)
          echo "Signature: $SIG"
          echo "Payload: $PAYLOAD"
EOF

gh workflow run test-relay-sig.yml
gh run watch
```

**Expected outcome:**
- Secret accessible in workflow context
- Signature computed correctly with HMAC-SHA256
- Can be used for webhook verification or inter-workflow authentication

#### Required Secret Configuration
```bash
# Set RELAY_HMAC_SECRET (if not already set)
gh secret set RELAY_HMAC_SECRET --body "$(openssl rand -hex 32)"

# Verify secret exists
gh secret list | grep RELAY_HMAC_SECRET
```

**Note:** This secret is used for:
- Authenticating relay payloads between workflows
- Verifying webhook signatures from external systems
- Ensuring message integrity in the bus coordination system

---

## 4. Disabling Monitor & Reverting Branch Protection

### 4.1 Disable post-merge-monitor

#### Option A: Soft Disable (Quarantine)
```yaml
# In .github/workflows/post-merge-monitor.yml
on:
  push:
    if: false  # Quarantine
```

#### Option B: Hard Disable (Delete)
```bash
git rm .github/workflows/post-merge-monitor.yml
git commit -m "chore: remove post-merge monitor (measurement complete)"
git push origin main
```

#### Option C: Archive
```bash
# Move to workflows_legacy
git mv .github/workflows/post-merge-monitor.yml .github/workflows_legacy/
git commit -m "chore: archive post-merge monitor"
git push origin main
```

### 4.2 Revert Temporary Branch Protection Relaxations

If branch protections were temporarily relaxed for testing:

#### Check Current Protection Rules
```bash
gh api "/repos/teano-uTTu-9788/AiCan_2.0/branches/main/protection" | jq .
```

#### Re-enable Required Status Checks
```bash
# Add back required checks
gh api --method PUT "/repos/teano-uTTu-9788/AiCan_2.0/branches/main/protection" \
  -f required_status_checks[strict]=true \
  -f required_status_checks[contexts][]="Adversarial Assessment Gate / require-correlation-id" \
  -f required_status_checks[contexts][]="SOP v22 Conformance / sop-v22-conformance" \
  -f required_status_checks[contexts][]="SOPv22 Repo Guard / repo-guard"
```

#### Re-enable Dismiss Stale Reviews
```bash
gh api --method PUT "/repos/teano-uTTu-9788/AiCan_2.0/branches/main/protection" \
  -f required_pull_request_reviews[dismiss_stale_reviews]=true \
  -f required_pull_request_reviews[require_code_owner_reviews]=true
```

#### Re-enable Admin Enforcement
```bash
gh api --method PUT "/repos/teano-uTTu-9788/AiCan_2.0/branches/main/protection" \
  -f enforce_admins=true
```

#### Verify Restoration
```bash
gh api "/repos/teano-uTTu-9788/AiCan_2.0/branches/main/protection" \
  | jq '{
      required_status_checks: .required_status_checks.contexts,
      enforce_admins: .enforce_admins.enabled,
      dismiss_stale_reviews: .required_pull_request_reviews.dismiss_stale_reviews
    }'
```

### 4.3 Cleanup Test Branches
```bash
# List test branches
git branch -r | grep 'test/'

# Delete test branches
gh pr list --state all --search "test: scope detection" --json number --jq '.[].number' \
  | xargs -I{} gh pr close {} --delete-branch

# Or delete branches directly
git push origin --delete test/scope-detection-positive
git push origin --delete test/scope-detection-negative
git push origin --delete test/label-gate
```

### 4.4 Post-Reversion Validation
```bash
# Verify workflows are functioning normally
gh run list --limit 10 --json conclusion,name,workflowName

# Verify branch protection is restored
gh api "/repos/teano-uTTu-9788/AiCan_2.0/branches/main/protection" | jq .

# Verify no test artifacts remain
git status
git clean -fdx
```

---

## Summary

This document covers:
1. ✅ **Early-exit fix** with scope check pattern and example implementation
2. ✅ **publish-bus.yml exception** with three recommended options
3. ✅ **Measurement plan** including DRY_RUN setup, gh api commands, billing reconciliation
4. ✅ **Verification tests** for scope detection, label gates, and signature verification
5. ✅ **Disable/revert procedures** for monitor and branch protections

**Correlation ID:** `cg-guardrails-20251027T110921Z`

**File updated:** `.github/post-merge/README.md`

**Request review for safety:** Please review this documentation to ensure operational procedures align with repository security policies and SOP v13/v22 requirements.
