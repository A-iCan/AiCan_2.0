#!/usr/bin/env python3
"""
Smoke test for Google Gemini API
Tests basic connectivity and response from Gemini API
"""
import os
import sys

def test_gemini_api():
    """Test Gemini API connection"""
    api_key = os.environ.get("GEMINI_API_KEY")
    
    if not api_key:
        print("❌ GEMINI_API_KEY environment variable not set")
        return False
    
    try:
        import google.generativeai as genai
        
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-1.5-pro-latest")
        
        response = model.generate_content("Reply 'pong' only.")
        result = response.text.strip()
        
        print(f"✅ Gemini API: {result}")
        
        if "pong" in result.lower():
            return True
        else:
            print(f"⚠️  Unexpected response: {result}")
            return False
            
    except ImportError:
        print("❌ google-generativeai library not installed. Run: pip install google-generativeai")
        return False
    except Exception as e:
        print(f"❌ Gemini API test failed: {e}")
        return False

if __name__ == "__main__":
    success = test_gemini_api()
    sys.exit(0 if success else 1)
