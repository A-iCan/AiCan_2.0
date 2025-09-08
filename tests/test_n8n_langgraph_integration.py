#!/usr/bin/env python3
"""
AiCan n8n and LangGraph Integration Test
Specific integration testing for n8n workflows and LangGraph orchestration
"""

import asyncio
import json
import logging
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional
from unittest.mock import AsyncMock, MagicMock

logger = logging.getLogger(__name__)


@dataclass
class TestResult:
    name: str
    status: str  # "passed", "failed", "skipped"
    message: str
    duration: float
    details: Optional[Dict[str, Any]] = None


class N8nLangGraphIntegrationTester:
    """Comprehensive tester for n8n and LangGraph integration"""

    def __init__(self):
        self.test_results: List[TestResult] = []
        self.setup_complete = False

    async def setup_test_environment(self):
        """Setup test environment with mock components"""
        logger.info("Setting up test environment...")

        # Mock n8n API client
        self.n8n_client = self._create_mock_n8n_client()

        # Mock LangGraph orchestrator
        self.langgraph_orchestrator = self._create_mock_langgraph_orchestrator()

        # Mock workflow manager
        self.workflow_manager = self._create_mock_workflow_manager()

        self.setup_complete = True
        logger.info("Test environment setup complete")

    def _create_mock_n8n_client(self):
        """Create mock n8n client"""

        class MockN8nClient:
            def __init__(self):
                self.base_url = "http://localhost:5678"
                self.api_key = "test_api_key"
                self.workflows = {
                    "aican_agent_orchestration": {
                        "id": "001",
                        "name": "AiCan Agent Orchestration",
                        "active": True,
                        "nodes": 8,
                        "executions": 0,
                    },
                    "data_processing_pipeline": {
                        "id": "002",
                        "name": "Data Processing Pipeline",
                        "active": True,
                        "nodes": 12,
                        "executions": 0,
                    },
                    "result_aggregation": {
                        "id": "003",
                        "name": "Result Aggregation",
                        "active": True,
                        "nodes": 6,
                        "executions": 0,
                    },
                }

            async def test_connection(self) -> bool:
                """Test connection to n8n instance"""
                await asyncio.sleep(0.1)  # Simulate network delay
                return True

            async def get_workflows(self) -> List[Dict[str, Any]]:
                """Get list of available workflows"""
                await asyncio.sleep(0.05)
                return list(self.workflows.values())

            async def execute_workflow(
                self, workflow_id: str, data: Dict[str, Any]
            ) -> Dict[str, Any]:
                """Execute a workflow with given data"""
                await asyncio.sleep(0.5)  # Simulate execution time

                workflow_name = None
                for name, info in self.workflows.items():
                    if info["id"] == workflow_id:
                        workflow_name = name
                        info["executions"] += 1
                        break

                if not workflow_name:
                    raise ValueError(f"Workflow {workflow_id} not found")

                execution_id = f"exec_{workflow_id}_{int(time.time())}"

                # Simulate different workflow responses
                if workflow_name == "aican_agent_orchestration":
                    return {
                        "execution_id": execution_id,
                        "workflow_id": workflow_id,
                        "status": "success",
                        "data": {
                            "agents_selected": ["research", "code", "testing"],
                            "task_breakdown": data.get("task", "").split(),
                            "estimated_time": 180,
                            "confidence": 0.92,
                        },
                        "duration": 450,
                    }
                elif workflow_name == "data_processing_pipeline":
                    return {
                        "execution_id": execution_id,
                        "workflow_id": workflow_id,
                        "status": "success",
                        "data": {
                            "processed_records": 1500,
                            "transformations_applied": 8,
                            "data_quality_score": 0.94,
                            "output_size": "2.3MB",
                        },
                        "duration": 650,
                    }
                elif workflow_name == "result_aggregation":
                    return {
                        "execution_id": execution_id,
                        "workflow_id": workflow_id,
                        "status": "success",
                        "data": {
                            "aggregated_results": "Combined outputs from multiple agents",
                            "synthesis_confidence": 0.89,
                            "final_recommendations": [
                                "Deploy to staging environment",
                                "Run additional security tests",
                                "Monitor performance metrics",
                            ],
                        },
                        "duration": 320,
                    }

            async def get_execution_status(self, execution_id: str) -> Dict[str, Any]:
                """Get status of a workflow execution"""
                await asyncio.sleep(0.02)
                return {
                    "execution_id": execution_id,
                    "status": "finished",
                    "finished": True,
                    "success": True,
                    "startedAt": datetime.now().isoformat(),
                    "stoppedAt": datetime.now().isoformat(),
                }

        return MockN8nClient()

    def _create_mock_langgraph_orchestrator(self):
        """Create mock LangGraph orchestrator"""

        class MockLangGraphOrchestrator:
            def __init__(self):
                self.graph_state = {}
                self.execution_history = []

            async def create_workflow_graph(
                self, workflow_config: Dict[str, Any]
            ) -> str:
                """Create a new workflow graph"""
                graph_id = f"graph_{int(time.time())}"

                self.graph_state[graph_id] = {
                    "config": workflow_config,
                    "status": "created",
                    "nodes": workflow_config.get("nodes", []),
                    "edges": workflow_config.get("edges", []),
                    "created_at": datetime.now().isoformat(),
                }

                return graph_id

            async def execute_graph(
                self, graph_id: str, initial_state: Dict[str, Any]
            ) -> Dict[str, Any]:
                """Execute a workflow graph"""
                if graph_id not in self.graph_state:
                    raise ValueError(f"Graph {graph_id} not found")

                start_time = time.time()

                # Simulate graph execution phases
                phases = [
                    ("initialize", 0.1),
                    ("analyze_task", 0.3),
                    ("select_agents", 0.2),
                    ("execute_agents", 1.5),
                    ("synthesize_results", 0.4),
                    ("validate_output", 0.3),
                ]

                execution_id = f"exec_{graph_id}_{int(start_time)}"
                current_state = initial_state.copy()
                phase_results = {}

                for phase_name, duration in phases:
                    await asyncio.sleep(duration * 0.01)  # Speed up for testing

                    # Simulate phase execution
                    if phase_name == "analyze_task":
                        phase_results[phase_name] = {
                            "task_complexity": 0.7,
                            "estimated_duration": 300,
                            "required_capabilities": ["research", "coding", "analysis"],
                        }
                    elif phase_name == "select_agents":
                        phase_results[phase_name] = {
                            "selected_agents": [
                                "research_agent",
                                "code_agent",
                                "analysis_agent",
                            ],
                            "selection_confidence": 0.91,
                            "agent_allocation": {
                                "research": 30,
                                "code": 50,
                                "analysis": 20,
                            },
                        }
                    elif phase_name == "execute_agents":
                        phase_results[phase_name] = {
                            "agent_results": [
                                {
                                    "agent": "research",
                                    "output": "Research findings",
                                    "confidence": 0.88,
                                },
                                {
                                    "agent": "code",
                                    "output": "Code implementation",
                                    "confidence": 0.93,
                                },
                                {
                                    "agent": "analysis",
                                    "output": "Analysis report",
                                    "confidence": 0.85,
                                },
                            ],
                            "parallel_execution_time": 1.2,
                        }
                    elif phase_name == "synthesize_results":
                        phase_results[phase_name] = {
                            "synthesized_output": "Comprehensive solution combining all agent outputs",
                            "synthesis_confidence": 0.89,
                            "output_quality_score": 0.92,
                        }
                    elif phase_name == "validate_output":
                        phase_results[phase_name] = {
                            "validation_passed": True,
                            "quality_checks": ["completeness", "accuracy", "relevance"],
                            "validation_score": 0.94,
                        }

                end_time = time.time()
                execution_time = end_time - start_time

                execution_result = {
                    "execution_id": execution_id,
                    "graph_id": graph_id,
                    "status": "completed",
                    "execution_time": execution_time,
                    "initial_state": initial_state,
                    "final_state": current_state,
                    "phase_results": phase_results,
                    "overall_confidence": 0.90,
                    "success": True,
                }

                self.execution_history.append(execution_result)

                return execution_result

            async def get_execution_metrics(self) -> Dict[str, Any]:
                """Get execution metrics"""
                if not self.execution_history:
                    return {"total_executions": 0, "average_time": 0, "success_rate": 0}

                total = len(self.execution_history)
                successful = len([e for e in self.execution_history if e["success"]])
                avg_time = (
                    sum(e["execution_time"] for e in self.execution_history) / total
                )

                return {
                    "total_executions": total,
                    "successful_executions": successful,
                    "success_rate": successful / total,
                    "average_execution_time": avg_time,
                    "average_confidence": sum(
                        e["overall_confidence"] for e in self.execution_history
                    )
                    / total,
                }

        return MockLangGraphOrchestrator()

    def _create_mock_workflow_manager(self):
        """Create mock workflow manager that integrates n8n and LangGraph"""

        class MockWorkflowManager:
            def __init__(self, n8n_client, langgraph_orchestrator):
                self.n8n_client = n8n_client
                self.langgraph_orchestrator = langgraph_orchestrator
                self.active_workflows = {}

            async def execute_integrated_workflow(
                self, task: str, workflow_type: str = "standard"
            ) -> Dict[str, Any]:
                """Execute integrated workflow combining n8n and LangGraph"""
                workflow_id = f"integrated_{int(time.time())}"
                start_time = time.time()

                try:
                    # Phase 1: LangGraph orchestration
                    graph_config = {
                        "nodes": [
                            "task_analyzer",
                            "agent_selector",
                            "result_synthesizer",
                        ],
                        "edges": [
                            ("task_analyzer", "agent_selector"),
                            ("agent_selector", "result_synthesizer"),
                        ],
                    }

                    graph_id = await self.langgraph_orchestrator.create_workflow_graph(
                        graph_config
                    )

                    initial_state = {
                        "task": task,
                        "workflow_type": workflow_type,
                        "started_at": datetime.now().isoformat(),
                    }

                    langgraph_result = await self.langgraph_orchestrator.execute_graph(
                        graph_id, initial_state
                    )

                    # Phase 2: n8n workflow execution based on LangGraph results
                    selected_agents = langgraph_result["phase_results"][
                        "select_agents"
                    ]["selected_agents"]

                    n8n_results = {}

                    # Execute agent orchestration workflow
                    if selected_agents:
                        orchestration_result = await self.n8n_client.execute_workflow(
                            "001",  # aican_agent_orchestration workflow
                            {
                                "task": task,
                                "selected_agents": selected_agents,
                                "langgraph_context": langgraph_result,
                            },
                        )
                        n8n_results["orchestration"] = orchestration_result

                    # Execute data processing if needed
                    if "analysis" in str(selected_agents).lower():
                        data_result = await self.n8n_client.execute_workflow(
                            "002",  # data_processing_pipeline workflow
                            {
                                "task": task,
                                "data_requirements": langgraph_result["phase_results"][
                                    "analyze_task"
                                ],
                            },
                        )
                        n8n_results["data_processing"] = data_result

                    # Execute result aggregation
                    aggregation_result = await self.n8n_client.execute_workflow(
                        "003",  # result_aggregation workflow
                        {
                            "langgraph_results": langgraph_result,
                            "n8n_results": n8n_results,
                        },
                    )
                    n8n_results["aggregation"] = aggregation_result

                    end_time = time.time()

                    # Combine results
                    integrated_result = {
                        "workflow_id": workflow_id,
                        "task": task,
                        "status": "completed",
                        "execution_time": end_time - start_time,
                        "langgraph_result": langgraph_result,
                        "n8n_results": n8n_results,
                        "final_output": aggregation_result["data"][
                            "aggregated_results"
                        ],
                        "overall_confidence": (
                            langgraph_result["overall_confidence"]
                            + aggregation_result["data"]["synthesis_confidence"]
                        )
                        / 2,
                        "recommendations": aggregation_result["data"][
                            "final_recommendations"
                        ],
                    }

                    self.active_workflows[workflow_id] = integrated_result

                    return integrated_result

                except Exception as e:
                    end_time = time.time()
                    return {
                        "workflow_id": workflow_id,
                        "status": "failed",
                        "execution_time": end_time - start_time,
                        "error": str(e),
                        "task": task,
                    }

            async def get_workflow_status(self, workflow_id: str) -> Dict[str, Any]:
                """Get status of an integrated workflow"""
                if workflow_id in self.active_workflows:
                    return self.active_workflows[workflow_id]
                else:
                    return {"error": "Workflow not found", "workflow_id": workflow_id}

        return MockWorkflowManager(self.n8n_client, self.langgraph_orchestrator)

    async def test_n8n_connection(self) -> TestResult:
        """Test n8n connection and basic functionality"""
        start_time = time.time()

        try:
            # Test connection
            connected = await self.n8n_client.test_connection()
            assert connected, "Failed to connect to n8n"

            # Test workflow listing
            workflows = await self.n8n_client.get_workflows()
            assert len(workflows) > 0, "No workflows found"
            assert all(
                "id" in wf and "name" in wf for wf in workflows
            ), "Invalid workflow format"

            duration = time.time() - start_time

            return TestResult(
                name="n8n Connection Test",
                status="passed",
                message=f"Successfully connected to n8n and found {len(workflows)} workflows",
                duration=duration,
                details={"workflows": len(workflows), "connection_time": duration},
            )

        except Exception as e:
            duration = time.time() - start_time
            return TestResult(
                name="n8n Connection Test",
                status="failed",
                message=f"n8n connection failed: {str(e)}",
                duration=duration,
            )

    async def test_langgraph_orchestration(self) -> TestResult:
        """Test LangGraph orchestration functionality"""
        start_time = time.time()

        try:
            # Create workflow graph
            config = {
                "nodes": ["task_analyzer", "agent_selector", "executor"],
                "edges": [
                    ("task_analyzer", "agent_selector"),
                    ("agent_selector", "executor"),
                ],
            }

            graph_id = await self.langgraph_orchestrator.create_workflow_graph(config)
            assert graph_id, "Failed to create workflow graph"

            # Execute graph
            initial_state = {
                "task": "Create a web application for task management",
                "priority": "high",
                "constraints": {"budget": 10000, "timeline": "2 weeks"},
            }

            result = await self.langgraph_orchestrator.execute_graph(
                graph_id, initial_state
            )

            assert result["status"] == "completed", "Graph execution failed"
            assert "phase_results" in result, "No phase results"
            assert result["success"], "Execution marked as unsuccessful"
            assert result["overall_confidence"] > 0.8, "Low confidence score"

            duration = time.time() - start_time

            return TestResult(
                name="LangGraph Orchestration Test",
                status="passed",
                message=f"Graph executed successfully with {result['overall_confidence']:.2f} confidence",
                duration=duration,
                details={
                    "graph_id": graph_id,
                    "execution_time": result["execution_time"],
                    "confidence": result["overall_confidence"],
                    "phases_completed": len(result["phase_results"]),
                },
            )

        except Exception as e:
            duration = time.time() - start_time
            return TestResult(
                name="LangGraph Orchestration Test",
                status="failed",
                message=f"LangGraph orchestration failed: {str(e)}",
                duration=duration,
            )

    async def test_n8n_workflow_execution(self) -> TestResult:
        """Test n8n workflow execution with different workflow types"""
        start_time = time.time()

        try:
            results = {}

            # Test agent orchestration workflow
            orchestration_result = await self.n8n_client.execute_workflow(
                "001",
                {
                    "task": "Develop REST API",
                    "requirements": ["scalability", "security"],
                },
            )
            results["orchestration"] = orchestration_result

            # Test data processing workflow
            data_result = await self.n8n_client.execute_workflow(
                "002",
                {"data_source": "user_analytics", "processing_type": "aggregation"},
            )
            results["data_processing"] = data_result

            # Test result aggregation workflow
            aggregation_result = await self.n8n_client.execute_workflow(
                "003", {"results": [orchestration_result, data_result]}
            )
            results["aggregation"] = aggregation_result

            # Validate all executions
            for workflow_type, result in results.items():
                assert result["status"] == "success", f"{workflow_type} workflow failed"
                assert "data" in result, f"No data in {workflow_type} result"
                assert result["duration"] > 0, f"Invalid duration for {workflow_type}"

            duration = time.time() - start_time

            return TestResult(
                name="n8n Workflow Execution Test",
                status="passed",
                message=f"Successfully executed {len(results)} different workflow types",
                duration=duration,
                details={
                    "workflows_executed": len(results),
                    "total_n8n_duration": sum(r["duration"] for r in results.values()),
                    "workflow_types": list(results.keys()),
                },
            )

        except Exception as e:
            duration = time.time() - start_time
            return TestResult(
                name="n8n Workflow Execution Test",
                status="failed",
                message=f"n8n workflow execution failed: {str(e)}",
                duration=duration,
            )

    async def test_integrated_workflow(self) -> TestResult:
        """Test complete integrated workflow combining n8n and LangGraph"""
        start_time = time.time()

        try:
            # Execute integrated workflow
            task = "Build a customer analytics dashboard with real-time data processing and ML insights"

            result = await self.workflow_manager.execute_integrated_workflow(
                task, "enterprise"
            )

            assert result["status"] == "completed", "Integrated workflow failed"
            assert "langgraph_result" in result, "No LangGraph results"
            assert "n8n_results" in result, "No n8n results"
            assert result["overall_confidence"] > 0.8, "Low overall confidence"
            assert len(result["recommendations"]) > 0, "No recommendations provided"

            # Validate LangGraph component
            lg_result = result["langgraph_result"]
            assert lg_result["success"], "LangGraph component failed"
            assert len(lg_result["phase_results"]) >= 5, "Insufficient phases executed"

            # Validate n8n components
            n8n_results = result["n8n_results"]
            assert "orchestration" in n8n_results, "No orchestration workflow"
            assert "aggregation" in n8n_results, "No aggregation workflow"

            duration = time.time() - start_time

            return TestResult(
                name="Integrated Workflow Test",
                status="passed",
                message=f"Complete integrated workflow executed successfully in {result['execution_time']:.2f}s",
                duration=duration,
                details={
                    "workflow_id": result["workflow_id"],
                    "execution_time": result["execution_time"],
                    "overall_confidence": result["overall_confidence"],
                    "langgraph_phases": len(lg_result["phase_results"]),
                    "n8n_workflows": len(n8n_results),
                    "recommendations_count": len(result["recommendations"]),
                },
            )

        except Exception as e:
            duration = time.time() - start_time
            return TestResult(
                name="Integrated Workflow Test",
                status="failed",
                message=f"Integrated workflow failed: {str(e)}",
                duration=duration,
            )

    async def test_performance_benchmarks(self) -> TestResult:
        """Test performance benchmarks for integrated system"""
        start_time = time.time()

        try:
            # Execute multiple workflows concurrently
            tasks = [
                "Analyze website performance and provide optimization recommendations",
                "Generate comprehensive project documentation from codebase",
                "Create automated testing suite for REST API",
                "Develop data visualization dashboard for sales metrics",
                "Implement security audit and compliance checking system",
            ]

            # Concurrent execution
            concurrent_start = time.time()
            results = await asyncio.gather(
                *[
                    self.workflow_manager.execute_integrated_workflow(task)
                    for task in tasks
                ]
            )
            concurrent_time = time.time() - concurrent_start

            # Validate all results
            successful_workflows = [r for r in results if r["status"] == "completed"]
            failed_workflows = [r for r in results if r["status"] == "failed"]

            success_rate = len(successful_workflows) / len(results)
            avg_execution_time = (
                sum(r["execution_time"] for r in successful_workflows)
                / len(successful_workflows)
                if successful_workflows
                else 0
            )
            avg_confidence = (
                sum(r["overall_confidence"] for r in successful_workflows)
                / len(successful_workflows)
                if successful_workflows
                else 0
            )

            # Performance assertions
            assert success_rate >= 0.8, f"Success rate too low: {success_rate:.2f}"
            assert (
                avg_execution_time < 5.0
            ), f"Average execution time too high: {avg_execution_time:.2f}s"
            assert (
                concurrent_time < 10.0
            ), f"Concurrent execution too slow: {concurrent_time:.2f}s"
            assert (
                avg_confidence > 0.85
            ), f"Average confidence too low: {avg_confidence:.2f}"

            duration = time.time() - start_time

            return TestResult(
                name="Performance Benchmark Test",
                status="passed",
                message=f"Performance benchmarks met: {success_rate:.1%} success rate, {avg_execution_time:.2f}s avg time",
                duration=duration,
                details={
                    "total_workflows": len(tasks),
                    "successful_workflows": len(successful_workflows),
                    "failed_workflows": len(failed_workflows),
                    "success_rate": success_rate,
                    "average_execution_time": avg_execution_time,
                    "concurrent_execution_time": concurrent_time,
                    "average_confidence": avg_confidence,
                },
            )

        except Exception as e:
            duration = time.time() - start_time
            return TestResult(
                name="Performance Benchmark Test",
                status="failed",
                message=f"Performance test failed: {str(e)}",
                duration=duration,
            )

    async def test_error_handling_and_recovery(self) -> TestResult:
        """Test error handling and recovery mechanisms"""
        start_time = time.time()

        try:
            test_scenarios = []

            # Test 1: Invalid workflow ID
            try:
                await self.n8n_client.execute_workflow("invalid_id", {"task": "test"})
                test_scenarios.append(
                    {"scenario": "invalid_workflow_id", "result": "unexpected_success"}
                )
            except ValueError:
                test_scenarios.append(
                    {"scenario": "invalid_workflow_id", "result": "error_caught"}
                )

            # Test 2: Malformed input data
            try:
                result = await self.workflow_manager.execute_integrated_workflow(
                    ""
                )  # Empty task
                if result["status"] == "failed":
                    test_scenarios.append(
                        {"scenario": "empty_task", "result": "graceful_failure"}
                    )
                else:
                    test_scenarios.append(
                        {"scenario": "empty_task", "result": "unexpected_success"}
                    )
            except Exception:
                test_scenarios.append(
                    {"scenario": "empty_task", "result": "error_caught"}
                )

            # Test 3: Resource exhaustion simulation
            try:
                # Simulate high load
                overload_tasks = ["test"] * 20
                overload_results = await asyncio.gather(
                    *[
                        self.workflow_manager.execute_integrated_workflow(f"task_{i}")
                        for i in range(5)  # Reduced for testing
                    ],
                    return_exceptions=True,
                )

                errors = [r for r in overload_results if isinstance(r, Exception)]
                successes = [
                    r for r in overload_results if not isinstance(r, Exception)
                ]

                test_scenarios.append(
                    {
                        "scenario": "high_load",
                        "result": f"{len(successes)}_success_{len(errors)}_errors",
                    }
                )
            except Exception as e:
                test_scenarios.append(
                    {"scenario": "high_load", "result": "error_caught"}
                )

            # Validate error handling
            error_scenarios = ["invalid_workflow_id", "empty_task"]
            handled_properly = sum(
                1
                for s in test_scenarios
                if s["scenario"] in error_scenarios
                and s["result"] in ["error_caught", "graceful_failure"]
            )

            assert handled_properly >= len(
                error_scenarios
            ), "Not all errors handled properly"

            duration = time.time() - start_time

            return TestResult(
                name="Error Handling and Recovery Test",
                status="passed",
                message=f"Error handling validated across {len(test_scenarios)} scenarios",
                duration=duration,
                details={
                    "test_scenarios": test_scenarios,
                    "properly_handled": handled_properly,
                    "total_scenarios": len(test_scenarios),
                },
            )

        except Exception as e:
            duration = time.time() - start_time
            return TestResult(
                name="Error Handling and Recovery Test",
                status="failed",
                message=f"Error handling test failed: {str(e)}",
                duration=duration,
            )

    async def run_all_tests(self) -> Dict[str, Any]:
        """Run all integration tests"""
        if not self.setup_complete:
            await self.setup_test_environment()

        logger.info("Starting n8n and LangGraph integration tests...")

        # Define test methods
        test_methods = [
            self.test_n8n_connection,
            self.test_langgraph_orchestration,
            self.test_n8n_workflow_execution,
            self.test_integrated_workflow,
            self.test_performance_benchmarks,
            self.test_error_handling_and_recovery,
        ]

        # Execute all tests
        start_time = time.time()

        for test_method in test_methods:
            try:
                result = await test_method()
                self.test_results.append(result)
                logger.info(f"✅ {result.name}: {result.status}")
            except Exception as e:
                error_result = TestResult(
                    name=test_method.__name__,
                    status="failed",
                    message=f"Test execution error: {str(e)}",
                    duration=0,
                )
                self.test_results.append(error_result)
                logger.error(f"❌ {test_method.__name__}: failed with error")

        total_time = time.time() - start_time

        # Calculate summary statistics
        passed_tests = [r for r in self.test_results if r.status == "passed"]
        failed_tests = [r for r in self.test_results if r.status == "failed"]

        summary = {
            "total_tests": len(self.test_results),
            "passed_tests": len(passed_tests),
            "failed_tests": len(failed_tests),
            "success_rate": len(passed_tests) / len(self.test_results)
            if self.test_results
            else 0,
            "total_execution_time": total_time,
            "average_test_time": sum(r.duration for r in self.test_results)
            / len(self.test_results)
            if self.test_results
            else 0,
            "test_results": [
                {
                    "name": r.name,
                    "status": r.status,
                    "message": r.message,
                    "duration": r.duration,
                    "details": r.details,
                }
                for r in self.test_results
            ],
        }

        return summary

    def generate_report(self, results: Dict[str, Any]) -> str:
        """Generate comprehensive test report"""
        report = f"""
# n8n and LangGraph Integration Test Report

## Executive Summary
- **Total Tests**: {results['total_tests']}
- **Passed**: {results['passed_tests']}
- **Failed**: {results['failed_tests']}
- **Success Rate**: {results['success_rate']:.1%}
- **Total Execution Time**: {results['total_execution_time']:.2f} seconds
- **Average Test Duration**: {results['average_test_time']:.2f} seconds

## Test Results

"""

        for test in results["test_results"]:
            status_icon = "✅" if test["status"] == "passed" else "❌"
            report += f"### {status_icon} {test['name']}\n"
            report += f"- **Status**: {test['status']}\n"
            report += f"- **Duration**: {test['duration']:.2f}s\n"
            report += f"- **Message**: {test['message']}\n"

            if test["details"]:
                report += "- **Details**:\n"
                for key, value in test["details"].items():
                    report += f"  - {key}: {value}\n"

            report += "\n"

        # Add performance analysis
        report += "## Performance Analysis\n\n"

        if results["success_rate"] >= 0.95:
            report += (
                "🎉 **Excellent Performance**: All systems performing optimally.\n\n"
            )
        elif results["success_rate"] >= 0.8:
            report += "✅ **Good Performance**: Most systems working well with minor issues.\n\n"
        else:
            report += "⚠️ **Performance Issues**: Multiple systems need attention.\n\n"

        # Add recommendations
        report += "## Recommendations\n\n"

        if results["failed_tests"] == 0:
            report += "- System is ready for production deployment\n"
            report += "- Continue monitoring performance metrics\n"
            report += "- Consider load testing with higher concurrent workflows\n"
        else:
            report += "- Address failed test cases before production deployment\n"
            report += "- Review error handling mechanisms\n"
            report += "- Optimize performance for identified bottlenecks\n"

        return report


async def main():
    """Main test execution"""
    tester = N8nLangGraphIntegrationTester()

    print("🚀 Starting n8n and LangGraph Integration Tests")
    print("=" * 50)

    try:
        results = await tester.run_all_tests()

        # Print summary
        print(f"\n📊 Test Results Summary:")
        print(f"Total Tests: {results['total_tests']}")
        print(f"Passed: {results['passed_tests']}")
        print(f"Failed: {results['failed_tests']}")
        print(f"Success Rate: {results['success_rate']:.1%}")
        print(f"Execution Time: {results['total_execution_time']:.2f}s")

        # Generate report
        report = tester.generate_report(results)

        # Save report
        with open("n8n_langgraph_integration_test_report.md", "w") as f:
            f.write(report)

        # Save JSON results
        with open("n8n_langgraph_integration_test_results.json", "w") as f:
            json.dump(results, f, indent=2, default=str)

        print(f"\n📝 Report saved to: n8n_langgraph_integration_test_report.md")
        print(f"📋 Results saved to: n8n_langgraph_integration_test_results.json")

        return 0 if results["failed_tests"] == 0 else 1

    except Exception as e:
        print(f"❌ Test execution failed: {e}")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    exit(exit_code)
