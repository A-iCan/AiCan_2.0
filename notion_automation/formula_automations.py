"""
Formula-Based Automations for [A]iCan Notion System
Implements advanced notifications, dynamic tracking, and intelligent automation
"""

from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta, date
from dataclasses import dataclass
from enum import Enum
from abc import ABC, abstractmethod
import asyncio
import logging
from collections import defaultdict

from database_schema import (
    TaskStatus, ProjectStatus, Task, Project, Feature,
    TeamMember, AutomationLog
)


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Single Responsibility: Each formula has one calculation purpose
class IFormula(ABC):
    """Interface for formula calculations"""
    
    @abstractmethod
    async def calculate(self, context: Dict[str, Any]) -> Any:
        """Calculate the formula result"""
        pass
    
    @abstractmethod
    def get_name(self) -> str:
        """Get formula name"""
        pass


class INotification(ABC):
    """Interface for notification systems"""
    
    @abstractmethod
    async def send(self, recipient: str, message: str, data: Dict[str, Any]) -> bool:
        """Send a notification"""
        pass


# Formula Implementations
class ProgressCalculationFormula(IFormula):
    """Calculate project progress based on task completion"""
    
    def __init__(self):
        self.name = "Project Progress Calculator"
    
    async def calculate(self, context: Dict[str, Any]) -> float:
        tasks = context.get("tasks", [])
        if not tasks:
            return 0.0
        
        completed_tasks = [
            t for t in tasks 
            if t.get("status") == TaskStatus.COMPLETED.value
        ]
        
        return (len(completed_tasks) / len(tasks)) * 100
    
    def get_name(self) -> str:
        return self.name


class TimeTrackingFormula(IFormula):
    """Calculate time spent on tasks"""
    
    def __init__(self):
        self.name = "Time Tracking Calculator"
    
    async def calculate(self, context: Dict[str, Any]) -> Dict[str, float]:
        start_time = context.get("start_time")
        end_time = context.get("end_time")
        
        if not start_time:
            return {"duration": 0.0, "billable": 0.0}
        
        if not end_time:
            end_time = datetime.now()
        
        duration = (end_time - start_time).total_seconds() / 3600  # Convert to hours
        
        # Calculate billable hours (exclude breaks, meetings)
        billable_rate = context.get("billable_rate", 0.85)  # 85% billable by default
        billable = duration * billable_rate
        
        return {
            "duration": round(duration, 2),
            "billable": round(billable, 2)
        }
    
    def get_name(self) -> str:
        return self.name


class DueDateAlertFormula(IFormula):
    """Calculate which tasks need alerts based on due dates"""
    
    def __init__(self):
        self.name = "Due Date Alert Calculator"
    
    async def calculate(self, context: Dict[str, Any]) -> Dict[str, List[Dict]]:
        tasks = context.get("tasks", [])
        current_date = datetime.now().date()
        
        alerts = {
            "overdue": [],
            "due_today": [],
            "due_this_week": [],
            "upcoming": []
        }
        
        for task in tasks:
            if task.get("status") == TaskStatus.COMPLETED.value:
                continue
            
            due_date = task.get("due_date")
            if not due_date:
                continue
            
            if isinstance(due_date, str):
                due_date = datetime.fromisoformat(due_date).date()
            elif isinstance(due_date, datetime):
                due_date = due_date.date()
            
            days_until_due = (due_date - current_date).days
            
            if days_until_due < 0:
                alerts["overdue"].append(task)
            elif days_until_due == 0:
                alerts["due_today"].append(task)
            elif days_until_due <= 7:
                alerts["due_this_week"].append(task)
            elif days_until_due <= 14:
                alerts["upcoming"].append(task)
        
        return alerts
    
    def get_name(self) -> str:
        return self.name


