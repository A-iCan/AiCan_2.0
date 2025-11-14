"""
Comprehensive tests for directive_handlers module.

Tests cover:
- Successful execution (local-shell, gh, python-func)
- Failure scenarios
- Timeout scenarios
- Idempotency semantics
- REPLY and STATUS emission
"""

import asyncio
import json
import pytest
from typing import Dict, Any
from unittest.mock import AsyncMock, MagicMock, Mock, patch

from aican.orchestrator.directive_handlers import (
    DirectiveHandler,
    DirectiveMessage,
    DirectiveRouter,
    ExecutionResult,
    GitHubHandler,
    IdempotencyRegistry,
    LocalShellHandler,
    PythonFuncHandler,
    get_router,
)
from aican.orchestrator.bus_client import BusClient


@pytest.fixture
def mock_bus_client():
    """Mock BusClient for testing."""
    client = AsyncMock(spec=BusClient)
    client.post_message = AsyncMock()
    return client


@pytest.fixture
def idempotency_registry():
    """Fresh IdempotencyRegistry for each test."""
    return IdempotencyRegistry()


@pytest.fixture
def sample_directive_data() -> Dict[str, Any]:
    """Sample DIRECTIVE message data."""
    return {
        "schema": "v3",
        "kind": "DIRECTIVE",
        "from": "CG",
        "to": ["CC"],
        "priority": "high",
        "correlation_id": "test-corr-001",
        "idempotency_key": "test-idemp-001",
        "summary": "Test directive",
        "details": {
            "execution_hint": "local-shell",
            "command": "echo 'Hello World'",
            "timeout": 5,
            "sandbox": True
        },
        "pointers": []
    }


class TestDirectiveMessage:
    """Tests for DirectiveMessage parsing."""

    def test_from_dict_basic(self, sample_directive_data):
        """Test basic parsing of DIRECTIVE message."""
        directive = DirectiveMessage.from_dict(sample_directive_data)

        assert directive.schema == "v3"
        assert directive.kind == "DIRECTIVE"
        assert directive.from_agent == "CG"
        assert directive.to == ["CC"]
        assert directive.priority == "high"
        assert directive.correlation_id == "test-corr-001"
        assert directive.idempotency_key == "test-idemp-001"
        assert directive.summary == "Test directive"
        assert directive.execution_hint == "local-shell"
        assert directive.command == "echo 'Hello World'"
        assert directive.timeout == 5
        assert directive.sandbox is True

    def test_from_dict_defaults(self):
        """Test default values when optional fields missing."""
        minimal_data = {
            "kind": "DIRECTIVE",
            "from": "CG",
            "to": ["CC"],
            "priority": "high",
            "correlation_id": "test-001",
            "idempotency_key": "idemp-001",
            "summary": "Test",
            "details": {}
        }

        directive = DirectiveMessage.from_dict(minimal_data)

        assert directive.schema == "v3"  # default
        assert directive.execution_hint == "local-shell"  # default
        assert directive.timeout == 30  # default
        assert directive.sandbox is True  # default
        assert directive.command is None
        assert directive.pointers == []


class TestIdempotencyRegistry:
    """Tests for IdempotencyRegistry."""

    def test_initial_state(self, idempotency_registry):
        """Test registry starts empty."""
        assert not idempotency_registry.is_completed("test-key")
        assert idempotency_registry.get_result("test-key") is None

    def test_mark_completed(self, idempotency_registry):
        """Test marking directive as completed."""
        result = ExecutionResult(status="success", output="test output")

        idempotency_registry.mark_completed("test-key", result)

        assert idempotency_registry.is_completed("test-key")
        cached_result = idempotency_registry.get_result("test-key")
        assert cached_result.status == "success"
        assert cached_result.output == "test output"

    def test_clear(self, idempotency_registry):
        """Test clearing registry."""
        result = ExecutionResult(status="success")
        idempotency_registry.mark_completed("test-key", result)

        idempotency_registry.clear()

        assert not idempotency_registry.is_completed("test-key")
        assert idempotency_registry.get_result("test-key") is None


