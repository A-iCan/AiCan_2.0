# API-First Automation Setup Guide

**Version:** 2.0  
**Date:** 2025-11-05  
**SOP Compliance:** v24.0  
**Strategy:** API-First (PAYG) for agent automation, subscriptions for human UI only

---

## Executive Summary

This guide implements the **Ten-Eighty-Ten mandate** (10% Human Creativity, 80% AI Grind, 10% Human Expertise) by shifting from seat-based subscriptions to API-first automation. This enables:

- **Scalable automation** without seat limitations
- **Cost predictability** via quota management and budget guards
- **Resilience** through ordered fallbacks across providers
- **Zero manual orchestration** via CI-driven workflows

---

## Architecture Overview

### Before (Subscription-First)
```
Agent Task → Subscription Seat (Jules/Gemini Ultra/Claude Max) → Manual Review
```
**Problem:** Seats limited, manual triggers required, not scalable

### After (API-First)
```
Agent Task → Central Router → API (Gemini/Anthropic/OpenAI) → CI Crucible → Automated Validation
```
**Benefit:** Unlimited scale, automated flow, predictable costs

---

## Components

### 1. Central Router (`aican/orchestration/central_router.py`)
Routes tasks to appropriate API based on:
- Task type (strategy, code, critical P0)
- Quota availability
- Cost optimization
- Provider fallbacks

### 2. Quota Manager (`aican/services/quota_manager.py`)
- Redis-backed daily quotas
- Fail-open logic (continues if Redis unavailable)
- Atomic increment operations
- Per-provider limits

### 3. Budget Guard (`.github/workflows/budget_guard.yml`)
- Hourly monitoring
- 80% threshold alerts
- Telemetry rollup
- Spend dashboard integration

### 4. API Adapters (`orchestrator/adapters/`)
- `gemini_api.py` - Google Generative AI
- `anthropic_api.py` - Anthropic Claude API
- `openai_api.py` - OpenAI API

---

## Setup Instructions

### Step 1: Install Dependencies

```bash
# Python packages
pip install google-generativeai anthropic openai redis

# Optional: CLI tools for local development
# macOS
brew install gh jq redis

# Ubuntu
sudo apt-get update && sudo apt-get install -y gh jq redis-server
```

### Step 2: Set GitHub Secrets

Required secrets (set in repository settings):

```bash
# Using GitHub CLI (recommended)
gh secret set GEMINI_API_KEY --body "YOUR_ACTUAL_KEY"
gh secret set ANTHROPIC_API_KEY --body "YOUR_ACTUAL_KEY"
gh secret set OPENAI_API_KEY --body "YOUR_ACTUAL_KEY"

# Budget limits (optional but recommended)
gh secret set DAILY_BUDGET_USD --body "25"
gh secret set DAILY_JULES_LIMIT --body "300"
gh secret set DAILY_GEMINI_LIMIT --body "50"
gh secret set DAILY_ANTHROPIC_LIMIT --body "2000"
```

### Step 3: Configure Local Environment

Copy and customize the environment file:

```bash
cp .env.example .env

# Edit .env and set:
# - GEMINI_API_KEY
# - ANTHROPIC_API_KEY
# - OPENAI_API_KEY
# - REDIS_HOST (if not localhost)
```

### Step 4: Start Redis (Local Development)

```bash
# macOS
brew services start redis

# Ubuntu
sudo systemctl start redis-server

# Docker (alternative)
docker run -d -p 6379:6379 redis:alpine
```

### Step 5: Run Smoke Tests

```bash
python scripts/api_smoke_tests.py
```

Expected output:
```
============================================================
API Smoke Tests - API-First Automation
============================================================

Testing Gemini API...
  ✅ Gemini: pong

Testing Anthropic API...
  ✅ Anthropic: pong

Testing OpenAI API...
  ✅ OpenAI: pong

============================================================
Results: 3/3 tests passed
============================================================

✅ All API smoke tests PASSED
```

---

## Routing Policy

The router uses ordered fallbacks for resilience:

### Strategy & Research
1. **Primary:** Gemini API (gemini-1.5-pro-latest)
2. **Fallback:** Anthropic API (claude-3-5-haiku-latest)

