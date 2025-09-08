"""Example usage of AiOS Workflow Management Agent

This module demonstrates how to use the AiOS workflow agent for various
edtech development scenarios with the 10/80/10 methodology.
"""

import asyncio
from datetime import datetime
from typing import Any, Dict

from aican.agents.registry import create_agent
from aican.orchestrator.core import AiCanOrchestrator
from aican.state.models import (
    AiCanAgentState,
    Task,
    TaskPriority,
    TaskStatus,
    add_task_to_state,
    create_initial_state,
)


class AiOSWorkflowExamples:
    """Examples of using the AiOS Workflow Agent"""

    def __init__(self):
        self.orchestrator = AiCanOrchestrator()

    async def example_edtech_quiz_app(self):
        """Example: Build an adaptive quiz application"""
        print("\n🎯 Example 1: Building an Adaptive Quiz Application")
        print("=" * 60)

        # Create initial state
        state = create_initial_state(
            workflow_id="edtech_quiz_001",
            initial_task="Build an adaptive quiz application with AI-powered grading and real-time analytics",
        )

        # Create planning phase task
        planning_task = Task(
            id="quiz_planning_001",
            description="Plan and design adaptive quiz application with student performance tracking",
            priority=TaskPriority.HIGH,
            status=TaskStatus.PENDING,
            assigned_to="aios_workflow",
            metadata={
                "phase": "planning",
                "requirements": {
                    "features": [
                        "adaptive questions",
                        "AI grading",
                        "progress tracking",
                    ],
                    "target_users": "K-12 students",
                    "compliance": ["COPPA", "FERPA"],
                },
            },
            created_at=datetime.now(),
        )

        state = add_task_to_state(state, planning_task)

        # Execute planning phase
        agent = create_agent("aios_workflow")
        planning_result = await agent.run(state)

        print("\n📋 Planning Phase Results:")
        print(
            f"  Tools used: {planning_result['artifact']['content']['result']['tools_used']}"
        )
        print(
            f"  Outputs generated: {list(planning_result['artifact']['content']['result']['outputs'].keys())}"
        )

        # Create execution phase task
        execution_task = Task(
            id="quiz_execution_001",
            description="Implement quiz frontend with React, AI grading API, and n8n automation workflows",
            priority=TaskPriority.HIGH,
            status=TaskStatus.PENDING,
            assigned_to="aios_workflow",
            metadata={
                "phase": "execution",
                "technologies": ["React", "FastAPI", "Azure AI", "n8n"],
                "scaling_required": True,
            },
            created_at=datetime.now(),
        )

        state = add_task_to_state(state, execution_task)

        # Execute implementation phase
        execution_result = await agent.run(state)

        print("\n🔨 Execution Phase Results:")
        print(
            f"  Tools used: {execution_result['artifact']['content']['result']['tools_used']}"
        )
        print(
            f"  Automation setup: {list(execution_result['artifact']['content']['result']['automation_setup'].keys())}"
        )

        # Create refinement phase task
        refinement_task = Task(
            id="quiz_refinement_001",
            description="Optimize performance, track metrics with MLflow, and set up monitoring alerts",
            priority=TaskPriority.MEDIUM,
            status=TaskStatus.PENDING,
            assigned_to="aios_workflow",
            metadata={
                "phase": "refinement",
                "metrics_focus": ["response_time", "accuracy", "user_engagement"],
            },
            created_at=datetime.now(),
        )

        state = add_task_to_state(state, refinement_task)

        # Execute refinement phase
        refinement_result = await agent.run(state)

        print("\n🔧 Refinement Phase Results:")
        print(
            f"  Metrics tracked: {refinement_result['artifact']['content']['result']['metrics']}"
        )
        print(
            f"  Improvements: {refinement_result['artifact']['content']['result']['outputs'].get('improvements', [])}"
        )

        # Display cost analysis
        print("\n💰 Cost Analysis:")
        print(
            f"  Total cost: ${sum(refinement_result['metrics'].cost_tracking.values()):.2f}"
        )
        print(f"  Student savings: ${refinement_result['metrics'].student_savings:.2f}")
        print(f"  Recommendations: {refinement_result['recommendations']}")

        return state

    async def example_ai_tutor_system(self):
        """Example: Develop an AI-powered tutoring system"""
        print("\n🤖 Example 2: AI-Powered Tutoring System")
        print("=" * 60)

        # Create state for AI tutor
        state = create_initial_state(
            workflow_id="ai_tutor_001",
            initial_task="Develop an AI tutoring system with personalized learning paths and real-time feedback",
        )

        # Single comprehensive task
        tutor_task = Task(
            id="ai_tutor_main",
            description="""Create AI tutoring system with:
            - Natural language chat interface using Gemini multimodal
            - Adaptive learning paths with Azure AI Foundry agents
            - Real-time progress tracking with n8n automation
            - Parent/teacher dashboards with Teams integration""",
            priority=TaskPriority.HIGH,
            status=TaskStatus.PENDING,
            assigned_to="aios_workflow",
            metadata={
                "features": {
                    "chat_interface": "Gemini multimodal",
                    "learning_engine": "Azure AI Foundry",
                    "automation": "n8n workflows",
                    "monitoring": "MLflow + Teams",
                },
                "target_grade_levels": ["6-8", "9-12"],
                "subjects": ["Math", "Science", "English"],
            },
            created_at=datetime.now(),
        )

        state = add_task_to_state(state, tutor_task)

        # Execute with orchestrator
        result = await self.orchestrator.run(state)

        print("\n🎓 AI Tutor System Results:")
        print(f"  Success: {result['final_state']['success']}")
        print(f"  Agents used: {result['agents_used']}")
        print(f"  Phases completed: Planning, Execution, Refinement")

        # Show Azure AI Foundry agent configuration
        if "azure_foundry" in result["final_state"]["artifacts"]:
            azure_config = result["final_state"]["artifacts"]["azure_foundry"]
            print("\n☁️ Azure AI Foundry Agents:")
            for agent in azure_config.get("agents", []):
                print(f"  - {agent['name']}: {agent['type']} ({agent['scaling']})")

        return result

    async def example_student_analytics_dashboard(self):
        """Example: Create a comprehensive student analytics dashboard"""
        print("\n📊 Example 3: Student Analytics Dashboard")
        print("=" * 60)

        # Create state
        state = create_initial_state(
            workflow_id="analytics_dash_001",
            initial_task="Build real-time student analytics dashboard with predictive insights",
        )

        # Analytics task
        analytics_task = Task(
            id="analytics_main",
            description="""Develop analytics dashboard featuring:
            - Real-time performance metrics using Streamlit
            - Predictive analytics with ChatGPT deep analysis
            - Automated reports via n8n + Teams
            - MLflow experiment tracking for ML models""",
            priority=TaskPriority.HIGH,
            status=TaskStatus.PENDING,
            assigned_to="aios_workflow",
            metadata={
                "data_sources": ["LMS", "Quiz scores", "Engagement metrics"],
                "ml_models": [
                    "Performance prediction",
                    "Risk detection",
                    "Recommendation engine",
                ],
                "update_frequency": "real-time",
                "export_formats": ["PDF", "Excel", "API"],
            },
            created_at=datetime.now(),
        )

        state = add_task_to_state(state, analytics_task)

        # Execute
        agent = create_agent("aios_workflow")
        result = await agent.run(state)

        print("\n📈 Dashboard Development Results:")
        print(f"  Phase: {result['phase']}")
        print(
            f"  Tools utilized: {len(result['artifact']['content']['result']['tools_used'])}"
        )

        # Show n8n automation workflows
        if "n8n" in result["artifact"]["content"]["result"].get("automation_setup", {}):
            n8n_config = result["artifact"]["content"]["result"]["automation_setup"][
                "n8n"
            ]
            print("\n🔄 n8n Automation Workflows:")
            for workflow_name, workflow_data in n8n_config.get("workflows", {}).items():
                print(f"  - {workflow_name}: {workflow_data.get('description', 'N/A')}")

        return result

    async def example_compliance_focused_app(self):
        """Example: Build a compliance-focused educational app"""
        print("\n🔒 Example 4: Compliance-Focused Educational App")
        print("=" * 60)

        # Create state
        state = create_initial_state(
            workflow_id="compliance_app_001",
            initial_task="Create COPPA/FERPA compliant educational app for K-5 students",
        )

        # Compliance task
        compliance_task = Task(
            id="compliance_main",
            description="""Build educational app with strict compliance:
            - COPPA compliant data collection
            - FERPA student records protection
            - Accessibility WCAG AA standards
            - Parent consent workflows via n8n
            - Audit logging with Azure compliance tools""",
            priority=TaskPriority.CRITICAL,
            status=TaskStatus.PENDING,
            assigned_to="aios_workflow",
            metadata={
                "compliance_requirements": {
                    "coppa": [
                        "age_verification",
                        "parental_consent",
                        "data_minimization",
                    ],
                    "ferpa": ["access_controls", "audit_trail", "data_retention"],
                    "wcag": ["screen_reader", "keyboard_nav", "color_contrast"],
                },
                "age_group": "5-12",
                "data_handling": "minimal_collection",
            },
            created_at=datetime.now(),
        )

        state = add_task_to_state(state, compliance_task)

        # Execute with focus on compliance
        agent = create_agent("aios_workflow")
        result = await agent.run(state)

        print("\n✅ Compliance App Results:")
        print(f"  Compliance score: {result['metrics'].compliance_score:.2f}")

        # Show compliance checks
        if "compliance_checks" in result["artifact"]["content"]["result"]:
            checks = result["artifact"]["content"]["result"]["compliance_checks"]
            print("\n🔐 Compliance Status:")
            for standard, status in checks.items():
                print(f"  - {standard.upper()}: {status.get('status', 'Unknown')}")

        return result

    async def example_workflow_optimization(self):
        """Example: Optimize an existing workflow"""
        print("\n⚡ Example 5: Workflow Optimization")
        print("=" * 60)

        # Create state
        state = create_initial_state(
            workflow_id="optimization_001",
            initial_task="Optimize existing edtech workflow for 2x performance and 50% cost reduction",
        )

        # Monitoring/optimization task
        optimization_task = Task(
            id="optimize_main",
            description="""Analyze and optimize current workflow:
            - Monitor performance metrics with MLflow
            - Identify bottlenecks using Grok analysis
            - Optimize n8n workflows for efficiency
            - Implement caching and parallel processing
            - Reduce API costs with student tool maximization""",
            priority=TaskPriority.HIGH,
            status=TaskStatus.PENDING,
            assigned_to="aios_workflow",
            metadata={
                "current_metrics": {
                    "response_time": 500,
                    "cost_per_user": 0.15,
                    "success_rate": 0.85,
                },
                "target_metrics": {
                    "response_time": 250,
                    "cost_per_user": 0.075,
                    "success_rate": 0.95,
                },
            },
            created_at=datetime.now(),
        )

        state = add_task_to_state(state, optimization_task)

        # Execute monitoring phase
        agent = create_agent("aios_workflow")
        result = await agent.run(state)

        print("\n📊 Optimization Results:")
        print(f"  Phase: {result['phase']}")
        print(f"  Identified optimizations: {len(result.get('recommendations', []))}")

        # Show recommendations
        print("\n💡 Optimization Recommendations:")
        for i, rec in enumerate(result.get("recommendations", []), 1):
            print(f"  {i}. {rec}")

        # Cost savings analysis
        print("\n💰 Cost Optimization:")
        print(
            f"  Current monthly cost: ${sum(result['metrics'].cost_tracking.values()):.2f}"
        )
        print(
            f"  Potential savings with student tools: ${result['metrics'].student_savings:.2f}"
        )
        print(
            f"  Projected cost after optimization: ${max(0, sum(result['metrics'].cost_tracking.values()) - result['metrics'].student_savings):.2f}"
        )

        return result


