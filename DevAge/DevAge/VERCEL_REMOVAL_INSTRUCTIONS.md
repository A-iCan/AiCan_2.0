# VERCEL REMOVAL INSTRUCTIONS - MANUAL ACTION REQUIRED

## Problem
All Jules Bot PRs are blocked by Vercel check failure:
```
Vercel – binh-xap-sam: failure
Git author teanowin must have access to the project on Vercel
```

## Root Cause
Vercel is configured as a **required check** in GitHub branch protection rules, but:
1. Vercel is NOT in workflow files (deploy.yml uses Google Cloud only)
2. Vercel check is failing due to permissions
3. This blocks ALL PRs from merging

## Solution: Remove Vercel from Branch Protection

### Step 1: Go to GitHub Repository Settings
1. Navigate to: https://github.com/A-iCan/AiCan_2.0/settings/branches
2. Find branch protection rule for: `fix/v5.2-swarm-fixed` (or `main`)

### Step 2: Edit Branch Protection Rule
1. Click "Edit" on the branch protection rule
2. Scroll to "Require status checks to pass before merging"
3. **UNCHECK** "Vercel – binh-xap-sam"
4. **ENSURE** "Google Cloud Build" (or equivalent GCP check) is checked
5. Save changes

### Step 3: Verify
1. Check PR #1011 (or any Jules Bot PR)
2. Vercel check should no longer be required
3. PRs should be able to merge

## Impact
- **Before**: All PRs blocked by Vercel check
- **After**: Vercel check removed, PRs can merge
- **Factory**: Unblocks 190 remaining Jules Bot tasks

## Status
⚠️ **MANUAL ACTION REQUIRED** - Cannot be automated via code

## Code Status
✅ Code fixes already present:
- Piscina worker: `export default analyzeWorker` ✅
- TelemetryService: `telemetryService.post` (instance) ✅
- Workflows: No Vercel references ✅

Only branch protection rule needs manual update.
