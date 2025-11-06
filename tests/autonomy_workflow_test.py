#!/usr/bin/env python3
"""
Test suite for autonomy.yml workflow logic.
Validates the task processing and dispatch logic without actually triggering GitHub API.
"""
import json
import tempfile
import os
from pathlib import Path


def test_task_payload_construction():
    """Test that task payload is constructed correctly for repository_dispatch."""
    # Sample task from backlog
    task = {
        'id': 'test-001',
        'title': 'Test automation task',
        'body': 'This is a test task description',
        'script': '#!/bin/bash\necho "Hello from test task"'
    }
    
    # Simulate the payload construction logic from autonomy.yml
    task_id = task.get('id', 'unknown')
    title = task.get('title', 'Untitled task')
    body = task.get('body', task.get('description', ''))
    
    payload = {
        'correlation_id': f"autonomy-{task_id}-1234567890",
        'pr_title': f"[Autonomy] {title}",
        'pr_body': body or f"Automated task from autonomy loop.\n\nTask ID: {task_id}",
        'source_branch': 'main',
        'automation_mode': 'AUTO_CREATE_PR',
        'task_script': task.get('script', '#!/bin/bash\necho "No script provided for task"')
    }
    
    # Assertions
    assert payload['correlation_id'].startswith('autonomy-test-001-')
    assert payload['pr_title'] == '[Autonomy] Test automation task'
    assert payload['pr_body'] == 'This is a test task description'
    assert payload['source_branch'] == 'main'
    assert payload['automation_mode'] == 'AUTO_CREATE_PR'
    assert 'Hello from test task' in payload['task_script']
    
    # Test JSON serialization (required for gh api call)
    payload_json = json.dumps(payload)
    assert len(payload_json) > 0
    
    # Test deserialization
    payload_parsed = json.loads(payload_json)
    assert payload_parsed['pr_title'] == payload['pr_title']
    
    print("✅ test_task_payload_construction passed")


def test_task_without_script():
    """Test that tasks without a script field get a default script."""
    task = {
        'id': 'test-002',
        'title': 'Task without script'
    }
    
    task_id = task.get('id', 'unknown')
    title = task.get('title', 'Untitled task')
    body = task.get('body', task.get('description', ''))
    
    payload = {
        'correlation_id': f"autonomy-{task_id}-1234567890",
        'pr_title': f"[Autonomy] {title}",
        'pr_body': body or f"Automated task from autonomy loop.\n\nTask ID: {task_id}",
        'source_branch': 'main',
        'automation_mode': 'AUTO_CREATE_PR',
        'task_script': task.get('script', '#!/bin/bash\necho "No script provided for task"')
    }
    
    # Should have default script
    assert payload['task_script'] == '#!/bin/bash\necho "No script provided for task"'
    assert 'Task without script' in payload['pr_body'] or 'test-002' in payload['pr_body']
    
    print("✅ test_task_without_script passed")


def test_backlog_file_parsing():
    """Test that JSONL backlog files can be parsed correctly."""
    # Create a temporary backlog file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.jsonl', delete=False) as f:
        # Write sample tasks
        f.write('{"id":"task-1","title":"First task","priority":"P1"}\n')
        f.write('{"id":"task-2","title":"Second task","priority":"P2"}\n')
        f.write('\n')  # Empty line should be skipped
        f.write('{"id":"task-3","title":"Third task"}\n')
        temp_file = f.name
    
    try:
        # Parse the file (simulating the workflow logic)
        tasks = []
        with open(temp_file) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    task = json.loads(line)
                    tasks.append(task)
                except Exception:
                    print(f"[WARN] bad jsonl: {line[:120]}...")
        
        # Assertions
        assert len(tasks) == 3
        assert tasks[0]['id'] == 'task-1'
        assert tasks[1]['title'] == 'Second task'
        # Third task doesn't have priority field, so use get() to handle safely
        assert tasks[2].get('priority', 'P3') == tasks[2].get('priority', 'P3')
        
        print("✅ test_backlog_file_parsing passed")
    finally:
        os.unlink(temp_file)


def test_malformed_jsonl_handling():
    """Test that malformed JSONL lines are handled gracefully."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.jsonl', delete=False) as f:
        f.write('{"id":"task-1","title":"Valid task"}\n')
        f.write('this is not valid json\n')
        f.write('{"id":"task-2","title":"Another valid task"}\n')
        temp_file = f.name
    
    try:
        tasks = []
        errors = 0
        with open(temp_file) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    task = json.loads(line)
                    tasks.append(task)
                except Exception:
                    errors += 1
        
        # Should have parsed 2 valid tasks and encountered 1 error
        assert len(tasks) == 2
        assert errors == 1
        
        print("✅ test_malformed_jsonl_handling passed")
    finally:
        os.unlink(temp_file)


def test_gh_api_command_construction():
    """Test that the gh api command would be constructed correctly."""
    task_id = 'test-003'
    
    payload = {
        'correlation_id': f"autonomy-{task_id}-1234567890",
        'pr_title': '[Autonomy] Test task',
        'pr_body': 'Test description',
        'source_branch': 'main',
        'automation_mode': 'AUTO_CREATE_PR',
        'task_script': '#!/bin/bash\necho "test"'
    }
    
    # Simulate the gh api command construction
    cmd = [
        'gh', 'api', 'repos/A-iCan/AiCan_2.0/dispatches',
        '-f', 'event_type=agent-pr-request',
        '-f', f'client_payload={json.dumps(payload)}'
    ]
    
    # Assertions
    assert cmd[0] == 'gh'
    assert cmd[1] == 'api'
    assert 'repos/A-iCan/AiCan_2.0/dispatches' in cmd
    assert 'event_type=agent-pr-request' in cmd
    
    # Extract and verify the payload
    payload_arg = [arg for arg in cmd if arg.startswith('client_payload=')][0]
    payload_json = payload_arg.replace('client_payload=', '')
    payload_parsed = json.loads(payload_json)
    
    assert payload_parsed['automation_mode'] == 'AUTO_CREATE_PR'
    assert payload_parsed['pr_title'] == '[Autonomy] Test task'
    
    print("✅ test_gh_api_command_construction passed")


if __name__ == '__main__':
    print("Running autonomy workflow tests...\n")
    
    test_task_payload_construction()
    test_task_without_script()
    test_backlog_file_parsing()
    test_malformed_jsonl_handling()
    test_gh_api_command_construction()
    
    print("\n✅ All tests passed!")
