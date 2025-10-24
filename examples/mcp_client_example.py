#!/usr/bin/env python3
"""
Example usage of MCP Budget-Controlled Anthropic Client

This example demonstrates how to use the MCP client for budget-controlled
Anthropic API access.
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from aican.mcp_client import get_anthropic_client, BudgetConfig


def basic_usage():
    """Basic usage with default budget"""
    print("=" * 60)
    print("1. BASIC USAGE - Default Budget")
    print("=" * 60)
    
    # Get client with default budget (daily: $100, hourly: $20)
    client = get_anthropic_client(api_key="test_key", force_new=True)
    
    # Show initial stats
    stats = client.get_stats()
    print(f"\nInitial Budget Status:")
    print(f"  Daily Limit: ${stats['daily']['limit_usd']:.2f}")
    print(f"  Hourly Limit: ${stats['hourly']['limit_usd']:.2f}")
    print(f"  Current Usage: ${stats['daily']['cost_usd']:.4f}")
    
    print("\n✅ Client initialized with default budget")


def custom_budget():
    """Custom budget configuration"""
    print("\n" + "=" * 60)
    print("2. CUSTOM BUDGET CONFIGURATION")
    print("=" * 60)
    
    # Configure custom budget
    budget = BudgetConfig(
        daily_limit_usd=50.0,       # $50/day maximum
        hourly_limit_usd=10.0,      # $10/hour maximum
        warning_threshold_pct=0.75, # Warn at 75% usage
        enable_hard_limits=True,    # Enforce limits strictly
        enable_logging=True         # Enable audit logging
    )
    
    client = get_anthropic_client(
        api_key="test_key",
        budget_config=budget,
        force_new=True
    )
    
    stats = client.get_stats()
    print(f"\nCustom Budget Status:")
    print(f"  Daily Limit: ${stats['daily']['limit_usd']:.2f}")
    print(f"  Hourly Limit: ${stats['hourly']['limit_usd']:.2f}")
    
    print("\n✅ Client initialized with custom budget")


def simulate_usage():
    """Simulate API usage and track costs"""
    print("\n" + "=" * 60)
    print("3. SIMULATED USAGE TRACKING")
    print("=" * 60)
    
    client = get_anthropic_client(api_key="test_key", force_new=True)
    
    # Simulate some API usage
    print("\nSimulating API calls...")
    client.budget_tracker.record_usage("claude-3-5-sonnet-20241022", 1000, 2000)
    print("  ✓ Call 1: Claude 3.5 Sonnet, 1000 input + 2000 output tokens")
    
    client.budget_tracker.record_usage("claude-3-haiku-20240307", 5000, 5000)
    print("  ✓ Call 2: Claude 3 Haiku, 5000 input + 5000 output tokens")
    
    client.budget_tracker.record_usage("claude-3-opus-20240229", 2000, 3000)
    print("  ✓ Call 3: Claude 3 Opus, 2000 input + 3000 output tokens")
    
    # Show updated stats
    stats = client.get_stats()
    print(f"\nUsage Summary:")
    print(f"  Total Requests: {stats['hourly']['requests']}")
    print(f"  Total Tokens: {stats['hourly']['tokens']:,}")
    print(f"  Total Cost: ${stats['hourly']['cost_usd']:.4f}")
    print(f"  Budget Used: {stats['hourly']['utilization_pct']:.1f}%")
    
    # Show per-model breakdown
    if stats.get('by_model'):
        print(f"\n  By Model:")
        for model, model_stats in stats['by_model'].items():
            model_name = model.split('-')[-1].capitalize()
            print(f"    {model_name}: {model_stats['requests']} requests, "
                  f"{model_stats['tokens']:,} tokens, "
                  f"${model_stats['cost_usd']:.4f}")


def budget_enforcement():
    """Demonstrate budget limit enforcement"""
    print("\n" + "=" * 60)
    print("4. BUDGET LIMIT ENFORCEMENT")
    print("=" * 60)
    
    # Create client with small budget for testing
    budget = BudgetConfig(
        daily_limit_usd=1.0,   # Very small budget
        hourly_limit_usd=0.5,
        enable_hard_limits=True
    )
    
    client = get_anthropic_client(
        api_key="test_key",
        budget_config=budget,
        force_new=True
    )
    
    print(f"\nTest Budget: ${budget.daily_limit_usd:.2f}/day, ${budget.hourly_limit_usd:.2f}/hour")
    
    # Use up most of the budget
    print("\nUsing budget...")
    client.budget_tracker.record_usage("claude-3-opus-20240229", 5000, 5000)  # ~$0.45
    
    stats = client.get_stats()
    print(f"  Current usage: ${stats['hourly']['cost_usd']:.4f}")
    print(f"  Utilization: {stats['hourly']['utilization_pct']:.1f}%")
    
    # Try to exceed budget
    print("\nTrying to exceed budget...")
    allowed, reason = client.budget_tracker.check_budget(estimated_tokens=10000)
    
    if allowed:
        print("  ✓ Request within budget")
    else:
        print(f"  ✗ Request blocked: {reason}")


def real_api_example():
    """Example of real API call (commented out - requires valid API key)"""
    print("\n" + "=" * 60)
    print("5. REAL API CALL EXAMPLE (Commented)")
    print("=" * 60)
    
    print("""
