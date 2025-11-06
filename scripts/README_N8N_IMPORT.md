# n8n Workflow Import Scripts

**Authority**: Standard Operating Procedure v24.1  
**Purpose**: Automate n8n workflow import via API

---

## Quick Start (Choose One)

### Option 1: Bash Script (Simple)

```bash
# Set environment variables
export N8N_URL="http://localhost:5678"  # Your n8n instance URL
export N8N_API_KEY="your-n8n-api-key"   # Get from n8n Settings → API

# Run import
./scripts/import_n8n_workflow.sh

# Or specify custom workflow file:
./scripts/import_n8n_workflow.sh path/to/workflow.json
```

### Option 2: Python Script (Advanced)

```bash
# Install dependencies (if needed)
pip install requests

# Set environment variables
export N8N_URL="http://localhost:5678"
export N8N_API_KEY="your-n8n-api-key"

# Run import
python scripts/import_n8n_workflow.py

# Or specify custom workflow file:
python scripts/import_n8n_workflow.py path/to/workflow.json
```

---

## Getting n8n API Key

1. Open n8n in browser
2. Go to: **Settings → API**
3. Click: **"Create API Key"**
4. Copy the key
5. Set as environment variable: `export N8N_API_KEY='n8n_api_...'`

---

## What the Scripts Do

1. **Validate** inputs (API key, workflow file)
2. **Load** workflow JSON
3. **POST** to n8n API endpoint: `/api/v1/workflows`
4. **Report** success or error with details
5. **Provide** next steps (set GH_PAT, activate)

---

## After Import

### Step 1: Set GitHub PAT in n8n

```bash
# In n8n UI:
# Settings → Variables → Environment Variables
# Add Variable:
#   Name: GH_PAT
#   Value: your_github_personal_access_token
```

### Step 2: Activate Workflow

- In n8n workflow editor
- Toggle "Active" (top right)

### Step 3: Test

```bash
gh issue create -R A-iCan/AiCan_2.0 \
  --title "Test: n8n Automation" \
  --body "Verify bridge working" \
  --label "auto:run"

# Check if autonomy loop triggered:
gh run list --workflow autonomy.yml --limit 1
```

---

## Troubleshooting

### "Cannot connect to n8n"

**Check**:
```bash
# Verify n8n is running
curl http://localhost:5678/healthz

# Or check custom URL
curl $N8N_URL/healthz
```

### "Invalid API key"

**Fix**:
1. Regenerate API key in n8n Settings → API
2. Update environment variable
3. Re-run script

### "Workflow already exists"

**Fix**:
```bash
# List existing workflows
curl -H "X-N8N-API-KEY: $N8N_API_KEY" \
  $N8N_URL/api/v1/workflows | jq '.data[] | {id, name}'

# Delete old version
curl -X DELETE \
  -H "X-N8N-API-KEY: $N8N_API_KEY" \
  $N8N_URL/api/v1/workflows/WORKFLOW_ID

# Re-run import script
```

---

## Manual Import (Fallback)

If scripts don't work, use manual UI import:

1. Open n8n → Workflows → Import from File
2. Select: `orchestrator/bridges/n8n_workflow_github_autonomy.json`
3. Click: Import

---

## Example: Complete End-to-End

```bash
# 1. Set environment
export N8N_URL="http://localhost:5678"
export N8N_API_KEY="n8n_api_1234567890abcdef"

# 2. Import workflow (choose one)
./scripts/import_n8n_workflow.sh
# OR
python scripts/import_n8n_workflow.py

# 3. Configure in n8n UI
# Settings → Variables → Add: GH_PAT = github_pat_XXX

# 4. Activate workflow
# (Must be done in UI - toggle "Active")

# 5. Test
gh issue create -R A-iCan/AiCan_2.0 \
  --title "Test n8n" \
  --body "Test" \
  --label "auto:run"

# 6. Verify
gh run list --workflow autonomy.yml --limit 1
```

---

**Authority**: Standard Operating Procedure v24.1  
**Status**: Automated import ready (bash + Python)

