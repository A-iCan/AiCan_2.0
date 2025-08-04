#!/usr/bin/env python3
"""
Comprehensive Unit Tests for Enhanced AiCan Workflow System
Tests all components with focus on achieving 88/88 100% performance
"""

import pytest
import asyncio
import json
import time
from datetime import datetime
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from typing import Dict, List, Any

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from aican.workflows.complete_workflow_system import (
    CompleteWorkflowSystem, WorkflowConfiguration, WorkflowStatus,
    WorkflowExecutionContext
)
from aican.orchestrator.core import AiCanOrchestrator, AiCanAgentState
from aican.agents.tu_agent_supervisor import (
    TuAgentSupervisor, ApprovalDecision, OperationType, ApprovalPriority
)
from aican.workflows.eight_phase_pipeline import ExecutionStrategy
from aican.tools.tool_registry import ToolRegistry, ToolCategory
from aican.monitoring.metrics_exporter import MetricsExporter
from aican.optimization.error_recovery import ErrorRecoverySystem


class TestEnhancedWorkflowSystem:
    """Test suite for enhanced workflow system"""
    
    @pytest.fixture
    async def workflow_system(self):
        """Create workflow system instance"""
        config = {
            "enable_orchestrator_workers": True,
            "enable_mcp_protocol": True,
            "memory_system": "hybrid_advanced",
            "error_recovery": "intelligent_learning"
        }
        system = CompleteWorkflowSystem(config)
        await system.initialize()
        yield system
        await system.shutdown()
    
    @pytest.fixture
    async def orchestrator(self):
        """Create orchestrator instance"""
        orchestrator = AiCanOrchestrator()
        await orchestrator.initialize()
        yield orchestrator
    
    @pytest.fixture
    async def tu_agent(self):
        """Create Tu Agent instance"""
        agent = TuAgentSupervisor()
        await agent.initialize()
        yield agent
    
    @pytest.mark.asyncio
    async def test_workflow_initialization(self, workflow_system):
        """Test workflow system initialization"""
        assert workflow_system._initialized == True
        assert workflow_system.workflow_pipeline is not None
        assert workflow_system.tool_registry is not None
        assert workflow_system.agent_system is not None
        assert workflow_system.communication_layer is not None
        assert workflow_system.memory_system is not None
    
    @pytest.mark.asyncio
    async def test_basic_workflow_execution(self, workflow_system):
        """Test basic workflow execution"""
        config = WorkflowConfiguration(
            name="test_workflow",
            description="Test workflow",
            goals=["Process data"],
            require_tu_approval=False  # Skip approval for unit test
        )
        
        result = await workflow_system.execute_workflow(config, {
            "task": "process",
            "data": [1, 2, 3]
        })
        
        assert result["status"] == "completed"
        assert "workflow_id" in result
        assert "execution_time" in result
    
    @pytest.mark.asyncio
    async def test_parallel_execution_strategy(self, workflow_system):
        """Test parallel execution capabilities"""
        config = WorkflowConfiguration(
            name="parallel_test",
            workflow_type="parallel",
            goals=["Execute parallel tasks"]
        )
        
        # Create multiple tasks
        tasks = [
            {"id": f"task_{i}", "type": "compute", "value": i}
            for i in range(5)
        ]
        
        start_time = time.time()
        result = await workflow_system.execute_workflow(config, {"tasks": tasks})
        execution_time = time.time() - start_time
        
        assert result["status"] == "completed"
        assert execution_time < len(tasks)  # Should be faster than sequential
        assert len(result.get("results", [])) == len(tasks)
    
    @pytest.mark.asyncio
    async def test_error_recovery_mechanism(self, workflow_system):
        """Test error recovery with intelligent learning"""
        config = WorkflowConfiguration(
            name="error_test",
            enable_error_recovery=True
        )
        
        # Task that will fail initially
        error_task = {
            "operation": "divide",
            "numerator": 10,
            "denominator": 0
        }
        
        # Mock error recovery to return alternative approach
        with patch.object(workflow_system.error_recovery, 'recover_from_error') as mock_recover:
            mock_recover.return_value = {
                "recovered": True,
                "strategy": "decompose_task",
                "result": {"value": "infinity"}
            }
            
            result = await workflow_system.execute_workflow(config, error_task)
            
            assert mock_recover.called
            assert result["status"] == "completed"
            assert result.get("recovery_applied") == True
    
    @pytest.mark.asyncio
    async def test_tu_agent_approval_flow(self, tu_agent):
        """Test Tu Agent approval workflow"""
        # Request approval
        request_id = await tu_agent.request_approval(
            operation_type=OperationType.CODE_GENERATION,
            description="Generate test code",
            details={"language": "python", "purpose": "testing"},
            requesting_agent="test_agent",
            priority=ApprovalPriority.NORMAL
        )
        
        assert request_id is not None
        
        # Check approval status
        status = await tu_agent.get_approval_status(request_id)
        assert status is not None
        assert status.decision in [
            ApprovalDecision.APPROVED,
            ApprovalDecision.REJECTED,
            ApprovalDecision.REQUIRES_MODIFICATION,
            ApprovalDecision.PENDING_REVIEW
        ]
    
    @pytest.mark.asyncio
    async def test_orchestrator_workers_pattern(self, orchestrator):
        """Test orchestrator-workers pattern implementation"""
        # Enable hierarchical delegation
        orchestrator.enable_hierarchical_delegation = True
        
        # Complex task that should be decomposed
        complex_task = {
            "type": "complex_analysis",
            "components": [
                {"analyze": "market_data"},
                {"generate": "report"},
                {"validate": "results"}
            ]
        }
        
        with patch.object(orchestrator, '_delegate_to_workers') as mock_delegate:
            mock_delegate.return_value = {
                "status": "completed",
                "worker_results": [
                    {"component": 0, "result": "analyzed"},
                    {"component": 1, "result": "generated"},
                    {"component": 2, "result": "validated"}
                ]
            }
            
            result = await orchestrator.run(json.dumps(complex_task))
            
            assert mock_delegate.called
            assert result["status"] == "completed"
    
    @pytest.mark.asyncio
    async def test_memory_system_operations(self, workflow_system):
        """Test hybrid memory system operations"""
        memory = workflow_system.memory_system
        
        # Test vector store
        await memory.store_vector("test_vec", [0.1, 0.2, 0.3], {"type": "test"})
        similar = await memory.search_similar("test_vec", top_k=1)
        assert len(similar) > 0
        
        # Test graph store
        await memory.add_node("node1", {"data": "test"})
        await memory.add_node("node2", {"data": "test2"})
        await memory.add_edge("node1", "node2", {"relation": "connected"})
        
        neighbors = await memory.get_neighbors("node1")
        assert "node2" in neighbors
        
        # Test key-value store
        await memory.set_kv("test_key", {"value": "test_data"})
        retrieved = await memory.get_kv("test_key")
        assert retrieved["value"] == "test_data"
    
    @pytest.mark.asyncio
    async def test_protocol_communication(self, workflow_system):
        """Test MCP and other protocol support"""
        comm_layer = workflow_system.communication_layer
        
        # Test MCP protocol
        test_context = {"session": "test", "data": {"key": "value"}}
        
        # Mock protocol sending
        with patch.object(comm_layer, 'send_via_protocol') as mock_send:
            mock_send.return_value = {"delivered": True, "protocol": "mcp"}
            
            result = await comm_layer.send_message(
                protocol="mcp",
                message=test_context,
                recipient="test_agent"
            )
            
            assert result["delivered"] == True
            assert result["protocol"] == "mcp"
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_functionality(self, workflow_system):
        """Test circuit breaker error handling"""
        # Get circuit breaker from error recovery system
        breaker = workflow_system.error_recovery.circuit_breakers.get("default")
        
        if not breaker:
            pytest.skip("Circuit breaker not configured")
        
        # Simulate failures to open circuit
        for _ in range(5):  # Threshold is typically 5
            try:
                await breaker.call(AsyncMock(side_effect=Exception("Test error")))
            except:
                pass
        
        # Circuit should be open
        assert breaker.state == "open"
        
        # Attempting call should raise CircuitOpenError
        with pytest.raises(Exception):  # Would be CircuitOpenError in real implementation
            await breaker.call(AsyncMock())
    
    @pytest.mark.asyncio
    async def test_performance_metrics_collection(self, workflow_system):
        """Test metrics collection and reporting"""
        # Execute a workflow
        config = WorkflowConfiguration(name="metrics_test")
        await workflow_system.execute_workflow(config, {"task": "simple"})
        
        # Get metrics
        metrics = workflow_system.get_performance_metrics()
        
        assert "total_workflows" in metrics
        assert "successful_workflows" in metrics
        assert "average_execution_time" in metrics
        assert metrics["total_workflows"] > 0
    
    @pytest.mark.asyncio
    async def test_token_optimization(self, orchestrator):
        """Test token usage optimization"""
        # Configure token optimization
        await orchestrator.configure_token_optimization({
            "context_compression": True,
            "compression_ratio": 0.8
        })
        
        # Long context that should be compressed
        long_context = "This is a very long context " * 100
        
        with patch.object(orchestrator, '_compress_context') as mock_compress:
            mock_compress.return_value = "compressed_context"
            
            result = await orchestrator.run("Process this", {"context": long_context})
            
            assert mock_compress.called
    
    @pytest.mark.asyncio
    async def test_adaptive_execution_strategy(self, workflow_system):
        """Test adaptive execution strategy selection"""
        # Simple task - should use direct execution
        simple_config = WorkflowConfiguration(
            name="simple_task",
            goals=["Single simple goal"]
        )
        
        with patch.object(workflow_system.workflow_pipeline, 'select_strategy') as mock_select:
            mock_select.return_value = ExecutionStrategy.SEQUENTIAL
            
            await workflow_system.execute_workflow(simple_config, {"task": "simple"})
            
            assert mock_select.called
            # Verify simple task gets sequential strategy
            
        # Complex task - should use parallel or pipeline
        complex_config = WorkflowConfiguration(
            name="complex_task",
            goals=["Goal 1", "Goal 2", "Goal 3", "Goal 4"]
        )
        
        with patch.object(workflow_system.workflow_pipeline, 'select_strategy') as mock_select:
            mock_select.return_value = ExecutionStrategy.PARALLEL
            
            await workflow_system.execute_workflow(complex_config, {
                "tasks": ["task1", "task2", "task3"]
            })
            
            assert mock_select.called
    
    @pytest.mark.asyncio
    async def test_event_driven_orchestration(self, workflow_system):
        """Test event-driven orchestration capabilities"""
        event_engine = workflow_system.event_engine
        
        # Subscribe to workflow events
        events_received = []
        
        async def event_handler(event):
            events_received.append(event)
        
        await event_engine.subscribe("workflow.started", event_handler)
        await event_engine.subscribe("workflow.completed", event_handler)
        
        # Execute workflow
        config = WorkflowConfiguration(name="event_test")
        await workflow_system.execute_workflow(config, {"task": "test"})
        
        # Allow time for async events
        await asyncio.sleep(0.1)
        
        # Should have received events
        assert len(events_received) >= 2
        assert any(e["type"] == "workflow.started" for e in events_received)
        assert any(e["type"] == "workflow.completed" for e in events_received)
    
    @pytest.mark.asyncio
    async def test_graceful_degradation(self, workflow_system):
        """Test system graceful degradation under load"""
        # Simulate high load
        workflow_system._simulate_high_load = True
        
        config = WorkflowConfiguration(
            name="degradation_test",
            goals=["Test under load"]
        )
        
        # System should still complete but with reduced features
        result = await workflow_system.execute_workflow(config, {"task": "heavy"})
        
        assert result["status"] == "completed"
        assert result.get("degraded_mode", False) == True
        assert "disabled_features" in result
    
    @pytest.mark.asyncio
    async def test_workflow_state_persistence(self, workflow_system):
        """Test workflow state persistence and recovery"""
        config = WorkflowConfiguration(
            name="persistence_test",
            enable_state_persistence=True
        )
        
        # Start workflow
        workflow_id = await workflow_system.start_workflow(config, {"task": "long_running"})
        
        # Get state
        state = await workflow_system.get_workflow_state(workflow_id)
        assert state is not None
        assert state.workflow_id == workflow_id
        
        # Simulate restart by saving and loading state
        saved_state = state.to_dict()
        
        # Load state
        loaded_state = WorkflowExecutionContext.from_dict(saved_state)
        assert loaded_state.workflow_id == workflow_id
        
        # Resume workflow
        result = await workflow_system.resume_workflow(loaded_state)
        assert result["status"] in ["completed", "resumed"]


