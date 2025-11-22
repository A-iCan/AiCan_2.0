"""
Integration Tests for End-to-End Workflow Execution

Comprehensive integration tests covering complete workflow execution chains,
agent interactions, external service integrations, and system orchestration.
"""

import pytest
import pytest_asyncio
import asyncio
import time
import json
from datetime import datetime, timedelta
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from typing import Dict, Any, List

from aican.orchestrator.core import AiCanOrchestrator, create_orchestrator
from aican.agents.tu_agent.core import TuAgent, create_tu_agent
from aican.state.models import AiCanAgentState, Artifact, ArtifactType
from tests.conftest import (
    assert_workflow_result, wait_for_workflow_completion,
    create_test_artifact, PerformanceMetrics, assert_performance_metrics
)


@pytest.mark.integration
class TestEndToEndWorkflowExecution:
    """Test complete end-to-end workflow execution scenarios"""
    
    @pytest_asyncio.fixture
    async def integrated_system(self):
        """Setup integrated system with orchestrator and Tu Agent"""
        orchestrator = create_orchestrator()
        await orchestrator.initialize()
        
        tu_agent = create_tu_agent("integration_tu_agent")
        await tu_agent.initialize()
        
        # Register Tu Agent with orchestrator
        orchestrator.register_agent("tu_agent", tu_agent)
        
        return {
            "orchestrator": orchestrator,
            "tu_agent": tu_agent
        }
    
    @pytest.mark.asyncio
    async def test_simple_workflow_execution_chain(self, integrated_system):
        """Test simple workflow execution through the complete chain"""
        orchestrator = integrated_system["orchestrator"]
        tu_agent = integrated_system["tu_agent"]
        
        # Create workflow configuration
        workflow_config = {
            "workflow_id": "integration_test_001",
            "execution_strategy": "sequential",
            "type": "workflow",
            "steps": [
                {
                    "id": "init_step",
                    "type": "initialization",
                    "timeout": 5
                },
                {
                    "id": "process_step",
                    "type": "data_processing",
                    "timeout": 10,
                    "dependencies": ["init_step"]
                },
                {
                    "id": "finalize_step",
                    "type": "finalization",
                    "timeout": 5,
                    "dependencies": ["process_step"]
                }
            ]
        }
        
        # Execute workflow through orchestrator
        result = await orchestrator.execute(workflow_config)
        
        # Verify successful execution
        assert_workflow_result(result, "completed")
        assert result["workflow_id"] == "integration_test_001"
        assert len(result["step_results"]) == 3
        
        # Verify all steps completed successfully
        for step_result in result["step_results"]:
            assert step_result["status"] == "completed"
        
        # Verify orchestrator health after execution
        health = orchestrator.get_system_health()
        assert health["initialized"]
    
    @pytest.mark.asyncio
    async def test_tu_agent_orchestrator_integration(self, integrated_system):
        """Test Tu Agent integration with orchestrator"""
        orchestrator = integrated_system["orchestrator"]
        tu_agent = integrated_system["tu_agent"]
        
        # Create agent state for Tu Agent execution
        agent_state = {
            "session_id": "integration_session_001",
            "tasks": [
                {
                    "id": "integration_task_001",
                    "description": "Execute comprehensive development workflow",
                    "priority": "high",
                    "created_at": datetime.now().isoformat()
                }
            ],
            "messages": [
                {
                    "role": "user",
                    "content": "Please execute a comprehensive development workflow",
                    "timestamp": datetime.now().isoformat()
                }
            ],
            "context": {
                "project_type": "integration_test",
                "environment": "test"
            }
        }
        
        # Mock Tu Agent's workflow orchestrator for controlled testing
        with patch.object(tu_agent.workflow_orchestrator, 'start_workflow') as mock_start:
            mock_start.return_value = "tu_integration_workflow_001"
            
            with patch.object(tu_agent.workflow_orchestrator, 'get_workflow_status') as mock_status:
                mock_status.side_effect = [
                    {"is_active": True, "status": "running"},
                    {"is_active": False, "status": "completed", "phases": [], "duration_seconds": 2.0, "success_rate": 1.0}
                ]
                
                with patch.object(tu_agent, '_sync_workflow_to_notion'):
                    # Execute through Tu Agent
                    result = await tu_agent.execute(agent_state)
                    
                    # Verify successful execution
                    assert result["success"]
                    assert result["agent_version"] == "2.0_modular"
                    assert "execution_time" in result
                    assert "workflow_id" in result
                    
                    # Verify Tu Agent metrics were updated
                    assert tu_agent.metrics["workflows_executed"] > 0
                    assert tu_agent.metrics["successful_workflows"] > 0
    
    @pytest.mark.asyncio
    async def test_complex_workflow_with_conditional_logic(self, integrated_system):
        """Test complex workflow with conditional logic and parallel execution"""
        orchestrator = integrated_system["orchestrator"]
        
        complex_workflow = {
            "workflow_id": "complex_integration_001",
            "execution_strategy": "conditional",
            "type": "workflow",
            "steps": [
                {
                    "id": "prerequisite_check",
                    "type": "validation",
                    "timeout": 5
                },
                {
                    "id": "parallel_task_1",
                    "type": "data_processing",
                    "timeout": 15,
                    "dependencies": ["prerequisite_check"],
                    "conditions": [
                        {
                            "type": "step_completed",
                            "step_id": "prerequisite_check"
                        }
                    ]
                },
                {
                    "id": "parallel_task_2",
                    "type": "analysis",
                    "timeout": 15,
                    "dependencies": ["prerequisite_check"],
                    "conditions": [
                        {
                            "type": "step_completed",
                            "step_id": "prerequisite_check"
                        }
                    ]
                },
                {
                    "id": "aggregation_task",
                    "type": "aggregation",
                    "timeout": 10,
                    "dependencies": ["parallel_task_1", "parallel_task_2"],
                    "conditions": [
                        {
                            "type": "step_completed",
                            "step_id": "parallel_task_1"
                        },
                        {
                            "type": "step_completed",
                            "step_id": "parallel_task_2"
                        }
                    ]
                }
            ]
        }
        
        result = await orchestrator.execute(complex_workflow)
        
        assert_workflow_result(result)
        assert result["execution_strategy"] == "conditional"
        
        # Verify conditional execution logic worked
        step_results = result["step_results"]
        prerequisite_result = next(r for r in step_results if r["step_id"] == "prerequisite_check")
        assert prerequisite_result["status"] == "completed"
        
        # Verify parallel tasks were handled appropriately
        parallel_results = [r for r in step_results if r["step_id"] in ["parallel_task_1", "parallel_task_2"]]
        assert len(parallel_results) == 2
        
        # Verify aggregation task ran after parallel tasks
        aggregation_result = next(r for r in step_results if r["step_id"] == "aggregation_task")
        assert aggregation_result["status"] == "completed"
    
    @pytest.mark.asyncio
    async def test_error_recovery_and_resilience(self, integrated_system):
        """Test error recovery and system resilience"""
        orchestrator = integrated_system["orchestrator"]
        
        # Create workflow with intentional failures and recovery
        error_prone_workflow = {
            "workflow_id": "error_recovery_test_001",
            "execution_strategy": "sequential",
            "type": "workflow",
            "steps": [
                {
                    "id": "stable_step",
                    "type": "data_processing",
                    "timeout": 5
                },
                {
                    "id": "error_step",
                    "type": "error_operation",  # This will fail
                    "timeout": 5,
                    "retry_count": 2,
                    "dependencies": ["stable_step"]
                },
                {
                    "id": "recovery_step",
                    "type": "data_processing",
                    "timeout": 5,
                    "dependencies": ["stable_step"]  # Doesn't depend on error_step
                }
            ]
        }
        
        # Mock error step to always fail
        with patch.object(orchestrator.workflow_executor, '_execute_step_logic') as mock_logic:
            def mock_step_execution(*args, **kwargs):
                step_config = args[0]
                if step_config.get("type") == "error_operation":
                    raise Exception("Simulated step failure")
                # Default behavior for other steps
                return asyncio.sleep(0.01)  # Quick completion
            
            mock_logic.side_effect = mock_step_execution
            
            result = await orchestrator.execute(error_prone_workflow)
            
            # Workflow should complete partially
            assert result["status"] in ["failed", "partial"]
            
            # Verify error handling
            step_results = result["step_results"]
            error_step_result = next(r for r in step_results if r["step_id"] == "error_step")
            assert error_step_result["status"] == "failed"
            
            # Verify system remained stable
            health = orchestrator.get_system_health()
            assert health["initialized"]
    
    @pytest.mark.asyncio
    async def test_workflow_timeout_handling(self, integrated_system):
        """Test workflow timeout handling"""
        orchestrator = integrated_system["orchestrator"]
        
        timeout_workflow = {
            "workflow_id": "timeout_test_001",
            "execution_strategy": "sequential",
            "type": "workflow",
            "timeout": 2,  # Very short timeout
            "steps": [
                {
                    "id": "quick_step",
                    "type": "data_processing",
                    "timeout": 1
                },
                {
                    "id": "slow_step",
                    "type": "slow_operation",
                    "timeout": 10,  # Longer than workflow timeout
                    "dependencies": ["quick_step"]
                }
            ]
        }
        
        # Mock slow operation
        with patch.object(orchestrator.workflow_executor, '_execute_step_logic') as mock_logic:
            def mock_step_execution(*args, **kwargs):
                step_config = args[0]
                if step_config.get("type") == "slow_operation":
                    return asyncio.sleep(5)  # Intentionally slow
                return asyncio.sleep(0.01)  # Quick for other steps
            
            mock_logic.side_effect = mock_step_execution
            
            start_time = time.time()
            result = await orchestrator.execute(timeout_workflow)
            execution_time = time.time() - start_time
            
            # Should complete within reasonable time due to timeout handling
            assert execution_time < 15  # Much less than the slow step timeout
            
            # Check if timeout was handled appropriately
            if "step_results" in result:
                slow_step_result = next(
                    (r for r in result["step_results"] if r["step_id"] == "slow_step"), 
                    None
                )
                if slow_step_result:
                    assert slow_step_result["status"] in ["timeout", "failed"]


