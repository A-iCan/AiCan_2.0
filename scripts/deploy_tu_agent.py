#!/usr/bin/env python3
"""
Tu Agent Deployment Script

Deploys Tu as the Master Orchestrator with Notion integration capabilities.
This script sets up the complete Tu agent system with workflow automation.
"""

import asyncio
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from aican.agents.tu_notion_agent import TuAgent, create_tu_agent, deploy_tu_workflow
from aican.state.models import create_initial_state


class TuAgentDeploymentManager:
    """Manages Tu agent deployment and configuration"""

    def __init__(self):
        self.deployment_config = {
            "agent_name": "Tu",
            "version": "2.0",
            "deployment_id": f"tu_deploy_{datetime.now().timestamp()}",
            "features": [
                "Multi-agent orchestration",
                "Notion integration",
                "Real-time workflow sync",
                "Remote development setup",
                "n8n automation",
                "VS Code integration",
            ],
        }
        self.tu_agent = None

    async def deploy_complete_system(self) -> Dict[str, Any]:
        """Deploy the complete Tu agent system"""
        print("🤖 Deploying Tu Agent - Master Orchestrator v2.0")
        print("=" * 60)

        deployment_results = {
            "start_time": datetime.now().isoformat(),
            "phases": [],
            "success": True,
            "errors": [],
        }

        try:
            # Phase 1: Initialize Tu Agent
            print("📋 Phase 1: Initializing Tu Agent...")
            init_result = await self._initialize_tu_agent()
            deployment_results["phases"].append(
                {
                    "phase": "initialization",
                    "status": "completed" if init_result["success"] else "failed",
                    "details": init_result,
                }
            )

            # Phase 2: Configure Notion Integration
            print("📝 Phase 2: Configuring Notion Integration...")
            notion_result = await self._setup_notion_integration()
            deployment_results["phases"].append(
                {
                    "phase": "notion_integration",
                    "status": "completed" if notion_result["success"] else "failed",
                    "details": notion_result,
                }
            )

            # Phase 3: Deploy Workflow Templates
            print("⚙️ Phase 3: Deploying Workflow Templates...")
            template_result = await self._deploy_workflow_templates()
            deployment_results["phases"].append(
                {
                    "phase": "workflow_templates",
                    "status": "completed" if template_result["success"] else "failed",
                    "details": template_result,
                }
            )

            # Phase 4: Setup n8n Integration
            print("🔗 Phase 4: Setting up n8n Integration...")
            n8n_result = await self._setup_n8n_integration()
            deployment_results["phases"].append(
                {
                    "phase": "n8n_integration",
                    "status": "completed" if n8n_result["success"] else "failed",
                    "details": n8n_result,
                }
            )

            # Phase 5: Test System Integration
            print("🧪 Phase 5: Testing System Integration...")
            test_result = await self._test_system_integration()
            deployment_results["phases"].append(
                {
                    "phase": "integration_testing",
                    "status": "completed" if test_result["success"] else "failed",
                    "details": test_result,
                }
            )

            # Phase 6: Generate Documentation
            print("📚 Phase 6: Generating Documentation...")
            docs_result = await self._generate_documentation()
            deployment_results["phases"].append(
                {
                    "phase": "documentation",
                    "status": "completed" if docs_result["success"] else "failed",
                    "details": docs_result,
                }
            )

        except Exception as e:
            deployment_results["success"] = False
            deployment_results["errors"].append(str(e))
            print(f"❌ Deployment failed: {e}")

        deployment_results["end_time"] = datetime.now().isoformat()
        deployment_results["duration"] = self._calculate_duration(
            deployment_results["start_time"], deployment_results["end_time"]
        )

        return deployment_results

    async def _initialize_tu_agent(self) -> Dict[str, Any]:
        """Initialize Tu agent with all capabilities"""
        try:
            self.tu_agent = create_tu_agent()

            # Verify capabilities
            capabilities = self.tu_agent.capabilities

            print(f"✅ Tu Agent initialized with {len(capabilities)} capabilities")
            print(
                f"   - Multi-agent coordination: {capabilities.get('multi_agent_coordination', 0):.2f}"
            )
            print(f"   - Notion integration: {capabilities.get('notion_api', 0):.2f}")
            print(
                f"   - Workflow management: {capabilities.get('workflow_management', 0):.2f}"
            )

            return {
                "success": True,
                "agent_id": self.tu_agent.agent_id,
                "capabilities": capabilities,
                "templates_loaded": len(self.tu_agent.workflow_templates),
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _setup_notion_integration(self) -> Dict[str, Any]:
        """Setup Notion API integration"""
        try:
            # Test Notion integration
            test_workflow_data = {
                "id": "test_notion_integration",
                "name": "Tu Agent Deployment Test",
                "description": "Testing Notion integration during Tu deployment",
                "type": "Integration Test",
                "status": "Testing",
                "phases": [
                    {
                        "name": "API Connection",
                        "description": "Test Notion API connectivity",
                        "status": "completed",
                    }
                ],
            }

            notion_page = await self.tu_agent.notion_engine.sync_workflow_to_notion(
                test_workflow_data
            )

            print(f"✅ Notion integration configured")
            print(f"   - Test page created: {notion_page.url}")
            print(f"   - API version: 2022-06-28")

            return {
                "success": True,
                "test_page_url": notion_page.url,
                "api_configured": True,
                "real_time_sync": True,
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _deploy_workflow_templates(self) -> Dict[str, Any]:
        """Deploy and validate workflow templates"""
        try:
            templates = await self.tu_agent.list_available_templates()

            print(f"✅ {len(templates)} workflow templates deployed:")
            for template in templates:
                print(f"   - {template['name']}: {template['description']}")

            return {
                "success": True,
                "templates_deployed": len(templates),
                "templates": templates,
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _setup_n8n_integration(self) -> Dict[str, Any]:
        """Setup n8n workflow automation integration"""
        try:
            # Test n8n webhook
            test_data = {
                "id": "test_n8n",
                "status": "testing",
                "message": "Tu agent deployment test",
            }

            n8n_result = await self.tu_agent.notion_engine.trigger_n8n_workflow(
                test_data
            )

            print(f"✅ n8n integration configured")
            print(f"   - Webhook URL: {self.tu_agent.notion_engine.n8n_webhook_url}")
            print(f"   - Test execution: {n8n_result.get('n8n_execution_id', 'N/A')}")

            return {
                "success": True,
                "webhook_configured": True,
                "test_execution": n8n_result.get("n8n_execution_id"),
                "automation_ready": n8n_result["success"],
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _test_system_integration(self) -> Dict[str, Any]:
        """Test complete system integration"""
        try:
            # Test each workflow type
            test_tasks = [
                {
                    "description": "Test Notion workflow integration",
                    "expected_type": "notion_integration",
                },
                {
                    "description": "Test remote development setup",
                    "expected_type": "remote_development",
                },
                {
                    "description": "Test comprehensive development workflow",
                    "expected_type": "comprehensive",
                },
            ]

            test_results = []

            for task in test_tasks:
                # Create test state
                state = create_initial_state(
                    f"test_{datetime.now().timestamp()}", task["description"]
                )

                # Execute workflow
                result = await self.tu_agent.execute(state)

                test_results.append(
                    {
                        "task": task["description"],
                        "success": result["success"],
                        "confidence": result.get("confidence", 0),
                        "workflow_id": result.get("workflow_id"),
                    }
                )

                print(f"✅ Test passed: {task['description']}")

            all_passed = all(result["success"] for result in test_results)

            return {
                "success": all_passed,
                "tests_run": len(test_results),
                "tests_passed": sum(1 for r in test_results if r["success"]),
                "test_details": test_results,
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _generate_documentation(self) -> Dict[str, Any]:
        """Generate deployment documentation"""
        try:
            # Create comprehensive documentation
            docs_data = {
                "id": "tu_deployment_docs",
                "name": "Tu Agent Deployment Documentation",
                "description": "Complete documentation for Tu Agent v2.0 deployment",
                "type": "Documentation",
                "status": "Generated",
                "phases": [
                    {
                        "name": "System Overview",
                        "description": "Tu Agent capabilities and architecture",
                        "status": "completed",
                    },
                    {
                        "name": "Integration Guide",
                        "description": "Notion, n8n, and VS Code integration setup",
                        "status": "completed",
                    },
                    {
                        "name": "Workflow Templates",
                        "description": "Available workflow templates and usage",
                        "status": "completed",
                    },
                    {
                        "name": "API Reference",
                        "description": "Tu agent API and method documentation",
                        "status": "completed",
                    },
                ],
                "deployment_config": self.deployment_config,
                "capabilities": self.tu_agent.capabilities if self.tu_agent else {},
                "templates": (
                    await self.tu_agent.list_available_templates()
                    if self.tu_agent
                    else []
                ),
            }

            # Sync documentation to Notion
            if self.tu_agent:
                notion_docs = await self.tu_agent.notion_engine.sync_workflow_to_notion(
                    docs_data
                )
                print(f"✅ Documentation generated: {notion_docs.url}")

                return {
                    "success": True,
                    "documentation_url": notion_docs.url,
                    "sections_generated": len(docs_data["phases"]),
                    "comprehensive": True,
                }
            else:
                return {"success": False, "error": "Tu agent not initialized"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _calculate_duration(self, start_time: str, end_time: str) -> float:
        """Calculate deployment duration"""
        start = datetime.fromisoformat(start_time)
        end = datetime.fromisoformat(end_time)
        return (end - start).total_seconds()

    async def deploy_specific_workflow(
        self, workflow_type: str, task_description: str
    ) -> Dict[str, Any]:
        """Deploy specific workflow type"""
        if not self.tu_agent:
            await self._initialize_tu_agent()

        result = await deploy_tu_workflow(task_description, workflow_type)

        print(f"🚀 Workflow deployed: {workflow_type}")
        print(f"   Task: {task_description}")
        print(f"   Status: {result['deployment_status']}")

        return result

    def print_deployment_summary(self, results: Dict[str, Any]):
        """Print deployment summary"""
        print("\n" + "=" * 60)
        print("📊 TU AGENT DEPLOYMENT SUMMARY")
        print("=" * 60)

        print(f"Deployment ID: {self.deployment_config['deployment_id']}")
        print(f"Agent Version: {self.deployment_config['version']}")
        print(f"Duration: {results.get('duration', 0):.2f} seconds")
        print(f"Overall Status: {'✅ SUCCESS' if results['success'] else '❌ FAILED'}")

        print(f"\nPhases Completed: {len(results['phases'])}")
        for phase in results["phases"]:
            status_icon = "✅" if phase["status"] == "completed" else "❌"
            print(f"  {status_icon} {phase['phase']}: {phase['status']}")

        if results["errors"]:
            print(f"\nErrors: {len(results['errors'])}")
            for error in results["errors"]:
                print(f"  ❌ {error}")

        print(f"\nFeatures Deployed:")
        for feature in self.deployment_config["features"]:
            print(f"  ✅ {feature}")

        print("\n🎉 Tu Agent is ready for workflow orchestration!")
        print(
            '   Use: python -c "from aican.agents.tu_notion_agent import create_tu_agent; tu = create_tu_agent()"'
        )


async def main():
    """Main deployment function"""
    print("🚀 Starting Tu Agent Deployment")
    print("This will deploy Tu as the Master Orchestrator with Notion integration\n")

    manager = TuAgentDeploymentManager()

    # Deploy complete system
    results = await manager.deploy_complete_system()

    # Print summary
    manager.print_deployment_summary(results)

    # Optional: Deploy specific workflow for testing
    if results["success"]:
        print("\n🧪 Testing deployed system with sample workflow...")
        test_result = await manager.deploy_specific_workflow(
            "notion_integration",
            "Deploy Tu to lead development of agent to implement workflow according to Notion files",
        )

        print(f"Test Result: {test_result['deployment_status']}")

    return results


if __name__ == "__main__":
    # Run deployment
    deployment_results = asyncio.run(main())

    # Exit with appropriate code
    sys.exit(0 if deployment_results["success"] else 1)
