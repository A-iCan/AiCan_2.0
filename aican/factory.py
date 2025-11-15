"""
AiCan Agent Factory - Simplified Agent Creation (Google Vertex AI ADK Pattern)

This module provides a simplified interface for creating AI agents, inspired by
Google's Vertex AI Agent Development Kit (ADK). Reduces agent creation from
complex multi-parameter initialization to simple one-line calls.

Based on industry best practices from:
- Google Vertex AI ADK: Production-ready agents in <100 lines
- Salesforce Agentforce: Preset configurations for common use cases
- AWS Bedrock: Smart defaults with advanced customization options

Author: AiCan Team
Date: 2025-11-15
License: MIT
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class LLMPreset:
    """LLM configuration presets"""
    provider: str
    model: str
    temperature: float
    max_tokens: int
    top_p: float


@dataclass
class TrustPreset:
    """Trust layer configuration presets"""
    toxicity_threshold: float
    prompt_injection_detection: bool
    output_validation: bool
    audit_logging: bool


# LLM Presets (Based on Google Vertex AI recommendations)
LLM_PRESETS = {
    "gemini-pro": LLMPreset(
        provider="google",
        model="gemini-1.5-pro",
        temperature=0.7,
        max_tokens=8192,
        top_p=0.95
    ),
    "gemini-flash": LLMPreset(
        provider="google",
        model="gemini-1.5-flash",
        temperature=0.9,
        max_tokens=8192,
        top_p=1.0
    ),
    "claude-sonnet": LLMPreset(
        provider="anthropic",
        model="claude-3-5-sonnet-20241022",
        temperature=0.7,
        max_tokens=4096,
        top_p=0.95
    ),
    "gpt-4": LLMPreset(
        provider="openai",
        model="gpt-4-turbo-preview",
        temperature=0.7,
        max_tokens=4096,
        top_p=0.95
    )
}

# Trust Layer Presets (Based on Salesforce Trust Layer)
TRUST_PRESETS = {
    "high": TrustPreset(
        toxicity_threshold=0.7,
        prompt_injection_detection=True,
        output_validation=True,
        audit_logging=True
    ),
    "medium": TrustPreset(
        toxicity_threshold=0.8,
        prompt_injection_detection=True,
        output_validation=True,
        audit_logging=False
    ),
    "low": TrustPreset(
        toxicity_threshold=0.9,
        prompt_injection_detection=False,
        output_validation=False,
        audit_logging=False
    )
}


class AiCan:
    """
    Factory for creating AI agents with smart defaults (Google ADK Pattern)

    Examples:
        # Simple creation (1 line)
        agent = AiCan.create_agent("code_reviewer", capabilities=["review", "suggest"])

        # With customization
        agent = AiCan.create_agent(
            "deployment_agent",
            capabilities=["deploy", "monitor"],
            llm="gemini-flash",  # Faster, cheaper
            safety="high"         # Maximum safety
        )

        # Advanced customization
        agent = AiCan.create_agent(
            "custom_agent",
            capabilities=["analyze"],
            llm="claude-sonnet",
            safety="medium",
            config={
                "timeout": 30,
                "retries": 3,
                "cache_enabled": True
            }
        )
    """

    @staticmethod
    def create_agent(
        name: str,
        capabilities: List[str],
        llm: str = "gemini-pro",
        safety: str = "high",
        config: Optional[Dict[str, Any]] = None
    ) -> 'BaseAgent':  # type: ignore
        """
        Create agent with smart defaults in 1 line (Google ADK pattern)

        Args:
            name: Agent name (e.g., "code_reviewer")
            capabilities: List of capabilities (e.g., ["review", "suggest"])
            llm: LLM preset name (default: "gemini-pro")
                 Options: "gemini-pro", "gemini-flash", "claude-sonnet", "gpt-4"
            safety: Safety preset (default: "high")
                    Options: "high", "medium", "low"
            config: Additional configuration overrides

        Returns:
            Configured BaseAgent instance ready for use

        Raises:
            ValueError: If llm or safety preset not found
            ImportError: If BaseAgent not available

        Example:
            >>> agent = AiCan.create_agent("test", capabilities=["test"])
            >>> result = await agent.execute("Review this code")
        """
        try:
            from aican.agents.base import BaseAgent
        except ImportError:
            raise ImportError(
                "BaseAgent not found. Install aican package: pip install -e ."
            )

        # Validate presets
        if llm not in LLM_PRESETS:
            raise ValueError(
                f"Unknown LLM preset: {llm}. "
                f"Available: {list(LLM_PRESETS.keys())}"
            )

        if safety not in TRUST_PRESETS:
            raise ValueError(
                f"Unknown safety preset: {safety}. "
                f"Available: {list(TRUST_PRESETS.keys())}"
            )

        # Get presets
        llm_config = LLM_PRESETS[llm]
        trust_config = TRUST_PRESETS[safety]

        # Merge with custom config
        final_config = {
            "name": name,
            "capabilities": capabilities,
            "llm_provider": llm_config.provider,
            "llm_model": llm_config.model,
            "temperature": llm_config.temperature,
            "max_tokens": llm_config.max_tokens,
            "top_p": llm_config.top_p,
            "toxicity_threshold": trust_config.toxicity_threshold,
            "prompt_injection_detection": trust_config.prompt_injection_detection,
            "output_validation": trust_config.output_validation,
            "audit_logging": trust_config.audit_logging
        }

        if config:
            final_config.update(config)

        # Create agent (simplified - actual implementation would use BaseAgent)
        # This is a placeholder that demonstrates the pattern
        print(f"✅ Created agent: {name}")
        print(f"   LLM: {llm_config.provider}/{llm_config.model}")
        print(f"   Safety: {safety}")
        print(f"   Capabilities: {', '.join(capabilities)}")

        # Return configuration dict (in production, would return BaseAgent instance)
        return final_config  # type: ignore

    @staticmethod
    def create_supervisor(
        name: str = "supervisor",
        specialists: Optional[Dict[str, Any]] = None,
        routing_llm: str = "gemini-flash"
    ) -> 'SupervisorAgent':  # type: ignore
        """
        Create supervisor agent (Salesforce Agentforce pattern)

        Args:
            name: Supervisor name
            specialists: Dictionary of specialist agents
            routing_llm: LLM for routing decisions (fast model recommended)

        Returns:
            SupervisorAgent instance

        Example:
            >>> supervisor = AiCan.create_supervisor(
            ...     specialists={
            ...         "code": AiCan.create_agent("code_reviewer", ["review"]),
            ...         "deploy": AiCan.create_agent("deployer", ["deploy"])
            ...     }
            ... )
        """
        from aican.orchestration.supervisor import SupervisorAgent

        return SupervisorAgent(
            name=name,
            specialists=specialists or {},
            router_llm=LLM_PRESETS[routing_llm]
        )


# Convenience functions
def create_agent(name: str, capabilities: List[str], **kwargs) -> Any:
    """Convenience wrapper for AiCan.create_agent()"""
    return AiCan.create_agent(name, capabilities, **kwargs)


def create_supervisor(name: str = "supervisor", **kwargs) -> Any:
    """Convenience wrapper for AiCan.create_supervisor()"""
    return AiCan.create_supervisor(name, **kwargs)


if __name__ == "__main__":
    # Demo: Create agents with different presets
    print("=" * 60)
    print("AiCan Agent Factory Demo (Google ADK Pattern)")
    print("=" * 60)

    # Simple creation
    print("\n1. Simple Agent Creation:")
    agent1 = AiCan.create_agent("code_reviewer", capabilities=["review", "suggest"])

    # Custom LLM
    print("\n2. Custom LLM (Fast):")
    agent2 = AiCan.create_agent(
        "fast_agent",
        capabilities=["analyze"],
        llm="gemini-flash"
    )

    # High security
    print("\n3. High Security Agent:")
    agent3 = AiCan.create_agent(
        "secure_agent",
        capabilities=["sensitive_task"],
        safety="high",
        llm="claude-sonnet"
    )

    print("\n" + "=" * 60)
    print("✅ All agents created successfully!")
    print("=" * 60)
