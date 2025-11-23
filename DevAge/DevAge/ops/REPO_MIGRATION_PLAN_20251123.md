# Repository Migration Plan: A-iCan/AiCan_2.0 → Personal Account

**Date:** 2025-11-23  
**Status:** PLANNED  
**Rationale:** GitHub Actions disabled for A-iCan org for 2+ weeks with no resolution

---

## Executive Summary

**Decision:** Migrate to personal account (`TU9788/AiCan_2.0`) to restore GitHub Actions functionality.

**Strategy:** Create NEW repo (not transfer) to avoid carrying Actions-disable flag.

**Timeline:** Execute immediately to unblock monetization.

---

## 1. Cost-Benefit Analysis

### ✅ Arguments FOR Migration

- **2+ weeks P0 blockage** with no GitHub Enterprise trial response
- **Enterprise trial is time-bounded** and not stable infra
- **Personal account (Edu plan)** likely has Actions enabled
- **Monetization needs:** Automated CI, deployments, client trust

### ⚠️ Arguments AGAINST (Caveats)

- **Risk:** Enforcement might be repo-ID-scoped (mitigated by creating NEW repo, not transferring)
- **Optics:** `A-iCan` looks more "company" than personal account
- **Integration rewiring:** Vercel, secrets, environment config

### 🎯 Verdict

**YES, migrate** - But create NEW repo (not transfer) to avoid carrying Actions-disable flag.

---

## 2. KIO Framework

### KEEP

- ✅ Full sanitized git history (already cleaned with BFG/filter-repo)
- ✅ All MergeProof engine and documentation (`DevAge/...` structure)
- ✅ TRIAL_INDEX files (still valid, reference trials not Git remote)
- ✅ Existing workflows as files (`.github/workflows/*.yml`)
- ✅ Issues/notes relevant to MergeProof and monetization

### INTEGRATE (Adjust During Move)

- ⚠️ Remotes & default branches (new remote, keep `main`)
- ⚠️ CI & deployment configuration (repoint Vercel)
- ⚠️ Docs & URLs (update README, internal docs)

### OMIT / DEFER

- ❌ Do NOT transfer existing repo object (could carry Actions-disable flag)
- ❌ Do NOT try to keep every issue/PR (export only what matters)
- ❌ Do NOT keep chasing Enterprise trial support

---

## 3. Step-by-Step Migration Plan

### Step 0: Verify Local Clone is Clean

```bash
cd /path/to/AiCan_2.0

# Ensure on main and up to date
git checkout main
git pull origin main

# Extra paranoia: check for secrets in history
git log -G 'ghp_' --oneline || echo "No ghp_ tokens found in history."
git log -G 'GITHUB_TOKEN' --oneline || echo "No GITHUB_TOKEN strings in history."
```

### Step 1: Create New Repo Under Personal Account

**In GitHub UI (browser):**

1. Go to **Your personal profile** → Repositories → **New**
2. Repository name: `AiCan_2.0` (or `MergeProofEngine`)
3. Owner: your personal account (`TU9788`)
4. Visibility: **Private** (can open later)
5. **Important:** Do **NOT** initialize with README, .gitignore, or license

### Step 2: Add New Remote and Push

```bash
cd /path/to/AiCan_2.0

# Add new remote for personal repo
git remote add personal git@github.com:TU9788/AiCan_2.0.git

# Push main and tags to new repo
git push personal main
git push personal --tags
```

### Step 3: Enable Actions on New Personal Repo

**In GitHub UI (personal repo):**

1. Go to **Settings → Actions**
2. Ensure Actions are enabled
3. Configure as needed (approvals, concurrency, etc.)
4. Test with initial workflow run

**Critical Test:** If Actions run successfully, confirms disablement was org-scoped, not account-scoped.

### Step 4: Repoint Vercel / Deployments

**In Vercel (or hosting platform):**

1. Update Git Integration → point to `TU9788/AiCan_2.0`
2. Re-set environment variables (clean up PAT-style secrets)
3. Trigger fresh deploy from new repo

### Step 5: Freeze Old Org Repo

**In `A-iCan/AiCan_2.0`:**

1. Update `README.md` with migration notice
2. Optionally restrict writes / archive
3. Do **NOT** delete (keep as historical record/backup)

---

## 4. Integration with Local CI

The migration doesn't invalidate `./scripts/mergeproof_local_ci.sh`:

- Keep it as canonical entry point
- GitHub Actions workflows can call it:

```yaml
# .github/workflows/ci.yml
name: CI

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

jobs:
  mergeproof-ci:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - name: Run MergeProof local CI gate
        run: ./scripts/mergeproof_local_ci.sh
```

**Result:** Automated CI (via Actions) **plus** reproducible local gate.

---

## 5. Immediate Action Checklist

- [ ] **Browser (GitHub):** Create new private repo under personal account (no init files)
- [ ] **Local terminal:** Add remote and push (commands below)
- [ ] **Browser (personal repo):** Enable Actions, confirm workflow runs
- [ ] **Vercel:** Switch integration to new repo
- [ ] **Old repo:** Add "moved" banner to README

---

## 6. Exact Commands to Execute

```bash
# Step 0: Verify clean state
cd /path/to/AiCan_2.0
git checkout main
git pull origin main

# Step 2: Add remote and push (after creating repo in Step 1)
git remote add personal git@github.com:TU9788/AiCan_2.0.git
git push personal main
git push personal --tags

# Verify remote was added
git remote -v
```

---

## 7. Post-Migration

After migration:

- ✅ Continue all MergeProof work from personal repo
- ✅ GitHub Actions run automatically
- ✅ Team focused on building/selling MergeProof audits
- ✅ No longer blocked by Enterprise trial support

---

## 8. Risk Mitigation

- **Actions-disable flag:** Mitigated by creating NEW repo (not transferring)
- **Lost history:** Mitigated by pushing full sanitized history
- **Integration breakage:** Mitigated by updating Vercel/configs
- **Optics:** Acceptable trade-off for functional CI

---

**This migration unblocks monetization by restoring functional CI/CD infrastructure.**

