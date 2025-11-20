# Jules Bot Troubleshooting & Prevention Guide

**Status:** 🚨 CRITICAL - Jules Bot NOT creating PRs
**Issue:** 60 hypothesis issues created with AUTO_CREATE_PR config, but 0 PRs generated
**Last Jules activity:** November 5, 2025 (9+ days ago)
**Investigation date:** November 13, 2025

---

## 1. Root Cause Analysis

### Diagnostic Evidence
```bash
# What we know:
✅ 60 Jules issues created with label "jules"
✅ Issues contain valid JSON configuration with automationMode: "AUTO_CREATE_PR"
❌ gh pr list --author "app/google-labs-jules" returns empty array []
❌ No activity from Jules Bot in last 9 days
❌ GitHub Actions platform is enabled
```

### Hypothesis: AUTO_CREATE_PR Configuration is Broken
- **Claim:** JSON configuration in issue body triggers automatic PR creation
- **Evidence:** ZERO PRs created despite 60 properly formatted issues
- **Confidence:** HIGH - 0/60 success rate is statistically significant
- **Likely cause:** Either Jules Bot doesn't support this configuration method, OR it requires different setup

---

## 2. Troubleshooting Steps (In Order)

### Step 1: Verify Jules Bot Installation ✅
```bash
gh api repos/A-iCan/AiCan_2.0/installation \
  --jq '.app.name'
# Expected output: Google Labs Jules
```
**Status:** Skip if authentication fails - use GitHub UI instead
**Location:** Settings → Installed GitHub Apps

### Step 2: Check Jules Bot Logs
```bash
# Try to find Jules Bot activity in repo
gh issue list -R A-iCan/AiCan_2.0 --search "is:issue author:app/google-labs-jules" \
  --json "number,createdAt,body" | head -5

# Expected: Recent activity or empty if never activated
```
**Finding:** No activity since Nov 5 or never created any issues

### Step 3: Validate Configuration Format
```bash
# Inspect an actual issue to verify JSON is valid
gh issue view 1834 -R A-iCan/AiCan_2.0 --json "body" | \
  jq -r '.body' | grep -A 15 "Jules Configuration"

# Must output valid JSON block without escaping issues
```
**Expected format:**
```json
{
  "sourceContext": {
    "source": "sources/github/A-iCan/AiCan_2.0",
    "githubRepoContext": {
      "startingBranch": "main"
    }
  },
  "automationMode": "AUTO_CREATE_PR"
}
```

### Step 4: Check Jules Bot Webhooks
```bash
gh api repos/A-iCan/AiCan_2.0/hooks \
  --jq '.[] | select(.app_id == "google-labs-jules") | {id, events, active}'

# Expected: Webhook active with "issues" event
```

### Step 5: Test Manual PR Creation
```bash
# Create a test PR to verify the end-to-end pipeline works
git checkout -b test/h01-manual-validation
# Make a simple change
git commit -m "test: manual validation of H01 hypothesis"
git push -u origin test/h01-manual-validation
gh pr create --title "[TEST] H01: Manual Validation" \
  --body "Manual PR to verify CI/CD pipeline works"

# Verify:
# - CI/CD runs automatically
# - Tests pass
# - PR can be merged
```

### Step 6: Investigate Jules Bot Behavior
```bash
# Check if Jules Bot has any GitHub Actions workflows
gh api repos/A-iCan/AiCan_2.0/contents/.github/workflows \
  --jq '.[] | select(.name | contains("jules"))'

# Check what triggers Jules Bot
# - GitHub App events?
# - Workflow triggers?
# - Manual dispatch?
```

---

## 3. Prevention Guards (What Should Have Happened)

### Guard 1: Assumption Validation ❌ MISSING
**What it should do:**
- Test configuration on 1 issue before creating 60
- Verify PR is created within 15 minutes
- Only proceed if verification passes

