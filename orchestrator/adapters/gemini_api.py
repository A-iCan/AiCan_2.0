#!/usr/bin/env python3
"""
Gemini API Adapter for API-First Automation

Provides general-purpose access to Google Generative AI (Gemini) API.
Part of API-First routing strategy (SOP v24.0).

Usage:
    from orchestrator.adapters.gemini_api import ask
    response = ask("What is the capital of France?")
"""

import os
import logging
from typing import Optional

try:
    import google.generativeai as genai
except ImportError:
    raise ImportError(
        "google-generativeai not installed. "
        "Install with: pip install google-generativeai"
    )

logger = logging.getLogger(__name__)


class GeminiAPIAdapter:
    """
    Adapter for Gemini API (general purpose).
    
    Designed for API-first automation where agents use PAYG API keys
    instead of subscription seats.
    """
    
    def __init__(
        self, 
        api_key: Optional[str] = None,
        model_name: str = "gemini-1.5-pro-latest"
    ):
        """
        Initialize Gemini API adapter.
        
        Args:
            api_key: Gemini API key (defaults to GEMINI_API_KEY env var)
            model_name: Model to use (default: gemini-1.5-pro-latest)
        """
        self.api_key = api_key or os.environ.get('GEMINI_API_KEY')
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY not provided and not in environment")
        
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel(model_name=model_name)
        self.model_name = model_name
        
        logger.info(f"Gemini API adapter initialized (model: {model_name})")
    
    def generate(
        self, 
        prompt: str,
        temperature: float = 0.2,
        max_tokens: Optional[int] = None
    ) -> str:
        """
        Generate content using Gemini API.
        
        Args:
            prompt: The prompt to send to the API
            temperature: Sampling temperature (0.0-1.0)
            max_tokens: Maximum tokens to generate (optional)
            
        Returns:
            Generated text response
        """
        try:
            generation_config = {
                "temperature": temperature,
            }
            
            if max_tokens:
                generation_config["max_output_tokens"] = max_tokens
            
            response = self.model.generate_content(
                prompt,
                generation_config=generation_config
            )
            
            return response.text
            
        except Exception as e:
            logger.error(f"Gemini API call failed: {e}")
            raise


# Convenience function matching the pattern in openai_api.py
def ask(prompt: str, model: str = "gemini-1.5-pro-latest") -> str:
    """
    Ask Gemini API a question (convenience function).
    
    Args:
        prompt: The question or prompt
        model: Model name to use
        
    Returns:
        Response text
        
    Example:
        >>> response = ask("Reply 'pong' only.")
        >>> print(response)
        pong
    """
    adapter = GeminiAPIAdapter(model_name=model)
    return adapter.generate(prompt, temperature=0.2)


# Alias for consistency with other adapters
generate = ask
