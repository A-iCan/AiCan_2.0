"""
Example: Complete AiCan Monetization Integration
Demonstrates how to integrate measurement, routing, and monetization
"""

import time
from anthropic import Anthropic
from aican.core.measurement import get_collector
from aican.core.model_router import get_router
from aican.core.monetization import get_monetization_manager


def example_basic_usage():
    """Example 1: Basic usage with measurement"""
    print("\n" + "="*60)
    print("Example 1: Basic Usage with Measurement")
    print("="*60 + "\n")

    collector = get_collector()

    # Simulate API call
    model = "claude-3-5-haiku-20241022"
    input_tokens = 1000
    output_tokens = 500
    latency_ms = 1250.5
    task_type = "summarization"

    usage = collector.record_usage(
        model=model,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        latency_ms=latency_ms,
        task_type=task_type,
        success=True
    )

    print(f"✅ Recorded usage:")
    print(f"   Model: {usage.model}")
    print(f"   Tokens: {usage.input_tokens} in / {usage.output_tokens} out")
    print(f"   Cost: ${usage.cost_usd:.4f}")
    print(f"   Latency: {usage.latency_ms:.1f}ms")


def example_intelligent_routing():
    """Example 2: Intelligent model routing"""
    print("\n" + "="*60)
    print("Example 2: Intelligent Model Routing")
    print("="*60 + "\n")

    router = get_router()

    # Test different task types
    tasks = [
        ("h0m_validation", 50000),
        ("code_review", 30000),
        ("summarization", 10000),
        ("logging", 2000),
    ]

    for task_type, estimated_tokens in tasks:
        decision = router.route(task_type, estimated_tokens)

        print(f"📋 Task: {task_type} ({estimated_tokens:,} tokens)")
        print(f"   → Routed to: {decision.model_id}")
        print(f"   → Tier: {decision.tier.value}")

        # Estimate cost
        input_tokens = int(estimated_tokens * 0.7)
        output_tokens = int(estimated_tokens * 0.3)
        cost = router.estimate_cost(decision.model_id, input_tokens, output_tokens)
        print(f"   → Estimated cost: ${cost:.4f}\n")


def example_quota_management():
    """Example 3: User quota management"""
    print("\n" + "="*60)
    print("Example 3: User Quota Management")
    print("="*60 + "\n")

    manager = get_monetization_manager()
    user_id = "test-user-001"

    # Check initial quota (free tier by default)
    quota = manager.get_usage_quota(user_id)
    print(f"User: {user_id}")
    print(f"Tier: {quota.tier.value}")
    print(f"Quota: {quota.tokens_used:,} / {quota.tokens_limit:,} tokens\n")

    # Check if request is allowed
    estimated_tokens = 100000
    allowed, reason = manager.check_quota(user_id, estimated_tokens)

    if allowed:
        print(f"✅ Request allowed ({estimated_tokens:,} tokens)")
    else:
        print(f"❌ Request blocked: {reason}")

    # Simulate usage
    manager.record_usage(
        user_id=user_id,
        model="claude-3-5-haiku-20241022",
        input_tokens=70000,
        output_tokens=30000,
        task_type="code_review"
    )
    print(f"\n📊 Recorded {100000:,} tokens for user {user_id}")


def example_tier_upgrade():
    """Example 4: Tier upgrade flow"""
    print("\n" + "="*60)
    print("Example 4: Tier Upgrade Flow")
    print("="*60 + "\n")

    manager = get_monetization_manager()
    user_id = "test-user-002"

    # Show free tier limits
    print("Free Tier:")
    quota = manager.get_usage_quota(user_id)
    print(f"   Monthly limit: {quota.tokens_limit:,} tokens")
    print(f"   Daily limit: {manager.tier_limits[quota.tier].daily_tokens:,} tokens")
    print(f"   RPM limit: {manager.tier_limits[quota.tier].requests_per_minute}")

    # Upgrade to Pro
    from aican.core.monetization import SubscriptionTier
    manager.upgrade_tier(user_id, SubscriptionTier.PRO)

    print("\n✅ Upgraded to PRO\n")

    # Show new limits
    quota = manager.get_usage_quota(user_id)
    print("Pro Tier:")
    print(f"   Monthly limit: {quota.tokens_limit:,} tokens")
    print(f"   Daily limit: {manager.tier_limits[quota.tier].daily_tokens:,} tokens")
    print(f"   RPM limit: {manager.tier_limits[quota.tier].requests_per_minute}")
    print(f"   Priority support: {manager.tier_limits[quota.tier].priority_support}")


