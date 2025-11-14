"""
Provider Adapters - Unified interface for multiple LLM providers

Supports:
- Anthropic Claude
- OpenAI GPT
- Google Vertex AI (Gemini)
- AWS Bedrock

All adapters implement common ProviderAdapter interface for consistency.
"""

import logging
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class ProviderAdapter(ABC):
    """
    Abstract base class for LLM provider adapters

    All provider adapters must implement:
    - call_model: Execute LLM call
    - get_supported_models: List available models
    - estimate_cost: Estimate call cost
    """

    def __init__(self, name: str, api_key: Optional[str] = None):
        self.name = name
        self.api_key = api_key
        self.supported_models: List[str] = []

    @abstractmethod
    async def call_model(
        self,
        model: str,
        messages: List[Dict[str, str]],
        max_tokens: int,
        temperature: float,
        extra_config: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Call LLM model

        Args:
            model: Model identifier
            messages: List of messages (role, content)
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            extra_config: Additional provider-specific config

        Returns:
            Dict with:
                - success: bool
                - content: str (if successful)
                - error: str (if failed)
                - tokens: dict with prompt_tokens, completion_tokens
                - model: str (actual model used)
        """
        pass

    @abstractmethod
    def get_supported_models(self) -> List[str]:
        """Get list of supported models"""
        pass

    def estimate_cost(self, model: str, prompt_tokens: int, completion_tokens: int) -> float:
        """
        Estimate cost for a call

        Args:
            model: Model identifier
            prompt_tokens: Number of prompt tokens
            completion_tokens: Number of completion tokens

        Returns:
            Estimated cost in USD
        """
        # Default implementation - override in subclasses
        return 0.0


class AnthropicAdapter(ProviderAdapter):
    """Anthropic Claude provider adapter"""

    def __init__(self, api_key: str):
        super().__init__("anthropic", api_key)
        self.supported_models = [
            "claude-sonnet-4.5-20250929",
            "claude-sonnet-4-20250514",
            "claude-haiku-4-20250214",
        ]

    async def call_model(
        self,
        model: str,
        messages: List[Dict[str, str]],
        max_tokens: int,
        temperature: float,
        extra_config: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Call Anthropic Claude API"""
        try:
            from anthropic import AsyncAnthropic

            client = AsyncAnthropic(api_key=self.api_key)

            # Convert messages to Anthropic format
            anthropic_messages = []
            system_message = None

            for msg in messages:
                if msg.get("role") == "system":
                    system_message = msg.get("content", "")
                else:
                    anthropic_messages.append({
                        "role": msg.get("role", "user"),
                        "content": msg.get("content", "")
                    })

            # Make API call
            kwargs = {
                "model": model,
                "messages": anthropic_messages,
                "max_tokens": max_tokens,
                "temperature": temperature,
            }

            if system_message:
                kwargs["system"] = system_message

            if extra_config:
                kwargs.update(extra_config)

            response = await client.messages.create(**kwargs)

            # Extract content
            content = ""
            if response.content:
                for block in response.content:
                    if hasattr(block, 'text'):
                        content += block.text

            return {
                "success": True,
                "content": content,
                "tokens": {
                    "prompt_tokens": response.usage.input_tokens,
                    "completion_tokens": response.usage.output_tokens,
                    "total_tokens": response.usage.input_tokens + response.usage.output_tokens,
                },
                "model": response.model,
            }

        except Exception as e:
            logger.error(f"Anthropic API error: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
            }

    def get_supported_models(self) -> List[str]:
        return self.supported_models


class OpenAIAdapter(ProviderAdapter):
    """OpenAI GPT provider adapter"""

    def __init__(self, api_key: str):
        super().__init__("openai", api_key)
        self.supported_models = [
            "gpt-4-turbo-2024-04-09",
            "gpt-4o-2024-08-06",
            "gpt-3.5-turbo",
        ]

    async def call_model(
        self,
        model: str,
        messages: List[Dict[str, str]],
        max_tokens: int,
        temperature: float,
        extra_config: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Call OpenAI API"""
        try:
            from openai import AsyncOpenAI

            client = AsyncOpenAI(api_key=self.api_key)

            kwargs = {
                "model": model,
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature,
            }

            if extra_config:
                kwargs.update(extra_config)

            response = await client.chat.completions.create(**kwargs)

            content = response.choices[0].message.content if response.choices else ""

            return {
                "success": True,
                "content": content,
                "tokens": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens,
                },
                "model": response.model,
            }

        except Exception as e:
            logger.error(f"OpenAI API error: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
            }

    def get_supported_models(self) -> List[str]:
        return self.supported_models


class VertexAdapter(ProviderAdapter):
    """Google Vertex AI (Gemini) provider adapter"""

    def __init__(self, project_id: str, credentials_path: Optional[str] = None):
        super().__init__("google_vertex")
        self.project_id = project_id
        self.credentials_path = credentials_path
        self.supported_models = [
            "gemini-2.0-flash-exp",
            "gemini-pro",
        ]

    async def call_model(
        self,
        model: str,
        messages: List[Dict[str, str]],
        max_tokens: int,
        temperature: float,
        extra_config: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Call Google Vertex AI API"""
        try:
            # Import Vertex AI SDK
            import google.auth
            from vertexai.preview.generative_models import GenerativeModel

            # Authenticate
            if self.credentials_path:
                import os
                os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = self.credentials_path

            # Create model
            model_instance = GenerativeModel(model)

            # Convert messages to Vertex format
            # Vertex uses a different message format
            prompt = "\n\n".join([
                f"{msg.get('role', 'user')}: {msg.get('content', '')}"
                for msg in messages
            ])

            # Make API call
            response = await model_instance.generate_content_async(
                prompt,
                generation_config={
                    "max_output_tokens": max_tokens,
                    "temperature": temperature,
                }
            )

            content = response.text if response else ""

            # Note: Vertex AI doesn't always provide token counts
            return {
                "success": True,
                "content": content,
                "tokens": {
                    "prompt_tokens": 0,  # Not always available
                    "completion_tokens": 0,  # Not always available
                    "total_tokens": 0,
                },
                "model": model,
            }

        except Exception as e:
            logger.error(f"Vertex AI error: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
            }

    def get_supported_models(self) -> List[str]:
        return self.supported_models


class BedrockAdapter(ProviderAdapter):
    """AWS Bedrock provider adapter"""

    def __init__(self, region: str = "us-east-1"):
        super().__init__("aws_bedrock")
        self.region = region
        self.supported_models = [
            "anthropic.claude-3-5-sonnet-20241022-v2:0",
            "anthropic.claude-3-haiku-20240307-v1:0",
        ]

    async def call_model(
        self,
        model: str,
        messages: List[Dict[str, str]],
        max_tokens: int,
        temperature: float,
        extra_config: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Call AWS Bedrock API"""
        try:
            import boto3
            import json

            # Create Bedrock client
            bedrock = boto3.client("bedrock-runtime", region_name=self.region)

            # Convert messages to Bedrock format (Claude on Bedrock)
            bedrock_messages = []
            system_message = None

            for msg in messages:
                if msg.get("role") == "system":
                    system_message = msg.get("content", "")
                else:
                    bedrock_messages.append({
                        "role": msg.get("role", "user"),
                        "content": [{"text": msg.get("content", "")}]
                    })

            body = {
                "anthropic_version": "bedrock-2023-05-31",
                "messages": bedrock_messages,
                "max_tokens": max_tokens,
                "temperature": temperature,
            }

            if system_message:
                body["system"] = [{"text": system_message}]

            # Make API call
            response = bedrock.invoke_model(
                modelId=model,
                body=json.dumps(body)
            )

            response_body = json.loads(response['body'].read())

            content = ""
            if "content" in response_body:
                for block in response_body["content"]:
                    if "text" in block:
                        content += block["text"]

            usage = response_body.get("usage", {})

            return {
                "success": True,
                "content": content,
                "tokens": {
                    "prompt_tokens": usage.get("input_tokens", 0),
                    "completion_tokens": usage.get("output_tokens", 0),
                    "total_tokens": usage.get("input_tokens", 0) + usage.get("output_tokens", 0),
                },
                "model": model,
            }

        except Exception as e:
            logger.error(f"AWS Bedrock error: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
            }

    def get_supported_models(self) -> List[str]:
        return self.supported_models
