import pytest
from aican.agents.base import BaseAgent, AgentContext, Message, ToolInvocation
from aican.tools.base import BaseTool, ToolError


class EchoTool(BaseTool):
    name = "echo"
    
    def __init__(self):
        super().__init__("echo", "Echo input back")
    
    async def _execute(self, **kwargs):
        return kwargs.get("message", "")
    
    def _validate_input(self, **kwargs):
        if "message" not in kwargs:
            raise ValueError("message parameter required")


class TestAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            agent_id="test_agent",
            name="Test Agent",
            capabilities=["test"],
        )
    
    def validate_input(self, messages, context):
        return True
    
    async def execute(self, messages, context):
        from aican.agents.base import AgentResponse
        return AgentResponse(
            message=Message(content="Test response"),
            completed=True,
        )


@pytest.mark.asyncio
async def test_agent_basic_execution():
    """Test basic agent execution."""
    agent = TestAgent()
    context = AgentContext(agent_id="test")
    messages = [Message(content="Hello")]
    
    response = await agent.execute(messages, context)
    
    assert response.completed is True
    assert response.message is not None
    assert response.message.content == "Test response"


@pytest.mark.asyncio
async def test_agent_health_check():
    """Test agent health check."""
    agent = TestAgent()
    
    health = await agent.health_check()
    
    assert health["agent_id"] == "test_agent"
    assert health["status"] == "stopped"  # Not started yet
    assert health["capabilities"] == ["test"]


@pytest.mark.asyncio
async def test_agent_lifecycle():
    """Test agent start/stop lifecycle."""
    agent = TestAgent()
    
    assert not agent.is_running
    
    await agent.start()
    assert agent.is_running
    
    health = await agent.health_check()
    assert health["status"] == "healthy"
    
    await agent.stop()
    assert not agent.is_running


@pytest.mark.asyncio
async def test_tool_successful_execution():
    """Test successful tool execution."""
    tool = EchoTool()
    
    result = await tool.execute(message="Hello, World!")
    
    assert result["success"] is True
    assert result["result"] == "Hello, World!"
    assert result["attempt"] == 1
    assert "execution_time_ms" in result


@pytest.mark.asyncio
async def test_tool_validation_error():
    """Test tool input validation."""
    tool = EchoTool()
    
    with pytest.raises(ToolError) as exc_info:
        await tool.execute()  # Missing required 'message' parameter
    
    assert "validation" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_tool_health_check():
    """Test tool health check."""
    tool = EchoTool()
    
    # Execute once to get some stats
    await tool.execute(message="test")
    
    health = await tool.health_check()
    
    assert health["name"] == "echo"
    assert health["status"] == "healthy"
    assert health["stats"]["call_count"] == 1
    assert health["stats"]["success_count"] == 1


@pytest.mark.asyncio
async def test_tool_stats_tracking():
    """Test tool statistics tracking."""
    tool = EchoTool()
    
    # Execute successfully
    await tool.execute(message="test1")
    await tool.execute(message="test2")
    
    stats = tool.get_stats()
    
    assert stats["call_count"] == 2
    assert stats["success_count"] == 2
    assert stats["error_count"] == 0
    assert stats["success_rate"] == 1.0


def test_message_creation():
    """Test message model creation."""
    message = Message(content="Test message")
    
    assert message.content == "Test message"
    assert message.role == "user"
    assert message.id is not None
    assert message.timestamp is not None


def test_tool_invocation_creation():
    """Test tool invocation model creation."""
    invocation = ToolInvocation(
        tool_name="test_tool",
        parameters={"param": "value"}
    )
    
    assert invocation.tool_name == "test_tool"
    assert invocation.parameters == {"param": "value"}
    assert invocation.invocation_id is not None
    assert invocation.timestamp is not None


def test_agent_context_creation():
    """Test agent context model creation."""
    context = AgentContext(
        agent_id="test_agent",
        available_tools=["tool1", "tool2"]
    )
    
    assert context.agent_id == "test_agent"
    assert context.available_tools == ["tool1", "tool2"]
    assert context.metadata == {}


@pytest.mark.asyncio
async def test_agent_capability_check():
    """Test agent capability checking."""
    agent = TestAgent()
    context = AgentContext(agent_id="test")
    
    # Should handle 'test' capability
    can_handle = await agent.can_handle("test", context)
    assert can_handle is True
    
    # Should not handle unknown capability
    can_handle = await agent.can_handle("unknown", context)
    assert can_handle is False


def test_agent_schema():
    """Test agent schema generation."""
    agent = TestAgent()
    
    schema = agent.get_schema()
    
    assert schema["agent_id"] == "test_agent"
    assert schema["name"] == "Test Agent"
    assert schema["capabilities"] == ["test"]
    assert "input_schema" in schema
    assert "output_schema" in schema


def test_tool_schema():
    """Test tool schema generation."""
    tool = EchoTool()
    
    schema = tool.get_schema()
    
    assert schema["name"] == "echo"
    assert schema["description"] == "Echo input back"
    assert schema["timeout_seconds"] == 30.0
    assert schema["max_retries"] == 3
    assert "input_schema" in schema
    assert "output_schema" in schema