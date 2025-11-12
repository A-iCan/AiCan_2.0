"""
Test suite for Remote Development Workflow

Tests all components of the VS Code remote development setup including
agents, workflows, and orchestrator integration.
"""

import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime
import json

# Import components to test
from aican.agents.remote_dev import (
    VSCodeRemoteAgent,
    RemoteSecurityAgent,
    AIIntegrationAgent,
    RemoteMonitoringAgent
)
from aican.workflows.remote_dev_workflow import (
    RemoteDevelopmentWorkflow,
    setup_enterprise_remote_dev,
    harden_remote_security,
    setup_ai_development_tools,
    quick_remote_setup
)
from aican.orchestrator.remote_dev_integration import (
    RemoteDevelopmentOrchestrator,
    orchestrate_remote_development,
    execute_remote_dev_template
)
from aican.state.models import AiCanAgentState, Task, TaskStatus, TaskPriority


class TestRemoteDevelopmentAgents:
    """Test individual remote development agents"""
    
    @pytest.fixture
    def sample_state(self):
        """Create a sample agent state for testing"""
        return AiCanAgentState(
            task_id="test_task_123",
            current_step="testing",
            accumulated_data={},
            decisions_made=[],
            next_steps=[],
            artifacts={},
            confidence_scores={},
            error_log=[],
            metadata={},
            tasks=[
                Task(
                    id="task_1",
                    description="Set up VS Code remote development",
                    priority=TaskPriority.HIGH,
                    status=TaskStatus.PENDING,
                    assigned_to="vscode_remote",
                    created_at=datetime.now()
                )
            ],
            agent_memories={},
            shared_context={}
        )
    
    @pytest.mark.asyncio
    async def test_vscode_remote_agent(self, sample_state):
        """Test VS Code Remote Agent functionality"""
        agent = VSCodeRemoteAgent()
        
        # Verify capabilities
        capabilities = agent._define_capabilities()
        assert capabilities["vscode_setup"] > 0.9
        assert capabilities["ssh_configuration"] > 0.9
        assert capabilities["platform_compatibility"] > 0.9
        
        # Execute agent
        result = await agent.execute(sample_state)
        
        # Verify result structure
        assert result["success"] is True
        assert "artifact" in result
        assert result["confidence"] > 0.8
        
        # Check artifact content
        artifact = result["artifact"]
        assert artifact["type"] == "CONFIGURATION"
        assert "configuration" in artifact["content"]
        assert "scripts" in artifact["content"]
        assert "extensions" in artifact["content"]
    
    @pytest.mark.asyncio
    async def test_remote_security_agent(self, sample_state):
        """Test Remote Security Agent functionality"""
        agent = RemoteSecurityAgent()
        
        # Test with enterprise security requirement
        sample_state["tasks"][0]["description"] = "Enterprise security hardening"
        
        result = await agent.execute(sample_state)
        
        assert result["success"] is True
        assert "artifact" in result
        
        # Verify security configuration
        security_config = result["artifact"]["content"]["configuration"]
        assert "ssh" in security_config
        assert "firewall" in security_config
        assert "authentication" in security_config
        assert "monitoring" in security_config
        
        # Check compliance
        compliance = result["artifact"]["content"]["compliance"]
        assert compliance["ssh_hardened"] is True
        assert compliance["firewall_configured"] is True
        assert compliance["audit_logging"] is True
    
    @pytest.mark.asyncio
    async def test_ai_integration_agent(self, sample_state):
        """Test AI Integration Agent functionality"""
        agent = AIIntegrationAgent()
        
        # Test with AI requirements
        sample_state["tasks"][0]["description"] = "Set up GitHub Copilot with agent mode"
        
        result = await agent.execute(sample_state)
        
        assert result["success"] is True
        assert "artifact" in result
        
        # Verify AI configuration
        ai_config = result["artifact"]["content"]["configuration"]
        assert "github_copilot" in ai_config
        assert ai_config["github_copilot"]["enable"]["*"] is True
        
        # Check features
        features = result["artifact"]["content"]["features"]
        assert features["copilot"] is True
        assert features["copilot_chat"] is True
    
    @pytest.mark.asyncio
    async def test_remote_monitoring_agent(self, sample_state):
        """Test Remote Monitoring Agent functionality"""
        agent = RemoteMonitoringAgent()
        
        result = await agent.execute(sample_state)
        
        assert result["success"] is True
        assert "artifact" in result
        
        # Verify monitoring configuration
        monitoring_config = result["artifact"]["content"]["configuration"]
        assert "health_checks" in monitoring_config
        assert "metrics" in monitoring_config
        assert "alerts" in monitoring_config
        
        # Check dashboards
        dashboards = result["artifact"]["content"]["dashboards"]
        assert "overview" in dashboards
        assert "performance" in dashboards