### Code Operations
1. **Primary:** Anthropic API (claude-3-5-haiku-latest)
2. **Fallback:** OpenAI API (gpt-4o-mini)

### Critical P0 Decisions
1. **Primary:** Anthropic API (claude-3-5-sonnet-latest)
2. **Fallback:** OpenAI API (gpt-4o)

### Default
1. **Primary:** Anthropic API (claude-3-5-haiku-latest)
2. **Fallback:** Gemini API (gemini-1.5-pro-latest)

Policy configuration: `aican/orchestration/policy.json`

---

## Quota Management

### Daily Limits

| Resource | Limit | Type |
|----------|-------|------|
| `gemini_api_calls` | 5000 | API calls |
| `anthropic_api_calls` | 5000 | API calls |
| `openai_api_calls` | 5000 | API calls |
| Daily budget | $25 USD | Spending |

### Alert Thresholds

- **Warning:** 80% of quota
- **Critical:** 90% of quota
- **Emergency:** 95% of quota

Quotas reset daily at midnight UTC.

---

## Budget Monitoring

The Budget Guard workflow runs hourly and:

1. Queries Redis for current usage
2. Compares against daily budget
3. Alerts via GitHub Actions if >80%
4. Posts telemetry to dashboard

View workflow: `.github/workflows/budget_guard.yml`

---

## Usage Examples

### Python API Calls

```python
# Gemini API
from orchestrator.adapters.gemini_api import ask
response = ask("Explain quantum computing in one sentence")

# Anthropic API
from orchestrator.adapters.anthropic_api import ask
response = ask("Review this code for bugs", model="claude-3-5-sonnet-latest")

# OpenAI API
from orchestrator.adapters.openai_api import ask
response = ask("Generate test cases for this function")
```

### Central Router

```python
from aican.orchestration.central_router import CentralRouter

router = CentralRouter()

task = {
    "type": "code_operation",
    "priority": "P1",
    "correlation_id": "task-12345"
}

route = router.route_task(task)
# Returns: {"service": "anthropic_api", "mode": "haiku", ...}
```

---

## Troubleshooting

### API Key Issues

**Problem:** `ValueError: GEMINI_API_KEY not provided`

**Solution:**
1. Check environment variable is set: `echo $GEMINI_API_KEY`
2. Verify API key is valid (test in provider console)
3. For GitHub Actions, ensure secret is set in repository settings

### Quota Exceeded

**Problem:** `Quota EXCEEDED for gemini_api_calls`

**Solution:**
1. Wait for daily reset (midnight UTC)
2. Use fallback provider manually
3. Increase quota limit in `aican/services/quota_manager.py`

### Redis Connection Failed

**Problem:** `Redis connection failed: Connection refused`

**Solution:**
- Quota enforcement **fails open** (allows requests)
- Fix Redis connection for production use
- Check Redis is running: `redis-cli ping` (should return `PONG`)

---

## Migration Checklist

- [x] Update `quota_manager.py` with API quotas
- [x] Update `central_router.py` with API-first policy
- [x] Create `budget_guard.yml` workflow
- [x] Update `quotas.yml` with API limits
- [x] Create API adapter modules
- [x] Create smoke test scripts
- [x] Update `.env.example` with API keys
- [x] Document the API-first shift
- [ ] Set GitHub Actions secrets (requires manual action)
- [ ] Run smoke tests with real API keys
- [ ] Trigger hypothesis generator via API
- [ ] Review validation:PASS PRs in CI

---

## Next Steps

1. **Set API keys** in GitHub repository secrets
2. **Run smoke tests** to verify connectivity
3. **Deploy Budget Guard** workflow (automatic on merge)
4. **Migrate workloads** from subscription seats to APIs
5. **Monitor spend** via Budget Guard alerts
6. **Review CI results** and approve validation:PASS PRs

---

## References

- **SOP v24.0:** `/SOP_V24.md`
- **Policy Config:** `aican/orchestration/policy.json`
- **Quota Config:** `aican/services/quotas.yml`
- **Central Router:** `aican/orchestration/central_router.py`
- **Smoke Tests:** `scripts/api_smoke_tests.py`

---

**Success Metric:** 80% AI Grind achieved when agents autonomously execute tasks via APIs with minimal human intervention (approve validation:PASS PRs only).
