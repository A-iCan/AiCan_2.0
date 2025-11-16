"""
Example: How agents should use the AI Gateway

This demonstrates the migration pattern from direct LLM calls to gateway-routed calls.
"""

import asyncio
from typing import List

from services.ai_gateway.client import AIGatewayClient, call_llm


# ❌ OLD PATTERN - Direct LLM calls (don't do this)
async def old_pattern_direct_call():
    """
    OLD: Direct Anthropic API call (insecure, no guardrails)
    """
    from anthropic import AsyncAnthropic

    client = AsyncAnthropic(api_key="sk-ant-...")  # ❌ Direct API key

    response = await client.messages.create(
        model="claude-sonnet-4.5-20250929",
        messages=[{"role": "user", "content": "Generate Python code"}],
        max_tokens=1000,
    )

    return response.content[0].text


# ✅ NEW PATTERN - Use AI Gateway
async def new_pattern_gateway_call():
    """
    NEW: Call through AI Gateway (secure, with guardrails)
    """
    # Simple convenience function
    content = await call_llm(
        agent_id="code-generation-agent",
        prompt="Generate Python code to reverse a string",
        gateway_endpoint="https://ai-gateway.aican.internal",
    )

    return content


# ✅ ADVANCED PATTERN - Full control with gateway client
async def advanced_pattern_with_client():
    """
    NEW: Full-featured gateway client usage
    """
    async with AIGatewayClient(
        endpoint="https://ai-gateway.aican.internal",
        api_key="gateway-api-key",  # Gateway API key, not LLM provider key
    ) as client:
        response = await client.call_model(
            agent_id="code-generation-agent",
            intent="code_generation",
            messages=[
                {"role": "system", "content": "You are a Python expert."},
                {"role": "user", "content": "Write a function to reverse a string"},
            ],
            model="claude-sonnet-4.5-20250929",  # Optional: specify model
            temperature=0.7,
            max_tokens=2000,
            correlation_id="task-12345",  # For tracking
        )

        if response.success:
            print(f"✅ Success!")
            print(f"Content: {response.content}")
            print(f"Model used: {response.model_used}")
            print(f"Tokens: {response.tokens_used}")
            print(f"Cost: ${response.cost_usd:.4f}")
            print(f"Latency: {response.latency_ms:.2f}ms")

            # Check guardrail results
            if response.input_guardrail_result:
                print(f"Input guardrails: {response.input_guardrail_result}")

            if response.output_guardrail_result:
                print(f"Output guardrails: {response.output_guardrail_result}")

            return response.content
        else:
            print(f"❌ Error: {response.error}")
            return None


# ✅ MIGRATION PATTERN - Backward-compatible wrapper
class LegacyAgentAdapter:
    """
    Adapter for legacy agents to use gateway without major refactoring

    Wraps the gateway client to match legacy agent interface.
    """

    def __init__(self, gateway_endpoint: str, agent_id: str):
        self.gateway_endpoint = gateway_endpoint
        self.agent_id = agent_id
        self.client = AIGatewayClient(endpoint=gateway_endpoint)

    async def generate_code(self, prompt: str) -> str:
        """Legacy method signature"""
        response = await self.client.call_model(
            agent_id=self.agent_id,
            intent="code_generation",
            messages=[{"role": "user", "content": prompt}],
        )

        if response.success:
            return response.content or ""
        else:
            raise RuntimeError(f"Code generation failed: {response.error}")

    async def analyze_code(self, code: str) -> str:
        """Legacy method signature"""
        response = await self.client.call_model(
            agent_id=self.agent_id,
            intent="code_analysis",
            messages=[
                {
                    "role": "user",
                    "content": f"Analyze this code:\n\n```python\n{code}\n```",
                }
            ],
        )

        if response.success:
            return response.content or ""
        else:
            raise RuntimeError(f"Code analysis failed: {response.error}")

    async def close(self):
        """Cleanup"""
        await self.client.close()


async def migration_pattern_example():
    """
    Example: Migrating legacy agent to use gateway
    """
    # Before: legacy_agent = OldCodeAgent(anthropic_key="sk-ant-...")
    # After: use adapter
    adapter = LegacyAgentAdapter(
        gateway_endpoint="https://ai-gateway.aican.internal",
        agent_id="legacy-code-agent",
    )

    try:
        # Existing code using legacy interface works unchanged!
        code = await adapter.generate_code("Write a function to sort a list")
        print(f"Generated: {code}")

        analysis = await adapter.analyze_code(code)
        print(f"Analysis: {analysis}")

    finally:
        await adapter.close()


# ✅ MULTI-PROVIDER PATTERN - Let gateway handle routing
async def multi_provider_pattern():
    """
    Let gateway handle provider selection based on strategy
    """
    async with AIGatewayClient(endpoint="https://ai-gateway.aican.internal") as client:
        # Gateway will select optimal provider based on:
        # - Cost optimization (default)
        # - Latency optimization
        # - Quality optimization
        # - Load balancing

        # Don't specify model - let gateway choose
        response = await client.call_model(
            agent_id="flexible-agent",
            intent="general_query",
            messages=[{"role": "user", "content": "What is Python?"}],
            # No model specified - gateway chooses based on routing strategy
        )

        if response.success:
            print(f"Gateway selected: {response.provider_used} / {response.model_used}")
            print(f"Response: {response.content}")


# ✅ ERROR HANDLING PATTERN
async def error_handling_pattern():
    """
    Proper error handling with gateway
    """
    async with AIGatewayClient(endpoint="https://ai-gateway.aican.internal") as client:
        response = await client.call_model(
            agent_id="my-agent",
            intent="risky_operation",
            messages=[{"role": "user", "content": "Some potentially problematic input"}],
        )

        # Always check success
        if not response.success:
            if "rate limit" in response.error.lower():
                print("⏳ Rate limited - retry with backoff")
                await asyncio.sleep(5)
                # Retry logic here

            elif "guardrail" in response.error.lower():
                print("🛡️ Guardrail violation - input/output unsafe")
                # Handle guardrail failure
                if response.input_guardrail_result:
                    print(f"Input issue: {response.input_guardrail_result}")
                if response.output_guardrail_result:
                    print(f"Output issue: {response.output_guardrail_result}")

            elif "gateway" in response.error.lower():
                print("🔴 Gateway error - check service health")
                healthy = await client.health_check()
                if not healthy:
                    print("Gateway is down!")

            else:
                print(f"❌ Unknown error: {response.error}")

        return response.success


# Main demo
async def main():
    print("=== AI Gateway Usage Examples ===\n")

    print("1. Simple convenience function:")
    try:
        result = await new_pattern_gateway_call()
        print(f"Result: {result}\n")
    except Exception as e:
        print(f"Error: {e}\n")

    print("2. Advanced pattern with full client:")
    try:
        result = await advanced_pattern_with_client()
        print(f"\n")
    except Exception as e:
        print(f"Error: {e}\n")

    print("3. Migration pattern (backward compatibility):")
    try:
        await migration_pattern_example()
        print(f"\n")
    except Exception as e:
        print(f"Error: {e}\n")

    print("4. Multi-provider pattern:")
    try:
        await multi_provider_pattern()
        print(f"\n")
    except Exception as e:
        print(f"Error: {e}\n")

    print("5. Error handling pattern:")
    try:
        await error_handling_pattern()
        print(f"\n")
    except Exception as e:
        print(f"Error: {e}\n")


if __name__ == "__main__":
    asyncio.run(main())
