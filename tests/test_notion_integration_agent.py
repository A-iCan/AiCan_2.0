#!/usr/bin/env python3
"""
Tests for Notion Integration Agent

This module contains focused tests for the dedicated Notion Integration Agent,
validating its core functionality, LLM integration, and tool orchestration.
"""

import asyncio
import pytest
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime
from typing import Dict, Any

# Mock the missing dependencies for testing
class MockAiCanAgentState(dict):
    """Mock AiCanAgentState for testing"""
    pass

class MockArtifact:
    """Mock Artifact for testing"""
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            setattr(self, key, value)

class MockArtifactType:
    """Mock ArtifactType for testing"""
    CONFIGURATION = "configuration"

# Patch the imports before importing the agent
import sys
from unittest.mock import MagicMock

# Create mock modules
mock_state_models = MagicMock()
mock_state_models.AiCanAgentState = MockAiCanAgentState
mock_state_models.Artifact = MockArtifact
mock_state_models.ArtifactType = MockArtifactType
mock_state_models.create_initial_state = lambda id, desc: {"id": id, "tasks": [{"description": desc}]}

mock_specialized = MagicMock()

# Create a mock BaseSpecializedAgent
class MockBaseSpecializedAgent:
    def __init__(self, agent_id: str, llm_model=None):
        self.agent_id = agent_id
        self.llm = llm_model
        self.capabilities = {}
        self.is_active = False
    
    async def initialize(self):
        self.is_active = True
    
    def _define_capabilities(self):
        return {}

mock_specialized.BaseSpecializedAgent = MockBaseSpecializedAgent

sys.modules['aican.state.models'] = mock_state_models
sys.modules['aican.agents.specialized'] = mock_specialized

# Now import the agent
from aican.agents.notion_integration_agent import (
    NotionIntegrationAgent,
    NotionOperationType,
    LLMProvider,
    NotionIntegrationRequest,
    NotionIntegrationResponse,
    create_notion_integration_agent,
    notion_integration_context
)


