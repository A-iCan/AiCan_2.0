# Secret Scanning & Push Protection

## Overview

Secret scanning prevents accidental commits of credentials, API keys, and other sensitive data.

**Push protection** blocks commits at the git level before they reach GitHub.

## Configuration

### Enable Secret Scanning (Admin Required)

1. Navigate to: `Settings` → `Code security and analysis`
2. Enable:
   - **Secret scanning** (free for public repos)
   - **Push protection** (recommended)
   - **Secret scanning for GitHub Advanced Security** (private repos)

### Supported Secret Types

GitHub scans for 200+ secret patterns:

- GitHub Personal Access Tokens
- AWS credentials (access key, secret key)
- Google Cloud Platform API keys
- Azure credentials
- SSH private keys
- Database connection strings
- API keys from major providers (Stripe, Twilio, SendGrid, etc.)

Full list: https://docs.github.com/en/code-security/secret-scanning/secret-scanning-patterns

## Push Protection in Action

When a developer tries to commit a secret:

```bash
$ git push origin feature/add-api-integration

remote: error: GH013: Repository rule violations found for refs/heads/feature/add-api-integration.
remote:
remote: - Secret scanning push protection
remote:
remote:   AWS access key detected in commit 1a2b3c4d
remote:
remote:   File: config/aws.yml
remote:   Line: 12
remote:
remote:   To push, remove the secret or use:
remote:     git push --bypass-secret-scanning
remote:
remote:   Then update the secret in AWS and rotate credentials immediately.
remote:
To github.com:A-iCan/AiCan_2.0.git
 ! [remote rejected] feature/add-api-integration -> feature/add-api-integration (push declined due to repository rule violations)
error: failed to push some refs to 'github.com:A-iCan/AiCan_2.0.git'
```

## Bypass Protocol (False Positives)

If the detected secret is a false positive:

1. **Verify it's truly not a secret** (test data, example, public key, etc.)

2. **Use bypass flag with justification**:
   ```bash
   git push --bypass-secret-scanning
   ```

3. **Document the bypass**:
   GitHub logs all bypasses with:
   - Who bypassed
   - When
   - Justification message
   - Commit hash

4. **Security team reviews bypasses**:
   - Weekly audit of bypass log
   - Investigate suspicious bypasses
   - Update scanning patterns if needed

## Preventing False Positives

### Use `.gitignore` aggressively

```gitignore
# Environment files
.env
.env.*
*.env

# Credentials
credentials.json
service-account-*.json
*.pem
*.key
id_rsa*

# Configuration with secrets
aws/
gcp/
secrets/
```

### Use environment variables

```python
# ❌ BAD - Secret in code
api_key = "sk_live_abcd1234"

# ✅ GOOD - Secret in environment
import os
api_key = os.getenv("STRIPE_API_KEY")
```

### Use secret management services

- **AWS Secrets Manager**
- **Google Cloud Secret Manager**
- **Azure Key Vault**
- **HashiCorp Vault**
- **1Password / Doppler / Infisical**

```python
# Example: AWS Secrets Manager
import boto3

def get_secret(secret_name):
    client = boto3.client('secretsmanager')
    response = client.get_secret_value(SecretId=secret_name)
    return response['SecretString']

api_key = get_secret("production/stripe/api_key")
```

## Incident Response

If a secret is accidentally pushed:

### 1. Immediate Actions (< 5 minutes)

- **Revoke the secret** in the provider's console
- **Rotate credentials** immediately
- **Notify security team**

### 2. Remove from Git History (< 30 minutes)

```bash
# Use BFG Repo-Cleaner or git-filter-repo
git filter-repo --invert-paths --path config/secrets.yml
git push --force
```

**Warning**: Force push breaks all open PRs and local branches.

### 3. Verify Removal (< 1 hour)

- Check GitHub's secret scanning alerts
- Wait for re-scan (can take up to 24 hours)
- Verify secret is revoked and rotated

### 4. Root Cause Analysis (< 1 week)

- Why did the secret end up in code?
- How can we prevent this in the future?
- Update developer training if needed

## Developer Workflow

### Pre-Commit Hooks

Add local secret detection:

```bash
# Install detect-secrets
pip install detect-secrets

# Scan repository
detect-secrets scan > .secrets.baseline

# Add to pre-commit
cat >> .pre-commit-config.yaml <<'EOF'
  - repo: https://github.com/Yelp/detect-secrets
    rev: v1.4.0
    hooks:
      - id: detect-secrets
        args: ['--baseline', '.secrets.baseline']
EOF
```

### CI/CD Integration

```yaml
# .github/workflows/secret-detection.yml
name: Secret Detection

on: [push, pull_request]

jobs:
  scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0  # Full history

      - name: Run Gitleaks
        uses: gitleaks/gitleaks-action@v2
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```

## Monitoring & Auditing

### Weekly Security Review

1. Review secret scanning alerts
2. Check bypass log
3. Audit recent credential rotations
4. Update scanning patterns

### Metrics to Track

- Number of secrets detected (trend should be ↓)
- Number of bypasses (should be minimal)
- Time to remediation (should be < 1 hour)
- False positive rate (tune patterns to reduce)

## References

- [GitHub Secret Scanning Docs](https://docs.github.com/en/code-security/secret-scanning)
- [Push Protection Guide](https://docs.github.com/en/code-security/secret-scanning/working-with-secret-scanning-and-push-protection)
- [Secret Scanning Patterns](https://docs.github.com/en/code-security/secret-scanning/secret-scanning-patterns)
- [OWASP Secrets Management](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
