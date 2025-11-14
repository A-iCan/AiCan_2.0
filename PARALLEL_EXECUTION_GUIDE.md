# Parallel Execution Guide — Setup + Monetization Sprint

**Timestamp:** 2025-11-05T11:40:00Z  
**Strategy:** Execute both paths simultaneously  
**Timeline:** 10 minutes total

---

## 🎯 PARALLEL EXECUTION PLAN

### Terminal 1: Claude Desktop Setup (5 Minutes)

```bash
cd /Users/nguythe/DevAge
./setup_claude_desktop_team_bus.sh
# Follow prompts:
# - GitHub PAT (from github.com/settings/tokens)
# - Confirm workspace path: /Users/nguythe/DevAge
# - Install gh CLI if prompted

# After completion:
# Restart Claude Desktop application
# CD will then read Team Bus and integrate SOP learnings
```

### Terminal 2: Jules API Key Test + Monetization Sprint (10 Minutes)

```bash
cd /Users/nguythe/DevAge

# Step 1: Get Jules API key (2 minutes)
# Visit: https://jules.google.com/
# Navigate: Settings → API keys → Create new key
# Copy key to clipboard

# Step 2: Test API key (1 minute)
export JULES_API_KEY="paste-your-key-here"
bash scripts/test_jules_api_key.sh

# Step 3: If tests PASS (200 OK), update secret (1 minute)
gh secret set JULES_API_KEY --body "$JULES_API_KEY"

# Step 4: Trigger monetization sprint (30 seconds)
gh workflow run experiment_dispatch.yml

# Step 5: Monitor (check at 10, 20, 30 minutes)
watch -n 60 'gh pr list --label AiDSM'
# Or:
gh pr list --label AiDSM --json number,title,createdAt
```

---

## 📊 DECISION GATES

### Decision Gate 1: Jules API Key Test (After Step 2)

**If HTTP 200 OK:**
- ✅ Proceed to Steps 3-5
- ✅ Expected: PRs created within 30 minutes
- ✅ Success metric: ≥1 PR with label AiDSM

**If HTTP 401/403:**
- ❌ API key invalid
- 🔄 Create new key from jules.google.com Settings
- 🔄 Retry Step 2

**If HTTP 404 (No sources):**
- ⚠️ A-iCan/AiCan_2.0 not accessible to Jules
- 🔧 Install Jules GitHub App: https://jules.google.com/ → Add Repository
- 🔄 Grant access to A-iCan organization
- 🔄 Retry Step 2

### Decision Gate 2: PR Creation (After 30 Minutes)

**If ≥1 PR created:**
- ✅ Approach A PROVEN (NNP: 0.42)
- ✅ Scale to 300/day automation
- ✅ Post success to Team Bus
- 🎉 Monetization sprint active

**If 0 PRs created:**
- ❌ Approach A FAILED
- 🔄 Fallback to Approach B (issue-driven)
- 🔄 Run: `gh workflow run dispatch_monetization_issues.yml`
- ⏱️ Wait 1-24 hours for app/google-labs-jules bot

---

## 🔄 PARALLEL TIMELINE

| Time | Terminal 1 (Setup) | Terminal 2 (Monetization) |
|------|-------------------|---------------------------|
| 0:00 | Start setup script | Get Jules API key (web) |
| 0:02 | Enter GitHub PAT | Copy key, export variable |
| 0:03 | Confirm paths | Run test_jules_api_key.sh |
| 0:04 | Installing gh CLI | Verify HTTP 200 response |
| 0:05 | ✅ Setup complete | Update GitHub secret |
| 0:06 | Restart Claude Desktop | Trigger experiment_dispatch.yml |
| 0:10 | CD reads Team Bus | Monitor workflow logs |
| 0:15 | CD updates .cursorrules | Check for PRs (1st check) |
| 0:30 | ✅ CD commits SOP updates | **Decision Gate: PRs created?** |

---

## ✅ SUCCESS METRICS

**Terminal 1 Success:**
- ✅ setup_claude_desktop_team_bus.sh exits 0
- ✅ Claude Desktop can read Issue #216
- ✅ Claude Desktop updates .cursorrules and docs/claude.md
- ✅ Claude Desktop posts completion to Team Bus

**Terminal 2 Success:**
- ✅ test_jules_api_key.sh shows HTTP 200
- ✅ Sources include A-iCan/AiCan_2.0
- ✅ Test session created successfully
- ✅ experiment_dispatch.yml runs without errors
- ✅ ≥1 PR created within 30 minutes

**Combined Success:**
- 🎯 Multi-agent coordination enabled
- 🎯 Monetization sprint active
- 🎯 SOP learnings integrated
- 🎯 80% AI Grind operational

---

## 🚨 TROUBLESHOOTING

### Terminal 1 Issues

**"GitHub PAT invalid"**
- Create new PAT: https://github.com/settings/tokens
- Required scopes: repo, read:org, workflow
- Re-run setup script

**"gh command not found"**
- Setup script will install it
- Or manually: `brew install gh` (macOS)

### Terminal 2 Issues

**"HTTP 401: Unauthorized"**
- API key invalid or expired
- Create new key from jules.google.com Settings
- Ensure using Jules API key (not Gemini or Vertex)

**"No sources found"**
- Jules GitHub App not installed for A-iCan org
- Visit: https://jules.google.com/
- Install app, grant access to AiCan_2.0 repo

**"Workflow not found"**
- Wait 10 seconds after commit for GitHub to register workflow
- Or trigger manually from GitHub UI: Actions → experiment_dispatch.yml → Run workflow

---

## 📋 COPY/PASTE COMMANDS

### Terminal 1 (Setup)
```bash
cd /Users/nguythe/DevAge && ./setup_claude_desktop_team_bus.sh
```

### Terminal 2 (Monetization)
```bash
cd /Users/nguythe/DevAge
# Get key from https://jules.google.com/ → Settings → API keys
export JULES_API_KEY="YOUR_KEY_HERE"
bash scripts/test_jules_api_key.sh && \
gh secret set JULES_API_KEY --body "$JULES_API_KEY" && \
gh workflow run experiment_dispatch.yml && \
echo "✅ Monetization sprint triggered - check PRs in 30 min"
```

---

**Status:** Ready for parallel execution  
**Terminals Required:** 2  
**Total Time:** 10 minutes  
**Expected Result:** Multi-agent coordination + Monetization sprint both active

**Execute both terminals simultaneously.** 🚀

