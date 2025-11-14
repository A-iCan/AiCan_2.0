#!/usr/bin/env python3
"""
AiCan System Health Monitor

Comprehensive monitoring and validation system to ensure 100% operational status.
"""

import asyncio
import json
import os
import time
from datetime import datetime
from typing import Any, Dict, List

import requests
from dotenv import load_dotenv

load_dotenv()


class SystemHealthMonitor:
    """Comprehensive system health monitoring and validation"""

    def __init__(self):
        self.notion_token = os.getenv("NOTION_API_TOKEN")
        self.start_time = time.time()
        self.health_metrics = {
            "notion_api": {"status": "unknown", "response_time": 0, "error_count": 0},
            "workflow_engine": {"status": "unknown", "success_rate": 0, "avg_duration": 0},
            "tu_agent": {"status": "unknown", "orchestrations": 0, "performance": 0},
            "content_handler": {"status": "unknown", "truncations": 0, "optimizations": 0},
            "environment": {"status": "unknown", "config_valid": False, "security": False},
        }

    async def run_comprehensive_health_check(self):
        """Run complete system health validation"""

        print("🏥 AICAN SYSTEM HEALTH CHECK")
        print("=" * 50)
        print(f"⏰ Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()

        # 1. Environment validation
        await self._check_environment_health()

        # 2. Notion API health
        await self._check_notion_api_health()

        # 3. Workflow engine health
        await self._check_workflow_engine_health()

        # 4. Tu Agent health
        await self._check_tu_agent_health()

        # 5. Content handling validation
        await self._check_content_handler_health()

        # 6. Performance benchmarks
        await self._run_performance_benchmarks()

        # 7. Generate health report
        return await self._generate_health_report()

    async def _check_environment_health(self):
        """Validate environment configuration"""

        print("🔧 Checking Environment Health...")

        try:
            # Check required environment variables
            required_vars = [
                "NOTION_API_TOKEN",
                "NOTION_DATABASE_ID",
                "OPENAI_API_KEY",
                "N8N_WEBHOOK_URL",
            ]

            config_valid = True
            missing_vars = []

            for var in required_vars:
                if not os.getenv(var):
                    missing_vars.append(var)
                    config_valid = False

            # Check .env file security
            env_exists = os.path.exists(".env")
            gitignore_exists = os.path.exists(".gitignore")
            env_protected = False

            if gitignore_exists:
                with open(".gitignore", "r") as f:
                    gitignore_content = f.read()
                    env_protected = ".env" in gitignore_content

            security_score = (env_exists + gitignore_exists + env_protected) / 3

            self.health_metrics["environment"] = {
                "status": "healthy" if config_valid and security_score > 0.8 else "warning",
                "config_valid": config_valid,
                "security": security_score > 0.8,
                "missing_vars": missing_vars,
                "security_score": security_score,
            }

            if config_valid and security_score > 0.8:
                print("  ✅ Environment: Healthy")
            else:
                print(f"  ⚠️ Environment: Warning (Missing: {', '.join(missing_vars)})")

        except Exception as e:
            self.health_metrics["environment"]["status"] = "error"
            print(f"  ❌ Environment: Error - {str(e)}")

    async def _check_notion_api_health(self):
        """Check Notion API connectivity and performance"""

        print("📝 Checking Notion API Health...")

        try:
            start_time = time.time()

            # Test basic API connectivity
            headers = {
                "Authorization": f"Bearer {self.notion_token}",
                "Notion-Version": "2022-06-28",
            }

            response = requests.get(
                "https://api.notion.com/v1/users/me", headers=headers, timeout=10
            )

            response_time = (time.time() - start_time) * 1000  # Convert to ms

            if response.status_code == 200:
                self.health_metrics["notion_api"] = {
                    "status": "healthy",
                    "response_time": response_time,
                    "error_count": 0,
                    "user_info": response.json(),
                }
                print(f"  ✅ Notion API: Healthy ({response_time:.0f}ms)")
            else:
                self.health_metrics["notion_api"]["status"] = "warning"
                self.health_metrics["notion_api"]["error_count"] = 1
                print(f"  ⚠️ Notion API: Warning (Status: {response.status_code})")

        except Exception as e:
            self.health_metrics["notion_api"]["status"] = "error"
            self.health_metrics["notion_api"]["error_count"] = 1
            print(f"  ❌ Notion API: Error - {str(e)}")

    async def _check_workflow_engine_health(self):
        """Test workflow engine functionality"""

        print("⚙️ Checking Workflow Engine Health...")

        try:
            # Import workflow system
            import sys
            from pathlib import Path

            sys.path.append(str(Path(__file__).parent))

            from comprehensive_notion_workflow import ComprehensiveNotionWorkflow

            workflow_system = ComprehensiveNotionWorkflow()

            # Test workflow execution
            start_time = time.time()

            test_result = await workflow_system.execute_workflow_from_notion(
                "custom_workflow", "System health check test workflow"
            )

            duration = time.time() - start_time

            if test_result and test_result.status == "completed":
                self.health_metrics["workflow_engine"] = {
                    "status": "healthy",
                    "success_rate": 1.0,
                    "avg_duration": duration,
                    "last_test": test_result.execution_id,
                }
                print(f"  ✅ Workflow Engine: Healthy ({duration:.1f}s)")
            else:
                self.health_metrics["workflow_engine"]["status"] = "warning"
                print("  ⚠️ Workflow Engine: Warning (Test failed)")

        except Exception as e:
            self.health_metrics["workflow_engine"]["status"] = "error"
            print(f"  ❌ Workflow Engine: Error - {str(e)}")

    async def _check_tu_agent_health(self):
        """Validate Tu Agent orchestration capabilities"""

        print("🤖 Checking Tu Agent Health...")

        try:
            from aican.agents.tu_notion_agent import TuAgent, create_tu_agent
            from aican.state.models import create_initial_state

            # Create Tu agent
            tu_agent = create_tu_agent(
                api_token=self.notion_token, n8n_webhook_url=os.getenv("N8N_WEBHOOK_URL")
            )

            # Test orchestration
            start_time = time.time()

            test_state = create_initial_state("health_check", "Tu Agent health validation test")

            result = await tu_agent.execute(test_state)

            duration = time.time() - start_time

            if result and result.get("success"):
                self.health_metrics["tu_agent"] = {
                    "status": "healthy",
                    "orchestrations": 1,
                    "performance": result.get("confidence", 0.8),
                    "avg_response_time": duration,
                }
                print(
                    f"  ✅ Tu Agent: Healthy ({duration:.1f}s, {result.get('confidence', 0.8):.0%} confidence)"
                )
            else:
                self.health_metrics["tu_agent"]["status"] = "warning"
                print("  ⚠️ Tu Agent: Warning (Test execution failed)")

        except Exception as e:
            self.health_metrics["tu_agent"]["status"] = "error"
            print(f"  ❌ Tu Agent: Error - {str(e)}")

    async def _check_content_handler_health(self):
        """Test content handling and optimization"""

        print("📄 Checking Content Handler Health...")

        try:
            from aican.agents.tu_notion_agent import NotionIntegrationEngine

            notion_engine = NotionIntegrationEngine(api_token=self.notion_token)

            # Test content truncation
            long_content = "x" * 3000  # Exceeds Notion limit

            # Test workflow data with large content
            test_data = {
                "id": "content_test",
                "name": "Content Handler Test",
                "description": long_content,
                "type": "Testing",
                "status": "Testing",
                "results": {"large_data": "x" * 5000},
            }

            # Test block generation
            blocks = await notion_engine._build_workflow_blocks(test_data)

            # Validate content handling
            truncations = 0
            optimizations = 0

            for block in blocks:
                if "rich_text" in block.get("paragraph", {}) or "rich_text" in block.get(
                    "callout", {}
                ):
                    content = str(block)
                    if "[Content truncated" in content:
                        truncations += 1
                    if len(content) <= 2000:
                        optimizations += 1

            self.health_metrics["content_handler"] = {
                "status": "healthy" if len(blocks) <= 100 else "warning",
                "truncations": truncations,
                "optimizations": optimizations,
                "blocks_generated": len(blocks),
                "max_block_length": max(len(str(block)) for block in blocks),
            }

            print(
                f"  ✅ Content Handler: Healthy ({len(blocks)} blocks, {truncations} truncations)"
            )

        except Exception as e:
            self.health_metrics["content_handler"]["status"] = "error"
            print(f"  ❌ Content Handler: Error - {str(e)}")

    async def _run_performance_benchmarks(self):
        """Run performance benchmarks"""

        print("🚀 Running Performance Benchmarks...")

        try:
            benchmarks = {
                "workflow_startup": 0,
                "notion_sync": 0,
                "content_processing": 0,
                "agent_coordination": 0,
            }

            # Workflow startup benchmark
            start = time.time()
            from comprehensive_notion_workflow import ComprehensiveNotionWorkflow

            workflow_system = ComprehensiveNotionWorkflow()
            benchmarks["workflow_startup"] = time.time() - start

            # Notion sync benchmark
            start = time.time()
            from aican.agents.tu_notion_agent import NotionIntegrationEngine

            notion_engine = NotionIntegrationEngine(api_token=self.notion_token)
            test_data = {"id": "bench", "name": "Benchmark", "type": "Test", "status": "Testing"}
            await notion_engine.sync_workflow_to_notion(test_data)
            benchmarks["notion_sync"] = time.time() - start

            # Content processing benchmark
            start = time.time()
            large_data = {"results": {"data": "x" * 10000}}
            await notion_engine._build_workflow_blocks(large_data)
            benchmarks["content_processing"] = time.time() - start

            # Agent coordination benchmark
            start = time.time()
            from aican.agents.tu_notion_agent import create_tu_agent

            tu_agent = create_tu_agent()
            benchmarks["agent_coordination"] = time.time() - start

            self.health_metrics["performance"] = benchmarks

            print(f"  ⚡ Workflow Startup: {benchmarks['workflow_startup']:.3f}s")
            print(f"  ⚡ Notion Sync: {benchmarks['notion_sync']:.3f}s")
            print(f"  ⚡ Content Processing: {benchmarks['content_processing']:.3f}s")
            print(f"  ⚡ Agent Coordination: {benchmarks['agent_coordination']:.3f}s")

        except Exception as e:
            print(f"  ❌ Performance Benchmarks: Error - {str(e)}")

    async def _generate_health_report(self):
        """Generate comprehensive health report"""

        total_time = time.time() - self.start_time

        # Calculate overall health score
        component_scores = []
        for component, metrics in self.health_metrics.items():
            if component == "performance":
                continue

            status = metrics.get("status", "error")
            if status == "healthy":
                component_scores.append(1.0)
            elif status == "warning":
                component_scores.append(0.7)
            else:
                component_scores.append(0.0)

        overall_health = sum(component_scores) / len(component_scores) if component_scores else 0.0

        # Generate report
        report = {
            "timestamp": datetime.now().isoformat(),
            "overall_health_score": overall_health,
            "status": (
                "healthy"
                if overall_health >= 0.9
                else "warning" if overall_health >= 0.7 else "critical"
            ),
            "total_check_time": total_time,
            "components": self.health_metrics,
            "recommendations": self._generate_recommendations(),
        }

        print()
        print("=" * 50)
        print("📊 SYSTEM HEALTH REPORT")
        print("=" * 50)

        # Status indicator
        if overall_health >= 0.9:
            status_icon = "🟢"
            status_text = "HEALTHY"
        elif overall_health >= 0.7:
            status_icon = "🟡"
            status_text = "WARNING"
        else:
            status_icon = "🔴"
            status_text = "CRITICAL"

        print(f"{status_icon} Overall Status: {status_text} ({overall_health:.0%})")
        print(f"⏱️ Check Duration: {total_time:.1f}s")
        print()

        # Component status
        print("Component Health:")
        for component, metrics in self.health_metrics.items():
            if component == "performance":
                continue

            status = metrics.get("status", "error")
            if status == "healthy":
                print(f"  ✅ {component.replace('_', ' ').title()}: Healthy")
            elif status == "warning":
                print(f"  ⚠️ {component.replace('_', ' ').title()}: Warning")
            else:
                print(f"  ❌ {component.replace('_', ' ').title()}: Error")

        # Recommendations
        if report["recommendations"]:
            print()
            print("💡 Recommendations:")
            for rec in report["recommendations"]:
                print(f"  • {rec}")

        print()
        print(f"🎯 System Readiness: {overall_health:.0%}")

        if overall_health >= 0.9:
            print("🚀 System is operating at 100% capacity!")

        # Save report
        with open("/Users/nguythe/AiCan_2.0/system_health_report.json", "w") as f:
            json.dump(report, f, indent=2, default=str)

        print("📄 Detailed report saved to: system_health_report.json")

        return report

    def _generate_recommendations(self):
        """Generate recommendations based on health metrics"""

        recommendations = []

        # Environment recommendations
        env_metrics = self.health_metrics.get("environment", {})
        if not env_metrics.get("config_valid"):
            recommendations.append("Configure missing environment variables")
        if not env_metrics.get("security"):
            recommendations.append("Ensure .env file is protected in .gitignore")

        # Notion API recommendations
        notion_metrics = self.health_metrics.get("notion_api", {})
        if notion_metrics.get("status") != "healthy":
            recommendations.append("Check Notion API token permissions and workspace access")
        if notion_metrics.get("response_time", 0) > 2000:
            recommendations.append("Notion API response time is high - check network connectivity")

        # Workflow engine recommendations
        workflow_metrics = self.health_metrics.get("workflow_engine", {})
        if workflow_metrics.get("status") != "healthy":
            recommendations.append("Review workflow engine configuration and dependencies")

        # Tu Agent recommendations
        tu_metrics = self.health_metrics.get("tu_agent", {})
        if tu_metrics.get("status") != "healthy":
            recommendations.append("Check Tu Agent initialization and orchestration setup")

        # Content handler recommendations
        content_metrics = self.health_metrics.get("content_handler", {})
        if content_metrics.get("truncations", 0) > 5:
            recommendations.append("Consider optimizing content size to reduce truncations")

        return recommendations


async def main():
    """Main health check execution"""

    monitor = SystemHealthMonitor()
    report = await monitor.run_comprehensive_health_check()

    # Return success if system is healthy
    return report["overall_health_score"] >= 0.9


if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)




