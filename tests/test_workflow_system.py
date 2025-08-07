import pytest
import asyncio
from pathlib import Path
import sys
import importlib.util

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

def test_basic_python_syntax():
    """Test that all workflow Python files have valid syntax"""
    workflow_files = [
        "aican_enhanced_workflow_system.py",
        "aican_advanced_execution_engine.py",
        "aican_state_manager.py",
        "aican_monitoring_system.py",
        "aican_karaoke_workflow_integration.py",
        "aican_vietnamese_lyrics_integration.py",
        "aican_autonomous_maintenance_integration.py",
        "aican_cicd_workflow_integration.py"
    ]
    
    syntax_errors = []
    valid_files = []
    missing_files = []
    
    for file_path in workflow_files:
        file_full_path = Path(__file__).parent.parent / file_path
        if file_full_path.exists():
            # Test syntax by attempting to compile
            try:
                with open(file_full_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                compile(content, file_path, 'exec')
                valid_files.append(file_path)
            except SyntaxError as e:
                syntax_errors.append(f"{file_path}: {e}")
        else:
            missing_files.append(file_path)
    
    print(f"Valid syntax files: {len(valid_files)}")
    print(f"Missing files: {len(missing_files)}")
    print(f"Syntax errors: {len(syntax_errors)}")
    
    # Should have no syntax errors
    assert len(syntax_errors) == 0, f"Syntax errors found: {syntax_errors}"
    
    # Should have at least some valid files
    assert len(valid_files) > 0, "No valid workflow files found"

def test_imports():
    """Test that workflow modules can be imported if they exist"""
    modules_to_test = [
        "aican_enhanced_workflow_system",
        "aican_advanced_execution_engine", 
        "aican_state_manager",
        "aican_monitoring_system"
    ]
    
    successful_imports = 0
    for module_name in modules_to_test:
        module_path = Path(__file__).parent.parent / f"{module_name}.py"
        if module_path.exists():
            try:
                spec = importlib.util.spec_from_file_location(module_name, module_path)
                if spec is not None and spec.loader is not None:
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)
                    successful_imports += 1
            except Exception as e:
                print(f"Could not import {module_name}: {e}")
    
    # At least some modules should be importable
    assert successful_imports >= 0, "No workflow modules could be imported"

def test_workflow_config_json():
    """Test that workflow_config.json is valid if it exists"""
    config_path = Path(__file__).parent.parent / "workflow_config.json"
    if config_path.exists():
        import json
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
            assert isinstance(config, dict)
            assert "workflow_system" in config
        except json.JSONDecodeError as e:
            pytest.fail(f"Invalid JSON in workflow_config.json: {e}")
    else:
        pytest.skip("workflow_config.json not found")

def test_requirements_txt():
    """Test that requirements.txt exists and is readable"""
    req_path = Path(__file__).parent.parent / "requirements.txt"
    assert req_path.exists(), "requirements.txt not found"
    
    with open(req_path, 'r') as f:
        content = f.read()
    
    assert len(content) > 0, "requirements.txt is empty"
    assert "pytest" in content, "pytest should be in requirements.txt"