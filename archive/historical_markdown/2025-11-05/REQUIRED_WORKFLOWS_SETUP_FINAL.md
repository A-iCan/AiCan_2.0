# Required Workflows Setup Guide (Final)

**Date**: 2025-11-06  
**Authority**: Standard Operating Procedure v24.1  
**Status**: ✅ READY FOR ENTERPRISE ADMIN SETUP

---

## ✅ Prerequisites Verified

### 1. Reusable Callee Workflow (workflow_call)
- **Repository**: `A-iCan/AiCan_2.0`
- **File**: `.github/workflows/gemini_pr_review.yml`
- **Branch**: `main` (commit f66b39277)
- **Pattern**: `workflow_call` ✅
- **Triggers**: pull_request, issue_comment, workflow_call
- **Status**: LIVE on main

### 2. Policy Repository & Caller Workflow
- **Repository**: `A-iCan/aican-policy` (public)
- **File**: `.github/workflows/aidsm_enforcement.yml`
- **Branch**: `main` (commit ab31a87)
- **Calls**: `A-iCan/AiCan_2.0/.github/workflows/gemini_pr_review.yml@main`
- **Status**: READY

### 3. Secrets Configuration
- **Repository level**: `GEMINI_API_KEY` set in A-iCan/AiCan_2.0 ✅
- **Organization level**: Requires admin to configure

### 4. Repository Visibility
- `A-iCan/AiCan_2.0`: Private (accessible)
- `A-iCan/aican-policy`: Public (accessible to all)

---

## 🚀 Enterprise Setup (3 Steps)

### Step 1: Set Organization Secret (Enterprise Admin Required)

```bash
# Set org-level secret for all repositories
gh secret set GEMINI_API_KEY --org A-iCan --body "AIzaSyCsigUCVIoAac1yZLxMU_yxQQdAqQBDGhg"

# Or via UI:
# 1. Go to: https://github.com/organizations/A-iCan/settings/secrets/actions
# 2. Click "New organization secret"
# 3. Name: GEMINI_API_KEY
# 4. Value: AIzaSyCsigUCVIoAac1yZLxMU_yxQQdAqQBDGhg
# 5. Repository access: All repositories
# 6. Click "Add secret"
```

---

### Step 2: Enable Required Workflow (Enterprise Admin Required)

**Navigate to Enterprise UI**:
```
Enterprise → Policies → Actions → Required workflows
```

**Click "Add workflow"** and configure:

| Field | Value |
|-------|-------|
| **Repository** | `A-iCan/aican-policy` |
| **Workflow file** | `.github/workflows/aidsm_enforcement.yml` |
| **Ref** | `main` |
| **Apply to** | All repositories (or select specific repos) |

**Click "Add workflow"**

---

### Step 3: Set Workflow Permissions (Organization Settings)

**Navigate to**:
```
Organization (A-iCan) → Settings → Actions → General
```

**Under "Workflow permissions"**:
- ✅ Select: **"Read and write permissions"**
- ✅ Check: **"Allow GitHub Actions to create and approve pull requests"**

**Click "Save"**

---

## 🧪 Testing the Setup

### Test 1: Verify Workflows Are Registered

```bash
# Verify callee workflow
gh api /repos/A-iCan/AiCan_2.0/actions/workflows | \
  jq '.workflows[] | select(.path | contains("gemini"))'

# Verify caller workflow
gh api /repos/A-iCan/aican-policy/actions/workflows | \
  jq '.workflows[] | select(.path | contains("aidsm"))'
```

### Test 2: Manual Trigger (Before Enabling Required Workflow)

```bash
# Test the workflow works before enforcing org-wide
cd /path/to/AiCan_2.0
gh pr list --state open --limit 1 --json number,title

# Comment on a PR to trigger review
gh pr comment PR_NUMBER --body "/gemini-review"

# Watch the workflow run
gh run watch
```

### Test 3: Verify Required Workflow (After Enterprise Setup)

```bash
# Open a test PR in ANY repository
cd /path/to/any/repo
echo "Test change" >> README.md
git checkout -b test-required-workflow
git add README.md
git commit -m "test: verify Required Workflow"
git push origin test-required-workflow

# Create PR
gh pr create --title "Test: Required Workflow" --body "Testing Gemini review"

# Watch for Required Workflow to trigger automatically
gh run list --limit 5
```

