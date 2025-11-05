#!/usr/bin/env python3
"""
Smoke test for Anthropic API
Tests basic connectivity and response from Claude API
"""
import os
import sys

def test_anthropic_api():
    """Test Anthropic API connection"""
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    
    if not api_key:
        print("❌ ANTHROPIC_API_KEY environment variable not set")
        return False
    
    try:
        from anthropic import Anthropic
        
        client = Anthropic(api_key=api_key)
        
        message = client.messages.create(
            model="claude-3-5-haiku-latest",
            max_tokens=20,
            messages=[{"role": "user", "content": "Reply 'pong' only."}]
        )
        
        result = message.content[0].text.strip()
        print(f"✅ Anthropic API: {result}")
        
        if "pong" in result.lower():
            return True
        else:
            print(f"⚠️  Unexpected response: {result}")
            return False
            
    except ImportError:
        print("❌ anthropic library not installed. Run: pip install anthropic")
        return False
    except Exception as e:
        print(f"❌ Anthropic API test failed: {e}")
        return False

if __name__ == "__main__":
    success = test_anthropic_api()
    sys.exit(0 if success else 1)
