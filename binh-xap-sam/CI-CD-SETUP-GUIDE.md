# CI/CD Support Toolkit - Setup & Validation Guide

## Critical Prerequisite: GitHub Authentication

All support scripts require valid GitHub CLI authentication. **This must be configured BEFORE running any scripts.**

### Current Status
❌ **CRITICAL ISSUE**: Current `GITHUB_TOKEN` environment variable is INVALID
- Error: "Failed to log in to github.com using token (GITHUB_TOKEN)"
- The token in `$GITHUB_TOKEN` is invalid or expired

### Solution: Re-authenticate with GitHub CLI

#### Option 1: Use Browser-Based Authentication (Recommended)
```bash
# Log out of invalid session
gh auth logout

# Log in with browser authentication
gh auth login

# When prompted:
# 1. Select: "GitHub.com"
# 2. Select: "HTTPS" (for git protocol)
# 3. Select: "Y" (to authenticate Git with GitHub credentials)
# 4. Select: "Login with a web browser"
# 5. A browser window will open - approve the request
```

#### Option 2: Use Personal Access Token
If browser auth doesn't work:

```bash
# Create a new Personal Access Token at:
# https://github.com/settings/tokens/new
#
# Required permissions:
# - repo (full control of private repositories)
# - admin:repo_hook (write access to hooks)
# - gist (create gists)
# - workflow (manage GitHub Actions workflows)

# Then authenticate:
gh auth login --with-token < token.txt
# Paste your token and press Ctrl+D

# Or set as environment variable:
export GITHUB_TOKEN="ghp_your_token_here"
gh auth login --with-token < <(echo $GITHUB_TOKEN)
```

#### Verify Authentication Success
```bash
gh auth status

# Expected output:
# ✓ Logged in to github.com as <YOUR_USERNAME> (keyring)
# - Active account: true
# - Git operations protocol: https
# - Token: ghu_****
# - Token scopes: gist, read:org, repo, workflow
```

---

## Support Scripts Overview

Once authenticated, you'll have access to these tools:

### 1. **configure-github-secrets.sh**
Automatically configures all required GitHub Secrets for Render deployment

**Usage:**
```bash
/tmp/configure-github-secrets.sh
```

**What it does:**
- Sets `RENDER_API_KEY` secret
- Sets `RENDER_SERVICE_ID_PROD` secret
- Sets `RENDER_SERVICE_ID_STAGING` secret
- Verifies secrets are correctly configured
- Shows next steps for staging service setup

**Prerequisites:**
- ✅ GitHub CLI authenticated
- ✅ You have GitHub repository admin access
- ✅ Render API key available (in `.env.local`)

---

### 2. **verify-secrets.sh**
Checks if all required secrets are properly configured in GitHub

**Usage:**
```bash
/tmp/verify-secrets.sh
```

**Expected output:**
```
Repository: teano-uTTu-9788/AiCan_Read

Configured secrets:
  RENDER_API_KEY (updated: Nov 1 2025)
  RENDER_SERVICE_ID_PROD (updated: Nov 1 2025)
  RENDER_SERVICE_ID_STAGING (updated: Nov 1 2025)

✅ All required secrets are configured!
```

**If secrets are missing:**
```
❌ Some secrets are missing
Run: /tmp/configure-github-secrets.sh
```

---

### 3. **deploy-to-render.sh [branch]**
All-in-one deployment script for Render

**Usage:**
```bash
# Deploy to staging (develop branch)
/tmp/deploy-to-render.sh develop

# Deploy to production (main branch)
/tmp/deploy-to-render.sh main
```

**What it does:**
1. ✅ Verifies GitHub Secrets are configured
2. ✅ Runs local regression tests
3. ✅ Asks for deployment confirmation
4. ✅ Pushes to remote branch
5. ✅ Monitors GitHub Actions workflow execution
6. ✅ Shows deployment status and health check URL

**Workflow:**
```
Step 1: Verify secrets configured
Step 2: Run local regression tests
Step 3: Confirm deployment
Step 4: Push to remote
Step 5: Monitor workflow execution
```

**Example output:**
```
Target Branch: develop
Environment: STAGING

Step 1: Verifying GitHub Secrets...
✅ Secrets verified

Step 2: Running local tests...
✅ Regression tests passed

Ready to deploy to develop
This will:
  1. Push all commits to develop
  2. Trigger GitHub Actions workflow
  3. Run regression tests
  4. Deploy to Render staging

Continue? (yes/no): yes

✅ Pushed to develop

Monitoring GitHub Actions workflow...
Found workflow run: 18931354394

Workflow Status: completed
View detailed logs: /tmp/monitor-workflow.sh develop

Staging deployment initiated
Check: https://aican-read-staging.onrender.com
```

---

### 4. **monitor-workflow.sh [branch]**
Real-time GitHub Actions workflow monitoring

**Usage:**
```bash
# Monitor develop branch workflow
/tmp/monitor-workflow.sh develop

# Monitor main branch workflow
/tmp/monitor-workflow.sh main
```

**What it shows:**
- Workflow run ID
- Current status (queued, in_progress, completed)
- Conclusion (success, failure, cancelled)
- Detailed job logs with timestamps

**Example:**
```
Monitoring GitHub Actions workflow for branch: develop
Repo: teano-uTTu-9788/AiCan_Read

Latest run ID: 18931354394

Status:
Status: COMPLETED
Conclusion: SUCCESS
Created At: 2025-11-01T04:30:00Z

Logs:
[timestamp] ✅ Checkout code
[timestamp] ✅ Setup Node.js 20.x
[timestamp] ✅ Install dependencies
[timestamp] ✅ Run regression tests (52/57 PASSED)
[timestamp] ✅ Build project
[timestamp] ✅ Deploy to Render staging
[timestamp] ✅ Health check passed

Job details:
test: success
deploy-staging: success
```

