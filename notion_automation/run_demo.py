#!/usr/bin/env python3
"""
Demo script for [A]iCan Notion Automation System
Shows the system working with mock data
"""

import asyncio
import json
from datetime import datetime, timedelta
from pathlib import Path

# Import our components
from database_schema import (
    Project,
    Feature,
    Task,
    ProjectStatus,
    TaskStatus,
    FeaturePhase,
)
from native_automations import AutomationManager
from formula_automations import FormulaAutomationManager
from monitoring_system import (
    MonitoringSystem,
    AlertManager,
    InMemoryMetricStore,
    AlertSeverity,
)
from unittest.mock import AsyncMock


async def run_demo():
    """Run a demonstration of the Notion Automation System"""

    print("=" * 60)
    print("🚀 [A]iCan Notion Automation System - DEMO")
    print("=" * 60)
    print()

    # Create mock clients
    print("📦 Initializing mock clients...")
    notion_client = AsyncMock()
    slack_client = AsyncMock()
    email_client = AsyncMock()

    # Configure mock responses
    notion_client.query_database.return_value = []
    notion_client.get_page.return_value = {
        "id": "page_123",
        "properties": {
            "Name": {"title": [{"text": {"content": "Demo Project"}}]},
            "Status": {"select": {"name": "Planning"}},
        },
    }
    notion_client.create_page.return_value = {"id": "new_page"}
    notion_client.update_page.return_value = {"id": "updated_page"}

    # Initialize managers
    print("🔧 Setting up automation managers...")
    automation_manager = AutomationManager(notion_client, slack_client)
    formula_manager = FormulaAutomationManager(
        notion_client, email_client, slack_client
    )

    # Initialize monitoring
    print("📊 Starting monitoring system...")
    alert_manager = AlertManager(slack_client, email_client)
    metric_store = InMemoryMetricStore()
    monitoring = MonitoringSystem(notion_client, alert_manager, metric_store)

    # Start systems
    await automation_manager.start()
    await monitoring.start()

    print("✅ All systems initialized\n")

    # Demo 1: Task Creation and Assignment
    print("-" * 40)
    print("DEMO 1: Task Creation & Auto-Assignment")
    print("-" * 40)

    task_event = {
        "database": "tasks",
        "action": "created",
        "page_id": "task_001",
        "data": {
            "title": "Implement user authentication",
            "description": "Add OAuth2 authentication to the backend API",
        },
    }

    print(f"📝 Creating task: {task_event['data']['title']}")
    results = await automation_manager.process_event(task_event)

    for result in results:
        if result["result"].get("success"):
            print(f"   ✅ {result['automation']}: Success")
            await monitoring.record_automation_execution(
                result["automation"], 150, True
            )

    # Demo 2: Progress Calculation
    print("\n" + "-" * 40)
    print("DEMO 2: Progress Calculation")
    print("-" * 40)

    tasks = [
        {"status": "Completed"},
        {"status": "Completed"},
        {"status": "In Progress"},
        {"status": "Not Started"},
    ]

    progress = await formula_manager.calculate_formula(
        "Project Progress Calculator", {"tasks": tasks}
    )

    print(f"📈 Project Progress: {progress:.1f}%")
    print(f"   - Completed: 2 tasks")
    print(f"   - In Progress: 1 task")
    print(f"   - Not Started: 1 task")

    # Demo 3: Due Date Alerts
    print("\n" + "-" * 40)
    print("DEMO 3: Due Date Alert System")
    print("-" * 40)

    today = datetime.now().date()
    demo_tasks = [
        {
            "status": "Not Started",
            "due_date": today - timedelta(days=2),
            "title": "Overdue task",
        },
        {"status": "In Progress", "due_date": today, "title": "Due today"},
        {
            "status": "Not Started",
            "due_date": today + timedelta(days=3),
            "title": "Due this week",
        },
    ]

    alerts = await formula_manager.calculate_formula(
        "Due Date Alert Calculator", {"tasks": demo_tasks}
    )

    print("⏰ Task Alerts:")
    print(f"   🔴 Overdue: {len(alerts['overdue'])} tasks")
    print(f"   🟡 Due Today: {len(alerts['due_today'])} tasks")
    print(f"   🟢 Due This Week: {len(alerts['due_this_week'])} tasks")

    # Demo 4: Performance Monitoring
    print("\n" + "-" * 40)
    print("DEMO 4: Performance Monitoring")
    print("-" * 40)

    # Simulate some executions
    for i in range(10):
        success = i < 9  # 90% success rate
        duration = 100 + (i * 50)  # Varying durations
        monitoring.performance_monitor.record_execution(duration, success)

    metrics = await monitoring.performance_monitor.collect_metrics()

    print("📊 Performance Metrics:")
    print(f"   Total Executions: {metrics['total_executions']}")
    print(f"   Success Rate: {metrics['success_rate']:.1f}%")
    print(f"   Avg Duration: {metrics['avg_duration_ms']:.0f}ms")
    print(f"   P95 Duration: {metrics['p95_duration_ms']:.0f}ms")

    # Demo 5: Health Check
    print("\n" + "-" * 40)
    print("DEMO 5: System Health Check")
    print("-" * 40)

    health = await monitoring.run_health_checks()

    print("🏥 System Health Status:")
    for component, status in health["components"].items():
        icon = "✅" if status["healthy"] else "❌"
        print(f"   {icon} {component}: {status['message']}")

    overall_icon = "✅" if health["overall_health"] else "❌"
    print(
        f"\n   {overall_icon} Overall System: {'Healthy' if health['overall_health'] else 'Unhealthy'}"
    )

    # Demo 6: Workload Distribution
    print("\n" + "-" * 40)
    print("DEMO 6: Team Workload Analysis")
    print("-" * 40)

    team_tasks = [
        {"assignee": "dev1", "status": "In Progress", "estimated_hours": 5},
        {"assignee": "dev1", "status": "Not Started", "estimated_hours": 3},
        {"assignee": "dev2", "status": "In Progress", "estimated_hours": 8},
        {"assignee": "dev2", "status": "Blocked", "estimated_hours": 2},
        {"assignee": "dev3", "status": "In Progress", "estimated_hours": 4},
    ]

    workload = await formula_manager.calculate_formula(
        "Team Workload Calculator", {"tasks": team_tasks, "team_members": []}
    )

    print("👥 Team Workload Distribution:")
    for member, stats in workload.items():
        print(f"   {member}:")
        print(f"      Tasks: {stats['total_tasks']}")
        print(f"      Hours: {stats['estimated_hours']}")
        print(f"      Capacity: {stats['capacity_percentage']:.0f}%")

    # Stop monitoring
    await monitoring.stop()

    print("\n" + "=" * 60)
    print("✅ Demo completed successfully!")
    print("=" * 60)

    # Show summary
    dashboard = await monitoring.get_dashboard_metrics()
    print("\n📊 Final Dashboard Summary:")
    print(f"   Total Automations Run: {dashboard['performance']['total_executions']}")
    print(f"   Success Rate: {dashboard['performance']['success_rate']:.1f}%")
    print(f"   Automations Tracked: {len(dashboard['automations'])}")
    print()


if __name__ == "__main__":
    print("Starting Notion Automation System Demo...")
    asyncio.run(run_demo())
