# 🔧 GitHub App Org Installation Guide - Surgical Fix

**Date:** 2025-11-05  
**Incident:** GitHub App not installed at A-iCan org  
**Impact:** Connectors show personal repos only (teano-uTTu-9788/*)  
**Root Cause:** Authorization scope issue (org-level install missing)  
**Compliance:** SOP v24.1

---

## 🚨 ROOT CAUSE (Adversarial Diagnosis)

**Issue:** GitHub App/connector bound to **personal** scope, not **org** scope

**Evidence:**
- Repo picker shows only `teano-uTTu-9788/*` repos
- No `A-iCan` section visible
- Pattern: Happens ONLY when app not installed at org

**Why Chrome restart won't help:**
- This is a **server-side authorization scope** issue
- The GitHub App doesn't have permission to read A-iCan org repos
- No amount of cache clearing fixes server-side permissions

**Why redirects mask the problem:**
- GitHub redirects `teano-uTTu-9788/AiCan_2.0` → `A-iCan/AiCan_2.0`
- This works in browser/CLI
- BUT: API callers building URLs still hit personal scope
- Hard-coded URLs "work" via redirect but use wrong auth context

---

## ✅ SURGICAL FIX (5 Steps)

### Step A: Install GitHub App on A-iCan Org

**As A-iCan org admin:**

1. Go to **GitHub → Organizations → A-iCan → Settings**
2. Left sidebar → **Installed GitHub Apps**
3. Find the app (likely "ChatGPT" or "OpenAI GitHub Integration")
4. Click **Install** or **Configure**
5. Select **A-iCan** as installation target
6. **Repository access:**
   - Option 1: **All repositories** (simplest)
   - Option 2: Select specific repos: `AiCan_2.0`, etc.
7. **Save**

**If org enforces SSO:**
- You'll see "Authorize SSO" button next to the app
- **Click it** and authorize (CRITICAL - most people miss this)
- Without SSO auth, app has no access even if "installed"

---

### Step B: Remove Personal Scope (Prevent Fallback)

**On your personal GitHub account:**

1. Go to **Settings → Applications → Installed GitHub Apps**
2. Find the same app
3. **Configure** → set to **No repositories**
4. OR **Uninstall** completely from personal account

**Purpose:** Force connector to use org install (no fallback)

---

### Step C: Reconnect Connector to Org

**In ChatGPT (or relevant connector):**

1. **Use Connectors → GitHub → gear icon → Disconnect**
2. Click **Connect GitHub** again
3. GitHub OAuth screen appears
4. **CRITICAL:** Choose the **A-iCan** installation (dropdown)
   - NOT your personal account
   - Look for "A-iCan" in the installation selector
5. Authorize
6. Back in connector: **Configure Repositories**
7. **Deselect** all `teano-uTTu-9788/*` repos
8. **Select** `A-iCan/AiCan_2.0` and other org repos
9. **Save**

**Verification:**
- Repo picker should now show `A-iCan/*` section
- Personal repos should be deselected or hidden

---

### Step D: Move Secrets to Org Scope

**GitHub org settings:**

1. Go to **A-iCan → Settings → Secrets and variables → Actions**
2. Click **New organization secret**
3. Create secrets (same names as before):
   - `JULES_API_KEY`
   - `ANTHROPIC_API_KEY`
   - `GITHUB_TOKEN` (if custom)
   - Any others your workflows need
4. **Repository access:** Select repos that need each secret

**Why org-level:**
- Workflows run in org context
- No dependency on personal account
- Easier to manage centrally

---

### Step E: Verify Org Wiring (No Redirects)

**Direct org API access:**

```bash
# Should work WITHOUT relying on redirects
gh repo view A-iCan/AiCan_2.0

# Direct API call (not via redirect)
gh api repos/A-iCan/AiCan_2.0 --jq '.full_name'
# Expected: "A-iCan/AiCan_2.0"

# Test repository_dispatch (org scope)
gh api repos/A-iCan/AiCan_2.0/dispatches -X POST \
  --input - <<'JSON'
{
  "event_type": "org-connectivity-test",
  "client_payload": {"test": "org-verification"}
}
JSON

# Verify webhook delivery
# GitHub: A-iCan/AiCan_2.0 → Settings → Webhooks → Recent Deliveries
# Should show 2xx response (not 404/403)
```

**Verification Points:**
- ✅ No 404 errors (org repo exists)
- ✅ No 403 errors (permissions granted)
- ✅ Webhook shows 2xx (event delivered)
- ✅ Logs show A-iCan as owner (not personal)

---

## 🔧 CODE FIXES (Already Done)

**Status:** ✅ Code is already 100% org-ready

**Verified:**
1. ✅ Git remote: A-iCan/AiCan_2.0
2. ✅ Workflows: Parameterized with `${{ github.repository }}`
3. ✅ Jules config: `sources/github/A-iCan/AiCan_2.0`
4. ✅ Python: No hard-coded owners
5. ✅ Scripts: Org-scoped defaults

**No code changes needed** - waiting for org-level authorization

---

## 🎯 EXPECTED BEHAVIOR AFTER FIX

### Before (Current)
- Connector shows: `teano-uTTu-9788/*` only
- Workflows may work (via redirects) but wrong auth scope
- Agents run but may lack org permissions

### After (Post-Fix)
- Connector shows: `A-iCan/*` section with org repos
- Workflows run with org secrets and permissions
- Agents fully autonomous in org context
- No reliance on redirects or personal account

---

## 📋 CHECKLIST (User Actions)

**Required (Cannot Do from Code):**

- [ ] Install GitHub App on A-iCan org
- [ ] Authorize SSO for app (if org enforces)
- [ ] Grant repository access (All or specific)
- [ ] Remove/disable personal app install
- [ ] Reconnect connector → choose A-iCan installation
- [ ] Configure repos → select A-iCan/* only
- [ ] Create org-level secrets
- [ ] Test org API connectivity

**Already Done (Code-Side):**

- [x] Git remote points to A-iCan org
- [x] Workflows parameterized
- [x] Jules config org-scoped
- [x] Python scripts org-ready
- [x] No hard-coded personal refs

---

## 🚀 AUTONOMOUS OPERATION POST-FIX

**Once org app installed:**

```bash
# Agents run without prompts
python scripts/run_aidsm_experiment.py --execute

# Workflows trigger automatically
# - Schedule: Every 30 minutes
# - Events: repository_dispatch, labels, comments

# All in A-iCan org context with org secrets
```

---

## ⚠️ COMMON PITFALLS

**Pitfall 1: "I installed the app but still see personal repos"**
- Cause: Didn't authorize SSO (org enforces it)
- Fix: Org settings → App → "Authorize SSO" button

**Pitfall 2: "Workflows fail with 403"**
- Cause: Secrets still at personal/repo level
- Fix: Move to org-level secrets

**Pitfall 3: "Connector reconnected but same repos"**
- Cause: Didn't choose org installation during reconnect
- Fix: Disconnect fully, reconnect, SELECT ORG from dropdown

**Pitfall 4: "It works sometimes"**
- Cause: GitHub redirects masking the scope issue
- Fix: Proper org installation (don't rely on redirects)

---

## 📊 POST-FIX VERIFICATION

**Success Criteria:**

1. ✅ Connector repo picker shows `A-iCan/*` section
2. ✅ `gh api repos/A-iCan/AiCan_2.0` works without redirect
3. ✅ Webhook deliveries show 2xx (org scope)
4. ✅ Workflows access org secrets
5. ✅ Agents run with org permissions

**Test Commands:**
```bash
# Org repo accessible
gh repo view A-iCan/AiCan_2.0

# Org secrets visible to workflows
gh secret list -R A-iCan/AiCan_2.0

# Dispatch works (org scope)
gh api repos/A-iCan/AiCan_2.0/dispatches -f event_type='test'

# Workflow runs show org owner
gh run list -R A-iCan/AiCan_2.0 --limit 1
```

---

## 🎯 TIMELINE

**Immediate (5 minutes):**
- Install app at org
- Authorize SSO
- Reconnect connector

**Short-term (15 minutes):**
- Move secrets to org
- Test connectivity
- Verify workflows

**Verification (30 minutes):**
- Trigger autonomous workflow
- Verify agents run in org context
- Confirm no personal account dependencies

---

**Status:** ✅ DIAGNOSIS ACCEPTED  
**Code:** ✅ Already org-ready (100%)  
**Blocking:** GitHub App org installation (user action)  
**Post-Fix:** Fully autonomous operation in A-iCan org

**Awaiting user to install GitHub App at A-iCan org level.** 🎯

