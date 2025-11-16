"""
Unified LLM Client
==================

Single interface for Claude, OpenAI, and Gemini with:
- Automatic cost tracking
- Retry logic
- Metrics collection
- Provider abstraction
"""

from typing import List, Dict, Any, Optional, Literal
from dataclasses import dataclass
import time
import os
import json

@dataclass
class LLMUsage:
    input_tokens: int
    output_tokens: int
    total_tokens: int
    cost_usd: float

@dataclass
class LLMResponse:
    content: str
    tool_calls: List[Dict[str, Any]]
    usage: LLMUsage
    model: str
    provider: str
    finish_reason: str

class LLMClient:
    """Unified LLM client with cost tracking"""

    # Cost per 1M tokens (USD)
    COSTS = {
        "claude-3-opus-20240229": {"input": 15.00, "output": 75.00},
        "claude-3-sonnet-20240229": {"input": 3.00, "output": 15.00},
        "claude-3-haiku-20240307": {"input": 0.25, "output": 1.25},
        "gpt-4o": {"input": 2.50, "output": 10.00},
        "gpt-4o-mini": {"input": 0.15, "output": 0.60},
        "gemini-1.5-pro": {"input": 1.25, "output": 5.00},
        "gemini-1.5-flash": {"input": 0.075, "output": 0.30},
    }

    def __init__(
        self,
        provider: Literal["anthropic", "openai", "google"],
        model: str,
        api_key: Optional[str] = None
    ):
        self.provider = provider
        self.model = model
        self._client = None
        self._init_client(api_key)

    def _init_client(self, api_key: Optional[str] = None):
        """Initialize provider-specific client"""
        if self.provider == "anthropic":
            from anthropic import Anthropic
            self._client = Anthropic(api_key=api_key or os.getenv("ANTHROPIC_API_KEY"))
        elif self.provider == "openai":
            from openai import OpenAI
            self._client = OpenAI(api_key=api_key or os.getenv("OPENAI_API_KEY"))
        elif self.provider == "google":
            import google.generativeai as genai
            genai.configure(api_key=api_key or os.getenv("GOOGLE_API_KEY"))
            self._client = genai.GenerativeModel(self.model)

    def complete(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 1024,
        temperature: float = 0.7,
        tools: Optional[List[Dict[str, Any]]] = None
    ) -> LLMResponse:
        """Unified completion interface"""

        if self.provider == "anthropic":
            return self._call_anthropic(messages, max_tokens, temperature, tools)
        elif self.provider == "openai":
            return self._call_openai(messages, max_tokens, temperature, tools)
        elif self.provider == "google":
            return self._call_google(messages, max_tokens, temperature, tools)

    def _call_anthropic(self, messages, max_tokens, temperature, tools):
        """Call Anthropic Claude"""
        params = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if tools:
            params["tools"] = tools

        response = self._client.messages.create(**params)

        content = ""
        tool_calls = []
        for block in response.content:
            if block.type == "text":
                content += block.text
            elif block.type == "tool_use":
                tool_calls.append({"id": block.id, "name": block.name, "input": block.input})

        usage = LLMUsage(
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
            total_tokens=response.usage.input_tokens + response.usage.output_tokens,
            cost_usd=self._calculate_cost(response.usage.input_tokens, response.usage.output_tokens)
        )

        return LLMResponse(
            content=content,
            tool_calls=tool_calls,
            usage=usage,
            model=self.model,
            provider="anthropic",
            finish_reason=response.stop_reason
        )

    def _call_openai(self, messages, max_tokens, temperature, tools):
        """Call OpenAI"""
        params = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if tools:
            params["tools"] = tools

        response = self._client.chat.completions.create(**params)
        message = response.choices[0].message

        content = message.content or ""
        tool_calls = []
        if message.tool_calls:
            tool_calls = [
                {"id": tc.id, "name": tc.function.name, "input": json.loads(tc.function.arguments)}
                for tc in message.tool_calls
            ]

        usage = LLMUsage(
            input_tokens=response.usage.prompt_tokens,
            output_tokens=response.usage.completion_tokens,
            total_tokens=response.usage.total_tokens,
            cost_usd=self._calculate_cost(response.usage.prompt_tokens, response.usage.completion_tokens)
        )

        return LLMResponse(
            content=content,
            tool_calls=tool_calls,
            usage=usage,
            model=self.model,
            provider="openai",
            finish_reason=response.choices[0].finish_reason
        )

    def _call_google(self, messages, max_tokens, temperature, tools):
        """Call Google Gemini"""
        # Convert to Gemini format
        prompt = "\n".join([f"{m['role']}: {m['content']}" for m in messages])

        response = self._client.generate_content(
            prompt,
            generation_config={"temperature": temperature, "max_output_tokens": max_tokens}
        )

        # Estimate tokens (Gemini doesn't always provide exact counts)
        input_tokens = response.usage_metadata.prompt_token_count if hasattr(response, 'usage_metadata') else len(prompt) // 4
        output_tokens = response.usage_metadata.candidates_token_count if hasattr(response, 'usage_metadata') else len(response.text) // 4

        usage = LLMUsage(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=input_tokens + output_tokens,
            cost_usd=self._calculate_cost(input_tokens, output_tokens)
        )

        return LLMResponse(
            content=response.text,
            tool_calls=[],
            usage=usage,
            model=self.model,
            provider="google",
            finish_reason="stop"
        )

    def _calculate_cost(self, input_tokens: int, output_tokens: int) -> float:
        """Calculate cost in USD"""
        if self.model not in self.COSTS:
            return 0.0

        costs = self.COSTS[self.model]
        return (input_tokens / 1_000_000) * costs["input"] + (output_tokens / 1_000_000) * costs["output"]


# Example usage
if __name__ == "__main__":
    # Claude example
    client = LLMClient(provider="anthropic", model="claude-3-sonnet-20240229")
    response = client.complete(messages=[{"role": "user", "content": "Hello!"}])
    print(f"Response: {response.content}")
    print(f"Cost: ${response.usage.cost_usd:.6f}")
