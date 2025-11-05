#!/usr/bin/env python3
"""
API Smoke Tests for API-First Automation

Tests connectivity and basic functionality of all three API providers:
- Google Generative AI (Gemini)
- Anthropic (Claude)
- OpenAI

Usage:
    python scripts/api_smoke_tests.py
    
Environment variables required:
    GEMINI_API_KEY
    ANTHROPIC_API_KEY
    OPENAI_API_KEY
"""

import os
import sys
from typing import Tuple

def test_gemini() -> Tuple[bool, str]:
    """Test Gemini API connectivity."""
    try:
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            return False, "GEMINI_API_KEY not set"
        
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-1.5-pro-latest")
        response = model.generate_content("Reply 'pong' only.")
        result = response.text.strip()
        
        if "pong" in result.lower():
            return True, f"✅ Gemini: {result}"
        else:
            return False, f"❌ Gemini: Unexpected response: {result}"
            
    except Exception as e:
        return False, f"❌ Gemini: {str(e)}"


def test_anthropic() -> Tuple[bool, str]:
    """Test Anthropic API connectivity."""
    try:
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            return False, "ANTHROPIC_API_KEY not set"
        
        from anthropic import Anthropic
        client = Anthropic(api_key=api_key)
        message = client.messages.create(
            model="claude-3-5-haiku-latest",
            max_tokens=20,
            messages=[{"role": "user", "content": "Reply 'pong' only."}]
        )
        result = message.content[0].text.strip()
        
        if "pong" in result.lower():
            return True, f"✅ Anthropic: {result}"
        else:
            return False, f"❌ Anthropic: Unexpected response: {result}"
            
    except Exception as e:
        return False, f"❌ Anthropic: {str(e)}"


def test_openai() -> Tuple[bool, str]:
    """Test OpenAI API connectivity."""
    try:
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            return False, "OPENAI_API_KEY not set"
        
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": "Reply 'pong' only."}]
        )
        result = response.choices[0].message.content.strip()
        
        if "pong" in result.lower():
            return True, f"✅ OpenAI: {result}"
        else:
            return False, f"❌ OpenAI: Unexpected response: {result}"
            
    except Exception as e:
        return False, f"❌ OpenAI: {str(e)}"


def main():
    """Run all smoke tests."""
    print("=" * 60)
    print("API Smoke Tests - API-First Automation")
    print("=" * 60)
    print()
    
    tests = [
        ("Gemini API", test_gemini),
        ("Anthropic API", test_anthropic),
        ("OpenAI API", test_openai),
    ]
    
    results = []
    for name, test_func in tests:
        print(f"Testing {name}...")
        success, message = test_func()
        print(f"  {message}")
        results.append(success)
        print()
    
    print("=" * 60)
    passed = sum(results)
    total = len(results)
    print(f"Results: {passed}/{total} tests passed")
    print("=" * 60)
    
    if passed == total:
        print("\n✅ All API smoke tests PASSED")
        return 0
    else:
        print(f"\n❌ {total - passed} test(s) FAILED")
        print("\nTroubleshooting:")
        print("1. Ensure all API keys are set in environment variables")
        print("2. Check API key validity")
        print("3. Verify network connectivity")
        print("4. Install required packages:")
        print("   pip install google-generativeai anthropic openai")
        return 1


if __name__ == "__main__":
    sys.exit(main())
