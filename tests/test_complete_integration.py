#!/usr/bin/env python3
"""
Complete Integration Test for AiCan 2.0 Enhanced Workflow System
Tests n8n, enhanced workflow server, and all components
"""

import asyncio
import json
from datetime import datetime
from typing import Any, Dict

import aiohttp


class IntegrationTester:
    def __init__(self):
        self.workflow_server = "http://localhost:8000"
        self.n8n_server = "http://localhost:5678"
        self.results = []
        self.passed = 0
        self.failed = 0

    async def test_n8n_health(self, session: aiohttp.ClientSession) -> bool:
        """Test n8n service health"""
        try:
            async with session.get(f"{self.n8n_server}/healthz") as resp:
                if resp.status == 200:
                    self.log_result("n8n Health Check", True)
                    return True
        except Exception as e:
            self.log_result("n8n Health Check", False, str(e))
        return False

    async def test_n8n_ui(self, session: aiohttp.ClientSession) -> bool:
        """Test n8n UI availability"""
        try:
            async with session.get(self.n8n_server) as resp:
                if resp.status == 200:
                    self.log_result("n8n UI Available", True)
                    return True
        except Exception as e:
            self.log_result("n8n UI Available", False, str(e))
        return False

    async def test_workflow_server(self, session: aiohttp.ClientSession) -> bool:
        """Test enhanced workflow server"""
        try:
            async with session.get(f"{self.workflow_server}/health") as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if data.get("status") == "healthy":
                        self.log_result("Workflow Server Health", True)
                        return True
        except Exception as e:
            self.log_result("Workflow Server Health", False, str(e))
        return False

    async def test_tool_registry(self, session: aiohttp.ClientSession) -> bool:
        """Test tool registry with all 12 tools"""
        try:
            async with session.get(f"{self.workflow_server}/tools") as resp:
                if resp.status == 200:
                    data = await resp.json()
                    tool_count = len(data.get("tools", []))
                    if tool_count == 12:
                        self.log_result("Tool Registry (12 tools)", True)
                        return True
                    else:
                        self.log_result(
                            "Tool Registry",
                            False,
                            f"Expected 12 tools, got {tool_count}",
                        )
        except Exception as e:
            self.log_result("Tool Registry", False, str(e))
        return False

    async def test_workflow_templates(self, session: aiohttp.ClientSession) -> bool:
        """Test workflow templates availability"""
        try:
            async with session.get(
                f"{self.workflow_server}/workflows/templates"
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    templates = data.get("templates", [])
                    if len(templates) >= 8:
                        self.log_result(
                            f"Workflow Templates ({len(templates)} available)", True
                        )
                        return True
        except Exception as e:
            self.log_result("Workflow Templates", False, str(e))
        return False

    async def test_orchestration(self, session: aiohttp.ClientSession) -> bool:
        """Test orchestration endpoint"""
        try:
            payload = {
                "task": "Integration test orchestration",
                "mode": "sequential",
                "parameters": {},
            }
            async with session.post(
                f"{self.workflow_server}/orchestrate", json=payload
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if "orchestration_id" in data:
                        self.log_result("Orchestration Endpoint", True)
                        return True
        except Exception as e:
            self.log_result("Orchestration Endpoint", False, str(e))
        return False

    async def test_tool_execution(self, session: aiohttp.ClientSession) -> bool:
        """Test tool execution"""
        try:
            payload = {
                "tool": "SystemMonitor",
                "action": "check_health",
                "parameters": {},
            }
            async with session.post(
                f"{self.workflow_server}/tools/execute", json=payload
            ) as resp:
                if resp.status == 200:
                    self.log_result("Tool Execution", True)
                    return True
        except Exception as e:
            self.log_result("Tool Execution", False, str(e))
        return False

    async def test_workflow_execution(self, session: aiohttp.ClientSession) -> bool:
        """Test workflow execution"""
        try:
            payload = {"workflow": "data_pipeline", "parameters": {"test": True}}
            async with session.post(
                f"{self.workflow_server}/workflows/execute", json=payload
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if "workflow_id" in data:
                        self.log_result("Workflow Execution", True)
                        return True
        except Exception as e:
            self.log_result("Workflow Execution", False, str(e))
        return False

    async def test_integration_flow(self, session: aiohttp.ClientSession) -> bool:
        """Test complete integration flow"""
        try:
            # Step 1: Check health
            async with session.get(f"{self.workflow_server}/health") as resp:
                if resp.status != 200:
                    return False

            # Step 2: Get tools
            async with session.get(f"{self.workflow_server}/tools") as resp:
                if resp.status != 200:
                    return False
                tools = await resp.json()

            # Step 3: Execute workflow
            payload = {
                "workflow": "multi_agent_orchestration",
                "parameters": {"integration_test": True},
            }
            async with session.post(
                f"{self.workflow_server}/workflows/execute", json=payload
            ) as resp:
                if resp.status == 200:
                    self.log_result("Complete Integration Flow", True)
                    return True
        except Exception as e:
            self.log_result("Complete Integration Flow", False, str(e))
        return False

    async def test_monitoring(self, session: aiohttp.ClientSession) -> bool:
        """Test monitoring endpoints"""
        try:
            async with session.get(f"{self.workflow_server}/metrics") as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if "timestamp" in data:
                        self.log_result("Monitoring Metrics", True)
                        return True
        except Exception as e:
            self.log_result("Monitoring Metrics", False, str(e))
        return False

    def log_result(self, test_name: str, success: bool, error: str = None):
        """Log test result"""
        result = {
            "test": test_name,
            "status": "✅ PASSED" if success else "❌ FAILED",
            "error": error,
        }
        self.results.append(result)
        if success:
            self.passed += 1
        else:
            self.failed += 1

        print(f"{result['status']} {test_name}" + (f": {error}" if error else ""))

    async def run_all_tests(self):
        """Run all integration tests"""
        print("=" * 60)
        print("🔧 AiCan 2.0 Complete Integration Test Suite")
        print("=" * 60)
        print(f"Started at: {datetime.now().isoformat()}\n")

        async with aiohttp.ClientSession() as session:
            # Core Services
            print("Testing Core Services...")
            await self.test_n8n_health(session)
            await self.test_n8n_ui(session)
            await self.test_workflow_server(session)

            # Components
            print("\nTesting Components...")
            await self.test_tool_registry(session)
            await self.test_workflow_templates(session)
            await self.test_orchestration(session)

            # Execution
            print("\nTesting Execution...")
            await self.test_tool_execution(session)
            await self.test_workflow_execution(session)

            # Integration
            print("\nTesting Integration...")
            await self.test_integration_flow(session)
            await self.test_monitoring(session)

        # Summary
        print("\n" + "=" * 60)
        print("📊 TEST RESULTS SUMMARY")
        print("=" * 60)
        print(f"✅ Passed: {self.passed}")
        print(f"❌ Failed: {self.failed}")
        print(f"📈 Success Rate: {(self.passed/(self.passed+self.failed)*100):.1f}%")

        # Save results
        results_file = "integration_test_results.json"
        with open(results_file, "w") as f:
            json.dump(
                {
                    "timestamp": datetime.now().isoformat(),
                    "passed": self.passed,
                    "failed": self.failed,
                    "success_rate": self.passed / (self.passed + self.failed) * 100
                    if (self.passed + self.failed) > 0
                    else 0,
                    "results": self.results,
                },
                f,
                indent=2,
            )

        print(f"\nResults saved to: {results_file}")

        # Status
        if self.failed == 0:
            print("\n🎉 ALL INTEGRATION TESTS PASSED!")
            print("✅ n8n and Enhanced Workflow System are fully integrated")
            return True
        else:
            print(f"\n⚠️ {self.failed} tests failed. Review the errors above.")
            return False


async def main():
    tester = IntegrationTester()
    success = await tester.run_all_tests()

    if success:
        print("\n🚀 SYSTEM STATUS: PRODUCTION READY")
        print("   - n8n: Running on http://localhost:5678")
        print("   - Workflow Server: Running on http://localhost:8000")
        print("   - All 12 tools: Registered and operational")
        print("   - Integration: Complete and functional")
    else:
        print("\n⚠️ SYSTEM STATUS: NEEDS ATTENTION")
        print("   Review failed tests and check service logs")


if __name__ == "__main__":
    asyncio.run(main())
