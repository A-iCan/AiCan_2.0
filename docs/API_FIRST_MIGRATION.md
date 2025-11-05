# API-First Automation Migration Guide

**Version:** 2.0  
**Date:** 2025-11-05  
**SOP Reference:** v24.1

## Overview

This document describes the transition from seat-based subscriptions to API-first automation, enabling the **Ten–Eighty–Ten mandate** (10% Human Creativity, 80% Artificial Intelligence Grind, 10% Human Expertise).

## What Changed

### Before (Subscription-First)
- **Strategy & Research**: Gemini Ultra (subscription) → Metered Gemini (fallback)
- **Code Operations**: Jules Executor (subscription) → Metered Anthropic (fallback)
- **Critical Decisions**: Metered Anthropic Opus
- **Human involvement**: High - manual triggers for most operations

### After (API-First)
- **Strategy & Research**: Gemini API → Anthropic API (fallback)
- **Code Operations**: Anthropic API → OpenAI API (fallback)
- **Critical Decisions**: Anthropic API (Sonnet)
- **Human involvement**: Low - automated workflows with validation gates

## Core Principles

### KEEP
- Jules AUTO_CREATE_PR capability (as code applier, not thinking engine)
- CI "Crucible" validation gates
- Scientific Method (Hypothesize → Test → Validate/Prune)

### INTEGRATE
- Pay-As-You-Go API Keys:
  - Google Generative AI (Gemini) API
  - Anthropic API
  - OpenAI API
- Central Router with API-first policy
- Quota Manager for API calls (daily caps)
- Telemetry for cost/latency tracking
- Budget Guard CI workflow (hourly monitoring)

### OMIT
- Over-reliance on seat subscriptions for automation
- Manual orchestration for agent tasks

## Setup Instructions

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

Required packages:
- `google-generativeai>=0.8.0`
- `anthropic>=0.25.0`
- `openai>=1.0`
- `redis>=5.0.0`

### 2. Configure API Keys

Set the following secrets in your GitHub repository:

```bash
gh secret set GEMINI_API_KEY --body "your-gemini-api-key"
gh secret set ANTHROPIC_API_KEY --body "your-anthropic-api-key"
gh secret set OPENAI_API_KEY --body "your-openai-api-key"
```

Optional budget guards:

```bash
gh secret set DAILY_BUDGET_USD --body "25"
gh secret set DAILY_JULES_LIMIT --body "300"
gh secret set DAILY_GEMINI_LIMIT --body "50"
gh secret set DAILY_ANTHROPIC_LIMIT --body "2000"
```

### 3. Configure Redis (for quota management)

Local development:
```bash
# macOS
brew install redis
brew services start redis

# Ubuntu
sudo apt-get install redis-server
sudo systemctl start redis
```

Production: Set `REDIS_HOST` environment variable to your Redis instance.

### 4. Verify API Access

Run the smoke tests:

```bash
# Gemini API
export GEMINI_API_KEY="your-key"
python3 -c "
import google.generativeai as genai
genai.configure(api_key='$GEMINI_API_KEY')
model = genai.GenerativeModel('gemini-1.5-pro-latest')
r = model.generate_content('Reply pong only.')
print('Gemini:', r.text.strip())
"

# Anthropic API
export ANTHROPIC_API_KEY="your-key"
python3 -c "
from anthropic import Anthropic
c = Anthropic(api_key='$ANTHROPIC_API_KEY')
m = c.messages.create(
    model='claude-3-5-haiku-latest',
    max_tokens=20,
    messages=[{'role':'user','content':'Reply pong only.'}]
)
print('Anthropic:', m.content[0].text.strip())
"

# OpenAI API
export OPENAI_API_KEY="your-key"
python3 -c "
from openai import OpenAI
client = OpenAI()
r = client.chat.completions.create(
    model='gpt-4o-mini',
    messages=[{'role':'user','content':'Reply pong only.'}]
)
print('OpenAI:', r.choices[0].message.content.strip())
"
```

## Configuration Files

### Central Router Policy
Location: `aican/orchestration/central_router.py` (hardcoded)  
Reference: `aican/orchestration/policy.example.json`

Defines routing rules:
- **strategy_and_research**: Gemini API (primary) → Anthropic API (fallback)
- **code_operation**: Anthropic API (primary) → OpenAI API (fallback)
- **critical_decision_p0**: Anthropic API (Sonnet)

The policy is embedded in the `_load_routing_policy()` method for simplicity and performance. See `policy.example.json` for the configuration structure.

### Quota Manager
Location: `aican/services/quota_manager.py`

Daily limits:
- `gemini_api_calls`: 5000
- `anthropic_api_calls`: 5000
- `openai_api_calls`: 5000

### Budget Guard Workflow
Location: `.github/workflows/budget_guard.yml`

Runs hourly to check:
- Daily budget usage ($ USD)
- API quota consumption
- Alert thresholds: 80% (warning), 90% (critical), 95% (emergency)

## Usage

### Routing a Task

```python
from aican.orchestration.central_router import CentralRouter

router = CentralRouter()
task = {
    "type": "code_operation",
    "correlation_id": "task-123",
    "priority": "P1"
}

route = router.route_task(task)
print(f"Routed to: {route['service']}")
```

### Checking Quotas

```python
from aican.services.quota_manager import QuotaManager

qm = QuotaManager()
if qm.check_and_increment("gemini_api_calls"):
    # Proceed with API call
    pass
else:
    # Quota exceeded
    pass
```

## Monitoring

### Budget Alerts

The Budget Guard workflow runs hourly and will:
- Log budget usage percentage
- Issue warnings at 80% usage
- Issue critical alerts at 90% usage
- Fail the workflow at 95% usage (emergency)

### Telemetry

All routed tasks log telemetry events:
- Task type
- Service used (primary/fallback)
- Cost tier
- Correlation ID

## Risk Mitigations

1. **Cost run-ups**: Redis-backed daily quotas + budget alarms
2. **Provider rate limits**: Ordered fallbacks with concurrency caps
3. **Security**: API keys only in GitHub secrets and local `.env`
4. **Seat features**: Keep one seat per provider for human supervision

## Support

For issues or questions:
- Check bus messages in `bus/message_bus.jsonl`
- Review telemetry logs
- Post to Issue #216 with `correlation_id`

## References

- SOP v24.1: Standard Operating Procedures
- KASD Framework: Know → Assess → Strategize → Delegate
- H0M: Hypothesis-Outcome-Measurement
- KIO: Keep / Integrate / Omit
