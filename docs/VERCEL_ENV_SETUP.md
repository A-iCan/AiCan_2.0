# Vercel Environment Setup

**SOP v25.1** | **Team Bus: GitHub Issue #525**

## Overview

This guide sets up Vercel environment variables for both local development and GitHub Actions deployments.

## Required Variables

- `VERCEL_TOKEN` - Personal Access Token from Vercel
- `VERCEL_ORG_ID` - Organization/Team ID (format: `team_...`)
- `VERCEL_PROJECT_ID` - Project ID (format: `prj_...`)

## Step 1: Get Vercel Credentials

1. **Token**: Go to https://vercel.com/account/tokens → Create Token
2. **Org ID**: Team Settings → General (looks like `team_...`)
3. **Project ID**: Project → Settings → General (looks like `prj_...`)

## Step 2: Local Setup

Create `~/DevAge/.env` from template:

```bash
cp .env.template .env
# Edit .env and fill in your actual values
```

Load in your shell:

```bash
set -a; source ~/DevAge/.env; set +a
```

## Step 3: Verify Locally

```bash
# Verify token works
npx vercel whoami --token "$VERCEL_TOKEN"

# List projects
npx vercel projects ls --token "$VERCEL_TOKEN"

# Deploy BSX app
cd ~/DevAge/blackjack-multiplayer-ais/binh-xap-sam
npx vercel link --yes --token "$VERCEL_TOKEN" --scope "$VERCEL_ORG_ID" --project "$VERCEL_PROJECT_ID"
npx vercel --prod --force --yes --token "$VERCEL_TOKEN" --scope "$VERCEL_ORG_ID"
```

## Step 4: GitHub Secrets (for Actions)

Set secrets so workflows can deploy:

```bash
gh secret set VERCEL_TOKEN      -R A-iCan/AiCan_2.0 -b"$VERCEL_TOKEN"
gh secret set VERCEL_ORG_ID     -R A-iCan/AiCan_2.0 -b"$VERCEL_ORG_ID"
gh secret set VERCEL_PROJECT_ID -R A-iCan/AiCan_2.0 -b"$VERCEL_PROJECT_ID"
```

## Workflows That Use These Secrets

- `.github/workflows/bsx-vercel-deploy.yml` - Deploys BSX app
- `.github/workflows/verify-vercel-deployment.yml` - Verifies deployment status

## Troubleshooting

**Error: "invalid `--token`... must not contain `.`"**
- Use environment variables instead of CLI flags
- Ensure `.env` is loaded: `set -a; source ~/DevAge/.env; set +a`

**Error: "Git author must have access"**
- Check Vercel project settings
- Verify token has correct permissions

## Security

- `.env` is in `.gitignore` (never commit)
- Use `.env.template` as reference only
- Rotate tokens periodically
