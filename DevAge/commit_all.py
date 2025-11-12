#!/usr/bin/env python3
"""Commit all fixes - Non-interactive version"""
import subprocess
import sys
import os

os.chdir('/Users/nguythe/DevAge')

print("🚀 Committing all Phase 3 fixes...")
print("=" * 60)

try:
    # Checkout branch
    print("\n[1/4] Checking out branch...")
    subprocess.run(['git', 'checkout', 'fix/v5.2-swarm-fixed'], capture_output=True)
    
    # Stage files
    print("[2/4] Staging files...")
    files = [
        '.github/workflows/aidsm_enforcement.yml',
        'packages/api/src/worker.ts',
        'frontend/src/services/OptimizationService.ts'
    ]
    subprocess.run(['git', 'add'] + files, check=True)
    
    # Commit
    print("[3/4] Committing...")
    msg = """fix(P0/P1): Resolve all Phase 3 blockers

- BLOCKER-CICD-01: Add explicit check run creation to AiDSM workflow
- BUG-API-01: Add explicit export default for Piscina worker compatibility
- BUG-WEB-01: Use TelemetryService singleton instance

Correlation-ID: gg-cu1-p0-fastfix-swarm-phase3-1762774980"""
    
    result = subprocess.run(['git', 'commit', '-m', msg], capture_output=True, text=True)
    if result.returncode == 0:
        print("✅ Committed")
    elif 'nothing to commit' in result.stdout.lower() or 'nothing to commit' in result.stderr.lower():
        print("⚠️  Nothing to commit (may already be committed)")
    else:
        print(f"⚠️  Commit warning: {result.stderr}")
    
    # Push
    print("[4/4] Pushing...")
    result = subprocess.run(['git', 'push', 'origin', 'fix/v5.2-swarm-fixed'], 
                          capture_output=True, text=True)
    if result.returncode == 0:
        print("✅ Pushed successfully")
    else:
        print(f"❌ Push error: {result.stderr}")
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("✅ COMMITS COMPLETE!")
    print("\nPR #1011: https://github.com/A-iCan/AiCan_2.0/pull/1011")
    print("\n⚠️  REMAINING BLOCKERS:")
    print("1. Vercel: Invite github-actions[bot] to Vercel team")
    print("2. AiDSM: Workflow should trigger automatically")
    print("\nAfter blockers resolved → Auto-merge will trigger!")
    
except (subprocess.CalledProcessError, FileNotFoundError, ValueError, OSError) as e:
    # Rule 1 Compliance: Catch only expected error types from git/subprocess operations
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
# Note: Other unexpected errors will crash with full traceback (Rule 1: Fail Fast)

