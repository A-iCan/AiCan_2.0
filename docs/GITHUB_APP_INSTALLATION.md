# 🤖 GitHub App Installation Guide - AiCan-Orchestrator

## Overview

This guide explains how to install and configure the **AiCan-Orchestrator** GitHub App for the AiCan 2.0 repository. This is required for automated workflows that need to authenticate as the GitHub App (e.g., `post-adversarial-request.yml`, `assistant-runner-app.yml`).

---

## 🚨 When Do You Need This?

You'll encounter authentication errors like:
```
Error: A JSON web token could not be decoded (HTTP 401)
Failed to get installation id: 401 {"message":"A JSON web token could not be decoded"}
```

This means the GitHub App is either:
- ❌ Not installed on your repository
- ❌ Not granted access to your repository
- ❌ Missing required permissions

---

## ✅ Step 1: Verify GitHub App Installation

### Check Via Web UI (Recommended)

1. **Open GitHub App Installations page:**
   ```
   https://github.com/settings/installations
   ```

2. **Look for "AiCan-Orchestrator"** in the list

3. **Click on the App** to view its configuration

4. **Check "Repository access" section:**
   - If you see `teano-uTTu-9788/AiCan_2.0` listed → ✅ **App is installed**
   - If you don't see it → ❌ **App needs to be added**

### Check Via API (Alternative)

```bash
# List all app installations you have access to
gh api /user/installations

# Check specific repository installation (requires user auth, may fail)
gh api /repos/teano-uTTu-9788/AiCan_2.0/installation
```

**Note:** The API endpoint requires GitHub App authentication, not user authentication, so it may fail with HTTP 401. Use the web UI method instead.

---

## 🔧 Step 2: Install/Configure the App

### If App is NOT Installed

1. **Navigate to the AiCan-Orchestrator installation page:**
   ```
   https://github.com/settings/installations
   ```

2. **Find "AiCan-Orchestrator"** and click **"Configure"**

3. **Select "Repository access":**
   - Choose **"Only select repositories"**
   - Click the dropdown and select: **`teano-uTTu-9788/AiCan_2.0`**

4. **Click "Save"**

5. **Verify** the repository appears in the access list

### Required Permissions

Ensure the App has these permissions:
- ✅ **Contents**: Read & Write
- ✅ **Pull Requests**: Read & Write
- ✅ **Issues**: Read & Write
- ✅ **Metadata**: Read

---

## 🔐 Step 3: Configure GitHub Secrets

After installing the App, add these secrets to your repository:

### Navigate to Repository Secrets

```
https://github.com/teano-uTTu-9788/AiCan_2.0/settings/secrets/actions
```

### Add Required Secrets

| Secret Name | Description | How to Get |
|-------------|-------------|------------|
| `ORCHESTRATOR_APP_ID` | GitHub App ID | Found in App settings: https://github.com/settings/apps/aican-orchestrator |
| `ORCHESTRATOR_PRIVATE_KEY` | GitHub App Private Key | Generate in App settings → "Private keys" → "Generate a private key" |

#### Getting the App ID

1. Go to: https://github.com/settings/apps
2. Click on **"AiCan-Orchestrator"**
3. Find **"App ID"** at the top of the page
4. Copy the numeric ID (e.g., `2182121`)

#### Generating a Private Key

1. In the same App settings page, scroll to **"Private keys"**
2. Click **"Generate a private key"**
3. A `.pem` file will download automatically
4. Open the file and copy its **entire contents** (including `-----BEGIN RSA PRIVATE KEY-----` and `-----END RSA PRIVATE KEY-----`)
5. Paste into the `ORCHESTRATOR_PRIVATE_KEY` secret

**Security Note:** Never commit the `.pem` file to git. Store it securely and delete the downloaded file after adding it as a secret.

---

## 🧪 Step 4: Test the Installation

### Method 1: Run the Test Workflow

1. **Navigate to Actions:**
   ```
   https://github.com/teano-uTTu-9788/AiCan_2.0/actions
   ```

2. **Find "Assistant Runner (GitHub App auth)"** workflow

3. **Click "Run workflow"** → Select branch → **"Run workflow"**

4. **Check the results:**
   - ✅ Green checkmark = App installed correctly
   - ❌ Red X = Installation issue (check logs)

### Method 2: Check Workflow Logs

If a workflow failed previously:

1. Go to the failed workflow run
2. Expand **"Generate installation token using GitHub App"** step
3. Look for error messages:
   - `Failed to get installation id: 404` → App not installed on repo
   - `Failed to get installation id: 401` → App credentials incorrect
   - `Missing ORCHESTRATOR_APP_ID or ORCHESTRATOR_PRIVATE_KEY` → Secrets not set

---

## 🐛 Troubleshooting

### Error: "Failed to get installation id: 404"

**Cause:** The App is not installed on the repository.

**Solution:**
1. Go to https://github.com/settings/installations
2. Click "AiCan-Orchestrator"
3. Add `teano-uTTu-9788/AiCan_2.0` to repository access
4. Save changes

### Error: "Failed to get installation id: 401"

**Cause:** Either:
- App credentials are incorrect
- App private key doesn't match the App ID
- App has been deleted or revoked

**Solution:**
1. Verify `ORCHESTRATOR_APP_ID` matches the App ID in settings
2. Regenerate the private key and update `ORCHESTRATOR_PRIVATE_KEY` secret
3. Ensure the App still exists at https://github.com/settings/apps

### Error: "Missing ORCHESTRATOR_APP_ID or ORCHESTRATOR_PRIVATE_KEY"

**Cause:** Secrets are not configured in the repository.

**Solution:**
1. Add the secrets as described in Step 3
2. Ensure secret names match exactly (case-sensitive)

### Error: "Failed to create installation token: 403"

**Cause:** The App doesn't have required permissions.

**Solution:**
1. Go to App settings: https://github.com/settings/apps/aican-orchestrator
2. Check "Repository permissions"
3. Grant required permissions (Contents, Pull Requests, Issues)
4. Save changes

---

## 📋 Quick Checklist

Before running workflows that require GitHub App authentication:

- [ ] GitHub App "AiCan-Orchestrator" is installed
- [ ] Repository `teano-uTTu-9788/AiCan_2.0` is added to App access
- [ ] App has required permissions (Contents, PRs, Issues)
- [ ] `ORCHESTRATOR_APP_ID` secret is set
- [ ] `ORCHESTRATOR_PRIVATE_KEY` secret is set
- [ ] Test workflow runs successfully

---

## 🎯 Why This Matters

The AiCan-Orchestrator GitHub App enables:
- ✅ Automated PR creation and updates
- ✅ Posting comments to PRs as the orchestrator bot
- ✅ Creating branches and commits programmatically
- ✅ Adversarial review request automation
- ✅ Higher rate limits than personal access tokens

**Without proper installation, automated workflows will fail!**

---

## 🔗 Related Documentation

- [GitHub Secrets Setup Guide](./setup_github_secrets.md)
- [GitHub Apps Documentation](https://docs.github.com/en/apps)
- [Creating a GitHub App](https://docs.github.com/en/apps/creating-github-apps)

---

## 📞 Support

If you encounter issues not covered in this guide:

1. Check workflow logs for specific error messages
2. Verify all steps in this guide are completed
3. Review GitHub App settings and permissions
4. Check that secrets are correctly configured

---

*Last Updated: October 26, 2025*  
*SOP Version: v13*