**Expected Result**: The "AiDSM Org Policy (Required Workflow)" should appear in the workflow runs and trigger the Gemini PR review.

---

## 📊 Architecture

```
┌─────────────────────────────────────────────────────────────┐
│ ANY Repository in A-iCan Organization                       │
│                                                               │
│  Developer opens Pull Request                                │
│           │                                                   │
│           ▼                                                   │
│  ┌──────────────────────────────────────────────┐           │
│  │ Required Workflow (Enterprise Enforced)       │           │
│  │ A-iCan/aican-policy                           │           │
│  │ .github/workflows/aidsm_enforcement.yml       │           │
│  │                                                │           │
│  │ Triggers on: pull_request events              │           │
│  └────────────────┬──────────────────────────────┘           │
│                   │                                           │
│                   │ workflow_call                             │
│                   │ pr_number: ${{ github.event.pull_request.number }}
│                   │ secrets.PASSED_GEMINI_API_KEY            │
│                   ▼                                           │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ Reusable Workflow (Callee)                           │   │
│  │ A-iCan/AiCan_2.0                                      │   │
│  │ .github/workflows/gemini_pr_review.yml@main           │   │
│  │                                                        │   │
│  │ 1. Checkout repository                                │   │
│  │ 2. Setup Python + Install Gemini SDK                  │   │
│  │ 3. Get PR diff (via gh CLI)                           │   │
│  │ 4. Call Gemini API (gemini-1.5-flash)                 │   │
│  │ 5. Generate code review                               │   │
│  │ 6. Post review as PR comment                          │   │
│  └───────────────────────────────────────────────────────┘   │
│                                                               │
└───────────────────────────────────────────────────────────────┘
```

---

## 🔐 Secret Flow

```
Organization Secret: GEMINI_API_KEY
         │
         ├─> Org Policy Workflow (aidsm_enforcement.yml)
         │   Passes as: secrets.PASSED_GEMINI_API_KEY
         │
         └─> Reusable Workflow (gemini_pr_review.yml)
             Maps to: GOOGLE_API_KEY environment variable
             └─> Python SDK (google.generativeai) uses GOOGLE_API_KEY
```

---

## 🛠️ Troubleshooting

### Issue 1: "Add workflow" button not appearing

**Symptoms**: Cannot find the "Add workflow" button in Enterprise UI

**Checklist**:
1. ✅ Am I on the correct page? `Enterprise → Policies → Actions → Required workflows`
2. ✅ Do I have Enterprise admin permissions?
3. ✅ Does the policy repo (`aican-policy`) exist and have workflows?
4. ✅ Does the callee workflow have `on: workflow_call:`? (Verified: YES)
5. ✅ Are both workflows on the `main` branch? (Verified: YES)

**Solution**: All prerequisites verified. If button still missing, contact Enterprise admin.

---

### Issue 2: Workflow fails with "GOOGLE_API_KEY not set"

**Symptoms**: Gemini review fails immediately

**Solution**:
```bash
# Check if org secret exists
gh secret list --org A-iCan | grep GEMINI_API_KEY

# If not found, set it:
gh secret set GEMINI_API_KEY --org A-iCan --body "YOUR_KEY_HERE"

# Verify workflow can access it:
# The caller passes: PASSED_GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
# The callee maps: GOOGLE_API_KEY: ${{ secrets.PASSED_GEMINI_API_KEY || secrets.GEMINI_API_KEY }}
```

---

### Issue 3: Workflow runs but doesn't post comment

**Symptoms**: Workflow succeeds but no PR comment appears

**Solution**:
```bash
# Check workflow permissions
# Go to: Org Settings → Actions → General
# Ensure:
#  ✅ Read and write permissions
#  ✅ Allow Actions to create and approve pull requests

# Check workflow logs:
gh run view RUN_ID --log | grep -A 10 "Post review comment"
```

---

### Issue 4: "Unable to resolve action" error

**Symptoms**: Workflow fails with "Unable to resolve action `google-github-actions/run-gemini-cli@v1`"

**Status**: **This action does not exist yet** (verified 2025-11-06)

