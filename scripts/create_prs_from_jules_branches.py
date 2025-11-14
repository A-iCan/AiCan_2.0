#!/usr/bin/env python3
"""
Jules Branch PR Creator - Find Jules Branches and Create PRs

**Purpose:** Find branches created by Jules and create PRs for them if they don't exist.

**Usage:**
    python3 scripts/create_prs_from_jules_branches.py --repo A-iCan/AiCan_2.0
    python3 scripts/create_prs_from_jules_branches.py --repo A-iCan/AiCan_2.0 --auto-merge

**SOP:** v24.1
**Correlation ID:** cursor-1-jules-branch-pr-creator-20251107T133500Z
"""

import os
import sys
import json
import argparse
import subprocess
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional


def get_github_branches(repo: str, github_token: str) -> List[Dict[str, Any]]:
    """Get all branches from GitHub repository."""
    try:
        result = subprocess.run(
            ['gh', 'api', f'repos/{repo}/branches', '--jq', '.[]'],
            capture_output=True,
            text=True,
            env={**os.environ, 'GH_TOKEN': github_token}
        )
        
        if result.returncode == 0:
            branches = []
            for line in result.stdout.strip().split('\n'):
                if line.strip():
                    try:
                        branch = json.loads(line)
                        branches.append(branch)
                    except json.JSONDecodeError:
                        continue
            return branches
        else:
            print(f"⚠️  Error fetching branches: {result.stderr}")
            return []
    except Exception as e:
        print(f"❌ Exception fetching branches: {str(e)}")
        return []


def is_jules_branch(branch_name: str) -> bool:
    """Check if branch was created by Jules."""
    jules_indicators = [
        'jules',
        'jules-',
        'jules/',
        'google-labs-jules',
        'session-',
        'task-'
    ]
    
    branch_lower = branch_name.lower()
    return any(indicator in branch_lower for indicator in jules_indicators)


def branch_has_pr(repo: str, branch_name: str, github_token: str) -> bool:
    """Check if branch already has a PR."""
    try:
        result = subprocess.run(
            ['gh', 'pr', 'list', '--repo', repo, '--head', branch_name, '--json', 'number'],
            capture_output=True,
            text=True,
            env={**os.environ, 'GH_TOKEN': github_token}
        )
        
        if result.returncode == 0:
            prs = json.loads(result.stdout) if result.stdout.strip() else []
            return len(prs) > 0
        return False
    except Exception:
        return False


def get_branch_commits(repo: str, branch_name: str, github_token: str) -> List[Dict[str, Any]]:
    """Get commits from branch."""
    try:
        result = subprocess.run(
            ['gh', 'api', f'repos/{repo}/commits', '--jq', '.[]', '--paginate',
             '--field', f'sha={branch_name}'],
            capture_output=True,
            text=True,
            env={**os.environ, 'GH_TOKEN': github_token}
        )
        
        if result.returncode == 0:
            commits = []
            for line in result.stdout.strip().split('\n'):
                if line.strip():
                    try:
                        commit = json.loads(line)
                        commits.append(commit)
                    except json.JSONDecodeError:
                        continue
            return commits
        return []
    except Exception:
        return []


def create_pr_from_branch(
    repo: str,
    branch_name: str,
    github_token: str,
    auto_merge: bool = False
) -> Optional[Dict[str, Any]]:
    """Create PR from Jules branch."""
    owner, repo_name = repo.split('/')
    
    # Get branch info
    commits = get_branch_commits(repo, branch_name, github_token)
    if not commits:
        return None
    
    # Create PR title from branch name or commit message
    title = branch_name.replace('jules-', '').replace('jules/', '').replace('-', ' ').title()
    if len(title) > 80:
        title = title[:77] + '...'
    
    # Create PR body
    commit_messages = [c.get('commit', {}).get('message', '')[:100] for c in commits[:3]]
    body = f"""
**Jules Branch:** `{branch_name}`
**Commits:** {len(commits)}
**Created:** {datetime.now(timezone.utc).isoformat()}

**Recent Commits:**
{chr(10).join(f'- {msg}' for msg in commit_messages if msg)}

This PR was created retroactively from a Jules branch.
Branch was created before AUTO_CREATE_PR mode was enabled.

**Monitor:** https://jules.google.com
"""
    
    try:
        # Create PR
        result = subprocess.run(
            ['gh', 'pr', 'create', '--repo', repo, '--head', branch_name, '--base', 'main',
             '--title', title, '--body', body.strip(),
             '--label', 'jules', '--label', 'jules-bot'],
            capture_output=True,
            text=True,
            env={**os.environ, 'GH_TOKEN': github_token}
        )
        
        if result.returncode == 0:
            pr_output = result.stdout.strip()
            pr_url = pr_output if pr_output.startswith('http') else None
            
            # Extract PR number
            pr_number = None
            if pr_url:
                pr_number = pr_url.split('/')[-1]
            elif '#' in pr_output:
                pr_number = pr_output.split('#')[-1].split()[0]
            
            pr_result = {
                'pr_number': pr_number,
                'pr_url': pr_url,
                'status': 'created',
                'branch': branch_name,
                'commits': len(commits)
            }
            
            # Enable auto-merge if requested
            if auto_merge and pr_number:
                try:
                    subprocess.run(
                        ['gh', 'pr', 'merge', '--repo', repo, pr_number, '--auto', '--squash'],
                        capture_output=True,
                        env={**os.environ, 'GH_TOKEN': github_token}
                    )
                    pr_result['auto_merge'] = 'enabled'
                except Exception:
                    pr_result['auto_merge'] = 'failed'
            
            return pr_result
        else:
            return {
                'status': 'failed',
                'error': result.stderr,
                'branch': branch_name
            }
    
    except Exception as e:
        return {
            'status': 'error',
            'error': str(e),
            'branch': branch_name
        }


