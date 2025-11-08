# GitHub Enterprise Setup - Ready to Execute

**Created:** 2025-11-05  
**Status:** 🟡 WAITING FOR 2 USER ACTIONS (7 minutes)  
**Goal:** Enable 80% AI Grind with subscriptions at enterprise scale

---

## ⚡ Quick Start (Do These 2 Things)

### 1. Authorize GitHub CLI (2 minutes) ⚠️ DO THIS FIRST

**Why:** Need `admin:org` permission to configure AiCan organization

**Steps:**
1. Open browser: https://github.com/login/device
2. Enter code: **4286-481E**
3. Click "Authorize GitHub CLI"
4. Grant permission: **admin:org** ✅
5. Return to terminal

---

### 2. Start Enterprise Cloud Trial (5 minutes)

**Why:** Unlock organization-level Actions features

**Steps:**
1. Open browser: https://github.com/enterprise/trial
2. Click "Start your free trial"
3. Choose: **Enterprise Cloud** (standard identity)
4. Attach organization: **AiCan** ✅
5. Complete trial setup

**Trial Details:**
- Duration: 30 days (free)
- Features: Organization policies, audit logs, advanced Actions
- Cost: $0 during trial
- Can convert to paid anytime (or cancel)

---

## 🤖 After You Complete Both Steps

**Come back to this terminal and run:**

```bash
cd /Users/nguythe/DevAge
bash scripts/enterprise_complete_setup.sh
```

**This script will automatically:**
- ✅ Set organization secrets (GEMINI_API_KEY, ANTHROPIC_API_KEY)
- ✅ Set organization variables (SUBSCRIPTION_MODE, ROUTER_POLICY)
- ✅ Configure Actions policies (enable all repos)
- ✅ Verify all settings
- ✅ Test autonomous pipeline
- ✅ Post STATUS to Team Bus

**Time:** ~2 minutes (fully automated)

---

## 📋 What Gets Configured

### Organization Secrets (AiCan)

| Secret | Value | Purpose |
|--------|-------|---------|
| `GEMINI_API_KEY` | AIzaSyC... | Subscription-first code generation |
| `ANTHROPIC_API_KEY` | sk-ant-... | Claude SDK agents (fallback) |

### Organization Variables (AiCan)

| Variable | Value | Purpose |
|----------|-------|---------|
| `SUBSCRIPTION_MODE` | subscription-first | Router preference |
| `ROUTER_POLICY` | prefer_gemini_then_claude_then_metered | Routing order |

### GitHub Actions Policies (AiCan)

| Setting | Value | Impact |
|---------|-------|--------|
| Enabled repositories | All | Every repo can use Actions |
| Allowed actions | All | Permissive (will tighten later) |
| Artifacts retention | 90 days | Standard |

---

## 🎯 What This Enables

**Before (Current State):**
- Repository-scoped secrets (manual per repo)
- Limited automation
- No enterprise governance
- Low throughput

**After (Enterprise Active):**
- ✅ Organization-wide secrets (one-time setup)
- ✅ Enterprise-level policies
- ✅ Audit log streaming
- ✅ High-throughput automation
- ✅ 80% AI Grind with subscriptions

---

## 🚀 Immediate Benefits

### 1. Subscription Maximization
- Batch dispatch 5-10 tasks to Gemini API simultaneously
- Zero marginal cost (subscription-covered)
- Full GitHub Actions concurrency

### 2. Autonomous Pipeline
- Tasks run in ephemeral sandbox
- Auto-create Pull Requests
- Human reviews only (10% expertise gate)
- Report status to Team Bus

### 3. Enterprise Governance
- Centralized policy control
- Audit log streaming (compliance)
- Organization-wide secret management
- Advanced security features

---

## 📊 Expected Results (First 24 Hours)

**Immediate (Today):**
- 5-10 Pull Requests created (shippable assets)
- Desktop app scaffold
- Mobile app scaffold
- Landing page with pricing
- Documentation and guides

**First Week:**
- 50-100 autonomous tasks executed
- Subscription utilization: 80%+
- Pull Requests merged: 20-30
- Human effort: 10% (review only)

**First Month (Trial):**
- 500+ autonomous tasks
- Full subscription capacity utilized
- Enterprise audit logs streaming
- Zero regression (statistical gates enforced)

---

## ⚠️ Common Issues

### Issue 1: Auth Code Expired

**Symptom:** Code doesn't work  
**Solution:** Run `gh auth refresh -s admin:org` to get new code

### Issue 2: Can't Find AiCan in Trial Setup

**Symptom:** Organization not shown  
**Solution:** Create new org or use existing, then link after trial starts

### Issue 3: Actions Still HTTP 404

**Symptom:** Org features still unavailable  
**Solution:** Wait 5-10 minutes after trial activation, then retry

---

## 🔧 Troubleshooting

**Check organization status:**
```bash
gh api orgs/AiCan --jq '{login, plan: .plan.name}'
```

**Check if secrets work:**
```bash
gh secret list -o AiCan
```

**Check Actions policy:**
```bash
gh api orgs/AiCan/actions/permissions
```

---

## 📞 Support

**If stuck:**
1. Check Team Bus (Issue #216) for latest status
2. Run troubleshooting commands above
3. Ask Cursor User 1 for help

**Evidence required:**
- Error messages (copy exact text)
- HTTP status codes
- Screenshot of issue (if web UI)

---

## ✅ Verification Checklist

After running `enterprise_complete_setup.sh`:

- [ ] Organization secrets show: GEMINI_API_KEY, ANTHROPIC_API_KEY
- [ ] Organization variables show: SUBSCRIPTION_MODE, ROUTER_POLICY
- [ ] Actions policies show: enabled_repositories=all
- [ ] Test dispatch succeeds (no HTTP 404)
- [ ] Pull Request created automatically
- [ ] Status posted to Team Bus

---

## 🎯 Success Criteria

**You'll know it worked when:**
1. `gh secret list -o AiCan` shows 2 secrets ✅
2. `gh variable list -o AiCan` shows 2 variables ✅
3. Batch dispatch creates Pull Requests ✅
4. Gemini API usage increases ✅
5. Team Bus shows autonomous task completions ✅

---

## 🚀 Ready Status

**Waiting for:** 
- ⚠️ GitHub CLI auth (code: 4286-481E)
- ⚠️ Enterprise Cloud trial start

**Then run:**
```bash
bash scripts/enterprise_complete_setup.sh
```

**Total time:** 9 minutes (7 min user + 2 min automated)

**Result:** Autonomous pipeline at full enterprise throttle 🚀

---

**Session:** 18+ hours | 69 Coordination Pattern Protocol | 48 commits  
**Next:** User completes 2 actions, then automation takes over

