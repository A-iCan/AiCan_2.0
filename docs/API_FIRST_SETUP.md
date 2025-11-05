# API-First Automation Setup Guide

This document describes the API-first automation architecture implemented in AiCan 2.0 as part of SOP v24.1.

## Overview

The system has been transitioned from seat-based subscriptions to API-first automation to achieve the **80% Artificial Intelligence Grind** target while maintaining cost predictability and scalability.

### Keep / Integrate / Omit (KIO) Framework

#### KEEP
- **Ten-Eighty-Ten mandate** (10% Human Creativity, 80% AI Grind, 10% Human Expertise)
- **AiCan Develop Scientific Method** (Hypothesize → Test → Validate/Prune)
- **Jules auto-PR capability** (as a code applier, not thinking engine)
- **CI Crucible gates** for objective validation

#### INTEGRATE
- **Pay-As-You-Go API Keys** for:
  - Google Generative AI (Gemini) API
  - Anthropic (Claude) API
  - OpenAI (GPT) API
- **Central Router** with API-first policy
- **Quota Manager** with daily API call limits
- **Budget Guard** CI workflow for spend monitoring
- **Telemetry** for cost and latency tracking

#### OMIT
- **Over-reliance on seat subscriptions** for automation (seats are for humans)
- **Manual orchestration** (agents should operate autonomously)

## Architecture

### Central Router (`aican/orchestration/central_router.py`)

The Central Router implements API-first routing with ordered fallbacks:

- **Strategy & Research**: Gemini API → Anthropic API
- **Code Operations**: Anthropic API → OpenAI API
- **Critical P0 Decisions**: Anthropic API (Opus)
- **Default**: Anthropic API (Haiku)

Configuration is defined in `aican/orchestration/policy.json`.

### Quota Manager (`aican/services/quota_manager.py`)

Daily quota limits (reset at midnight UTC):
- `gemini_api_calls`: 5,000 calls/day
- `anthropic_api_calls`: 5,000 calls/day
- `openai_api_calls`: 5,000 calls/day
- `jules_tasks`: 300 tasks/day (seat - human UI only)
- `opus_emergency`: 5 calls/day (high-cost guard)

The Quota Manager implements **FAIL OPEN** logic: if Redis is unavailable, requests are allowed (logged as warnings).

### Budget Guard (`.github/workflows/budget_guard.yml`)

Runs hourly to monitor API spending:
- Tracks estimated USD spend against `DAILY_BUDGET_USD` (default: $25)
- Creates GitHub issues when budget exceeds 80%
- Logs telemetry to `bus/telemetry.jsonl`

## Setup Instructions

### 1. Set GitHub Secrets

Configure the following secrets in your repository settings:

```bash
gh secret set GEMINI_API_KEY --body "YOUR_GEMINI_API_KEY"
gh secret set ANTHROPIC_API_KEY --body "YOUR_ANTHROPIC_API_KEY"
gh secret set OPENAI_API_KEY --body "YOUR_OPENAI_API_KEY"

# Optional: Configure budget limits
gh secret set DAILY_BUDGET_USD --body "25"
gh secret set DAILY_GEMINI_LIMIT --body "5000"
gh secret set DAILY_ANTHROPIC_LIMIT --body "5000"
gh secret set DAILY_OPENAI_LIMIT --body "5000"
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

Key libraries:
- `google-generativeai>=0.3.0`
- `anthropic>=0.25.0`
- `openai>=1.0`
- `redis>=5.0.0`

### 3. Local Development Setup

Copy `.env.example` to `.env` and configure:

```bash
cp .env.example .env
```

Edit `.env` with your API keys:
```bash
GEMINI_API_KEY="your_key_here"
ANTHROPIC_API_KEY="your_key_here"
OPENAI_API_KEY="your_key_here"
DAILY_BUDGET_USD="25"
```

### 4. Run API Smoke Tests

Test connectivity to all three APIs:

```bash
# Test all APIs
./scripts/api_smoke_tests/run_all_tests.sh

