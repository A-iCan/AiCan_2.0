#!/usr/bin/env python3
"""
Gemini Code Execution Adapter

Uses Google Gemini API with code_execution feature.
This is a DOCUMENTED, COMPLIANT subscription feature.

Reference: https://ai.google.dev/gemini-api/docs/code-execution
"""

import os
import json
from typing import Dict, Optional

try:
    import google.generativeai as genai
except ImportError:
    genai = None


def available() -> bool:
    """Check if Gemini API is available"""
    if genai is None:
        return False
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    return bool(api_key)


def configure():
    """Configure Gemini API client"""
    if not available():
        raise RuntimeError("Gemini API not available. Set GEMINI_API_KEY or GOOGLE_API_KEY.")
    
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    genai.configure(api_key=api_key)


def execute_code_task(task: Dict) -> Dict:
    """
    Execute code-related task using Gemini with code_execution.
    
    Args:
        task: {
            "description": str,
            "code_context": Optional[str],
            "language": Optional[str]
        }
    
    Returns:
        {
            "ok": bool,
            "result": str,
            "execution_output": Optional[str],
            "model": str,
            "features_used": List[str]
        }
    """
    configure()
    
    # Use Gemini 2.0 Flash with code execution
    model = genai.GenerativeModel(
        model_name='gemini-2.0-flash-exp',
        tools='code_execution'  # Enable code execution feature
    )
    
    # Build prompt
    prompt = f"""
Task: {task['description']}

{f"Code Context:\n{task.get('code_context', '')}" if task.get('code_context') else ''}

{f"Language: {task.get('language', 'Python')}" if task.get('language') else ''}

Please analyze and provide a solution. Use code execution to verify your approach.
"""
    
    try:
        response = model.generate_content(prompt)
        
        # Extract execution results if any
        execution_output = None
        if hasattr(response, 'candidates') and response.candidates:
            candidate = response.candidates[0]
            if hasattr(candidate, 'content') and hasattr(candidate.content, 'parts'):
                for part in candidate.content.parts:
                    if hasattr(part, 'executable_code'):
                        execution_output = {
                            "code": part.executable_code.code,
                            "language": part.executable_code.language
                        }
                    elif hasattr(part, 'code_execution_result'):
                        if execution_output:
                            execution_output["result"] = part.code_execution_result.output
        
        return {
            "ok": True,
            "result": response.text,
            "execution_output": execution_output,
            "model": "gemini-2.0-flash-exp",
            "features_used": ["code_execution"],
            "marginal_cost": 0.0  # Covered by Google AI Studio subscription
        }
    
    except Exception as e:
        return {
            "ok": False,
            "error": str(e),
            "model": "gemini-2.0-flash-exp",
            "features_used": ["code_execution"]
        }


def ask_with_grounding(prompt: str, search: bool = True) -> Dict:
    """
    Ask Gemini with optional grounding (search).
    
    Args:
        prompt: The question/task
        search: Enable Google Search grounding
    
    Returns:
        {
            "ok": bool,
            "result": str,
            "grounding_sources": Optional[List[str]],
            "model": str
        }
    """
    configure()
    
    # Use Gemini with grounding
    tools = ['google_search_retrieval'] if search else []
    model = genai.GenerativeModel(
        model_name='gemini-2.0-flash-exp',
        tools=tools
    )
    
    try:
        response = model.generate_content(prompt)
        
        # Extract grounding sources if available
        grounding_sources = []
        if hasattr(response, 'candidates') and response.candidates:
            candidate = response.candidates[0]
            if hasattr(candidate, 'grounding_metadata'):
                for chunk in getattr(candidate.grounding_metadata, 'grounding_chunks', []):
                    if hasattr(chunk, 'web'):
                        grounding_sources.append(chunk.web.uri)
        
        return {
            "ok": True,
            "result": response.text,
            "grounding_sources": grounding_sources if grounding_sources else None,
            "model": "gemini-2.0-flash-exp",
            "features_used": ["grounding"] if search else [],
            "marginal_cost": 0.0  # Covered by subscription
        }
    
    except Exception as e:
        return {
            "ok": False,
            "error": str(e),
            "model": "gemini-2.0-flash-exp"
        }


# Example usage
if __name__ == "__main__":
    if available():
        # Test code execution
        task = {
            "description": "Calculate the sum of squares of first 10 numbers",
            "language": "python"
        }
        result = execute_code_task(task)
        print("Code Execution Test:")
        print(json.dumps(result, indent=2))
        
        # Test grounding
        result = ask_with_grounding("What are the latest Python 3.13 features?", search=True)
        print("\nGrounding Test:")
        print(json.dumps(result, indent=2))
    else:
        print("Gemini API not available. Set GEMINI_API_KEY or GOOGLE_API_KEY.")

