#!/usr/bin/env python3
"""
ADSM Pre-Flight Validator (Guardrail 1 & 2)
Validates repo identity and branch existence before CI/CD operations.
"""
import subprocess
import sys

def check_repo_identity():
    """Validates that the current repo is A-iCan/AiCan_2.0."""
    try:
        url = subprocess.check_output(['git', 'remote', 'get-url', 'origin']).decode().strip()
        if "A-iCan/AiCan_2.0" not in url:
            raise EnvironmentError(f"Repo mismatch. Expected A-iCan/AiCan_2.0, found {url}")
        print(f"✅ Repo identity verified: {url}")
        return True
    except Exception as e:
        print(f"❌ Git command failed: {e}", file=sys.stderr)
        return False

def check_branch_existence(branch_name):
    """Validates that the target branch exists before pushing/PRing."""
    if not branch_name:
        return True
    try:
        subprocess.check_call(['git', 'rev-parse', '--verify', branch_name], 
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"✅ Branch '{branch_name}' exists locally or remotely.")
        return True
    except subprocess.CalledProcessError:
        print(f"❌ Branch '{branch_name}' does not exist. STOP.", file=sys.stderr)
        return False

def main():
    """Run all pre-flight checks."""
    checks_passed = 0
    checks_total = 2
    
    if check_repo_identity():
        checks_passed += 1
    if check_branch_existence("main"):
        checks_passed += 1
    
    print(f"\nPre-flight checks: {checks_passed}/{checks_total} passed")
    return checks_passed == checks_total

if __name__ == "__main__":
    sys.exit(0 if main() else 1)