async def run_all_examples():
    """Run all examples"""
    examples = AiOSWorkflowExamples()

    print("🚀 AiOS Workflow Management Examples")
    print("=====================================")
    print("Demonstrating the 10/80/10 methodology with n8n, Azure AI Foundry,")
    print("and Microsoft student tools optimization.")

    # Run examples
    await examples.example_edtech_quiz_app()
    await asyncio.sleep(1)

    await examples.example_ai_tutor_system()
    await asyncio.sleep(1)

    await examples.example_student_analytics_dashboard()
    await asyncio.sleep(1)

    await examples.example_compliance_focused_app()
    await asyncio.sleep(1)

    await examples.example_workflow_optimization()

    print("\n✅ All examples completed!")
    print("\n📚 Key Takeaways:")
    print("1. 10% Planning: Use Perplexity, Notion AI, Figma for research and design")
    print(
        "2. 80% Execution: Leverage ChatGPT, Gemini, VS Code, LangGraph, n8n, Azure AI"
    )
    print("3. 10% Refinement: Track with MLflow, notify via Teams")
    print("4. Cost Optimization: Maximize student tools for $50-100/month savings")
    print("5. Scalability: n8n (100k/month) + Azure AI Foundry (10k+ agents)")
    print("6. Compliance: Built-in COPPA/FERPA checks for edtech")


