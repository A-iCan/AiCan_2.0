# MCP Anthropic API Migration Guide

## Overview

This guide explains how to migrate from direct Anthropic API instantiation to the budget-controlled MCP routing system.

## Why Migrate?

The MCP (Model Context Protocol) client provides:

- **Budget Control**: Automatic tracking and enforcement of daily/hourly spending limits
- **Cost Monitoring**: Real-time visibility into API usage and costs
- **Rate Limiting**: Prevent accidental overspending from runaway processes
- **Audit Logging**: Track all API calls for compliance and debugging
- **Centralized Management**: Single point of control for all Anthropic API access

## Migration Steps

### Step 1: Replace Import Statement

**Before:**
```python
from anthropic import Anthropic
```

**After:**
```python
from aican.mcp_client import get_anthropic_client
```

### Step 2: Replace Client Instantiation

**Before:**
```python
client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
```

**After:**
```python
client = get_anthropic_client()  # Budget-controlled MCP routing
```

### Step 3: Use Client as Normal

The MCP client is a drop-in replacement. All existing code continues to work:

```python
response = client.messages.create(
    model="claude-3-5-sonnet-20241022",
    max_tokens=1024,
    messages=[
        {"role": "user", "content": "Hello, Claude!"}
    ]
)
```

## Complete Example

### Before Migration

```python
import os
from anthropic import Anthropic

def generate_text(prompt: str) -> str:
    """Generate text using Claude"""
    client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    
    response = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}]
    )
    
    return response.content[0].text
```

### After Migration

```python
from aican.mcp_client import get_anthropic_client

def generate_text(prompt: str) -> str:
    """Generate text using Claude with budget controls"""
    client = get_anthropic_client()  # Budget-controlled MCP routing
    
    response = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}]
    )
    
    return response.content[0].text
```

## Advanced Configuration

### Custom Budget Limits

```python
from aican.mcp_client import get_anthropic_client, BudgetConfig

# Configure custom budget
budget = BudgetConfig(
    daily_limit_usd=50.0,      # $50/day max
    hourly_limit_usd=10.0,     # $10/hour max
    warning_threshold_pct=0.8, # Warn at 80%
    enable_hard_limits=True    # Enforce limits
)

client = get_anthropic_client(budget_config=budget)
```

### Monitoring Usage

```python
from aican.mcp_client import get_anthropic_client

client = get_anthropic_client()

# Get usage statistics
stats = client.get_stats()
print(f"Today's usage: ${stats['daily']['cost_usd']:.2f}")
print(f"Requests: {stats['daily']['requests']}")
print(f"Budget utilization: {stats['daily']['utilization_pct']:.1f}%")
```

### Error Handling

```python
from aican.mcp_client import get_anthropic_client

client = get_anthropic_client()

try:
    response = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=1024,
        messages=[{"role": "user", "content": "Hello"}]
    )
except RuntimeError as e:
    if "Budget limit exceeded" in str(e):
        print("API budget exhausted. Please try again later.")
    else:
        raise
```

## Files to Update

Based on the audit, the following files need migration:

### High Priority Files
1. `EMERGENCY_COST_CONTROLS.py` (line 123)
2. `AiDP_repo/core/tools/orchestration_tool_v2.py` (line 23)
3. `devage-platform/agents/daemons/daemon_llm_client.py` (line 65)
4. `devage-platform/agents/daemons/cd_strategic_daemon.py` (line 148)

### Pattern to Find

Search for these patterns in your codebase:

```bash
# Find direct Anthropic instantiation
grep -r "Anthropic(" --include="*.py" .

# Find anthropic imports
grep -r "from anthropic import" --include="*.py" .
```

### Migration Script

For bulk migration, you can use this pattern:

```python
# migration_script.py
import re
from pathlib import Path

def migrate_file(filepath: Path):
    """Migrate a single file to use MCP client"""
    content = filepath.read_text()
    
    # Replace import
    content = re.sub(
        r'from anthropic import Anthropic',
        'from aican.mcp_client import get_anthropic_client',
        content
    )
    
    # Replace instantiation
    content = re.sub(
        r'client = Anthropic\(api_key=os\.getenv\("ANTHROPIC_API_KEY"\)\)',
        'client = get_anthropic_client()  # Budget-controlled MCP routing',
        content
    )
    
    # Write back
    filepath.write_text(content)
    print(f"✅ Migrated: {filepath}")

# Use with caution - test on one file first!
# migrate_file(Path("your_file.py"))
```

## Testing Migration

### Unit Tests

```python
import pytest
from unittest.mock import patch, MagicMock
from aican.mcp_client import get_anthropic_client

def test_mcp_client_usage():
    """Test that MCP client works correctly"""
    client = get_anthropic_client(api_key="test_key", force_new=True)
    
    # Verify client is properly initialized
    assert client is not None
    assert client.api_key == "test_key"
    
    # Test statistics
    stats = client.get_stats()
    assert "hourly" in stats
    assert "daily" in stats
```