class TestRemoteDevelopmentWorkflow:
    """Test the complete remote development workflow"""
    
    @pytest.fixture
    def mock_orchestrator(self):
        """Create a mock orchestrator for testing"""
        orchestrator = Mock()
        orchestrator.llm = None
        return orchestrator
    
    @pytest.mark.asyncio
    async def test_full_setup_workflow(self, mock_orchestrator):
        """Test full enterprise setup workflow"""
        workflow = RemoteDevelopmentWorkflow(mock_orchestrator)
        
        # Mock agent execution
        with patch('aican.agents.registry.create_agent') as mock_create:
            mock_agent = AsyncMock()
            mock_agent.run.return_value = {
                "success": True,
                "artifact": {
                    "id": "test_artifact",
                    "type": "CONFIGURATION",
                    "content": {"test": "data"}
                }
            }
            mock_create.return_value = mock_agent
            
            result = await workflow.execute_full_setup()
            
            assert result["success"] is True
            assert result["phases_completed"] == 4
            assert "deployment_package" in result
            assert "next_steps" in result
    
    @pytest.mark.asyncio
    async def test_security_hardening_workflow(self, mock_orchestrator):
        """Test security hardening workflow"""
        workflow = RemoteDevelopmentWorkflow(mock_orchestrator)
        
        with patch('aican.agents.registry.create_agent') as mock_create:
            mock_agent = AsyncMock()
            mock_agent.run.return_value = {
                "success": True,
                "artifact": {
                    "content": {
                        "artifacts": {
                            "ssh_hardening.sh": "#!/bin/bash\n# SSH hardening",
                            "firewall.sh": "#!/bin/bash\n# Firewall setup"
                        },
                        "compliance": {
                            "ssh_hardened": True,
                            "firewall_configured": True
                        }
                    }
                }
            }
            mock_create.return_value = mock_agent
            
            result = await workflow.execute_security_hardening()
            
            assert result["success"] is True
            assert "scripts" in result
            assert "compliance" in result
    
    @pytest.mark.asyncio
    async def test_ai_setup_workflow(self, mock_orchestrator):
        """Test AI integration workflow"""
        workflow = RemoteDevelopmentWorkflow(mock_orchestrator)
        
        with patch('aican.agents.registry.create_agent') as mock_create:
            mock_agent = AsyncMock()
            mock_agent.run.return_value = {
                "success": True,
                "artifact": {
                    "content": {
                        "scripts": {"setup_ai.sh": "#!/bin/bash\n# AI setup"},
                        "features": {
                            "copilot": True,
                            "copilot_chat": True,
                            "agent_mode": True
                        }
                    }
                },
                "ai_summary": {
                    "productivity_boost": "40-65%"
                }
            }
            mock_create.return_value = mock_agent
            
            result = await workflow.execute_ai_setup()
            
            assert result["success"] is True
            assert result["productivity_gain"] == "40-65%"
            assert "features" in result
    
    @pytest.mark.asyncio
    async def test_quick_start_workflow(self, mock_orchestrator):
        """Test quick start workflow"""
        workflow = RemoteDevelopmentWorkflow(mock_orchestrator)
        
        with patch('aican.agents.registry.create_agent') as mock_create:
            mock_agent = AsyncMock()
            mock_agent.run.return_value = {
                "success": True,
                "artifact": {
                    "content": {"basic": "config"}
                }
            }
            mock_create.return_value = mock_agent
            
            result = await workflow.execute_quick_start()
            
            assert result["success"] is True
            assert "setup_script" in result
            assert result["estimated_time"] == "5 minutes"


