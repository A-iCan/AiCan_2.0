#!/usr/bin/env python3
"""
Twitter API Posting Script for Ultra Audit Launch

Posts the Ultra Audit announcement to Twitter/X via API v2.
Requires TWITTER_BEARER_TOKEN environment variable or GitHub secret.

Usage:
  export TWITTER_BEARER_TOKEN="your_token_here"
  python3 scripts/post_to_twitter.py
  
Or via GitHub Actions with secret configured.
"""
import os
import sys
import json
import urllib.request
import urllib.error

TWITTER_API_URL = "https://api.twitter.com/2/tweets"

def post_tweet(text: str, bearer_token: str) -> dict:
    """Post a tweet using Twitter API v2."""
    
    payload = json.dumps({"text": text}).encode('utf-8')
    
    headers = {
        "Authorization": f"Bearer {bearer_token}",
        "Content-Type": "application/json",
    }
    
    req = urllib.request.Request(
        TWITTER_API_URL,
        data=payload,
        headers=headers,
        method='POST'
    )
    
    try:
        with urllib.request.urlopen(req) as response:
            result = json.loads(response.read().decode('utf-8'))
            return {
                "success": True,
                "tweet_id": result.get("data", {}).get("id"),
                "result": result
            }
    except urllib.error.HTTPError as e:
        error_body = e.read().decode('utf-8')
        return {
            "success": False,
            "error": f"HTTP {e.code}: {error_body}"
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


def main():
    """Main entry point."""
    
    # Get bearer token from environment
    bearer_token = os.environ.get("TWITTER_BEARER_TOKEN")
    
    if not bearer_token:
        print("❌ ERROR: TWITTER_BEARER_TOKEN environment variable not set")
        print("")
        print("To get your Twitter API credentials:")
        print("1. Go to https://developer.twitter.com/en/portal/dashboard")
        print("2. Create a new App (or use existing)")
        print("3. Generate Bearer Token")
        print("4. Set as environment variable or GitHub secret")
        print("")
        print("Then run: export TWITTER_BEARER_TOKEN='your_token'")
        print("          python3 scripts/post_to_twitter.py")
        sys.exit(1)
    
    # Ultra Audit launch tweet
    tweet_text = """🚀 Launching Ultra Audit: Professional Storybook privacy & performance audits

✅ PII dataflow mapping
✅ Core Web Vitals analysis
✅ CI-ready fixes

$1.5k | 3-day delivery

First 3 pilots this week 👇
https://teano-uttu-9788.github.io/AiCan_2.0/ultra-audit.html"""
    
    print("📤 Posting to Twitter/X...")
    print(f"Text: {tweet_text[:100]}...")
    print("")
    
    result = post_tweet(tweet_text, bearer_token)
    
    if result["success"]:
        print(f"✅ SUCCESS! Tweet posted")
        print(f"   Tweet ID: {result['tweet_id']}")
        print(f"   URL: https://twitter.com/user/status/{result['tweet_id']}")
        return 0
    else:
        print(f"❌ FAILED to post tweet")
        print(f"   Error: {result['error']}")
        return 1


if __name__ == "__main__":
    sys.exit(main())