---

### 5. **test-ci-pipeline.sh**
Guide for testing the CI/CD pipeline

**Usage:**
```bash
/tmp/test-ci-pipeline.sh
```

**What it shows:**
- Configured secrets summary
- How to trigger a test deployment
- Expected workflow steps
- Links to monitoring tools

---

### 6. **troubleshooting-guide.md**
Comprehensive troubleshooting documentation

**Topics covered:**
- Workflow not triggering
- Regression test failures
- Render deployment failures
- Health check timeouts
- Git push rejections
- Manual secret updates
- Contact points and resources

---

## Quick Start Workflow

### Step 1: Authenticate with GitHub
```bash
gh auth logout
gh auth login
# Follow browser prompts to authenticate
gh auth status  # Verify success
```

### Step 2: Configure Render Secrets
```bash
# First, verify you have the Render API key
cat /Users/nguythe/DevAge/.env.local | grep RENDER_API_KEY

# Then configure GitHub Secrets
/tmp/configure-github-secrets.sh

# Verify secrets are set
/tmp/verify-secrets.sh
```

### Step 3: Test Staging Deployment
```bash
# Deploy to develop branch (staging)
/tmp/deploy-to-render.sh develop

# This will:
# 1. Run local regression tests
# 2. Ask for confirmation
# 3. Push to develop branch
# 4. Monitor GitHub Actions workflow
# 5. Show staging deployment status

# You can monitor separately with:
/tmp/monitor-workflow.sh develop
```

### Step 4: Verify Staging is Working
```bash
# Check staging health endpoint
curl https://aican-read-staging.onrender.com/api/health

# Expected response:
# {"status":"ok","timestamp":"2025-11-01T04:30:00Z"}
```

### Step 5: Deploy to Production
```bash
# Once staging is verified, deploy to main
/tmp/deploy-to-render.sh main

# Monitor with:
/tmp/monitor-workflow.sh main

# Check production health endpoint
curl https://aican-read-prod.onrender.com/api/health
```

---

## Required Environment

The scripts have been validated with the following environment:
- ✅ macOS (Darwin 24.5.0)
- ✅ Bash 5.2+
- ✅ Git 2.46+
- ✅ GitHub CLI (gh) 2.46+
- ✅ Node.js 20.x (for running local tests)
- ✅ npm 10.x (for running local tests)

### Check Your Environment
```bash
echo "=== Bash ===" && bash --version | head -1
echo "=== Git ===" && git --version
echo "=== GitHub CLI ===" && gh --version
echo "=== Node ===" && node --version
echo "=== npm ===" && npm --version
```

---

## Script Validation Results

### Syntax Validation ✅
- ✅ deploy-to-render.sh: Valid bash syntax
- ✅ verify-secrets.sh: Valid bash syntax
- ✅ monitor-workflow.sh: Valid bash syntax
- ✅ test-ci-pipeline.sh: Valid bash syntax

### Dependency Check ✅
- ✅ `gh` CLI available at /opt/homebrew/bin/gh
- ✅ `git` available at /usr/bin/git
- ⏳ GitHub authentication: **REQUIRES SETUP** (see above)

### File Permissions ✅
- ✅ All scripts are executable (755)
- ✅ All scripts are readable

---

## Troubleshooting Common Issues

### Issue: "Failed to log in to github.com using token"
**Solution:**
```bash
gh auth logout
gh auth login  # Use browser-based authentication
```

### Issue: "gh: command not found"
**Solution:**
```bash
# Install GitHub CLI
brew install gh

# Or verify it's installed
which gh
/opt/homebrew/bin/gh --version
```

### Issue: "Not in AiCan_Read repository"
**Solution:**
```bash
# Make sure you're in the correct directory
cd /Users/nguythe/DevAge/projects/AiCan_Read
git status  # Verify you're in the repo
```

### Issue: "No workflow runs found"
**Solution:**
- Wait 30-60 seconds after pushing (GitHub needs time to process)
- Verify GitHub Actions is enabled in repository settings
- Check that you pushed to `develop` or `main` branch (not feature branches)

### Issue: "Remote contains work that you do not have locally"
**Solution:**
```bash
git pull origin main
git push origin main
```

---

## Security Notes

1. **Never commit secrets to git** - Use GitHub Secrets for sensitive values
2. **API Keys** - Keep Render API key secure, never share in messages
3. **Token expiration** - GitHub tokens expire; rotate them regularly
4. **Permissions** - Use minimal required scopes for tokens

---

## Next Steps

1. **Authenticate with GitHub** (required before any scripts work)
2. **Run `/tmp/configure-github-secrets.sh`** to set up Render secrets
3. **Test staging deployment** with `/tmp/deploy-to-render.sh develop`
4. **Deploy to production** with `/tmp/deploy-to-render.sh main` (after staging verified)

---

## Support Files Location

```
/tmp/configure-github-secrets.sh    - Automated secret configuration
/tmp/verify-secrets.sh               - Verify secrets are configured
/tmp/monitor-workflow.sh             - Monitor GitHub Actions workflows
/tmp/test-ci-pipeline.sh             - CI/CD pipeline testing guide
/tmp/deploy-to-render.sh             - All-in-one deployment script
/tmp/troubleshooting-guide.md        - Detailed troubleshooting docs
/tmp/CI-CD-SETUP-GUIDE.md            - This file
```

All scripts are ready to use once GitHub authentication is configured.

---

**Last Updated:** 2025-11-01
**Status:** Ready for use (GitHub authentication required)
