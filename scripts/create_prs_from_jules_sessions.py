#!/usr/bin/env python3
"""
Jules Session PR Creator - Retroactively Create PRs for Completed Sessions

**Purpose:** Monitor existing Jules sessions and create PRs for completed ones
that don't have PRs yet (created before AUTO_CREATE_PR was enabled).

**Usage:**
    python3 scripts/create_prs_from_jules_sessions.py --sessions session_ids.txt
    python3 scripts/create_prs_from_jules_sessions.py --all --repo A-iCan/AiCan_2.0

**SOP:** v24.1
**Correlation ID:** cursor-1-jules-retroactive-pr-creator-20251107T133000Z
"""

import os
import sys
import json
import argparse
import time
import requests
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from aican.agents.jules_integration import JulesClient
except ImportError:
    print("❌ Error: aican.agents.jules_integration not found")
    sys.exit(1)


def get_session_status(client: JulesClient, session_id: str) -> Optional[Dict[str, Any]]:
    """Get status of a Jules session."""
    return client.get_session_status(session_id)


def check_session_has_pr(session_data: Dict[str, Any]) -> bool:
    """
    Check if session already has a PR created.
    
    Note: This is a heuristic check. Jules API might not expose PR info directly.
    We'll check for common indicators like branch names, PR links, etc.
    """
    # Check if session has PR-related fields
    if 'pullRequest' in session_data or 'pr' in session_data:
        return True
    
    # Check for branch information (PRs usually have branches)
    if 'branch' in session_data or 'branchName' in session_data:
        branch = session_data.get('branch') or session_data.get('branchName')
        if branch and branch != 'main' and branch != 'master':
            return True
    
    return False


def create_pr_from_session(
    session_id: str,
    session_data: Dict[str, Any],
    repo: str,
    github_token: str
) -> Optional[Dict[str, Any]]:
    """
    Attempt to create a PR from a completed Jules session.
    
    This is a workaround since Jules API might not support retroactive PR creation.
    We'll try to:
    1. Check if session created a branch
    2. Create PR from that branch if it exists
    3. Or fetch session results and create PR manually
    """
    import subprocess
    
    owner, repo_name = repo.split('/')
    
    # Try to get branch name from session data
    branch_name = None
    if 'branch' in session_data:
        branch_name = session_data['branch']
    elif 'branchName' in session_data:
        branch_name = session_data['branchName']
    elif 'sourceContext' in session_data:
        github_context = session_data['sourceContext'].get('githubRepoContext', {})
        branch_name = github_context.get('branch') or github_context.get('startingBranch')
    
    # If we have a branch, try to create PR
    if branch_name and branch_name not in ['main', 'master']:
        try:
            # Check if branch exists
            result = subprocess.run(
                ['gh', 'pr', 'list', '--repo', repo, '--head', branch_name, '--json', 'number'],
                capture_output=True,
                text=True,
                env={**os.environ, 'GH_TOKEN': github_token}
            )
            
            if result.returncode == 0:
                prs = json.loads(result.stdout)
                if prs:
                    print(f"   ✅ PR already exists: #{prs[0]['number']}")
                    return {'pr_number': prs[0]['number'], 'status': 'exists'}
            
            # Create PR
            title = session_data.get('title', f'Jules Session {session_id}')
            body = f"""
            **Jules Session:** {session_id}
            **State:** {session_data.get('state', 'unknown')}
            **Created:** {session_data.get('createTime', 'unknown')}
            
            This PR was created retroactively from a completed Jules session.
            Session was completed before AUTO_CREATE_PR mode was enabled.
            
            **Monitor:** https://jules.google.com
            """
            
            result = subprocess.run(
                ['gh', 'pr', 'create', '--repo', repo, '--head', branch_name, '--base', 'main',
                 '--title', title[:80], '--body', body, '--label', 'jules', '--label', 'jules-bot'],
                capture_output=True,
                text=True,
                env={**os.environ, 'GH_TOKEN': github_token}
            )
            
            if result.returncode == 0:
                pr_output = result.stdout.strip()
                pr_number = pr_output.split('#')[-1].split()[0] if '#' in pr_output else None
                print(f"   ✅ PR created: #{pr_number}")
                return {'pr_number': pr_number, 'status': 'created'}
            else:
                print(f"   ⚠️  Failed to create PR: {result.stderr}")
                return None
        
        except Exception as e:
            print(f"   ⚠️  Error creating PR: {str(e)}")
            return None
    
    return None


