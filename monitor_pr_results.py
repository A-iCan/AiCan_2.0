#!/usr/bin/env python3
"""
Monitor GitHub for Pull Requests with hypothesis results
Tracks Jules dispatch progress and result collection
"""

import subprocess
import json
import time
from datetime import datetime, timezone
from pathlib import Path

print("=" * 80)
print("HYPOTHESIS RESULTS MONITOR - Tracking Jules PRs")
print("=" * 80)
print(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
print()
print("This script monitors for Pull Requests with hypothesis_*_results.json")
print()

def get_pr_list():
    """Get all open PRs from GitHub"""
    try:
        result = subprocess.run(
            ['gh', 'pr', 'list', '-R', 'A-iCan/AiCan_2.0', '--state', 'open', '--json', 'number,title,createdAt'],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if result.returncode == 0:
            return json.loads(result.stdout)
        else:
            return []
    except Exception as e:
        print(f"❌ Error fetching PRs: {str(e)}")
        return []

def check_pr_files(pr_number):
    """Check if a PR contains hypothesis results"""
    try:
        result = subprocess.run(
            ['gh', 'pr', 'view', str(pr_number), '-R', 'A-iCan/AiCan_2.0', '--json', 'files'],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if result.returncode == 0:
            data = json.loads(result.stdout)
            files = data.get('files', [])
            for f in files:
                if 'hypothesis_' in f.get('path', '') and 'results.json' in f.get('path', ''):
                    return True, f.get('path', '')
            return False, None
        return False, None
    except:
        return False, None

def main():
    prs = get_pr_list()
    
    if not prs:
        print("❌ Could not fetch PRs or no PRs found")
        return
    
    print(f"Found {len(prs)} open PRs")
    print()
    
    hypothesis_prs = []
    
    for pr in prs:
        number = pr.get('number')
        title = pr.get('title', 'Unknown')
        created = pr.get('createdAt', 'Unknown')
        
        has_results, filename = check_pr_files(number)
        
        if has_results:
            hypothesis_prs.append({
                'number': number,
                'title': title,
                'created': created,
                'results_file': filename
            })
            print(f"✅ PR #{number}: {title[:60]}")
            print(f"   Results: {filename}")
            print()
    
    print("=" * 80)
    print(f"SUMMARY: {len(hypothesis_prs)} PRs with hypothesis results found")
    print("=" * 80)
    
    if hypothesis_prs:
        print()
        print("Hypothesis Results Detected:")
        for pr in hypothesis_prs:
            print(f"  PR #{pr['number']}: {pr['results_file']}")
        
        # Save manifest
        manifest = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "total_results_prs": len(hypothesis_prs),
            "prs": hypothesis_prs
        }
        
        with open('hypothesis_results_manifest.json', 'w') as f:
            json.dump(manifest, f, indent=2)
        print()
        print("✅ Saved: hypothesis_results_manifest.json")
    else:
        print()
        print("⏳ Waiting for Jules PRs with hypothesis results...")
        print("   Expected: Pull Requests should appear within 5-10 minutes")
        print()
        print("Monitoring complete. Re-run this script to check for updates.")

if __name__ == '__main__':
    main()

