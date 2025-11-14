#!/usr/bin/env python3
"""
Reddit API Posting Script for Ultra Audit Launch

Posts to r/reactjs and r/webdev via Reddit API.
Requires REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET, REDDIT_USERNAME, REDDIT_PASSWORD.

Usage:
  export REDDIT_CLIENT_ID="your_client_id"
  export REDDIT_CLIENT_SECRET="your_secret"
  export REDDIT_USERNAME="your_username"
  export REDDIT_PASSWORD="your_password"
  python3 scripts/post_to_reddit.py
"""
import os
import sys
import json
import urllib.request
import urllib.parse
import urllib.error
import base64

REDDIT_AUTH_URL = "https://www.reddit.com/api/v1/access_token"
REDDIT_API_URL = "https://oauth.reddit.com/api/submit"

def get_access_token(client_id: str, client_secret: str, username: str, password: str) -> str:
    """Get Reddit OAuth access token."""
    
    auth = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
    
    data = urllib.parse.urlencode({
        "grant_type": "password",
        "username": username,
        "password": password
    }).encode()
    
    headers = {
        "Authorization": f"Basic {auth}",
        "Content-Type": "application/x-www-form-urlencoded",
        "User-Agent": "UltraAuditBot/1.0"
    }
    
    req = urllib.request.Request(REDDIT_AUTH_URL, data=data, headers=headers)
    
    try:
        with urllib.request.urlopen(req) as response:
            result = json.loads(response.read().decode())
            return result.get("access_token")
    except Exception as e:
        print(f"❌ Failed to get access token: {e}")
        sys.exit(1)


def post_to_subreddit(subreddit: str, title: str, text: str, url: str, access_token: str) -> dict:
    """Post to a subreddit."""
    
    # Reddit requires either URL or text, not both for link posts
    # We'll do a text post with the URL in the body
    data = urllib.parse.urlencode({
        "sr": subreddit,
        "kind": "self",  # text post
        "title": title,
        "text": f"{text}\n\nLearn more: {url}",
        "api_type": "json"
    }).encode()
    
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/x-www-form-urlencoded",
        "User-Agent": "UltraAuditBot/1.0"
    }
    
    req = urllib.request.Request(REDDIT_API_URL, data=data, headers=headers)
    
    try:
        with urllib.request.urlopen(req) as response:
            result = json.loads(response.read().decode())
            if result.get("json", {}).get("errors"):
                return {
                    "success": False,
                    "error": result["json"]["errors"]
                }
            return {
                "success": True,
                "url": result.get("json", {}).get("data", {}).get("url"),
                "result": result
            }
    except urllib.error.HTTPError as e:
        return {
            "success": False,
            "error": f"HTTP {e.code}: {e.read().decode()}"
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


def main():
    """Main entry point."""
    
    # Get credentials from environment
    client_id = os.environ.get("REDDIT_CLIENT_ID")
    client_secret = os.environ.get("REDDIT_CLIENT_SECRET")
    username = os.environ.get("REDDIT_USERNAME")
    password = os.environ.get("REDDIT_PASSWORD")
    
    if not all([client_id, client_secret, username, password]):
        print("❌ ERROR: Missing Reddit API credentials")
        print("")
        print("Required environment variables:")
        print("  - REDDIT_CLIENT_ID")
        print("  - REDDIT_CLIENT_SECRET")
        print("  - REDDIT_USERNAME")
        print("  - REDDIT_PASSWORD")
        print("")
        print("To get credentials:")
        print("1. Go to https://www.reddit.com/prefs/apps")
        print("2. Create a new app (script type)")
        print("3. Save client_id and client_secret")
        print("")
        sys.exit(1)
    
    # Get access token
    print("🔐 Getting Reddit access token...")
    access_token = get_access_token(client_id, client_secret, username, password)
    print("✅ Access token obtained")
    print("")
    
    # Ultra Audit post content
    title = "Ultra Audit: Professional Storybook Privacy & Performance Audits"
    text = """We built a high-end audit service for Storybook components, focusing on privacy compliance and UX performance.

🔍 What we audit:
• PII exposure & tracker risks
• Core Web Vitals (CLS, LCP, INP)
• Accessibility gaps
• Performance bottlenecks

📦 What you get:
• Complete privacy dataflow map
• Tracker risk matrix with remediation
• Before/after performance metrics
• CI-ready fix PRs

💰 Pricing: $1,500 (3-day delivery) | $2,500 (rush, 24hr)

Looking for 3 pilot teams this week. DM for demo audit."""
    
    url = "https://teano-uttu-9788.github.io/AiCan_2.0/ultra-audit.html"
    
    # Post to r/reactjs
    print("📤 Posting to r/reactjs...")
    result_react = post_to_subreddit("reactjs", title, text, url, access_token)
    
    if result_react["success"]:
        print(f"✅ SUCCESS! Posted to r/reactjs")
        print(f"   URL: {result_react['url']}")
    else:
        print(f"❌ FAILED to post to r/reactjs")
        print(f"   Error: {result_react['error']}")
    
    print("")
    
    # Post to r/webdev
    print("📤 Posting to r/webdev...")
    result_webdev = post_to_subreddit("webdev", title, text, url, access_token)
    
    if result_webdev["success"]:
        print(f"✅ SUCCESS! Posted to r/webdev")
        print(f"   URL: {result_webdev['url']}")
    else:
        print(f"❌ FAILED to post to r/webdev")
        print(f"   Error: {result_webdev['error']}")
    
    print("")
    print("═" * 60)
    
    if result_react["success"] and result_webdev["success"]:
        print("✅ Both Reddit posts successful!")
        return 0
    elif result_react["success"] or result_webdev["success"]:
        print("⚠️ Partial success - check errors above")
        return 0
    else:
        print("❌ Both posts failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())

