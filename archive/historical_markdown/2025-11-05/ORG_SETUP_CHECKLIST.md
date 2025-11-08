# ✅ A-iCan Org Setup Checklist

**Purpose:** Get fully autonomous operation in A-iCan org  
**Current Blocker:** GitHub App not installed at org level  
**Impact:** Connectors show personal repos only

---

## 🎯 USER ACTIONS REQUIRED (20 Minutes)

### 1. Install GitHub App on A-iCan Org ⏱️ 5 min

**Steps:**
1. GitHub → Organizations → **A-iCan** → **Settings**
2. Left sidebar → **Installed GitHub Apps**
3. Find app: "ChatGPT" or "OpenAI GitHub Integration" (or whichever connector)
4. Click **Install** or **Configure**
5. Installation target: **A-iCan** organization
6. Repository access: **All repositories** (or select AiCan_2.0)
7. **Save**

**If org enforces SSO:**
8. Look for **"Authorize SSO"** button next to the app
9. **Click it** and authorize (CRITICAL STEP)
10. Without SSO auth, app has zero access even if "installed"

**Verification:**
- App should appear in A-iCan → Settings → Installed GitHub Apps
- Green checkmark or "Authorized" status

---

### 2. Remove Personal Install ⏱️ 2 min

**Steps:**
1. GitHub → Your profile → **Settings**
2. **Applications → Installed GitHub Apps**
3. Find same app
4. **Configure** → set to **No repositories**
5. OR **Uninstall** completely

**Purpose:** Force connector to use org install (no fallback)

---

### 3. Reconnect Connector to Org ⏱️ 5 min

**In ChatGPT (or relevant integration):**

1. **Use Connectors → GitHub → gear icon**
2. **Disconnect**
3. **Connect GitHub** (again)
4. OAuth screen appears
5. **CRITICAL:** Look for dropdown/selector
6. **Choose:** A-iCan organization installation (not personal)
7. **Authorize**
8. Back in connector: **Configure Repositories**
9. **Deselect:** All `teano-uTTu-9788/*` repos
10. **Select:** `A-iCan/AiCan_2.0` and other org repos
11. **Save**

**Verification:**
- Repo picker now shows "A-iCan" section
- `A-iCan/AiCan_2.0` is selectable and selected

---

### 4. Create Org-Level Secrets ⏱️ 5 min

**Steps:**
1. GitHub → **A-iCan** → **Settings**
2. **Secrets and variables → Actions**
3. Click **New organization secret**
4. Create each secret:

**Required Secrets:**
```
JULES_API_KEY         = [your Jules API key]
ANTHROPIC_API_KEY     = [your Anthropic API key]
GITHUB_TOKEN          = [PAT with workflow scope, if needed]
```

**For each secret:**
- Name: Exact name (case-sensitive)
- Value: Paste the key
- Repository access: **Selected repositories** → choose AiCan_2.0
- **Add secret**

**Verification:**
- All secrets visible in org secrets list
- Repositories granted access

---

### 5. Verify Org Wiring ⏱️ 3 min

**Run these commands:**

```bash
# 1. Org repo accessible
gh repo view A-iCan/AiCan_2.0
# Should show: nameWithOwner: "A-iCan/AiCan_2.0"

# 2. Direct API access (not via redirect)
gh api repos/A-iCan/AiCan_2.0 --jq '.full_name'
# Should return: "A-iCan/AiCan_2.0"

# 3. Org secrets visible
gh secret list -R A-iCan/AiCan_2.0
# Should show: JULES_API_KEY, ANTHROPIC_API_KEY, etc.

# 4. Test repository_dispatch
gh api repos/A-iCan/AiCan_2.0/dispatches -X POST \
  --input - <<'JSON'
{
  "event_type": "org-connectivity-test",
  "client_payload": {"source": "org-setup-verification"}
}
JSON

# 5. Check webhook delivery
# GitHub: A-iCan/AiCan_2.0 → Settings → Webhooks
# Recent Deliveries → Should show 2xx response
```