def monitor_and_create_prs(
    client: JulesClient,
    session_ids: List[str],
    repo: str,
    github_token: Optional[str] = None,
    auto_merge: bool = False
) -> List[Dict[str, Any]]:
    """
    Monitor Jules sessions and create PRs for completed ones.
    
    Args:
        client: JulesClient instance
        session_ids: List of session IDs to check
        repo: GitHub repository (format: owner/repo)
        github_token: GitHub token for PR creation (default: from GH_TOKEN env var)
        auto_merge: Whether to enable auto-merge for created PRs
    
    Returns:
        List of results with session_id, status, and PR info
    """
    if not github_token:
        github_token = os.getenv('GH_TOKEN') or os.getenv('GITHUB_TOKEN')
    
    if not github_token:
        print("❌ Error: GitHub token required (set GH_TOKEN or GITHUB_TOKEN env var)")
        return []
    
    results = []
    total = len(session_ids)
    
    print(f"🔍 Monitoring {total} Jules sessions for PR creation...")
    print(f"   Repository: {repo}")
    print()
    
    for i, session_id in enumerate(session_ids, 1):
        print(f"[{i}/{total}] Checking session: {session_id}...")
        
        try:
            # Get session status
            session_data = get_session_status(client, session_id)
            
            if not session_data:
                print(f"   ⚠️  Session not found or error fetching")
                results.append({
                    'session_id': session_id,
                    'status': 'error',
                    'error': 'Session not found'
                })
                continue
            
            state = session_data.get('state', 'unknown')
            print(f"   State: {state}")
            
            # Only process completed sessions
            if state not in ['COMPLETED', 'DONE', 'FINISHED']:
                print(f"   ⏭️  Skipping (not completed: {state})")
                results.append({
                    'session_id': session_id,
                    'status': 'skipped',
                    'state': state,
                    'reason': 'Not completed'
                })
                continue
            
            # Check if PR already exists
            if check_session_has_pr(session_data):
                print(f"   ✅ PR already exists")
                results.append({
                    'session_id': session_id,
                    'status': 'has_pr',
                    'state': state
                })
                continue
            
            # Try to create PR
            print(f"   🔨 Attempting to create PR...")
            pr_result = create_pr_from_session(session_id, session_data, repo, github_token)
            
            if pr_result:
                results.append({
                    'session_id': session_id,
                    'status': 'pr_created',
                    'state': state,
                    'pr_number': pr_result.get('pr_number'),
                    'pr_status': pr_result.get('status')
                })
                
                # Enable auto-merge if requested
                if auto_merge and pr_result.get('pr_number'):
                    try:
                        import subprocess
                        subprocess.run(
                            ['gh', 'pr', 'merge', '--repo', repo, pr_result['pr_number'], '--auto', '--squash'],
                            capture_output=True,
                            env={**os.environ, 'GH_TOKEN': github_token}
                        )
                        print(f"   ✅ Auto-merge enabled")
                    except Exception as e:
                        print(f"   ⚠️  Failed to enable auto-merge: {str(e)}")
            else:
                results.append({
                    'session_id': session_id,
                    'status': 'pr_failed',
                    'state': state,
                    'error': 'Could not create PR'
                })
        
        except Exception as e:
            print(f"   ❌ Exception: {str(e)}")
            results.append({
                'session_id': session_id,
                'status': 'error',
                'error': str(e)
            })
        
        # Rate limiting
        if i < total:
            time.sleep(0.5)
    
    return results