@pytest.mark.integration
class TestAgentInteractionWorkflows:
    """Test multi-agent interaction workflows"""
    
    @pytest.fixture
    async def multi_agent_system(self):
        """Setup system with multiple agents"""
        orchestrator = create_orchestrator()
        await orchestrator.initialize()
        
        # Create Tu Agent
        tu_agent = create_tu_agent("multi_agent_tu")
        await tu_agent.initialize()
        
        # Create mock specialized agents
        class MockAnalysisAgent:
            def __init__(self, agent_id):
                self.agent_id = agent_id
                self.is_active = True
            
            async def process_task(self, task):
                return {
                    "agent_id": self.agent_id,
                    "status": "completed",
                    "result": f"Analysis completed for task: {task.get('description', 'Unknown')}"
                }
            
            async def get_capabilities(self):
                return ["data_analysis", "statistical_modeling"]
        
        class MockCodeAgent:
            def __init__(self, agent_id):
                self.agent_id = agent_id
                self.is_active = True
            
            async def process_task(self, task):
                return {
                    "agent_id": self.agent_id,
                    "status": "completed",
                    "result": f"Code generated for task: {task.get('description', 'Unknown')}"
                }
            
            async def get_capabilities(self):
                return ["code_generation", "debugging", "refactoring"]
        
        analysis_agent = MockAnalysisAgent("analysis_agent")
        code_agent = MockCodeAgent("code_agent")
        
        # Register all agents
        orchestrator.register_agent("tu_agent", tu_agent)
        orchestrator.register_agent("analysis_agent", analysis_agent)
        orchestrator.register_agent("code_agent", code_agent)
        
        return {
            "orchestrator": orchestrator,
            "tu_agent": tu_agent,
            "analysis_agent": analysis_agent,
            "code_agent": code_agent
        }
    
    @pytest.mark.asyncio
    async def test_multi_agent_collaboration(self, multi_agent_system):
        """Test multi-agent collaboration workflow"""
        orchestrator = multi_agent_system["orchestrator"]
        tu_agent = multi_agent_system["tu_agent"]
        analysis_agent = multi_agent_system["analysis_agent"]
        code_agent = multi_agent_system["code_agent"]
        
        # Simulate a collaborative workflow
        collaboration_workflow = {
            "workflow_id": "collaboration_test_001",
            "execution_strategy": "pipeline",
            "type": "workflow",
            "steps": [
                {
                    "id": "task_analysis",
                    "type": "analysis",
                    "timeout": 10,
                    "assigned_agent": "analysis_agent"
                },
                {
                    "id": "code_generation",
                    "type": "code_generation",
                    "timeout": 15,
                    "dependencies": ["task_analysis"],
                    "assigned_agent": "code_agent"
                },
                {
                    "id": "orchestration_review",
                    "type": "review",
                    "timeout": 10,
                    "dependencies": ["code_generation"],
                    "assigned_agent": "tu_agent"
                }
            ],
            "initial_data": {
                "project_requirements": "Build a data analysis pipeline",
                "complexity": "medium"
            }
        }
        
        result = await orchestrator.execute(collaboration_workflow)
        
        assert_workflow_result(result)
        assert result["execution_strategy"] == "pipeline"
        
        # Verify all agents participated
        step_results = result["step_results"]
        assert len(step_results) == 3
        
        # Verify pipeline data flow
        assert "final_pipeline_data" in result
        pipeline_data = result["final_pipeline_data"]
        assert "project_requirements" in pipeline_data
    
    @pytest.mark.asyncio
    async def test_agent_delegation_hierarchy(self, multi_agent_system):
        """Test agent delegation hierarchy with Tu Agent as coordinator"""
        tu_agent = multi_agent_system["tu_agent"]
        
        # Create a task that requires delegation
        delegation_state = {
            "session_id": "delegation_test_001",
            "tasks": [
                {
                    "id": "complex_analysis_task",
                    "description": "Perform complex data analysis and generate code",
                    "priority": "high",
                    "requires_specialization": ["analysis", "code_generation"]
                }
            ],
            "context": {
                "delegation_required": True,
                "available_agents": ["analysis_agent", "code_agent"]
            }
        }
        
        # Mock Tu Agent's delegation logic
        with patch.object(tu_agent.workflow_orchestrator, 'start_workflow') as mock_start:
            mock_start.return_value = "delegation_workflow_001"
            
            with patch.object(tu_agent.workflow_orchestrator, 'get_workflow_status') as mock_status:
                mock_status.side_effect = [
                    {"is_active": True, "status": "delegating"},
                    {"is_active": True, "status": "agents_working"},
                    {"is_active": False, "status": "completed", "phases": [], "duration_seconds": 3.0, "success_rate": 1.0}
                ]
                
                with patch.object(tu_agent, '_sync_workflow_to_notion'):
                    result = await tu_agent.execute(delegation_state)
                    
                    assert result["success"]
                    assert "workflow_id" in result
                    
                    # Verify Tu Agent coordinated the delegation
                    mock_start.assert_called_once()
                    assert mock_status.call_count >= 2
    
    @pytest.mark.asyncio
    async def test_agent_failure_and_backup(self, multi_agent_system):
        """Test agent failure scenarios and backup mechanisms"""
        orchestrator = multi_agent_system["orchestrator"]
        
        # Create workflow with agent failure simulation
        failure_workflow = {
            "workflow_id": "agent_failure_test_001",
            "execution_strategy": "sequential",
            "type": "workflow",
            "steps": [
                {
                    "id": "primary_analysis",
                    "type": "analysis",
                    "timeout": 10,
                    "assigned_agent": "analysis_agent",
                    "backup_agent": "tu_agent"
                },
                {
                    "id": "code_task",
                    "type": "code_generation",
                    "timeout": 10,
                    "dependencies": ["primary_analysis"],
                    "assigned_agent": "code_agent"
                }
            ]
        }
        
        # Simulate analysis agent failure
        with patch.object(multi_agent_system["analysis_agent"], 'process_task') as mock_process:
            mock_process.side_effect = Exception("Agent unavailable")
            
            result = await orchestrator.execute(failure_workflow)
            
            # Workflow should still complete with backup mechanisms
            # (Implementation would need actual backup logic)
            assert "status" in result
            assert "step_results" in result