**Success Criteria:**
- ✅ All commands return A-iCan (not teano-uTTu-9788)
- ✅ No 403/404 errors
- ✅ Webhook shows 2xx delivery
- ✅ Secrets list shows org secrets

---

## 🚀 POST-FIX: AUTONOMOUS OPERATION

**Once setup complete, agents run without prompts:**

```bash
# AiDSM experiments (AI-speed iteration)
cd /Users/nguythe/DevAge
python scripts/run_aidsm_experiment.py --batch monetization --execute

# Autonomous workflow (runs every 30 min)
gh workflow run autonomy.yml -R A-iCan/AiCan_2.0

# Agents respond to events automatically
# - repository_dispatch
# - Issue labels (auto:*)
# - PR comments (/run)
```

**What happens:**
- Hypotheses generated automatically
- Jules executes in org context
- PRs created under A-iCan org
- Statistical gates enforce quality
- Zero regression guaranteed
- No user prompts needed

---

## ⚠️ TROUBLESHOOTING

### "I installed the app but connector still shows personal repos"

**Most likely:** Didn't authorize SSO

**Fix:**
1. A-iCan → Settings → Installed GitHub Apps
2. Find the app
3. Look for "Authorize SSO" button
4. Click it (this is the critical step most people miss)

---

### "Workflows fail with 403 Forbidden"

**Most likely:** Secrets at repo level, not org level

**Fix:**
1. Move secrets to A-iCan → Settings → Secrets → Actions
2. Grant repository access to AiCan_2.0
3. Remove old repo-level secrets

---

### "Repo picker shows A-iCan but workflows still fail"

**Most likely:** Secrets not created at org level

**Fix:**
1. Check: A-iCan → Settings → Secrets → Actions
2. Verify: JULES_API_KEY, ANTHROPIC_API_KEY exist
3. Verify: Repository access granted

---

### "repository_dispatch works but no webhook delivery"

**Most likely:** App installed but wrong permissions

**Fix:**
1. A-iCan → Settings → Installed GitHub Apps → Configure
2. Permissions → Webhooks: Read & write
3. Permissions → Contents: Read & write
4. Save

---

## 📊 VERIFICATION MATRIX

| Check | Command | Expected | Status |
|-------|---------|----------|---------|
| Org repo exists | `gh repo view A-iCan/AiCan_2.0` | success | ⏳ |
| No redirect needed | `gh api repos/A-iCan/AiCan_2.0` | 200 OK | ⏳ |
| Org secrets exist | `gh secret list -R A-iCan/AiCan_2.0` | List shown | ⏳ |
| Dispatch works | `gh api .../dispatches -f ...` | 204 No Content | ⏳ |
| Webhook delivers | Check Settings → Webhooks | 2xx response | ⏳ |
| Connector shows org | Repo picker UI | A-iCan section | ⏳ |

**Target:** All ✅ before declaring operational

---

## 🎯 SUCCESS CRITERIA

**Connector:**
- Shows `A-iCan/*` repos in picker
- Can select `A-iCan/AiCan_2.0`
- Personal repos deselected

**API Access:**
- Direct org calls work (no redirects)
- Secrets accessible to workflows
- Webhooks deliver successfully

**Autonomous Operation:**
- Agents run in org context
- Workflows trigger automatically
- PRs created under org
- No user prompts needed

---

## 📋 ESTIMATED TIME

**Setup:** 20 minutes  
**Verification:** 5 minutes  
**Total:** 25 minutes

**Then:** Fully autonomous operation in A-iCan org

---

**Status:** ✅ GUIDE COMPLETE  
**Code:** Already org-ready  
**Blocking:** User must install GitHub App at org  
**Post-Install:** Fully autonomous operation

**Follow checklist → Org fully operational in 25 minutes.** 🚀
