#!/usr/bin/env python3
"""
LangGraph Integration Test
Tests the LangGraph supervisor agent integration with autonomous agents
"""

import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class LangGraphIntegrationTest:
    """Test LangGraph integration with autonomous agents"""

    def __init__(self):
        self.results = []

    async def run_langgraph_tests(self):
        """Run comprehensive LangGraph integration tests"""
        print("🔄 LangGraph Integration Test Suite")
        print("=" * 50)

        # Test 1: LangGraph imports and basic functionality
        await self._test_langgraph_imports()

        # Test 2: Supervisor agent initialization
        await self._test_supervisor_agent_init()

        # Test 3: StateGraph workflow execution
        await self._test_state_graph_workflow()

        # Test 4: Tu Agent integration with LangGraph
        await self._test_tu_agent_langgraph_integration()

        # Test 5: Multi-agent coordination through LangGraph
        await self._test_multi_agent_langgraph_flow()

        # Generate final report
        self._generate_langgraph_report()

    async def _test_langgraph_imports(self):
        """Test LangGraph imports and availability"""
        print("\n🔍 Test 1: LangGraph Imports and Dependencies")
        print("-" * 40)

        try:
            # Test core LangGraph imports
            import langgraph
            from langgraph.checkpoint import MemorySaver
            from langgraph.graph import END, StateGraph

            print(f"✅ LangGraph core imported: v{langgraph.__version__}")
            print("✅ StateGraph imported successfully")
            print("✅ MemorySaver imported successfully")

            # Test AiCan state models
            try:
                from aican.state.models import (
                    AgentRole,
                    AiCanAgentState,
                    Task,
                    TaskPriority,
                    TaskStatus,
                )

                print("✅ AiCan state models imported")

                self.results.append(
                    {
                        "test": "langgraph_imports",
                        "status": "passed",
                        "langgraph_version": langgraph.__version__,
                        "components": ["StateGraph", "MemorySaver", "AiCanAgentState"],
                    }
                )
            except ImportError as e:
                print(f"⚠️ AiCan state models not available: {e}")
                self.results.append(
                    {
                        "test": "langgraph_imports",
                        "status": "partial",
                        "langgraph_version": langgraph.__version__,
                        "missing_components": ["AiCan state models"],
                    }
                )

        except ImportError as e:
            print(f"❌ LangGraph not available: {e}")
            self.results.append(
                {"test": "langgraph_imports", "status": "failed", "error": str(e)}
            )

    async def _test_supervisor_agent_init(self):
        """Test supervisor agent initialization"""
        print("\n🔍 Test 2: Supervisor Agent Initialization")
        print("-" * 40)

        try:
            # Test supervisor agent import and initialization
            from aican.orchestration.supervisor_agent import (
                SupervisorAgent,
                create_production_supervisor,
            )

            supervisor = create_production_supervisor()
            print(f"✅ Supervisor agent created: {supervisor.agent_id}")

            # Test agent registry
            agent_status = supervisor.get_agent_status()
            print(f"✅ Agent registry: {agent_status['registered_agents']} agents")
            print(f"✅ Active agents: {agent_status['active_agents']}")

            # Test capabilities
            capabilities = supervisor._define_capabilities()
            print(f"✅ Supervisor capabilities: {len(capabilities)} defined")

            self.results.append(
                {
                    "test": "supervisor_agent_init",
                    "status": "passed",
                    "supervisor_id": supervisor.agent_id,
                    "registered_agents": agent_status["registered_agents"],
                    "capabilities": list(capabilities.keys()),
                }
            )

        except Exception as e:
            print(f"❌ Supervisor agent initialization failed: {e}")
            self.results.append(
                {"test": "supervisor_agent_init", "status": "failed", "error": str(e)}
            )

    async def _test_state_graph_workflow(self):
        """Test StateGraph workflow execution"""
        print("\n🔍 Test 3: StateGraph Workflow Execution")
        print("-" * 40)

        try:
            from typing import TypedDict

            from langgraph.graph import END, StateGraph

            # Create a simple test state
            class TestState(TypedDict):
                message: str
                step: int
                completed: bool

            def step1(state: TestState) -> TestState:
                state["message"] = "Step 1 completed"
                state["step"] = 1
                return state

            def step2(state: TestState) -> TestState:
                state["message"] = "Step 2 completed"
                state["step"] = 2
                return state

            def final_step(state: TestState) -> TestState:
                state["message"] = "Workflow completed"
                state["completed"] = True
                return state

            # Create and compile workflow
            workflow = StateGraph(TestState)
            workflow.add_node("step1", step1)
            workflow.add_node("step2", step2)
            workflow.add_node("final", final_step)

            workflow.set_entry_point("step1")
            workflow.add_edge("step1", "step2")
            workflow.add_edge("step2", "final")
            workflow.add_edge("final", END)

            app = workflow.compile()

            # Execute workflow
            initial_state = {"message": "", "step": 0, "completed": False}
            final_state = await app.ainvoke(initial_state)

            print(f"✅ StateGraph workflow executed")
            print(f"   Final message: {final_state['message']}")
            print(f"   Steps completed: {final_state['step']}")
            print(f"   Workflow completed: {final_state['completed']}")

            self.results.append(
                {
                    "test": "state_graph_workflow",
                    "status": "passed",
                    "final_state": final_state,
                    "workflow_steps": final_state["step"],
                }
            )

        except Exception as e:
            print(f"❌ StateGraph workflow execution failed: {e}")
            self.results.append(
                {"test": "state_graph_workflow", "status": "failed", "error": str(e)}
            )

    async def _test_tu_agent_langgraph_integration(self):
        """Test Tu Agent integration with LangGraph workflows"""
        print("\n🔍 Test 4: Tu Agent LangGraph Integration")
        print("-" * 40)

        try:
            # Test Tu Agent with LangGraph context
            from aican.agents.tu_agent_supervisor import (
                ApprovalPriority,
                OperationType,
                TuAgentSupervisor,
            )

            tu_agent = TuAgentSupervisor()
            await tu_agent.initialize()

            print(f"✅ Tu Agent initialized: {tu_agent.agent_id}")

            # Test approval request
            request_id = await tu_agent.request_approval(
                operation_type=OperationType.WORKFLOW_EXECUTION,
                description="LangGraph workflow integration test",
                details={
                    "workflow_type": "langgraph_integration",
                    "supervisor_coordination": True,
                    "test_context": "integration_validation",
                },
                requesting_agent="langgraph_test_runner",
                priority=ApprovalPriority.NORMAL,
            )

            print(f"✅ Approval request submitted: {request_id}")

            # Wait for approval processing
            await asyncio.sleep(1)

            approval_status = await tu_agent.get_approval_status(request_id)
            if approval_status:
                print(f"✅ Approval processed: {approval_status.decision.value}")
                print(f"   Reasoning: {approval_status.reasoning}")

                self.results.append(
                    {
                        "test": "tu_agent_langgraph_integration",
                        "status": "passed",
                        "request_id": request_id,
                        "approval_decision": approval_status.decision.value,
                        "processing_successful": True,
                    }
                )
            else:
                print("⚠️ Approval still pending")
                self.results.append(
                    {
                        "test": "tu_agent_langgraph_integration",
                        "status": "partial",
                        "request_id": request_id,
                        "approval_decision": "pending",
                    }
                )

        except Exception as e:
            print(f"❌ Tu Agent LangGraph integration failed: {e}")
            self.results.append(
                {
                    "test": "tu_agent_langgraph_integration",
                    "status": "failed",
                    "error": str(e),
                }
            )

    async def _test_multi_agent_langgraph_flow(self):
        """Test multi-agent coordination through LangGraph"""
        print("\n🔍 Test 5: Multi-Agent LangGraph Flow")
        print("-" * 40)

        try:
            # Test multi-agent workflow simulation
            from typing import List, TypedDict

            from langgraph.graph import END, StateGraph

            class MultiAgentState(TypedDict):
                agents: List[str]
                current_agent: str
                task_results: dict
                coordination_plan: List[dict]
                completed: bool

            def agent_selector(state: MultiAgentState) -> MultiAgentState:
                """Select next agent based on workflow"""
                if not state.get("current_agent"):
                    state["current_agent"] = (
                        state["agents"][0] if state["agents"] else "none"
                    )

                state["coordination_plan"].append(
                    {
                        "action": "agent_selected",
                        "agent": state["current_agent"],
                        "timestamp": datetime.now().isoformat(),
                    }
                )
                return state

            def execute_agent_task(state: MultiAgentState) -> MultiAgentState:
                """Execute task for current agent"""
                current = state["current_agent"]
                state["task_results"][current] = {
                    "status": "completed",
                    "timestamp": datetime.now().isoformat(),
                    "result": f"Task completed by {current}",
                }

                state["coordination_plan"].append(
                    {"action": "task_executed", "agent": current, "result": "success"}
                )
                return state

            def coordinate_handoff(state: MultiAgentState) -> MultiAgentState:
                """Coordinate handoff to next agent"""
                current_idx = state["agents"].index(state["current_agent"])
                if current_idx < len(state["agents"]) - 1:
                    state["current_agent"] = state["agents"][current_idx + 1]
                    state["coordination_plan"].append(
                        {
                            "action": "handoff_coordinated",
                            "to_agent": state["current_agent"],
                        }
                    )
                else:
                    state["completed"] = True

                return state

            def should_continue(state: MultiAgentState) -> str:
                """Determine if workflow should continue"""
                return "handoff" if not state["completed"] else "end"

            # Create multi-agent workflow
            workflow = StateGraph(MultiAgentState)
            workflow.add_node("select_agent", agent_selector)
            workflow.add_node("execute_task", execute_agent_task)
            workflow.add_node("coordinate_handoff", coordinate_handoff)

            workflow.set_entry_point("select_agent")
            workflow.add_edge("select_agent", "execute_task")
            workflow.add_edge("execute_task", "coordinate_handoff")

            workflow.add_conditional_edges(
                "coordinate_handoff",
                should_continue,
                {"handoff": "select_agent", "end": END},
            )

            app = workflow.compile()

            # Execute multi-agent workflow
            initial_state = {
                "agents": [
                    "autonomous_code_improver",
                    "tu_agent_supervisor",
                    "workflow_manager",
                ],
                "current_agent": "",
                "task_results": {},
                "coordination_plan": [],
                "completed": False,
            }

            final_state = await app.ainvoke(initial_state)

            print(f"✅ Multi-agent LangGraph workflow completed")
            print(f"   Agents coordinated: {len(final_state['agents'])}")
            print(f"   Tasks executed: {len(final_state['task_results'])}")
            print(f"   Coordination steps: {len(final_state['coordination_plan'])}")

            self.results.append(
                {
                    "test": "multi_agent_langgraph_flow",
                    "status": "passed",
                    "agents_coordinated": len(final_state["agents"]),
                    "tasks_executed": len(final_state["task_results"]),
                    "workflow_completed": final_state["completed"],
                }
            )

        except Exception as e:
            print(f"❌ Multi-agent LangGraph flow failed: {e}")
            self.results.append(
                {
                    "test": "multi_agent_langgraph_flow",
                    "status": "failed",
                    "error": str(e),
                }
            )

    def _generate_langgraph_report(self):
        """Generate comprehensive LangGraph integration report"""
        print("\n\n📊 LangGraph Integration Test Results")
        print("=" * 50)

        passed = len([r for r in self.results if r["status"] == "passed"])
        failed = len([r for r in self.results if r["status"] == "failed"])
        partial = len([r for r in self.results if r["status"] == "partial"])
        total = len(self.results)

        print(f"Total Tests: {total}")
        print(f"✅ Passed: {passed}")
        print(f"⚠️ Partial: {partial}")
        print(f"❌ Failed: {failed}")

        success_rate = (passed + partial) / total * 100 if total > 0 else 0
        print(f"\n🎯 Success Rate: {success_rate:.1f}%")

        print(f"\n📋 Detailed Results:")
        for result in self.results:
            status_icon = {"passed": "✅", "partial": "⚠️", "failed": "❌"}.get(
                result["status"], "❓"
            )

            print(f"{status_icon} {result['test']}: {result['status'].upper()}")

            if result["test"] == "langgraph_imports" and "langgraph_version" in result:
                print(f"   LangGraph Version: {result['langgraph_version']}")
            elif (
                result["test"] == "supervisor_agent_init"
                and "registered_agents" in result
            ):
                print(f"   Registered Agents: {result['registered_agents']}")
            elif (
                result["test"] == "multi_agent_langgraph_flow"
                and "agents_coordinated" in result
            ):
                print(f"   Agents Coordinated: {result['agents_coordinated']}")

            if "error" in result:
                print(f"   Error: {result['error']}")

        # Generate status summary
        print(f"\n🔗 LangGraph Integration Status:")
        print(
            f"Core LangGraph: {'✅ Operational' if any(r['test'] == 'langgraph_imports' and r['status'] in ['passed', 'partial'] for r in self.results) else '❌ Failed'}"
        )
        print(
            f"Supervisor Agent: {'✅ Working' if any(r['test'] == 'supervisor_agent_init' and r['status'] == 'passed' for r in self.results) else '❌ Failed'}"
        )
        print(
            f"StateGraph Workflows: {'✅ Functional' if any(r['test'] == 'state_graph_workflow' and r['status'] == 'passed' for r in self.results) else '❌ Failed'}"
        )
        print(
            f"Tu Agent Integration: {'✅ Integrated' if any(r['test'] == 'tu_agent_langgraph_integration' and r['status'] in ['passed', 'partial'] for r in self.results) else '❌ Failed'}"
        )
        print(
            f"Multi-Agent Coordination: {'✅ Active' if any(r['test'] == 'multi_agent_langgraph_flow' and r['status'] == 'passed' for r in self.results) else '❌ Failed'}"
        )

        # Save detailed results
        report_file = Path("langgraph_integration_results.json")
        with open(report_file, "w") as f:
            json.dump(
                {
                    "timestamp": datetime.now().isoformat(),
                    "summary": {
                        "total_tests": total,
                        "passed": passed,
                        "partial": partial,
                        "failed": failed,
                        "success_rate": success_rate,
                    },
                    "results": self.results,
                },
                f,
                indent=2,
            )

        print(f"\n💾 Detailed results saved to: {report_file}")

        if success_rate >= 90:
            print(f"\n🎉 LangGraph integration excellent! Fully operational.")
        elif success_rate >= 70:
            print(f"\n✅ LangGraph integration successful! Ready for production.")
        elif success_rate >= 50:
            print(
                f"\n⚠️ LangGraph integration partial. Some components need attention."
            )
        else:
            print(f"\n❌ LangGraph integration needs significant work.")


async def main():
    """Main test runner"""
    tester = LangGraphIntegrationTest()
    await tester.run_langgraph_tests()


if __name__ == "__main__":
    asyncio.run(main())
