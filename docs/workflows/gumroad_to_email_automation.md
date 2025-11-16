# Gumroad → Email Automation Workflow

## Purpose
Automated, on-brand follow-up email when Gumroad sale occurs.

## Job Schema

```json
{
  "job_id": "gumroad_sale_{sale_id}_{timestamp}",
  "job_type": "gumroad_sale_follow_up",
  "trigger": "GUMROAD_SALE",
  "priority": "high",
  "payload": {
    "sale_id": "ABC123",
    "customer_email": "customer@example.com",
    "product_id": "agent-core-api",
    "product_name": "AiCan Workflow Agent API",
    "price": "99.00",
    "currency": "USD",
    "sale_timestamp": "2025-11-16T10:00:00Z"
  },
  "workflow_config": {
    "template_type": "welcome_onboarding",
    "personalization_level": "high",
    "include_next_steps": true,
    "include_support_info": true
  }
}
```

## Agent Handoff Sequence

### Flow
```
Gumroad Webhook (api/webhooks/gumroad.ts)
         ↓
    [Vercel Edge Function validates signature]
         ↓
    POST to N8n Webhook URL
         ↓
N8n Workflow Node
         ↓
    [N8n HTTP Request] → POST /api/workflows/execute
         ↓
MasterOrchestratorTu (receives job)
         ↓
    delegates to → ProductAgent (determine offer context)
         ↓
    delegates to → GmailProductAgent (draft email)
         ↓
    delegates to → EmailAgent (send via Gmail API)
         ↓
    [SUCCESS] → Customer receives email within 60s
```

## N8n Integration Points

### 1. Webhook Node (Trigger)
- **URL**: `https://n8n.yourdomain.com/webhook/gumroad-sale`
- **Method**: POST
- **Authentication**: Header `X-N8N-Secret: {env.N8N_WEBHOOK_SECRET}`

### 2. HTTP Request Node (Call AiCan)
- **URL**: `http://localhost:8000/api/workflows/execute`
- **Method**: POST
- **Body**: Job schema (above)
- **Headers**:
  ```json
  {
    "Content-Type": "application/json",
    "X-Workflow-ID": "{{$node.Webhook.json.id}}"
  }
  ```

### 3. Response Node
- Log success/failure
- Store in N8n execution history for debugging

## Minimal Viable Implementation

### Step 1: Gumroad Webhook (Already Exists)
File: `api/webhooks/gumroad.ts:1`
- ✅ Signature verification implemented
- ✅ Event logging working
- **TODO**: Add N8n webhook POST after validation

### Step 2: N8n Workflow (Manual Setup)
1. Create new workflow in N8n UI
2. Add Webhook trigger node
3. Add HTTP Request node pointing to local AiCan API
4. Save and activate

### Step 3: AiCan API Endpoint (New)
File: `api/workflows/execute.py` (to create)
```python
@app.post("/api/workflows/execute")
async def execute_workflow(job: WorkflowJob):
    # Validate job schema
    # Route to MasterOrchestratorTu
    # Return execution ID
    pass
```

### Step 4: MasterOrchestratorTu Integration (Exists)
File: `aican/agents/master_orchestrator_tu.py:1`
- ✅ CEO-level task classification exists
- **TODO**: Add workflow job handler method

### Step 5: Agent Coordination
```python
# In MasterOrchestratorTu
def handle_gumroad_sale(self, job_payload):
    # 1. ProductAgent: Get offer context
    product_context = self.product_agent.get_product_info(
        job_payload['product_id']
    )

    # 2. GmailProductAgent: Draft email
    email_draft = self.gmail_product_agent.draft_follow_up(
        customer_email=job_payload['customer_email'],
        product=product_context,
        tone='professional_friendly'
    )

    # 3. EmailAgent: Send email
    result = self.email_agent.send(
        to=job_payload['customer_email'],
        subject=email_draft['subject'],
        body=email_draft['body']
    )

    return result
```

## Testing Strategy

### Phase 1: Manual Trigger Test
```bash
curl -X POST http://localhost:8000/api/workflows/execute \
  -H "Content-Type: application/json" \
  -d @test_gumroad_sale.json
```

### Phase 2: N8n Integration Test
1. Trigger N8n webhook manually
2. Verify HTTP request reaches AiCan API
3. Check email sent successfully

### Phase 3: End-to-End Test
1. Simulate Gumroad webhook POST
2. Verify entire flow executes
3. Confirm customer receives email

## Success Criteria
- ✅ Customer receives email within 60 seconds of purchase
- ✅ Email is personalized with product name, price
- ✅ Email includes next steps (login link, support contact)
- ✅ Zero manual intervention required
- ✅ All steps logged for debugging

## Infrastructure Requirements
- N8n instance (self-hosted or cloud)
- Gmail API credentials
- Anthropic API key
- Python environment with dependencies

## Revenue Impact
**Per customer:**
- Manual email: 5-10 minutes → $0 value add
- Automated email: 0 minutes → Can handle 1000+ sales/day

**Monetization:**
- Sell this as "$49/mo for automated customer onboarding"
- Target: Gumroad/Stripe sellers who want to automate follow-ups
