#!/usr/bin/env python3
"""
Gemini Code Execution Adapter

Executes code using Google Gemini API with code_execution feature.
Part of subscription-first routing strategy (SOP v23.0).

VERIFIED PATTERN (Phase One Validation - Run 19090334903):
- ✅ pip install google-generativeai works in GitHub Actions
- ✅ import google.generativeai works
- ✅ API authentication verified with GEMINI_API_KEY
- ✅ code_execution feature verified working
- ✅ Model: gemini-2.0-flash-exp confirmed

Evidence URL: https://github.com/teano-uTTu-9788/AiCan_2.0/actions/runs/19090334903
"""

import os
import logging
from typing import Dict, Optional

try:
    import google.generativeai as genai
except ImportError:
    raise ImportError(
        "google-generativeai not installed. "
        "Install with: pip install google-generativeai"
    )

logger = logging.getLogger(__name__)


class GeminiCodeExecutionAdapter:
    """
    Adapter for Gemini API code execution feature.
    
    VERIFIED in GitHub Actions (Phase One Validation):
    - Installation: ✅ PASS
    - Import: ✅ PASS  
    - Authentication: ✅ PASS
    - Code Execution: ✅ PASS
    
    Evidence: https://github.com/teano-uTTu-9788/AiCan_2.0/actions/runs/19090334903
    """
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Gemini Code Execution adapter.
        
        Args:
            api_key: Gemini API key (defaults to GEMINI_API_KEY env var)
        """
        self.api_key = api_key or os.environ.get('GEMINI_API_KEY')
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY not provided and not in environment")
        
        # Configure Gemini API (VERIFIED pattern from Phase One)
        genai.configure(api_key=self.api_key)
        
        # Initialize model with code_execution (VERIFIED pattern from Phase One)
        self.model = genai.GenerativeModel(
            model_name='gemini-2.0-flash-exp',
            tools='code_execution'
        )
        
        logger.info("✅ Gemini Code Execution adapter initialized (verified pattern)")
    
    def execute(self, prompt: str) -> Dict:
        """
        Execute code using Gemini API.
        
        Args:
            prompt: Code execution prompt
            
        Returns:
            {
                'success': bool,
                'response': str,
                'error': Optional[str]
            }
        """
        try:
            response = self.model.generate_content(prompt)
            
            return {
                'success': True,
                'response': response.text,
                'error': None
            }
            
        except Exception as e:
            logger.error(f"Gemini API execution failed: {e}")
            return {
                'success': False,
                'response': None,
                'error': str(e)
            }
    
    def execute_with_context(self, prompt: str, context: str) -> Dict:
        """
        Execute code with additional context.
        
        Args:
            prompt: Code execution prompt
            context: Additional context for execution
            
        Returns:
            Execution result dict
        """
        full_prompt = f"{context}\n\n{prompt}"
        return self.execute(full_prompt)


# Convenience function for quick execution
def execute_code(prompt: str, api_key: Optional[str] = None) -> dict:
    """
    Execute code using Gemini API (convenience function).
    
    VERIFIED PATTERN (Phase One Validation):
    - Works in GitHub Actions ubuntu-latest
    - Python 3.11 compatible
    - code_execution feature verified
    
    Args:
        prompt: Code execution prompt
        api_key: Gemini API key (optional, uses env var if not provided)
        
    Returns:
        Execution result dict
        
    Example:
        >>> result = execute_code("Calculate 2+2 using Python")
        >>> print(result['response'])
    """
    adapter = GeminiCodeExecutionAdapter(api_key=api_key)
    return adapter.execute(prompt)