def main():
    parser = argparse.ArgumentParser(
        description='Find Jules branches and create PRs for them'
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
        '--github-token',
        help='GitHub token (default: from GH_TOKEN or GITHUB_TOKEN env var)'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Show what would be done without creating PRs'
    )
    
    args = parser.parse_args()
    
    # Get GitHub token
    github_token = args.github_token or os.getenv('GH_TOKEN') or os.getenv('GITHUB_TOKEN')
    if not github_token:
        print("❌ Error: GitHub token required (set GH_TOKEN or GITHUB_TOKEN env var)")
        sys.exit(1)
    
    print(f"🔍 Finding Jules branches in {args.repo}...")
    print()
    
    # Get all branches
    branches = get_github_branches(args.repo, github_token)
    
    if not branches:
        print("❌ No branches found or error fetching branches")
        sys.exit(1)
    
    print(f"📋 Found {len(branches)} total branches")
    
    # Filter Jules branches
    jules_branches = [
        b for b in branches
        if is_jules_branch(b.get('name', ''))
        and b.get('name') not in ['main', 'master', 'develop']
    ]
    
    print(f"🤖 Found {len(jules_branches)} Jules branches")
    print()
    
    if not jules_branches:
        print("✅ No Jules branches found - all PRs may already be created")
        sys.exit(0)
    
    # Check each branch for existing PRs
    results = []
    for branch in jules_branches:
        branch_name = branch.get('name')
        print(f"Checking: {branch_name}...", end=' ', flush=True)
        
        if branch_has_pr(args.repo, branch_name, github_token):
            print("✅ PR exists")
            results.append({
                'branch': branch_name,
                'status': 'has_pr'
            })
        else:
            print("❌ No PR")
            if args.dry_run:
                print(f"   Would create PR from: {branch_name}")
                results.append({
                    'branch': branch_name,
                    'status': 'would_create'
                })
            else:
                print(f"   Creating PR...", end=' ', flush=True)
                pr_result = create_pr_from_branch(
                    args.repo,
                    branch_name,
                    github_token,
                    args.auto_merge
                )
                
                if pr_result and pr_result.get('status') == 'created':
                    print(f"✅ PR #{pr_result.get('pr_number')}")
                    results.append(pr_result)
                else:
                    print(f"❌ Failed")
                    results.append({
                        'branch': branch_name,
                        'status': 'failed',
                        'error': pr_result.get('error') if pr_result else 'Unknown error'
                    })
    
    # Summary
    print()
    print("=" * 60)
    print("📊 Summary")
    print("=" * 60)
    
    has_pr = sum(1 for r in results if r['status'] == 'has_pr')
    created = sum(1 for r in results if r.get('status') == 'created')
    failed = sum(1 for r in results if r.get('status') == 'failed')
    would_create = sum(1 for r in results if r.get('status') == 'would_create')
    
    print(f"✅ Already Has PR: {has_pr}/{len(results)}")
    if args.dry_run:
        print(f"🔍 Would Create: {would_create}/{len(results)}")
    else:
        print(f"✅ PRs Created: {created}/{len(results)}")
        print(f"❌ Failed: {failed}/{len(results)}")
    
    # Save results
    output_file = f"jules_branch_prs_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json"
    with open(output_file, 'w') as f:
        json.dump({
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'correlation_id': f'cursor-1-jules-branch-prs-{datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")}',
            'repo': args.repo,
            'total_branches': len(jules_branches),
            'results': results,
            'summary': {
                'has_pr': has_pr,
                'created': created if not args.dry_run else 0,
                'failed': failed,
                'would_create': would_create if args.dry_run else 0
            }
        }, f, indent=2)
    
    print()
    print(f"💾 Results saved to: {output_file}")
    
    if created > 0:
        print()
        print("📋 Created PRs:")
        for r in results:
            if r.get('status') == 'created':
                print(f"   - {r['branch']}: PR #{r.get('pr_number')}")


if __name__ == '__main__':
    main()

