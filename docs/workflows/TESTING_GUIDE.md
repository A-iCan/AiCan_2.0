# Gumroad → Email Automation Testing Guide

## Quick Start (5 Minutes)

### Step 1: Start the Workflow API (Terminal 1)

```bash
cd /home/user/AiCan_2.0
pip install fastapi uvicorn -q
python3 api/workflows/execute.py
```

Expected output:
```
╔══════════════════════════════════════════════════════════════╗
║  AiCan Workflow Execution API                                ║
║  Gumroad → Email Automation Bridge                          ║
╚══════════════════════════════════════════════════════════════╝

🚀 Starting server on http://localhost:8000
```

### Step 2: Test with Simulated Gumroad Sale (Terminal 2)

```bash
curl -X POST http://localhost:8000/api/workflows/execute \
  -H "Content-Type: application/json" \
  -d @test_gumroad_sale.json
```

Expected response:
```json
{
  "success": true,
  "job_id": "gumroad_sale_ABC123_1731736800",
  "execution_id": "exec_gumroad_sale_ABC123_1731736800_1731736801",
  "started_at": "2025-11-16T10:00:01Z",
  "message": "Workflow executed successfully",
  "details": {
    "product_context": { ... },
    "email_status": "simulated",
    "email_to": "test.customer@example.com",
    "log_file": "/home/user/AiCan_2.0/logs/workflows/exec_*.json"
  }
}
```

### Step 3: Verify Email Draft

```bash
# View the execution log
ls -lt logs/workflows/ | head -5

# Read the latest execution log
cat $(ls -t logs/workflows/*.json | head -1) | jq .
```

You should see:
- Product context from ProductAgent
- Email draft from GmailProductAgent
- Email send status from EmailAgent

## N8n Integration (Optional)

### Setup N8n (Docker)

```bash
docker run -d \
  --name n8n \
  -p 5678:5678 \
  -v ~/.n8n:/home/node/.n8n \
  n8nio/n8n
```

Access N8n at: http://localhost:5678

### Import Workflow

1. Open N8n UI
2. Click "Import from File"
3. Select `n8n_workflow_gumroad_to_email.json`
4. Click "Save"
5. Click "Activate"

### Get Webhook URL

1. Open the workflow
2. Click "Gumroad Webhook" node
3. Copy the webhook URL (e.g., `http://localhost:5678/webhook/gumroad-sale`)

### Update Gumroad Settings

1. Go to Gumroad → Settings → Advanced → Webhooks
2. Add webhook URL: `http://your-n8n-url/webhook/gumroad-sale`
3. Select events: "Sale"
4. Save

### Test N8n Workflow

```bash
# Simulate Gumroad webhook POST to N8n
curl -X POST http://localhost:5678/webhook/gumroad-sale \
  -H "Content-Type: application/json" \
  -d '{
    "id": "TEST123",
    "email": "customer@example.com",
    "product_id": "agent-core-api",
    "product_name": "AiCan Workflow Agent API",
    "price": "99.00",
    "currency": "USD"
  }'
```

## Real Gmail Integration (Production)

### Enable Gmail API

1. Go to Google Cloud Console
2. Create project "AiCan Email Automation"
3. Enable Gmail API
4. Create OAuth 2.0 credentials
5. Download `credentials.json`

### Store Credentials

```bash
mkdir -p /home/user/AiCan_2.0/config
mv ~/Downloads/credentials.json /home/user/AiCan_2.0/config/gmail_credentials.json
```

### Update Workflow API

In `api/workflows/execute.py`, replace the `# Step 3: Send email` section with:

```python
from aican.agents.email_agent import EmailAgent

email_agent = EmailAgent(
    credentials_path="/home/user/AiCan_2.0/config/gmail_credentials.json"
)

email_sent = email_agent.send(
    to=email_draft['to'],
    subject=email_draft['subject'],
    body=email_draft['body']
)
```

## Monitoring

### View Recent Executions

```bash
# List recent workflow executions
ls -lt logs/workflows/ | head -10

# Count total executions
ls logs/workflows/*.json | wc -l

# View execution details
jq . logs/workflows/exec_*.json
```

### Monitor API Logs

```bash
# Tail workflow API logs
tail -f logs/workflow_api.log

# Filter for errors
tail -f logs/workflow_api.log | grep ERROR
```

## Troubleshooting

### Issue: "Connection refused" on localhost:8000

**Solution:** Ensure the workflow API is running:
```bash
python3 api/workflows/execute.py
```

### Issue: "Missing required fields"

**Solution:** Verify test payload has all required fields:
```bash
cat test_gumroad_sale.json | jq '.payload | keys'
# Should include: customer_email, product_id, product_name, price
```

### Issue: N8n webhook not receiving data

**Solution:**
1. Check N8n is running: `docker ps | grep n8n`
2. Verify webhook URL: Click "Test URL" in N8n webhook node
3. Check Gumroad webhook logs in Gumroad dashboard

## Success Metrics

### What to Measure

1. **Latency**: Time from Gumroad sale → Email sent
   - Target: < 60 seconds
   - Measure: Check execution logs timestamps

2. **Success Rate**: Percentage of successful email sends
   - Target: > 95%
   - Measure: Count "success": true vs total executions

3. **Customer Response**: Replies to automated emails
   - Target: > 10% click-through on onboarding link
   - Measure: Track link clicks in email body

### Generate Report

```bash
python3 << 'EOF'
import json
import glob
from pathlib import Path
from datetime import datetime, timedelta

log_files = glob.glob("logs/workflows/*.json")
total = len(log_files)
success = 0
failed = 0
total_latency = 0

for f in log_files:
    with open(f) as file:
        data = json.load(file)
        if data.get('steps', {}).get('email_sent', {}).get('status'):
            success += 1
        else:
            failed += 1

print(f"""
📊 Workflow Execution Report
════════════════════════════════════
Total Executions:     {total}
Successful:           {success} ({success/total*100:.1f}%)
Failed:               {failed} ({failed/total*100:.1f}%)

Status: {'✅ Production Ready' if success/total > 0.95 else '⚠️ Needs Improvement'}
""")
EOF
```

## Next Steps

Once this workflow is tested and working:

1. ✅ **Week 1**: Get 10 beta testers using it
2. ✅ **Week 2**: Charge $49/mo for automated follow-ups
3. ✅ **Week 3**: Add product recommendation logic (upsells)
4. ✅ **Week 4**: Scale to 100+ customers

**Remember**: Ship working features, not perfect architecture.
