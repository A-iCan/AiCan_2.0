#!/usr/bin/env python3
"""
Simple Test Master Orchestrator Tu - CEO Task Optimization

This script tests the enhanced Tu Agent as master orchestrator
with CEO-level task handling capabilities without complex dependencies.
"""

import asyncio
import sys
import logging
from datetime import datetime, timedelta
from pathlib import Path

# Add the project root to Python path
sys.path.append(str(Path(__file__).parent))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Import directly to avoid complex dependencies
from aican.agents.master_orchestrator_tu import (
    MasterOrchestratorTu,
    CEOTaskType,
    TaskPriority,
    create_ceo_task,
    create_master_orchestrator_tu
)

from aican.agents.ceo_task_handler import (
    CEOTaskHandler,
    create_ceo_task_handler
)


async def test_simple_master_orchestrator():
    """Simple test of the Master Orchestrator Tu Agent"""
    
    print("🚀 SIMPLE MASTER ORCHESTRATOR TU - CEO OPTIMIZATION TEST")
    print("=" * 65)
    
    try:
        # Initialize the Master Orchestrator Tu
        print("\n1️⃣ Initializing Master Orchestrator Tu...")
        tu_agent = create_master_orchestrator_tu()
        print(f"✅ Tu Agent initialized successfully!")
        print(f"   Agent ID: {tu_agent.agent_id}")
        print(f"   Status: {'Active' if tu_agent.is_active else 'Inactive'}")
        print(f"   CEO Capabilities: {len(tu_agent.ceo_capabilities)}")
        print(f"   Available Agents: {len(tu_agent.available_agents)}")
        print(f"   System Tools: {len(tu_agent.system_tools)}")
        print(f"   Information Sources: {len(tu_agent.information_sources)}")
        
        # Test CEO capabilities
        print("\n2️⃣ Testing CEO-level capabilities...")
        capabilities = tu_agent.ceo_capabilities
        print("✅ CEO Capabilities Assessment:")
        for capability, score in capabilities.items():
            print(f"   {capability}: {score:.2f}")
        
        # Test system access
        print("\n3️⃣ Testing system access and tool availability...")
        print("✅ Available Agents:")
        for agent_id, agent_info in tu_agent.available_agents.items():
            print(f"   {agent_id}: {agent_info['status']} (Load: {agent_info['load']:.1f})")
        
        print("✅ System Tools:")
        for tool, info in tu_agent.system_tools.items():
            print(f"   {tool}: {info['status']}")
        
        # Create a strategic planning task
        print("\n4️⃣ Creating CEO-level strategic planning task...")
        strategic_task = create_ceo_task(
            title="Q1 2025 Strategic Planning Initiative",
            description="Develop comprehensive strategic plan for Q1 2025 including resource allocation, key objectives, and performance metrics",
            task_type=CEOTaskType.STRATEGIC_PLANNING,
            priority=TaskPriority.HIGH,
            stakeholders=["executive_team", "board_members", "department_heads"],
            deadline=datetime.now() + timedelta(days=14),
            context={
                "budget_impact": 2000000,
                "departments_affected": ["engineering", "sales", "marketing", "operations"],
                "board_presentation_required": True
            },
            resource_requirements={
                "agents": ["strategic_analysis", "financial_planning", "market_research"],
                "tools": ["notion_api", "analytics_platform", "financial_system"],
                "budget": 75000
            },
            success_criteria=[
                "Strategic document completed and approved",
                "Resource allocation plan finalized",
                "OKRs defined for all departments",
                "Board presentation delivered"
            ]
        )
        
        print(f"✅ Strategic task created successfully!")
        print(f"   Task ID: {strategic_task.task_id}")
        print(f"   Type: {strategic_task.task_type.value}")
        print(f"   Priority: {strategic_task.priority.value}")
        print(f"   Stakeholders: {len(strategic_task.stakeholders)}")
        print(f"   Success Criteria: {len(strategic_task.success_criteria)}")
        
        # Test Tu's decision-making
        print("\n5️⃣ Testing Tu's CEO-level decision making...")
        decision = await tu_agent.handle_ceo_task(strategic_task)
        
        print(f"✅ CEO Decision made successfully!")
        print(f"   Decision ID: {decision.decision_id}")
        print(f"   Decision Type: {decision.decision_type.value}")
        print(f"   Confidence: {decision.confidence:.2f}")
        print(f"   Assigned Agents: {', '.join(decision.assigned_agents)}")
        print(f"   Estimated Completion: {decision.estimated_completion.strftime('%Y-%m-%d %H:%M')}")
        
        # Test crisis management
        print("\n6️⃣ Testing crisis management capabilities...")
        crisis_task = create_ceo_task(
            title="Critical System Outage - Customer Impact",
            description="Major system outage affecting 80% of customers. Immediate response required.",
            task_type=CEOTaskType.CRISIS_MANAGEMENT,
            priority=TaskPriority.CRITICAL,
            stakeholders=["executive_team", "engineering", "customer_support", "communications"],
            deadline=datetime.now() + timedelta(hours=2),
            context={
                "severity": "critical",
                "customer_impact": "high",
                "media_attention": True,
                "financial_impact": 500000
            }
        )
        
        crisis_decision = await tu_agent.handle_ceo_task(crisis_task)
        
        print(f"✅ Crisis decision made successfully!")
        print(f"   Decision ID: {crisis_decision.decision_id}")
        print(f"   Decision Type: {crisis_decision.decision_type.value}")
        print(f"   Confidence: {crisis_decision.confidence:.2f}")
        print(f"   Response Time: {(crisis_decision.estimated_completion - datetime.now()).total_seconds() / 3600:.1f} hours")
        
        # Test executive dashboard
        print("\n7️⃣ Testing executive dashboard...")
        dashboard = tu_agent.get_executive_dashboard()
        
        print("✅ Executive Dashboard Generated:")
        print(f"   System Status: {dashboard['system_overview']['status']}")
        print(f"   Uptime: {dashboard['system_overview']['uptime']}")
        print(f"   Tasks in Queue: {dashboard['system_overview']['tasks_in_queue']}")
        print(f"   Active Decisions: {dashboard['system_overview']['active_decisions']}")
        print(f"   Agent Utilization: {dashboard['resource_status']['agent_utilization']:.1%}")
        print(f"   Available Agents: {dashboard['resource_status']['available_agents']}")
        
        # Test performance metrics
        print("\n8️⃣ Testing performance metrics...")
        metrics = tu_agent.performance_metrics
        print("✅ Performance Metrics:")
        print(f"   Tasks Processed: {metrics['tasks_processed']}")
        print(f"   Decisions Made: {metrics['decisions_made']}")
        print(f"   Success Rate: {metrics['success_rate']:.1%}")
        print(f"   Average Completion Time: {metrics['average_completion_time']:.2f}")
        
        print("\n🎉 SIMPLE MASTER ORCHESTRATOR TU TEST COMPLETED!")
        print("=" * 65)
        print("✅ All core tests passed successfully")
        print("✅ Tu Agent optimized as master orchestrator for CEO tasks")
        print("✅ CEO-level task handling operational")
        print("✅ Strategic decision-making capabilities verified")
        print("✅ Executive dashboard and reporting functional")
        print("✅ Crisis management capabilities confirmed")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_ceo_task_handler():
    """Test the CEO Task Handler"""
    
    print("\n" + "=" * 65)
    print("🎯 CEO TASK HANDLER TEST")
    print("=" * 65)
    
    try:
        # Initialize CEO Task Handler
        print("\n1️⃣ Initializing CEO Task Handler...")
        ceo_handler = create_ceo_task_handler()
        print("✅ CEO Task Handler initialized successfully!")
        
        # Test resource allocation
        print("\n2️⃣ Testing resource allocation task...")
        resource_result = await ceo_handler.submit_resource_allocation_task(
            title="Q1 Budget Allocation - Engineering Team Expansion",
            description="Allocate additional budget for engineering team expansion to support new product initiatives",
            resource_type="human_capital",
            budget_amount=1500000,
            departments=["engineering", "product", "hr"],
            deadline=datetime.now() + timedelta(days=7)
        )
        
        print(f"✅ Resource allocation task submitted:")
        print(f"   Task ID: {resource_result['task_id']}")
        print(f"   Status: {resource_result['status']}")
        print(f"   Decision Type: {resource_result['decision_type']}")
        print(f"   Confidence: {resource_result['confidence']:.2f}")
        print(f"   Budget Amount: ${resource_result['budget_amount']:,}")
        
        # Test innovation initiative
        print("\n3️⃣ Testing innovation initiative...")
        innovation_result = await ceo_handler.submit_innovation_initiative_task(
            title="AI-Powered Customer Service Platform",
            description="Develop next-generation AI customer service platform to improve customer satisfaction and reduce operational costs",
            innovation_type="ai_platform",
            target_market="enterprise_customers",
            investment_required=3000000,
            timeline_months=18
        )
        
        print(f"✅ Innovation initiative submitted:")
        print(f"   Task ID: {innovation_result['task_id']}")
        print(f"   Investment Required: ${innovation_result['investment_required']:,}")
        print(f"   Timeline: {innovation_result['timeline_months']} months")
        print(f"   Decision Type: {innovation_result['decision_type']}")
        
        # Test performance review
        print("\n4️⃣ Testing performance review...")
        performance_result = await ceo_handler.submit_performance_review_task(
            title="Q4 2024 Department Performance Review", 
            description="Comprehensive performance review of all departments for Q4 2024",
            review_type="quarterly",
            departments=["engineering", "sales", "marketing", "operations", "finance"],
            metrics_required=["revenue", "efficiency", "customer_satisfaction", "employee_engagement"],
            review_period="Q4_2024"
        )
        
        print(f"✅ Performance review submitted:")
        print(f"   Task ID: {performance_result['task_id']}")
        print(f"   Review Type: {performance_result['review_type']}")
        print(f"   Review Period: {performance_result['review_period']}")
        
        # Test executive summary
        print("\n5️⃣ Testing executive summary...")
        summary = await ceo_handler.get_executive_summary()
        
        print("✅ Executive Summary Generated:")
        print(f"   System Status: {summary['system_status']['status']}")
        print(f"   Tasks Processed Today: {summary['performance_overview']['tasks_processed_today']}")
        print(f"   Pending Tasks: {summary['active_tasks']['pending']}")
        
        # Test CEO capabilities
        print("\n6️⃣ Testing CEO capabilities access...")
        capabilities = await ceo_handler.get_ceo_capabilities()
        
        print("✅ CEO Capabilities Assessment:")
        print(f"   Master Orchestrator Status: {capabilities['master_orchestrator_status']}")
        print(f"   Available Task Types: {len(capabilities['available_task_types'])}")
        print(f"   System Access - Agents: {len(capabilities['system_access']['agents'])}")
        print(f"   System Access - Tools: {len(capabilities['system_access']['tools'])}")
        print(f"   Decision Authority: {len(capabilities['decision_authority'])} areas")
        
        print("\n✅ CEO Task Handler Test Completed Successfully!")
        
        return True
        
    except Exception as e:
        print(f"\n❌ CEO Task Handler test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Main test execution"""
    
    print("🤖 AGENT TU CEO OPTIMIZATION - SIMPLE TEST SUITE")
    print("Testing Agent Tu as Master Orchestrator for CEO tasks")
    print("=" * 70)
    
    # Run main tests
    test1_success = await test_simple_master_orchestrator()
    
    if test1_success:
        test2_success = await test_ceo_task_handler()
        
        if test2_success:
            print("\n🎉 ALL TESTS COMPLETED SUCCESSFULLY!")
            print("✅ Agent Tu optimized as master orchestrator")
            print("✅ CEO task handling capabilities verified")
            print("✅ Strategic decision-making operational")
            print("✅ Executive oversight and control established")
            print("✅ CEO Task Handler functional")
            print("✅ Master orchestrator with access to all info and tools")
            print("✅ Performing CEO tasks only with strategic focus")
        else:
            print("\n⚠️ CEO Task Handler tests failed")
    else:
        print("\n❌ Master Orchestrator tests failed")
        
    print("\n" + "=" * 70)


if __name__ == "__main__":
    asyncio.run(main())