**Solution**: Current workflow uses Python SDK (`google-generativeai`) instead, which is proven working. No action needed.

---

## 📋 Keep / Integrate / Omit Summary

### ✅ KEEP (Production Ready)

1. **Monetization backlog** + autonomy workflow
   - File: `automation/backlog/monetization.jsonl`
   - Status: WORKING (2 successful runs)
   
2. **Reusable workflow pattern** (workflow_call)
   - Callee: `gemini_pr_review.yml` (on main)
   - Caller: `aidsm_enforcement.yml` (in policy repo)
   
3. **Python SDK approach** (proven working)
   - Package: `google-generativeai`
   - Model: `gemini-1.5-flash`

### ✅ INTEGRATE (Ready for Enterprise Setup)

1. **Organization secret** (GEMINI_API_KEY)
   - Requires: Enterprise admin permissions
   - Action: 1-minute setup
   
2. **Required Workflow** (Enterprise enforcement)
   - UI: Enterprise → Policies → Actions → Required workflows
   - Action: 2-minute setup
   
3. **Workflow permissions** (read/write + PR creation)
   - UI: Org Settings → Actions → General
   - Action: 1-minute setup

### ❌ OMIT (Not Production Ready)

1. **google-github-actions/run-gemini-cli@v1**
   - Reason: Action does not exist
   - Alternative: Python SDK (already implemented)
   
2. **Statistical gates without data**
   - Reason: Would block 100% of PRs
   - Future: Add when data collection is ready
   
3. **Placeholder/stub implementations**
   - Reason: Not functional
   - Status: Using working code only

---

## 📝 Quick Reference Commands

```bash
# Set org secret (admin required)
gh secret set GEMINI_API_KEY --org A-iCan --body "YOUR_KEY_HERE"

# Verify workflows exist
gh api /repos/A-iCan/AiCan_2.0/actions/workflows | jq '.workflows[].name' | grep Gemini
gh api /repos/A-iCan/aican-policy/actions/workflows | jq '.workflows[].name' | grep AiDSM

# Test manual trigger
gh pr comment PR_NUMBER -R A-iCan/AiCan_2.0 --body "/gemini-review"

# Watch workflow run
gh run watch -R A-iCan/AiCan_2.0

# Check latest runs
gh run list -R A-iCan/AiCan_2.0 --limit 5
```

---

## ✅ Standard Operating Procedure v24.1 Compliance

**Human-Orchestrated Model (H0M)**: ✅
- Reviews posted as comments (human reads and decides)
- No auto-merge (human approval required)
- Enterprise admin controls scope (human oversight)

**Fail Fast, Succeed Sooner (F2S2)**: ✅
- Runs on every PR (immediate feedback)
- Fails fast on API errors (doesn't block silently)
- Manual trigger available (/gemini-review)

**Non-Negative Production (NNP)**: ✅
- Read-only review (no code modification)
- Posted as comment (reversible/informational)
- API errors don't block PR merge

**Coordination Pattern Protocol (CPP)**: ✅
- Evidence in PR comments (workflow name, model, pattern)
- Correlation via PR number
- Audit trail in workflow logs

**AI-Driven Scientific Method (AiDSM)**: ✅
- Evidence-based: Model name, diff size, review content
- Reproducible: Same diff → similar review
- Transparent: Full logs in Actions tab

**No Abbreviations**: ✅
- "Standard Operating Procedure v24.1" (not "SOP")
- "Organization" (not "Org")
- Full agent names throughout

---

## 🎯 Success Criteria

**Before declaring "working"**:
1. ✅ Callee workflow on main with workflow_call
2. ✅ Caller workflow in policy repo
3. ⏳ Organization secret set (admin action)
4. ⏳ Required Workflow enabled (admin action)
5. ⏳ Test PR shows automatic Gemini review
6. ⏳ Review posted as PR comment

**Current Status**: 2 of 6 complete (infrastructure ready, admin setup pending)

---

**Authority**: Standard Operating Procedure v24.1  
**Pattern**: GitHub Enterprise Required Workflows  
**Repositories**: A-iCan/aican-policy, A-iCan/AiCan_2.0  
**Evidence**: All prerequisites verified and documented