**Implementation:**
```bash
#!/bin/bash
# validate_jules_config.sh

TEST_ISSUE="test-h00-validation"
EXPECTED_PR_TIMEOUT=900  # 15 minutes

echo "Creating test issue to validate Jules Bot..."
gh issue create -R A-iCan/AiCan_2.0 \
  --title "[Jules] H00: Validation Test" \
  --label "jules" \
  --body "..."

ISSUE_NUM=$(gh issue list -R A-iCan/AiCan_2.0 \
  --label "jules" --limit 1 --json "number" --jq '.[0].number')

echo "Waiting for Jules Bot PR (timeout: ${EXPECTED_PR_TIMEOUT}s)..."

START_TIME=$(date +%s)
while true; do
  PR_COUNT=$(gh pr list -R A-iCan/AiCan_2.0 \
    --author "app/google-labs-jules" --limit 1 --json "number" | jq 'length')

  if [ "$PR_COUNT" -gt 0 ]; then
    echo "✅ SUCCESS: Jules Bot created PR for test issue"
    exit 0
  fi

  CURRENT_TIME=$(date +%s)
  ELAPSED=$((CURRENT_TIME - START_TIME))

  if [ $ELAPSED -gt $EXPECTED_PR_TIMEOUT ]; then
    echo "❌ FAILED: No PR created after ${EXPECTED_PR_TIMEOUT}s"
    echo "This indicates Jules Bot AUTO_CREATE_PR is broken"
    exit 1
  fi

  sleep 30
done
```

### Guard 2: Monitoring Dashboard ❌ MISSING
**What it should track:**
- Issue creation count (input)
- PR creation count by Jules Bot (output)
- Success ratio (PRs / Issues)
- Time lag (issue creation → PR creation)

**Implementation:**
```bash
#!/bin/bash
# monitor_jules_health.sh

watch_jules_health() {
  while true; do
    ISSUE_COUNT=$(gh issue list -R A-iCan/AiCan_2.0 \
      --label "jules" --json "number" | jq 'length')

    PR_COUNT=$(gh pr list -R A-iCan/AiCan_2.0 \
      --author "app/google-labs-jules" --json "number" | jq 'length')

    SUCCESS_RATIO=$((PR_COUNT * 100 / ISSUE_COUNT))

    # Alert if success ratio < 80%
    if [ $SUCCESS_RATIO -lt 80 ]; then
      echo "🚨 ALERT: Jules Bot success ratio ${SUCCESS_RATIO}% < 80%"
      echo "Issues: $ISSUE_COUNT | PRs: $PR_COUNT"
      echo "Action: Investigate Jules Bot configuration"
      exit 1
    fi

    sleep 300  # Check every 5 minutes
  done
}
```

### Guard 3: Explicit Handoff Protocol ❌ MISSING
**What it should enforce:**
- No deployment of unverified automation
- Require explicit sign-off from verification step
- Document fallback (manual PR creation)

**Implementation:**
```bash
#!/bin/bash
# deploy_with_verification.sh

set -e

HYPOTHESES_FILE="hypotheses.txt"
BATCH_SIZE=5

if [ ! -f "$HYPOTHESES_FILE" ]; then
  echo "❌ FAILED: $HYPOTHESES_FILE not found"
  exit 1
fi

echo "=== PHASE 1: Create test batch (N=$BATCH_SIZE) ==="
for i in $(seq 1 $BATCH_SIZE); do
  HYP=$(sed "${i}q;d" $HYPOTHESES_FILE)
  gh issue create ... "$HYP"
done

echo "=== PHASE 2: Verify test batch ==="
sleep 60
TEST_PR_COUNT=$(gh pr list -R ... --author "app/google-labs-jules" | wc -l)

if [ "$TEST_PR_COUNT" -ne "$BATCH_SIZE" ]; then
  echo "❌ VERIFICATION FAILED: Expected $BATCH_SIZE PRs, got $TEST_PR_COUNT"
  echo "DO NOT PROCEED with full deployment"
  echo "Next: Investigate Jules Bot configuration"
  exit 1
fi

echo "✅ VERIFICATION PASSED: Creating remaining hypotheses..."
for i in $(seq $((BATCH_SIZE + 1)) $(wc -l < $HYPOTHESES_FILE)); do
  HYP=$(sed "${i}q;d" $HYPOTHESES_FILE)
  gh issue create ... "$HYP"
  sleep 1
done
```

