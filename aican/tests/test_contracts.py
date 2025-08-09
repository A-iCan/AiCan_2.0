import pytest
import asyncio
from aican.agents.base import BaseAgent, AgentContext, Message, ToolInvocation, SimpleAgent
from aican.tools.base import BaseTool, ToolError, EchoTool, DelayTool


class MockAgentContext:
    """Mock implementation of AgentContext for testing."""
    
    def __init__(self):
        self.variables = {}
        self.tools = {
            "echo": EchoTool(),
            "delay": DelayTool()
        }
    
    def get_variable(self, key: str):
        return self.variables.get(key)
    
    def set_variable(self, key: str, value):
        self.variables[key] = value
    
    async def invoke_tool(self, tool_name: str, arguments):
        if tool_name in self.tools:
            return await self.tools[tool_name].safe_execute(**arguments)
        raise ValueError(f"Tool {tool_name} not found")


class TestAgent(BaseAgent):
    """Test agent that echoes messages with a prefix."""
    
    def __init__(self):
        super().__init__("test_agent", "Test agent for validation")
    
    async def process(self, messages, context):
        last_message = messages[-1] if messages else Message(role="user", content="")
        response_content = f"Test response to: {last_message.content}"
        
        return {
            "message": Message(role="assistant", content=response_content),
            "tool_invocations": []
        }
    
    @property
    def required_tools(self):
        return ["echo"]


@pytest.mark.asyncio
async def test_simple_agent():
    """Test the SimpleAgent implementation."""
    agent = SimpleAgent("simple", "A simple agent", "Hello from simple agent")
    context = MockAgentContext()
    
    messages = [Message(role="user", content="Test message")]
    response = await agent.process(messages, context)
    
    assert response.message is not None
    assert response.message.content == "Hello from simple agent"
    assert response.message.role == "assistant"
    assert len(response.tool_invocations) == 0


@pytest.mark.asyncio
async def test_agent_context():
    """Test the agent context functionality."""
    context = MockAgentContext()
    
    # Test variable management
    context.set_variable("test_key", "test_value")
    assert context.get_variable("test_key") == "test_value"
    assert context.get_variable("nonexistent") is None
    
    # Test tool invocation
    result = await context.invoke_tool("echo", {"message": "test"})
    assert result.success is True
    assert result.result == "Echo: test"


@pytest.mark.asyncio
async def test_echo_tool():
    """Test the EchoTool implementation."""
    tool = EchoTool()
    
    # Test schema
    schema = tool.schema
    assert schema.name == "echo"
    assert "message" in schema.parameters["properties"]
    
    # Test successful execution
    result = await tool.execute(message="Hello")
    assert result.success is True
    assert result.result == "Echo: Hello"
    
    # Test safe execution with validation
    result = await tool.safe_execute(message="Hello")
    assert result.success is True
    
    # Test validation error
    result = await tool.safe_execute()  # Missing required parameter
    assert result.success is False
    assert "Validation error" in result.error


@pytest.mark.asyncio
async def test_delay_tool():
    """Test the DelayTool implementation."""
    tool = DelayTool()
    
    # Test schema
    schema = tool.schema
    assert schema.name == "delay"
    assert "seconds" in schema.parameters["properties"]
    
    # Test successful execution
    start_time = asyncio.get_event_loop().time()
    result = await tool.execute(seconds=0.1)
    end_time = asyncio.get_event_loop().time()
    
    assert result.success is True
    assert end_time - start_time >= 0.1
    
    # Test validation error
    result = await tool.safe_execute(seconds=-1)
    assert result.success is False
    assert "Validation error" in result.error


@pytest.mark.asyncio 
async def test_agent_tool_integration():
    """Test agent and tool integration."""
    context = MockAgentContext()
    
    # Test tool execution through context
    result = await context.invoke_tool("echo", {"message": "integration test"})
    assert result.success is True
    assert "integration test" in result.result
    
    # Test tool not found
    with pytest.raises(ValueError):
        await context.invoke_tool("nonexistent", {})


@pytest.mark.asyncio
async def test_message_creation():
    """Test Message model validation."""
    message = Message(role="user", content="Test content")
    assert message.role == "user"
    assert message.content == "Test content"
    assert message.metadata == {}
    
    # Test with metadata
    message_with_meta = Message(
        role="assistant",
        content="Response",
        metadata={"agent": "test", "timestamp": 123456}
    )
    assert message_with_meta.metadata["agent"] == "test"


@pytest.mark.asyncio
async def test_tool_invocation():
    """Test ToolInvocation model."""
    invocation = ToolInvocation(
        tool_name="echo",
        arguments={"message": "test"},
        invocation_id="test-123"
    )
    assert invocation.tool_name == "echo"
    assert invocation.arguments["message"] == "test"
    assert invocation.invocation_id == "test-123"


def test_agent_validation():
    """Test agent validation methods."""
    agent = SimpleAgent("test", "Test agent")
    context = MockAgentContext()
    
    # Test context validation (should pass by default)
    assert agent.validate_context(context) is True
    
    # Test required tools
    assert agent.required_tools == []


if __name__ == "__main__":
    pytest.main([__file__])