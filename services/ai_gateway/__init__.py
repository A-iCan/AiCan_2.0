"""
AI Gateway Service - Central LLM Trust Layer

Implements industry best practices from:
- Salesforce Einstein Trust Layer & Agentforce Trust Layer
- Google SAIF (Secure AI Framework) & Model Armor
- AWS Bedrock Guardrails (ApplyGuardrail API pattern)
- Meta's Llama Guard safety classifiers

Architecture:
- Single audited entrypoint for all LLM calls
- Provider-agnostic abstraction
- Input/output guardrails
- PII masking and zero-retention modes
- Comprehensive audit trail
- Cost tracking and rate limiting
"""

from .gateway import AIGateway, AIGatewayConfig
from .client import AIGatewayClient
from .guardrails import GuardrailEngine, GuardrailResult
from .providers import ProviderAdapter, AnthropicAdapter, OpenAIAdapter, VertexAdapter, BedrockAdapter

__all__ = [
    "AIGateway",
    "AIGatewayConfig",
    "AIGatewayClient",
    "GuardrailEngine",
    "GuardrailResult",
    "ProviderAdapter",
    "AnthropicAdapter",
    "OpenAIAdapter",
    "VertexAdapter",
    "BedrockAdapter",
]

__version__ = "3.0.0"
