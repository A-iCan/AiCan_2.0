# MCP Client Quick Reference

## 🚀 Quick Start

```python
from aican.mcp_client import get_anthropic_client

# Get client (uses ANTHROPIC_API_KEY from environment)
client = get_anthropic_client()

# Use it just like regular Anthropic client
response = client.messages.create(
    model="claude-3-5-sonnet-20241022",
    max_tokens=1024,
    messages=[{"role": "user", "content": "Hello!"}]
)
```

## 📊 Check Usage

```python
# Get current usage statistics
stats = client.get_stats()

print(f"Cost today: ${stats['daily']['cost_usd']:.2f}")
print(f"Budget used: {stats['daily']['utilization_pct']:.1f}%")
print(f"Requests: {stats['daily']['requests']}")
```

## ⚙️ Custom Budget

```python
from aican.mcp_client import get_anthropic_client, BudgetConfig

budget = BudgetConfig(
    daily_limit_usd=50.0,   # $50/day max
    hourly_limit_usd=10.0,  # $10/hour max
)

client = get_anthropic_client(budget_config=budget)
```

## 🔒 Error Handling

```python
try:
    response = client.messages.create(...)
except RuntimeError as e:
    if "Budget limit exceeded" in str(e):
        print("Budget exhausted! Try again later.")
    else:
        raise
```

## 💰 Pricing (per million tokens)

| Model | Input | Output |
|-------|-------|--------|
| Claude 3.5 Sonnet | $3 | $15 |
| Claude 3 Opus | $15 | $75 |
| Claude 3 Sonnet | $3 | $15 |
| Claude 3 Haiku | $0.25 | $1.25 |

## 📈 Monitoring Dashboard

```python
stats = client.get_stats()

print("\n=== API Usage Dashboard ===")
print(f"Hourly: ${stats['hourly']['cost_usd']:.4f} / ${stats['hourly']['limit_usd']}")
print(f"Daily:  ${stats['daily']['cost_usd']:.4f} / ${stats['daily']['limit_usd']}")
print(f"Tokens: {stats['daily']['tokens']:,}")
print(f"Requests: {stats['daily']['requests']}")
```

## 🛠️ Configuration Options

```python
BudgetConfig(
    daily_limit_usd=100.0,          # Daily spending limit
    hourly_limit_usd=20.0,          # Hourly spending limit
    per_request_limit_tokens=100000, # Max tokens per request
    warning_threshold_pct=0.8,      # Warn at 80% usage
    enable_hard_limits=True,        # Enforce limits strictly
    enable_logging=True             # Enable audit logs
)
```

## 🔍 Global Functions

```python
from aican.mcp_client import (
    get_anthropic_client,  # Get/create client
    get_usage_stats,       # Get global stats
    reset_budgets,         # Reset counters (testing)
)

# Get stats without client reference
stats = get_usage_stats()

# Reset budget counters (useful for testing)
reset_budgets()
```

## 📝 Migration Pattern

**Find & Replace:**

```bash
# Before
from anthropic import Anthropic
client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

# After
from aican.mcp_client import get_anthropic_client
client = get_anthropic_client()  # Budget-controlled MCP routing
```

## ✅ Features

- ✅ Drop-in replacement for Anthropic client
- ✅ Automatic budget tracking and enforcement
- ✅ Real-time cost calculation
- ✅ Daily and hourly limits
- ✅ Per-model usage statistics
- ✅ Thread-safe concurrent access
- ✅ Audit logging
- ✅ Warning thresholds
- ✅ Zero code changes to existing API calls

## 🔗 Documentation

- Full guide: [MCP_ANTHROPIC_MIGRATION.md](./MCP_ANTHROPIC_MIGRATION.md)
- Examples: [../examples/mcp_client_example.py](../examples/mcp_client_example.py)
- Tests: [../tests/test_mcp_client.py](../tests/test_mcp_client.py)
- Source: [../aican/mcp_client.py](../aican/mcp_client.py)
