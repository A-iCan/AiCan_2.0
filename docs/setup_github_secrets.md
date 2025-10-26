# 🔐 GitHub Repository Secrets Setup Guide

## Overview
This guide explains how to configure GitHub repository secrets for the AiCan 2.0 project to ensure API keys are securely available in GitHub Actions workflows.

## 📋 Required Secrets

Add the following secrets to your GitHub repository:

### API Keys

| Secret Name | Description | Value |
|-------------|-------------|-------|
| `NOTION_API_KEY` | Notion API integration | `ntn_H94992156032MA96HoEpoXWyePuL4jFQMREI0hrl3Lhg5D` |
| `OPENAI_API_KEY` | OpenAI GPT API | Your OpenAI key |
| `CLAUDE_API_KEY` | Anthropic Claude API | Your Claude key |
| `AZURE_OPENAI_API_KEY` | Azure OpenAI Service | Your Azure OpenAI key |
| `AZURE_OPENAI_ENDPOINT` | Azure endpoint URL | Your Azure endpoint |
| `GEMINI_API_KEY` | Google Gemini API | Your Gemini key |
| `GROK_API_KEY` | xAI Grok API | Your Grok key |
| `PERPLEXITY_API_KEY` | Perplexity AI API | Your Perplexity key |
| `N8N_API_TOKEN` | n8n automation token | Your n8n token |

### GitHub App Credentials (Required for Automation)

| Secret Name | Description | How to Get |
|-------------|-------------|------------|
| `ORCHESTRATOR_APP_ID` | GitHub App ID for AiCan-Orchestrator | See [GitHub App Installation Guide](./GITHUB_APP_INSTALLATION.md) |
| `ORCHESTRATOR_PRIVATE_KEY` | Private key for GitHub App authentication | See [GitHub App Installation Guide](./GITHUB_APP_INSTALLATION.md) |

**⚠️ Important:** These GitHub App credentials are required for automated workflows like `post-adversarial-request.yml` and `assistant-runner-app.yml`. See the [GitHub App Installation Guide](./GITHUB_APP_INSTALLATION.md) for detailed setup instructions.

## 🚀 Step-by-Step Setup

### 1. Navigate to Repository Settings
```
https://github.com/[your-username]/AiCan_2.0/settings
```

### 2. Access Secrets Section
- In the left sidebar, click on **"Secrets and variables"**
- Select **"Actions"**

### 3. Add Each Secret
For each API key:

1. Click **"New repository secret"**
2. Enter the **Name** exactly as shown in the table above
3. Enter the **Value** (your API key)
4. Click **"Add secret"**

### Example: Adding Notion API Key
- **Name:** `NOTION_API_KEY`
- **Value:** `ntn_H94992156032MA96HoEpoXWyePuL4jFQMREI0hrl3Lhg5D`
- Click **"Add secret"**

## 🔄 Using Secrets in GitHub Actions

The repository includes `.github/workflows/setup-secrets.yml` which automatically:
1. Maps secrets to environment variables
2. Verifies all keys are configured
3. Runs tests with secure API access

### Workflow Usage Example
```yaml
env:
  NOTION_API_KEY: ${{ secrets.NOTION_API_KEY }}
  OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
```

## ✅ Verification

After adding all secrets:

1. Go to the **Actions** tab in your repository
2. Run the **"Test with Secrets"** workflow manually:
   - Click on the workflow
   - Click **"Run workflow"**
   - Select branch and click **"Run workflow"**

3. Check the workflow output:
   - ✅ Green checkmarks = Secrets configured correctly
   - ❌ Red X = Missing secrets

## 🛡️ Security Best Practices

### DO's ✅
- Use strong, unique API keys for each service
- Rotate keys regularly (quarterly recommended)
- Use repository secrets for CI/CD only
- Limit secret access to required workflows
- Review secret usage in workflow logs

### DON'Ts ❌
- Never commit secrets to code
- Never log secret values in workflows
- Never share repository access unnecessarily
- Never use production keys in development
- Never expose secrets in PR from forks

## 📝 Local Development

For local development, continue using the `.env` file:

1. **Create `.env` file** in project root
2. **Copy contents** from `.env.example` (if available)
3. **Add your keys** to the `.env` file
4. **Verify** `.env` is in `.gitignore`

## 🔍 Troubleshooting

### Secret Not Working
- Verify secret name matches exactly (case-sensitive)
- Check workflow has permission to access secrets
- Ensure you're not in a forked PR (secrets not available)

### Workflow Failing
- Check Actions logs for specific errors
- Verify all required secrets are added
- Test locally with `.env` file first

## 📊 Current Status Checklist

### API Keys
- [ ] Navigate to repository Settings
- [ ] Go to Secrets and variables → Actions
- [ ] Add `NOTION_API_KEY`
- [ ] Add `OPENAI_API_KEY`
- [ ] Add `CLAUDE_API_KEY`
- [ ] Add `AZURE_OPENAI_API_KEY`
- [ ] Add `AZURE_OPENAI_ENDPOINT`
- [ ] Add `GEMINI_API_KEY`
- [ ] Add `GROK_API_KEY`
- [ ] Add `PERPLEXITY_API_KEY`
- [ ] Add `N8N_API_TOKEN`

### GitHub App Credentials
- [ ] Install AiCan-Orchestrator GitHub App (see [Installation Guide](./GITHUB_APP_INSTALLATION.md))
- [ ] Add `ORCHESTRATOR_APP_ID`
- [ ] Add `ORCHESTRATOR_PRIVATE_KEY`

### Verification
- [ ] Run verification workflow
- [ ] Confirm all secrets working

## 🔗 Quick Links

- [GitHub Secrets Documentation](https://docs.github.com/en/actions/security-guides/encrypted-secrets)
- [Repository Settings](https://github.com/teano-uTTu-9788/AiCan_2.0/settings/secrets/actions)
- [Actions Tab](https://github.com/teano-uTTu-9788/AiCan_2.0/actions)

## 💡 Tips

1. **Organization Secrets**: If part of an organization, consider organization-level secrets for shared keys
2. **Environment Secrets**: Use environments (dev/staging/prod) for different key sets
3. **Secret Scanning**: Enable secret scanning to prevent accidental commits
4. **Dependabot Secrets**: Add secrets for Dependabot if using automated updates

---

*Last Updated: August 7, 2025*
*Next Review: November 7, 2025*