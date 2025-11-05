# API-First Quick Reference

## Quick Start (3 Steps)

### 1. Set API Keys
```bash
# Option A: Interactive setup
./scripts/setup_api_first.sh

# Option B: Manual setup
gh secret set GEMINI_API_KEY --body "YOUR_KEY"
gh secret set ANTHROPIC_API_KEY --body "YOUR_KEY"
gh secret set OPENAI_API_KEY --body "YOUR_KEY"
```

### 2. Test API Connectivity
```bash
# Set local environment variables
export GEMINI_API_KEY="your_key"
export ANTHROPIC_API_KEY="your_key"
export OPENAI_API_KEY="your_key"

# Run smoke tests
./scripts/api_smoke_tests/run_all_tests.sh
```

### 3. Monitor Usage
- Budget Guard workflow runs hourly
- Check `.github/workflows/budget_guard.yml`
- Alerts appear as GitHub issues at 80% budget

## Architecture at a Glance

```
Agent Workload
    ↓
Central Router (aican/orchestration/central_router.py)
    ↓
API-First Policy (aican/orchestration/policy.json)
    ↓
Quota Manager (aican/services/quota_manager.py)
    ↓
├─ Gemini API (5000 calls/day)
├─ Anthropic API (5000 calls/day)
└─ OpenAI API (5000 calls/day)
    ↓
Budget Guard monitors hourly
    ↓
Alert if >80% of $25/day budget
```

## Routing Policy

| Task Type | Primary | Fallback |
|-----------|---------|----------|
| Strategy & Research | Gemini API | Anthropic API |
| Code Operations | Anthropic API | OpenAI API |
| Critical P0 | Anthropic Opus | - |
| Default | Anthropic Haiku | - |

## Daily Quotas

| Resource | Limit | Cost/Request |
|----------|-------|--------------|
| gemini_api_calls | 5,000 | ~$0.001 |
| anthropic_api_calls | 5,000 | ~$0.001-0.015 |
| openai_api_calls | 5,000 | ~$0.002 |
| **Daily Budget** | **$25** | - |

## Key Files

| File | Purpose |
|------|---------|
| `aican/orchestration/central_router.py` | API-first routing logic |
| `aican/orchestration/policy.json` | Routing configuration |
| `aican/services/quota_manager.py` | Daily quota enforcement |
| `.github/workflows/budget_guard.yml` | Hourly budget monitoring |
| `scripts/api_smoke_tests/run_all_tests.sh` | API connectivity tests |
| `docs/API_FIRST_SETUP.md` | Full documentation |

## Troubleshooting

### "API key not found" error
```bash
# Check if secrets are set
gh secret list

# Set missing secrets
gh secret set GEMINI_API_KEY --body "YOUR_KEY"
```

### "Quota exceeded" error
- Check `.github/agent_state/quotas/` for current usage
- Quotas reset daily at midnight UTC
- Increase limits via `gh secret set DAILY_*_LIMIT`

### "Budget alert" issue created
- Review `bus/telemetry.jsonl` for cost breakdown
- Identify high-cost operations
- Adjust budget or pause non-essential automation

## Cost Estimation

**Conservative (50% quota usage)**:
- Gemini: 2,500 × $0.001 = $2.50
- Anthropic: 2,500 × $0.003 = $7.50
- OpenAI: 2,500 × $0.002 = $5.00
- **Total**: ~$15/day

**Maximum (100% quota usage)**:
- Gemini: 5,000 × $0.001 = $5.00
- Anthropic: 5,000 × $0.003 = $15.00
- OpenAI: 5,000 × $0.002 = $10.00
- **Total**: ~$30/day

Budget guard alerts at $20/day (80% of $25).

## Migration Notes

### Before (Seat-Based)
- Strategy: Google Ultra (seat)
- Code: Jules Executor (seat)
- Cost: Fixed subscription

### After (API-First)
- Strategy: Gemini API → Anthropic API
- Code: Anthropic API → OpenAI API
- Cost: Pay-as-you-go (metered)

### What Changed
✅ All agent workloads use APIs  
✅ Quota enforcement (hard daily limits)  
✅ Budget monitoring (hourly)  
✅ Cost visibility (telemetry)  

### What Stayed
✅ Jules auto-PR (code applier)  
✅ Human seats (review/supervision)  
✅ Central Router architecture  
✅ CI Crucible validation  

## Next Steps

1. ✅ Set API keys as GitHub secrets
2. ✅ Run API smoke tests
3. ✅ Confirm Central Router policy
4. [ ] Post bus coordination messages
5. [ ] Trigger hypothesis generator via API
6. [ ] Run CI Crucible validation
7. [ ] Review `validation:PASS` PRs

## Support

- Full docs: `docs/API_FIRST_SETUP.md`
- Bus messages: `bus/inbox/api_first_*.json`
- SOP: v24.1 (API-First Automation)