class TeamWorkloadFormula(IFormula):
    """Calculate team member workload distribution"""
    
    def __init__(self):
        self.name = "Team Workload Calculator"
    
    async def calculate(self, context: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        team_members = context.get("team_members", [])
        tasks = context.get("tasks", [])
        
        workload = defaultdict(lambda: {
            "total_tasks": 0,
            "in_progress": 0,
            "not_started": 0,
            "blocked": 0,
            "estimated_hours": 0.0,
            "capacity_percentage": 0.0
        })
        
        # Calculate task distribution
        for task in tasks:
            assignee = task.get("assignee")
            if not assignee:
                continue
            
            workload[assignee]["total_tasks"] += 1
            
            status = task.get("status")
            if status == TaskStatus.IN_PROGRESS.value:
                workload[assignee]["in_progress"] += 1
            elif status == TaskStatus.NOT_STARTED.value:
                workload[assignee]["not_started"] += 1
            elif status == TaskStatus.BLOCKED.value:
                workload[assignee]["blocked"] += 1
            
            estimated_hours = task.get("estimated_hours", 0)
            workload[assignee]["estimated_hours"] += estimated_hours
        
        # Calculate capacity percentage (assuming 40 hours per week)
        for member_id, stats in workload.items():
            weekly_capacity = 40.0
            stats["capacity_percentage"] = min(
                (stats["estimated_hours"] / weekly_capacity) * 100,
                100.0
            )
        
        return dict(workload)
    
    def get_name(self) -> str:
        return self.name


class VelocityFormula(IFormula):
    """Calculate team velocity and project completion estimates"""
    
    def __init__(self):
        self.name = "Velocity Calculator"
    
    async def calculate(self, context: Dict[str, Any]) -> Dict[str, Any]:
        completed_tasks = context.get("completed_tasks", [])
        period_days = context.get("period_days", 14)  # Default 2-week sprint
        
        # Group tasks by completion date
        tasks_by_period = defaultdict(list)
        cutoff_date = datetime.now() - timedelta(days=period_days * 3)  # Look at last 3 periods
        
        for task in completed_tasks:
            completed_date = task.get("completed_date")
            if not completed_date:
                continue
            
            if isinstance(completed_date, str):
                completed_date = datetime.fromisoformat(completed_date)
            
            if completed_date < cutoff_date:
                continue
            
            period_key = completed_date.date() // timedelta(days=period_days)
            tasks_by_period[period_key].append(task)
        
        # Calculate velocity metrics
        if not tasks_by_period:
            return {
                "average_velocity": 0,
                "current_velocity": 0,
                "velocity_trend": "stable",
                "estimated_completion": None
            }
        
        velocities = [len(tasks) for tasks in tasks_by_period.values()]
        average_velocity = sum(velocities) / len(velocities)
        current_velocity = velocities[-1] if velocities else 0
        
        # Determine trend
        if len(velocities) >= 2:
            if velocities[-1] > velocities[-2] * 1.1:
                trend = "increasing"
            elif velocities[-1] < velocities[-2] * 0.9:
                trend = "decreasing"
            else:
                trend = "stable"
        else:
            trend = "insufficient_data"
        
        # Estimate completion
        remaining_tasks = context.get("remaining_tasks", 0)
        if average_velocity > 0:
            periods_to_complete = remaining_tasks / average_velocity
            estimated_completion = datetime.now() + timedelta(days=periods_to_complete * period_days)
        else:
            estimated_completion = None
        
        return {
            "average_velocity": round(average_velocity, 1),
            "current_velocity": current_velocity,
            "velocity_trend": trend,
            "estimated_completion": estimated_completion.isoformat() if estimated_completion else None
        }
    
    def get_name(self) -> str:
        return self.name


# Enhanced Notification System
class EmailNotification(INotification):
    """Send email notifications with rich formatting"""
    
    def __init__(self, email_client: Any):
        self.email_client = email_client
    
    async def send(self, recipient: str, message: str, data: Dict[str, Any]) -> bool:
        try:
            # Format email with data
            html_content = self._format_html(message, data)
            
            await self.email_client.send_email(
                to=recipient,
                subject=data.get("subject", "Notion Automation Notification"),
                html=html_content,
                text=message
            )
            return True
        except Exception as e:
            logger.error(f"Failed to send email: {str(e)}")
            return False
    
    def _format_html(self, message: str, data: Dict[str, Any]) -> str:
        """Format HTML email content"""
        html = f"""
        <html>
            <body style="font-family: Arial, sans-serif;">
                <h2>{data.get('subject', 'Notification')}</h2>
                <p>{message}</p>
        """
        
        if "tasks" in data:
            html += "<h3>Tasks:</h3><ul>"
            for task in data["tasks"]:
                html += f"<li>{task.get('title')} - {task.get('status')}</li>"
            html += "</ul>"
        
        if "metrics" in data:
            html += "<h3>Metrics:</h3><ul>"
            for key, value in data["metrics"].items():
                html += f"<li><strong>{key}:</strong> {value}</li>"
            html += "</ul>"
        
        html += """
            </body>
        </html>
        """
        return html


class SlackNotification(INotification):
    """Send Slack notifications with formatting"""
    
    def __init__(self, slack_client: Any):
        self.slack_client = slack_client
    
    async def send(self, recipient: str, message: str, data: Dict[str, Any]) -> bool:
        try:
            blocks = self._format_blocks(message, data)
            
            await self.slack_client.send_message(
                channel=recipient,
                text=message,
                blocks=blocks
            )
            return True
        except Exception as e:
            logger.error(f"Failed to send Slack message: {str(e)}")
            return False
    
    def _format_blocks(self, message: str, data: Dict[str, Any]) -> List[Dict]:
        """Format Slack blocks for rich messaging"""
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": data.get("subject", "Notification")
                }
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": message
                }
            }
        ]
        
        if "tasks" in data:
            task_text = "*Tasks:*\n"
            for task in data["tasks"][:5]:  # Limit to 5 tasks
                task_text += f"• {task.get('title')} - _{task.get('status')}_\n"
            
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": task_text
                }
            })
        
        if "metrics" in data:
            fields = []
            for key, value in list(data["metrics"].items())[:10]:  # Limit to 10 metrics
                fields.append({
                    "type": "mrkdwn",
                    "text": f"*{key}:*\n{value}"
                })
            
            blocks.append({
                "type": "section",
                "fields": fields
            })
        
        return blocks