### Guard 4: Fallback Plan (Manual PR Creation) ❌ MISSING
**What it should do:**
- If Jules Bot fails, create manual PRs
- Track which issues lack PRs
- Provide manual testing procedure

**Implementation:**
```bash
#!/bin/bash
# manual_pr_fallback.sh

ISSUES_WITHOUT_PRS=$(gh issue list -R A-iCan/AiCan_2.0 \
  --label "jules" --json "number" | jq -r '.[] | select(... missing PR)')

for ISSUE_NUM in $ISSUES_WITHOUT_PRS; do
  ISSUE_TITLE=$(gh issue view $ISSUE_NUM --json "title" --jq '.title')
  HYPOTHESIS_ID=$(echo "$ISSUE_TITLE" | grep -oP 'H\d+')

  echo "Creating manual PR for $HYPOTHESIS_ID..."

  # Create feature branch
  git checkout -b "feat/$HYPOTHESIS_ID-$(echo $ISSUE_TITLE | tr ' ' '-')"

  # Create minimal implementation from issue description
  # ... implementation here ...

  # Push and create PR
  git push -u origin
  gh pr create --title "$ISSUE_TITLE" \
    --body "Manual PR created for hypothesis (Jules Bot failed)"
done
```

---

## 4. Current State vs. Safe State

| Component | Current | Safe | Status |
|-----------|---------|------|--------|
| Issue creation | 60/60 ✅ | 60/60 ✅ | PASS |
| PR creation | 0/60 ❌ | 60/60 | **FAIL** |
| Verification | None | Before full deploy | MISSING |
| Monitoring | None | Continuous | MISSING |
| Fallback | None | Manual PR creation | MISSING |
| Documentation | None | Clear warnings | MISSING |

---

## 5. Immediate Actions (Next 30 minutes)

```bash
# 1. Create test issue (H00) and wait 15 minutes
gh issue create -R A-iCan/AiCan_2.0 --title "[Jules] H00: Test" \
  --label "jules" --body "Test configuration..."
sleep 900

# 2. Check if PR was created
gh pr list -R A-iCan/AiCan_2.0 --author "app/google-labs-jules" | wc -l
# If 0: Jules Bot is broken, proceed to fallback
# If >0: Continue monitoring

# 3. If broken: Create manual test PR for H01
git checkout -b test/h01-manual
# ... implement simple fix ...
git push && gh pr create ...

# 4. Report findings to team
# Document: What doesn't work, what does, next steps
```

---

## 6. Key Learnings (Prevention)

1. **Never assume automation works without verification**
   - Test with N=1 before N=60
   - Verify output in expected timeframe
   - Have fallback ready before full deployment

2. **Build guardrails into deployment process**
   - Validation gates (blocks bad deployment)
   - Monitoring dashboards (tracks health)
   - Fallback procedures (when primary fails)

3. **Document assumptions clearly**
   - What configuration is expected
   - Why it's expected to work
   - What to do if it doesn't

4. **Use explicit handoff protocols**
   - "Verification: PASS" before proceeding
   - Clear success criteria
   - Traceable decisions

5. **Operator visibility first**
   - Make failures visible immediately
   - Don't hide failed automation
   - Escalate loudly when things break

---

## References

- Jules Bot documentation: https://jules.google/docs
- Jules Bot API: https://developers.google.com/jules/api
- GitHub Actions: https://docs.github.com/en/actions
- Manual PR testing procedure: See Step 5 above

---

**Document Status:** Active
**Last Updated:** 2025-11-13
**Next Review:** After Jules Bot issue is resolved