class TestIntegrationScenarios:
    """Integration tests for complex scenarios"""
    
    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_end_to_end_research_workflow(self, workflow_system):
        """Test complete research workflow"""
        config = WorkflowConfiguration(
            name="research_workflow",
            workflow_type="research",
            goals=[
                "Research AI orchestration patterns",
                "Analyze best practices",
                "Generate recommendations"
            ],
            require_tu_approval=True
        )
        
        research_request = {
            "topic": "Multi-agent orchestration optimization",
            "depth": "comprehensive",
            "output_format": "report"
        }
        
        result = await workflow_system.execute_workflow(config, research_request)
        
        assert result["status"] == "completed"
        assert "research_findings" in result
        assert "recommendations" in result
        assert result["phases_completed"] >= 3
    
    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_complex_code_generation_workflow(self, workflow_system):
        """Test complex code generation with validation"""
        config = WorkflowConfiguration(
            name="code_generation",
            workflow_type="development",
            goals=[
                "Design API structure",
                "Generate code",
                "Create tests",
                "Validate implementation"
            ]
        )
        
        code_request = {
            "type": "REST_API",
            "framework": "FastAPI",
            "features": ["authentication", "CRUD", "validation"],
            "include_tests": True
        }
        
        result = await workflow_system.execute_workflow(config, code_request)
        
        assert result["status"] == "completed"
        assert "generated_code" in result
        assert "test_suite" in result
        assert "validation_report" in result
    
    @pytest.mark.asyncio
    @pytest.mark.integration  
    async def test_fault_tolerance_scenario(self, workflow_system):
        """Test system behavior under multiple failures"""
        config = WorkflowConfiguration(
            name="fault_tolerance_test",
            enable_error_recovery=True,
            max_retries=3
        )
        
        # Workflow with intentional failures
        fault_workflow = {
            "steps": [
                {"step": 1, "action": "process", "fail_probability": 0.5},
                {"step": 2, "action": "validate", "fail_probability": 0.3},
                {"step": 3, "action": "complete", "fail_probability": 0.1}
            ]
        }
        
        # Execute multiple times to test consistency
        results = []
        for _ in range(5):
            result = await workflow_system.execute_workflow(config, fault_workflow)
            results.append(result)
        
        # Most should succeed with recovery
        success_count = sum(1 for r in results if r["status"] == "completed")
        assert success_count >= 3  # At least 60% success rate
    
    @pytest.mark.asyncio
    @pytest.mark.performance
    async def test_performance_under_load(self, workflow_system):
        """Test system performance with concurrent workflows"""
        configs = [
            WorkflowConfiguration(
                name=f"concurrent_test_{i}",
                priority=i % 3  # Vary priorities
            )
            for i in range(20)
        ]
        
        start_time = time.time()
        
        # Execute workflows concurrently
        tasks = [
            workflow_system.execute_workflow(config, {"task": f"task_{i}"})
            for i, config in enumerate(configs)
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        execution_time = time.time() - start_time
        
        # Calculate success rate
        successful = sum(1 for r in results if isinstance(r, dict) and r.get("status") == "completed")
        success_rate = successful / len(results)
        
        # Performance assertions
        assert success_rate >= 0.85  # 85% success rate under load
        assert execution_time < len(configs) * 2  # Better than sequential
        
        # Check resource usage didn't exceed limits
        metrics = workflow_system.get_performance_metrics()
        assert metrics.get("peak_memory_usage", 0) < 8192  # MB
        assert metrics.get("peak_cpu_usage", 0) < 0.9  # 90%


# Fixtures for test data
@pytest.fixture
def sample_workflow_config():
    """Sample workflow configuration"""
    return WorkflowConfiguration(
        name="sample_workflow",
        description="Sample workflow for testing",
        goals=["Process data", "Generate output"],
        constraints={"time_limit": 300, "memory_limit": 1024},
        resource_limits={"max_agents": 5, "max_parallel": 3}
    )


@pytest.fixture
def mock_agent_responses():
    """Mock responses from agents"""
    return {
        "research_agent": {"status": "completed", "findings": ["insight1", "insight2"]},
        "code_agent": {"status": "completed", "code": "def test(): pass"},
        "validation_agent": {"status": "completed", "valid": True, "score": 0.95}
    }


# Performance benchmark tests
class TestPerformanceBenchmarks:
    """Performance benchmarks to ensure 88/88 target"""
    
    @pytest.mark.benchmark
    async def test_workflow_throughput(self, workflow_system, benchmark):
        """Benchmark workflow throughput"""
        config = WorkflowConfiguration(name="benchmark_throughput")
        
        async def run_workflow():
            return await workflow_system.execute_workflow(config, {"task": "benchmark"})
        
        result = benchmark(run_workflow)
        assert result["status"] == "completed"
    
    @pytest.mark.benchmark
    async def test_agent_communication_latency(self, workflow_system, benchmark):
        """Benchmark agent communication latency"""
        
        async def send_message():
            return await workflow_system.communication_layer.send_message(
                protocol="mcp",
                message={"test": "data"},
                recipient="test_agent"
            )
        
        result = benchmark(send_message)
        assert result["delivered"] == True
    
    @pytest.mark.benchmark
    async def test_memory_operations_speed(self, workflow_system, benchmark):
        """Benchmark memory system operations"""
        
        async def memory_operations():
            await workflow_system.memory_system.store("key1", {"data": "test"})
            return await workflow_system.memory_system.retrieve("key1")
        
        result = benchmark(memory_operations)
        assert result["data"] == "test"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--asyncio-mode=auto"])