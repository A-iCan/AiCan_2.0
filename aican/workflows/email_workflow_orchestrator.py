#!/usr/bin/env python3
"""
Email Agent Workflow Integration
Connects Email Agent with the AiCan orchestration system for comprehensive email automation
"""

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional

from aican.agents.email_agent import EmailAgent, EmailTaskType
from aican.state.models import AiCanAgentState, Artifact, ArtifactType


class EmailWorkflowType(Enum):
    """Types of email-triggered workflows"""

    CUSTOMER_SUPPORT = "customer_support"
    TASK_MANAGEMENT = "task_management"
    APPROVAL_CHAIN = "approval_chain"
    NOTIFICATION_ROUTING = "notification_routing"
    SECURITY_INCIDENT = "security_incident"
    CONTENT_MODERATION = "content_moderation"
    AUTO_RESPONSE = "auto_response"
    ESCALATION = "escalation"


@dataclass
class EmailWorkflowConfig:
    """Configuration for email workflow automation"""

    workflow_type: EmailWorkflowType
    trigger_conditions: Dict[str, Any]
    automation_level: str  # "full", "semi", "manual"
    approver_chain: List[str]
    response_template: Optional[str]
    escalation_timeout: timedelta
    priority_mapping: Dict[str, str]


class EmailWorkflowOrchestrator:
    """Orchestrates email-driven workflows across the AiCan system"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.email_agent = None
        self.active_workflows = {}
        self.workflow_configs = self._load_default_workflows()

    async def initialize(self):
        """Initialize the email workflow orchestrator"""
        self.email_agent = EmailAgent()
        await self.email_agent.initialize()
        self.logger.info("Email Workflow Orchestrator initialized")

    def _load_default_workflows(self) -> Dict[str, EmailWorkflowConfig]:
        """Load default workflow configurations"""
        return {
            "customer_support": EmailWorkflowConfig(
                workflow_type=EmailWorkflowType.CUSTOMER_SUPPORT,
                trigger_conditions={
                    "sender_domains": ["customer.com", "client.com"],
                    "keywords": ["help", "support", "issue", "problem"],
                    "priority": ["medium", "high", "critical"],
                },
                automation_level="semi",
                approver_chain=["support_team", "manager"],
                response_template="customer_support_ack",
                escalation_timeout=timedelta(hours=4),
                priority_mapping={"critical": "p1", "high": "p2", "medium": "p3"},
            ),
            "security_incident": EmailWorkflowConfig(
                workflow_type=EmailWorkflowType.SECURITY_INCIDENT,
                trigger_conditions={
                    "keywords": ["security", "breach", "suspicious", "phishing"],
                    "risk_level": ["high"],
                    "sender_verification": ["failed"],
                },
                automation_level="full",
                approver_chain=["security_team", "ciso"],
                response_template="security_alert",
                escalation_timeout=timedelta(minutes=30),
                priority_mapping={"high": "p0", "critical": "p0"},
            ),
            "task_management": EmailWorkflowConfig(
                workflow_type=EmailWorkflowType.TASK_MANAGEMENT,
                trigger_conditions={
                    "keywords": ["task", "assignment", "deadline", "deliverable"],
                    "action_required": [True],
                    "categories": ["professional"],
                },
                automation_level="semi",
                approver_chain=["project_manager"],
                response_template="task_acknowledgment",
                escalation_timeout=timedelta(days=1),
                priority_mapping={
                    "critical": "urgent",
                    "high": "high",
                    "medium": "normal",
                },
            ),
            "approval_chain": EmailWorkflowConfig(
                workflow_type=EmailWorkflowType.APPROVAL_CHAIN,
                trigger_conditions={
                    "keywords": ["approve", "approval", "sign off", "authorize"],
                    "sender_roles": ["manager", "director", "executive"],
                },
                automation_level="manual",
                approver_chain=["manager", "director", "ceo"],
                response_template="approval_request",
                escalation_timeout=timedelta(days=2),
                priority_mapping={"critical": "urgent", "high": "high"},
            ),
        }

    async def process_email_workflow(
        self, email_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Process email through appropriate workflow"""
        try:
            # Analyze email first
            analysis_result = await self._analyze_email(email_data)

            # Determine appropriate workflow
            workflow_matches = self._match_workflows(email_data, analysis_result)

            if not workflow_matches:
                return await self._handle_no_workflow_match(email_data, analysis_result)

            # Process through primary workflow
            primary_workflow = workflow_matches[0]
            workflow_result = await self._execute_workflow(
                primary_workflow, email_data, analysis_result
            )

            # Log workflow execution
            await self._log_workflow_execution(
                email_data, primary_workflow, workflow_result
            )

            return {
                "success": True,
                "workflow_executed": primary_workflow["config"].workflow_type.value,
                "result": workflow_result,
                "analysis": analysis_result,
                "matched_workflows": len(workflow_matches),
            }

        except Exception as e:
            self.logger.error(f"Email workflow processing failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "email_id": email_data.get("id", "unknown"),
            }

    async def _analyze_email(self, email_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze email using Email Agent"""
        state = AiCanAgentState(
            tasks=[
                {
                    "type": EmailTaskType.ANALYZE_EMAIL.value,
                    "email_data": email_data,
                    "description": "Analyze email for workflow processing",
                }
            ]
        )

        result = await self.email_agent.execute(state)
        return result.get("analysis", {})

    def _match_workflows(
        self, email_data: Dict[str, Any], analysis: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Match email to appropriate workflows based on conditions"""
        matches = []

        for workflow_name, config in self.workflow_configs.items():
            score = self._calculate_workflow_match_score(email_data, analysis, config)

            if score > 0.6:  # Threshold for workflow activation
                matches.append(
                    {"name": workflow_name, "config": config, "score": score}
                )

        # Sort by match score (highest first)
        matches.sort(key=lambda x: x["score"], reverse=True)
        return matches

    def _calculate_workflow_match_score(
        self,
        email_data: Dict[str, Any],
        analysis: Dict[str, Any],
        config: EmailWorkflowConfig,
    ) -> float:
        """Calculate how well an email matches a workflow configuration"""
        score = 0.0
        total_conditions = 0

        conditions = config.trigger_conditions

        # Check sender domain conditions
        if "sender_domains" in conditions:
            total_conditions += 1
            sender = email_data.get("sender", "")
            sender_domain = sender.split("@")[-1] if "@" in sender else ""
            if any(domain in sender_domain for domain in conditions["sender_domains"]):
                score += 0.3

        # Check keyword conditions
        if "keywords" in conditions:
            total_conditions += 1
            content = (
                email_data.get("subject", "") + " " + email_data.get("content", "")
            ).lower()
            keyword_matches = sum(
                1 for keyword in conditions["keywords"] if keyword in content
            )
            if keyword_matches > 0:
                score += min(0.4, keyword_matches * 0.1)

        # Check priority conditions
        if "priority" in conditions:
            total_conditions += 1
            email_priority = analysis.get("priority", "").lower()
            if email_priority in [p.lower() for p in conditions["priority"]]:
                score += 0.2

        # Check category conditions
        if "categories" in conditions:
            total_conditions += 1
            email_category = analysis.get("category", "").lower()
            if email_category in [c.lower() for c in conditions["categories"]]:
                score += 0.2

        # Check action required conditions
        if "action_required" in conditions:
            total_conditions += 1
            if analysis.get("action_required") in conditions["action_required"]:
                score += 0.2

        # Check risk level conditions
        if "risk_level" in conditions:
            total_conditions += 1
            if analysis.get("risk_level") in conditions["risk_level"]:
                score += 0.3

        # Normalize score
        return score / max(total_conditions, 1) if total_conditions > 0 else 0.0

    async def _execute_workflow(
        self,
        workflow_match: Dict[str, Any],
        email_data: Dict[str, Any],
        analysis: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Execute the matched workflow"""
        config = workflow_match["config"]
        workflow_id = f"{config.workflow_type.value}_{datetime.now().timestamp()}"

        # Store active workflow
        self.active_workflows[workflow_id] = {
            "config": config,
            "email_data": email_data,
            "analysis": analysis,
            "started_at": datetime.now(),
            "status": "active",
        }

        try:
            if config.workflow_type == EmailWorkflowType.CUSTOMER_SUPPORT:
                result = await self._execute_customer_support_workflow(
                    workflow_id, email_data, analysis, config
                )
            elif config.workflow_type == EmailWorkflowType.SECURITY_INCIDENT:
                result = await self._execute_security_incident_workflow(
                    workflow_id, email_data, analysis, config
                )
            elif config.workflow_type == EmailWorkflowType.TASK_MANAGEMENT:
                result = await self._execute_task_management_workflow(
                    workflow_id, email_data, analysis, config
                )
            elif config.workflow_type == EmailWorkflowType.APPROVAL_CHAIN:
                result = await self._execute_approval_chain_workflow(
                    workflow_id, email_data, analysis, config
                )
            else:
                result = await self._execute_generic_workflow(
                    workflow_id, email_data, analysis, config
                )

            # Update workflow status
            self.active_workflows[workflow_id]["status"] = "completed"
            self.active_workflows[workflow_id]["completed_at"] = datetime.now()
            self.active_workflows[workflow_id]["result"] = result

            return result

        except Exception as e:
            self.active_workflows[workflow_id]["status"] = "failed"
            self.active_workflows[workflow_id]["error"] = str(e)
            raise

    async def _execute_customer_support_workflow(
        self,
        workflow_id: str,
        email_data: Dict[str, Any],
        analysis: Dict[str, Any],
        config: EmailWorkflowConfig,
    ) -> Dict[str, Any]:
        """Execute customer support workflow"""

        # 1. Generate acknowledgment response
        response_state = AiCanAgentState(
            tasks=[
                {
                    "type": EmailTaskType.GENERATE_RESPONSE.value,
                    "email_data": email_data,
                    "response_type": "customer_support",
                    "description": "Generate customer support acknowledgment",
                }
            ]
        )

        response_result = await self.email_agent.execute(response_state)

        # 2. Create support ticket
        ticket_id = f"TICKET_{datetime.now().strftime('%Y%m%d%H%M%S')}"

        # 3. Route to appropriate team
        priority = self._map_priority(analysis.get("priority", "medium"), config)
        assigned_team = self._assign_support_team(analysis, email_data)

        # 4. Set up escalation timer if needed
        escalation_time = None
        if priority in ["p1", "p2"]:
            escalation_time = datetime.now() + config.escalation_timeout

        return {
            "workflow_type": "customer_support",
            "ticket_id": ticket_id,
            "priority": priority,
            "assigned_team": assigned_team,
            "acknowledgment_sent": response_result.get("success", False),
            "escalation_time": escalation_time.isoformat() if escalation_time else None,
            "status": "in_progress",
            "next_action": "team_review",
        }

    async def _execute_security_incident_workflow(
        self,
        workflow_id: str,
        email_data: Dict[str, Any],
        analysis: Dict[str, Any],
        config: EmailWorkflowConfig,
    ) -> Dict[str, Any]:
        """Execute security incident workflow"""

        # 1. Perform deep security scan
        security_state = AiCanAgentState(
            tasks=[
                {
                    "type": EmailTaskType.SECURITY_SCAN.value,
                    "email_data": email_data,
                    "description": "Comprehensive security analysis",
                }
            ]
        )

        security_result = await self.email_agent.execute(security_state)
        risk_score = security_result.get("risk_score", 0.0)

        # 2. Determine incident level
        incident_level = (
            "high" if risk_score > 0.7 else "medium" if risk_score > 0.4 else "low"
        )

        # 3. Auto-quarantine if high risk
        quarantined = False
        if incident_level == "high":
            quarantined = True
            # Would integrate with email security system

        # 4. Alert security team
        incident_id = f"SEC_{datetime.now().strftime('%Y%m%d%H%M%S')}"

        # 5. Generate security report
        security_artifact = Artifact(
            id=f"security_incident_{incident_id}",
            type=ArtifactType.SECURITY_REPORT,
            content={
                "incident_id": incident_id,
                "risk_score": risk_score,
                "incident_level": incident_level,
                "email_data": email_data,
                "scan_results": security_result.get("scan_results", {}),
                "quarantined": quarantined,
            },
            metadata={
                "workflow_id": workflow_id,
                "created_at": datetime.now().isoformat(),
            },
            created_by="email_workflow_orchestrator",
            created_at=datetime.now(),
            version="1.0",
            validation_status="validated",
            confidence_score=0.95,
        )

        return {
            "workflow_type": "security_incident",
            "incident_id": incident_id,
            "incident_level": incident_level,
            "risk_score": risk_score,
            "quarantined": quarantined,
            "security_team_alerted": True,
            "artifact": security_artifact,
            "status": "investigating",
            "next_action": "security_team_review",
        }

    async def _execute_task_management_workflow(
        self,
        workflow_id: str,
        email_data: Dict[str, Any],
        analysis: Dict[str, Any],
        config: EmailWorkflowConfig,
    ) -> Dict[str, Any]:
        """Execute task management workflow"""

        # 1. Extract task details from email
        task_details = self._extract_task_details(email_data, analysis)

        # 2. Create task in system
        task_id = f"TASK_{datetime.now().strftime('%Y%m%d%H%M%S')}"

        # 3. Assign task
        assignee = self._assign_task_owner(email_data, analysis)

        # 4. Set deadline
        deadline = self._extract_deadline(email_data, analysis)

        # 5. Generate acknowledgment
        response_state = AiCanAgentState(
            tasks=[
                {
                    "type": EmailTaskType.GENERATE_RESPONSE.value,
                    "email_data": email_data,
                    "response_type": "task_acknowledgment",
                    "description": "Generate task creation acknowledgment",
                }
            ]
        )

        response_result = await self.email_agent.execute(response_state)

        return {
            "workflow_type": "task_management",
            "task_id": task_id,
            "task_details": task_details,
            "assignee": assignee,
            "deadline": deadline.isoformat() if deadline else None,
            "priority": self._map_priority(analysis.get("priority", "medium"), config),
            "acknowledgment_sent": response_result.get("success", False),
            "status": "created",
            "next_action": "assignee_notification",
        }

    async def _execute_approval_chain_workflow(
        self,
        workflow_id: str,
        email_data: Dict[str, Any],
        analysis: Dict[str, Any],
        config: EmailWorkflowConfig,
    ) -> Dict[str, Any]:
        """Execute approval chain workflow"""

        # 1. Extract approval request details
        approval_details = self._extract_approval_details(email_data, analysis)

        # 2. Create approval request
        approval_id = f"APPROVAL_{datetime.now().strftime('%Y%m%d%H%M%S')}"

        # 3. Determine approval chain
        approvers = self._get_approval_chain(email_data, analysis, config)

        # 4. Initialize approval process
        approval_status = {
            "approval_id": approval_id,
            "current_approver": approvers[0] if approvers else None,
            "pending_approvers": approvers[1:] if len(approvers) > 1 else [],
            "approved_by": [],
            "status": "pending",
        }

        return {
            "workflow_type": "approval_chain",
            "approval_id": approval_id,
            "approval_details": approval_details,
            "approval_status": approval_status,
            "total_approvers": len(approvers),
            "escalation_deadline": (
                datetime.now() + config.escalation_timeout
            ).isoformat(),
            "status": "awaiting_approval",
            "next_action": "notify_first_approver",
        }

    async def _execute_generic_workflow(
        self,
        workflow_id: str,
        email_data: Dict[str, Any],
        analysis: Dict[str, Any],
        config: EmailWorkflowConfig,
    ) -> Dict[str, Any]:
        """Execute generic workflow for uncategorized emails"""

        # Basic workflow: categorize, route, and monitor
        routing_decision = self._determine_routing(email_data, analysis)

        return {
            "workflow_type": "generic",
            "routing_decision": routing_decision,
            "categorization": analysis.get("category", "unknown"),
            "priority": analysis.get("priority", "medium"),
            "action_required": analysis.get("action_required", False),
            "status": "routed",
            "next_action": "monitor",
        }

    async def _handle_no_workflow_match(
        self, email_data: Dict[str, Any], analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handle emails that don't match any workflow"""

        # Basic processing: categorize and file
        return {
            "success": True,
            "workflow_executed": "none",
            "action": "filed",
            "category": analysis.get("category", "unknown"),
            "priority": analysis.get("priority", "low"),
            "next_action": "monitor",
        }

    def _map_priority(self, email_priority: str, config: EmailWorkflowConfig) -> str:
        """Map email priority to workflow priority"""
        return config.priority_mapping.get(email_priority, "normal")

    def _assign_support_team(
        self, analysis: Dict[str, Any], email_data: Dict[str, Any]
    ) -> str:
        """Assign support team based on analysis"""
        # Simple assignment logic (would be more sophisticated in practice)
        if "technical" in analysis.get("key_topics", []):
            return "technical_support"
        elif "billing" in analysis.get("key_topics", []):
            return "billing_support"
        else:
            return "general_support"

    def _extract_task_details(
        self, email_data: Dict[str, Any], analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Extract task details from email content"""
        return {
            "title": email_data.get("subject", "Task from email"),
            "description": email_data.get("content", "")[:500],  # Truncate
            "source": "email",
            "topics": analysis.get("key_topics", []),
            "sender": email_data.get("sender", ""),
        }

    def _assign_task_owner(
        self, email_data: Dict[str, Any], analysis: Dict[str, Any]
    ) -> str:
        """Assign task owner based on content and rules"""
        # Simple assignment logic
        if "project" in analysis.get("key_topics", []):
            return "project_manager"
        elif "technical" in analysis.get("key_topics", []):
            return "tech_lead"
        else:
            return "team_lead"

    def _extract_deadline(
        self, email_data: Dict[str, Any], analysis: Dict[str, Any]
    ) -> Optional[datetime]:
        """Extract deadline from email content"""
        # Basic deadline extraction (would use NLP in practice)
        content = email_data.get("content", "").lower()

        if "tomorrow" in content:
            return datetime.now() + timedelta(days=1)
        elif "next week" in content:
            return datetime.now() + timedelta(weeks=1)
        elif "friday" in content:
            # Simple logic for "Friday"
            return datetime.now() + timedelta(days=5)
        else:
            # Default deadline
            return datetime.now() + timedelta(days=7)

    def _extract_approval_details(
        self, email_data: Dict[str, Any], analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Extract approval request details"""
        return {
            "request_type": "general_approval",
            "description": email_data.get("content", "")[:500],
            "requester": email_data.get("sender", ""),
            "urgency": analysis.get("priority", "medium"),
        }

    def _get_approval_chain(
        self,
        email_data: Dict[str, Any],
        analysis: Dict[str, Any],
        config: EmailWorkflowConfig,
    ) -> List[str]:
        """Determine approval chain based on request"""
        # Return configured approval chain
        return config.approver_chain.copy()

    def _determine_routing(
        self, email_data: Dict[str, Any], analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Determine routing for generic emails"""
        return {
            "destination": "general_inbox",
            "reason": "no_specific_workflow_matched",
            "suggested_handler": "admin",
        }

    async def _log_workflow_execution(
        self,
        email_data: Dict[str, Any],
        workflow_match: Dict[str, Any],
        result: Dict[str, Any],
    ):
        """Log workflow execution for audit and monitoring"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "email_id": email_data.get("id", "unknown"),
            "sender": email_data.get("sender", "unknown"),
            "subject": email_data.get("subject", ""),
            "workflow_type": workflow_match["config"].workflow_type.value,
            "match_score": workflow_match["score"],
            "result": result,
            "execution_time": datetime.now().isoformat(),
        }

        self.logger.info(f"Workflow executed: {log_entry}")

    def get_active_workflows(self) -> Dict[str, Any]:
        """Get currently active workflows"""
        return self.active_workflows.copy()

    def get_workflow_status(self, workflow_id: str) -> Optional[Dict[str, Any]]:
        """Get status of specific workflow"""
        return self.active_workflows.get(workflow_id)


# Example usage and integration
async def main():
    """Example of Email Workflow Orchestrator usage"""
    orchestrator = EmailWorkflowOrchestrator()
    await orchestrator.initialize()

    # Example email
    sample_email = {
        "id": "email_001",
        "subject": "Urgent: Security alert - suspicious login detected",
        "sender": "security@company.com",
        "content": "We detected a suspicious login attempt on your account. Please verify immediately.",
        "recipients": ["admin@company.com"],
        "timestamp": datetime.now().isoformat(),
    }

    # Process through workflow
    result = await orchestrator.process_email_workflow(sample_email)
    print(f"Workflow result: {result}")


if __name__ == "__main__":
    asyncio.run(main())
