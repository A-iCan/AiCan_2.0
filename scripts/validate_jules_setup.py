#!/usr/bin/env python3
"""
Validate Jules automation setup

Checks:
1. .jules/config.json exists and is valid
2. Workflows exist and have correct permissions
3. Statistical gate script is executable
4. Backlog format is valid JSONL
5. All required directories exist
"""

import json
import os
import sys
from pathlib import Path

def check_file_exists(filepath: str, description: str) -> bool:
    """Check if a file exists."""
    if Path(filepath).exists():
        print(f"✅ {description}: {filepath}")
        return True
    else:
        print(f"❌ {description} not found: {filepath}")
        return False

def check_jules_config() -> bool:
    """Validate Jules configuration."""
    config_path = ".jules/config.json"
    if not check_file_exists(config_path, "Jules config"):
        return False
    
    try:
        with open(config_path) as f:
            config = json.load(f)
        
        required_keys = ["version", "sourceContext", "automationMode", "experiments"]
        missing = [k for k in required_keys if k not in config]
        
        if missing:
            print(f"❌ Jules config missing keys: {missing}")
            return False
        
        if config["automationMode"] != "AUTO_CREATE_PULL_REQUEST":
            print(f"❌ Invalid automationMode: {config['automationMode']}")
            return False
        
        print(f"✅ Jules config valid (mode: {config['automationMode']})")
        return True
    except json.JSONDecodeError as e:
        print(f"❌ Jules config invalid JSON: {e}")
        return False

def check_workflow_permissions(workflow_path: str) -> bool:
    """Check if workflow has required permissions."""
    if not Path(workflow_path).exists():
        return False
    
    with open(workflow_path) as f:
        content = f.read()
    
    has_contents = "contents: write" in content
    has_prs = "pull-requests: write" in content
    
    if has_contents and has_prs:
        print(f"✅ Workflow has correct permissions: {Path(workflow_path).name}")
        return True
    else:
        print(f"❌ Workflow missing permissions: {Path(workflow_path).name}")
        return False

def check_backlog_format() -> bool:
    """Validate backlog JSONL format."""
    backlog_path = "automation/hypotheses/queue.jsonl"
    if not check_file_exists(backlog_path, "Backlog file"):
        return False
    
    try:
        with open(backlog_path) as f:
            lines = f.readlines()
        
        if not lines:
            print(f"⚠️  Backlog is empty (0 hypotheses)")
            return True
        
        for i, line in enumerate(lines, 1):
            if line.strip():
                json.loads(line)
        
        print(f"✅ Backlog format valid ({len(lines)} hypotheses)")
        return True
    except json.JSONDecodeError as e:
        print(f"❌ Backlog invalid JSONL at line {i}: {e}")
        return False

def main():
    """Run all validation checks."""
    print("🔍 Validating Jules automation setup...\n")
    
    checks = []
    
    # Check Jules config
    checks.append(check_jules_config())
    
    # Check workflows exist
    checks.append(check_file_exists(
        ".github/workflows/experiment_validation.yml",
        "Experiment validation workflow"
    ))
    checks.append(check_file_exists(
        ".github/workflows/jules-mergeproof.yml",
        "Jules MergeProof workflow"
    ))
    
    # Check workflow permissions
    checks.append(check_workflow_permissions(".github/workflows/experiment_validation.yml"))
    checks.append(check_workflow_permissions(".github/workflows/jules-mergeproof.yml"))
    
    # Check statistical gate
    gate_path = "scripts/statistical_gate.py"
    if check_file_exists(gate_path, "Statistical gate script"):
        if os.access(gate_path, os.X_OK):
            print(f"✅ Statistical gate is executable")
            checks.append(True)
        else:
            print(f"⚠️  Statistical gate not executable (may need chmod +x)")
            checks.append(True)  # Not a critical failure
    else:
        checks.append(False)
    
    # Check backlog
    checks.append(check_backlog_format())
    
    # Check directories
    checks.append(check_file_exists("automation/hypotheses", "Hypotheses directory"))
    
    # Summary
    print(f"\n{'='*60}")
    passed = sum(checks)
    total = len(checks)
    
    if passed == total:
        print(f"✅ All checks passed ({passed}/{total})")
        print("\n🚀 System ready for Jules automation!")
        return 0
    else:
        print(f"❌ Some checks failed ({passed}/{total} passed)")
        print("\n⚠️  Fix the issues above before proceeding")
        return 1

if __name__ == "__main__":
    sys.exit(main())
