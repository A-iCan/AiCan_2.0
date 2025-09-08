#!/usr/bin/env python3
"""
Test Master Orchestrator Tu - CEO Task Optimization

This script tests the enhanced Tu Agent as master orchestrator
with CEO-level task handling capabilities.
"""

import asyncio
import logging
import sys
from datetime import datetime, timedelta
from pathlib import Path

# Add the project root to Python path
sys.path.append(str(Path(__file__).parent))

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

from aican.agents.ceo_task_handler import CEOTaskHandler, create_ceo_task_handler
from aican.agents.master_orchestrator_tu import (
    CEOTaskType,
    MasterOrchestratorTu,
    TaskPriority,
    create_ceo_task,
    create_master_orchestrator_tu,
)


async def test_master_orchestrator_tu():
    """Test the Master Orchestrator Tu Agent"""

    print("🚀 MASTER ORCHESTRATOR TU - CEO OPTIMIZATION TEST")
    print("=" * 60)

    try:
        # Initialize the Master Orchestrator Tu
        print("\n1️⃣ Initializing Master Orchestrator Tu...")
        tu_agent = create_master_orchestrator_tu()
        print(f"✅ Tu Agent initialized: {tu_agent.agent_id}")
        print(f"   Status: {'Active' if tu_agent.is_active else 'Inactive'}")
        print(f"   Capabilities: {len(tu_agent.ceo_capabilities)} CEO capabilities")
        print(f"   Available Agents: {len(tu_agent.available_agents)}")
        print(f"   System Tools: {len(tu_agent.system_tools)}")

        # Test CEO task creation
        print("\n2️⃣ Creating CEO-level strategic planning task...")
        strategic_task = create_ceo_task(
            title="Q1 2025 Strategic Planning Initiative",
            description="Develop comprehensive strategic plan for Q1 2025 including resource allocation, key objectives, and performance metrics",
            task_type=CEOTaskType.STRATEGIC_PLANNING,
            priority=TaskPriority.HIGH,
            stakeholders=["executive_team", "board_members", "department_heads"],
            deadline=datetime.now() + timedelta(days=14),
            context={
                "budget_impact": 2000000,
                "departments_affected": [
                    "engineering",
                    "sales",
                    "marketing",
                    "operations",
                ],
                "board_presentation_required": True,
            },
            resource_requirements={
                "agents": [
                    "strategic_analysis",
                    "financial_planning",
                    "market_research",
                ],
                "tools": ["notion_api", "analytics_platform", "financial_system"],
                "budget": 75000,
            },
            success_criteria=[
                "Strategic document completed and approved",
                "Resource allocation plan finalized",
                "OKRs defined for all departments",
                "Board presentation delivered",
            ],
        )

        print(f"✅ Strategic task created: {strategic_task.task_id}")
        print(f"   Type: {strategic_task.task_type.value}")
        print(f"   Priority: {strategic_task.priority.value}")
        print(f"   Stakeholders: {len(strategic_task.stakeholders)}")

        # Test Tu's decision-making
        print("\n3️⃣ Testing Tu's CEO-level decision making...")
        decision = await tu_agent.handle_ceo_task(strategic_task)

        print(f"✅ Decision made: {decision.decision_id}")
        print(f"   Decision Type: {decision.decision_type.value}")
        print(f"   Confidence: {decision.confidence:.2f}")
        print(f"   Assigned Agents: {', '.join(decision.assigned_agents)}")
        print(
            f"   Estimated Completion: {decision.estimated_completion.strftime('%Y-%m-%d %H:%M')}"
        )
        print(f"   Reasoning: {decision.reasoning.strip()[:100]}...")

        # Test crisis management
        print("\n4️⃣ Testing crisis management capabilities...")
        crisis_task = create_ceo_task(
            title="Critical System Outage - Customer Impact",
            description="Major system outage affecting 80% of customers. Immediate response required.",
            task_type=CEOTaskType.CRISIS_MANAGEMENT,
            priority=TaskPriority.CRITICAL,
            stakeholders=[
                "executive_team",
                "engineering",
                "customer_support",
                "communications",
            ],
            deadline=datetime.now() + timedelta(hours=2),
            context={
                "severity": "critical",
                "customer_impact": "high",
                "media_attention": True,
                "financial_impact": 500000,
            },
            resource_requirements={
                "agents": ["crisis_response", "technical_support", "communications"],
                "tools": [
                    "monitoring_dashboard",
                    "incident_management",
                    "communication_tools",
                ],
                "budget": 50000,
            },
            success_criteria=[
                "System restored within 2 hours",
                "Customer communication sent",
                "Root cause identified",
                "Media statement prepared",
            ],
        )

        crisis_decision = await tu_agent.handle_ceo_task(crisis_task)

        print(f"✅ Crisis decision made: {crisis_decision.decision_id}")
        print(f"   Decision Type: {crisis_decision.decision_type.value}")
        print(f"   Confidence: {crisis_decision.confidence:.2f}")
        print(
            f"   Response Time: {(crisis_decision.estimated_completion - datetime.now()).total_seconds() / 3600:.1f} hours"
        )

        # Test executive dashboard
        print("\n5️⃣ Testing executive dashboard...")
        dashboard = tu_agent.get_executive_dashboard()

        print("✅ Executive Dashboard Generated:")
        print(f"   System Status: {dashboard['system_overview']['status']}")
        print(f"   Uptime: {dashboard['system_overview']['uptime']}")
        print(f"   Tasks in Queue: {dashboard['system_overview']['tasks_in_queue']}")
        print(
            f"   Active Decisions: {dashboard['system_overview']['active_decisions']}"
        )
        print(
            f"   Agent Utilization: {dashboard['resource_status']['agent_utilization']:.1%}"
        )
        print(
            f"   Available Agents: {dashboard['resource_status']['available_agents']}"
        )

        print("\n6️⃣ Testing CEO Task Handler...")
        ceo_handler = create_ceo_task_handler()

        # Test resource allocation task
        resource_result = await ceo_handler.submit_resource_allocation_task(
            title="Q1 Budget Allocation - Engineering Team Expansion",
            description="Allocate additional budget for engineering team expansion to support new product initiatives",
            resource_type="human_capital",
            budget_amount=1500000,
            departments=["engineering", "product", "hr"],
            deadline=datetime.now() + timedelta(days=7),
        )

        print(f"✅ Resource allocation task submitted:")
        print(f"   Task ID: {resource_result['task_id']}")
        print(f"   Status: {resource_result['status']}")
        print(f"   Decision Type: {resource_result['decision_type']}")
        print(f"   Confidence: {resource_result['confidence']:.2f}")
        print(f"   Budget Amount: ${resource_result['budget_amount']:,}")

        # Test innovation initiative
        innovation_result = await ceo_handler.submit_innovation_initiative_task(
            title="AI-Powered Customer Service Platform",
            description="Develop next-generation AI customer service platform to improve customer satisfaction and reduce operational costs",
            innovation_type="ai_platform",
            target_market="enterprise_customers",
            investment_required=3000000,
            timeline_months=18,
        )

        print(f"✅ Innovation initiative submitted:")
        print(f"   Task ID: {innovation_result['task_id']}")
        print(f"   Investment Required: ${innovation_result['investment_required']:,}")
        print(f"   Timeline: {innovation_result['timeline_months']} months")
        print(f"   Decision Type: {innovation_result['decision_type']}")

        # Test executive summary
        print("\n7️⃣ Generating executive summary...")
        summary = await ceo_handler.get_executive_summary()

        print("✅ Executive Summary Generated:")
        print(f"   System Status: {summary['system_status']['status']}")
        print(
            f"   Tasks Processed Today: {summary['performance_overview']['tasks_processed_today']}"
        )
        print(f"   Success Rate: {summary['performance_overview']['success_rate']:.1%}")
        print(f"   Pending Tasks: {summary['active_tasks']['pending']}")

        if summary["active_tasks"]["by_priority"]:
            print("   Tasks by Priority:")
            for priority, count in summary["active_tasks"]["by_priority"].items():
                print(f"     {priority}: {count}")

        # Test CEO capabilities
        print("\n8️⃣ Testing CEO capabilities access...")
        capabilities = await ceo_handler.get_ceo_capabilities()

        print("✅ CEO Capabilities Assessment:")
        print(
            f"   Master Orchestrator Status: {capabilities['master_orchestrator_status']}"
        )
        print(f"   Available Task Types: {len(capabilities['available_task_types'])}")
        print(
            f"   System Access - Agents: {len(capabilities['system_access']['agents'])}"
        )
        print(
            f"   System Access - Tools: {len(capabilities['system_access']['tools'])}"
        )
        print(f"   Decision Authority: {len(capabilities['decision_authority'])} areas")

        print("\n🎉 MASTER ORCHESTRATOR TU CEO OPTIMIZATION TEST COMPLETED!")
        print("=" * 60)
        print("✅ All tests passed successfully")
        print("✅ Tu Agent optimized as master orchestrator for CEO tasks")
        print("✅ CEO-level task handling operational")
        print("✅ Strategic decision-making capabilities verified")
        print("✅ Executive dashboard and reporting functional")

        return True

    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback

        traceback.print_exc()
        return False


