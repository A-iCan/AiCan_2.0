# Google Jules Orchestrator - Deployment Guide

**Purpose:** Integrate Google Jules API with AiCan's agent architecture (H59/H60/H61), financial guardrails, and Team Bus coordination.

## Architecture Overview

```
GitHub Issues                         Google Cloud Platform
     ↓                                        ↓
jules/H59/H60/H61 labels          Google Jules Orchestrator
     ↓                              (Cloud Run Service)
     ├─→ Jules API                          ↓
     │   (Google Cloud VMs)         ┌───────┴────────┐
     │                              ↓                ↓
     ├─→ H59 Product Agent    Financial         Team Bus
     ├─→ H60 Sales Agent      Guardrails        (#216)
     └─→ H61 Lead Scoring     ($0.15/task)
```

## Key Features

✅ **Google Jules API Integration** - Real Jules (not the old custom bot)
✅ **Financial Guardrails** - $0.15/task, 40% margin floor
✅ **AiCan Agent Coordination** - H59/H60/H61 integration
✅ **Team Bus Integration** - Issue #216 as SSOT
✅ **AiDSM Phase Tracking** - H→E→X→V→S→P→R lifecycle
✅ **Subscription Token Model** - Predictable unit economics

## Prerequisites

### 1. GCP Project Setup
```bash
export PROJECT_ID="gen-lang-client-0749691400"
export REGION="us-central1"
```

### 2. Required Secrets in GCP Secret Manager

Create these secrets:

```bash
# GitHub Personal Access Token
echo "ghp_YOUR_TOKEN" | gcloud secrets create GH_TOKEN \
  --project=$PROJECT_ID \
  --data-file=-

# Google Jules API Key (from Jules dashboard)
echo "YOUR_JULES_API_KEY" | gcloud secrets create JULES_API_KEY \
  --project=$PROJECT_ID \
  --data-file=-
```

**Jules API Key:** Get from https://jules.google or your Google Cloud Console.

### 3. Enable APIs

```bash
gcloud services enable \
  cloudbuild.googleapis.com \
  run.googleapis.com \
  secretmanager.googleapis.com \
  --project=$PROJECT_ID
```

## Deployment

### Option 1: Cloud Build (Recommended)

```bash
# From repository root
cd ~/AiCan_2.0

# Build and deploy
gcloud builds submit \
  --project=$PROJECT_ID \
  --config=google-jules-orchestrator/cloudbuild-jules-orchestrator.yaml \
  --region=$REGION

# Check deployment
gcloud run services describe google-jules-orchestrator \
  --region=$REGION \
  --project=$PROJECT_ID \
  --format='value(status.url)'
```

### Option 2: Manual Deployment

```bash
# Build Docker image
docker build \
  -f google-jules-orchestrator/Dockerfile \
  -t gcr.io/$PROJECT_ID/google-jules-orchestrator:latest \
  .

# Push to GCR
docker push gcr.io/$PROJECT_ID/google-jules-orchestrator:latest

# Deploy to Cloud Run
gcloud run deploy google-jules-orchestrator \
  --image=gcr.io/$PROJECT_ID/google-jules-orchestrator:latest \
  --region=$REGION \
  --platform=managed \
  --allow-unauthenticated \
  --port=8080 \
  --memory=2Gi \
  --cpu=1 \
  --min-instances=1 \
  --max-instances=5 \
  --set-env-vars=GCP_PROJECT_ID=$PROJECT_ID,TEAM_BUS_ISSUE=525 \
  --update-secrets=GH_TOKEN=GH_TOKEN:latest,JULES_API_KEY=JULES_API_KEY:latest
```

## Usage

### 1. Create a Jules Task (GitHub Issue)

Create an issue with:
- **Label:** `jules` or `H59` or `H60` or `H61`
- **Title:** Clear task description
- **Body:** Detailed requirements

**Example:**
```markdown
## Task: Implement Product Offer Generation for SaaS Company

### Hypothesis
H59 - Product Agent for automated offer generation

### Requirements
- Generate multi-tiered pricing offers
- Include business case and ROI analysis
- Respect $0.50 cost guardrail
- Achieve ≥99.8% accuracy

### Input Data
\`\`\`json
{
  "lead_id": "lead-123",
  "industry": "SaaS",
  "company_size": "50-200",
  "pain_points": ["manual proposals", "slow turnaround"],
  "budget_range": 50000
}
\`\`\`

### Success Criteria
- Offer generated in <10 seconds
- Cost < $0.50
- Quality score ≥ 0.85
```

### 2. Orchestrator Automatically Processes

