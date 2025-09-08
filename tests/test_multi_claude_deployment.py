#!/usr/bin/env python3
"""
Multi-Claude Deployment System Test Suite
AiCan 2.0 - Comprehensive testing for agent deployment and management
Chain of Command: Claude Code → Tu Agent → User
"""

import asyncio
import json
import subprocess
import sys
import time
from pathlib import Path

import aiohttp


class DeploymentTester:
    """Test suite for multi-Claude deployment system"""

    def __init__(self):
        self.test_results = []
        self.agents_deployed = False

    def log_test(
        self, test_name: str, success: bool, message: str = "", duration: float = 0
    ):
        """Log test result"""
        status = "✅ PASS" if success else "❌ FAIL"
        result = {
            "test": test_name,
            "success": success,
            "message": message,
            "duration": duration,
            "timestamp": time.time(),
        }
        self.test_results.append(result)

        duration_str = f"({duration:.2f}s)" if duration > 0 else ""
        print(f"   {status} {test_name} {duration_str}")
        if message:
            print(f"      {message}")

    def test_prerequisites(self) -> bool:
        """Test system prerequisites"""
        print("🔍 Testing Prerequisites...")

        start_time = time.time()
        try:
            # Test Python version
            python_version = sys.version_info
            success = python_version.major == 3 and python_version.minor >= 8
            self.log_test(
                "Python Version",
                success,
                f"Python {python_version.major}.{python_version.minor}.{python_version.micro}"
                + ("" if success else " (requires 3.8+)"),
            )

            # Test required packages
            try:
                import aiohttp
                import fastapi
                import psutil
                import pydantic
                import uvicorn

                self.log_test("Required Packages", True, "All packages available")
            except ImportError as e:
                self.log_test("Required Packages", False, f"Missing package: {e}")
                return False

            # Test configuration file
            config_exists = Path("multi_claude_config.json").exists()
            self.log_test(
                "Configuration File",
                config_exists,
                "multi_claude_config.json found"
                if config_exists
                else "Configuration file missing",
            )

            # Test deployment scripts
            deployer_exists = Path("multi_claude_deployer.py").exists()
            self.log_test(
                "Deployment Script",
                deployer_exists,
                "multi_claude_deployer.py found"
                if deployer_exists
                else "Deployment script missing",
            )

            # Test management script
            manager_exists = Path("manage_claude_agents.py").exists()
            self.log_test(
                "Management Script",
                manager_exists,
                "manage_claude_agents.py found"
                if manager_exists
                else "Management script missing",
            )

            duration = time.time() - start_time
            return all([success, config_exists, deployer_exists, manager_exists])

        except Exception as e:
            self.log_test("Prerequisites", False, f"Error: {e}")
            return False

    def test_configuration_validation(self) -> bool:
        """Test configuration file validation"""
        print("\n📋 Testing Configuration...")

        try:
            with open("multi_claude_config.json", "r") as f:
                config = json.load(f)

            # Test required sections
            required_sections = [
                "orchestrator_config",
                "execution_settings",
                "claude_instances",
                "security",
                "monitoring",
                "load_balancing",
            ]

            for section in required_sections:
                exists = section in config
                self.log_test(f"Config Section: {section}", exists)
                if not exists:
                    return False

            # Test agent configuration
            agents = config.get("claude_instances", [])
            self.log_test(
                "Agent Count", len(agents) > 0, f"{len(agents)} agents configured"
            )

            # Test port uniqueness
            ports = [agent.get("port") for agent in agents]
            unique_ports = len(ports) == len(set(ports))
            self.log_test(
                "Unique Ports",
                unique_ports,
                "All agents have unique ports"
                if unique_ports
                else "Port conflicts detected",
            )

            # Test security settings
            security_enabled = config.get("security", {}).get(
                "constitutional_ai_enabled", False
            )
            self.log_test(
                "Security Features",
                security_enabled,
                "Constitutional AI enabled" if security_enabled else "Basic security",
            )

            return True

        except Exception as e:
            self.log_test("Configuration Validation", False, f"Error: {e}")
            return False

    async def test_deployment(self) -> bool:
        """Test agent deployment"""
        print("\n🚀 Testing Deployment...")

        try:
            # Start deployment
            start_time = time.time()

            # Use the deployment script
            process = subprocess.Popen(
                [sys.executable, "multi_claude_deployer.py"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )

            # Wait for deployment to complete (max 60 seconds)
            try:
                stdout, stderr = process.communicate(timeout=60)
                duration = time.time() - start_time

                success = process.returncode == 0
                self.log_test(
                    "Agent Deployment",
                    success,
                    "Deployment completed"
                    if success
                    else f"Deployment failed: {stderr[:100]}",
                    duration,
                )

                if success:
                    self.agents_deployed = True

                return success

            except subprocess.TimeoutExpired:
                process.kill()
                self.log_test("Agent Deployment", False, "Deployment timed out (60s)")
                return False

        except Exception as e:
            self.log_test("Agent Deployment", False, f"Error: {e}")
            return False

    async def test_agent_health(self) -> bool:
        """Test agent health endpoints"""
        print("\n🏥 Testing Agent Health...")

        if not self.agents_deployed:
            self.log_test("Agent Health", False, "Agents not deployed")
            return False

        try:
            # Load configuration to get agent ports
            with open("multi_claude_config.json", "r") as f:
                config = json.load(f)

            agents = config["claude_instances"]
            healthy_agents = 0

            # Test each agent
            for agent in agents:
                port = agent["port"]
                name = agent["name"]

                try:
                    timeout = aiohttp.ClientTimeout(total=10)
                    async with aiohttp.ClientSession(timeout=timeout) as session:
                        health_url = f"http://localhost:{port}/health"
                        async with session.get(health_url) as response:
                            success = response.status == 200
                            if success:
                                healthy_agents += 1
                                health_data = await response.json()
                                self.log_test(
                                    f"Health: {name}",
                                    True,
                                    f"Port {port} - {health_data.get('status', 'unknown')}",
                                )
                            else:
                                self.log_test(
                                    f"Health: {name}",
                                    False,
                                    f"Port {port} - HTTP {response.status}",
                                )
                except Exception as e:
                    self.log_test(
                        f"Health: {name}", False, f"Port {port} - {str(e)[:50]}"
                    )

            # Overall health assessment
            health_percentage = (healthy_agents / len(agents)) * 100
            overall_success = health_percentage >= 80

            self.log_test(
                "Overall Health",
                overall_success,
                f"{healthy_agents}/{len(agents)} agents healthy ({health_percentage:.1f}%)",
            )

            return overall_success

        except Exception as e:
            self.log_test("Agent Health", False, f"Error: {e}")
            return False

    async def test_task_execution(self) -> bool:
        """Test task execution on agents"""
        print("\n⚡ Testing Task Execution...")

        if not self.agents_deployed:
            self.log_test("Task Execution", False, "Agents not deployed")
            return False

        try:
            # Load configuration
            with open("multi_claude_config.json", "r") as f:
                config = json.load(f)

            agents = config["claude_instances"]
            successful_executions = 0

            # Test task execution on each agent
            for agent in agents:
                port = agent["port"]
                name = agent["name"]

                try:
                    task_request = {
                        "task_id": f"test_{int(time.time())}",
                        "description": f"Test task for {name}",
                        "priority": 5,
                        "timeout": 30,
                    }

                    timeout = aiohttp.ClientTimeout(total=15)
                    async with aiohttp.ClientSession(timeout=timeout) as session:
                        execute_url = f"http://localhost:{port}/execute"
                        async with session.post(
                            execute_url, json=task_request
                        ) as response:
                            success = response.status == 200
                            if success:
                                result = await response.json()
                                task_success = result.get("success", False)
                                execution_time = result.get("execution_time", 0)

                                if task_success:
                                    successful_executions += 1
                                    self.log_test(
                                        f"Execute: {name}",
                                        True,
                                        f"Task completed in {execution_time:.2f}s",
                                    )
                                else:
                                    self.log_test(
                                        f"Execute: {name}",
                                        False,
                                        f"Task failed: {result.get('result', {}).get('error', 'Unknown')}",
                                    )
                            else:
                                self.log_test(
                                    f"Execute: {name}", False, f"HTTP {response.status}"
                                )

                except Exception as e:
                    self.log_test(f"Execute: {name}", False, f"Error: {str(e)[:50]}")

            # Overall execution assessment
            execution_percentage = (successful_executions / len(agents)) * 100
            overall_success = execution_percentage >= 80

            self.log_test(
                "Overall Execution",
                overall_success,
                f"{successful_executions}/{len(agents)} agents executed tasks ({execution_percentage:.1f}%)",
            )

            return overall_success

        except Exception as e:
            self.log_test("Task Execution", False, f"Error: {e}")
            return False

    def test_management_interface(self) -> bool:
        """Test management interface"""
        print("\n🔧 Testing Management Interface...")

        try:
            # Test management script execution
            start_time = time.time()

            # Test health command
            result = subprocess.run(
                [sys.executable, "manage_claude_agents.py", "health"],
                capture_output=True,
                text=True,
                timeout=30,
            )

            duration = time.time() - start_time
            success = result.returncode == 0

            self.log_test(
                "Management Health",
                success,
                "Health check completed"
                if success
                else f"Error: {result.stderr[:100]}",
                duration,
            )

            # Test info command
            if success:
                result = subprocess.run(
                    [sys.executable, "manage_claude_agents.py", "info"],
                    capture_output=True,
                    text=True,
                    timeout=15,
                )

                info_success = result.returncode == 0
                self.log_test(
                    "Management Info",
                    info_success,
                    "Info command completed"
                    if info_success
                    else f"Error: {result.stderr[:100]}",
                )

                return info_success

            return success

        except Exception as e:
            self.log_test("Management Interface", False, f"Error: {e}")
            return False

    def cleanup_deployment(self):
        """Clean up test deployment"""
        print("\n🧹 Cleaning up...")

        try:
            # Stop all agents
            subprocess.run(
                ["./deploy_multi_claude.sh", "stop"], capture_output=True, timeout=30
            )

            # Kill any remaining processes
            subprocess.run(["pkill", "-f", "claude.*agent"], capture_output=True)

            self.log_test("Cleanup", True, "Test deployment cleaned up")

        except Exception as e:
            self.log_test("Cleanup", False, f"Error: {e}")

    def generate_test_report(self):
        """Generate test report"""
        print("\n" + "=" * 80)
        print("📊 TEST SUMMARY")
        print("=" * 80)

        total_tests = len(self.test_results)
        passed_tests = sum(1 for r in self.test_results if r["success"])
        failed_tests = total_tests - passed_tests
        success_rate = (passed_tests / total_tests) * 100 if total_tests > 0 else 0

        print(f"✅ Total Tests: {total_tests}")
        print(f"✅ Passed: {passed_tests}")
        print(f"❌ Failed: {failed_tests}")
        print(f"📈 Success Rate: {success_rate:.1f}%")

        if failed_tests > 0:
            print(f"\n❌ Failed Tests:")
            for result in self.test_results:
                if not result["success"]:
                    print(f"   • {result['test']}: {result['message']}")

        # Save detailed report
        report_data = {
            "test_run": {
                "timestamp": time.time(),
                "total_tests": total_tests,
                "passed_tests": passed_tests,
                "failed_tests": failed_tests,
                "success_rate": success_rate,
            },
            "results": self.test_results,
        }

        with open("test_report.json", "w") as f:
            json.dump(report_data, f, indent=2)

        print(f"\n📄 Detailed report saved: test_report.json")

        return success_rate >= 80


async def main():
    """Main test function"""
    print("🧪 AiCan 2.0 Multi-Claude Deployment Test Suite")
    print("=" * 80)

    tester = DeploymentTester()
    overall_success = True

    try:
        # Run test suite
        tests = [
            ("Prerequisites", tester.test_prerequisites),
            ("Configuration", tester.test_configuration_validation),
            ("Deployment", tester.test_deployment),
            ("Agent Health", tester.test_agent_health),
            ("Task Execution", tester.test_task_execution),
            ("Management Interface", tester.test_management_interface),
        ]

        for test_name, test_func in tests:
            try:
                if asyncio.iscoroutinefunction(test_func):
                    result = await test_func()
                else:
                    result = test_func()

                if not result:
                    overall_success = False

            except Exception as e:
                print(f"❌ Test {test_name} crashed: {e}")
                overall_success = False

    finally:
        # Always cleanup
        tester.cleanup_deployment()

    # Generate final report
    report_success = tester.generate_test_report()

    if report_success and overall_success:
        print("\n🎉 All tests passed! Multi-Claude deployment system is ready.")
        return 0
    else:
        print("\n⚠️ Some tests failed. Please review the results and fix issues.")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