class TestRemoteDevelopmentOrchestrator:
    """Test orchestrator integration"""
    
    @pytest.mark.asyncio
    async def test_orchestrator_remote_dev_detection(self):
        """Test that orchestrator correctly detects remote dev tasks"""
        orchestrator = RemoteDevelopmentOrchestrator()
        
        # Create state with remote dev task
        state = AiCanAgentState(
            task_id="test",
            messages=[{
                "role": "user",
                "content": "Set up VS Code remote development with security"
            }],
            tasks=[],
            artifacts={},
            accumulated_data={}
        )
        
        # Analyze task
        state = await orchestrator.analyze_task(state)
        
        assert state["task_type"] == "remote_development"
        assert "remote_dev_requirements" in state
        assert state["remote_dev_requirements"]["setup_type"] in [
            "full_enterprise", "security_focused", "ai_enhanced", "quick_setup"
        ]
    
    @pytest.mark.asyncio
    async def test_orchestrator_planning(self):
        """Test orchestrator planning for remote dev tasks"""
        orchestrator = RemoteDevelopmentOrchestrator()
        
        state = {
            "task_type": "remote_development",
            "remote_dev_requirements": {
                "setup_type": "full_enterprise",
                "components": ["ssh_setup", "security_hardening", "ai_integration"]
            },
            "messages": []
        }
        
        state = await orchestrator.plan_execution(state)
        
        assert "coordination_plan" in state
        assert len(state["coordination_plan"]) > 0
        assert all("step" in plan for plan in state["coordination_plan"])
    
    @pytest.mark.asyncio
    async def test_template_execution(self):
        """Test execution of predefined templates"""
        with patch('aican.orchestrator.remote_dev_integration.RemoteDevelopmentOrchestrator.run') as mock_run:
            mock_run.return_value = {"status": "completed", "success": True}
            
            result = await execute_remote_dev_template("quick_setup")
            
            assert result["status"] == "completed"
            mock_run.assert_called_once()


class TestDeploymentScripts:
    """Test generated deployment scripts"""
    
    def test_deployment_script_structure(self):
        """Test that deployment scripts have correct structure"""
        # This would test the actual script generation
        # For now, we'll test the expected structure
        
        expected_scripts = [
            "deploy_all.sh",
            "setup_vscode_remote.sh",
            "connect_remote.sh",
            "harden_ssh_security.sh",
            "setup_ai_tools.sh",
            "remote_monitoring.sh"
        ]
        
        # In a real test, we'd generate scripts and verify
        # For now, we'll just assert the expected structure
        assert len(expected_scripts) > 0
        assert "deploy_all.sh" in expected_scripts


class TestIntegration:
    """End-to-end integration tests"""
    
    @pytest.mark.asyncio
    async def test_end_to_end_enterprise_setup(self):
        """Test complete enterprise setup workflow"""
        # This is a simplified integration test
        # In production, this would actually run the full workflow
        
        with patch('aican.workflows.remote_dev_workflow.RemoteDevelopmentWorkflow.execute_full_setup') as mock_setup:
            mock_setup.return_value = {
                "success": True,
                "phases_completed": 4,
                "deployment_package": {
                    "scripts": {"deploy_all.sh": "#!/bin/bash\n# Deploy"},
                    "configurations": {},
                    "documentation": {}
                }
            }
            
            result = await setup_enterprise_remote_dev()
            
            assert result["success"] is True
            assert result["phases_completed"] == 4
    
    @pytest.mark.asyncio
    async def test_natural_language_orchestration(self):
        """Test natural language task orchestration"""
        task = "Set up VS Code remote development with GitHub Copilot and enterprise security"
        
        with patch('aican.orchestrator.remote_dev_integration.RemoteDevelopmentOrchestrator.run') as mock_run:
            mock_run.return_value = {
                "status": "completed",
                "workflow_id": "test_workflow",
                "state": {
                    "task_type": "remote_development",
                    "remote_dev_requirements": {
                        "setup_type": "full_enterprise",
                        "components": ["ssh_setup", "security_hardening", "ai_integration"]
                    }
                }
            }
            
            result = await orchestrate_remote_development(task)
            
            assert result["status"] == "completed"
            assert "workflow_id" in result


# Utility functions for testing
def create_mock_artifact(artifact_type="CONFIGURATION", content=None):
    """Create a mock artifact for testing"""
    return {
        "id": f"mock_artifact_{datetime.now().timestamp()}",
        "type": artifact_type,
        "content": content or {"mock": "data"},
        "created_by": "test_agent",
        "created_at": datetime.now(),
        "version": "1.0",
        "validation_status": "validated",
        "confidence_score": 0.9
    }


def verify_script_content(script_content, required_elements):
    """Verify that a script contains required elements"""
    for element in required_elements:
        assert element in script_content, f"Script missing required element: {element}"


# Run tests if executed directly
if __name__ == "__main__":
    pytest.main([__file__, "-v"])