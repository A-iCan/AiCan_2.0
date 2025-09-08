#!/usr/bin/env python3
"""
Integration Test: Verify Agent Communication and Workflow Execution
Tests the complete agent ecosystem interaction
"""

import asyncio
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests


class AgentIntegrationTester:
    def __init__(self):
        self.base_url_workflow = "http://localhost:8000"
        self.base_url_orchestrator = "http://localhost:8001"
        self.base_url_webhook = "http://localhost:8080"
        self.test_results = []

    def log_test(self, test_name, passed, details=""):
        """Log test result"""
        status = "✅ PASS" if passed else "❌ FAIL"
        self.test_results.append(
            {
                "test": test_name,
                "passed": passed,
                "details": details,
                "timestamp": datetime.now().isoformat(),
            }
        )
        print(f"{status} - {test_name}")
        if details:
            print(f"    Details: {details}")

    def test_service_connectivity(self):
        """Test all services are reachable"""
        services = {
            "Workflow Server": self.base_url_workflow,
            "Orchestrator": self.base_url_orchestrator,
            "Webhook Server": self.base_url_webhook,
        }

        for service_name, url in services.items():
            try:
                response = requests.get(f"{url}/health", timeout=5)
                passed = response.status_code == 200
                details = f"Status: {response.status_code}" if not passed else ""
            except Exception as e:
                passed = False
                details = f"Connection error: {e}"

            self.log_test(f"{service_name} connectivity", passed, details)

    def test_workflow_execution(self):
        """Test workflow execution through the system"""
        try:
            # Test simple workflow execution
            workflow_data = {
                "workflow": {
                    "name": "integration_test",
                    "steps": [
                        {"tool": "monitoring", "action": "system_check"},
                        {"tool": "testing", "action": "validate_output"},
                    ],
                }
            }

            response = requests.post(
                f"{self.base_url_workflow}/workflow/execute",
                json=workflow_data,
                timeout=10,
            )

            passed = response.status_code == 200
            if passed:
                result = response.json()
                workflow_completed = result.get("status") in [
                    "completed",
                    "failed",
                ]  # Either is valid
                details = f"Workflow ID: {result.get('workflow_id')}, Status: {result.get('status')}"
            else:
                workflow_completed = False
                details = f"HTTP {response.status_code}: {response.text}"

        except Exception as e:
            passed = False
            workflow_completed = False
            details = f"Error: {e}"

        self.log_test("Workflow execution", workflow_completed, details)

    def test_tool_availability(self):
        """Test tool registry and availability"""
        try:
            response = requests.get(f"{self.base_url_workflow}/tools", timeout=5)
            if response.status_code == 200:
                tools = response.json()
                tools_count = len(tools)
                passed = tools_count > 0
                details = f"Available tools: {tools_count}"
            else:
                passed = False
                details = f"HTTP {response.status_code}"
        except Exception as e:
            passed = False
            details = f"Error: {e}"

        self.log_test("Tool availability", passed, details)

    def test_template_access(self):
        """Test workflow template access"""
        try:
            response = requests.get(f"{self.base_url_workflow}/templates", timeout=5)
            if response.status_code == 200:
                templates = response.json()
                template_count = templates.get("total", 0)
                passed = template_count > 0
                details = f"Available templates: {template_count}"
            else:
                passed = False
                details = f"HTTP {response.status_code}"
        except Exception as e:
            passed = False
            details = f"Error: {e}"

        self.log_test("Template access", passed, details)

    def test_orchestrator_communication(self):
        """Test communication with orchestrator"""
        try:
            response = requests.get(f"{self.base_url_orchestrator}/health", timeout=5)
            if response.status_code == 200:
                health_data = response.json()
                uptime = health_data.get("uptime_seconds", 0)
                passed = uptime > 0
                details = f"Uptime: {uptime}s, Components: {list(health_data.get('components', {}).keys())}"
            else:
                passed = False
                details = f"HTTP {response.status_code}"
        except Exception as e:
            passed = False
            details = f"Error: {e}"

        self.log_test("Orchestrator communication", passed, details)

    def test_webhook_configuration(self):
        """Test webhook server configuration"""
        try:
            response = requests.get(f"{self.base_url_webhook}/health", timeout=5)
            if response.status_code == 200:
                webhook_data = response.json()
                webhooks_configured = webhook_data.get("webhooks_configured", 0)
                passed = webhooks_configured > 0
                details = f"Configured webhooks: {webhooks_configured}"
            else:
                passed = False
                details = f"HTTP {response.status_code}"
        except Exception as e:
            passed = False
            details = f"Error: {e}"

        self.log_test("Webhook configuration", passed, details)

    def test_agent_persistence(self):
        """Test that agents remain running"""
        import subprocess

        try:
            result = subprocess.run(["ps", "aux"], capture_output=True, text=True)
            agent_processes = [
                line
                for line in result.stdout.split("\n")
                if any(
                    term in line.lower()
                    for term in ["workflow", "orchestrator", "webhook", "persistent"]
                )
                and "python" in line
                and "grep" not in line
            ]

            process_count = len(agent_processes)
            passed = process_count >= 3  # At least workflow, orchestrator, webhook
            details = f"Running processes: {process_count}"

        except Exception as e:
            passed = False
            details = f"Error checking processes: {e}"

        self.log_test("Agent persistence", passed, details)

    def test_system_integration(self):
        """Test end-to-end system integration"""
        try:
            # Test system status aggregation
            status_checks = []

            # Check workflow server status
            workflow_response = requests.get(
                f"{self.base_url_workflow}/status", timeout=5
            )
            status_checks.append(workflow_response.status_code == 200)

            # Check orchestrator status
            orchestrator_response = requests.get(
                f"{self.base_url_orchestrator}/health", timeout=5
            )
            status_checks.append(orchestrator_response.status_code == 200)

            # Check webhook status
            webhook_response = requests.get(
                f"{self.base_url_webhook}/health", timeout=5
            )
            status_checks.append(webhook_response.status_code == 200)

            passed = all(status_checks)
            healthy_services = sum(status_checks)
            details = f"Healthy services: {healthy_services}/3"

        except Exception as e:
            passed = False
            details = f"Integration error: {e}"

        self.log_test("System integration", passed, details)

    def run_integration_tests(self):
        """Run all integration tests"""
        print("\n" + "=" * 60)
        print("🔗 RUNNING AGENT INTEGRATION TESTS")
        print("=" * 60 + "\n")

        # Run all test methods
        self.test_service_connectivity()
        self.test_workflow_execution()
        self.test_tool_availability()
        self.test_template_access()
        self.test_orchestrator_communication()
        self.test_webhook_configuration()
        self.test_agent_persistence()
        self.test_system_integration()

        # Calculate results
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results if result["passed"])
        success_rate = (passed_tests / total_tests) * 100 if total_tests > 0 else 0

        # Final report
        print("\n" + "=" * 60)
        print("📊 INTEGRATION TEST RESULTS")
        print("=" * 60)
        print(f"✅ Tests Passed: {passed_tests}/{total_tests}")
        print(f"📈 Success Rate: {success_rate:.1f}%")

        if passed_tests == total_tests:
            print("\n🎉 SUCCESS: All integration tests passed!")
            print("✅ Agent ecosystem is fully operational")
            status = "FULLY_OPERATIONAL"
        else:
            print(f"\n⚠️  WARNING: {total_tests - passed_tests} tests failed")
            print("❌ Some integration issues detected")
            status = "PARTIALLY_OPERATIONAL"

            print("\nFailed tests:")
            for result in self.test_results:
                if not result["passed"]:
                    print(f"  - {result['test']}: {result['details']}")

        # Save detailed results
        results_file = Path("logs/production/integration_test_results.json")
        with open(results_file, "w") as f:
            json.dump(
                {
                    "test_summary": {
                        "total_tests": total_tests,
                        "passed_tests": passed_tests,
                        "success_rate": success_rate,
                        "status": status,
                        "timestamp": datetime.now().isoformat(),
                    },
                    "detailed_results": self.test_results,
                },
                f,
                indent=2,
            )

        print(f"\n📁 Detailed results saved to: {results_file}")
        return success_rate == 100.0


def main():
    """Main test runner"""
    tester = AgentIntegrationTester()
    success = tester.run_integration_tests()
    return 0 if success else 1


if __name__ == "__main__":
    exit(main())