def example_complete_workflow():
    """Example 5: Complete workflow with real API call"""
    print("\n" + "="*60)
    print("Example 5: Complete Workflow (with API)")
    print("="*60 + "\n")

    # Initialize components
    router = get_router()
    collector = get_collector()
    manager = get_monetization_manager()

    user_id = "test-user-003"
    task_type = "code_review"
    estimated_tokens = 25000

    # Step 1: Check quota
    print("Step 1: Check user quota")
    allowed, reason = manager.check_quota(user_id, estimated_tokens)

    if not allowed:
        print(f"❌ Request blocked: {reason}")
        return

    print(f"✅ Quota available\n")

    # Step 2: Route to appropriate model
    print("Step 2: Route to appropriate model")
    decision = router.route(task_type, estimated_tokens)
    print(f"✅ Selected: {decision.model_id}")
    print(f"   Reasoning: {decision.reasoning}\n")

    # Step 3: Make API call (simulated)
    print("Step 3: Execute API call")
    start_time = time.time()

    # In real implementation, you would call the actual API here
    # For demo, we simulate
    simulated_input_tokens = 18000
    simulated_output_tokens = 7000
    simulated_response = "Code review completed successfully..."

    latency_ms = (time.time() - start_time) * 1000

    print(f"✅ API call completed in {latency_ms:.1f}ms\n")

    # Step 4: Record usage in both systems
    print("Step 4: Record usage")

    # Record in measurement system
    usage = collector.record_usage(
        model=decision.model_id,
        input_tokens=simulated_input_tokens,
        output_tokens=simulated_output_tokens,
        latency_ms=latency_ms,
        task_type=task_type,
        success=True
    )

    # Record in monetization system
    manager.record_usage(
        user_id=user_id,
        model=decision.model_id,
        input_tokens=simulated_input_tokens,
        output_tokens=simulated_output_tokens,
        task_type=task_type
    )

    print(f"✅ Recorded usage:")
    print(f"   Tokens: {usage.total_tokens:,}")
    print(f"   Cost: ${usage.cost_usd:.4f}\n")

    # Step 5: Check updated quota
    print("Step 5: Check updated quota")
    quota = manager.get_usage_quota(user_id)
    print(f"   Usage: {quota.tokens_used:,} / {quota.tokens_limit:,} tokens")
    print(f"   Remaining: {quota.tokens_limit - quota.tokens_used:,} tokens")


def example_cost_optimization():
    """Example 6: Cost optimization analysis"""
    print("\n" + "="*60)
    print("Example 6: Cost Optimization Analysis")
    print("="*60 + "\n")

    router = get_router()

    # Compare costs across models for same task
    task_type = "code_review"
    estimated_tokens = 50000
    input_tokens = 35000
    output_tokens = 15000

    models = [
        "claude-3-5-sonnet-20241022",
        "claude-3-5-haiku-20241022",
        "gpt-4o",
        "gpt-4o-mini",
        "gemini-1.5-flash"
    ]

    print(f"Cost comparison for {task_type} ({estimated_tokens:,} tokens):\n")

    costs = []
    for model_id in models:
        cost = router.estimate_cost(model_id, input_tokens, output_tokens)
        model_config = router.get_model_config(model_id)

        if model_config:
            costs.append((model_id, cost, model_config.tier.value))
            print(f"{model_id}:")
            print(f"   Tier: {model_config.tier.value}")
            print(f"   Cost: ${cost:.4f}")
            print(f"   Pricing: ${model_config.cost_per_1m_input:.2f}/${model_config.cost_per_1m_output:.2f} per 1M tokens\n")

    # Show potential savings
    costs.sort(key=lambda x: x[1])
    cheapest = costs[0]
    most_expensive = costs[-1]

    savings = most_expensive[1] - cheapest[1]
    savings_pct = (savings / most_expensive[1]) * 100

    print(f"💰 Potential savings:")
    print(f"   Cheapest: {cheapest[0]} (${cheapest[1]:.4f})")
    print(f"   Most expensive: {most_expensive[0]} (${most_expensive[1]:.4f})")
    print(f"   Savings: ${savings:.4f} ({savings_pct:.1f}%)")


if __name__ == "__main__":
    """Run all examples"""
    print("\n" + "="*60)
    print("AiCan Monetization Integration Examples")
    print("="*60)

    example_basic_usage()
    example_intelligent_routing()
    example_quota_management()
    example_tier_upgrade()
    example_complete_workflow()
    example_cost_optimization()

    print("\n" + "="*60)
    print("All examples completed!")
    print("="*60 + "\n")
