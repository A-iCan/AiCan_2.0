#!/usr/bin/env python3
"""Test script for n8n integration with AiCan"""

import asyncio
import json
from datetime import datetime
from typing import Any, Dict

from aican.agents.n8n_automation_agent import N8nAutomationAgent
from aican.state.models import AiCanAgentState, Task, TaskPriority, TaskStatus


async def test_n8n_workflow_creation():
    """Test creating an n8n workflow using the automation agent"""

    print("🧪 Testing n8n Automation Agent...")

    # Initialize the agent
    agent = N8nAutomationAgent()

    # Create test state
    state = AiCanAgentState(
        task_id="test_n8n_001",
        current_step="workflow_creation",
        accumulated_data={},
        decisions_made=[],
        next_steps=["create_workflow"],
        artifacts={},
        confidence_scores={},
        error_log=[],
        metadata={"test": True},
        workflow_id="test_workflow_001",
    )

    # Test different workflow types
    test_cases = [
        {
            "description": "Create a data sync workflow between Notion and AiCan that runs every hour",
            "expected_type": "data_sync",
        },
        {
            "description": "Set up an AI orchestration workflow with Claude integration for processing requests",
            "expected_type": "ai_orchestration",
        },
        {
            "description": "Build a webhook-triggered workflow that notifies Tu Agent on critical events",
            "expected_type": "event_driven",
        },
    ]

    results = []

    for i, test_case in enumerate(test_cases):
        print(f"\n📋 Test Case {i+1}: {test_case['description']}")

        # Create task
        task = Task(
            id=f"task_{i+1}",
            description=test_case["description"],
            status=TaskStatus.IN_PROGRESS,
            priority=TaskPriority.HIGH,
            created_at=datetime.now(),
            assigned_to="n8n_automation",
        )

        # Update state with task
        state["tasks"] = [task]

        # Execute agent
        try:
            result = await agent.execute(state)

            if result["success"]:
                print(f"✅ Workflow created successfully!")
                print(f"   - Type: {result['workflow'].type.value}")
                print(f"   - Nodes: {len(result['workflow'].nodes)}")
                print(f"   - Deployment: {result['deployment']['deployment_type']}")
                print(f"   - Cost: ${result['metrics'].cost_estimate:.3f}/execution")

                # Save workflow export
                workflow_file = f"n8n-deployment/workflows/generated_{test_case['expected_type']}.json"
                with open(workflow_file, "w") as f:
                    json.dump(
                        result["artifact"].content["workflow_export"], f, indent=2
                    )
                print(f"   - Exported to: {workflow_file}")

                results.append(
                    {
                        "test": test_case["description"],
                        "success": True,
                        "workflow_id": result["workflow"].id,
                        "metrics": result["metrics"],
                    }
                )
            else:
                print(f"❌ Workflow creation failed")
                results.append(
                    {
                        "test": test_case["description"],
                        "success": False,
                        "error": "Creation failed",
                    }
                )

        except Exception as e:
            print(f"❌ Error: {str(e)}")
            results.append(
                {"test": test_case["description"], "success": False, "error": str(e)}
            )

    # Summary
    print("\n📊 Test Summary:")
    print(f"Total tests: {len(results)}")
    print(f"Successful: {sum(1 for r in results if r['success'])}")
    print(f"Failed: {sum(1 for r in results if not r['success'])}")

    # Display recommendations
    if results:
        print("\n💡 Recommendations:")
        for rec in await agent._generate_recommendations(state):
            print(f"   - {rec}")

    return results


async def test_n8n_deployment_config():
    """Test deployment configuration generation"""

    print("\n🚀 Testing Deployment Configuration...")

    agent = N8nAutomationAgent()

    # Test deployment configuration
    from aican.agents.n8n_automation_agent import (
        N8nNode,
        N8nWorkflow,
        NodeType,
        WorkflowType,
    )

    workflow = N8nWorkflow(
        id="test_deploy",
        name="Test Deployment Workflow",
        type=WorkflowType.AI_ORCHESTRATION,
        nodes=[
            N8nNode(
                id="webhook",
                type=NodeType.WEBHOOK,
                name="Webhook",
                parameters={"path": "test"},
                position=(100, 100),
            ),
            N8nNode(
                id="claude",
                type=NodeType.CLAUDE_AI,
                name="Claude AI",
                parameters={"model": "claude-3-opus"},
                position=(300, 100),
            ),
        ],
        active=True,
    )

    deployment = await agent._generate_deployment_config(workflow, {})

    print("✅ Deployment configuration generated:")
    print(f"   - Type: {deployment['deployment_type']}")
    print(f"   - Docker Compose: {'✓' if 'docker_compose' in deployment else '✗'}")
    print(f"   - Nginx Config: {'✓' if 'nginx_config' in deployment else '✗'}")
    print(f"   - Backup Strategy: {'✓' if 'backup_strategy' in deployment else '✗'}")

    # Save deployment files
    with open("n8n-deployment/docker-compose.generated.yml", "w") as f:
        f.write(deployment["docker_compose"])

    with open("n8n-deployment/config/nginx.generated.conf", "w") as f:
        f.write(deployment["nginx_config"])

    print("\n📁 Deployment files saved to n8n-deployment/")


async def main():
    """Run all tests"""

    print("=" * 50)
    print("n8n Integration Test Suite")
    print("=" * 50)

    # Run workflow creation tests
    workflow_results = await test_n8n_workflow_creation()

    # Run deployment configuration tests
    await test_n8n_deployment_config()

    print("\n✨ All tests completed!")
    print("\n📌 Next steps:")
    print("1. Review generated workflows in n8n-deployment/workflows/")
    print("2. Install Docker and run ./deploy.sh")
    print("3. Import workflows into n8n UI")
    print("4. Configure credentials for integrations")
    print("5. Test webhook endpoints")


if __name__ == "__main__":
    asyncio.run(main())