async def interactive_example():
    """Interactive example where user can specify their own task"""
    print("\n🎮 Interactive AiOS Workflow Example")
    print("=" * 60)

    # Get user input
    task_description = input(
        "\nDescribe your edtech project (or press Enter for default): "
    ).strip()

    if not task_description:
        task_description = "Build a collaborative study platform with AI-powered study groups and peer tutoring"

    print(f"\n📝 Task: {task_description}")

    # Create state
    state = create_initial_state(
        workflow_id=f"interactive_{datetime.now().timestamp()}",
        initial_task=task_description,
    )

    # Create task
    user_task = Task(
        id="user_task_001",
        description=task_description,
        priority=TaskPriority.HIGH,
        status=TaskStatus.PENDING,
        assigned_to="aios_workflow",
        metadata={"user_generated": True, "timestamp": datetime.now().isoformat()},
        created_at=datetime.now(),
    )

    state = add_task_to_state(state, user_task)

    # Execute
    agent = create_agent("aios_workflow")
    result = await agent.run(state)

    print("\n🎯 Workflow Results:")
    print(f"  Success: {result['success']}")
    print(f"  Phase: {result['phase']}")
    print(f"  Tools used: {result['artifact']['content']['result']['tools_used']}")

    # Show detailed results based on phase
    phase_result = result["artifact"]["content"]["result"]

    if result["phase"] == "planning":
        print("\n📋 Planning Outputs:")
        for output_type, output_data in phase_result["outputs"].items():
            print(f"  - {output_type}: Generated successfully")

    elif result["phase"] == "execution":
        print("\n🔨 Execution Details:")
        if "automation_setup" in phase_result:
            print("  Automation configured:")
            for tool, config in phase_result["automation_setup"].items():
                print(f"    - {tool}: {config.get('deployment', 'Configured')}")

    elif result["phase"] == "refinement":
        print("\n📊 Refinement Metrics:")
        if "metrics" in phase_result:
            for metric, value in phase_result["metrics"].items():
                print(f"  - {metric}: {value}")

    # Show recommendations
    print("\n💡 Recommendations:")
    for rec in result["recommendations"]:
        print(f"  • {rec}")

    # Cost analysis
    print("\n💰 Cost Analysis:")
    print(f"  Estimated cost: ${sum(result['metrics'].cost_tracking.values()):.2f}")
    print(f"  Student savings: ${result['metrics'].student_savings:.2f}")
    print(
        f"  Net cost: ${max(0, sum(result['metrics'].cost_tracking.values()) - result['metrics'].student_savings):.2f}"
    )


if __name__ == "__main__":
    # Run all examples
    # asyncio.run(run_all_examples())

    # Or run interactive example
    asyncio.run(interactive_example())
