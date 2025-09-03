"""
Native Notion Automations for [A]iCan
Implements task management, project tracking, and content processing automations
"""

from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum
from abc import ABC, abstractmethod
import asyncio
import logging

from database_schema import (
    TaskStatus,
    ProjectStatus,
    FeaturePhase,
    ContentStatus,
    Task,
    Project,
    Feature,
    PodcastVideo,
    Transcript,
    AutomationLog,
    TeamMember,
)


# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Single Responsibility: Each automation has one specific purpose
class IAutomation(ABC):
    """Interface for all automations"""

    @abstractmethod
    async def trigger(self, event: Dict[str, Any]) -> bool:
        """Check if automation should trigger"""
        pass

    @abstractmethod
    async def execute(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the automation"""
        pass

    @abstractmethod
    def get_name(self) -> str:
        """Get automation name"""
        pass


class ITrigger(ABC):
    """Interface for automation triggers"""

    @abstractmethod
    async def should_fire(self, event: Dict[str, Any]) -> bool:
        """Check if trigger conditions are met"""
        pass


class IAction(ABC):
    """Interface for automation actions"""

    @abstractmethod
    async def perform(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Perform the action"""
        pass


# Open/Closed: Open for extension through inheritance
class PropertyChangeTrigger(ITrigger):
    """Trigger when a specific property changes"""

    def __init__(
        self,
        database: str,
        property_name: str,
        old_value: Optional[Any] = None,
        new_value: Optional[Any] = None,
    ):
        self.database = database
        self.property_name = property_name
        self.old_value = old_value
        self.new_value = new_value

    async def should_fire(self, event: Dict[str, Any]) -> bool:
        if event.get("database") != self.database:
            return False

        changes = event.get("changes", {})
        if self.property_name not in changes:
            return False

        change = changes[self.property_name]

        if self.old_value and change.get("old") != self.old_value:
            return False

        if self.new_value and change.get("new") != self.new_value:
            return False

        return True


class NewRecordTrigger(ITrigger):
    """Trigger when a new record is added"""

    def __init__(self, database: str):
        self.database = database

    async def should_fire(self, event: Dict[str, Any]) -> bool:
        return (
            event.get("database") == self.database and event.get("action") == "created"
        )


class RecurringTrigger(ITrigger):
    """Trigger on a recurring schedule"""

    def __init__(self, schedule: str, time: str):
        self.schedule = schedule  # "daily", "weekly", "monthly"
        self.time = time  # "09:00", "08:00", etc.

    async def should_fire(self, event: Dict[str, Any]) -> bool:
        if event.get("type") != "scheduled":
            return False

        current_time = datetime.now()
        scheduled_time = datetime.strptime(self.time, "%H:%M").time()

        if self.schedule == "daily":
            return current_time.time() >= scheduled_time
        elif self.schedule == "weekly" and current_time.weekday() == 0:  # Monday
            return current_time.time() >= scheduled_time

        return False


# Task Management Automations
class NewTaskAssignmentAutomation(IAutomation):
    """Automatically assign new tasks and send notifications"""

    def __init__(self, notion_client: Any, slack_client: Any):
        self.notion_client = notion_client
        self.slack_client = slack_client
        self.trigger_obj = NewRecordTrigger("tasks")
        self.name = "New Task Assignment"

    async def trigger(self, event: Dict[str, Any]) -> bool:
        return await self.trigger_obj.should_fire(event)

    async def execute(self, event: Dict[str, Any]) -> Dict[str, Any]:
        task_data = event.get("data", {})

        # Set initial status
        task_data["status"] = TaskStatus.NOT_STARTED.value

        # Auto-assign based on task type
        if "backend" in task_data.get("title", "").lower():
            assignee = await self._find_team_member_by_role("Backend Developer")
        elif "frontend" in task_data.get("title", "").lower():
            assignee = await self._find_team_member_by_role("Frontend Developer")
        elif "testing" in task_data.get("title", "").lower():
            assignee = await self._find_team_member_by_role("QA Engineer")
        else:
            assignee = await self._find_team_member_by_role("Developer")

        if assignee:
            task_data["assignee"] = assignee["id"]

            # Send Slack notification
            await self._send_slack_notification(
                assignee.get("slack_id"), f"New task assigned: {task_data.get('title')}"
            )

        # Update task in Notion
        await self.notion_client.update_page(
            page_id=event.get("page_id"), properties=task_data
        )

        return {
            "success": True,
            "task_id": event.get("page_id"),
            "assignee": assignee.get("name") if assignee else None,
        }

    async def _find_team_member_by_role(self, role: str) -> Optional[Dict]:
        # Query team members database for role
        results = await self.notion_client.query_database(
            database_id="team_members_db",
            filter={"property": "Role", "select": {"equals": role}},
        )
        return results[0] if results else None

    async def _send_slack_notification(self, slack_id: str, message: str):
        if slack_id:
            await self.slack_client.send_message(slack_id, message)

    def get_name(self) -> str:
        return self.name


class TaskStatusChangeAutomation(IAutomation):
    """Handle task status changes and update related features"""

    def __init__(self, notion_client: Any, slack_client: Any):
        self.notion_client = notion_client
        self.slack_client = slack_client
        self.trigger_obj = PropertyChangeTrigger(
            "tasks", "status", new_value="Completed"
        )
        self.name = "Task Status Change Handler"

    async def trigger(self, event: Dict[str, Any]) -> bool:
        return await self.trigger_obj.should_fire(event)

    async def execute(self, event: Dict[str, Any]) -> Dict[str, Any]:
        task_id = event.get("page_id")

        # Get task details
        task = await self.notion_client.get_page(task_id)
        feature_id = (
            task.get("properties", {})
            .get("Feature", {})
            .get("relation", [{}])[0]
            .get("id")
        )

        if feature_id:
            # Check if all tasks for this feature are complete
            all_complete = await self._check_all_tasks_complete(feature_id)

            if all_complete:
                # Update feature status
                await self.notion_client.update_page(
                    page_id=feature_id,
                    properties={
                        "Phase": {"select": {"name": FeaturePhase.DEPLOYED.value}}
                    },
                )

                # Notify project lead
                await self._notify_project_lead(feature_id, "Feature completed!")

        return {
            "success": True,
            "task_id": task_id,
            "feature_updated": bool(feature_id and all_complete),
        }

    async def _check_all_tasks_complete(self, feature_id: str) -> bool:
        tasks = await self.notion_client.query_database(
            database_id="tasks_db",
            filter={"property": "Feature", "relation": {"contains": feature_id}},
        )

        return all(
            task.get("properties", {}).get("Status", {}).get("select", {}).get("name")
            == "Completed"
            for task in tasks
        )

    async def _notify_project_lead(self, feature_id: str, message: str):
        # Get feature and project details
        feature = await self.notion_client.get_page(feature_id)
        project_id = (
            feature.get("properties", {})
            .get("Project", {})
            .get("relation", [{}])[0]
            .get("id")
        )

        if project_id:
            project = await self.notion_client.get_page(project_id)
            lead_id = (
                project.get("properties", {})
                .get("Lead", {})
                .get("people", [{}])[0]
                .get("id")
            )

            if lead_id:
                # Get lead's Slack ID and send notification
                lead = await self.notion_client.get_page(lead_id)
                slack_id = (
                    lead.get("properties", {})
                    .get("Slack ID", {})
                    .get("rich_text", [{}])[0]
                    .get("text", {})
                    .get("content")
                )

                if slack_id:
                    await self.slack_client.send_message(slack_id, message)

    def get_name(self) -> str:
        return self.name


class DefaultTasksForFeatureAutomation(IAutomation):
    """Create default tasks when a new feature is added"""

    def __init__(self, notion_client: Any):
        self.notion_client = notion_client
        self.trigger_obj = NewRecordTrigger("features")
        self.name = "Default Tasks Creation"

    async def trigger(self, event: Dict[str, Any]) -> bool:
        return await self.trigger_obj.should_fire(event)

    async def execute(self, event: Dict[str, Any]) -> Dict[str, Any]:
        feature_id = event.get("page_id")
        feature_data = event.get("data", {})

        default_tasks = [
            {"title": f"Research: {feature_data.get('name')}", "type": "Research"},
            {
                "title": f"Development: {feature_data.get('name')}",
                "type": "Development",
            },
            {"title": f"Testing: {feature_data.get('name')}", "type": "Testing"},
            {
                "title": f"Documentation: {feature_data.get('name')}",
                "type": "Documentation",
            },
        ]

        created_tasks = []
        for task_template in default_tasks:
            task = await self.notion_client.create_page(
                database_id="tasks_db",
                properties={
                    "Title": {"title": [{"text": {"content": task_template["title"]}}]},
                    "Feature": {"relation": [{"id": feature_id}]},
                    "Status": {"select": {"name": TaskStatus.NOT_STARTED.value}},
                    "Description": {
                        "rich_text": [
                            {
                                "text": {
                                    "content": f"Default {task_template['type']} task"
                                }
                            }
                        ]
                    },
                },
            )
            created_tasks.append(task.get("id"))

        # Update feature with linked tasks
        await self.notion_client.update_page(
            page_id=feature_id,
            properties={"Tasks": {"relation": [{"id": tid} for tid in created_tasks]}},
        )

        return {
            "success": True,
            "feature_id": feature_id,
            "tasks_created": len(created_tasks),
            "task_ids": created_tasks,
        }

    def get_name(self) -> str:
        return self.name


# Project Management Automations
class ProjectKickoffAutomation(IAutomation):
    """Handle project kickoff when status changes to Planning"""

    def __init__(self, notion_client: Any, calendar_client: Any):
        self.notion_client = notion_client
        self.calendar_client = calendar_client
        self.trigger_obj = PropertyChangeTrigger(
            "projects", "status", new_value="Planning"
        )
        self.name = "Project Kickoff"

    async def trigger(self, event: Dict[str, Any]) -> bool:
        return await self.trigger_obj.should_fire(event)

    async def execute(self, event: Dict[str, Any]) -> Dict[str, Any]:
        project_id = event.get("page_id")
        project = await self.notion_client.get_page(project_id)

        # Create kickoff meeting page
        meeting_date = datetime.now() + timedelta(
            days=3
        )  # Schedule for 3 days from now

        meeting_page = await self.notion_client.create_page(
            database_id="meetings_db",
            properties={
                "Title": {
                    "title": [
                        {
                            "text": {
                                "content": f"Kickoff: {project.get('properties', {}).get('Name', {}).get('title', [{}])[0].get('text', {}).get('content', 'Project')}"
                            }
                        }
                    ]
                },
                "Project": {"relation": [{"id": project_id}]},
                "Date": {"date": {"start": meeting_date.isoformat()}},
                "Attendees": {
                    "people": project.get("properties", {})
                    .get("Team Members", {})
                    .get("people", [])
                },
            },
        )

        # Create calendar event
        attendees = await self._get_team_emails(
            project.get("properties", {}).get("Team Members", {}).get("people", [])
        )

        calendar_event = await self.calendar_client.create_event(
            title=f"Project Kickoff: {project.get('properties', {}).get('Name', {}).get('title', [{}])[0].get('text', {}).get('content', '')}",
            start_time=meeting_date,
            duration_minutes=60,
            attendees=attendees,
            description=f"Kickoff meeting for project. Notion page: {meeting_page.get('url')}",
        )

        return {
            "success": True,
            "project_id": project_id,
            "meeting_page_id": meeting_page.get("id"),
            "calendar_event_id": calendar_event.get("id"),
        }

    async def _get_team_emails(self, team_members: List[Dict]) -> List[str]:
        emails = []
        for member in team_members:
            person = await self.notion_client.get_page(member.get("id"))
            email = person.get("properties", {}).get("Email", {}).get("email")
            if email:
                emails.append(email)
        return emails

    def get_name(self) -> str:
        return self.name


# Content Processing Automations
class NewMediaProcessingAutomation(IAutomation):
    """Handle new media uploads for processing"""

    def __init__(self, notion_client: Any):
        self.notion_client = notion_client
        self.trigger_obj = NewRecordTrigger("podcasts_videos")
        self.name = "New Media Processing"

    async def trigger(self, event: Dict[str, Any]) -> bool:
        return await self.trigger_obj.should_fire(event)

    async def execute(self, event: Dict[str, Any]) -> Dict[str, Any]:
        media_id = event.get("page_id")

        # Auto-populate fields
        updates = {
            "Upload Date": {"date": {"start": datetime.now().isoformat()}},
            "Status": {"select": {"name": ContentStatus.READY_FOR_PROCESSING.value}},
        }

        await self.notion_client.update_page(page_id=media_id, properties=updates)

        return {
            "success": True,
            "media_id": media_id,
            "status": ContentStatus.READY_FOR_PROCESSING.value,
        }

    def get_name(self) -> str:
        return self.name


class TranscriptCompletionAutomation(IAutomation):
    """Handle transcript completion and update related media"""

    def __init__(self, notion_client: Any, slack_client: Any):
        self.notion_client = notion_client
        self.slack_client = slack_client
        self.trigger_obj = PropertyChangeTrigger(
            "transcripts", "status", new_value="Completed"
        )
        self.name = "Transcript Completion Handler"

    async def trigger(self, event: Dict[str, Any]) -> bool:
        return await self.trigger_obj.should_fire(event)

    async def execute(self, event: Dict[str, Any]) -> Dict[str, Any]:
        transcript_id = event.get("page_id")
        transcript = await self.notion_client.get_page(transcript_id)

        media_id = (
            transcript.get("properties", {})
            .get("Media", {})
            .get("relation", [{}])[0]
            .get("id")
        )

        if media_id:
            # Update media status
            await self.notion_client.update_page(
                page_id=media_id,
                properties={
                    "Status": {
                        "select": {"name": ContentStatus.TRANSCRIPT_READY.value}
                    },
                    "Transcript": {"relation": [{"id": transcript_id}]},
                },
            )

            # Notify content team
            await self.slack_client.send_message(
                channel="#content-team",
                message=f"Transcript ready for media ID: {media_id}",
            )

        return {
            "success": True,
            "transcript_id": transcript_id,
            "media_updated": bool(media_id),
        }

    def get_name(self) -> str:
        return self.name


# Automation Manager (Dependency Inversion)
class AutomationManager:
    """Manages all automations in the system"""

    def __init__(
        self, notion_client: Any, slack_client: Any = None, calendar_client: Any = None
    ):
        self.notion_client = notion_client
        self.slack_client = slack_client
        self.calendar_client = calendar_client
        self.automations: List[IAutomation] = []
        self.running = False

        self._register_automations()

    def _register_automations(self):
        """Register all available automations"""
        # Task automations
        if self.slack_client:
            self.automations.append(
                NewTaskAssignmentAutomation(self.notion_client, self.slack_client)
            )
            self.automations.append(
                TaskStatusChangeAutomation(self.notion_client, self.slack_client)
            )
            self.automations.append(
                TranscriptCompletionAutomation(self.notion_client, self.slack_client)
            )

        self.automations.append(DefaultTasksForFeatureAutomation(self.notion_client))

        # Project automations
        if self.calendar_client:
            self.automations.append(
                ProjectKickoffAutomation(self.notion_client, self.calendar_client)
            )

        # Content automations
        self.automations.append(NewMediaProcessingAutomation(self.notion_client))

    async def process_event(self, event: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Process an event through all automations"""
        results = []

        for automation in self.automations:
            try:
                if await automation.trigger(event):
                    logger.info(f"Triggering automation: {automation.get_name()}")
                    result = await automation.execute(event)

                    # Log the automation execution
                    await self._log_automation(automation.get_name(), event, result)

                    results.append(
                        {"automation": automation.get_name(), "result": result}
                    )
            except Exception as e:
                logger.error(f"Error in automation {automation.get_name()}: {str(e)}")
                await self._log_automation(
                    automation.get_name(), event, {"success": False, "error": str(e)}
                )

        return results

    async def _log_automation(
        self, name: str, event: Dict[str, Any], result: Dict[str, Any]
    ):
        """Log automation execution"""
        log_entry = AutomationLog(
            id=f"log_{datetime.now().timestamp()}",
            automation_name=name,
            trigger_type=event.get("type", "unknown"),
            action_type=event.get("action", "unknown"),
            status="success" if result.get("success") else "failed",
            error_message=result.get("error"),
            affected_entities=result.get("affected_entities", []),
            execution_time_ms=result.get("execution_time", 0),
            created_at=datetime.now(),
            updated_at=datetime.now(),
        )

        await self.notion_client.create_page(
            database_id="automation_logs_db",
            properties=log_entry.to_notion_properties(),
        )

    async def start(self):
        """Start the automation manager"""
        self.running = True
        logger.info(
            f"Automation Manager started with {len(self.automations)} automations"
        )

    async def stop(self):
        """Stop the automation manager"""
        self.running = False
        logger.info("Automation Manager stopped")