### Integration Tests

```python
@patch('aican.mcp_client.BudgetControlledAnthropicClient._get_client')
def test_mcp_client_api_call(mock_get_client):
    """Test MCP client makes proper API calls"""
    # Mock response
    mock_response = MagicMock()
    mock_response.usage.input_tokens = 100
    mock_response.usage.output_tokens = 200
    mock_response.content = [MagicMock(text="Hello!")]
    
    mock_client = MagicMock()
    mock_client.messages.create.return_value = mock_response
    mock_get_client.return_value = mock_client
    
    # Make call
    client = get_anthropic_client(api_key="test_key", force_new=True)
    response = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=1024,
        messages=[{"role": "user", "content": "Hello"}]
    )
    
    # Verify
    assert response.content[0].text == "Hello!"
    
    # Check usage was tracked
    stats = client.get_stats()
    assert stats["hourly"]["requests"] == 1
    assert stats["hourly"]["tokens"] == 300
```

## Verification

After migration, verify:

1. **No Direct Instantiation**
   ```bash
   # Should return 0 results
   grep -r "= Anthropic(" --include="*.py" . | grep -v mcp_client.py
   ```

2. **All Imports Updated**
   ```bash
   # Check for old imports (excluding mcp_client.py itself)
   grep -r "from anthropic import Anthropic" --include="*.py" . | grep -v mcp_client.py
   ```

3. **Budget Controls Active**
   ```python
   from aican.mcp_client import get_usage_stats
   
   # After some API calls
   stats = get_usage_stats()
   print(f"Budget tracking active: {stats['daily']['requests'] > 0}")
   ```

## Monitoring Dashboard

The MCP client provides real-time monitoring:

```python
from aican.mcp_client import get_anthropic_client

client = get_anthropic_client()
stats = client.get_stats()

print("=" * 60)
print("ANTHROPIC API USAGE DASHBOARD")
print("=" * 60)
print(f"\nHourly Usage:")
print(f"  Requests: {stats['hourly']['requests']}")
print(f"  Tokens: {stats['hourly']['tokens']:,}")
print(f"  Cost: ${stats['hourly']['cost_usd']:.4f} / ${stats['hourly']['limit_usd']:.2f}")
print(f"  Utilization: {stats['hourly']['utilization_pct']:.1f}%")

print(f"\nDaily Usage:")
print(f"  Requests: {stats['daily']['requests']}")
print(f"  Tokens: {stats['daily']['tokens']:,}")
print(f"  Cost: ${stats['daily']['cost_usd']:.4f} / ${stats['daily']['limit_usd']:.2f}")
print(f"  Utilization: {stats['daily']['utilization_pct']:.1f}%")

if stats.get('by_model'):
    print(f"\nUsage by Model:")
    for model, model_stats in stats['by_model'].items():
        print(f"  {model}:")
        print(f"    Requests: {model_stats['requests']}")
        print(f"    Tokens: {model_stats['tokens']:,}")
        print(f"    Cost: ${model_stats['cost_usd']:.4f}")
```

## Troubleshooting

### Budget Limit Exceeded

**Error:**
```
RuntimeError: Budget limit exceeded: Daily budget limit reached: $99.50 / $100.00
```

**Solution:**
- Wait for budget to reset (daily or hourly)
- Increase budget limits if appropriate
- Optimize prompt to use fewer tokens

### Import Error

**Error:**
```
ModuleNotFoundError: No module named 'aican.mcp_client'
```

**Solution:**
- Ensure you're running from the project root
- Verify `aican/mcp_client.py` exists
- Check Python path includes the project

### No API Key

**Warning:**
```
WARNING: No Anthropic API key provided - client will fail on actual API calls
```

**Solution:**
```bash
export ANTHROPIC_API_KEY="your-api-key-here"
```

Or pass directly:
```python
client = get_anthropic_client(api_key="your-key")
```

## Benefits Summary

After migration, you get:

✅ **Cost Control**: Never exceed budget accidentally  
✅ **Visibility**: Real-time cost and usage monitoring  
✅ **Auditability**: All API calls logged  
✅ **Safety**: Rate limits prevent runaway processes  
✅ **Simplicity**: Drop-in replacement, minimal code changes  

## Support

For questions or issues:
1. Check the [mcp_client.py](../aican/mcp_client.py) source code
2. Review [test_mcp_client.py](../tests/test_mcp_client.py) for examples
3. Open an issue in the repository

## Rollback

If you need to rollback temporarily:

```python
# Emergency rollback (not recommended for production)
import os
from anthropic import Anthropic

client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
```

However, you lose all budget controls and monitoring.