class TestNotionIntegrationAgent:
    """Test suite for NotionIntegrationAgent"""
    
    @pytest.fixture
    def agent(self):
        """Create test agent"""
        return NotionIntegrationAgent()
    
    def test_agent_initialization(self, agent):
        """Test agent initialization"""
        assert agent.agent_id == "notion_integration_agent"
        assert hasattr(agent, 'security_manager')
        assert hasattr(agent, 'llm_orchestrator')
        assert hasattr(agent, 'tool_orchestrator')
        assert hasattr(agent, 'workflow_engine')
        assert agent.metrics["operations_completed"] == 0
    
    def test_capabilities_definition(self, agent):
        """Test agent capabilities"""
        capabilities = agent._define_capabilities()
        
        # Check core Notion operations
        assert "notion_page_creation" in capabilities
        assert "notion_page_updates" in capabilities
        assert "notion_database_operations" in capabilities
        
        # Check LLM integration capabilities
        assert "openai_integration" in capabilities
        assert "anthropic_integration" in capabilities
        assert "google_llm_integration" in capabilities
        
        # Check tool orchestration
        assert "tool_coordination" in capabilities
        assert "workflow_synchronization" in capabilities
        
        # Ensure all capabilities are confidence scores (0-1)
        for capability, score in capabilities.items():
            assert 0 <= score <= 1, f"Capability {capability} has invalid score: {score}"
    
    def test_operation_type_determination(self, agent):
        """Test operation type determination from descriptions"""
        
        test_cases = [
            ("Create a new page in Notion", NotionOperationType.PAGE_CREATE),
            ("Update existing Notion page", NotionOperationType.PAGE_UPDATE),
            ("Query the database for records", NotionOperationType.DATABASE_QUERY),
            ("Sync workflow to Notion", NotionOperationType.WORKFLOW_SYNC),
            ("Real-time update of page", NotionOperationType.REAL_TIME_UPDATE),
            ("Batch operation for multiple pages", NotionOperationType.BATCH_OPERATION),
            ("Some random task", NotionOperationType.PAGE_CREATE)  # Default
        ]
        
        for description, expected_type in test_cases:
            result = agent._determine_operation_type(description)
            assert result == expected_type, f"Failed for: {description}"
    
    def test_llm_preference_extraction(self, agent):
        """Test LLM preference extraction from descriptions"""
        
        test_cases = [
            ("Use OpenAI for this task", LLMProvider.OPENAI),
            ("Process with GPT model", LLMProvider.OPENAI),
            ("Use Anthropic Claude", LLMProvider.ANTHROPIC),
            ("Process with Google Gemini", LLMProvider.GOOGLE),
            ("Use Microsoft Azure", LLMProvider.MICROSOFT),
            ("Use local LLM", LLMProvider.LOCAL),
            ("No LLM specified", LLMProvider.OPENAI)  # Default
        ]
        
        for description, expected_llm in test_cases:
            result = agent._extract_llm_preference(description)
            assert result == expected_llm, f"Failed for: {description}"
    
    def test_required_tools_extraction(self, agent):
        """Test required tools extraction"""
        
        # Test different operation types
        test_cases = [
            (
                "Create a new page", 
                NotionOperationType.PAGE_CREATE,
                ["notion_api", "content_formatter", "template_engine"]
            ),
            (
                "Sync workflow with analytics", 
                NotionOperationType.WORKFLOW_SYNC,
                ["notion_api", "content_formatter", "analytics_tracker"]
            ),
            (
                "Query database with images", 
                NotionOperationType.DATABASE_QUERY,
                ["notion_api", "database_manager", "image_processor"]
            )
        ]
        
        for description, op_type, expected_tools in test_cases:
            result = agent._extract_required_tools(description, op_type)
            for tool in expected_tools:
                assert tool in result, f"Missing tool {tool} for: {description}"
    
    @pytest.mark.asyncio
    async def test_agent_execution(self, agent):
        """Test basic agent execution"""
        
        # Create test state
        state = MockAiCanAgentState({
            "tasks": [{"description": "Create a Notion page using OpenAI"}]
        })
        
        # Execute operation
        result = await agent.execute(state)
        
        # Verify result structure
        assert "success" in result
        assert "response" in result
        assert "operation_id" in result
        
        if result["success"]:
            assert "artifact" in result
            assert "confidence" in result
            
            # Check response structure
            response = result["response"]
            assert "operation_id" in response
            assert "execution_time" in response
    
    @pytest.mark.asyncio
    async def test_performance_metrics(self, agent):
        """Test performance metrics tracking"""
        
        # Get initial metrics
        initial_metrics = await agent.get_performance_metrics()
        assert "operations_completed" in initial_metrics
        assert "success_rate" in initial_metrics
        assert "capabilities" in initial_metrics
        
        # Simulate some operations
        agent._update_metrics(True, 0.5)
        agent._update_metrics(True, 0.3)
        agent._update_metrics(False, 1.0)
        
        # Get updated metrics
        updated_metrics = await agent.get_performance_metrics()
        assert updated_metrics["operations_completed"] == 3
        assert updated_metrics["successful_operations"] == 2
        assert updated_metrics["success_rate"] == 2/3
        assert updated_metrics["average_response_time"] > 0
    
    @pytest.mark.asyncio
    async def test_health_check(self, agent):
        """Test agent health check"""
        
        health = await agent.health_check()
        
        assert "agent_id" in health
        assert "status" in health
        assert "components" in health
        assert "metrics" in health
        assert "timestamp" in health
        
        # Check component statuses
        components = health["components"]
        assert "security_manager" in components
        assert "llm_orchestrator" in components
        assert "tool_orchestrator" in components
        assert "workflow_engine" in components
    
    def test_factory_function(self):
        """Test agent factory function"""
        
        agent = create_notion_integration_agent()
        assert isinstance(agent, NotionIntegrationAgent)
        assert agent.agent_id == "notion_integration_agent"
        
        # Test with custom config
        config = {"custom_setting": "test_value"}
        agent_with_config = create_notion_integration_agent(config)
        assert isinstance(agent_with_config, NotionIntegrationAgent)
    
    @pytest.mark.asyncio
    async def test_context_manager(self):
        """Test async context manager"""
        
        async with notion_integration_context() as agent:
            assert isinstance(agent, NotionIntegrationAgent)
            assert agent.is_active  # Should be initialized
    
    @pytest.mark.asyncio
    async def test_supported_operations_listing(self, agent):
        """Test listing supported operations"""
        
        operations = await agent.list_supported_operations()
        
        assert isinstance(operations, list)
        assert len(operations) > 0
        
        for operation in operations:
            assert "operation" in operation
            assert "description" in operation
            assert "llm_support" in operation
            assert "tool_support" in operation
    
    @pytest.mark.asyncio
    async def test_supported_llms_listing(self, agent):
        """Test listing supported LLMs"""
        
        llms = await agent.list_supported_llms()
        
        assert isinstance(llms, list)
        assert len(llms) > 0
        
        expected_providers = ["openai", "anthropic", "google", "microsoft", "local"]
        found_providers = [llm["provider"] for llm in llms]
        
        for provider in expected_providers:
            assert provider in found_providers
    
    def test_notion_integration_request_creation(self):
        """Test NotionIntegrationRequest creation"""
        
        request = NotionIntegrationRequest(
            operation_type=NotionOperationType.PAGE_CREATE,
            data={"test": "data"},
            llm_provider=LLMProvider.OPENAI,
            tools_required=["notion_api"],
            priority=7
        )
        
        assert request.operation_type == NotionOperationType.PAGE_CREATE
        assert request.data == {"test": "data"}
        assert request.llm_provider == LLMProvider.OPENAI
        assert request.tools_required == ["notion_api"]
        assert request.priority == 7
    
    def test_notion_integration_response_creation(self):
        """Test NotionIntegrationResponse creation"""
        
        response = NotionIntegrationResponse(
            success=True,
            operation_id="test_op_123",
            notion_url="https://notion.so/test",
            execution_time=1.5
        )
        
        assert response.success is True
        assert response.operation_id == "test_op_123"
        assert response.notion_url == "https://notion.so/test"
        assert response.execution_time == 1.5


