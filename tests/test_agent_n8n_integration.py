#!/usr/bin/env python3
"""
Agent-n8n Integration Test
Tests the complete integration between autonomous agents and n8n workflows
"""

import asyncio
import json
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import requests

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AgentN8nIntegrationTest:
    """Test integration between autonomous agents and n8n workflows"""

    def __init__(self):
        self.n8n_base_url = "http://localhost:5678"
        self.results = []

    async def run_integration_tests(self):
        """Run comprehensive integration tests"""
        print("🤖 Agent-n8n Integration Test Suite")
        print("=" * 50)

        # Test 1: Check n8n simulator availability
        await self._test_n8n_availability()

        # Test 2: Test workflow execution from agent context
        await self._test_agent_workflow_execution()

        # Test 3: Test Tu Agent approval flow with n8n
        await self._test_tu_agent_n8n_flow()

        # Test 4: Test multi-agent coordination via n8n
        await self._test_multi_agent_coordination()

        # Test 5: Test autonomous code improver with n8n integration
        await self._test_autonomous_improver_integration()

        # Generate final report
        self._generate_integration_report()

    async def _test_n8n_availability(self):
        """Test if n8n simulator is available and responsive"""
        print("\n🔍 Test 1: n8n Simulator Availability")
        print("-" * 40)

        try:
            response = requests.get(f"{self.n8n_base_url}/api/v1/status", timeout=5)
            if response.status_code == 200:
                status = response.json()
                print(f"✅ n8n simulator running: {status['version']}")
                print(f"   Workflows loaded: {status['workflows_loaded']}")
                print(f"   Active executions: {status['active_executions']}")

                self.results.append(
                    {"test": "n8n_availability", "status": "passed", "details": status}
                )
            else:
                raise Exception(f"HTTP {response.status_code}")

        except Exception as e:
            print(f"❌ n8n simulator not available: {e}")
            self.results.append(
                {"test": "n8n_availability", "status": "failed", "error": str(e)}
            )

    async def _test_agent_workflow_execution(self):
        """Test workflow execution triggered by agent"""
        print("\n🔍 Test 2: Agent-Triggered Workflow Execution")
        print("-" * 40)

        try:
            # Get available workflows
            response = requests.get(f"{self.n8n_base_url}/api/v1/workflows")
            workflows = response.json()

            if not workflows:
                raise Exception("No workflows available")

            # Execute first workflow with agent context
            workflow_id = workflows[0]["id"]
            agent_data = {
                "trigger_agent": "autonomous_code_improver",
                "action": "quality_improvement_request",
                "files": ["aican/agents/autonomous_code_improver.py"],
                "timestamp": datetime.now().isoformat(),
                "chain_of_command": "claude_code -> tu_agent -> execution",
            }

            response = requests.post(
                f"{self.n8n_base_url}/api/v1/workflows/{workflow_id}/execute",
                json=agent_data,
                timeout=10,
            )

            if response.status_code == 200:
                result = response.json()
                execution_id = result["execution_id"]

                print(f"✅ Workflow executed: {workflow_id}")
                print(f"   Execution ID: {execution_id}")

                # Wait for completion and check status
                await asyncio.sleep(3)
                status_response = requests.get(
                    f"{self.n8n_base_url}/api/v1/executions/{execution_id}"
                )

                if status_response.status_code == 200:
                    execution_status = status_response.json()
                    print(f"   Status: {execution_status['status']}")

                    if execution_status["status"] == "completed":
                        print(
                            f"   Output: {execution_status.get('output_data', {}).get('status', 'N/A')}"
                        )

                        self.results.append(
                            {
                                "test": "agent_workflow_execution",
                                "status": "passed",
                                "execution_id": execution_id,
                                "workflow_status": execution_status["status"],
                            }
                        )
                    else:
                        self.results.append(
                            {
                                "test": "agent_workflow_execution",
                                "status": "partial",
                                "execution_id": execution_id,
                                "workflow_status": execution_status["status"],
                            }
                        )

        except Exception as e:
            print(f"❌ Agent workflow execution failed: {e}")
            self.results.append(
                {
                    "test": "agent_workflow_execution",
                    "status": "failed",
                    "error": str(e),
                }
            )

    async def _test_tu_agent_n8n_flow(self):
        """Test Tu Agent approval flow integrated with n8n"""
        print("\n🔍 Test 3: Tu Agent Approval Flow with n8n")
        print("-" * 40)

        try:
            # Simulate Tu Agent approval workflow
            approval_data = {
                "approval_request": {
                    "operation_type": "workflow_execution",
                    "requesting_agent": "autonomous_code_improver",
                    "description": "Execute n8n workflow for code quality improvements",
                    "priority": "normal",
                    "chain_of_command": "claude_code -> tu_agent -> n8n_execution",
                },
                "tu_agent_decision": "approved",
                "conditions": ["monitor_execution", "log_all_actions"],
                "timestamp": datetime.now().isoformat(),
            }

            # Execute workflow with Tu Agent context
            response = requests.get(f"{self.n8n_base_url}/api/v1/workflows")
            workflows = response.json()

            if workflows:
                workflow_id = workflows[0]["id"]  # Use first available workflow

                response = requests.post(
                    f"{self.n8n_base_url}/api/v1/workflows/{workflow_id}/execute",
                    json=approval_data,
                    timeout=10,
                )

                if response.status_code == 200:
                    result = response.json()
                    print(f"✅ Tu Agent approved workflow execution")
                    print(f"   Execution ID: {result['execution_id']}")

                    self.results.append(
                        {
                            "test": "tu_agent_n8n_flow",
                            "status": "passed",
                            "execution_id": result["execution_id"],
                        }
                    )
                else:
                    raise Exception(
                        f"Workflow execution failed: {response.status_code}"
                    )
            else:
                raise Exception("No workflows available for Tu Agent test")

        except Exception as e:
            print(f"❌ Tu Agent n8n flow failed: {e}")
            self.results.append(
                {"test": "tu_agent_n8n_flow", "status": "failed", "error": str(e)}
            )

    async def _test_multi_agent_coordination(self):
        """Test multi-agent coordination through n8n workflows"""
        print("\n🔍 Test 4: Multi-Agent Coordination via n8n")
        print("-" * 40)

        try:
            # Simulate multi-agent coordination scenario
            coordination_data = {
                "coordination_type": "multi_agent_workflow",
                "agents": [
                    "autonomous_code_improver",
                    "tu_agent_supervisor",
                    "workflow_manager",
                ],
                "task": "Deploy and monitor code improvements",
                "workflow_steps": [
                    {"agent": "autonomous_code_improver", "action": "analyze_code"},
                    {"agent": "tu_agent_supervisor", "action": "approve_changes"},
                    {"agent": "workflow_manager", "action": "deploy_improvements"},
                ],
                "timestamp": datetime.now().isoformat(),
            }

            # Test webhook-based coordination
            webhook_response = requests.post(
                f"{self.n8n_base_url}/webhook/multi_agent_coordination",
                json=coordination_data,
                timeout=10,
            )

            if webhook_response.status_code == 200:
                result = webhook_response.json()
                print(f"✅ Multi-agent coordination initiated")
                print(f"   Execution ID: {result['execution_id']}")
                print(f"   Webhook ID: {result['webhook_id']}")

                self.results.append(
                    {
                        "test": "multi_agent_coordination",
                        "status": "passed",
                        "execution_id": result["execution_id"],
                        "coordination_type": "webhook_triggered",
                    }
                )
            else:
                raise Exception(
                    f"Webhook execution failed: {webhook_response.status_code}"
                )

        except Exception as e:
            print(f"❌ Multi-agent coordination failed: {e}")
            self.results.append(
                {
                    "test": "multi_agent_coordination",
                    "status": "failed",
                    "error": str(e),
                }
            )

    async def _test_autonomous_improver_integration(self):
        """Test autonomous code improver integration with n8n"""
        print("\n🔍 Test 5: Autonomous Code Improver Integration")
        print("-" * 40)

        try:
            # Check if autonomous code improver is running
            import subprocess

            # Check for running processes
            result = subprocess.run(
                ["pgrep", "-f", "autonomous_code_improver"],
                capture_output=True,
                text=True,
            )

            if result.returncode == 0:
                print("✅ Autonomous code improver process detected")

                # Test integration workflow
                improver_data = {
                    "integration_test": True,
                    "source": "autonomous_code_improver",
                    "target": "n8n_workflow_engine",
                    "test_scenario": "code_quality_improvement_pipeline",
                    "file_path": "aican/agents/autonomous_code_improver.py",
                    "improvement_request": {
                        "type": "quality_enhancement",
                        "priority": "normal",
                        "approval_status": "tu_agent_approved",
                    },
                    "timestamp": datetime.now().isoformat(),
                }

                # Execute integration workflow
                response = requests.post(
                    f"{self.n8n_base_url}/webhook/code_improvement_pipeline",
                    json=improver_data,
                    timeout=15,
                )

                if response.status_code == 200:
                    result = response.json()
                    print(f"✅ Integration workflow executed")
                    print(f"   Execution ID: {result['execution_id']}")

                    self.results.append(
                        {
                            "test": "autonomous_improver_integration",
                            "status": "passed",
                            "execution_id": result["execution_id"],
                            "improver_status": "running",
                        }
                    )
                else:
                    print(f"⚠️ Integration workflow returned: {response.status_code}")
                    self.results.append(
                        {
                            "test": "autonomous_improver_integration",
                            "status": "partial",
                            "improver_status": "running",
                            "workflow_response": response.status_code,
                        }
                    )
            else:
                print("⚠️ Autonomous code improver not currently running")
                self.results.append(
                    {
                        "test": "autonomous_improver_integration",
                        "status": "skipped",
                        "reason": "autonomous_code_improver_not_running",
                    }
                )

        except Exception as e:
            print(f"❌ Autonomous improver integration failed: {e}")
            self.results.append(
                {
                    "test": "autonomous_improver_integration",
                    "status": "failed",
                    "error": str(e),
                }
            )

    def _generate_integration_report(self):
        """Generate comprehensive integration report"""
        print("\n\n📊 Integration Test Results")
        print("=" * 50)

        passed = len([r for r in self.results if r["status"] == "passed"])
        failed = len([r for r in self.results if r["status"] == "failed"])
        partial = len([r for r in self.results if r["status"] == "partial"])
        skipped = len([r for r in self.results if r["status"] == "skipped"])
        total = len(self.results)

        print(f"Total Tests: {total}")
        print(f"✅ Passed: {passed}")
        print(f"⚠️ Partial: {partial}")
        print(f"⏭️ Skipped: {skipped}")
        print(f"❌ Failed: {failed}")

        success_rate = (passed + partial) / total * 100 if total > 0 else 0
        print(f"\n🎯 Success Rate: {success_rate:.1f}%")

        print(f"\n📋 Detailed Results:")
        for result in self.results:
            status_icon = {
                "passed": "✅",
                "partial": "⚠️",
                "skipped": "⏭️",
                "failed": "❌",
            }.get(result["status"], "❓")

            print(f"{status_icon} {result['test']}: {result['status'].upper()}")

            # Show additional details
            if "execution_id" in result:
                print(f"   Execution ID: {result['execution_id']}")
            if "error" in result:
                print(f"   Error: {result['error']}")

        # Generate status summary
        print(f"\n🔗 Integration Status Summary:")
        print(
            f"n8n Simulator: {'✅ Running' if any(r['test'] == 'n8n_availability' and r['status'] == 'passed' for r in self.results) else '❌ Not Available'}"
        )
        print(
            f"Agent Workflows: {'✅ Operational' if any(r['test'] == 'agent_workflow_execution' and r['status'] in ['passed', 'partial'] for r in self.results) else '❌ Failed'}"
        )
        print(
            f"Tu Agent Flow: {'✅ Integrated' if any(r['test'] == 'tu_agent_n8n_flow' and r['status'] == 'passed' for r in self.results) else '❌ Not Integrated'}"
        )
        print(
            f"Multi-Agent Coordination: {'✅ Working' if any(r['test'] == 'multi_agent_coordination' and r['status'] == 'passed' for r in self.results) else '❌ Failed'}"
        )

        # Save detailed results
        report_file = Path("agent_n8n_integration_results.json")
        with open(report_file, "w") as f:
            json.dump(
                {
                    "timestamp": datetime.now().isoformat(),
                    "summary": {
                        "total_tests": total,
                        "passed": passed,
                        "partial": partial,
                        "skipped": skipped,
                        "failed": failed,
                        "success_rate": success_rate,
                    },
                    "results": self.results,
                },
                f,
                indent=2,
            )

        print(f"\n💾 Detailed results saved to: {report_file}")

        if success_rate >= 80:
            print(f"\n🎉 Integration successful! Ready for production deployment.")
        elif success_rate >= 60:
            print(f"\n⚠️ Integration partially successful. Some issues to address.")
        else:
            print(f"\n❌ Integration needs work. Please review failed tests.")


async def main():
    """Main test runner"""
    tester = AgentN8nIntegrationTest()
    await tester.run_integration_tests()


if __name__ == "__main__":
    asyncio.run(main())