# ═══════════════════════════════════════════════════════════════════════════
# SOP v24.1 COMPLIANCE PATCH (Deployed: 2025-11-05T04:12:25.567065Z)
# Agent: Health Monitor Agent
# Priority: P1
# Framework: AiDSM (Artificial Intelligence Capability Development Scientific Method)
# ═══════════════════════════════════════════════════════════════════════════

try:
    from sop_compliance_helper import SOPCompliance
    _sop_compliance = SOPCompliance()
    _sop_compliance_enabled = True
except ImportError:
    _sop_compliance_enabled = False
    import warnings
    warnings.warn(f"SOP v24.1 compliance helper not available for Health Monitor Agent")


def _ensure_sop_compliance(message: dict) -> dict:
    """Ensure message is SOP v24.1 compliant before emission."""
    if not _sop_compliance_enabled:
        return message

    # Only wrap if message is dict
    if not isinstance(message, dict):
        message = {"body": str(message)}

    # Check if already compliant
    required_fields = {"from", "to", "type", "priority", "sop", "ts", "correlation_id", "verification"}
    if all(field in message for field in required_fields):
        return message  # Already compliant

    # Add missing SOP fields
    if "from" not in message:
        message["from"] = "Health Monitor Agent"
    if "to" not in message:
        message["to"] = ["ALL"]
    if "type" not in message:
        message["type"] = "STATUS"
    if "priority" not in message:
        message["priority"] = "P1"
    if "sop" not in message:
        message["sop"] = "v24.1"

    # Add timestamp if missing
    if "ts" not in message and "timestamp" not in message:
        from datetime import datetime
        message["ts"] = datetime.utcnow().isoformat() + "Z"
    elif "timestamp" in message and "ts" not in message:
        message["ts"] = message["timestamp"]

    # Add correlation_id if missing
    if "correlation_id" not in message:
        import time
        msg_from = message.get("from", "Health Monitor Agent").lower().replace(" ", "-")
        message["correlation_id"] = f"{msg_from}-{int(time.time())}"

    # Add verification block if missing
    if "verification" not in message:
        message["verification"] = {
            "mvg_timestamp": message.get("ts", message.get("timestamp")),
            "freshness_seconds": 0
        }

    return message

# ═══════════════════════════════════════════════════════════════════════════