# Formula-Based Automation Manager
class FormulaAutomationManager:
    """Manages formula-based automations and notifications"""
    
    def __init__(self, notion_client: Any, email_client: Any = None, 
                 slack_client: Any = None):
        self.notion_client = notion_client
        self.formulas: Dict[str, IFormula] = {}
        self.notifications: Dict[str, INotification] = {}
        
        self._register_formulas()
        self._register_notifications(email_client, slack_client)
    
    def _register_formulas(self):
        """Register available formulas"""
        formulas = [
            ProgressCalculationFormula(),
            TimeTrackingFormula(),
            DueDateAlertFormula(),
            TeamWorkloadFormula(),
            VelocityFormula()
        ]
        
        for formula in formulas:
            self.formulas[formula.get_name()] = formula
    
    def _register_notifications(self, email_client: Any, slack_client: Any):
        """Register notification channels"""
        if email_client:
            self.notifications["email"] = EmailNotification(email_client)
        if slack_client:
            self.notifications["slack"] = SlackNotification(slack_client)
    
    async def calculate_formula(self, formula_name: str, 
                               context: Dict[str, Any]) -> Any:
        """Calculate a specific formula"""
        formula = self.formulas.get(formula_name)
        if not formula:
            raise ValueError(f"Formula '{formula_name}' not found")
        
        return await formula.calculate(context)
    
    async def send_notification(self, channel: str, recipient: str, 
                               message: str, data: Dict[str, Any]) -> bool:
        """Send a notification through specified channel"""
        notifier = self.notifications.get(channel)
        if not notifier:
            logger.warning(f"Notification channel '{channel}' not configured")
            return False
        
        return await notifier.send(recipient, message, data)
    
    async def run_weekly_summary(self) -> Dict[str, Any]:
        """Generate and send weekly project summary"""
        projects = await self.notion_client.query_database(
            database_id="projects_db",
            filter={"property": "Status", "select": {"does_not_equal": "Completed"}}
        )
        
        summaries = []
        
        for project in projects:
            project_id = project.get("id")
            
            # Get all tasks for this project
            features = await self._get_project_features(project_id)
            all_tasks = []
            
            for feature in features:
                tasks = await self._get_feature_tasks(feature.get("id"))
                all_tasks.extend(tasks)
            
            # Calculate progress
            progress = await self.calculate_formula(
                "Project Progress Calculator",
                {"tasks": all_tasks}
            )
            
            # Calculate velocity
            completed_tasks = [
                t for t in all_tasks 
                if t.get("status") == TaskStatus.COMPLETED.value
            ]
            
            velocity = await self.calculate_formula(
                "Velocity Calculator",
                {
                    "completed_tasks": completed_tasks,
                    "remaining_tasks": len([
                        t for t in all_tasks 
                        if t.get("status") != TaskStatus.COMPLETED.value
                    ])
                }
            )
            
            summary = {
                "project_name": project.get("properties", {}).get("Name", {}).get("title", [{}])[0].get("text", {}).get("content", ""),
                "progress": progress,
                "total_tasks": len(all_tasks),
                "completed_tasks": len(completed_tasks),
                "velocity": velocity
            }
            
            summaries.append(summary)
            
            # Update project progress in Notion
            await self.notion_client.update_page(
                page_id=project_id,
                properties={"Progress": {"number": progress}}
            )
        
        # Send summary emails to stakeholders
        for summary in summaries:
            message = f"""
            Project: {summary['project_name']}
            Progress: {summary['progress']:.1f}%
            Tasks: {summary['completed_tasks']}/{summary['total_tasks']} completed
            Velocity: {summary['velocity']['average_velocity']} tasks/sprint
            Trend: {summary['velocity']['velocity_trend']}
            """
            
            if summary['velocity']['estimated_completion']:
                message += f"\nEstimated Completion: {summary['velocity']['estimated_completion']}"
            
            await self.send_notification(
                "email",
                "stakeholders@company.com",
                message,
                {
                    "subject": f"Weekly Summary: {summary['project_name']}",
                    "metrics": summary
                }
            )
        
        return {
            "projects_processed": len(summaries),
            "summaries": summaries
        }
    
    async def run_daily_alerts(self) -> Dict[str, Any]:
        """Generate and send daily task alerts"""
        team_members = await self.notion_client.query_database(
            database_id="team_members_db"
        )
        
        alerts_sent = 0
        
        for member in team_members:
            member_id = member.get("id")
            member_tasks = await self._get_member_tasks(member_id)
            
            # Calculate due date alerts
            alerts = await self.calculate_formula(
                "Due Date Alert Calculator",
                {"tasks": member_tasks}
            )
            
            # Skip if no alerts
            if not any(alerts.values()):
                continue
            
            # Format message
            message = f"Daily Task Alert for {member.get('properties', {}).get('Name', {}).get('title', [{}])[0].get('text', {}).get('content', '')}\n\n"
            
            if alerts["overdue"]:
                message += f"🔴 OVERDUE: {len(alerts['overdue'])} tasks\n"
            if alerts["due_today"]:
                message += f"🟡 DUE TODAY: {len(alerts['due_today'])} tasks\n"
            if alerts["due_this_week"]:
                message += f"🟢 DUE THIS WEEK: {len(alerts['due_this_week'])} tasks\n"
            
            # Send via Slack if available
            slack_id = member.get("properties", {}).get("Slack ID", {}).get("rich_text", [{}])[0].get("text", {}).get("content")
            if slack_id and "slack" in self.notifications:
                await self.send_notification(
                    "slack",
                    slack_id,
                    message,
                    {
                        "subject": "Daily Task Alert",
                        "tasks": alerts["overdue"] + alerts["due_today"]
                    }
                )
                alerts_sent += 1
        
        return {
            "alerts_sent": alerts_sent,
            "team_members_processed": len(team_members)
        }
    
    async def _get_project_features(self, project_id: str) -> List[Dict]:
        """Get all features for a project"""
        return await self.notion_client.query_database(
            database_id="features_db",
            filter={"property": "Project", "relation": {"contains": project_id}}
        )
    
    async def _get_feature_tasks(self, feature_id: str) -> List[Dict]:
        """Get all tasks for a feature"""
        return await self.notion_client.query_database(
            database_id="tasks_db",
            filter={"property": "Feature", "relation": {"contains": feature_id}}
        )
    
    async def _get_member_tasks(self, member_id: str) -> List[Dict]:
        """Get all tasks for a team member"""
        return await self.notion_client.query_database(
            database_id="tasks_db",
            filter={"property": "Assignee", "people": {"contains": member_id}}
        )