To make real API calls, uncomment and use:

from aican.mcp_client import get_anthropic_client

client = get_anthropic_client()  # Uses ANTHROPIC_API_KEY env var

try:
    response = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=1024,
        messages=[
            {"role": "user", "content": "Hello, Claude!"}
        ]
    )
    
    print(f"Response: {response.content[0].text}")
    
    # Check usage after call
    stats = client.get_stats()
    print(f"Cost for this call: ${stats['hourly']['cost_usd']:.4f}")
    
except RuntimeError as e:
    if "Budget limit exceeded" in str(e):
        print("⚠️  Budget exhausted! Try again later.")
    else:
        raise
""")


def monitoring_dashboard():
    """Display monitoring dashboard"""
    print("\n" + "=" * 60)
    print("6. MONITORING DASHBOARD")
    print("=" * 60)
    
    # Create client and add some usage
    client = get_anthropic_client(api_key="test_key", force_new=True)
    
    # Simulate varied usage
    client.budget_tracker.record_usage("claude-3-5-sonnet-20241022", 2000, 3000)
    client.budget_tracker.record_usage("claude-3-haiku-20240307", 10000, 10000)
    client.budget_tracker.record_usage("claude-3-opus-20240229", 1000, 2000)
    client.budget_tracker.record_usage("claude-3-5-sonnet-20241022", 1500, 2500)
    
    stats = client.get_stats()
    
    print("\n" + "─" * 60)
    print("ANTHROPIC API USAGE DASHBOARD")
    print("─" * 60)
    
    print(f"\n📊 Hourly Usage:")
    print(f"  Requests:    {stats['hourly']['requests']}")
    print(f"  Tokens:      {stats['hourly']['tokens']:,}")
    print(f"  Cost:        ${stats['hourly']['cost_usd']:.4f} / ${stats['hourly']['limit_usd']:.2f}")
    print(f"  Utilization: {stats['hourly']['utilization_pct']:.1f}%")
    print(f"  Errors:      {stats['hourly']['errors']}")
    
    print(f"\n📊 Daily Usage:")
    print(f"  Requests:    {stats['daily']['requests']}")
    print(f"  Tokens:      {stats['daily']['tokens']:,}")
    print(f"  Cost:        ${stats['daily']['cost_usd']:.4f} / ${stats['daily']['limit_usd']:.2f}")
    print(f"  Utilization: {stats['daily']['utilization_pct']:.1f}%")
    print(f"  Errors:      {stats['daily']['errors']}")
    
    if stats.get('by_model'):
        print(f"\n📈 Usage by Model:")
        for model, model_stats in stats['by_model'].items():
            model_display = model.replace("claude-3-", "Claude 3 ").replace("-20", " (20")+")"
            print(f"  {model_display}")
            print(f"    Requests: {model_stats['requests']}")
            print(f"    Tokens:   {model_stats['tokens']:,}")
            print(f"    Cost:     ${model_stats['cost_usd']:.4f}")
    
    print("\n" + "─" * 60)


def main():
    """Run all examples"""
    print("\n" + "🚀 " * 20)
    print("MCP BUDGET-CONTROLLED ANTHROPIC CLIENT EXAMPLES")
    print("🚀 " * 20)
    
    try:
        basic_usage()
        custom_budget()
        simulate_usage()
        budget_enforcement()
        real_api_example()
        monitoring_dashboard()
        
        print("\n" + "=" * 60)
        print("✅ ALL EXAMPLES COMPLETED SUCCESSFULLY")
        print("=" * 60)
        print("\nReady to use! Replace direct Anthropic() calls with:")
        print("  from aican.mcp_client import get_anthropic_client")
        print("  client = get_anthropic_client()")
        print("\n")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