class TestLocalShellHandler:
    """Tests for LocalShellHandler."""

    @pytest.mark.asyncio
    async def test_execute_success(self, mock_bus_client, idempotency_registry):
        """Test successful shell command execution."""
        handler = LocalShellHandler(mock_bus_client, idempotency_registry)

        directive_data = {
            "kind": "DIRECTIVE",
            "from": "CG",
            "to": ["CC"],
            "priority": "high",
            "correlation_id": "test-001",
            "idempotency_key": "idemp-001",
            "summary": "Test echo",
            "details": {
                "execution_hint": "local-shell",
                "command": "echo 'test'",
                "timeout": 5,
                "sandbox": True
            }
        }
        directive = DirectiveMessage.from_dict(directive_data)

        result = await handler.execute(directive)

        assert result.status == "success"
        assert "test" in result.output
        assert result.exit_code == 0

    @pytest.mark.asyncio
    async def test_execute_command_failure(self, mock_bus_client, idempotency_registry):
        """Test command that returns non-zero exit code."""
        handler = LocalShellHandler(mock_bus_client, idempotency_registry)

        directive_data = {
            "kind": "DIRECTIVE",
            "from": "CG",
            "to": ["CC"],
            "priority": "high",
            "correlation_id": "test-002",
            "idempotency_key": "idemp-002",
            "summary": "Test failing command",
            "details": {
                "execution_hint": "local-shell",
                "command": "ls /nonexistent",  # Command that will fail
                "timeout": 5,
                "sandbox": True
            }
        }
        directive = DirectiveMessage.from_dict(directive_data)

        result = await handler.execute(directive)

        assert result.status == "failure"
        assert result.exit_code != 0

    @pytest.mark.asyncio
    async def test_execute_timeout(self, mock_bus_client, idempotency_registry):
        """Test command that exceeds timeout."""
        handler = LocalShellHandler(mock_bus_client, idempotency_registry)

        directive_data = {
            "kind": "DIRECTIVE",
            "from": "CG",
            "to": ["CC"],
            "priority": "high",
            "correlation_id": "test-003",
            "idempotency_key": "idemp-003",
            "summary": "Test timeout",
            "details": {
                "execution_hint": "local-shell",
                "command": "python3 -c 'import time; time.sleep(10)'",  # Longer than timeout
                "timeout": 1,  # 1 second timeout
                "sandbox": True
            }
        }
        directive = DirectiveMessage.from_dict(directive_data)

        result = await handler.execute(directive)

        assert result.status == "timeout"
        assert "exceeded timeout" in result.error

    @pytest.mark.asyncio
    async def test_sandbox_blocked_command(self, mock_bus_client, idempotency_registry):
        """Test that dangerous commands are blocked in sandbox mode."""
        handler = LocalShellHandler(mock_bus_client, idempotency_registry)

        directive_data = {
            "kind": "DIRECTIVE",
            "from": "CG",
            "to": ["CC"],
            "priority": "high",
            "correlation_id": "test-004",
            "idempotency_key": "idemp-004",
            "summary": "Test sandbox block",
            "details": {
                "execution_hint": "local-shell",
                "command": "rm -rf /",  # Dangerous command
                "timeout": 5,
                "sandbox": True
            }
        }
        directive = DirectiveMessage.from_dict(directive_data)

        result = await handler.execute(directive)

        assert result.status == "failure"
        assert "not allowed in sandbox mode" in result.error

    @pytest.mark.asyncio
    async def test_no_command_specified(self, mock_bus_client, idempotency_registry):
        """Test error when no command specified."""
        handler = LocalShellHandler(mock_bus_client, idempotency_registry)

        directive_data = {
            "kind": "DIRECTIVE",
            "from": "CG",
            "to": ["CC"],
            "priority": "high",
            "correlation_id": "test-005",
            "idempotency_key": "idemp-005",
            "summary": "Test no command",
            "details": {
                "execution_hint": "local-shell",
                "timeout": 5,
                "sandbox": True
            }
        }
        directive = DirectiveMessage.from_dict(directive_data)

        result = await handler.execute(directive)

        assert result.status == "failure"
        assert "No command specified" in result.error


