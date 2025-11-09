# Cursor Permissions Configuration Guide

**SOP v25.1 Compliant**  
**Framework:** NNP, F2S2, H0M

## Overview

Configure Cursor to stop asking for permissions and tokens by setting up provider keys and permissions allow-lists.

## Step 1: Add Provider Keys in Cursor Settings

1. Open Cursor → **Settings** → **Models/Providers**
2. Add API keys for each provider:
   - **Google AI Studio**: `GOOGLE_AI_STUDIO_API_KEY` (from Secret Manager)
   - **Anthropic**: `ANTHROPIC_API_KEY` (if needed)
   - **OpenAI**: `OPENAI_API_KEY` (if needed)

3. Save settings. Agents will use these keys automatically.

## Step 2: Create Cursor API Key (for Background Agents)

1. Open Cursor → **Integrations** → **API Keys**
2. Generate a new **Cursor API Key**
3. Store in Secret Manager or `.secrets.local`:
   ```bash
   CURSOR_API_KEY=your-cursor-api-key
   ```

## Step 3: Configure Permissions Allow-List

Create `.cursor/permissions.json`:

```json
{
  "allow": {
    "read": [
      "src/**",
      "apps/**",
      "packages/**",
      "docs/**",
      "scripts/**",
      "tools/**"
    ],
    "write": [
      "src/**",
      "apps/**",
      "packages/**",
      "docs/**",
      "scripts/**",
      "tools/**"
    ],
    "commands": [
      "git",
      "npm",
      "gh",
      "gcloud"
    ]
  },
  "deny": {
    "read": [
      "secrets/**",
      ".env.local",
      ".secrets.local",
      "**/*.key",
      "**/*.pem"
    ],
    "write": [
      "secrets/**",
      ".env.local",
      ".secrets.local",
      "**/*.key",
      "**/*.pem",
      "**/*.lock"
    ],
    "commands": [
      "rm -rf",
      "sudo",
      "chmod 777"
    ]
  }
}
```

## Step 4: Trust Workspace (One-Time)

1. Open Cursor → **Settings** → **Trust**
2. Mark workspace as **Trusted**
3. This eliminates "are you sure?" prompts

## Step 5: Configure Privacy Mode (Optional)

1. Open Cursor → **Settings** → **Privacy**
2. Set **Privacy Mode** as preferred
3. This controls what data is sent to providers

## Verification

After setup, agents should:
- ✅ Use provider keys automatically (no prompts)
- ✅ Read/write allowed paths without asking
- ✅ Run allowed commands without approval
- ✅ Skip denied paths/commands automatically

## Troubleshooting

### Agents Still Asking for Tokens

1. Verify keys in Settings → Models/Providers
2. Check `.secrets.local` is loaded (direnv)
3. Reload Cursor window

### Agents Still Asking for Permissions

1. Verify `.cursor/permissions.json` exists
2. Check workspace is trusted
3. Review allow/deny lists match your needs

## Related Documentation

- `docs/CREDENTIAL_MANAGEMENT.md` - Credential management guide
- `.cursor/background-agent.json` - Background agent config
- `Claude.md` - Global context file

---

**Last Updated:** 2025-11-09T08:55:00Z  
**Agent:** Cursor User 2  
**SOP Version:** v25.1