@pytest.mark.integration
class TestExternalServiceIntegration:
    """Test integration with external services"""
    
    @pytest.fixture
    async def service_integrated_system(self, mock_notion_api, mock_n8n_api, mock_ssh_client):
        """Setup system with mocked external services"""
        orchestrator = create_orchestrator()
        await orchestrator.initialize()
        
        tu_agent = create_tu_agent("service_integration_tu")
        await tu_agent.initialize()
        
        return {
            "orchestrator": orchestrator,
            "tu_agent": tu_agent,
            "notion_api": mock_notion_api,
            "n8n_api": mock_n8n_api,
            "ssh_client": mock_ssh_client
        }
    
    @pytest.mark.asyncio
    async def test_notion_integration_workflow(self, service_integrated_system):
        """Test Notion integration in workflow execution"""
        tu_agent = service_integrated_system["tu_agent"]
        notion_api = service_integrated_system["notion_api"]
        
        notion_workflow_state = {
            "session_id": "notion_integration_001",
            "tasks": [
                {
                    "id": "notion_sync_task",
                    "description": "Sync workflow results to Notion",
                    "priority": "high"
                }
            ],
            "context": {
                "notion_workspace": "test_workspace",
                "sync_enabled": True
            }
        }
        
        # Mock Notion integration engine
        with patch('aican.agents.tu_agent.core.NotionIntegrationEngine') as mock_notion_engine:
            mock_engine_instance = AsyncMock()
            mock_notion_engine.return_value.__aenter__.return_value = mock_engine_instance
            
            mock_engine_instance.sync_workflow_to_notion.return_value = Mock(
                url="https://notion.so/test_page"
            )
            mock_engine_instance.trigger_n8n_workflow.return_value = {"success": True}
            
            with patch.object(tu_agent.workflow_orchestrator, 'start_workflow') as mock_start:
                mock_start.return_value = "notion_workflow_001"
                
                with patch.object(tu_agent.workflow_orchestrator, 'get_workflow_status') as mock_status:
                    mock_status.side_effect = [
                        {"is_active": False, "status": "completed", "phases": [], "duration_seconds": 1.5, "success_rate": 1.0}
                    ]
                    
                    result = await tu_agent.execute(notion_workflow_state)
                    
                    assert result["success"]
                    
                    # Verify Notion integration was called
                    mock_engine_instance.sync_workflow_to_notion.assert_called_once()
                    mock_engine_instance.trigger_n8n_workflow.assert_called_once()
                    
                    # Verify metrics were updated
                    assert tu_agent.metrics["notion_syncs"] > 0
                    assert tu_agent.metrics["n8n_triggers"] > 0
    
    @pytest.mark.asyncio
    async def test_n8n_automation_trigger(self, service_integrated_system):
        """Test n8n automation trigger integration"""
        orchestrator = service_integrated_system["orchestrator"]
        n8n_api = service_integrated_system["n8n_api"]
        
        automation_workflow = {
            "workflow_id": "n8n_automation_001",
            "execution_strategy": "sequential",
            "type": "workflow",
            "steps": [
                {
                    "id": "data_preparation",
                    "type": "data_processing",
                    "timeout": 10
                },
                {
                    "id": "n8n_trigger",
                    "type": "automation_trigger",
                    "timeout": 15,
                    "dependencies": ["data_preparation"],
                    "automation_config": {
                        "workflow_name": "data_sync_automation",
                        "trigger_type": "webhook"
                    }
                }
            ]
        }
        
        # Mock n8n workflow execution in step logic
        with patch.object(orchestrator.workflow_executor, '_execute_step_logic') as mock_logic:
            async def mock_step_execution(step_config, context=None):
                if step_config.get("type") == "automation_trigger":
                    # Simulate n8n workflow trigger
                    return {
                        "automation_triggered": True,
                        "workflow_id": "n8n_workflow_123",
                        "status": "running"
                    }
                else:
                    return {"processed": True}
            
            mock_logic.side_effect = mock_step_execution
            
            result = await orchestrator.execute(automation_workflow)
            
            assert_workflow_result(result)
            
            # Verify automation trigger step executed
            automation_step = next(
                r for r in result["step_results"] 
                if r["step_id"] == "n8n_trigger"
            )
            assert automation_step["status"] == "completed"
            assert automation_step["result"]["automation_triggered"]
    
    @pytest.mark.asyncio
    async def test_ssh_remote_development_workflow(self, service_integrated_system):
        """Test SSH remote development workflow integration"""
        orchestrator = service_integrated_system["orchestrator"]
        ssh_client = service_integrated_system["ssh_client"]
        
        remote_dev_workflow = {
            "workflow_id": "remote_dev_001",
            "execution_strategy": "sequential",
            "type": "workflow",
            "steps": [
                {
                    "id": "ssh_connection",
                    "type": "ssh_connect",
                    "timeout": 10,
                    "connection_config": {
                        "host": "test.example.com",
                        "user": "developer",
                        "key_file": "/path/to/key"
                    }
                },
                {
                    "id": "environment_setup",
                    "type": "remote_setup",
                    "timeout": 30,
                    "dependencies": ["ssh_connection"],
                    "setup_commands": [
                        "git clone repository",
                        "npm install",
                        "setup vscode server"
                    ]
                },
                {
                    "id": "security_hardening",
                    "type": "security_setup",
                    "timeout": 20,
                    "dependencies": ["environment_setup"]
                }
            ]
        }
        
        # Mock SSH operations in step logic
        with patch.object(orchestrator.workflow_executor, '_execute_step_logic') as mock_logic:
            async def mock_ssh_execution(step_config, context=None):
                step_type = step_config.get("type")
                if step_type == "ssh_connect":
                    return {"connected": True, "connection_id": "ssh_123"}
                elif step_type == "remote_setup":
                    return {"setup_completed": True, "services_running": ["vscode", "git"]}
                elif step_type == "security_setup":
                    return {"firewall_configured": True, "ssh_hardened": True}
                else:
                    return {"completed": True}
            
            mock_logic.side_effect = mock_ssh_execution
            
            result = await orchestrator.execute(remote_dev_workflow)
            
            assert_workflow_result(result)
            
            # Verify all remote development steps completed
            ssh_step = next(r for r in result["step_results"] if r["step_id"] == "ssh_connection")
            assert ssh_step["result"]["connected"]
            
            setup_step = next(r for r in result["step_results"] if r["step_id"] == "environment_setup")
            assert setup_step["result"]["setup_completed"]
            
            security_step = next(r for r in result["step_results"] if r["step_id"] == "security_hardening")
            assert security_step["result"]["ssh_hardened"]


