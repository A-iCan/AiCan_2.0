#!/usr/bin/env python3
"""
Ultra Audit Launch Orchestrator

Master script that coordinates posting to all available channels.
Executes Twitter, Reddit, and LinkedIn posts if API credentials are configured.

Usage:
  # Set all available API credentials
  export TWITTER_BEARER_TOKEN="..."
  export REDDIT_CLIENT_ID="..."
  export REDDIT_CLIENT_SECRET="..."
  export REDDIT_USERNAME="..."
  export REDDIT_PASSWORD="..."
  export LINKEDIN_ACCESS_TOKEN="..."
  
  # Run orchestrator
  python3 scripts/launch_ultra_audit.py
"""
import os
import sys
import subprocess
import json
from datetime import datetime

LANDING_PAGE = "https://teano-uttu-9788.github.io/AiCan_2.0/ultra-audit.html"

def check_credentials():
    """Check which API credentials are available."""
    creds = {
        "twitter": bool(os.environ.get("TWITTER_BEARER_TOKEN")),
        "reddit": all([
            os.environ.get("REDDIT_CLIENT_ID"),
            os.environ.get("REDDIT_CLIENT_SECRET"),
            os.environ.get("REDDIT_USERNAME"),
            os.environ.get("REDDIT_PASSWORD")
        ]),
        "linkedin": bool(os.environ.get("LINKEDIN_ACCESS_TOKEN"))
    }
    return creds


def run_script(script_name: str) -> dict:
    """Run a posting script and capture results."""
    try:
        result = subprocess.run(
            ["python3", f"scripts/{script_name}"],
            capture_output=True,
            text=True,
            timeout=30
        )
        return {
            "success": result.returncode == 0,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "returncode": result.returncode
        }
    except subprocess.TimeoutExpired:
        return {"success": False, "error": "Timeout"}
    except Exception as e:
        return {"success": False, "error": str(e)}


def main():
    """Main orchestrator."""
    
    print("╔══════════════════════════════════════════════════════╗")
    print("║                                                      ║")
    print("║        🚀 ULTRA AUDIT LAUNCH ORCHESTRATOR 🚀          ║")
    print("║                                                      ║")
    print("╚══════════════════════════════════════════════════════╝")
    print("")
    print(f"Landing Page: {LANDING_PAGE}")
    print(f"Launch Time: {datetime.utcnow().isoformat()}Z")
    print("")
    print("═" * 60)
    print("")
    
    # Check available credentials
    creds = check_credentials()
    
    print("🔑 API Credentials Status:")
    print(f"  Twitter:  {'✅ Configured' if creds['twitter'] else '❌ Not set'}")
    print(f"  Reddit:   {'✅ Configured' if creds['reddit'] else '❌ Not set'}")
    print(f"  LinkedIn: {'✅ Configured' if creds['linkedin'] else '❌ Not set'}")
    print("")
    print("═" * 60)
    print("")
    
    results = {}
    
    # Twitter
    if creds["twitter"]:
        print("📤 Posting to Twitter/X...")
        results["twitter"] = run_script("post_to_twitter.py")
        if results["twitter"]["success"]:
            print("✅ Twitter: SUCCESS")
            print(results["twitter"]["stdout"])
        else:
            print("❌ Twitter: FAILED")
            print(results["twitter"].get("stderr", results["twitter"].get("error")))
        print("")
    else:
        print("⏭️  Skipping Twitter (no credentials)")
        print("")
    
    # Reddit
    if creds["reddit"]:
        print("📤 Posting to Reddit...")
        results["reddit"] = run_script("post_to_reddit.py")
        if results["reddit"]["success"]:
            print("✅ Reddit: SUCCESS")
            print(results["reddit"]["stdout"])
        else:
            print("❌ Reddit: FAILED")
            print(results["reddit"].get("stderr", results["reddit"].get("error")))
        print("")
    else:
        print("⏭️  Skipping Reddit (no credentials)")
        print("")
    
    # LinkedIn
    if creds["linkedin"]:
        print("📤 Posting to LinkedIn...")
        results["linkedin"] = run_script("post_to_linkedin.py")
        if results["linkedin"]["success"]:
            print("✅ LinkedIn: SUCCESS")
            print(results["linkedin"]["stdout"])
        else:
            print("❌ LinkedIn: FAILED")
            print(results["linkedin"].get("stderr", results["linkedin"].get("error")))
        print("")
    else:
        print("⏭️  Skipping LinkedIn (no credentials)")
        print("")
    
    print("═" * 60)
    print("")
    print("📊 LAUNCH SUMMARY")
    print("")
    
    successful = [k for k, v in results.items() if v.get("success")]
    failed = [k for k, v in results.items() if not v.get("success")]
    skipped = [k for k in ["twitter", "reddit", "linkedin"] if k not in results]
    
    print(f"✅ Successful: {len(successful)} ({', '.join(successful) if successful else 'none'})")
    print(f"❌ Failed: {len(failed)} ({', '.join(failed) if failed else 'none'})")
    print(f"⏭️  Skipped: {len(skipped)} ({', '.join(skipped) if skipped else 'none'})")
    print("")
    
    if skipped:
        print("⚠️  MANUAL POSTING REQUIRED FOR:")
        if "twitter" in skipped:
            print("  - Twitter/X: https://twitter.com (copy from clipboard)")
        if "reddit" in skipped:
            print("  - Reddit: https://reddit.com/r/reactjs/submit")
            print("  - Reddit: https://reddit.com/r/webdev/submit")
        if "linkedin" in skipped:
            print("  - LinkedIn: Your feed (copy from clipboard)")
        print("  - Hacker News: https://news.ycombinator.com/submit (always manual)")
        print("")
    
    print("═" * 60)
    
    if len(successful) > 0:
        print("🎉 Launch initiated! Monitor channels for engagement.")
        return 0
    else:
        print("⚠️  No automated posts completed. Use manual posting guide.")
        return 1


if __name__ == "__main__":
    sys.exit(main())

