# GitHub App Setup for Bridge Publisher (recommended)

This document explains how to create a GitHub App and configure the workflow to mint ephemeral installation tokens for the publisher.

## 1) Create the GitHub App

- Go to: https://github.com/settings/apps
- Click "New GitHub App"
  - App name: `aican-bridge-app`
  - Homepage URL: (optional)
  - Callback URL: (not required for Actions-only usage)
  - Webhook: enable if your Bridge listens to webhooks
- Repository permissions:
  - Contents: Read & Write
  - Pull requests: Read & Write
  - Checks: Read
- Subscribe to events as needed (push, pull_request)
- Save & Create

## 2) Install the App on your repository

- After creating the App, click "Install App"
- Install to `teano-uTTu-9788/AiCan_2.0` (scoped install)
- Note the Installation ID for the repo (optional — can be discovered at runtime)

## 3) Generate the App private key

- In the App settings, generate a private key (PEM). Download and store securely.

## 4) Set repository secrets (in teano-uTTu-9788/AiCan_2.0)

- Add the following secrets (Repository → Settings → Secrets):
  - `BRIDGE_APP_ID`: Numeric App ID (from App settings)
  - `BRIDGE_APP_PRIVATE_KEY`: The PEM private key content (multi-line)
  - Optionally: `BRIDGE_APP_INSTALLATION_ID`: The installation id from the install page
  - `BRIDGE_HMAC_SECRET`: HMAC used by publisher & verifier (already set)
- Do NOT store the installation token itself; the workflow will mint it ephemeral.

## 5) Update the publisher workflow

- Use the workflow `.github/workflows/publisher_with_app_token.yml` which:
  - Calls `scripts/get_installation_token.js` to mint an installation token
  - Exports GH_TOKEN for subsequent steps to push/open PRs
  - The token expires shortly and is not persisted

## 6) Verify

- Run the workflow manually (workflow_dispatch) to ensure the token is minted and the publisher can push to `bridge-inbox`.
- Monitor the run logs and check that commits are attributed to `aican-bridge-bot` (configured user.name/email) and pushes succeed.

## Notes & Security

- App tokens are ephemeral (recommended). Use the App approach wherever possible.
- Limit App install scope to only required repositories.
- Rotate App private key if compromise is suspected; revoke the App installation if needed.

## Quick Setup Commands

```bash
# After creating the App, set secrets via CLI:
gh secret set BRIDGE_APP_ID --repo teano-uTTu-9788/AiCan_2.0
# Paste the App ID when prompted

gh secret set BRIDGE_APP_PRIVATE_KEY --repo teano-uTTu-9788/AiCan_2.0
# Paste the entire PEM content when prompted (including BEGIN/END lines)

# Optional: set installation ID
gh secret set BRIDGE_APP_INSTALLATION_ID --repo teano-uTTu-9788/AiCan_2.0
# Paste the installation ID when prompted
```

## Testing

```bash
# Trigger the workflow manually
gh workflow run "Bridge Outbox Publisher (App Token)"

# Watch the run
gh run watch

# Check recent runs
gh run list --workflow="Bridge Outbox Publisher (App Token)" --limit 5
```

