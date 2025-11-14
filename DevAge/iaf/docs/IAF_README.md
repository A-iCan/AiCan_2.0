# IAF (Integrated Automation Fabric) - MVP Documentation

**Version:** 1.0.0  
**Created:** 2025-10-25  
**Status:** Development (48-hour sprint)

---

## Overview

The Integrated Automation Fabric (IAF) is a stateful orchestration system for SMB automation, combining:
- **LangGraph** (stateful workflow orchestration)
- **n8n** (iPaaS for API integrations)
- **Claude AI** (Haiku for speed, Sonnet for quality)
- **FastAPI** (webhook server)

**Goal:** Enable 10/80/10 model (10% Human Creativity, 80% AI Grind, 10% Human Expertise)

---

## Architecture

```
┌─────────────┐      ┌─────────────┐      ┌─────────────┐
│   n8n       │─────▶│  FastAPI    │─────▶│ LangGraph   │
│  (Trigger)  │      │  (Webhook)  │      │ (Workflow)  │
└─────────────┘      └─────────────┘      └─────────────┘
                              │
                              ▼
                     ┌─────────────────┐
                     │  Claude AI      │
                     │  Haiku/Sonnet   │
                     └─────────────────┘
                              │
                              ▼
                     ┌─────────────────┐
                     │  n8n            │
                     │  (Execute)      │
                     └─────────────────┘
```

---

## Components

### 1. LangGraph Workflow (`iaf/workflows/gmail_auto_responder.py`)

**Purpose:** Process incoming emails with stateful workflow

**Nodes:**
- `analyze`: Sentiment analysis (Haiku - fast/cheap)
- `draft`: Response drafting (Sonnet - quality)
- `send`: Mark for auto-send (positive/neutral)
- `review`: Flag for human review (negative)

**Input:**
```python
{
  "from": "customer@example.com",
  "subject": "Product inquiry",
  "body": "Can you tell me about your services?"
}
```

**Output:**
```python
{
  "response": "Thank you for your interest! Our automation services...",
  "sentiment": "positive",
  "should_send": True,
  "status": "success"
}
```

### 2. FastAPI Webhook Server (`iaf/api/webhook_server.py`)

**Purpose:** Receive webhooks from n8n and route to LangGraph

**Endpoints:**
- `POST /webhook/email` - Process email via LangGraph
- `POST /webhook/test` - Test endpoint (echo payload)
- `GET /health` - Health check
- `GET /` - API info
- `GET /docs` - Auto-generated Swagger docs

**Start Server:**
```bash
cd /Users/nguythe/DevAge
python3 iaf/api/webhook_server.py

# Or in tmux (persistent)
tmux new-session -d -s iaf_webhook 'cd /Users/nguythe/DevAge && python3 iaf/api/webhook_server.py'
```

**Test:**
```bash
curl http://localhost:8080/health
curl http://localhost:8080/docs  # Swagger UI
```

### 3. Test Suite (`iaf/tests/test_iaf_simple.py`)

**Purpose:** Basic structure tests (no API calls required)

**Run Tests:**
```bash
cd /Users/nguythe/DevAge
python3 iaf/tests/test_iaf_simple.py
```

**Tests:**
1. Import validation
2. Workflow structure
3. Email handler callable
4. API server import
5. API endpoints
6. Mock email structure

---

## Installation

### Prerequisites
```bash
# Python 3.11+
python3 --version

# pip
pip --version
```

### Install Dependencies
```bash
cd /Users/nguythe/DevAge

# Core dependencies
pip install langgraph langchain-anthropic langchain-core

# API server
pip install fastapi uvicorn pydantic

# Optional (for n8n if self-hosted)
# docker pull n8nio/n8n
```

### Set Environment Variables
```bash
# Required
export ANTHROPIC_API_KEY="sk-ant-..."

# Optional
export IAF_PORT="8080"
```

---

## Quick Start

### Step 1: Test LangGraph Workflow
```bash
cd /Users/nguythe/DevAge
python3 iaf/workflows/gmail_auto_responder.py
```

**Expected:** 3 test emails processed with sentiment + responses

### Step 2: Run Simple Tests
```bash
python3 iaf/tests/test_iaf_simple.py
```

**Expected:** 6/6 tests passed

### Step 3: Start Webhook Server
```bash
python3 iaf/api/webhook_server.py
```

**Expected:**
```
IAF Webhook Server Starting
Port: 8080
Health: http://localhost:8080/health
```

### Step 4: Test Webhook (Terminal 2)
```bash
curl -X POST http://localhost:8080/webhook/email \
  -H "Content-Type: application/json" \
  -d '{
    "from": "test@example.com",
    "subject": "Test",
    "body": "Is this working?"
  }'
```

**Expected:**
```json
{
  "status": "success",
  "response": "Yes, this is working! ...",
  "sentiment": "neutral",
  "should_send": true,
  "processed_at": "2025-10-25T10:00:00Z"
}
```

---

## n8n Integration

### Setup n8n (Option 1: Docker)
```bash
docker run -d \
  --name n8n \
  -p 5678:5678 \
  -v ~/.n8n:/home/node/.n8n \
  --restart unless-stopped \
  n8nio/n8n

# Access: http://localhost:5678
```

### Setup n8n (Option 2: Cloud)
1. Sign up at https://n8n.io
2. Create workspace
3. Use cloud webhooks (no Docker needed)