def load_session_ids(file_path: str) -> List[str]:
    """Load session IDs from file (one per line)."""
    try:
        with open(file_path, 'r') as f:
            return [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print(f"❌ Error: File not found: {file_path}")
        sys.exit(1)


def get_all_sessions_from_jules(client: JulesClient, limit: int = 100) -> List[str]:
    """
    Attempt to get all sessions from Jules API.
    
    Note: This might not be supported by Jules API. We'll try common endpoints.
    """
    # Jules API might not support listing all sessions
    # This is a placeholder for future API support
    print("⚠️  Warning: Listing all sessions not yet supported by Jules API")
    print("   Please provide session IDs manually via --sessions file")
    return []


def main():
    parser = argparse.ArgumentParser(
        description='Create PRs for completed Jules sessions (retroactive AUTO_CREATE_PR)'
    )
    parser.add_argument(
        '--sessions',
        help='File containing session IDs (one per line)'
    )
    parser.add_argument(
        '--all',
        action='store_true',
        help='Attempt to get all sessions (might not be supported)'
    )
    parser.add_argument(
        '--repo',
        default='A-iCan/AiCan_2.0',
        help='GitHub repository (format: owner/repo)'
    )
    parser.add_argument(
        '--auto-merge',
        action='store_true',
        help='Enable auto-merge for created PRs'
    )
    parser.add_argument(
        '--api-key',
        help='Jules API key (default: from JULES_API_KEY env var)'
    )
    parser.add_argument(
        '--github-token',
        help='GitHub token (default: from GH_TOKEN or GITHUB_TOKEN env var)'
    )
    
    args = parser.parse_args()
    
    # Initialize Jules client
    api_key = args.api_key or os.getenv('JULES_API_KEY')
    if not api_key:
        print("❌ Error: JULES_API_KEY not set")
        sys.exit(1)
    
    client = JulesClient(api_key=api_key)
    
    # Get session IDs
    if args.sessions:
        session_ids = load_session_ids(args.sessions)
    elif args.all:
        session_ids = get_all_sessions_from_jules(client)
        if not session_ids:
            print("❌ No sessions found. Use --sessions to provide session IDs.")
            sys.exit(1)
    else:
        print("❌ Error: Must provide --sessions file or --all flag")
        parser.print_help()
        sys.exit(1)
    
    if not session_ids:
        print("❌ No session IDs provided")
        sys.exit(1)
    
    print(f"📋 Found {len(session_ids)} session IDs")
    print()
    
    # Monitor and create PRs
    results = monitor_and_create_prs(
        client=client,
        session_ids=session_ids,
        repo=args.repo,
        github_token=args.github_token,
        auto_merge=args.auto_merge
    )
    
    # Summary
    print()
    print("=" * 60)
    print("📊 Summary")
    print("=" * 60)
    
    pr_created = sum(1 for r in results if r['status'] == 'pr_created')
    has_pr = sum(1 for r in results if r['status'] == 'has_pr')
    skipped = sum(1 for r in results if r['status'] == 'skipped')
    failed = sum(1 for r in results if r['status'] in ['error', 'pr_failed'])
    
    print(f"✅ PRs Created: {pr_created}/{len(results)}")
    print(f"✅ Already Has PR: {has_pr}/{len(results)}")
    print(f"⏭️  Skipped: {skipped}/{len(results)}")
    print(f"❌ Failed: {failed}/{len(results)}")
    
    # Save results
    output_file = f"jules_retroactive_prs_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json"
    with open(output_file, 'w') as f:
        json.dump({
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'correlation_id': f'cursor-1-jules-retroactive-prs-{datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")}',
            'repo': args.repo,
            'total_sessions': len(session_ids),
            'results': results,
            'summary': {
                'pr_created': pr_created,
                'has_pr': has_pr,
                'skipped': skipped,
                'failed': failed
            }
        }, f, indent=2)
    
    print()
    print(f"💾 Results saved to: {output_file}")
    
    if pr_created == 0 and failed > 0:
        print()
        print("⚠️  Note: Jules API might not support retroactive PR creation.")
        print("   You may need to manually create PRs from completed sessions.")
        print("   Check Jules UI: https://jules.google.com")


if __name__ == '__main__':
    main()

