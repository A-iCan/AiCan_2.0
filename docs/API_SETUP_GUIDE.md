# Complete API Setup Guide - Social Media Launch Automation

## Overview

This guide will help you set up API access for automated posting to Twitter, Reddit, and LinkedIn. Once configured, you can launch with a single command.

**Time Required:** 15-20 minutes total

---

## 🐦 Twitter/X API Setup (5 minutes)

### Step 1: Access Developer Portal

1. Go to: https://developer.twitter.com/en/portal/dashboard
2. Sign in with your Twitter account
3. If first time: Apply for Developer Access (usually instant approval for basic use)

### Step 2: Create App

1. Click **"Create Project"** or use existing
2. Give it a name: "Ultra Audit Marketing"
3. Select use case: "Making a bot" or "Exploring the API"

### Step 3: Generate Bearer Token

1. In your App, go to **"Keys and tokens"** tab
2. Under **"Bearer Token"**, click **"Generate"**
3. **COPY THE TOKEN** immediately (shown only once!)
4. Save securely

### Step 4: Set Environment Variable

```bash
export TWITTER_BEARER_TOKEN="AAAAAAAAAAAAAAAAAAAAANRILgAAAAAAnN..."
```

### Step 5: Test

```bash
python3 scripts/post_to_twitter.py
```

---

## 🤖 Reddit API Setup (7 minutes)

### Step 1: Create Reddit App

1. Go to: https://www.reddit.com/prefs/apps
2. Scroll to bottom, click **"create another app..."**
3. Fill in:
   - **Name:** Ultra Audit Bot
   - **Type:** Select **"script"**
   - **Description:** Marketing automation for Ultra Audit
   - **About URL:** https://teano-uttu-9788.github.io/AiCan_2.0/ultra-audit.html
   - **Redirect URI:** http://localhost:8080 (required but not used)
4. Click **"create app"**

### Step 2: Get Credentials

After creating, you'll see:
- **client_id:** String under app name (e.g., `abc123xyz`)
- **client_secret:** Click "edit" to reveal

### Step 3: Set Environment Variables

```bash
export REDDIT_CLIENT_ID="abc123xyz"
export REDDIT_CLIENT_SECRET="your_secret_here"
export REDDIT_USERNAME="your_reddit_username"
export REDDIT_PASSWORD="your_reddit_password"
```

### Step 4: Test

```bash
python3 scripts/post_to_reddit.py
```

---

## 💼 LinkedIn API Setup (8 minutes)

### Step 1: Create LinkedIn App

1. Go to: https://www.linkedin.com/developers/apps
2. Click **"Create app"**
3. Fill in:
   - **App name:** Ultra Audit Marketing
   - **LinkedIn Page:** Select your company page (or create one)
   - **Privacy policy URL:** Your site
   - **App logo:** Optional
4. Click **"Create app"**

### Step 2: Request API Access

1. In your app, go to **"Products"** tab
2. Select **"Share on LinkedIn"** 
3. Click **"Request access"** (usually instant approval)

### Step 3: Configure OAuth

1. Go to **"Auth"** tab
2. Add redirect URL: http://localhost:8080/callback
3. Note your **Client ID** and **Client Secret**

### Step 4: Generate Access Token

**Option A: Use OAuth 2.0 flow** (recommended)
1. Use LinkedIn OAuth to get user access token
2. Follow: https://learn.microsoft.com/en-us/linkedin/shared/authentication/authentication

**Option B: Quick test token** (expires in 60 days)
1. Use LinkedIn's token generator in developer portal
2. Copy access token

### Step 5: Set Environment Variable

```bash
export LINKEDIN_ACCESS_TOKEN="your_access_token_here"
```

### Step 6: Test

```bash
python3 scripts/post_to_linkedin.py
```

---

## 🚀 Launch with Full Automation

Once all credentials are set:

```bash
# Set all credentials
export TWITTER_BEARER_TOKEN="..."
export REDDIT_CLIENT_ID="..."
export REDDIT_CLIENT_SECRET="..."
export REDDIT_USERNAME="..."
export REDDIT_PASSWORD="..."
export LINKEDIN_ACCESS_TOKEN="..."

# Run master launch script
python3 scripts/launch_ultra_audit.py
```

**This will:**
- ✅ Post to Twitter automatically
- ✅ Post to r/reactjs and r/webdev automatically
- ✅ Post to LinkedIn automatically
- ⚠️ Remind you to manually post to Hacker News

---

## 📋 Hacker News (Always Manual)

Hacker News doesn't have a posting API, so you'll need to post manually:

1. Go to: https://news.ycombinator.com/submit
2. Title: `Show HN: Ultra Audit — Storybook Privacy & Performance Audits ($1.5k–$2.5k, 3 days)`
3. URL: `https://teano-uttu-9788.github.io/AiCan_2.0/ultra-audit.html`
4. (Text field will appear - paste the description)

---

## 🔒 Security Best Practices

### Environment Variables (Local Testing)

```bash
# Add to ~/.zshrc or ~/.bashrc for persistence
export TWITTER_BEARER_TOKEN="..."
export REDDIT_CLIENT_ID="..."
# etc.
```

### GitHub Secrets (Production)

```bash
# Set as repository secrets for scheduled posting
gh secret set TWITTER_BEARER_TOKEN --repo teano-uTTu-9788/AiCan_2.0 --body "..."
gh secret set REDDIT_CLIENT_ID --repo teano-uTTu-9788/AiCan_2.0 --body "..."
gh secret set REDDIT_CLIENT_SECRET --repo teano-uTTu-9788/AiCan_2.0 --body "..."
gh secret set REDDIT_USERNAME --repo teano-uTTu-9788/AiCan_2.0 --body "..."
gh secret set REDDIT_PASSWORD --repo teano-uTTu-9788/AiCan_2.0 --body "..."
gh secret set LINKEDIN_ACCESS_TOKEN --repo teano-uTTu-9788/AiCan_2.0 --body "..."
```

---

## ⚡ Quick Start (No API Setup)

**Don't want to set up APIs right now?**

Just post manually - materials in your clipboard:
1. Twitter: https://twitter.com
2. Hacker News: https://news.ycombinator.com/submit
3. Reddit: https://reddit.com/r/reactjs/submit
4. LinkedIn: Your feed

**Time:** 15 minutes total (vs 20-30 min for API setup)

---

## 🎯 Recommended Approach

**For immediate launch:**
1. Post manually to all channels NOW (15 min)
2. Set up APIs later for follow-up posts/updates

**For automated follow-ups:**
1. Set up APIs once (20 min)
2. Use for weekly updates, customer testimonials, feature announcements

---

## Troubleshooting

### Twitter API Errors
- 403: Check app permissions (need Read + Write)
- 429: Rate limit (wait 15 min)
- 401: Invalid token

### Reddit API Errors
- 403: Check app type (must be "script")
- 401: Check username/password
- Rate limit: Wait between posts

### LinkedIn API Errors
- 403: Need "w_member_social" permission
- 401: Token expired (regenerate)

---

**Questions?** Check script output for specific error messages.

