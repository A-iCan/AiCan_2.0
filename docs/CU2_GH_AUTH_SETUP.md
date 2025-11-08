# GitHub CLI Authentication Setup for CU2

## Quick Fix

Run the setup script:
```bash
bash /workspaces/DevAge/scripts/setup_gh_auth.sh
```

## Methods (in order of preference)

### Method 1: Environment Variable (Non-Interactive)
```bash
export GH_TOKEN="your_github_personal_access_token"
gh auth login --with-token < <(echo "$GH_TOKEN")
```

### Method 2: From .env File
```bash
source /workspaces/DevAge/.env
export GH_TOKEN="$GITHUB_TOKEN"  # or GH_TOKEN if that's the variable name
gh auth login --with-token < <(echo "$GH_TOKEN")
```

### Method 3: Interactive Web Authentication
```bash
gh auth login --web --scopes "repo,read:org,workflow"
```

## Required Scopes

For Team Bus operations (Issue #525), you need:
- `repo` - Full repository access
- `read:org` - Read organization data
- `workflow` - GitHub Actions access

## Verify Authentication

```bash
gh auth status
gh issue view 525 -R A-iCan/AiCan_2.0
```

## Troubleshooting

If authentication fails:
1. Check token permissions: https://github.com/settings/tokens
2. Verify token hasn't expired
3. Try interactive method: `gh auth login --web`

