#!/usr/bin/env python3
"""
Workflow Configuration Validation Script

This script validates that all workflow configurations are properly set up
and all referenced files and modules exist.
"""

import os
import sys
import json
import importlib.util
from pathlib import Path

def validate_file_exists(file_path: str, description: str) -> bool:
    """Validate that a file exists"""
    if os.path.exists(file_path):
        print(f"✅ {description}: {file_path}")
        return True
    else:
        print(f"❌ {description} MISSING: {file_path}")
        return False

def validate_python_syntax(file_path: str) -> bool:
    """Validate Python file syntax"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        compile(content, file_path, 'exec')
        print(f"✅ Valid syntax: {file_path}")
        return True
    except SyntaxError as e:
        print(f"❌ Syntax error in {file_path}: {e}")
        return False
    except Exception as e:
        print(f"⚠️  Could not validate {file_path}: {e}")
        return False

def validate_module_importable(module_path: str, module_name: str) -> bool:
    """Validate that a Python module can be imported"""
    try:
        spec = importlib.util.spec_from_file_location(module_name, module_path)
        if spec is None or spec.loader is None:
            print(f"❌ Cannot create spec for {module_name}")
            return False
        
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        print(f"✅ Module importable: {module_name}")
        return True
    except Exception as e:
        print(f"⚠️  Module import failed for {module_name}: {e}")
        return False

def validate_json_file(file_path: str) -> bool:
    """Validate JSON file"""
    try:
        with open(file_path, 'r') as f:
            json.load(f)
        print(f"✅ Valid JSON: {file_path}")
        return True
    except json.JSONDecodeError as e:
        print(f"❌ Invalid JSON in {file_path}: {e}")
        return False
    except Exception as e:
        print(f"⚠️  Could not validate JSON {file_path}: {e}")
        return False

def main():
    """Main validation function"""
    print("🔍 AiCan Workflow Configuration Validation")
    print("=" * 50)
    
    all_valid = True
    
    # 1. Validate core configuration files
    print("\n📁 Core Configuration Files:")
    core_files = [
        ("requirements.txt", "Main requirements file"),
        ("setup.py", "Setup configuration"),
        ("pyproject.toml", "Project configuration"),
        ("workflow_config.json", "Workflow configuration"),
    ]
    
    for file_path, description in core_files:
        if not validate_file_exists(file_path, description):
            all_valid = False
    
    # 2. Validate workflow Python modules
    print("\n🐍 Workflow Python Modules:")
    workflow_modules = [
        "aican_enhanced_workflow_system.py",
        "aican_advanced_execution_engine.py",
        "aican_state_manager.py",
        "aican_monitoring_system.py",
        "aican_karaoke_workflow_integration.py",
        "aican_vietnamese_lyrics_integration.py",
        "aican_autonomous_maintenance_integration.py",
        "aican_cicd_workflow_integration.py"
    ]
    
    for module_file in workflow_modules:
        if os.path.exists(module_file):
            if not validate_python_syntax(module_file):
                all_valid = False
        else:
            print(f"⚠️  Module not found: {module_file}")
    
    # 3. Validate specific workflow dependencies
    print("\n📦 Workflow Dependencies:")
    dependencies = [
        ("aican/agents/autonomous_code_improver.py", "Code quality workflow dependency"),
        ("aivitals_podcast_automation.py", "Podcast automation workflow dependency"),
        ("aivitals_podcast_dashboard.py", "Podcast dashboard dependency"),
    ]
    
    for file_path, description in dependencies:
        if os.path.exists(file_path):
            if not validate_python_syntax(file_path):
                all_valid = False
        else:
            print(f"❌ {description} MISSING: {file_path}")
            all_valid = False
    
    # 4. Validate JSON configuration files
    print("\n📄 JSON Configuration Files:")
    json_files = [
        "workflow_config.json",
        "workflow_capabilities.json",
    ]
    
    for json_file in json_files:
        if os.path.exists(json_file):
            if not validate_json_file(json_file):
                all_valid = False
        else:
            print(f"⚠️  JSON file not found: {json_file}")
    
    # 5. Validate GitHub Actions workflow files
    print("\n⚙️  GitHub Actions Workflows:")
    workflow_files = [
        ".github/workflows/ci.yml",
        ".github/workflows/code-quality.yml", 
        ".github/workflows/workflow-system-cicd.yml",
        ".github/workflows/aivitals-daily-podcast-automation.yml"
    ]
    
    for workflow_file in workflow_files:
        if not validate_file_exists(workflow_file, f"GitHub Actions workflow"):
            all_valid = False
    
    # 6. Check directory structure
    print("\n📂 Required Directories:")
    required_dirs = [
        "tests",
        ".github/workflows",
        "aican",
        "aican/agents"
    ]
    
    for dir_path in required_dirs:
        if os.path.isdir(dir_path):
            print(f"✅ Directory exists: {dir_path}")
        else:
            print(f"❌ Directory missing: {dir_path}")
            all_valid = False
    
    # 7. Summary
    print("\n" + "=" * 50)
    if all_valid:
        print("🎉 All workflow configurations are valid!")
        print("✅ The repository is ready for CI/CD workflows")
        return 0
    else:
        print("⚠️  Some workflow configuration issues found")
        print("📝 Please review and fix the issues above")
        return 1

if __name__ == "__main__":
    sys.exit(main())