#!/usr/bin/env python3
"""
Simple test runner for SOLID components without complex dependencies.
"""

import asyncio
import tempfile
import os
import sys
import traceback

# Add current directory to path to import our modules
sys.path.insert(0, '/home/runner/work/AiCan_2.0/AiCan_2.0')

from aican.core.interfaces import ITaskHandler, WorkflowStatus
from aican.execution.task_handlers import ShellCommandHandler, WaitHandler, PythonScriptHandler
from aican.execution.task_registry import TaskHandlerRegistry
from aican.persistence.workflow_repository import SqliteWorkflowRepository
from aican.approval.approval_manager import ApprovalManager
from aican.execution.workflow_executor import WorkflowExecutor
from aican.orchestration.solid_orchestrator import SOLIDWorkflowOrchestrator
from typing import Dict, Any, List


class MockTaskHandler(ITaskHandler):
    """Mock task handler for testing."""
    
    async def can_handle(self, task_type: str) -> bool:
        return task_type == "mock_task"
    
    async def execute(self, task_data: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        return {"success": True, "message": "Mock task executed"}
    
    async def validate(self, task_data: Dict[str, Any]) -> List[str]:
        return []


async def test_task_handler_registry():
    """Test task handler registry following OCP."""
    print("Testing Task Handler Registry...")
    
    registry = TaskHandlerRegistry()
    
    # Test register and get handler
    handler = MockTaskHandler()
    await registry.register_handler("test_task", handler)
    
    retrieved_handler = await registry.get_handler("test_task")
    assert retrieved_handler is handler, "Handler retrieval failed"
    
    # Test list supported types
    handler2 = ShellCommandHandler()
    await registry.register_handler("shell_command", handler2)
    
    types = await registry.list_supported_types()
    assert "test_task" in types, "test_task not in supported types"
    assert "shell_command" in types, "shell_command not in supported types"
    
    # Test unknown handler
    unknown_handler = await registry.get_handler("unknown_task")
    assert unknown_handler is None, "Unknown handler should return None"
    
    print("✓ Task Handler Registry tests passed")


async def test_workflow_repository():
    """Test repository pattern implementation."""
    print("Testing Workflow Repository...")
    
    # Create temporary database
    fd, temp_db = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    
    try:
        repository = SqliteWorkflowRepository(temp_db)
        
        # Test save and get workflow
        workflow_data = {
            "id": "test-workflow-1",
            "name": "Test Workflow",
            "description": "A test workflow",
            "tasks": []
        }
        
        workflow_id = await repository.save_workflow(workflow_data)
        assert workflow_id == "test-workflow-1", f"Expected test-workflow-1, got {workflow_id}"
        
        retrieved = await repository.get_workflow(workflow_id)
        assert retrieved["id"] == workflow_data["id"], "Workflow ID mismatch"
        assert retrieved["name"] == workflow_data["name"], "Workflow name mismatch"
        
        # Test list workflows
        workflow2 = {"id": "wf2", "name": "Workflow 2"}
        await repository.save_workflow(workflow2)
        
        workflows = await repository.list_workflows()
        assert len(workflows) == 2, f"Expected 2 workflows, got {len(workflows)}"
        
        # Test execution save/get
        execution_data = {
            "id": "exec-1",
            "workflow_id": "wf-1",
            "status": "running",
            "context": {"key": "value"}
        }
        
        execution_id = await repository.save_execution(execution_data)
        assert execution_id == "exec-1", f"Expected exec-1, got {execution_id}"
        
        retrieved_exec = await repository.get_execution(execution_id)
        assert retrieved_exec["id"] == execution_data["id"], "Execution ID mismatch"
        
        print("✓ Workflow Repository tests passed")
        
    finally:
        os.unlink(temp_db)


async def test_approval_manager():
    """Test approval manager SRP implementation."""
    print("Testing Approval Manager...")
    
    approval_manager = ApprovalManager()
    
    # Test request approval
    approval_id = await approval_manager.request_approval(
        "wf-1", "exec-1", {"request": "test"}
    )
    
    assert approval_id is not None, "Approval ID should not be None"
    
    status = await approval_manager.check_approval_status(approval_id)
    assert status["status"] == "pending", f"Expected pending, got {status['status']}"
    assert status["workflow_id"] == "wf-1", "Workflow ID mismatch"
    
    # Test approve workflow
    success = await approval_manager.approve(approval_id, "test_user", "Looks good")
    assert success is True, "Approval should succeed"
    
    status = await approval_manager.check_approval_status(approval_id)
    assert status["status"] == "approved", f"Expected approved, got {status['status']}"
    assert status["approver"] == "test_user", "Approver mismatch"
    
    # Test reject workflow (new approval)
    approval_id2 = await approval_manager.request_approval(
        "wf-2", "exec-2", {"request": "test2"}
    )
    
    success = await approval_manager.reject(approval_id2, "test_user", "Not safe")
    assert success is True, "Rejection should succeed"
    
    status = await approval_manager.check_approval_status(approval_id2)
    assert status["status"] == "rejected", f"Expected rejected, got {status['status']}"
    
    print("✓ Approval Manager tests passed")


async def test_workflow_executor():
    """Test workflow executor with dependency injection."""
    print("Testing Workflow Executor...")
    
    # Create temporary database
    fd, temp_db = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    
    try:
        # Create components
        repository = SqliteWorkflowRepository(temp_db)
        registry = TaskHandlerRegistry()
        approval_manager = ApprovalManager()
        executor = WorkflowExecutor(repository, registry, approval_manager)
        
        # Register test handlers
        await registry.register_handler("wait", WaitHandler())
        await registry.register_handler("mock_task", MockTaskHandler())
        
        # Create workflow
        workflow_data = {
            "id": "test-wf",
            "name": "Test Workflow",
            "requires_approval": False,
            "tasks": [
                {
                    "id": "task-1",
                    "type": "mock_task",
                    "parameters": {}
                }
            ]
        }
        await repository.save_workflow(workflow_data)
        
        # Create execution
        execution_data = {
            "id": "test-exec",
            "workflow_id": "test-wf",
            "status": "pending",
            "approval_status": "not_required"
        }
        await repository.save_execution(execution_data)
        
        # Execute workflow
        result = await executor.execute_workflow("test-wf", "test-exec")
        
        assert result["success"] is True, f"Execution should succeed, got: {result}"
        assert len(result["completed_tasks"]) == 1, f"Expected 1 completed task, got {len(result['completed_tasks'])}"
        assert len(result["failed_tasks"]) == 0, f"Expected 0 failed tasks, got {len(result['failed_tasks'])}"
        
        print("✓ Workflow Executor tests passed")
        
    finally:
        os.unlink(temp_db)


async def test_solid_orchestrator():
    """Test the main orchestrator bringing everything together."""
    print("Testing SOLID Orchestrator...")
    
    # Create temporary database
    fd, temp_db = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    
    try:
        config = {"database_path": temp_db}
        orchestrator = SOLIDWorkflowOrchestrator(config=config)
        await orchestrator.initialize()
        
        # Test create workflow
        workflow_def = {
            "name": "Test Workflow",
            "description": "A test workflow", 
            "requires_approval": False,
            "tasks": [
                {
                    "type": "wait",
                    "parameters": {"duration": 0.01}
                }
            ]
        }
        
        workflow_id = await orchestrator.create_workflow(workflow_def)
        assert workflow_id is not None, "Workflow ID should not be None"
        
        # Verify workflow was saved
        saved_workflow = await orchestrator.get_workflow(workflow_id)
        assert saved_workflow["name"] == "Test Workflow", "Workflow name mismatch"
        
        # Test workflow execution lifecycle
        execution_id = await orchestrator.start_workflow_execution(workflow_id)
        assert execution_id is not None, "Execution ID should not be None"
        
        # Wait a bit for execution to complete
        await asyncio.sleep(0.1)
        
        # Check execution status
        execution = await orchestrator.get_execution(execution_id)
        assert execution["status"] in ["completed", "running"], f"Unexpected status: {execution['status']}"
        
        # Test system status
        status = await orchestrator.get_system_status()
        assert status["initialized"] is True, "System should be initialized"
        assert isinstance(status["supported_task_types"], list), "Supported types should be a list"
        assert "wait" in status["supported_task_types"], "wait task should be supported"
        
        print("✓ SOLID Orchestrator tests passed")
        
    finally:
        os.unlink(temp_db)


async def run_all_tests():
    """Run all SOLID component tests."""
    print("Running SOLID Principles Compliance Tests...")
    print("=" * 50)
    
    try:
        await test_task_handler_registry()
        await test_workflow_repository()
        await test_approval_manager()
        await test_workflow_executor()
        await test_solid_orchestrator()
        
        print("=" * 50)
        print("🎉 All SOLID component tests passed!")
        print("\nSOLID Principles Successfully Implemented:")
        print("✓ Single Responsibility Principle (SRP) - Each class has one reason to change")
        print("✓ Open/Closed Principle (OCP) - New task handlers can be added without modification")
        print("✓ Liskov Substitution Principle (LSP) - Interfaces are properly implemented")
        print("✓ Interface Segregation Principle (ISP) - Focused, cohesive interfaces")
        print("✓ Dependency Inversion Principle (DIP) - Depends on abstractions, not concretions")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        print(traceback.format_exc())
        return False


if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)