# Bus Messages for Issue #216

## ACK Message (Announce API-First Shift)

```json
{
  "sop": "AiCan Develop Scientific Method v1",
  "from": "GitHub Copilot Agent",
  "to": ["Master Orchestrator", "ALL"],
  "type": "ACK",
  "priority": "P1",
  "correlation_id": "api-first-shift-2025-11-05T10:15:00Z",
  "verification": {
    "mvg_timestamp": "2025-11-05T10:15:00Z",
    "freshness_seconds": 0
  },
  "payload": {
    "decision": "Switch to API-first for all agent workloads",
    "keep": [
      "Jules auto-create-pr (apply step only)",
      "Crucible validation gates",
      "Scientific Method (H0M framework)",
      "Legacy subscription quotas (backward compatibility)"
    ],
    "integrate": [
      "Gemini API (google-generativeai>=0.8.0)",
      "Anthropic API (anthropic>=0.25.0)",
      "OpenAI API (openai>=1.0)",
      "Redis quota management (redis>=5.0.0)",
      "Budget guard CI workflow (hourly monitoring)",
      "API-first routing policy with ordered fallbacks"
    ],
    "omit": [
      "Seat-based automation (subscriptions for human UI only)",
      "Manual orchestration triggers"
    ],
    "test_results": {
      "router_tests": "7/7 passing",
      "quota_tests": "5/5 passing",
      "yaml_validation": "valid",
      "total": "12/12 passing"
    }
  }
}
```

## STATUS Message (Post Implementation)

```json
{
  "sop": "AiCan Develop Scientific Method v1",
  "from": "GitHub Copilot Agent",
  "to": ["Master Orchestrator", "ALL"],
  "type": "STATUS",
  "priority": "P1",
  "correlation_id": "api-first-shift-2025-11-05T10:15:00Z",
  "payload": {
    "implementation": "COMPLETED",
    "branch": "copilot/switch-to-api-first-automation",
    "commits": [
      "d87653e1: Switch to API-first routing with budget guards",
      "96f7781f: Add policy.example.json and update documentation"
    ],
    "secrets_required": [
      "GEMINI_API_KEY",
      "ANTHROPIC_API_KEY",
      "OPENAI_API_KEY"
    ],
    "secrets_optional": [
      "DAILY_BUDGET_USD (default: 25)",
      "DAILY_ANTHROPIC_LIMIT (default: 2000)",
      "REDIS_HOST (default: localhost)"
    ],
    "router_policy": "API-first with ordered fallbacks",
    "quotas": {
      "gemini_api_calls": 5000,
      "anthropic_api_calls": 5000,
      "openai_api_calls": 5000
    },
    "budget_guard": {
      "schedule": "hourly (cron: 0 * * * *)",
      "thresholds": {
        "warning": "80%",
        "critical": "90%",
        "emergency": "95%"
      }
    },
    "files_modified": [
      "requirements.txt",
      "aican/orchestration/central_router.py",
      "aican/services/quota_manager.py",
      "aican/services/quotas.yml",
      ".env.example"
    ],
    "files_created": [
      ".github/workflows/budget_guard.yml",
      "aican/orchestration/policy.example.json",
      "docs/API_FIRST_MIGRATION.md",
      "docs/API_FIRST_TEST_SUMMARY.md",
      "docs/BUS_MESSAGES_ISSUE_216.md"
    ],
    "next": [
      "Set API keys as GitHub secrets",
      "Configure Redis for quota management (optional)",
      "Run hypothesis generator via API",
      "Monitor budget guard workflow",
      "Human review of validation:PASS PRs only"
    ],
    "documentation": {
      "migration_guide": "docs/API_FIRST_MIGRATION.md",
      "test_summary": "docs/API_FIRST_TEST_SUMMARY.md",
      "policy_reference": "aican/orchestration/policy.example.json"
    }
  }
}
```

## How to Post to Issue #216

### Using GitHub CLI:

```bash
# ACK message
gh issue comment 216 --body "$(cat << 'EOF'
## ACK: API-First Shift Implementation

Switch to API-first automation has been **COMPLETED** on branch `copilot/switch-to-api-first-automation`.

**Decision:** Switch to API-first for all agent workloads (80% AI Grind)

**Test Results:** 12/12 passing
- Router tests: 7/7 ✅
- Quota tests: 5/5 ✅
- YAML validation: ✅

**Documentation:** See `docs/API_FIRST_MIGRATION.md`

**Correlation ID:** `api-first-shift-2025-11-05T10:15:00Z`
EOF
)"

# STATUS message
gh issue comment 216 --body "$(cat << 'EOF'
## STATUS: API-First Implementation Complete

**Branch:** copilot/switch-to-api-first-automation

**Changes:**
- Central Router: API-first routing (Gemini → Anthropic → OpenAI)
- Quota Manager: 5000 calls/day per API
- Budget Guard: Hourly CI monitoring (80%/90%/95% thresholds)

**Required Secrets:**
- GEMINI_API_KEY
- ANTHROPIC_API_KEY
- OPENAI_API_KEY

**Next Steps:**
1. Set API keys as GitHub secrets
2. Configure Redis (optional - fails open)
3. Monitor budget guard workflow
4. Review `validation:PASS` PRs only

**Correlation ID:** `api-first-shift-2025-11-05T10:15:00Z`
EOF
)"
```

### Manual Post:

Copy the JSON messages above and post them to Issue #216 following your bus message protocol.

## Verification Commands

Run these to verify the implementation:

```bash
# Verify API client libraries installed
python -c "import google.generativeai; import anthropic; import openai; import redis; print('✅ All API clients installed')"

# Verify routing policy
python -c "from aican.orchestration.central_router import CentralRouter; r = CentralRouter(); print('✅ Router initialized with', len(r.policy), 'task types')"

# Verify quotas
python -c "from aican.services.quota_manager import QuotaManager; q = QuotaManager(); print('✅ API quotas:', {k:v for k,v in q.limits.items() if 'api_calls' in k})"

# Verify workflow syntax
python -c "import yaml; yaml.safe_load(open('.github/workflows/budget_guard.yml')); print('✅ Budget guard workflow valid')"
```
