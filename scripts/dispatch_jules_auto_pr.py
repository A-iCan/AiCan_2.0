#!/usr/bin/env python3
"""
Jules Auto-PR Dispatcher - Dispatch Multiple Tasks with AUTO_CREATE_PR

**Purpose:** Automatically dispatch Jules tasks with AUTO_CREATE_PR mode enabled
to ensure PRs are automatically created and merged.

**Usage:**
    python3 scripts/dispatch_jules_auto_pr.py --repo A-iCan/AiCan_2.0 --branch main --tasks tasks.json

**SOP:** v24.1
**Correlation ID:** cursor-1-jules-auto-pr-dispatcher-20251107T132000Z
"""

import os
import sys
import json
import argparse
import time
from datetime import datetime, timezone
from typing import List, Dict, Any

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from aican.agents.jules_integration import JulesClient
except ImportError:
    print("❌ Error: aican.agents.jules_integration not found")
    print("   Make sure you're running from project root")
    sys.exit(1)


def load_tasks(tasks_file: str) -> List[Dict[str, Any]]:
    """Load tasks from JSON file."""
    try:
        with open(tasks_file, 'r') as f:
            tasks = json.load(f)
        
        if not isinstance(tasks, list):
            raise ValueError("Tasks file must contain a JSON array")
        
        return tasks
    except FileNotFoundError:
        print(f"❌ Error: Tasks file not found: {tasks_file}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"❌ Error: Invalid JSON in tasks file: {e}")
        sys.exit(1)


def dispatch_tasks(
    client: JulesClient,
    tasks: List[Dict[str, Any]],
    repo: str,
    branch: str,
    rate_limit: float = 1.0
) -> List[Dict[str, Any]]:
    """
    Dispatch multiple tasks to Jules with AUTO_CREATE_PR enabled.
    
    Args:
        client: JulesClient instance
        tasks: List of task dictionaries with 'title' and 'prompt' keys
        repo: GitHub repository (format: owner/repo)
        branch: Starting branch name
        rate_limit: Seconds to wait between dispatches
    
    Returns:
        List of results with session_id, status, and error (if any)
    """
    results = []
    total = len(tasks)
    
    print(f"🚀 Dispatching {total} tasks to Jules with AUTO_CREATE_PR mode...")
    print(f"   Repository: {repo}")
    print(f"   Branch: {branch}")
    print(f"   Rate limit: {rate_limit}s between dispatches")
    print()
    
    for i, task in enumerate(tasks, 1):
        title = task.get('title', f'Task {i}')
        prompt = task.get('prompt', '')
        
        if not prompt:
            print(f"⚠️  Skipping task {i}: Missing 'prompt' field")
            results.append({
                'task_index': i,
                'title': title,
                'status': 'skipped',
                'error': 'Missing prompt field'
            })
            continue
        
        print(f"[{i}/{total}] Dispatching: {title[:60]}...")
        
        try:
            # Dispatch with AUTO_CREATE_PR (default in JulesClient)
            result = client.dispatch_task(
                prompt=prompt,
                title=title,
                automation_mode="AUTO_CREATE_PR"  # Explicitly enable auto-PR
            )
            
            if result.status == "success":
                print(f"   ✅ Session ID: {result.session_id}")
                print(f"   📋 Monitor: https://jules.google.com")
                results.append({
                    'task_index': i,
                    'title': title,
                    'status': 'success',
                    'session_id': result.session_id,
                    'monitor_url': result.monitor_url
                })
            else:
                print(f"   ❌ Failed: {result.error}")
                results.append({
                    'task_index': i,
                    'title': title,
                    'status': 'error',
                    'error': result.error
                })
        
        except Exception as e:
            print(f"   ❌ Exception: {str(e)}")
            results.append({
                'task_index': i,
                'title': title,
                'status': 'error',
                'error': str(e)
            })
        
        # Rate limiting (except for last task)
        if i < total:
            time.sleep(rate_limit)
    
    return results


def main():
    parser = argparse.ArgumentParser(
        description='Dispatch Jules tasks with AUTO_CREATE_PR mode enabled'
    )
    parser.add_argument(
        '--repo',
        default='A-iCan/AiCan_2.0',
        help='GitHub repository (format: owner/repo)'
    )
    parser.add_argument(
        '--branch',
        default='main',
        help='Starting branch name'
    )
    parser.add_argument(
        '--tasks',
        required=True,
        help='JSON file containing tasks array'
    )
    parser.add_argument(
        '--rate-limit',
        type=float,
        default=1.0,
        help='Seconds to wait between dispatches (default: 1.0)'
    )
    parser.add_argument(
        '--api-key',
        help='Jules API key (default: from JULES_API_KEY env var)'
    )
    
    args = parser.parse_args()
    
    # Initialize Jules client
    api_key = args.api_key or os.getenv('JULES_API_KEY')
    if not api_key:
        print("❌ Error: JULES_API_KEY not set (use --api-key or set env var)")
        sys.exit(1)
    
    # Configure client with repo and branch
    source_repo = f"sources/github/{args.repo}"
    client = JulesClient(
        api_key=api_key,
        source_repo=source_repo,
        starting_branch=args.branch,
        default_automation_mode="AUTO_CREATE_PR"  # Default to auto-PR
    )
    
    # Check capacity
    has_capacity, used, remaining = client.check_capacity()
    if not has_capacity:
        print(f"❌ Error: Daily Jules capacity exceeded ({used}/300)")
        sys.exit(1)
    
    print(f"✅ Jules Capacity: {used}/300 used, {remaining} remaining")
    print()
    
    # Load tasks
    tasks = load_tasks(args.tasks)
    print(f"📋 Loaded {len(tasks)} tasks from {args.tasks}")
    print()
    
    # Check if we have enough capacity
    if len(tasks) > remaining:
        print(f"⚠️  Warning: Requesting {len(tasks)} tasks but only {remaining} capacity remaining")
        response = input("Continue anyway? (y/N): ")
        if response.lower() != 'y':
            print("Cancelled.")
            sys.exit(0)
    
    # Dispatch tasks
    results = dispatch_tasks(
        client=client,
        tasks=tasks,
        repo=args.repo,
        branch=args.branch,
        rate_limit=args.rate_limit
    )
    
    # Summary
    print()
    print("=" * 60)
    print("📊 Dispatch Summary")
    print("=" * 60)
    
    successful = sum(1 for r in results if r['status'] == 'success')
    failed = sum(1 for r in results if r['status'] == 'error')
    skipped = sum(1 for r in results if r['status'] == 'skipped')
    
    print(f"✅ Successful: {successful}/{len(results)}")
    print(f"❌ Failed: {failed}/{len(results)}")
    print(f"⚠️  Skipped: {skipped}/{len(results)}")
    
    if successful > 0:
        print()
        print("📋 Successful Sessions:")
        for r in results:
            if r['status'] == 'success':
                print(f"   - {r['title']}: {r['session_id']}")
                print(f"     Monitor: {r['monitor_url']}")
    
    if failed > 0:
        print()
        print("❌ Failed Tasks:")
        for r in results:
            if r['status'] == 'error':
                print(f"   - {r['title']}: {r.get('error', 'Unknown error')}")
    
    # Save results
    output_file = f"jules_dispatch_results_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json"
    with open(output_file, 'w') as f:
        json.dump({
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'correlation_id': f'cursor-1-jules-auto-pr-dispatcher-{datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")}',
            'repo': args.repo,
            'branch': args.branch,
            'total_tasks': len(tasks),
            'results': results,
            'summary': {
                'successful': successful,
                'failed': failed,
                'skipped': skipped
            }
        }, f, indent=2)
    
    print()
    print(f"💾 Results saved to: {output_file}")
    
    # Exit with error if all failed
    if successful == 0 and failed > 0:
        sys.exit(1)


if __name__ == '__main__':
    main()