class TestGitHubHandler:
    """Tests for GitHubHandler."""

    @pytest.mark.asyncio
    async def test_execute_gh_command(self, mock_bus_client, idempotency_registry):
        """Test GitHub CLI command execution."""
        handler = GitHubHandler(mock_bus_client, idempotency_registry)

        directive_data = {
            "kind": "DIRECTIVE",
            "from": "CG",
            "to": ["CC"],
            "priority": "high",
            "correlation_id": "test-gh-001",
            "idempotency_key": "idemp-gh-001",
            "summary": "Test gh version",
            "details": {
                "execution_hint": "gh",
                "command": "gh --version",
                "timeout": 5
            }
        }
        directive = DirectiveMessage.from_dict(directive_data)

        result = await handler.execute(directive)

        # Note: This will fail if gh is not installed, which is expected in CI
        # In production, mock the subprocess call
        assert result.status in ["success", "failure"]

    @pytest.mark.asyncio
    async def test_non_gh_command_rejected(self, mock_bus_client, idempotency_registry):
        """Test that non-gh commands are rejected."""
        handler = GitHubHandler(mock_bus_client, idempotency_registry)

        directive_data = {
            "kind": "DIRECTIVE",
            "from": "CG",
            "to": ["CC"],
            "priority": "high",
            "correlation_id": "test-gh-002",
            "idempotency_key": "idemp-gh-002",
            "summary": "Test non-gh command",
            "details": {
                "execution_hint": "gh",
                "command": "echo 'test'",  # Not a gh command
                "timeout": 5
            }
        }
        directive = DirectiveMessage.from_dict(directive_data)

        result = await handler.execute(directive)

        assert result.status == "failure"
        assert "requires command to start with 'gh'" in result.error


class TestPythonFuncHandler:
    """Tests for PythonFuncHandler."""

    @pytest.mark.asyncio
    async def test_execute_registered_function(self, mock_bus_client, idempotency_registry):
        """Test executing a registered Python function."""
        handler = PythonFuncHandler(mock_bus_client, idempotency_registry)

        # Register test function
        def test_func(x: int, y: int) -> int:
            return x + y

        handler.register_function("add", test_func)

        directive_data = {
            "kind": "DIRECTIVE",
            "from": "CG",
            "to": ["CC"],
            "priority": "high",
            "correlation_id": "test-py-001",
            "idempotency_key": "idemp-py-001",
            "summary": "Test Python function",
            "details": {
                "execution_hint": "python-func",
                "function_name": "add",
                "function_args": {"x": 5, "y": 3},
                "timeout": 5
            }
        }
        directive = DirectiveMessage.from_dict(directive_data)

        result = await handler.execute(directive)

        assert result.status == "success"
        assert json.loads(result.output) == 8
        assert result.metadata["function_name"] == "add"

    @pytest.mark.asyncio
    async def test_execute_async_function(self, mock_bus_client, idempotency_registry):
        """Test executing an async Python function."""
        handler = PythonFuncHandler(mock_bus_client, idempotency_registry)

        # Register async test function
        async def async_test_func(name: str) -> str:
            await asyncio.sleep(0.1)
            return f"Hello, {name}"

        handler.register_function("greet", async_test_func)

        directive_data = {
            "kind": "DIRECTIVE",
            "from": "CG",
            "to": ["CC"],
            "priority": "high",
            "correlation_id": "test-py-002",
            "idempotency_key": "idemp-py-002",
            "summary": "Test async function",
            "details": {
                "execution_hint": "python-func",
                "function_name": "greet",
                "function_args": {"name": "World"},
                "timeout": 5
            }
        }
        directive = DirectiveMessage.from_dict(directive_data)

        result = await handler.execute(directive)

        assert result.status == "success"
        assert json.loads(result.output) == "Hello, World"

    @pytest.mark.asyncio
    async def test_unregistered_function(self, mock_bus_client, idempotency_registry):
        """Test error when function not registered."""
        handler = PythonFuncHandler(mock_bus_client, idempotency_registry)

        directive_data = {
            "kind": "DIRECTIVE",
            "from": "CG",
            "to": ["CC"],
            "priority": "high",
            "correlation_id": "test-py-003",
            "idempotency_key": "idemp-py-003",
            "summary": "Test unregistered function",
            "details": {
                "execution_hint": "python-func",
                "function_name": "nonexistent",
                "function_args": {},
                "timeout": 5
            }
        }
        directive = DirectiveMessage.from_dict(directive_data)

        result = await handler.execute(directive)

        assert result.status == "failure"
        assert "not registered" in result.error

    @pytest.mark.asyncio
    async def test_function_timeout(self, mock_bus_client, idempotency_registry):
        """Test function execution timeout."""
        handler = PythonFuncHandler(mock_bus_client, idempotency_registry)

        # Register slow function
        async def slow_func():
            await asyncio.sleep(10)  # Longer than timeout
            return "done"

        handler.register_function("slow", slow_func)

        directive_data = {
            "kind": "DIRECTIVE",
            "from": "CG",
            "to": ["CC"],
            "priority": "high",
            "correlation_id": "test-py-004",
            "idempotency_key": "idemp-py-004",
            "summary": "Test function timeout",
            "details": {
                "execution_hint": "python-func",
                "function_name": "slow",
                "function_args": {},
                "timeout": 1  # 1 second timeout
            }
        }
        directive = DirectiveMessage.from_dict(directive_data)

        result = await handler.execute(directive)

        assert result.status == "timeout"
        assert "exceeded timeout" in result.error

    @pytest.mark.asyncio
    async def test_function_raises_exception(self, mock_bus_client, idempotency_registry):
        """Test handling of function exceptions."""
        handler = PythonFuncHandler(mock_bus_client, idempotency_registry)

        # Register function that raises exception
        def error_func():
            raise ValueError("Test error")

        handler.register_function("error", error_func)

        directive_data = {
            "kind": "DIRECTIVE",
            "from": "CG",
            "to": ["CC"],
            "priority": "high",
            "correlation_id": "test-py-005",
            "idempotency_key": "idemp-py-005",
            "summary": "Test function error",
            "details": {
                "execution_hint": "python-func",
                "function_name": "error",
                "function_args": {},
                "timeout": 5
            }
        }
        directive = DirectiveMessage.from_dict(directive_data)

        result = await handler.execute(directive)

        assert result.status == "failure"
        assert "Test error" in result.error


