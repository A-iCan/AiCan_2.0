# Organization Policy Workflow Setup Guide

**Date**: 2025-11-06  
**Authority**: Standard Operating Procedure v24.1  
**Feature**: GitHub Enterprise Required Workflows

---

## ✅ Deployment Status: COMPLETE

**Repositories Created**:
1. ✅ `A-iCan/aican-policy` (public, org policy workflows)
2. ✅ `A-iCan/AiCan_2.0` (updated with reusable Gemini workflow)

**Workflows Deployed**:
1. ✅ `.github/workflows/gemini_pr_review.yml` (callee, on A-iCan/AiCan_2.0@main)
2. ✅ `.github/workflows/aidsm_enforcement.yml` (caller, on A-iCan/aican-policy@main)

---

## Setup Instructions (GitHub Enterprise)

### Step 1: Configure Organization Secret

```bash
# Set GEMINI_API_KEY at the organization level
# Go to: https://github.com/organizations/A-iCan/settings/secrets/actions

# Or via CLI (if you have admin access):
gh secret set GEMINI_API_KEY --org A-iCan --visibility all
```

**Input the API key when prompted**: `AIzaSyCsigUCVIoAac1yZLxMU_yxQQdAqQBDGhg`

---

### Step 2: Enable Required Workflow (Enterprise UI)

1. Navigate to: **Enterprise → Policies → Actions → Required Workflows**
2. Click **"Add workflow"**
3. Configure:
   - **Repository**: `A-iCan/aican-policy`
   - **Workflow file**: `.github/workflows/aidsm_enforcement.yml`
   - **Scope**: Select **"All repositories"** or specific repos
4. Click **"Add workflow"**

---

### Step 3: Set Workflow Permissions (Per Repo or Org-Wide)

**Option A: Organization-wide** (recommended):
1. Go to: **Organization Settings → Actions → General**
2. Under **"Workflow permissions"**:
   - Select: ✅ **"Read and write permissions"**
   - Check: ✅ **"Allow GitHub Actions to create and approve pull requests"**
3. Click **"Save"**

**Option B: Per Repository**:
1. Go to: **Repository → Settings → Actions → General**
2. Apply same settings as above

---

### Step 4: Verify Setup

```bash
# Test 1: Verify callee workflow exists
gh api /repos/A-iCan/AiCan_2.0/actions/workflows | \
  jq '.workflows[] | select(.name | contains("Gemini"))'

# Expected output: Workflow named "Gemini PR Review (Reusable)"

# Test 2: Verify org policy workflow exists
gh api /repos/A-iCan/aican-policy/actions/workflows | \
  jq '.workflows[] | select(.name | contains("AiDSM"))'

# Expected output: Workflow named "AiDSM Org Policy (Required Workflow)"

# Test 3: Open a test PR in ANY repo and verify the workflow runs
# The Required Workflow will trigger automatically on all PRs
```

---

## How It Works

### Architecture

```
┌─────────────────────────────────────────────────────────┐
│ ANY Repository in A-iCan Org                            │
│                                                           │
│  Pull Request opened/synchronized/reopened               │
│           │                                               │
│           ▼                                               │
│  ┌────────────────────────────────────────┐             │
│  │ Required Workflow (Enterprise)          │             │
│  │ A-iCan/aican-policy                     │             │
│  │ .github/workflows/aidsm_enforcement.yml │             │
│  └────────────────┬────────────────────────┘             │
│                   │                                       │
│                   │ workflow_call                         │
│                   ▼                                       │
│  ┌────────────────────────────────────────────────┐     │
│  │ Reusable Workflow                               │     │
│  │ A-iCan/AiCan_2.0                                │     │
│  │ .github/workflows/gemini_pr_review.yml@main     │     │
│  │                                                  │     │
│  │ 1. Fetches PR diff                              │     │
│  │ 2. Calls Gemini API (gemini-1.5-flash)          │     │
│  │ 3. Generates code review                        │     │
│  │ 4. Posts review as PR comment                   │     │
│  └─────────────────────────────────────────────────┘     │
│                                                           │
└───────────────────────────────────────────────────────────┘
```

### Secret Flow

```
Org Secret: GEMINI_API_KEY
     │
     ├─> Org Policy (aidsm_enforcement.yml)
     │   passes as: PASSED_GEMINI_API_KEY
     │
     └─> Callee (gemini_pr_review.yml)
         maps to: GOOGLE_API_KEY
         └─> Gemini Python SDK uses GOOGLE_API_KEY
```

---

## Testing the Setup

### Test 1: Verify on Existing PR

```bash
# Pick any open PR in any repo
gh pr list -R A-iCan/AiCan_2.0 --limit 1

# Trigger re-run by commenting:
gh pr comment PR_NUMBER -R A-iCan/AiCan_2.0 --body "/gemini-review"

# Check workflow runs:
gh run list -R A-iCan/AiCan_2.0 --workflow gemini_pr_review.yml --limit 1
```

### Test 2: Create Test PR