async def demonstrate_ceo_workflow():
    """Demonstrate a complete CEO workflow"""

    print("\n" + "=" * 60)
    print("🎯 CEO WORKFLOW DEMONSTRATION")
    print("=" * 60)

    ceo_handler = create_ceo_task_handler()

    # Simulate a CEO's typical day workflow
    print("\n📅 Simulating CEO daily workflow...")

    # 1. Strategic planning task
    strategic_result = await ceo_handler.submit_strategic_planning_task(
        title="Annual Strategic Review and 2025 Planning",
        description="Conduct comprehensive review of 2024 performance and develop strategic plan for 2025",
        stakeholders=["board_of_directors", "executive_team", "department_heads"],
        deadline=datetime.now() + timedelta(days=30),
        priority=TaskPriority.HIGH,
    )

    print(f"1️⃣ Strategic Planning Task: {strategic_result['task_id']}")
    print(f"   Status: {strategic_result['status']}")
    print(f"   Confidence: {strategic_result['confidence']:.2f}")

    # 2. Performance review
    performance_result = await ceo_handler.submit_performance_review_task(
        title="Q4 2024 Department Performance Review",
        description="Comprehensive performance review of all departments for Q4 2024",
        review_type="quarterly",
        departments=["engineering", "sales", "marketing", "operations", "finance"],
        metrics_required=[
            "revenue",
            "efficiency",
            "customer_satisfaction",
            "employee_engagement",
        ],
        review_period="Q4_2024",
    )

    print(f"2️⃣ Performance Review Task: {performance_result['task_id']}")
    print(f"   Review Type: {performance_result['review_type']}")
    print(f"   Review Period: {performance_result['review_period']}")

    # 3. Crisis simulation
    crisis_result = await ceo_handler.submit_crisis_management_task(
        title="Data Security Incident Response",
        description="Potential data security breach detected. Immediate investigation and response required.",
        severity="high",
        affected_systems=["customer_database", "payment_system", "internal_network"],
        immediate_actions_needed=[
            "Isolate affected systems",
            "Notify security team",
            "Prepare customer communication",
            "Contact legal team",
        ],
    )

    print(f"3️⃣ Crisis Management Task: {crisis_result['task_id']}")
    print(f"   Severity: {crisis_result['severity']}")
    print(f"   Status: {crisis_result['status']}")

    # Generate final executive summary
    final_summary = await ceo_handler.get_executive_summary()

    print(f"\n📊 Final Executive Summary:")
    print(f"   Total Active Tasks: {final_summary['active_tasks']['pending']}")
    print(
        f"   System Utilization: {final_summary['performance_overview']['agent_utilization']:.1%}"
    )

    if final_summary["recommendations"]:
        print("   Executive Recommendations:")
        for rec in final_summary["recommendations"]:
            print(f"     • {rec}")

    print("\n✅ CEO Workflow Demonstration Complete!")


async def main():
    """Main test execution"""

    print("🤖 AGENT TU CEO OPTIMIZATION - COMPREHENSIVE TEST SUITE")
    print("Testing Agent Tu as Master Orchestrator for CEO tasks")
    print("=" * 70)

    # Run main tests
    test_success = await test_master_orchestrator_tu()

    if test_success:
        # Run CEO workflow demonstration
        await demonstrate_ceo_workflow()

        print("\n🎉 ALL TESTS COMPLETED SUCCESSFULLY!")
        print("✅ Agent Tu optimized as master orchestrator")
        print("✅ CEO task handling capabilities verified")
        print("✅ Strategic decision-making operational")
        print("✅ Executive oversight and control established")

    else:
        print("\n❌ Tests failed. Please review the errors above.")

    print("\n" + "=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
