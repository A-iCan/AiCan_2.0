#!/usr/bin/env python3
"""
CEO Task Handler - Interface for CEO-level operations

This module provides a high-level interface for submitting and managing
CEO-level tasks through the Master Orchestrator Tu Agent.
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

from .master_orchestrator_tu import (
    CEOTask,
    CEOTaskType,
    MasterOrchestratorTu,
    TaskPriority,
    create_ceo_task,
    create_master_orchestrator_tu,
)


class CEOTaskHandler:
    """
    High-level interface for CEO task operations
    """

    def __init__(self):
        self.tu_orchestrator = create_master_orchestrator_tu()
        self.logger = logging.getLogger(__name__)
        self.task_history_file = Path("data/ceo_task_history.json")
        self.task_history_file.parent.mkdir(parents=True, exist_ok=True)

    async def submit_strategic_planning_task(
        self,
        title: str,
        description: str,
        stakeholders: List[str],
        deadline: Optional[datetime] = None,
        priority: TaskPriority = TaskPriority.HIGH,
    ) -> Dict[str, Any]:
        """Submit a strategic planning task"""

        task = create_ceo_task(
            title=title,
            description=description,
            task_type=CEOTaskType.STRATEGIC_PLANNING,
            priority=priority,
            stakeholders=stakeholders,
            deadline=deadline,
            context={
                "requires_board_approval": len(stakeholders) > 5,
                "strategic_impact": "high",
                "cross_functional": True,
            },
            resource_requirements={
                "agents": ["strategic_analysis", "planning", "communication"],
                "tools": ["notion_api", "analytics_platform"],
                "budget": 50000,
            },
            success_criteria=[
                "Strategic plan document completed",
                "Stakeholder approval obtained",
                "Implementation roadmap defined",
                "Resource allocation approved",
            ],
        )

        decision = await self.tu_orchestrator.handle_ceo_task(task)

        result = {
            "task_id": task.task_id,
            "decision_id": decision.decision_id,
            "status": "submitted",
            "decision_type": decision.decision_type.value,
            "confidence": decision.confidence,
            "assigned_agents": decision.assigned_agents,
            "estimated_completion": decision.estimated_completion.isoformat(),
            "monitoring_link": f"/monitor/task/{task.task_id}",
        }

        await self._save_task_history(task, decision)

        return result

    async def submit_resource_allocation_task(
        self,
        title: str,
        description: str,
        resource_type: str,
        budget_amount: float,
        departments: List[str],
        deadline: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """Submit a resource allocation task"""

        task = create_ceo_task(
            title=title,
            description=description,
            task_type=CEOTaskType.RESOURCE_ALLOCATION,
            priority=(
                TaskPriority.HIGH if budget_amount > 100000 else TaskPriority.MEDIUM
            ),
            stakeholders=departments + ["finance", "operations"],
            deadline=deadline,
            context={
                "resource_type": resource_type,
                "budget_amount": budget_amount,
                "departments_affected": departments,
                "requires_financial_approval": budget_amount > 50000,
            },
            resource_requirements={
                "agents": ["resource_management", "financial_analysis", "optimization"],
                "tools": ["analytics_platform", "financial_system"],
                "budget": min(budget_amount * 0.05, 10000),  # 5% of allocation, max 10k
            },
            success_criteria=[
                "Resource allocation plan approved",
                "Budget distributed according to plan",
                "Department heads notified",
                "Implementation timeline established",
            ],
        )

        decision = await self.tu_orchestrator.handle_ceo_task(task)

        result = {
            "task_id": task.task_id,
            "decision_id": decision.decision_id,
            "status": "submitted",
            "resource_type": resource_type,
            "budget_amount": budget_amount,
            "decision_type": decision.decision_type.value,
            "confidence": decision.confidence,
            "assigned_agents": decision.assigned_agents,
            "estimated_completion": decision.estimated_completion.isoformat(),
        }

        await self._save_task_history(task, decision)

        return result

    async def submit_crisis_management_task(
        self,
        title: str,
        description: str,
        severity: str,
        affected_systems: List[str],
        immediate_actions_needed: List[str],
    ) -> Dict[str, Any]:
        """Submit a crisis management task"""

        priority = (
            TaskPriority.CRITICAL if severity == "critical" else TaskPriority.HIGH
        )

        task = create_ceo_task(
            title=title,
            description=description,
            task_type=CEOTaskType.CRISIS_MANAGEMENT,
            priority=priority,
            stakeholders=["executive_team", "operations", "communications", "legal"],
            deadline=datetime.now() + timedelta(hours=4),  # 4-hour response time
            context={
                "severity": severity,
                "affected_systems": affected_systems,
                "immediate_actions": immediate_actions_needed,
                "media_attention": severity == "critical",
                "customer_impact": True,
            },
            resource_requirements={
                "agents": ["crisis_response", "communication", "technical_support"],
                "tools": [
                    "monitoring_dashboard",
                    "communication_tools",
                    "incident_management",
                ],
                "budget": 25000,
            },
            success_criteria=[
                "Crisis contained within 4 hours",
                "Root cause identified",
                "Customer communication sent",
                "Recovery plan implemented",
                "Post-mortem scheduled",
            ],
        )

        decision = await self.tu_orchestrator.handle_ceo_task(task)

        result = {
            "task_id": task.task_id,
            "decision_id": decision.decision_id,
            "status": "urgent_processing",
            "severity": severity,
            "decision_type": decision.decision_type.value,
            "confidence": decision.confidence,
            "assigned_agents": decision.assigned_agents,
            "estimated_resolution": decision.estimated_completion.isoformat(),
            "crisis_hotline": f"/crisis/hotline/{task.task_id}",
        }

        await self._save_task_history(task, decision)

        return result

    async def submit_performance_review_task(
        self,
        title: str,
        description: str,
        review_type: str,
        departments: List[str],
        metrics_required: List[str],
        review_period: str,
    ) -> Dict[str, Any]:
        """Submit a performance review task"""

        task = create_ceo_task(
            title=title,
            description=description,
            task_type=CEOTaskType.PERFORMANCE_REVIEW,
            priority=TaskPriority.MEDIUM,
            stakeholders=departments + ["hr", "analytics"],
            deadline=datetime.now() + timedelta(weeks=2),
            context={
                "review_type": review_type,
                "review_period": review_period,
                "metrics_required": metrics_required,
                "comparative_analysis": True,
            },
            resource_requirements={
                "agents": ["data_analysis", "reporting", "performance_assessment"],
                "tools": ["analytics_platform", "hr_system", "reporting_tools"],
                "budget": 15000,
            },
            success_criteria=[
                "Performance data collected",
                "Analysis completed",
                "Recommendations generated",
                "Report delivered to stakeholders",
                "Action items identified",
            ],
        )

        decision = await self.tu_orchestrator.handle_ceo_task(task)

        result = {
            "task_id": task.task_id,
            "decision_id": decision.decision_id,
            "status": "submitted",
            "review_type": review_type,
            "review_period": review_period,
            "decision_type": decision.decision_type.value,
            "confidence": decision.confidence,
            "assigned_agents": decision.assigned_agents,
            "estimated_completion": decision.estimated_completion.isoformat(),
        }

        await self._save_task_history(task, decision)

        return result

    async def submit_innovation_initiative_task(
        self,
        title: str,
        description: str,
        innovation_type: str,
        target_market: str,
        investment_required: float,
        timeline_months: int,
    ) -> Dict[str, Any]:
        """Submit an innovation initiative task"""

        task = create_ceo_task(
            title=title,
            description=description,
            task_type=CEOTaskType.INNOVATION_INITIATIVES,
            priority=(
                TaskPriority.HIGH
                if investment_required > 500000
                else TaskPriority.MEDIUM
            ),
            stakeholders=[
                "innovation_team",
                "product",
                "engineering",
                "marketing",
                "finance",
            ],
            deadline=datetime.now() + timedelta(days=30),  # 30-day planning window
            context={
                "innovation_type": innovation_type,
                "target_market": target_market,
                "investment_required": investment_required,
                "timeline_months": timeline_months,
                "market_research_needed": True,
                "technical_feasibility_required": True,
            },
            resource_requirements={
                "agents": [
                    "innovation",
                    "research",
                    "technical_analysis",
                    "market_analysis",
                ],
                "tools": ["research_tools", "analytics_platform", "project_management"],
                "budget": min(
                    investment_required * 0.1, 100000
                ),  # 10% for planning, max 100k
            },
            success_criteria=[
                "Market research completed",
                "Technical feasibility confirmed",
                "Business case developed",
                "Investment plan approved",
                "Project roadmap created",
            ],
        )

        decision = await self.tu_orchestrator.handle_ceo_task(task)

        result = {
            "task_id": task.task_id,
            "decision_id": decision.decision_id,
            "status": "submitted",
            "innovation_type": innovation_type,
            "investment_required": investment_required,
            "timeline_months": timeline_months,
            "decision_type": decision.decision_type.value,
            "confidence": decision.confidence,
            "assigned_agents": decision.assigned_agents,
            "estimated_completion": decision.estimated_completion.isoformat(),
        }

        await self._save_task_history(task, decision)

        return result

    async def get_task_status(self, task_id: str) -> Dict[str, Any]:
        """Get current status of a CEO task"""

        # Check pending tasks
        if task_id in self.tu_orchestrator.pending_tasks:
            task = self.tu_orchestrator.pending_tasks[task_id]
            return {
                "task_id": task_id,
                "status": task.status,
                "title": task.title,
                "task_type": task.task_type.value,
                "priority": task.priority.value,
                "created_at": task.created_at.isoformat(),
                "deadline": task.deadline.isoformat() if task.deadline else None,
                "progress": "pending_execution",
            }

        # Check completed tasks
        if task_id in self.tu_orchestrator.completed_tasks:
            task = self.tu_orchestrator.completed_tasks[task_id]
            return {
                "task_id": task_id,
                "status": task.status,
                "title": task.title,
                "task_type": task.task_type.value,
                "priority": task.priority.value,
                "created_at": task.created_at.isoformat(),
                "deadline": task.deadline.isoformat() if task.deadline else None,
                "progress": "completed",
            }

        return {
            "task_id": task_id,
            "status": "not_found",
            "message": "Task not found in system",
        }

    async def get_executive_summary(self) -> Dict[str, Any]:
        """Get executive summary of all CEO tasks and system status"""

        dashboard = self.tu_orchestrator.get_executive_dashboard()

        summary = {
            "timestamp": datetime.now().isoformat(),
            "system_status": dashboard["system_overview"],
            "performance_overview": {
                "tasks_processed_today": self._count_tasks_by_date(
                    datetime.now().date()
                ),
                "success_rate": dashboard["performance_metrics"]["success_rate"],
                "average_completion_time": dashboard["performance_metrics"][
                    "average_completion_time"
                ],
                "agent_utilization": dashboard["resource_status"]["agent_utilization"],
            },
            "active_tasks": {
                "pending": len(self.tu_orchestrator.pending_tasks),
                "by_priority": self._group_tasks_by_priority(),
                "by_type": self._group_tasks_by_type(),
            },
            "recent_decisions": dashboard["recent_decisions"],
            "recommendations": self._generate_executive_recommendations(),
        }

        return summary

    async def get_ceo_capabilities(self) -> Dict[str, Any]:
        """Get current CEO capabilities and system access"""

        return {
            "master_orchestrator_status": (
                "active" if self.tu_orchestrator.is_active else "inactive"
            ),
            "ceo_capabilities": self.tu_orchestrator.ceo_capabilities,
            "available_task_types": [task_type.value for task_type in CEOTaskType],
            "system_access": {
                "agents": list(self.tu_orchestrator.available_agents.keys()),
                "tools": list(self.tu_orchestrator.system_tools.keys()),
                "information_sources": list(
                    self.tu_orchestrator.information_sources.keys()
                ),
            },
            "decision_authority": [
                "Strategic planning approval",
                "Resource allocation decisions",
                "Crisis management coordination",
                "Performance review oversight",
                "Innovation initiative approval",
                "System-wide orchestration",
            ],
            "integration_status": {
                "notion_integration": "active",
                "github_integration": "active",
                "monitoring_systems": "active",
                "communication_tools": "active",
            },
        }

    async def _save_task_history(self, task: CEOTask, decision: Any):
        """Save task history for audit and analysis"""

        history_entry = {
            "timestamp": datetime.now().isoformat(),
            "task": task.to_dict(),
            "decision": {
                "decision_id": decision.decision_id,
                "decision_type": decision.decision_type.value,
                "reasoning": decision.reasoning,
                "confidence": decision.confidence,
                "assigned_agents": decision.assigned_agents,
            },
        }

        try:
            # Read existing history
            if self.task_history_file.exists():
                with open(self.task_history_file, "r") as f:
                    history = json.load(f)
            else:
                history = []

            # Add new entry
            history.append(history_entry)

            # Keep only last 1000 entries
            if len(history) > 1000:
                history = history[-1000:]

            # Save updated history
            with open(self.task_history_file, "w") as f:
                json.dump(history, f, indent=2, default=str)

        except Exception as e:
            self.logger.error(f"Failed to save task history: {e}")

    def _count_tasks_by_date(self, date) -> int:
        """Count tasks created on a specific date"""
        count = 0
        for task in self.tu_orchestrator.pending_tasks.values():
            if task.created_at.date() == date:
                count += 1
        for task in self.tu_orchestrator.completed_tasks.values():
            if task.created_at.date() == date:
                count += 1
        return count

    def _group_tasks_by_priority(self) -> Dict[str, int]:
        """Group active tasks by priority"""
        priority_groups = {}
        for task in self.tu_orchestrator.pending_tasks.values():
            priority = task.priority.value
            priority_groups[priority] = priority_groups.get(priority, 0) + 1
        return priority_groups

    def _group_tasks_by_type(self) -> Dict[str, int]:
        """Group active tasks by type"""
        type_groups = {}
        for task in self.tu_orchestrator.pending_tasks.values():
            task_type = task.task_type.value
            type_groups[task_type] = type_groups.get(task_type, 0) + 1
        return type_groups

    def _generate_executive_recommendations(self) -> List[str]:
        """Generate executive recommendations based on current state"""
        recommendations = []

        # Check system utilization
        utilization = self.tu_orchestrator._calculate_current_utilization()
        if utilization > 0.8:
            recommendations.append(
                "Consider adding more agent capacity due to high utilization"
            )

        # Check pending task priority distribution
        priority_groups = self._group_tasks_by_priority()
        if priority_groups.get("critical", 0) > 0:
            recommendations.append("Critical tasks require immediate attention")

        # Check performance metrics
        if self.tu_orchestrator.performance_metrics["success_rate"] < 0.9:
            recommendations.append("Success rate below target - review processes")

        return recommendations


# Factory function
def create_ceo_task_handler() -> CEOTaskHandler:
    """Create CEO Task Handler instance"""
    return CEOTaskHandler()
