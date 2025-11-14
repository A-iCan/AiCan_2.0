# CG's Dual-Auth Bridge Dry-Run Guide

**Source:** CG relay via user (2025-10-26)  
**Purpose:** Minimal example for testing dual-auth bridge  
**Integration:** Enhances PR #106 documentation

---

## Quick Test Flow

### 1. Generate Dev Keypair

```bash
# For testing only - DO NOT use in production
openssl genrsa -out dev_agent_key.pem 2048
openssl rsa -in dev_agent_key.pem -pubout -out dev_agent_key_pub.pem

# Add public key to GitHub secrets
gh secret set AGENT_PUBLIC_KEY < dev_agent_key_pub.pem --repo teano-uTTu-9788/AiCan_2.0
```

### 2. Create Test Directive

```python
# Create a JWT-signed directive
import json, os, subprocess

# Agent metadata
body = {
    "content": "# Doc change\n\nThis is safe.\n",
    "meta": {
        "agent_meta": {
            "agent_id": "AutonomousCodeImprover",
            "confidence": 0.99,
            "lines_changed": 3,
            "changed_paths": ["docs/safe.md"],
            "model_version": "dev"
        }
    }
}

# Mint JWT token
os.environ["AGENT_ID"] = "AutonomousCodeImprover"
os.environ["AGENT_PRIVATE_KEY_PATH"] = "dev_agent_key.pem"
token = subprocess.check_output(["python3", "scripts/mint_service_jwt.py"]).decode().strip()

# Create directive
directive = {
    "from": "AutonomousCodeImprover",
    "type": "DIRECTIVE",
    "body": body,
    "target_path": "docs/safe.md",
    "auth": {"type": "JWT", "token": token}
}

# Save to inbox
os.makedirs("bridge/inbox", exist_ok=True)
with open("bridge/inbox/dev-directive.json", "w") as f:
    json.dump(directive, f, indent=2)
```

### 3. Push to Trigger Workflow

```bash
git checkout -B bridge-inbox
git add bridge/inbox/dev-directive.json
git commit -m "test: inbox directive (JWT)"
git push -f origin bridge-inbox

# Action will run and open PR
```

### 4. Dry-Run Auto-Merge Worker

```bash
# Set environment
export INSTALLATION_TOKEN="<github-app-token>"
export TARGET_REPO="teano-uTTu-9788/AiCan_2.0"
export DRY_RUN=1

# Run worker
python3 scripts/auto_merge_safe_prs.py

# Expected: Logs showing PR evaluation (no actual merge in dry-run mode)
```

---

## Required Secrets

| Secret | Purpose | Example |
|:-------|:--------|:--------|
| `BRIDGE_HMAC_SECRET` | HMAC signing | Random 32+ char string |
| `AGENT_PUBLIC_KEY` | JWT verification | RSA public key (PEM) |
| `AGENT_ALLOWLIST` | Authorized agents | `AutonomousCodeImprover,GG,CC` |

---

## Security Notes

- ✅ Use RS256 (RSA + SHA256)
- ✅ Short TTL (5 minutes max)
- ✅ Allowlist-based authorization
- ✅ Path guardrails (whitelist + blacklist)
- ✅ HMAC fallback for user relay

---

## Integration with PR #106

This guide complements PR #106's more comprehensive implementation:
- **PR #106:** Production-ready, full features
- **This Guide:** Minimal test example for quick validation

**Recommendation:** Use PR #106 for production, this guide for testing/learning.

---

**Co-authored-by:** CG <cg@aican.local>