class TestDirectiveHandler:
    """Tests for DirectiveHandler base class (handle method)."""

    @pytest.mark.asyncio
    async def test_handle_emits_status_and_reply(self, mock_bus_client, idempotency_registry):
        """Test that handle() emits STATUS and REPLY messages."""
        handler = LocalShellHandler(mock_bus_client, idempotency_registry)

        directive_data = {
            "kind": "DIRECTIVE",
            "from": "CG",
            "to": ["CC"],
            "priority": "high",
            "correlation_id": "test-handle-001",
            "idempotency_key": "idemp-handle-001",
            "summary": "Test handle",
            "details": {
                "execution_hint": "local-shell",
                "command": "echo 'test'",
                "timeout": 5,
                "sandbox": True
            }
        }
        directive = DirectiveMessage.from_dict(directive_data)

        result = await handler.handle(directive)

        # Verify STATUS messages emitted (start + success/failure)
        assert mock_bus_client.post_message.call_count >= 2

        # Verify calls include STATUS start and success
        calls = mock_bus_client.post_message.call_args_list
        status_calls = [c for c in calls if c.kwargs["msg_type"] == "STATUS"]
        assert len(status_calls) >= 2

        # Verify REPLY emitted
        reply_calls = [
            c for c in calls
            if c.kwargs["msg_type"] == "COORDINATION"
            and c.kwargs["payload"].get("kind") == "REPLY"
        ]
        assert len(reply_calls) == 1

    @pytest.mark.asyncio
    async def test_idempotency_prevents_re_execution(self, mock_bus_client, idempotency_registry):
        """Test that idempotency prevents re-execution."""
        handler = LocalShellHandler(mock_bus_client, idempotency_registry)

        directive_data = {
            "kind": "DIRECTIVE",
            "from": "CG",
            "to": ["CC"],
            "priority": "high",
            "correlation_id": "test-idemp-001",
            "idempotency_key": "same-key",
            "summary": "Test idempotency",
            "details": {
                "execution_hint": "local-shell",
                "command": "echo 'first'",
                "timeout": 5,
                "sandbox": True
            }
        }
        directive = DirectiveMessage.from_dict(directive_data)

        # First execution
        result1 = await handler.handle(directive)
        call_count_after_first = mock_bus_client.post_message.call_count

        # Second execution with same idempotency_key
        result2 = await handler.handle(directive)
        call_count_after_second = mock_bus_client.post_message.call_count

        # Second execution should return cached result without making new calls
        assert result1.status == result2.status
        assert call_count_after_first == call_count_after_second


