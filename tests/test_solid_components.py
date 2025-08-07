"""
Tests for SOLID-compliant workflow components.

These tests verify that our refactored components work correctly and
follow SOLID principles.
"""

import pytest
import asyncio
import tempfile
import os
from typing import Dict, Any, List

from aican.core.interfaces import ITaskHandler, WorkflowStatus
from aican.execution.task_handlers import ShellCommandHandler, WaitHandler, PythonScriptHandler
from aican.execution.task_registry import TaskHandlerRegistry
from aican.persistence.workflow_repository import SqliteWorkflowRepository
from aican.approval.approval_manager import ApprovalManager
from aican.execution.workflow_executor import WorkflowExecutor
from aican.orchestration.solid_orchestrator import SOLIDWorkflowOrchestrator


# Test Task Handler
class MockTaskHandler(ITaskHandler):
    """Mock task handler for testing."""
    
    async def can_handle(self, task_type: str) -> bool:
        return task_type == "mock_task"
    
    async def execute(self, task_data: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        return {"success": True, "message": "Mock task executed"}
    
    async def validate(self, task_data: Dict[str, Any]) -> List[str]:
        return []


class TestTaskHandlerRegistry:
    """Test task handler registry following OCP."""
    
    @pytest.fixture
    async def registry(self):
        return TaskHandlerRegistry()
    
    @pytest.mark.asyncio
    async def test_register_and_get_handler(self, registry):
        """Test registering and retrieving handlers."""
        handler = MockTaskHandler()
        await registry.register_handler("test_task", handler)
        
        retrieved_handler = await registry.get_handler("test_task")
        assert retrieved_handler is handler
    
    @pytest.mark.asyncio
    async def test_list_supported_types(self, registry):
        """Test listing supported task types."""
        handler1 = MockTaskHandler()
        handler2 = ShellCommandHandler()
        
        await registry.register_handler("mock_task", handler1)
        await registry.register_handler("shell_command", handler2)
        
        types = await registry.list_supported_types()
        assert "mock_task" in types
        assert "shell_command" in types
    
    @pytest.mark.asyncio
    async def test_unknown_handler(self, registry):
        """Test getting unknown handler returns None."""
        handler = await registry.get_handler("unknown_task")
        assert handler is None


class TestWorkflowRepository:
    """Test repository pattern implementation."""
    
    @pytest.fixture
    def temp_db(self):
        """Create temporary database for testing."""
        fd, path = tempfile.mkstemp(suffix='.db')
        os.close(fd)
        yield path
        os.unlink(path)
    
    @pytest.fixture
    async def repository(self, temp_db):
        return SqliteWorkflowRepository(temp_db)
    
    @pytest.mark.asyncio
    async def test_save_and_get_workflow(self, repository):
        """Test saving and retrieving workflows."""
        workflow_data = {
            "id": "test-workflow-1",
            "name": "Test Workflow",
            "description": "A test workflow",
            "tasks": []
        }
        
        workflow_id = await repository.save_workflow(workflow_data)
        assert workflow_id == "test-workflow-1"
        
        retrieved = await repository.get_workflow(workflow_id)
        assert retrieved["id"] == workflow_data["id"]
        assert retrieved["name"] == workflow_data["name"]
    
    @pytest.mark.asyncio
    async def test_list_workflows(self, repository):
        """Test listing workflows."""
        workflow1 = {"id": "wf1", "name": "Workflow 1"}
        workflow2 = {"id": "wf2", "name": "Workflow 2"}
        
        await repository.save_workflow(workflow1)
        await repository.save_workflow(workflow2)
        
        workflows = await repository.list_workflows()
        assert len(workflows) == 2
        
        workflow_ids = [wf["id"] for wf in workflows]
        assert "wf1" in workflow_ids
        assert "wf2" in workflow_ids
    
    @pytest.mark.asyncio
    async def test_save_and_get_execution(self, repository):
        """Test saving and retrieving executions."""
        execution_data = {
            "id": "exec-1",
            "workflow_id": "wf-1",
            "status": "running",
            "context": {"key": "value"}
        }
        
        execution_id = await repository.save_execution(execution_data)
        assert execution_id == "exec-1"
        
        retrieved = await repository.get_execution(execution_id)
        assert retrieved["id"] == execution_data["id"]
        assert retrieved["workflow_id"] == execution_data["workflow_id"]
        assert retrieved["context"] == execution_data["context"]


class TestApprovalManager:
    """Test approval manager SRP implementation."""
    
    @pytest.fixture
    def approval_manager(self):
        return ApprovalManager()
    
    @pytest.mark.asyncio
    async def test_request_approval(self, approval_manager):
        """Test requesting approval."""
        approval_id = await approval_manager.request_approval(
            "wf-1", "exec-1", {"request": "test"}
        )
        
        assert approval_id is not None
        
        status = await approval_manager.check_approval_status(approval_id)
        assert status["status"] == "pending"
        assert status["workflow_id"] == "wf-1"
    
    @pytest.mark.asyncio
    async def test_approve_workflow(self, approval_manager):
        """Test approving workflow."""
        approval_id = await approval_manager.request_approval(
            "wf-1", "exec-1", {"request": "test"}
        )
        
        success = await approval_manager.approve(approval_id, "test_user", "Looks good")
        assert success is True
        
        status = await approval_manager.check_approval_status(approval_id)
        assert status["status"] == "approved"
        assert status["approver"] == "test_user"
        assert status["comments"] == "Looks good"
    
    @pytest.mark.asyncio
    async def test_reject_workflow(self, approval_manager):
        """Test rejecting workflow."""
        approval_id = await approval_manager.request_approval(
            "wf-1", "exec-1", {"request": "test"}
        )
        
        success = await approval_manager.reject(approval_id, "test_user", "Not safe")
        assert success is True
        
        status = await approval_manager.check_approval_status(approval_id)
        assert status["status"] == "rejected"
        assert status["rejection_reason"] == "Not safe"


class TestWorkflowExecutor:
    """Test workflow executor with dependency injection."""
    
    @pytest.fixture
    def temp_db(self):
        fd, path = tempfile.mkstemp(suffix='.db')
        os.close(fd)
        yield path
        os.unlink(path)
    
    @pytest.fixture
    async def components(self, temp_db):
        """Create all components for testing."""
        repository = SqliteWorkflowRepository(temp_db)
        registry = TaskHandlerRegistry()
        approval_manager = ApprovalManager()
        executor = WorkflowExecutor(repository, registry, approval_manager)
        
        # Register test handlers
        await registry.register_handler("wait", WaitHandler())
        await registry.register_handler("mock_task", MockTaskHandler())
        
        return repository, registry, approval_manager, executor
    
    @pytest.mark.asyncio
    async def test_execute_simple_workflow(self, components):
        """Test executing a simple workflow."""
        repository, registry, approval_manager, executor = components
        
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
        
        assert result["success"] is True
        assert len(result["completed_tasks"]) == 1
        assert len(result["failed_tasks"]) == 0


class TestSOLIDOrchestrator:
    """Test the main orchestrator bringing everything together."""
    
    @pytest.fixture
    def temp_db(self):
        fd, path = tempfile.mkstemp(suffix='.db')
        os.close(fd)
        yield path
        os.unlink(path)
    
    @pytest.fixture
    async def orchestrator(self, temp_db):
        config = {"database_path": temp_db}
        orchestrator = SOLIDWorkflowOrchestrator(config=config)
        await orchestrator.initialize()
        return orchestrator
    
    @pytest.mark.asyncio
    async def test_create_workflow(self, orchestrator):
        """Test creating workflow through orchestrator."""
        workflow_def = {
            "name": "Test Workflow",
            "description": "A test workflow",
            "tasks": [
                {
                    "type": "wait",
                    "parameters": {"duration": 0.1}
                }
            ]
        }
        
        workflow_id = await orchestrator.create_workflow(workflow_def)
        assert workflow_id is not None
        
        # Verify workflow was saved
        saved_workflow = await orchestrator.get_workflow(workflow_id)
        assert saved_workflow["name"] == "Test Workflow"
    
    @pytest.mark.asyncio
    async def test_workflow_execution_lifecycle(self, orchestrator):
        """Test complete workflow execution lifecycle."""
        # Create workflow that doesn't require approval
        workflow_def = {
            "name": "Simple Workflow",
            "requires_approval": False,
            "tasks": [
                {
                    "type": "wait",
                    "parameters": {"duration": 0.01}
                }
            ]
        }
        
        workflow_id = await orchestrator.create_workflow(workflow_def)
        
        # Start execution
        execution_id = await orchestrator.start_workflow_execution(workflow_id)
        assert execution_id is not None
        
        # Wait a bit for execution to complete
        await asyncio.sleep(0.1)
        
        # Check execution status
        execution = await orchestrator.get_execution(execution_id)
        assert execution["status"] in ["completed", "running"]  # May still be running
    
    @pytest.mark.asyncio
    async def test_system_status(self, orchestrator):
        """Test getting system status."""
        status = await orchestrator.get_system_status()
        
        assert status["initialized"] is True
        assert isinstance(status["supported_task_types"], list)
        assert "wait" in status["supported_task_types"]
        assert "shell_command" in status["supported_task_types"]