# Or test individually
python3 scripts/api_smoke_tests/test_gemini.py
python3 scripts/api_smoke_tests/test_anthropic.py
python3 scripts/api_smoke_tests/test_openai.py
```

Expected output:
```
✅ Gemini API: pong
✅ Anthropic API: pong
✅ OpenAI API: pong
```

## Cost Management

### Budget Guardrails

The system enforces multiple layers of cost control:

1. **Quota Limits**: Daily caps on API calls per provider
2. **Budget Monitoring**: Hourly checks against daily USD budget
3. **Service Prioritization**: Ordered fallbacks (cheaper services first)
4. **Model Selection**: Uses cost-effective models (Haiku, GPT-4o-mini) by default

### Estimated Costs (Approximations)

- **Gemini API**: ~$0.001/request
- **Anthropic Haiku**: ~$0.001/request
- **Anthropic Sonnet**: ~$0.003/request
- **Anthropic Opus**: ~$0.015/request (emergency only)
- **OpenAI GPT-4o-mini**: ~$0.002/request

With default quotas (5,000 calls/day per provider), maximum daily spend is ~$40 if all quotas are exhausted. The budget guard will alert at 80% of configured limit.

## Telemetry

All API usage is logged to `bus/telemetry.jsonl` for analysis:

```json
{
  "event": "budget_guard",
  "timestamp": "2025-11-05T10:00:00Z",
  "budget": {
    "limit_usd": 25,
    "used_usd": 12.5,
    "percent": 50
  },
  "api_usage": {
    "gemini": {"used": 1000, "limit": 5000},
    "anthropic": {"used": 2000, "limit": 5000},
    "openai": {"used": 500, "limit": 5000}
  }
}
```

## Security

### Best Practices

1. **Never commit API keys** to version control
2. **Use GitHub Secrets** for CI/CD workflows
3. **Use `.env` files** for local development (already in `.gitignore`)
4. **Rotate keys monthly** as a security hygiene practice
5. **Monitor usage alerts** for anomalous spending patterns

### Key Storage Hierarchy

- **Production**: GitHub Actions secrets
- **Development**: `.env` file (local only)
- **Never**: Hardcoded in source code

## Migration from Seat-Based Subscriptions

### What Changed

| Component | Before (Seat-Based) | After (API-First) |
|-----------|---------------------|-------------------|
| Strategy & Research | Google Ultra OAuth (seat) | Gemini API (PAYG) |
| Code Operations | Jules Executor (seat) | Anthropic API (PAYG) |
| Primary Cost Model | Fixed subscription cost | Variable (metered) cost |
| Quota Enforcement | Soft limits | Hard daily limits |
| Budget Visibility | Manual tracking | Automated hourly monitoring |

### What Stayed the Same

- Jules auto-PR capability (still available as code applier)
- Central Router architecture
- Quota Manager (extended with API quotas)
- Telemetry Service
- CI validation gates

### Human Seat Usage

Keep **exactly one seat per provider** for:
- Human supervision and review
- Manual testing and debugging
- UI-based workflows that require human-in-the-loop

All **automated agent workloads** use APIs.

## Troubleshooting

### API Connection Issues

If smoke tests fail:

1. **Check API key validity**
   ```bash
   echo $GEMINI_API_KEY | wc -c  # Should be > 10
   ```

2. **Verify library installation**
   ```bash
   pip list | grep -E "(google-generativeai|anthropic|openai)"
   ```

3. **Check network connectivity**
   ```bash
   curl -I https://generativelanguage.googleapis.com
   ```

### Quota Exceeded

If you hit quota limits:

1. **Check current usage** in `.github/agent_state/quotas/`
2. **Increase limits** via GitHub secrets (if budget allows)
3. **Wait for daily reset** at midnight UTC
4. **Optimize task prioritization** to reduce call volume

### Budget Alerts

If you receive budget alerts:

1. **Review telemetry logs** in `bus/telemetry.jsonl`
2. **Identify high-cost operations** (e.g., Opus calls)
3. **Adjust quotas** or **increase budget** as needed
4. **Pause non-essential automation** until reset

## Next Steps

1. ✅ Set API keys as GitHub secrets
2. ✅ Confirm Central Router policy
3. ✅ Run API smoke tests
4. [ ] Post ACK bus message to coordination channel
5. [ ] Trigger hypothesis generator via API
6. [ ] Run CI Crucible validation
7. [ ] Review `validation:PASS` PRs for merge

## References

- **SOP v24.1**: Operating procedures for API-first automation
- **Central Router**: `aican/orchestration/central_router.py`
- **Quota Manager**: `aican/services/quota_manager.py`
- **Policy Config**: `aican/orchestration/policy.json`
- **Budget Guard**: `.github/workflows/budget_guard.yml`

---

**Implementation Date**: 2025-11-05  
**Version**: 1.0  
**Author**: AiCan Develop Scientific Method v1
