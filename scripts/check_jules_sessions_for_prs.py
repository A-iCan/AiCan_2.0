#!/usr/bin/env python3
"""
Jules Session PR Checker - Find Sessions Without PRs

**Purpose:** Query Jules API for all sessions and check which ones don't have PRs.

**Usage:**
    python3 scripts/check_jules_sessions_for_prs.py --repo A-iCan/AiCan_2.0

**SOP:** v24.1
**Correlation ID:** cursor-1-jules-session-pr-checker-20251107T134500Z
"""

import os
import sys
import json
import argparse
import subprocess
import requests
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional


def get_jules_sessions(api_key: str, repo: Optional[str] = None, limit: int = 500) -> List[Dict[str, Any]]:
    """
    Attempt to get Jules sessions from API.
    
    Note: Jules API might not support listing all sessions directly.
    We'll try common endpoints.
    """
    sessions = []
    
    # Try different API endpoints
    endpoints = [
        "https://jules.googleapis.com/v1alpha/sessions",
        f"https://jules.googleapis.com/v1alpha/sessions?pageSize={limit}",
    ]
    
    if repo:
        # Try with repo filter
        repo_path = repo.replace('/', ':')
        endpoints.extend([
            f"https://jules.googleapis.com/v1alpha/sessions?filter=sourceContext.source%3D%22sources/github/{repo}%22",
            f"https://jules.googleapis.com/v1alpha/sessions?source={repo_path}",
        ])
    
    for endpoint in endpoints:
        try:
            response = requests.get(
                endpoint,
                headers={
                    "X-Goog-Api-Key": api_key,
                    "Content-Type": "application/json"
                },
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Handle different response formats
                if isinstance(data, dict):
                    if 'sessions' in data:
                        sessions.extend(data['sessions'])
                    elif 'items' in data:
                        sessions.extend(data['items'])
                    elif 'results' in data:
                        sessions.extend(data['results'])
                elif isinstance(data, list):
                    sessions.extend(data)
                
                if sessions:
                    print(f"✅ Found {len(sessions)} sessions via {endpoint}")
                    break
            elif response.status_code == 404:
                continue  # Try next endpoint
            else:
                print(f"⚠️  {endpoint}: HTTP {response.status_code}")
        
        except Exception as e:
            print(f"⚠️  Error querying {endpoint}: {str(e)[:100]}")
            continue
    
    return sessions


def check_session_has_pr(session_data: Dict[str, Any], repo: str, github_token: str) -> Optional[Dict[str, Any]]:
    """Check if a Jules session has an associated PR."""
    session_id = session_data.get('name', '').replace('sessions/', '')
    if not session_id:
        return None
    
    # Try to extract branch name from session data
    branch_name = None
    
    # Check various possible fields
    if 'sourceContext' in session_data:
        github_context = session_data['sourceContext'].get('githubRepoContext', {})
        branch_name = github_context.get('branch') or github_context.get('startingBranch')
    
    if 'branch' in session_data:
        branch_name = session_data['branch']
    elif 'branchName' in session_data:
        branch_name = session_data['branchName']
    
    # If we have a branch, check for PR
    if branch_name:
        try:
            result = subprocess.run(
                ['gh', 'pr', 'list', '--repo', repo, '--head', branch_name, '--json', 'number,title,url'],
                capture_output=True,
                text=True,
                env={**os.environ, 'GH_TOKEN': github_token}
            )
            
            if result.returncode == 0:
                prs = json.loads(result.stdout) if result.stdout.strip() else []
                if prs:
                    return {
                        'has_pr': True,
                        'pr_number': prs[0].get('number'),
                        'pr_url': prs[0].get('url'),
                        'branch': branch_name
                    }
        except Exception:
            pass
    
    # Check PRs by searching for session ID in PR titles/bodies
    try:
        result = subprocess.run(
            ['gh', 'pr', 'list', '--repo', repo, '--search', session_id, '--json', 'number,title,url'],
            capture_output=True,
            text=True,
            env={**os.environ, 'GH_TOKEN': github_token}
        )
        
        if result.returncode == 0:
            prs = json.loads(result.stdout) if result.stdout.strip() else []
            if prs:
                return {
                    'has_pr': True,
                    'pr_number': prs[0].get('number'),
                    'pr_url': prs[0].get('url'),
                    'method': 'session_id_search'
                }
    except Exception:
        pass
    
    return {'has_pr': False, 'session_id': session_id, 'branch': branch_name}


def main():
    parser = argparse.ArgumentParser(
        description='Check Jules sessions for missing PRs'
    )
    parser.add_argument(
        '--repo',
        default='A-iCan/AiCan_2.0',
        help='GitHub repository (format: owner/repo)'
    )
    parser.add_argument(
        '--api-key',
        help='Jules API key (default: from JULES_API_KEY env var)'
    )
    parser.add_argument(
        '--github-token',
        help='GitHub token (default: from GH_TOKEN or GITHUB_TOKEN env var)'
    )
    parser.add_argument(
        '--limit',
        type=int,
        default=500,
        help='Maximum sessions to check (default: 500)'
    )
    
    args = parser.parse_args()
    
    # Get API keys
    api_key = args.api_key or os.getenv('JULES_API_KEY')
    if not api_key:
        print("❌ Error: JULES_API_KEY not set")
        sys.exit(1)
    
    github_token = args.github_token or os.getenv('GH_TOKEN') or os.getenv('GITHUB_TOKEN')
    if not github_token:
        print("❌ Error: GitHub token required")
        sys.exit(1)
    
    print(f"🔍 Querying Jules API for sessions...")
    print(f"   Repository: {args.repo}")
    print(f"   Limit: {args.limit}")
    print()
    
    # Get sessions from Jules API
    sessions = get_jules_sessions(api_key, args.repo, args.limit)
    
    if not sessions:
        print("⚠️  No sessions found via API")
        print()
        print("Possible reasons:")
        print("  1. Jules API doesn't support listing all sessions")
        print("  2. Need to query sessions individually")
        print("  3. Sessions are in a different format")
        print()
        print("Alternative: Check Jules UI (https://jules.google.com) manually")
        print("  - Filter by repository")
        print("  - Count completed sessions")
        print("  - Check which ones have PR links")
        sys.exit(0)
    
    print(f"📋 Found {len(sessions)} sessions")
    print()
    
    # Check each session for PRs
    print("🔍 Checking sessions for PRs...")
    print()
    
    results = []
    for i, session in enumerate(sessions[:args.limit], 1):
        session_id = session.get('name', '').replace('sessions/', '') or f"session-{i}"
        state = session.get('state', 'UNKNOWN')
        
        if i % 50 == 0:
            print(f"  Progress: {i}/{min(len(sessions), args.limit)}...")
        
        pr_check = check_session_has_pr(session, args.repo, github_token)
        
        if pr_check:
            pr_check['session_id'] = session_id
            pr_check['state'] = state
            results.append(pr_check)
    
    # Summary
    print()
    print("=" * 60)
    print("📊 Summary")
    print("=" * 60)
    
    has_pr = sum(1 for r in results if r.get('has_pr'))
    no_pr = sum(1 for r in results if not r.get('has_pr'))
    
    print(f"✅ Sessions with PRs: {has_pr}/{len(results)}")
    print(f"❌ Sessions without PRs: {no_pr}/{len(results)}")
    
    # List sessions without PRs
    if no_pr > 0:
        print()
        print("=" * 60)
        print("❌ Sessions Without PRs")
        print("=" * 60)
        
        no_pr_sessions = [r for r in results if not r.get('has_pr')]
        for r in no_pr_sessions[:20]:  # Show first 20
            print(f"  - {r.get('session_id')}: {r.get('state')} (branch: {r.get('branch', 'unknown')})")
        
        if len(no_pr_sessions) > 20:
            print(f"  ... and {len(no_pr_sessions) - 20} more")
    
    # Save results
    output_file = f"jules_sessions_pr_check_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json"
    with open(output_file, 'w') as f:
        json.dump({
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'correlation_id': f'cursor-1-jules-session-pr-check-{datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")}',
            'repo': args.repo,
            'total_sessions': len(sessions),
            'checked': len(results),
            'results': results,
            'summary': {
                'has_pr': has_pr,
                'no_pr': no_pr
            }
        }, f, indent=2)
    
    print()
    print(f"💾 Results saved to: {output_file}")
    
    if no_pr > 0:
        print()
        print("⚠️  Note: Jules API might not expose all session information.")
        print("   Check Jules UI (https://jules.google.com) for complete list.")


if __name__ == '__main__':
    main()