### Create n8n Workflow

**Nodes:**
1. **Webhook Trigger** (Start)
   - URL: `/webhook/gmail-trigger`
   - Method: POST

2. **HTTP Request** (Call IAF)
   - URL: `http://localhost:8080/webhook/email`
   - Method: POST
   - Body: `{{ $json }}`

3. **Switch** (Decision)
   - If `{{ $json.should_send }}` == true → Send Email
   - Else → Notify for Review

4. **Gmail Node** (Auto-send)
   - To: `{{ $json.from }}`
   - Subject: `Re: {{ $json.subject }}`
   - Body: `{{ $json.response }}`

5. **Slack/Notify** (Review)
   - Message: "Email needs review: {{ $json.from }}"

**Save & Activate Workflow**

---

## Configuration

### Model Selection (Cost Optimization)

**Haiku** (Fast + Cheap):
- Sentiment analysis
- Simple classification
- High-frequency tasks
- Cost: $0.25/1M input tokens

**Sonnet** (Quality + Speed):
- Response drafting
- Content generation
- Complex reasoning
- Cost: $3.00/1M input tokens

**Opus** (Best Quality):
- Critical decisions only
- Not used in MVP
- Cost: $15.00/1M input tokens

### Modify in Code
```python
# In iaf/workflows/gmail_auto_responder.py

# Use Haiku for everything (cheapest)
llm_fast = ChatAnthropic(model="claude-3-haiku-20240307")
llm_quality = ChatAnthropic(model="claude-3-haiku-20240307")

# Use Sonnet for everything (best quality)
llm_fast = ChatAnthropic(model="claude-3-5-sonnet-20241022")
llm_quality = ChatAnthropic(model="claude-3-5-sonnet-20241022")
```

---

## Deployment

### Development (Local)
```bash
# Terminal 1: Webhook server
python3 iaf/api/webhook_server.py

# Terminal 2: n8n
docker start n8n  # or access cloud

# Terminal 3: Test
curl http://localhost:8080/health
```

### Production (tmux + systemd)

**tmux (Persistent Shell):**
```bash
# Start in tmux
tmux new-session -d -s iaf_webhook 'cd /Users/nguythe/DevAge && python3 iaf/api/webhook_server.py'

# Check status
tmux ls
tmux attach -t iaf_webhook  # Attach to view logs

# Stop
tmux kill-session -t iaf_webhook
```

**systemd (Auto-restart):**
```bash
# Create service file
sudo nano /etc/systemd/system/iaf-webhook.service

# Contents:
[Unit]
Description=IAF Webhook Server
After=network.target

[Service]
Type=simple
User=nguythe
WorkingDirectory=/Users/nguythe/DevAge
Environment="ANTHROPIC_API_KEY=sk-ant-..."
ExecStart=/usr/bin/python3 iaf/api/webhook_server.py
Restart=always

[Install]
WantedBy=multi-user.target

# Enable
sudo systemctl enable iaf-webhook
sudo systemctl start iaf-webhook
sudo systemctl status iaf-webhook
```

---

## Monitoring

### Health Check
```bash
# Manual
curl http://localhost:8080/health

# Automated (every 60s)
watch -n 60 curl -s http://localhost:8080/health
```

### Logs
```bash
# tmux logs
tmux attach -t iaf_webhook

# systemd logs
sudo journalctl -u iaf-webhook -f
```

### Metrics
- Request count
- Response time (p50, p95)
- Error rate
- Sentiment distribution
- Auto-send rate

*(Future: Integrate with Prometheus/Grafana)*

---

## Troubleshooting

### Issue: Import Error
```
ImportError: No module named 'langgraph'
```
**Fix:**
```bash
pip install langgraph langchain-anthropic
```

### Issue: API Key Error
```
AuthenticationError: Invalid API key
```
**Fix:**
```bash
export ANTHROPIC_API_KEY="sk-ant-..."
# Restart server
```

### Issue: Model Not Found (404)
```
model: claude-haiku-4.5 not found
```
**Fix:** Update to correct model name
```python
model="claude-3-haiku-20240307"  # NOT claude-haiku-4.5
```

### Issue: Port Already in Use
```
OSError: [Errno 48] Address already in use
```
**Fix:**
```bash
# Find process
lsof -i :8080
kill <PID>

# Or use different port
export IAF_PORT="8081"
```

---

## Roadmap

### Phase 1: MVP (48 Hours) ✅
- [x] LangGraph email workflow
- [x] FastAPI webhook server
- [x] Basic test suite
- [ ] n8n integration (pending CC deployment)

### Phase 2: Enhancement (7 Days)
- [ ] Redis state backend (persistence)
- [ ] Conversation history (multi-turn)
- [ ] More workflows (Slack, SMS, etc.)
- [ ] TAA validation (88/88 tests)

### Phase 3: Production (14 Days)
- [ ] Monitoring dashboard (Replit)
- [ ] Customer onboarding flow
- [ ] Billing integration (Gumroad)
- [ ] First SMB customer pilot

---

## Support

**Issues:** Report to CU via coordination/CU_LIVE_TRANSCRIPT.md  
**Documentation:** This file + code comments  
**API Docs:** http://localhost:8080/docs (when server running)

---

## License

Proprietary - AiCan Development Platform  
© 2025 All Rights Reserved

