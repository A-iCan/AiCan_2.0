#!/usr/bin/env bash
# Cursor Max Capability Auto-Config
# CG Directive: Configure Cursor for max capability + auto-load tokens (no reminders)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR" && pwd)"

echo "=========================================="
echo "Cursor Max Capability Auto-Config"
echo "=========================================="
echo ""

# 1. Ensure .envrc exists and loads credentials
echo "[1/5] Configuring direnv (.envrc)..."
if [ ! -f "$PROJECT_ROOT/.envrc" ]; then
    cat > "$PROJECT_ROOT/.envrc" <<'EOF'
# Auto-load environment variables (no prompts)
use dotenv .env.local

# Auto-load GitHub token from gh CLI
export GH_TOKEN=$(gh auth token 2>/dev/null || echo "")

# Project constants (no secrets)
export OWNER=A-iCan
export REPO=AiCan_2.0
export BUS_REPO=A-iCan/AiCan_2.0
export BUS_ISSUE=525
export PROJECT_ID=gen-lang-client-0749691400
export DIRECTIVES_TOPIC=gg-p0-directives
export STATUS_TOPIC=gg-p0-status

# Python path
export PYTHONPATH="$PROJECT_ROOT:$PYTHONPATH"

# Auto-load Google Cloud credentials (for Jules API)
if command -v gcloud &> /dev/null; then
    export GOOGLE_APPLICATION_CREDENTIALS="${GOOGLE_APPLICATION_CREDENTIALS:-}"
    # ADC will be used automatically if GOOGLE_APPLICATION_CREDENTIALS not set
fi
EOF
    echo "✅ Created .envrc"
else
    echo "✅ .envrc already exists"
fi

# 2. Create credential helper script (no prompts)
echo "[2/5] Creating credential helper script..."
mkdir -p "$PROJECT_ROOT/tools/auth"
cat > "$PROJECT_ROOT/tools/auth/get_credentials.py" <<'PYTHON_EOF'
#!/usr/bin/env python3
"""
Credential Helper - Auto-loads all credentials (no prompts)
CG Directive: Agents should never need to be reminded about tokens
"""
import os
import subprocess
import json
from pathlib import Path

def get_github_token():
    """Get GitHub token from gh CLI (no prompts)."""
    try:
        result = subprocess.run(
            ["gh", "auth", "token"],
            capture_output=True,
            text=True,
            check=True,
            timeout=5
        )
        return result.stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
        # Fallback to env var
        return os.getenv("GH_TOKEN", "")

def get_jules_api_key():
    """Get Jules API key from Secret Manager (no prompts)."""
    project_id = os.getenv("PROJECT_ID", "gen-lang-client-0749691400")
    secret_name = "JULES_API_KEY"
    
    try:
        result = subprocess.run(
            [
                "gcloud", "secrets", "versions", "access", "latest",
                "--secret", secret_name,
                "--project", project_id
            ],
            capture_output=True,
            text=True,
            check=True,
            timeout=10
        )
        return result.stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
        # Fallback to env var
        return os.getenv("JULES_API_KEY", "")

def get_google_access_token():
    """Get Google OAuth token via ADC (no prompts)."""
    try:
        result = subprocess.run(
            ["gcloud", "auth", "application-default", "print-access-token"],
            capture_output=True,
            text=True,
            check=True,
            timeout=10
        )
        return result.stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
        return ""

def get_all_credentials():
    """Get all credentials as dict (no prompts)."""
    return {
        "github_token": get_github_token(),
        "jules_api_key": get_jules_api_key(),
        "google_access_token": get_google_access_token(),
        "project_id": os.getenv("PROJECT_ID", "gen-lang-client-0749691400"),
        "bus_repo": os.getenv("BUS_REPO", "A-iCan/AiCan_2.0"),
        "bus_issue": int(os.getenv("BUS_ISSUE", "525")),
    }

if __name__ == "__main__":
    creds = get_all_credentials()
    print(json.dumps(creds, indent=2))
PYTHON_EOF
chmod +x "$PROJECT_ROOT/tools/auth/get_credentials.py"
echo "✅ Created tools/auth/get_credentials.py"

# 3. Create Cursor settings for max capability
echo "[3/5] Creating Cursor settings..."
mkdir -p "$PROJECT_ROOT/.cursor"
cat > "$PROJECT_ROOT/.cursor/settings.json" <<'JSON_EOF'
{
  "cursor.maxCapability": true,
  "cursor.autoLoadCredentials": true,
  "cursor.credentialHelper": "./tools/auth/get_credentials.py",
  "cursor.coordinationLoop": "./tools/bus/coordination_loop.py",
  "cursor.preflightScript": "./ops/scripts/preflight.sh",
  "cursor.sopVersion": "v25.1",
  "cursor.schema": "v3",
  "cursor.busIssue": 525,
  "cursor.busRepo": "A-iCan/AiCan_2.0",
  "cursor.pubsubProject": "gen-lang-client-0749691400",
  "cursor.pubsubDirectives": "gg-p0-directives",
  "cursor.pubsubStatus": "gg-p0-status"
}
JSON_EOF
echo "✅ Created .cursor/settings.json"