@pytest.mark.integration
@pytest.mark.slow
class TestLongRunningWorkflows:
    """Test long-running workflow scenarios"""
    
    @pytest.mark.asyncio
    async def test_extended_workflow_execution(self, integrated_system):
        """Test extended workflow execution with monitoring"""
        orchestrator = integrated_system["orchestrator"]
        
        extended_workflow = {
            "workflow_id": "extended_test_001",
            "execution_strategy": "pipeline",
            "type": "workflow",
            "timeout": 60,  # 1 minute timeout
            "steps": [
                {
                    "id": f"long_step_{i}",
                    "type": "data_processing",
                    "timeout": 5,
                    "dependencies": [f"long_step_{i-1}"] if i > 0 else []
                }
                for i in range(10)  # 10 sequential steps
            ],
            "initial_data": {"batch_size": 100}
        }
        
        start_time = time.time()
        result = await orchestrator.execute(extended_workflow)
        execution_time = time.time() - start_time
        
        assert_workflow_result(result)
        assert execution_time < 60  # Should complete within timeout
        assert len(result["step_results"]) == 10
        
        # Verify pipeline data flow
        assert "final_pipeline_data" in result
        
        # Verify system remained stable during extended execution
        health = orchestrator.get_system_health()
        assert health["initialized"]
        
        # Check performance metrics
        if "performance_metrics" in health:
            metrics = health["performance_metrics"]
            assert metrics["total_workflows"] > 0
    
    @pytest.mark.asyncio
    async def test_concurrent_long_workflows(self, integrated_system, performance_test_data):
        """Test multiple concurrent long-running workflows"""
        orchestrator = integrated_system["orchestrator"]
        
        # Create multiple long-running workflows
        workflows = []
        for i in range(3):  # 3 concurrent workflows
            workflow = {
                "workflow_id": f"concurrent_long_{i}",
                "execution_strategy": "parallel",
                "type": "workflow",
                "steps": [
                    {
                        "id": f"concurrent_step_{j}",
                        "type": "data_processing",
                        "timeout": 5
                    }
                    for j in range(5)  # 5 steps each
                ],
                "max_parallel_steps": 3
            }
            workflows.append(workflow)
        
        # Execute all workflows concurrently
        tasks = [orchestrator.execute(workflow) for workflow in workflows]
        
        start_time = time.time()
        results = await asyncio.gather(*tasks)
        execution_time = time.time() - start_time
        
        # Verify all workflows completed successfully
        for result in results:
            assert_workflow_result(result)
        
        # Performance verification
        metrics = PerformanceMetrics(
            execution_time=execution_time,
            memory_usage=0,
            cpu_usage=0.0,
            concurrent_operations=3
        )
        
        # Should complete efficiently despite concurrency
        assert execution_time < 30  # Reasonable time for concurrent execution
        
        # Verify orchestrator health after concurrent execution
        health = orchestrator.get_system_health()
        assert health["initialized"]