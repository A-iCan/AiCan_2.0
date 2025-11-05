# API-First Quick Reference

## 🚀 Quick Start

### Install Dependencies
```bash
pip install google-generativeai anthropic openai redis
```

### Set Environment Variables
```bash
export GEMINI_API_KEY="your-key-here"
export ANTHROPIC_API_KEY="your-key-here"
export OPENAI_API_KEY="your-key-here"
export REDIS_HOST="localhost"
```

### Test API Connectivity
```bash
python scripts/api_smoke_tests.py
```

---

## 📋 API Usage Examples

### Gemini API
```python
from orchestrator.adapters.gemini_api import ask

# Basic usage
response = ask("What is quantum computing?")

# With specific model
response = ask("Explain in detail", model="gemini-1.5-pro-latest")
```

### Anthropic API (Claude)
```python
from orchestrator.adapters.anthropic_api import ask

# Haiku (fast, cheap)
response = ask("Quick question")

# Sonnet (balanced)
response = ask("Complex task", model="claude-3-5-sonnet-latest")
```

### OpenAI API
```python
from orchestrator.adapters.openai_api import ask

# Basic usage (no budget)
response = ask("Help me with this code")

# With budget tracking
from orchestrator.services.budget import Budget
budget = Budget(max_usd=10.0)
response = ask("Task", budget=budget)
```

---

## 🔄 Central Router Usage

```python
from aican.orchestration.central_router import CentralRouter

router = CentralRouter()

# Route a task
task = {
    "type": "code_operation",  # or "strategy_and_research", "critical_decision_p0"
    "priority": "P1",
    "correlation_id": "task-xyz"
}

route = router.route_task(task)
# Returns: {"service": "anthropic_api", "mode": "haiku", ...}
```

---

## 📊 Quota Management

### Check Quota
```python
from aican.services.quota_manager import QuotaManager

qm = QuotaManager()

# Check and increment
if qm.check_and_increment("gemini_api_calls"):
    # Proceed with API call
    pass
else:
    # Quota exceeded, use fallback
    pass
```

### Current Limits (per day)
- `gemini_api_calls`: 5000
- `anthropic_api_calls`: 5000
- `openai_api_calls`: 5000
- `jules_tasks`: 300
- `gemini_deep_think`: 50

---

## 🎯 Routing Policy

| Task Type | Primary | Fallback |
|-----------|---------|----------|
| **Strategy & Research** | Gemini API | Anthropic Haiku |
| **Code Operations** | Anthropic Haiku | OpenAI GPT-4o-mini |
| **Critical P0** | Anthropic Sonnet | OpenAI GPT-4o |
| **Default** | Anthropic Haiku | Gemini API |

---

## 🔧 GitHub Secrets Required

```bash
# Set via GitHub CLI
gh secret set GEMINI_API_KEY --body "YOUR_KEY"
gh secret set ANTHROPIC_API_KEY --body "YOUR_KEY"
gh secret set OPENAI_API_KEY --body "YOUR_KEY"

# Budget settings (optional)
gh secret set DAILY_BUDGET_USD --body "25"
gh secret set DAILY_ANTHROPIC_LIMIT --body "2000"
```

---

## 📁 Key Files

| File | Purpose |
|------|---------|
| `aican/orchestration/central_router.py` | Task routing |
| `aican/services/quota_manager.py` | Quota enforcement |
| `aican/services/quotas.yml` | Quota configuration |
| `aican/orchestration/policy.json` | Routing policy |
| `orchestrator/adapters/gemini_api.py` | Gemini adapter |
| `orchestrator/adapters/anthropic_api.py` | Anthropic adapter |
| `orchestrator/adapters/openai_api.py` | OpenAI adapter |
| `.github/workflows/budget_guard.yml` | Budget monitoring |
| `scripts/api_smoke_tests.py` | API connectivity tests |

---

## ⚠️ Troubleshooting

### Import Error: Module Not Found
```bash
pip install google-generativeai anthropic openai redis
```

### API Key Not Set
```bash
# Check if set
echo $GEMINI_API_KEY

# Set if missing
export GEMINI_API_KEY="your-key"
```

### Quota Exceeded
- **Solution 1:** Wait for daily reset (midnight UTC)
- **Solution 2:** Use fallback provider
- **Solution 3:** Increase limit in `quota_manager.py`

### Redis Connection Failed
- Quota enforcement **fails open** (allows requests)
- Start Redis: `brew services start redis` (macOS) or `sudo systemctl start redis-server` (Ubuntu)

---

## 📚 Documentation

- **Full Setup Guide:** `docs/API_FIRST_SETUP.md`
- **Summary:** `docs/API_FIRST_SUMMARY.md`
- **SOP Compliance:** `SOP_V24.md`

---

## ✅ Quick Validation

```bash
# Test imports
python -c "from aican.orchestration.central_router import CentralRouter; print('✅ OK')"

# Test smoke tests
python scripts/api_smoke_tests.py

# Validate configs
python -c "import yaml; yaml.safe_load(open('aican/services/quotas.yml')); print('✅ OK')"
```

---

**Need Help?** See `docs/API_FIRST_SETUP.md` for comprehensive guide.