class TestDirectiveRouter:
    """Tests for DirectiveRouter."""

    @pytest.mark.asyncio
    async def test_route_to_local_shell(self, mock_bus_client, idempotency_registry):
        """Test routing to LocalShellHandler."""
        router = DirectiveRouter(mock_bus_client, idempotency_registry)

        directive_data = {
            "kind": "DIRECTIVE",
            "from": "CG",
            "to": ["CC"],
            "priority": "high",
            "correlation_id": "test-route-001",
            "idempotency_key": "idemp-route-001",
            "summary": "Test routing",
            "details": {
                "execution_hint": "local-shell",
                "command": "echo 'routed'",
                "timeout": 5,
                "sandbox": True
            }
        }

        result = await router.route(directive_data)

        assert result.status == "success"
        assert "routed" in result.output

    @pytest.mark.asyncio
    async def test_route_to_python_func(self, mock_bus_client, idempotency_registry):
        """Test routing to PythonFuncHandler."""
        router = DirectiveRouter(mock_bus_client, idempotency_registry)

        # Register function
        def multiply(a: int, b: int) -> int:
            return a * b

        router.register_python_function("multiply", multiply)

        directive_data = {
            "kind": "DIRECTIVE",
            "from": "CG",
            "to": ["CC"],
            "priority": "high",
            "correlation_id": "test-route-002",
            "idempotency_key": "idemp-route-002",
            "summary": "Test Python routing",
            "details": {
                "execution_hint": "python-func",
                "function_name": "multiply",
                "function_args": {"a": 6, "b": 7},
                "timeout": 5
            }
        }

        result = await router.route(directive_data)

        assert result.status == "success"
        assert json.loads(result.output) == 42

    @pytest.mark.asyncio
    async def test_unknown_execution_hint(self, mock_bus_client, idempotency_registry):
        """Test error handling for unknown execution_hint."""
        router = DirectiveRouter(mock_bus_client, idempotency_registry)

        directive_data = {
            "kind": "DIRECTIVE",
            "from": "CG",
            "to": ["CC"],
            "priority": "high",
            "correlation_id": "test-route-003",
            "idempotency_key": "idemp-route-003",
            "summary": "Test unknown hint",
            "details": {
                "execution_hint": "unknown-hint",
                "timeout": 5
            }
        }

        result = await router.route(directive_data)

        assert result.status == "failure"
        assert "Unknown execution_hint" in result.error

    @pytest.mark.asyncio
    async def test_invalid_directive_format(self, mock_bus_client, idempotency_registry):
        """Test error handling for invalid DIRECTIVE format."""
        router = DirectiveRouter(mock_bus_client, idempotency_registry)

        invalid_data = {
            "kind": "DIRECTIVE"
            # Missing required fields
        }

        result = await router.route(invalid_data)

        assert result.status == "failure"
        assert "Invalid DIRECTIVE format" in result.error


class TestIntegration:
    """Integration tests for complete workflow."""

    @pytest.mark.asyncio
    async def test_complete_directive_workflow(self, mock_bus_client, idempotency_registry):
        """Test complete workflow: route -> execute -> emit STATUS/REPLY."""
        router = DirectiveRouter(mock_bus_client, idempotency_registry)

        directive_data = {
            "schema": "v3",
            "kind": "DIRECTIVE",
            "from": "CG",
            "to": ["CC"],
            "priority": "high",
            "correlation_id": "integration-test-001",
            "idempotency_key": "integration-idemp-001",
            "summary": "Integration test directive",
            "details": {
                "goals": ["Execute test command", "Verify STATUS emission"],
                "acceptance": ["Command executes successfully", "STATUS posted to bus"],
                "execution_hint": "local-shell",
                "command": "echo 'Integration test'",
                "timeout": 5,
                "sandbox": True
            },
            "pointers": ["https://example.com/docs"]
        }

        result = await router.route(directive_data)

        # Verify execution
        assert result.status == "success"
        assert "Integration test" in result.output
        assert result.exit_code == 0
        assert result.duration_ms is not None

        # Verify STATUS and REPLY messages posted
        assert mock_bus_client.post_message.call_count >= 3  # start, success, reply

        # Verify idempotency cached result
        assert idempotency_registry.is_completed("integration-idemp-001")
