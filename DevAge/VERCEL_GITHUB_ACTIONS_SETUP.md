# Vercel GitHub Actions Deployment Setup
## Automated Production Deployment via GitHub Actions

**Status:** Ready to Deploy  
**Estimated Setup Time:** 10-15 minutes  
**Benefit:** Automatic deployment on every push to main (bypasses CLI rate limits)

---

## Prerequisites

You need three Vercel values from your dashboard:
1. **Vercel Token** (authentication)
2. **Organization ID** (your Vercel org)
3. **Project ID** (devage-api project)

---

## Step 1: Get Vercel Token

1. Go to: https://vercel.com/account/tokens
2. Click **"Create Token"**
3. Name: `GitHub Actions Deploy`
4. Scope: **Full Account**
5. Expiration: **No Expiration** (or 1 year)
6. Click **"Create"**
7. **Copy the token** (you won't see it again!)

---

## Step 2: Get Organization ID

### Option A: Via CLI (if not rate limited)
```bash
vercel whoami
# Look for "id: team_xxxxx" or "id: user_xxxxx"
```

### Option B: Via Dashboard
1. Go to: https://vercel.com/uttu-9788-projects/devage-api/settings
2. Open browser DevTools (F12)
3. Go to **Network** tab
4. Refresh the page
5. Find any API request to `vercel.com/v*/`
6. Look in request headers or URL for `teamId` or `orgId`

### Option C: From Project Settings (Easiest)
1. Go to: https://vercel.com/uttu-9788-projects/~/settings
2. Scroll to **"Team ID"** section
3. Copy the ID shown (format: `team_xxxxx` or similar)

---

## Step 3: Get Project ID

### Option A: Via CLI (if not rate limited)
```bash
cd /Users/nguythe/DevAge/serverless
vercel link
# This creates .vercel/project.json with the project ID
cat .vercel/project.json
```

### Option B: Via Dashboard
1. Go to: https://vercel.com/uttu-9788-projects/devage-api/settings
2. Scroll to **"General"** section
3. Look for **"Project ID"** (format: `prj_xxxxx`)
4. Copy the ID

### Option C: Via Git Config (if already linked)
```bash
cd /Users/nguythe/DevAge
find .vercel -name "project.json" 2>/dev/null | xargs cat
```

---

## Step 4: Add Secrets to GitHub

1. Go to: https://github.com/teano-uTTu-9788/AiCan_2.0/settings/secrets/actions

2. Click **"New repository secret"** for each:

### Secret 1: VERCEL_TOKEN
- Name: `VERCEL_TOKEN`
- Value: (paste the token from Step 1)
- Click **"Add secret"**

### Secret 2: VERCEL_ORG_ID
- Name: `VERCEL_ORG_ID`
- Value: (paste the org ID from Step 2)
- Click **"Add secret"**

### Secret 3: VERCEL_PROJECT_ID
- Name: `VERCEL_PROJECT_ID`
- Value: (paste the project ID from Step 3)
- Click **"Add secret"**

---

## Step 5: Commit and Push Workflow

The workflow file is already created at:
```
.github/workflows/vercel-deploy.yml
```

Let's push it to GitHub:

```bash
cd /Users/nguythe/DevAge
git add .github/workflows/vercel-deploy.yml
git add VERCEL_GITHUB_ACTIONS_SETUP.md
git commit -m "ci: Add GitHub Actions workflow for automated Vercel deployment"
git push origin main
```

---

## Step 6: Verify Workflow

1. Go to: https://github.com/teano-uTTu-9788/AiCan_2.0/actions

2. You should see:
   - **"Vercel Production Deployment"** workflow
   - Status: **Running** or **Queued**

3. Click on the workflow run to see logs

4. Wait for completion (~2-3 minutes)

5. Check deployment:
   ```bash
   curl https://devage-api.vercel.app/api/verify-license
   curl https://devage-api.vercel.app/api/webhook
   ```

---

## Workflow Details

### What It Does:
1. **Triggers** on any push to `main` branch that changes `serverless/` files
2. **Installs** Vercel CLI in GitHub Actions runner
3. **Pulls** Vercel project configuration
4. **Builds** the project artifacts
5. **Deploys** to Vercel production using API (not rate-limited)
6. **Verifies** endpoints are accessible

### Configuration:
- **Node Version:** 20 (latest LTS)
- **Vercel CLI:** Latest version
- **Environment:** Production
- **Verification Wait:** 30 seconds for propagation

### Paths Watched:
- `serverless/**` - Any changes to serverless functions
- `.github/workflows/vercel-deploy.yml` - Workflow changes

---

## Troubleshooting

### Workflow Fails with "Invalid Token"
- Verify `VERCEL_TOKEN` is correct
- Check token hasn't expired
- Ensure token has Full Account scope

### Workflow Fails with "Project Not Found"
- Verify `VERCEL_PROJECT_ID` matches your project
- Check `VERCEL_ORG_ID` is your team/user ID
- Try unlinking and relinking project

### Deployment Succeeds but Endpoints Still 404
- Check Vercel dashboard for actual deployment
- Verify `Root Directory` setting (should be empty)
- Check `vercel.json` exists in `serverless/` directory
- Review Vercel build logs for errors

### Rate Limit Errors
- GitHub Actions uses Vercel API (different quota)
- Should not hit same rate limits as CLI
- If it does, wait for cooldown or upgrade Vercel plan

---

## Benefits of This Approach

✅ **Automatic:** Every push to main deploys automatically  
✅ **Reliable:** Uses Vercel API (stable and documented)  
✅ **Verifiable:** Includes endpoint health checks  
✅ **Transparent:** Full logs in GitHub Actions UI  
✅ **No CLI Limits:** GitHub Actions has its own quota  
✅ **Version Controlled:** Workflow is in Git  

---

## Alternative: Quick Manual Deploy (If Urgent)

If you need immediate deployment before setting up Actions:

1. **Option A:** Vercel Dashboard
   - Go to Deployments tab
   - Click "..." on latest
   - Click "Redeploy"

2. **Option B:** Wait for Rate Limit
   - CLI cooldown: ~8 hours from last attempt
   - Retry: `vercel --prod --yes`

---

## Next Steps After Setup

Once GitHub Actions is working:

1. ✅ Test by making a small change to `serverless/` and pushing
2. ✅ Verify deployment happens automatically within 3 minutes
3. ✅ Set up Vercel webhook (optional, for dashboard notifications)
4. ✅ Document this workflow in team runbook

---

## Support

**Created by:** CU (Cursor IDE AI)  
**Date:** October 24, 2025  
**Workflow File:** `.github/workflows/vercel-deploy.yml`  
**Documentation:** This file

**Questions?** Check GitHub Actions logs at:  
https://github.com/teano-uTTu-9788/AiCan_2.0/actions

---

**Status:** Ready to implement  
**Risk:** Low (non-destructive, can be disabled anytime)  
**Effort:** 10-15 minutes one-time setup  
**Payoff:** Automated deployments forever