class TestNotionSecurityManager:
    """Test suite for NotionSecurityManager"""
    
    def test_security_manager_initialization(self):
        """Test security manager initialization"""
        from aican.agents.notion_integration_agent import NotionSecurityManager
        
        manager = NotionSecurityManager()
        assert hasattr(manager, 'logger')
    
    @patch.dict('os.environ', {'NOTION_API_TOKEN': 'real_token_123456789'})
    def test_real_api_token_retrieval(self):
        """Test real API token retrieval"""
        from aican.agents.notion_integration_agent import NotionSecurityManager
        
        manager = NotionSecurityManager()
        token = manager.get_api_token()
        assert token == 'real_token_123456789'
    
    @patch.dict('os.environ', {}, clear=True)
    def test_demo_api_token_fallback(self):
        """Test demo API token fallback"""
        from aican.agents.notion_integration_agent import NotionSecurityManager
        
        manager = NotionSecurityManager()
        token = manager.get_api_token()
        assert token == 'demo_token'
    
    def test_content_sanitization(self):
        """Test content sanitization"""
        from aican.agents.notion_integration_agent import NotionSecurityManager
        
        manager = NotionSecurityManager()
        
        # Test normal content
        result = manager.sanitize_content("Normal content")
        assert result == "Normal content"
        
        # Test content with null bytes
        result = manager.sanitize_content("Content\x00with\x00nulls")
        assert "\x00" not in result
        
        # Test length limiting
        long_content = "A" * 1000
        result = manager.sanitize_content(long_content, max_length=50)
        assert len(result) <= 50
        assert result.endswith("...")


class TestNotionLLMOrchestrator:
    """Test suite for NotionLLMOrchestrator"""
    
    @pytest.mark.asyncio
    async def test_llm_processing(self):
        """Test LLM processing functionality"""
        from aican.agents.notion_integration_agent import NotionLLMOrchestrator
        
        orchestrator = NotionLLMOrchestrator()
        
        result = await orchestrator.process_with_llm(
            "Test content",
            NotionOperationType.PAGE_CREATE,
            LLMProvider.OPENAI
        )
        
        assert "success" in result
        assert "llm_provider" in result
        assert result["llm_provider"] == "openai"
        
        if result["success"]:
            assert "processed_content" in result
            assert "confidence" in result


class TestNotionToolOrchestrator:
    """Test suite for NotionToolOrchestrator"""
    
    @pytest.mark.asyncio
    async def test_tool_execution(self):
        """Test tool execution functionality"""
        from aican.agents.notion_integration_agent import NotionToolOrchestrator
        
        orchestrator = NotionToolOrchestrator()
        
        tools_required = ["notion_api", "content_formatter"]
        data = {"test": "data"}
        
        result = await orchestrator.execute_tools(tools_required, data)
        
        assert "success" in result
        assert "tools_executed" in result
        assert "results" in result
        
        # Check that both tools were executed
        assert "notion_api" in result["results"]
        assert "content_formatter" in result["results"]


class TestNotionWorkflowEngine:
    """Test suite for NotionWorkflowEngine"""
    
    @pytest.mark.asyncio
    async def test_workflow_sync(self):
        """Test workflow synchronization"""
        from aican.agents.notion_integration_agent import NotionWorkflowEngine
        
        engine = NotionWorkflowEngine()
        
        workflow_data = {
            "name": "Test Workflow",
            "description": "Test workflow description",
            "status": "In Progress",
            "phases": [
                {"name": "Phase 1", "status": "completed"},
                {"name": "Phase 2", "status": "in_progress"}
            ]
        }
        
        result = await engine.sync_workflow_to_notion(workflow_data)
        
        assert "success" in result
        assert "workflow_id" in result
        assert "notion_url" in result
        
        if result["success"]:
            assert "page_id" in result
            assert result["sync_status"] == "completed"


def run_simple_test():
    """Run a simple test without pytest"""
    
    print("🧪 Running simple Notion Integration Agent tests...")
    
    # Test agent creation
    agent = create_notion_integration_agent()
    print("✅ Agent creation successful")
    
    # Test capabilities
    capabilities = agent._define_capabilities()
    assert len(capabilities) > 0
    print(f"✅ Capabilities defined: {len(capabilities)} capabilities")
    
    # Test operation type determination
    op_type = agent._determine_operation_type("Create a new Notion page")
    assert op_type == NotionOperationType.PAGE_CREATE
    print("✅ Operation type determination working")
    
    # Test LLM preference extraction
    llm_pref = agent._extract_llm_preference("Use OpenAI for this task")
    assert llm_pref == LLMProvider.OPENAI
    print("✅ LLM preference extraction working")
    
    print("🎉 All simple tests passed!")


if __name__ == "__main__":
    # Run simple tests without external dependencies
    run_simple_test()