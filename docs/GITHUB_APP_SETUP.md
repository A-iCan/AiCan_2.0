# GitHub App Setup for Bridge Publisher

This guide explains how to set up a GitHub App for the zero-relay bridge publisher to authenticate with enhanced permissions.

## Why Use a GitHub App?

GitHub Apps provide:
- Fine-grained permissions
- Higher rate limits
- Better security (installation tokens expire after 1 hour)
- Audit trail of bot actions

## Setup Steps

### 1. Create a GitHub App

1. Go to your organization settings (or personal settings)
2. Navigate to **Developer settings** → **GitHub Apps** → **New GitHub App**
3. Configure the app:

   **Basic Information:**
   - **GitHub App name**: `AiCan Bridge Publisher` (or your preferred name)
   - **Homepage URL**: Your repository URL
   - **Webhook**: Uncheck "Active" (not needed for this use case)

   **Permissions:**
   - **Repository permissions:**
     - Contents: Read & Write
     - Pull requests: Read & Write (if creating PRs)
     - Metadata: Read-only (automatically added)

   **Where can this GitHub App be installed?**
   - Select "Only on this account"

4. Click **Create GitHub App**

### 2. Generate Private Key

1. After creating the app, scroll to **Private keys**
2. Click **Generate a private key**
3. Save the downloaded `.pem` file securely

### 3. Install the App

1. Go to **Install App** in the left sidebar
2. Click **Install** next to your organization/account
3. Select **Only select repositories** and choose your target repository
4. Click **Install**

### 4. Get Required IDs

After installation, you need three values:

**App ID:**
- Found on the app's settings page (top of the page)

**Installation ID:**
- Go to the installation page: `https://github.com/settings/installations`
- Click on your app installation
- The URL will contain the installation ID: `https://github.com/settings/installations/{INSTALLATION_ID}`

**Private Key:**
- The `.pem` file you downloaded in step 2

### 5. Configure Repository Secrets

Add these secrets to your repository:

```bash
# Go to: Settings → Secrets and variables → Actions → New repository secret

# Add each of these:
BRIDGE_APP_ID=123456
BRIDGE_APP_PRIVATE_KEY="-----BEGIN RSA PRIVATE KEY-----
[Your full private key content]
-----END RSA PRIVATE KEY-----"
BRIDGE_INSTALLATION_ID=12345678
```

**Important:** The private key must include the full PEM format with header and footer.

### 6. Verify Setup

Test the token generation:

```bash
# Install dependencies
npm install jsonwebtoken

# Set environment variables
export APP_ID="your-app-id"
export APP_PRIVATE_KEY="-----BEGIN RSA PRIVATE KEY-----
[Your private key]
-----END RSA PRIVATE KEY-----"
export INSTALLATION_ID="your-installation-id"

# Run the script
node scripts/get_installation_token.js
```

This should output an installation token (starts with `ghs_`).

## Using the Publisher Workflow

Once configured, the `publisher_with_app_token.yml` workflow will:

1. Generate a JWT using the app credentials
2. Exchange it for an installation access token
3. Use the token to publish directives to the bridge/inbox branch
4. Token expires after 1 hour (automatically refreshed on next run)

## Troubleshooting

### "Bad credentials" error
- Verify APP_ID is correct (numeric value from app settings)
- Ensure private key includes PEM header/footer
- Check that the app is installed on the target repository

### "Not Found" error
- Verify INSTALLATION_ID is correct
- Ensure the app has access to the repository
- Check that required permissions are granted

### Token generation fails
- Ensure `jsonwebtoken` npm package is installed
- Verify private key format (no extra escaping)
- Check clock sync (JWT validation is time-sensitive)

## Security Best Practices

1. **Never commit private keys** to the repository
2. **Rotate keys periodically** (every 6-12 months)
3. **Use repository secrets** for sensitive values
4. **Monitor app activity** in the audit log
5. **Grant minimal permissions** required for the workflow
6. **Revoke unused installations** promptly

## References

- [GitHub Apps Documentation](https://docs.github.com/en/apps)
- [Authenticating with GitHub Apps](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app)
- [JWT.io Debugger](https://jwt.io/) - For debugging JWT issues
