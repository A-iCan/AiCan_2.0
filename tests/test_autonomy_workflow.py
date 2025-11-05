"""
Test suite for the autonomy workflow.

This validates the workflow configuration and backlog processing logic.
"""

import glob
import json
import os
import tempfile
import pytest


def test_backlog_directory_exists():
    """Verify the automation/backlog directory exists."""
    backlog_dir = "automation/backlog"
    assert os.path.exists(backlog_dir), f"Directory {backlog_dir} should exist"
    assert os.path.isdir(backlog_dir), f"{backlog_dir} should be a directory"


def test_backlog_has_jsonl_files():
    """Verify there are .jsonl files in the backlog directory."""
    pattern = "automation/backlog/*.jsonl"
    files = glob.glob(pattern)
    assert len(files) > 0, f"Should have at least one .jsonl file in automation/backlog"


def test_backlog_file_format():
    """Verify backlog files contain valid JSON lines."""
    pattern = "automation/backlog/*.jsonl"
    files = glob.glob(pattern)
    
    for filepath in files:
        with open(filepath) as f:
            line_count = 0
            for line in f:
                line = line.strip()
                if not line:  # Skip empty lines
                    continue
                    
                line_count += 1
                try:
                    task = json.loads(line)
                    assert isinstance(task, dict), f"Each line should be a JSON object in {filepath}"
                except json.JSONDecodeError as e:
                    pytest.fail(f"Invalid JSON in {filepath}: {line[:100]}... Error: {e}")
            
            assert line_count > 0, f"File {filepath} should contain at least one task"


def test_backlog_task_structure():
    """Verify tasks have expected fields."""
    pattern = "automation/backlog/*.jsonl"
    files = glob.glob(pattern)
    
    for filepath in files:
        with open(filepath) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                    
                task = json.loads(line)
                
                # Check for expected fields (not strict requirements)
                if 'id' in task:
                    assert isinstance(task['id'], str), f"Task ID should be a string in {filepath}"
                    
                if 'title' in task:
                    assert isinstance(task['title'], str), f"Task title should be a string in {filepath}"


def test_workflow_file_exists():
    """Verify the autonomy.yml workflow file exists."""
    workflow_path = ".github/workflows/autonomy.yml"
    assert os.path.exists(workflow_path), f"Workflow file {workflow_path} should exist"


def test_workflow_syntax_valid():
    """Verify the workflow file has valid YAML syntax."""
    import yaml
    
    workflow_path = ".github/workflows/autonomy.yml"
    with open(workflow_path) as f:
        try:
            workflow = yaml.safe_load(f)
            assert workflow is not None, "Workflow should parse to a non-None value"
        except yaml.YAMLError as e:
            pytest.fail(f"Invalid YAML in workflow file: {e}")


def test_workflow_has_required_triggers():
    """Verify the workflow has all required trigger types."""
    workflow_path = ".github/workflows/autonomy.yml"
    
    with open(workflow_path) as f:
        content = f.read()
    
    required_strings = [
        'schedule:',
        'workflow_dispatch',
        'repository_dispatch:',
        'autonomy-run',
        'jules-backlog-run',
        'issues:',
        'pull_request:',
        'issue_comment:',
    ]
    
    for required in required_strings:
        assert required in content, f"Workflow should contain '{required}'"


def test_workflow_has_label_and_comment_checks():
    """Verify the workflow checks for auto:* labels and /run comments."""
    workflow_path = ".github/workflows/autonomy.yml"
    
    with open(workflow_path) as f:
        content = f.read()
    
    # Check for auto:* label logic
    assert "startsWith(github.event.label.name, 'auto:')" in content, \
        "Workflow should check for labels starting with 'auto:'"
    
    # Check for /run comment logic
    assert "contains(github.event.comment.body, '/run')" in content, \
        "Workflow should check for '/run' in comments"


def test_backlog_processing_logic():
    """
    Test the backlog processing logic used in the workflow.
    This simulates what the Python inline script does.
    """
    def run_task(task):
        """Mock task execution."""
        return f"[AUTONOMY] Dispatching {task.get('id')}: {task.get('title')}"
    
    # Test with actual backlog files
    results = []
    for path in glob.glob('automation/backlog/*.jsonl'):
        with open(path) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    task = json.loads(line)
                    result = run_task(task)
                    results.append(result)
                except Exception as e:
                    # Should handle bad JSON gracefully
                    assert "bad jsonl" in str(e) or isinstance(e, json.JSONDecodeError)
    
    # Should have processed some tasks
    assert len(results) > 0, "Should have processed at least one task from backlog"


def test_backlog_processing_handles_bad_json():
    """Test that bad JSON is handled gracefully."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.jsonl', delete=False) as f:
        temp_file = f.name
        f.write('{"id": "test-1", "title": "Valid task"}\n')
        f.write('invalid json line\n')
        f.write('{"id": "test-2", "title": "Another valid task"}\n')
    
    try:
        processed = []
        errors = []
        
        with open(temp_file) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    task = json.loads(line)
                    processed.append(task)
                except Exception as e:
                    errors.append(str(e))
        
        # Should process valid lines
        assert len(processed) == 2, "Should process 2 valid JSON lines"
        
        # Should capture error for invalid line
        assert len(errors) == 1, "Should have 1 error for invalid JSON"
        
    finally:
        os.unlink(temp_file)