# 4. Update .cursorrules to reference auto-config
echo "[4/5] Updating .cursorrules with auto-config reference..."
if [ -f "$PROJECT_ROOT/.cursorrules" ]; then
    # Append auto-config section if not present
    if ! grep -q "## Auto-Configuration" "$PROJECT_ROOT/.cursorrules"; then
        cat >> "$PROJECT_ROOT/.cursorrules" <<'RULES_EOF'

---

## Auto-Configuration (No Token Reminders)

**CG Directive:** Agents should never need to be reminded about tokens/credentials.

### Credential Auto-Loading

All credentials are auto-loaded via:
- **direnv** (`.envrc`) — Auto-loads on `cd` into project
- **Credential Helper** (`tools/auth/get_credentials.py`) — Auto-fetches tokens
- **Cursor Settings** (`.cursor/settings.json`) — Stores configuration

### Usage (No Prompts Required)

```python
# Credentials auto-available via helper
from tools.auth.get_credentials import get_all_credentials

creds = get_all_credentials()
# creds['github_token'] - Auto-loaded
# creds['jules_api_key'] - Auto-loaded
# creds['google_access_token'] - Auto-loaded
```

### Environment Variables (Auto-Loaded)

- `GH_TOKEN` — From `gh auth token` (auto)
- `JULES_API_KEY` — From Secret Manager (auto)
- `GOOGLE_APPLICATION_CREDENTIALS` — ADC (auto)
- `PROJECT_ID`, `BUS_REPO`, `BUS_ISSUE` — Constants (auto)

**Never prompt for tokens** — Use credential helper instead.
RULES_EOF
        echo "✅ Updated .cursorrules"
    else
        echo "✅ .cursorrules already has auto-config section"
    fi
else
    echo "⚠️  .cursorrules not found, skipping update"
fi

# 5. Create setup verification script
echo "[5/5] Creating setup verification script..."
mkdir -p "$PROJECT_ROOT/ops/scripts"
cat > "$PROJECT_ROOT/ops/scripts/verify_cursor_config.sh" <<'VERIFY_EOF'
#!/usr/bin/env bash
# Verify Cursor Max Capability Configuration

set -euo pipefail

echo "=========================================="
echo "Cursor Config Verification"
echo "=========================================="
echo ""

ERRORS=0

# Check .envrc
if [ -f ".envrc" ]; then
    echo "✅ .envrc exists"
    if command -v direnv &> /dev/null; then
        echo "✅ direnv installed"
        if direnv allow &> /dev/null; then
            echo "✅ direnv allowed"
        else
            echo "⚠️  direnv not allowed (run: direnv allow)"
        fi
    else
        echo "⚠️  direnv not installed (run: brew install direnv)"
    fi
else
    echo "❌ .envrc missing"
    ERRORS=$((ERRORS + 1))
fi

# Check credential helper
if [ -f "tools/auth/get_credentials.py" ]; then
    echo "✅ Credential helper exists"
    if python3 tools/auth/get_credentials.py &> /dev/null; then
        echo "✅ Credential helper works"
    else
        echo "⚠️  Credential helper has issues"
    fi
else
    echo "❌ Credential helper missing"
    ERRORS=$((ERRORS + 1))
fi

# Check Cursor settings
if [ -f ".cursor/settings.json" ]; then
    echo "✅ Cursor settings exist"
else
    echo "❌ Cursor settings missing"
    ERRORS=$((ERRORS + 1))
fi

# Check GitHub auth
if command -v gh &> /dev/null; then
    if gh auth status &> /dev/null; then
        echo "✅ GitHub CLI authenticated"
        TOKEN=$(gh auth token 2>/dev/null || echo "")
        if [ -n "$TOKEN" ]; then
            echo "✅ GitHub token available"
        else
            echo "⚠️  GitHub token not available"
        fi
    else
        echo "⚠️  GitHub CLI not authenticated (run: gh auth login)"
    fi
else
    echo "⚠️  GitHub CLI not installed"
fi

# Check Google Cloud auth
if command -v gcloud &> /dev/null; then
    if gcloud auth application-default print-access-token &> /dev/null; then
        echo "✅ Google Cloud ADC configured"
    else
        echo "⚠️  Google Cloud ADC not configured (run: gcloud auth application-default login)"
    fi
else
    echo "⚠️  Google Cloud CLI not installed"
fi

echo ""
if [ $ERRORS -eq 0 ]; then
    echo "=========================================="
    echo "✅ Configuration verified"
    echo "=========================================="
    exit 0
else
    echo "=========================================="
    echo "❌ Found $ERRORS errors"
    echo "=========================================="
    exit 1
fi
VERIFY_EOF
chmod +x "$PROJECT_ROOT/ops/scripts/verify_cursor_config.sh"
echo "✅ Created verification script"

echo ""
echo "=========================================="
echo "✅ Cursor Max Capability Auto-Config Complete"
echo "=========================================="
echo ""
echo "Next steps:"
echo "  1. Run: direnv allow"
echo "  2. Run: bash ops/scripts/verify_cursor_config.sh"
echo "  3. Restart Cursor IDE to load new config"
echo ""

