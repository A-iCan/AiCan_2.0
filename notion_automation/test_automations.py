"""
Testing Framework for [A]iCan Notion Automations
Comprehensive test suite for all automation components
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import Mock, AsyncMock, MagicMock, patch
from typing import Dict, Any, List

from database_schema import (
    Project, Feature, Task, TeamMember, PodcastVideo,
    ProjectStatus, TaskStatus, FeaturePhase, ContentStatus
)
from native_automations import (
    NewTaskAssignmentAutomation, TaskStatusChangeAutomation,
    DefaultTasksForFeatureAutomation, ProjectKickoffAutomation,
    NewMediaProcessingAutomation, TranscriptCompletionAutomation,
    AutomationManager
)
from formula_automations import (
    ProgressCalculationFormula, TimeTrackingFormula,
    DueDateAlertFormula, TeamWorkloadFormula, VelocityFormula,
    FormulaAutomationManager
)
from external_integrations import (
    N8NIntegration, ZapierIntegration, MakeIntegration,
    GitHubIntegration, SpeechToTextIntegration,
    ExternalIntegrationManager
)
from monitoring_system import (
    PerformanceMonitor, ResourceMonitor, AutomationMonitor,
    AlertManager, AlertSeverity, MonitoringSystem,
    InMemoryMetricStore
)


# Test Fixtures
@pytest.fixture
def mock_notion_client():
    """Create mock Notion client"""
    client = AsyncMock()
    client.query_database = AsyncMock(return_value=[])
    client.get_page = AsyncMock(return_value={
        "id": "test_id",
        "properties": {
            "Name": {"title": [{"text": {"content": "Test"}}]},
            "Status": {"select": {"name": "Not Started"}}
        }
    })
    client.create_page = AsyncMock(return_value={"id": "new_page_id"})
    client.update_page = AsyncMock(return_value={"id": "updated_page_id"})
    return client


@pytest.fixture
def mock_slack_client():
    """Create mock Slack client"""
    client = AsyncMock()
    client.send_message = AsyncMock(return_value=True)
    return client


@pytest.fixture
def mock_email_client():
    """Create mock email client"""
    client = AsyncMock()
    client.send_email = AsyncMock(return_value=True)
    return client


@pytest.fixture
def mock_calendar_client():
    """Create mock calendar client"""
    client = AsyncMock()
    client.create_event = AsyncMock(return_value={"id": "calendar_event_id"})
    return client


# Database Schema Tests
class TestDatabaseSchema:
    """Test database schema definitions"""
    
    def test_project_creation(self):
        """Test Project entity creation"""
        project = Project(
            id="proj_1",
            name="Test Project",
            description="Test Description",
            status=ProjectStatus.PLANNING,
            lead="user_1",
            team_members=["user_1", "user_2"],
            features=["feat_1", "feat_2"],
            created_at=datetime.now(),
            updated_at=datetime.now(),
            progress_percentage=50.0
        )
        
        assert project.get_id() == "proj_1"
        assert project.name == "Test Project"
        assert project.status == ProjectStatus.PLANNING
        
        relations = project.get_relations()
        assert "features" in relations
        assert len(relations["features"]) == 2
    
    def test_task_to_notion_properties(self):
        """Test Task conversion to Notion properties"""
        task = Task(
            id="task_1",
            title="Test Task",
            description="Test Description",
            feature_id="feat_1",
            assignee="user_1",
            status=TaskStatus.IN_PROGRESS,
            due_date=datetime.now() + timedelta(days=7),
            created_at=datetime.now(),
            updated_at=datetime.now(),
            time_spent=2.5
        )
        
        properties = task.to_notion_properties()
        
        assert "Title" in properties
        assert properties["Title"]["title"][0]["text"]["content"] == "Test Task"
        assert properties["Status"]["select"]["name"] == "In Progress"
        assert properties["Time Spent"]["number"] == 2.5


# Native Automations Tests
class TestNativeAutomations:
    """Test native Notion automations"""
    
    @pytest.mark.asyncio
    async def test_new_task_assignment(self, mock_notion_client, mock_slack_client):
        """Test new task assignment automation"""
        automation = NewTaskAssignmentAutomation(mock_notion_client, mock_slack_client)
        
        event = {
            "database": "tasks",
            "action": "created",
            "page_id": "task_123",
            "data": {
                "title": "Backend API Development",
                "description": "Develop new API endpoints"
            }
        }
        
        # Mock finding backend developer
        mock_notion_client.query_database.return_value = [{
            "id": "user_backend",
            "name": "Backend Dev",
            "slack_id": "@backend"
        }]
        
        # Test trigger
        should_trigger = await automation.trigger(event)
        assert should_trigger is True
        
        # Test execution
        result = await automation.execute(event)
        
        assert result["success"] is True
        assert result["assignee"] == "Backend Dev"
        
        # Verify Slack notification was sent
        mock_slack_client.send_message.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_task_status_change(self, mock_notion_client, mock_slack_client):
        """Test task status change automation"""
        automation = TaskStatusChangeAutomation(mock_notion_client, mock_slack_client)
        
        event = {
            "database": "tasks",
            "page_id": "task_123",
            "changes": {
                "status": {
                    "old": "In Progress",
                    "new": "Completed"
                }
            }
        }
        
        # Mock task and feature data
        mock_notion_client.get_page.return_value = {
            "properties": {
                "Feature": {"relation": [{"id": "feat_1"}]}
            }
        }
        
        # Mock all tasks complete
        mock_notion_client.query_database.return_value = [
            {"properties": {"Status": {"select": {"name": "Completed"}}}}
        ]
        
        result = await automation.execute(event)
        
        assert result["success"] is True
        assert result["feature_updated"] is True
    
    @pytest.mark.asyncio
    async def test_default_tasks_creation(self, mock_notion_client):
        """Test default tasks creation for new feature"""
        automation = DefaultTasksForFeatureAutomation(mock_notion_client)
        
        event = {
            "database": "features",
            "action": "created",
            "page_id": "feat_123",
            "data": {
                "name": "User Authentication"
            }
        }
        
        mock_notion_client.create_page.return_value = {"id": "task_new"}
        
        result = await automation.execute(event)
        
        assert result["success"] is True
        assert result["tasks_created"] == 4  # Research, Development, Testing, Documentation
        
        # Verify 4 tasks were created
        assert mock_notion_client.create_page.call_count == 4


# Formula Automations Tests
class TestFormulaAutomations:
    """Test formula-based automations"""
    
    @pytest.mark.asyncio
    async def test_progress_calculation(self):
        """Test project progress calculation"""
        formula = ProgressCalculationFormula()
        
        context = {
            "tasks": [
                {"status": "Completed"},
                {"status": "Completed"},
                {"status": "In Progress"},
                {"status": "Not Started"}
            ]
        }
        
        progress = await formula.calculate(context)
        assert progress == 50.0  # 2 out of 4 tasks completed
    
    @pytest.mark.asyncio
    async def test_time_tracking_formula(self):
        """Test time tracking calculation"""
        formula = TimeTrackingFormula()
        
        start_time = datetime.now() - timedelta(hours=2.5)
        end_time = datetime.now()
        
        context = {
            "start_time": start_time,
            "end_time": end_time,
            "billable_rate": 0.8
        }
        
        result = await formula.calculate(context)
        
        assert "duration" in result
        assert "billable" in result
        assert 2.4 <= result["duration"] <= 2.6  # ~2.5 hours
        assert result["billable"] < result["duration"]  # Billable is less than total
    
    @pytest.mark.asyncio
    async def test_due_date_alerts(self):
        """Test due date alert calculation"""
        formula = DueDateAlertFormula()
        
        today = datetime.now().date()
        
        context = {
            "tasks": [
                {"status": "Not Started", "due_date": today - timedelta(days=2)},  # Overdue
                {"status": "In Progress", "due_date": today},  # Due today
                {"status": "Not Started", "due_date": today + timedelta(days=3)},  # This week
                {"status": "Completed", "due_date": today},  # Completed (should be ignored)
            ]
        }
        
        alerts = await formula.calculate(context)
        
        assert len(alerts["overdue"]) == 1
        assert len(alerts["due_today"]) == 1
        assert len(alerts["due_this_week"]) == 1
    
    @pytest.mark.asyncio
    async def test_team_workload(self):
        """Test team workload calculation"""
        formula = TeamWorkloadFormula()
        
        context = {
            "team_members": [
                {"id": "user_1", "name": "Developer 1"},
                {"id": "user_2", "name": "Developer 2"}
            ],
            "tasks": [
                {"assignee": "user_1", "status": "In Progress", "estimated_hours": 5},
                {"assignee": "user_1", "status": "Not Started", "estimated_hours": 3},
                {"assignee": "user_2", "status": "In Progress", "estimated_hours": 8},
                {"assignee": "user_2", "status": "Blocked", "estimated_hours": 2}
            ]
        }
        
        workload = await formula.calculate(context)
        
        assert "user_1" in workload
        assert workload["user_1"]["total_tasks"] == 2
        assert workload["user_1"]["estimated_hours"] == 8.0
        assert workload["user_1"]["capacity_percentage"] == 20.0  # 8/40 hours
        
        assert "user_2" in workload
        assert workload["user_2"]["total_tasks"] == 2
        assert workload["user_2"]["blocked"] == 1


# External Integrations Tests
class TestExternalIntegrations:
    """Test external integration components"""
    
    @pytest.mark.asyncio
    async def test_n8n_workflow_trigger(self):
        """Test n8n workflow triggering"""
        # Create a proper mock for aiohttp ClientSession
        mock_post = AsyncMock()
        mock_post.__aenter__ = AsyncMock(return_value=mock_post)
        mock_post.__aexit__ = AsyncMock(return_value=None)
        mock_post.status = 200
        mock_post.json = AsyncMock(return_value={
            "executionId": "exec_123",
            "status": "running"
        })
        
        mock_session = AsyncMock()
        mock_session.post = Mock(return_value=mock_post)
        
        with patch('notion_automation.external_integrations.aiohttp.ClientSession') as mock_session_class:
            mock_session_class.return_value = mock_session
            
            n8n = N8NIntegration("http://localhost:5678", "api_key_123")
            n8n.session = mock_session  # Directly set the session
            
            result = await n8n.trigger_workflow("workflow_1", {"test": "data"})
            
            assert result["success"] is True
            assert result["execution_id"] == "exec_123"
    
    @pytest.mark.asyncio
    async def test_zapier_webhook(self):
        """Test Zapier webhook sending"""
        # Create a proper mock for aiohttp ClientSession
        mock_post = AsyncMock()
        mock_post.__aenter__ = AsyncMock(return_value=mock_post)
        mock_post.__aexit__ = AsyncMock(return_value=None)
        mock_post.status = 200
        
        mock_session = AsyncMock()
        mock_session.post = Mock(return_value=mock_post)
        
        with patch('notion_automation.external_integrations.aiohttp.ClientSession') as mock_session_class:
            mock_session_class.return_value = mock_session
            
            zapier = ZapierIntegration({
                "new_task": "https://hooks.zapier.com/hook/123"
            })
            zapier.session = mock_session  # Directly set the session
            
            result = await zapier.send_webhook({
                "trigger": "new_task",
                "data": {"task": "Test Task"}
            })
            
            assert result["success"] is True
            assert result["trigger"] == "new_task"
    
    @pytest.mark.asyncio
    async def test_github_issue_creation(self):
        """Test GitHub issue creation from task"""
        # Create a proper mock for aiohttp ClientSession
        mock_request = AsyncMock()
        mock_request.__aenter__ = AsyncMock(return_value=mock_request)
        mock_request.__aexit__ = AsyncMock(return_value=None)
        mock_request.status = 201
        mock_request.json = AsyncMock(return_value={
            "number": 42,
            "html_url": "https://github.com/owner/repo/issues/42"
        })
        
        mock_session = AsyncMock()
        mock_session.request = Mock(return_value=mock_request)
        
        with patch('notion_automation.external_integrations.aiohttp.ClientSession') as mock_session_class:
            mock_session_class.return_value = mock_session
            
            github = GitHubIntegration("token", "owner", "repo")
            github.session = mock_session  # Directly set the session
            
            task = Task(
                id="task_1",
                title="Fix Bug",
                description="Bug description",
                feature_id="feat_1",
                assignee="dev1",
                status=TaskStatus.NOT_STARTED,
                due_date=None,
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            
            result = await github.create_issue_from_task(task)
            
            assert result["success"] is True
            assert result["issue_number"] == 42


# Monitoring System Tests
class TestMonitoringSystem:
    """Test monitoring and alerting system"""
    
    def test_performance_monitor(self):
        """Test performance monitoring"""
        monitor = PerformanceMonitor()
        
        # Record some executions
        monitor.record_execution(100, True)
        monitor.record_execution(200, True)
        monitor.record_execution(150, False)
        
        metrics = asyncio.run(monitor.collect_metrics())
        
        assert metrics["total_executions"] == 3
        assert metrics["success_count"] == 2
        assert metrics["failure_count"] == 1
        assert metrics["success_rate"] == pytest.approx(66.67, rel=0.01)
        assert 140 <= metrics["avg_duration_ms"] <= 160
    
    @pytest.mark.asyncio
    async def test_resource_monitor(self):
        """Test resource monitoring"""
        monitor = ResourceMonitor()
        
        # Record some usage
        monitor.record_resource_usage(100.5, 45.2)
        monitor.record_resource_usage(105.3, 48.7)
        monitor.record_api_call("notion")
        monitor.record_api_call("notion")
        monitor.record_api_call("github")
        
        metrics = await monitor.collect_metrics()
        
        assert metrics["api_calls"]["notion"] == 2
        assert metrics["api_calls"]["github"] == 1
        assert metrics["total_api_calls"] == 3
    
    @pytest.mark.asyncio
    async def test_alert_manager(self, mock_slack_client, mock_email_client):
        """Test alert management"""
        alert_manager = AlertManager(mock_slack_client, mock_email_client)
        
        # Send warning alert
        sent = await alert_manager.send_alert(
            AlertSeverity.WARNING,
            "Test Warning",
            "This is a test warning",
            {"detail": "test"}
        )
        
        assert sent is False  # Warning doesn't trigger Slack/email by default
        
        # Send critical alert
        sent = await alert_manager.send_alert(
            AlertSeverity.CRITICAL,
            "Test Critical",
            "This is a critical alert",
            {"detail": "critical"}
        )
        
        assert sent is True
        mock_email_client.send_email.assert_called_once()
        mock_slack_client.send_message.assert_called_once()
        
        # Test cooldown
        sent = await alert_manager.send_alert(
            AlertSeverity.CRITICAL,
            "Test Critical",
            "Duplicate alert",
            {"detail": "duplicate"}
        )
        
        assert sent is False  # Should be in cooldown
    
    @pytest.mark.asyncio
    async def test_monitoring_system_integration(self, mock_notion_client):
        """Test integrated monitoring system"""
        alert_manager = AlertManager()
        metric_store = InMemoryMetricStore()
        
        monitoring = MonitoringSystem(
            mock_notion_client,
            alert_manager,
            metric_store
        )
        
        # Record some automation executions
        await monitoring.record_automation_execution(
            "TestAutomation",
            150.5,
            True
        )
        
        await monitoring.record_automation_execution(
            "TestAutomation",
            12000,  # Slow execution
            False,
            "Test error"
        )
        
        # Get dashboard metrics
        dashboard = await monitoring.get_dashboard_metrics()
        
        assert "performance" in dashboard
        assert "resources" in dashboard
        assert "automations" in dashboard
        assert dashboard["performance"]["total_executions"] == 2
        assert dashboard["performance"]["success_count"] == 1
        
        # Run health checks
        health = await monitoring.run_health_checks()
        
        assert "overall_health" in health
        assert "components" in health
        assert "performance" in health["components"]


# Integration Tests
class TestSystemIntegration:
    """Test full system integration"""
    
    @pytest.mark.asyncio
    async def test_full_automation_flow(self, mock_notion_client, 
                                       mock_slack_client, mock_email_client):
        """Test complete automation flow"""
        # Initialize system
        automation_manager = AutomationManager(
            mock_notion_client,
            mock_slack_client
        )
        
        formula_manager = FormulaAutomationManager(
            mock_notion_client,
            mock_email_client,
            mock_slack_client
        )
        
        alert_manager = AlertManager(mock_slack_client, mock_email_client)
        metric_store = InMemoryMetricStore()
        
        monitoring = MonitoringSystem(
            mock_notion_client,
            alert_manager,
            metric_store
        )
        
        # Start systems
        await automation_manager.start()
        await monitoring.start()
        
        # Simulate new task event
        event = {
            "database": "tasks",
            "action": "created",
            "page_id": "task_new",
            "data": {
                "title": "Integration Test Task"
            }
        }
        
        # Process through automation manager
        results = await automation_manager.process_event(event)
        
        # Record in monitoring
        for result in results:
            await monitoring.record_automation_execution(
                result["automation"],
                100,  # Mock duration
                result["result"].get("success", False)
            )
        
        # Get metrics
        metrics = await monitoring.get_dashboard_metrics()
        
        assert metrics["performance"]["total_executions"] > 0
        
        # Stop systems
        await automation_manager.stop()
        await monitoring.stop()


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v"])