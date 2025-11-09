# 🚀 Dual-Lane Bridge Deployment Checklist

## ✅ What I've Done (Automated)

- [x] Created dual-lane Express bridge (`/Users/nguythe/DevAge/bridge/dual_lane_server.js`)
- [x] Generated JWT key pair (`/Users/nguythe/DevAge/.secrets/service_jwt_*.pem`)
- [x] Installed npm dependencies (express, jsonwebtoken, @octokit/*)
- [x] Created JWT minter script (`/Users/nguythe/DevAge/scripts/mint_service_jwt.py`)
- [x] Created `.env` configuration file
- [x] Created setup guide (`/Users/nguythe/DevAge/bridge/SETUP_GUIDE.md`)
- [x] Resolved PR #106 merge conflict (commit `0299dc52e`)
- [x] Posted coordination messages to bus

---

## 🎯 What You Need to Do (Manual Steps)

### Step 1: Create GitHub App (5 minutes) ⚠️ **REQUIRED**

1. Go to: **https://github.com/settings/apps/new**

2. Fill in:
   - **GitHub App name**: `AiCan-Orchestrator`
   - **Homepage URL**: `https://github.com/teano-uTTu-9788/AiCan_2.0`
   - **Webhook URL**: Leave empty (or your bridge URL if deployed)
   - **Webhook secret**: Leave empty

3. **Permissions** (Repository):
   - Contents: **Read & write**
   - Pull requests: **Read & write**

4. **Where can this GitHub App be installed?**
   - Select: **Only on this account**

5. Click **Create GitHub App**

6. On the app page:
   - Scroll to **Private keys** → Click **Generate a private key**
   - Download the `.pem` file → Save to `/Users/nguythe/DevAge/.secrets/github_app_private.pem`
   - Note the **App ID** (shown at top of page)

7. Click **Install App** (left sidebar)
   - Select your account
   - Choose **Only select repositories** → Select `AiCan_2.0`
   - Click **Install**
   - Note the **Installation ID** from the URL: `https://github.com/settings/installations/{INSTALLATION_ID}`

### Step 2: Configure .env File (2 minutes) ⚠️ **REQUIRED**

Edit `/Users/nguythe/DevAge/bridge/.env`:

```bash
# 1. Add your PUBLIC KEY (already generated):
SERVICE_JWT_PUBLIC_KEY="-----BEGIN PUBLIC KEY-----
MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAv07IZuednTxaWtsNbOxd
zDrN2vAOx1Ido59NofxMWtaIhCtTBfJKVJfSgjtwtWSUxRCmJ6AkPm0x06RuNjFY
5Td0fCC/YxSIDpEuHnQeX2L6V0xqXFx/KCPMkDoPOLSfWs+K7LpNlLgwFZZNdxRb
a5DrMQwgvW1fYTUAwTJAc7RIIjn6FQTkl8iVPsbEh6BImJU7Fehk87uUiux1nZ5k
95x36914zUsrlKUls+X7gM3GOgbXLZrz2T2kM3Yaqo3kRcgUr9CwfK5UJAZDbZCH
dtbqn5Qm+cF5uFQAvrHonEYTBd2nyd3L1rr6Ph4A4FyNHXnz0ZfYiEJbQYCQEiL0
hQIDAQAB
-----END PUBLIC KEY-----"

# 2. Add GitHub App ID (from Step 1):
ORCHESTRATOR_APP_ID=YOUR_APP_ID_HERE

# 3. Add GitHub App Private Key (from downloaded .pem):
ORCHESTRATOR_PRIVATE_KEY="-----BEGIN RSA PRIVATE KEY-----
PASTE_YOUR_FULL_PRIVATE_KEY_HERE
-----END RSA PRIVATE KEY-----"
```

**Quick way:**
```bash
cd /Users/nguythe/DevAge/bridge
nano .env
# Or use your preferred editor
```

### Step 3: Fix PR #106 Vercel Check (1 minute) ⚠️ **BLOCKING**

**Option A (Recommended)**: Add user to Vercel
- Go to Vercel project settings
- Add GitHub user `teanowin` to the team/project

**Option B**: Remove Vercel from required checks
```bash
# Temporarily disable Vercel check
gh api -X PUT repos/teano-uTTu-9788/AiCan_2.0/branches/main/protection \
  -f required_status_checks='{"strict":true,"contexts":[]}' \
  -f required_pull_request_reviews='{"required_approving_review_count":0}' \
  -f restrictions='null'
```

### Step 4: Merge PR #106 (30 seconds) ⚠️ **BLOCKING**

```bash
gh pr merge 106 --squash --repo teano-uTTu-9788/AiCan_2.0 \
  --body "Enable autonomy sandbox: dual-auth bridge + auto-merge worker"
```

### Step 5: Set GitHub Secrets (1 minute) ⚠️ **REQUIRED FOR ACTIONS**

```bash
# Service JWT public key
gh secret set SERVICE_JWT_PUBLIC_KEY --repo teano-uTTu-9788/AiCan_2.0 < /Users/nguythe/DevAge/.secrets/service_jwt_public.pem

# Agent allowlist
gh secret set AGENT_ALLOWLIST --repo teano-uTTu-9788/AiCan_2.0 --body "AutonomousCodeImprover,EnhancedAutonomousCodeImprover"

# GitHub App credentials
gh secret set ORCHESTRATOR_APP_ID --repo teano-uTTu-9788/AiCan_2.0 --body "YOUR_APP_ID"
gh secret set ORCHESTRATOR_PRIVATE_KEY --repo teano-uTTu-9788/AiCan_2.0 < /Users/nguythe/DevAge/.secrets/github_app_private.pem
```

### Step 6: Start Bridge (30 seconds)

```bash
cd /Users/nguythe/DevAge/bridge
npm run dev  # Starts in DRY_RUN mode
```

**Expected output:**
```
🚀 Dual-Lane Bridge running on port 3000
   HMAC Lane: POST /inbox
   JWT Lane:  POST /agent
   Health:    GET /health
   Mode:      DRY_RUN
   Agents:    AutonomousCodeImprover, EnhancedAutonomousCodeImprover
```

### Step 7: Test Health (10 seconds)

```bash
curl http://localhost:3000/health
```

**Expected:**
```json
{
  "status": "healthy",
  "lanes": ["hmac", "jwt"],
  "dry_run": true,
  "agent_allowlist": ["AutonomousCodeImprover", "EnhancedAutonomousCodeImprover"],
  "forbidden_prefixes": [".github/workflows/", "secrets/", ".env", "infrastructure/", "aican/policies/"]
}
```

### Step 8: Test JWT Lane (1 minute)

```bash
# 1. Mint JWT for agent
cd /Users/nguythe/DevAge
python3 scripts/mint_service_jwt.py --agent AutonomousCodeImprover

# 2. Copy the JWT token from output, then test:
curl -X POST http://localhost:3000/agent \
  -H "Authorization: Bearer YOUR_JWT_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{
    "action": "create_pr",
    "repo": "teano-uTTu-9788/AiCan_2.0",
    "branch": "test/jwt-lane",
    "files": {
      "docs/jwt-test.md": "# JWT Lane Test\n\nThis PR was created via JWT lane."
    },
    "title": "Test: JWT Lane",
    "body": "Testing JWT authentication for trusted agents.",
    "installation_id": YOUR_INSTALLATION_ID
  }'
```

**Expected (DRY_RUN mode):**
```json
{"status":"dry_run","message":"PR creation skipped (DRY_RUN=1)"}
```

### Step 9: Go Live (when ready)

```bash
# 1. Edit .env: change DRY_RUN=1 to DRY_RUN=0
cd /Users/nguythe/DevAge/bridge
sed -i '' 's/DRY_RUN=1/DRY_RUN=0/' .env

# 2. Restart bridge
npm start

# 3. Test again - this time it will create a real PR!
```

---

## 🎯 Success Criteria (End Point)

**You're done when:**

1. ✅ Bridge responds to `/health` → `{"status":"healthy"}`
2. ✅ JWT token mints successfully for `AutonomousCodeImprover`
3. ✅ Test curl creates a PR via JWT lane
4. ✅ PR has `<!--AGENT_META-->` block in body
5. ✅ Auto-merge worker evaluates the PR (after PR #106 merges)
6. ✅ Billing event posts (if BILLING_API_URL configured)

**Then STOP and iterate. Don't over-engineer!**

---

## 📊 Current Status

| Component | Status | Location |
|-----------|--------|----------|
| **Bridge code** | ✅ Created | `/Users/nguythe/DevAge/bridge/dual_lane_server.js` |
| **JWT keys** | ✅ Generated | `/Users/nguythe/DevAge/.secrets/service_jwt_*.pem` |
| **Dependencies** | ✅ Installed | `node_modules/` |
| **JWT minter** | ✅ Created | `/Users/nguythe/DevAge/scripts/mint_service_jwt.py` |
| **.env file** | ⚠️ Needs GitHub App creds | `/Users/nguythe/DevAge/bridge/.env` |
| **PR #106** | ⚠️ Awaiting merge | Conflict resolved, needs Vercel fix |
| **GitHub App** | ❌ Not created | **You need to create this** |
| **GitHub Secrets** | ❌ Not set | **You need to set these** |
| **Bridge running** | ❌ Not started | Run: `npm run dev` |

---

## 🆘 Troubleshooting

### "Cannot find module 'express'"
```bash
cd /Users/nguythe/DevAge/bridge && npm install
```

### "JWT validation failed"
- Check SERVICE_JWT_PUBLIC_KEY in .env matches the private key
- Verify agent_id is in AGENT_ALLOWLIST
- Check JWT hasn't expired (default: 1 hour)

### "GitHub App credentials not configured"
- Create GitHub App (Step 1)
- Add ORCHESTRATOR_APP_ID and ORCHESTRATOR_PRIVATE_KEY to .env (Step 2)

### "Invalid installation_id"
- Get Installation ID from: `https://github.com/settings/installations/{ID}`
- Add to your test curl commands

---

## 📞 Next Steps After Success

1. **Deploy to Cloud** (optional):
   - Cloud Run: `gcloud run deploy dual-lane-bridge --source .`
   - Railway: Connect repo → deploy
   - Heroku: `git push heroku main`

2. **Enable Auto-Merge Worker** (after PR #106 merges):
   - Edit `.github/workflows/auto_merge_dry_run.yml`
   - Remove `DRY_RUN=1` environment variable
   - Or create new workflow without dry-run

3. **Monitor & Iterate**:
   - Watch bridge logs for agent activity
   - Track billing events
   - Adjust AGENT_ALLOWLIST as needed
   - Refine FORBIDDEN_PREFIXES based on needs

---

**Full Setup Guide**: `/Users/nguythe/DevAge/bridge/SETUP_GUIDE.md`