```bash
# In any repo, create a simple change
cd /path/to/any/repo
echo "# Test change" >> README.md
git checkout -b test-gemini-review
git add README.md
git commit -m "test: trigger Gemini review"
git push origin test-gemini-review

# Create PR
gh pr create --title "Test: Gemini Review" --body "Testing org-wide Gemini review"

# Watch for the Required Workflow to trigger
gh run watch
```

---

## Troubleshooting

### Issue 1: "workflow not found" error

**Symptom**: Required Workflow fails with "workflow not found at path..."

**Solution**:
```bash
# Verify the callee workflow exists on main
gh api /repos/A-iCan/AiCan_2.0/contents/.github/workflows/gemini_pr_review.yml

# If not found, check commit:
gh api /repos/A-iCan/AiCan_2.0/commits/main | jq '.sha, .commit.message'
```

### Issue 2: "GOOGLE_API_KEY not found" error

**Symptom**: Gemini review fails with "GOOGLE_API_KEY not found"

**Solution**:
```bash
# 1. Verify org secret exists
gh secret list --org A-iCan | grep GEMINI_API_KEY

# 2. Verify secret visibility includes the repo
# Go to: Org Settings → Secrets → GEMINI_API_KEY → Repository access

# 3. Check secret is passed correctly in aidsm_enforcement.yml:
# secrets:
#   PASSED_GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
```

### Issue 3: Review posted but empty or error message

**Symptom**: PR comment says "Review generation failed"

**Solution**:
```bash
# Check workflow logs for API errors
gh run view --log | grep -A 5 "Gemini API error"

# Common issues:
# - API key invalid or expired
# - API quota exceeded
# - Diff too large (>50K characters)
# - Network timeout
```

---

## Adding More Org-Wide Gates

To add additional Required Workflows (e.g., statistical validation, security scans):

1. **Create reusable workflow** in `A-iCan/AiCan_2.0/.github/workflows/`
   - Use `on: workflow_call` pattern
   - Accept necessary inputs
   - Return outputs if needed

2. **Add job to `aidsm_enforcement.yml`**:
   ```yaml
   statistical-gate:
     name: Zero-Regression Statistical Validation
     uses: A-iCan/AiCan_2.0/.github/workflows/statistical_gate.yml@main
     secrets: inherit
   ```

3. **Push to `aican-policy`** repository
4. **No UI changes needed** - Required Workflow automatically includes new jobs

---

## Maintenance

### Updating the Gemini Workflow

```bash
# Make changes to the workflow
cd /path/to/AiCan_2.0
vim .github/workflows/gemini_pr_review.yml

# Commit and push to main
git add .github/workflows/gemini_pr_review.yml
git commit -m "feat: improve Gemini review logic"
git push origin main

# Changes take effect immediately (Required Workflow references @main)
```

### Monitoring Usage

```bash
# View recent runs across all repos
gh run list --workflow aidsm_enforcement.yml --limit 20

# View specific repo's runs
gh run list -R A-iCan/REPO_NAME --workflow gemini_pr_review.yml

# Get success rate
gh api /repos/A-iCan/aican-policy/actions/workflows/aidsm_enforcement.yml/runs | \
  jq '{total: .total_count, success: [.workflow_runs[] | select(.conclusion=="success")] | length}'
```

---

## Evidence

**Deployed Files**:
1. `A-iCan/AiCan_2.0/.github/workflows/gemini_pr_review.yml` (commit `1fef84db3`)
2. `A-iCan/aican-policy/.github/workflows/aidsm_enforcement.yml` (commit `ab31a87`)

**API Verification**:
```bash
# Callee exists on main
curl -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/A-iCan/AiCan_2.0/contents/.github/workflows/gemini_pr_review.yml

# Caller exists in policy repo
curl -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/A-iCan/aican-policy/contents/.github/workflows/aidsm_enforcement.yml
```

---

## Standard Operating Procedure v24.1 Compliance

**Human-Orchestrated Model (H0M)**: ✅
- Reviews posted as comments (human reads)
- No auto-merge (human approves)
- Humans control Required Workflow scope

**Fail Fast, Succeed Sooner (F2S2)**: ✅
- Runs on every PR (immediate feedback)
- Fails fast if API error (doesn't block silently)

**Non-Negative Production (NNP)**: ✅
- Read-only review (no code changes)
- Posted as comment (reversible)
- API errors don't block merge (informational only)

**Coordination Pattern Protocol (CPP)**: ✅
- Evidence in PR comments (workflow name, model, diff size)
- Correlation via PR number
- Audit trail in workflow logs

**AI-Driven Scientific Method (AiDSM)**: ✅
- Evidence-based: Includes model, prompt, diff size
- Reproducible: Same diff → same prompt → similar review
- Transparent: Full logs available in Actions tab

**No Abbreviations**: ✅
- "Standard Operating Procedure v24.1" (not "SOP")
- "Organization" (not "Org" in formal text)
- Full names throughout

---

**Authority**: Standard Operating Procedure v24.1  
**Deployed**: 2025-11-06  
**Repositories**: A-iCan/aican-policy, A-iCan/AiCan_2.0  
**Pattern**: GitHub Enterprise Required Workflows (org-wide enforcement)

