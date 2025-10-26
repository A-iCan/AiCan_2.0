#!/usr/bin/env python3
"""
LinkedIn API Posting Script for Ultra Audit Launch

Posts professional announcement to LinkedIn via API.
Requires LINKEDIN_ACCESS_TOKEN.

Usage:
  export LINKEDIN_ACCESS_TOKEN="your_token"
  python3 scripts/post_to_linkedin.py
"""
import os
import sys
import json
import urllib.request
import urllib.error

LINKEDIN_API_URL = "https://api.linkedin.com/v2/ugcPosts"
LINKEDIN_ME_URL = "https://api.linkedin.com/v2/me"

def get_user_urn(access_token: str) -> str:
    """Get LinkedIn user URN."""
    
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }
    
    req = urllib.request.Request(LINKEDIN_ME_URL, headers=headers)
    
    try:
        with urllib.request.urlopen(req) as response:
            result = json.loads(response.read().decode())
            return f"urn:li:person:{result['id']}"
    except Exception as e:
        print(f"❌ Failed to get user info: {e}")
        sys.exit(1)


def post_to_linkedin(text: str, access_token: str) -> dict:
    """Post to LinkedIn feed."""
    
    user_urn = get_user_urn(access_token)
    
    payload = {
        "author": user_urn,
        "lifecycleState": "PUBLISHED",
        "specificContent": {
            "com.linkedin.ugc.ShareContent": {
                "shareCommentary": {
                    "text": text
                },
                "shareMediaCategory": "NONE"
            }
        },
        "visibility": {
            "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
        }
    }
    
    data = json.dumps(payload).encode('utf-8')
    
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
        "X-Restli-Protocol-Version": "2.0.0"
    }
    
    req = urllib.request.Request(LINKEDIN_API_URL, data=data, headers=headers)
    
    try:
        with urllib.request.urlopen(req) as response:
            result = json.loads(response.read().decode())
            return {
                "success": True,
                "post_id": result.get("id"),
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
    
    access_token = os.environ.get("LINKEDIN_ACCESS_TOKEN")
    
    if not access_token:
        print("❌ ERROR: LINKEDIN_ACCESS_TOKEN environment variable not set")
        print("")
        print("To get LinkedIn API access:")
        print("1. Go to https://www.linkedin.com/developers/apps")
        print("2. Create a new App")
        print("3. Add 'w_member_social' permission")
        print("4. Generate Access Token")
        print("")
        print("Then run: export LINKEDIN_ACCESS_TOKEN='your_token'")
        print("          python3 scripts/post_to_linkedin.py")
        sys.exit(1)
    
    # Ultra Audit LinkedIn announcement
    post_text = """I'm excited to announce the launch of Ultra Audit — a professional service for teams who need deep insights into their Storybook components' privacy and performance characteristics.

After working with several design systems teams, I noticed a recurring pattern: Storybooks often inadvertently expose PII, load unnecessary trackers, and suffer from performance regressions that go unnoticed until production.

Ultra Audit provides:
🔍 Complete PII dataflow mapping
🎯 Tracker risk assessment with remediation
📊 Core Web Vitals baseline (CLS/LCP/INP)
🛠️ CI-ready patch PRs
✅ Before/after validation

Fixed pricing: $1,500 (3-day delivery) | $2,500 (rush, 24hr)

I'm looking for 3 pilot customers this week. If your team ships a Storybook and wants to ensure it's privacy-safe and performant, let's talk.

Learn more: https://teano-uttu-9788.github.io/AiCan_2.0/ultra-audit.html"""
    
    print("📤 Posting to LinkedIn...")
    print(f"Text: {post_text[:100]}...")
    print("")
    
    result = post_to_linkedin(post_text, access_token)
    
    if result["success"]:
        print(f"✅ SUCCESS! Posted to LinkedIn")
        print(f"   Post ID: {result['post_id']}")
        return 0
    else:
        print(f"❌ FAILED to post to LinkedIn")
        print(f"   Error: {result['error']}")
        return 1


if __name__ == "__main__":
    sys.exit(main())

