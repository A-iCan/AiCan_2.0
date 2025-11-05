#!/usr/bin/env python3
"""
Anthropic API Adapter for API-First Automation

Provides access to Anthropic Claude API using official Python SDK.
Part of API-First routing strategy (SOP v24.0).

Usage:
    from orchestrator.adapters.anthropic_api import ask
    response = ask("What is the capital of France?")
"""

import os
import logging
from typing import Optional

try:
    from anthropic import Anthropic
except ImportError:
    raise ImportError(
        "anthropic not installed. "
        "Install with: pip install anthropic"
    )

logger = logging.getLogger(__name__)


class AnthropicAPIAdapter:
    """
    Adapter for Anthropic Claude API (general purpose).
    
    Designed for API-first automation where agents use PAYG API keys
    instead of subscription seats.
    """
    
    def __init__(
        self, 
        api_key: Optional[str] = None,
        model_name: str = "claude-3-5-haiku-latest"
    ):
        """
        Initialize Anthropic API adapter.
        
        Args:
            api_key: Anthropic API key (defaults to ANTHROPIC_API_KEY env var)
            model_name: Model to use (default: claude-3-5-haiku-latest)
        """
        self.api_key = api_key or os.environ.get('ANTHROPIC_API_KEY')
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY not provided and not in environment")
        
        self.client = Anthropic(api_key=self.api_key)
        self.model_name = model_name
        
        logger.info(f"Anthropic API adapter initialized (model: {model_name})")
    
    def generate(
        self, 
        prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 1024
    ) -> str:
        """
        Generate content using Anthropic API.
        
        Args:
            prompt: The prompt to send to the API
            temperature: Sampling temperature (0.0-1.0)
            max_tokens: Maximum tokens to generate
            
        Returns:
            Generated text response
        """
        try:
            message = self.client.messages.create(
                model=self.model_name,
                max_tokens=max_tokens,
                temperature=temperature,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            return message.content[0].text
            
        except Exception as e:
            logger.error(f"Anthropic API call failed: {e}")
            raise


# Convenience function matching the pattern in openai_api.py and gemini_api.py
def ask(prompt: str, model: str = "claude-3-5-haiku-latest") -> str:
    """
    Ask Claude API a question (convenience function).
    
    Args:
        prompt: The question or prompt
        model: Model name to use (haiku, sonnet, or opus variant)
        
    Returns:
        Response text
        
    Example:
        >>> response = ask("Reply 'pong' only.")
        >>> print(response)
        pong
    """
    adapter = AnthropicAPIAdapter(model_name=model)
    return adapter.generate(prompt, temperature=0.2)


# Alias for consistency with other adapters
generate = ask