The orchestrator runs every 5 minutes and:
1. Scans for issues with Jules/AiCan labels
2. Checks financial guardrails
3. Creates Jules session via API
4. Monitors execution
5. Posts updates to Team Bus (#216)

### 3. Manual Trigger (Optional)

```bash
# Get service URL
SERVICE_URL=$(gcloud run services describe google-jules-orchestrator \
  --region=$REGION \
  --format='value(status.url)')

# Trigger orchestration cycle
curl -X POST $SERVICE_URL/trigger

# Process specific issue
curl -X POST $SERVICE_URL/execute-task/123

# Check status
curl $SERVICE_URL/status

# View financial status
curl $SERVICE_URL/financial-status
```

## Monitoring

### Health Check

```bash
curl https://google-jules-orchestrator-[HASH].run.app/health
```

**Expected Response:**
```json
{
  "status": "healthy",
  "timestamp": "2025-11-15T23:30:00Z",
  "repo": "A-iCan/AiCan_2.0",
  "team_bus_issue": 216,
  "jules_api_configured": true,
  "github_connected": true,
  "guardrails_enabled": true,
  "financial_health": {
    "subscription_token": {
      "balance": 8500000,
      "utilization_pct": 15.0,
      "status": "active"
    }
  }
}
```

### Logs

```bash
# View real-time logs
gcloud logging tail \
  "resource.type=cloud_run_revision AND resource.labels.service_name=google-jules-orchestrator" \
  --project=$PROJECT_ID

# Search for errors
gcloud logging read \
  "resource.type=cloud_run_revision AND resource.labels.service_name=google-jules-orchestrator AND severity>=ERROR" \
  --limit=50 \
  --project=$PROJECT_ID
```

### Team Bus Updates

All orchestrator activity is posted to Issue #216:
<<<<<<< HEAD
https://github.com/A-iCan/AiCan_2.0/issues/216
=======
https://github.com/A-iCan/AiCan_2.0/issues/525
>>>>>>> 5f5af4b36 (feat(P0/BXS): Python agent integration, dependency hardening, and deployment docs)

## Cloud Workflows Integration (Advanced)

For complex multi-step orchestrations:

### Deploy Workflow

```bash
gcloud workflows deploy jules-aican-orchestrator \
  --source=google-jules-orchestrator/jules-aican-workflow.yaml \
  --location=$REGION \
  --service-account=workflows-sa@$PROJECT_ID.iam.gserviceaccount.com \
  --project=$PROJECT_ID
```

### Execute Workflow

```bash
# Execute with specific issue
gcloud workflows execute jules-aican-orchestrator \
  --location=$REGION \
  --data='{"issue_number": 123}' \
  --project=$PROJECT_ID

# View execution
gcloud workflows executions list jules-aican-orchestrator \
  --location=$REGION \
  --limit=5 \
  --project=$PROJECT_ID
```

## Financial Guardrails

### Configuration

Guardrails are configured in `DevAge/orchestrator/financial_guardrails.py`:

```python
{
  "max_cost_per_task_usd": 0.15,
  "margin_floor_pct": 40.0,
  "subscription_token": {
    "balance": 8500000,
    "monthly_allocation": 10000000,
    "tier": "enterprise"
  }
}
```

### Cost Tracking

View current financial status:

```bash
curl $SERVICE_URL/financial-status | jq
```

## Troubleshooting

### Orchestrator Not Processing Tasks

**Check service:**
```bash
gcloud run services describe google-jules-orchestrator --region=$REGION
```

**View logs:**
```bash
gcloud logging read \
  "resource.labels.service_name=google-jules-orchestrator" \
  --limit=20
```

**Manual trigger:**
```bash
curl -X POST $SERVICE_URL/trigger
```

### Jules API Errors

**Verify API key:**
```bash
gcloud secrets versions access latest --secret=JULES_API_KEY
```

**Check Jules quota:**
- Visit https://jules.google/dashboard
- Verify task allocation (300/day for Ultra)

### Financial Guardrail Blocks

If tasks are blocked:
1. Check subscription token balance
2. Review Team Bus (#216) for escalation messages
3. Check `/financial-status` endpoint

**Example block:**
```
🚫 Task H59-123-xxx blocked by financial guardrails
Reason: Insufficient ST balance (500,000 tokens available, 1,000,000 required)
```

### GitHub Connection Issues

**Verify token:**
```bash
gcloud secrets versions access latest --secret=GH_TOKEN | gh auth login --with-token
gh auth status
```

## Configuration

### Environment Variables

```yaml
GCP_PROJECT_ID: gen-lang-client-0749691400
TEAM_BUS_ISSUE: 216
PORT: 8080
```

### Secrets (GCP Secret Manager)

- `GH_TOKEN` - GitHub PAT with repo permissions
- `JULES_API_KEY` - Google Jules API key

### Task Labels

Use these labels to route tasks:
- `jules` - Google Jules (general coding)
- `aican-agent` - AiCan Automation Bot (Claude-powered)
- `H59` - Product Agent
- `H60` - Sales Pricing Agent
- `H61` - Lead Scoring Agent

## Cost Optimization

- **Min instances:** 1 (ensures continuous operation)
- **Max instances:** 5 (handles burst traffic)
- **CPU:** 1 vCPU
- **Memory:** 2 GiB
- **Estimated cost:** ~$20-30/month (1 min instance + usage)

**Jules API costs:**
- Subscription token model (prepaid)
- $0.15 per task (fixed, enforced by guardrails)
- 10M tokens/month (enterprise tier)

## Security

- ✅ Secrets in GCP Secret Manager
- ✅ No secrets in code or environment
- ✅ Cloud Run IAM authentication
- ✅ HTTPS only
- ✅ Audit logs enabled

## Next Steps

1. **Deploy orchestrator** (see Deployment section)
2. **Create AGENTS.md** in repo root (already done)
3. **Create test issue** with `jules` label
4. **Monitor Team Bus** (#216) for updates
5. **Review financial status** after first task

## Support

- **Team Bus:** Issue #216
- **Documentation:** See `AGENTS.md` in repo root
- **Cloud Run Logs:** `gcloud logging tail`
- **Financial Guardrails:** `DevAge/orchestrator/financial_guardrails.py`

## Related Components

- **AiCan Automation Bot:** `aican-automation-bot/` (Claude-powered, not Google Jules)
- **Financial Guardrails:** `DevAge/orchestrator/financial_guardrails.py`
- **H59 Product Agent:** `aican/agents/product_agent_h59.py`
- **Team Bus Protocol:** `.claude/commands/bus.md`
- **AGENTS.md:** Configuration for all agents
