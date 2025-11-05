#!/usr/bin/env python3
"""
Smoke test for OpenAI API
Tests basic connectivity and response from OpenAI API
"""
import os
import sys

def test_openai_api():
    """Test OpenAI API connection"""
    api_key = os.environ.get("OPENAI_API_KEY")
    
    if not api_key:
        print("❌ OPENAI_API_KEY environment variable not set")
        return False
    
    try:
        from openai import OpenAI
        
        client = OpenAI(api_key=api_key)
        
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": "Reply 'pong' only."}],
            max_tokens=10
        )
        
        result = response.choices[0].message.content.strip()
        print(f"✅ OpenAI API: {result}")
        
        if "pong" in result.lower():
            return True
        else:
            print(f"⚠️  Unexpected response: {result}")
            return False
            
    except ImportError:
        print("❌ openai library not installed. Run: pip install openai")
        return False
    except Exception as e:
        print(f"❌ OpenAI API test failed: {e}")
        return False

if __name__ == "__main__":
    success = test_openai_api()
    sys.exit(0 if success else 1)
