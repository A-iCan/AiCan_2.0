#!/usr/bin/env python3
"""
MLOps Governance and Audit System
Enterprise-grade governance, compliance, and audit capabilities for multi-agent systems
Following SOLID principles and MLOps best practices
"""

import asyncio
import hashlib
import json
import logging
import pickle
import time
import traceback
import uuid
from abc import ABC, abstractmethod
from contextlib import asynccontextmanager
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, AsyncIterator, Callable, Dict, List, Optional, Set, Tuple, Union

import numpy as np
from anti_silo_orchestration_hub import AntiSiloOrchestrationHub
from langgraph_orchestration import OrchestrationState, WorkflowDefinition

# Import core components
from shared_memory_layer import AgentId, ContextId, SessionId, SharedMemoryLayer
from specialized_agents import AgentResponse, AgentType, TaskStatus


class ComplianceLevel(Enum):
    """Compliance assessment levels"""

    NON_COMPLIANT = "non_compliant"
    PARTIALLY_COMPLIANT = "partially_compliant"
    SUBSTANTIALLY_COMPLIANT = "substantially_compliant"
    FULLY_COMPLIANT = "fully_compliant"


class RiskLevel(Enum):
    """Risk assessment levels"""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AuditEventType(Enum):
    """Types of audit events"""

    AGENT_EXECUTION = "agent_execution"
    WORKFLOW_START = "workflow_start"
    WORKFLOW_COMPLETE = "workflow_complete"
    RESOURCE_ALLOCATION = "resource_allocation"
    SECURITY_EVENT = "security_event"
    COMPLIANCE_CHECK = "compliance_check"
    PERFORMANCE_METRIC = "performance_metric"
    CONFIGURATION_CHANGE = "configuration_change"
    ERROR_OCCURRENCE = "error_occurrence"
    DATA_ACCESS = "data_access"
    MODEL_DEPLOYMENT = "model_deployment"
    MODEL_DRIFT = "model_drift"


class GovernancePolicy(Enum):
    """Governance policy types"""

    DATA_PRIVACY = "data_privacy"
    MODEL_VALIDATION = "model_validation"
    PERFORMANCE_THRESHOLD = "performance_threshold"
    RESOURCE_LIMITS = "resource_limits"
    ACCESS_CONTROL = "access_control"
    AUDIT_LOGGING = "audit_logging"
    RETENTION_POLICY = "retention_policy"
    DEPLOYMENT_APPROVAL = "deployment_approval"
    DRIFT_MONITORING = "drift_monitoring"
    BIAS_DETECTION = "bias_detection"


@dataclass
class AuditEvent:
    """Represents an audit event"""

    event_id: str
    event_type: AuditEventType
    timestamp: float
    agent_id: Optional[AgentId]
    workflow_id: Optional[str]
    user_id: Optional[str]
    action: str
    resource_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    risk_level: RiskLevel = RiskLevel.LOW
    compliance_impact: Optional[str] = None
    data_hash: Optional[str] = None  # Hash of sensitive data for integrity

    def to_dict(self) -> Dict[str, Any]:
        result = asdict(self)
        result["event_type"] = self.event_type.value
        result["risk_level"] = self.risk_level.value
        return result


@dataclass
class ComplianceCheck:
    """Represents a compliance check result"""

    check_id: str
    policy_type: GovernancePolicy
    timestamp: float
    compliance_level: ComplianceLevel
    score: float  # 0.0 to 1.0
    violations: List[Dict[str, Any]] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    evidence: Dict[str, Any] = field(default_factory=dict)
    next_check_due: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        result = asdict(self)
        result["policy_type"] = self.policy_type.value
        result["compliance_level"] = self.compliance_level.value
        return result


@dataclass
class ModelMetrics:
    """Represents model performance metrics"""

    model_id: str
    timestamp: float
    accuracy: Optional[float] = None
    precision: Optional[float] = None
    recall: Optional[float] = None
    f1_score: Optional[float] = None
    drift_score: Optional[float] = None
    bias_score: Optional[float] = None
    latency_ms: Optional[float] = None
    throughput_rps: Optional[float] = None
    custom_metrics: Dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class GovernancePolicyRule:
    """Represents a governance policy rule"""

    rule_id: str
    policy_type: GovernancePolicy
    name: str
    description: str
    conditions: Dict[str, Any]
    threshold_values: Dict[str, Union[int, float, str]]
    severity: RiskLevel
    automated_remediation: bool = False
    remediation_actions: List[str] = field(default_factory=list)
    active: bool = True
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        result = asdict(self)
        result["policy_type"] = self.policy_type.value
        result["severity"] = self.severity.value
        return result


# ===== AUDIT INTERFACES =====


class IAuditLogger(ABC):
    """Interface for audit logging implementations"""

    @abstractmethod
    async def log_event(self, event: AuditEvent) -> bool:
        """Log an audit event"""
        pass

    @abstractmethod
    async def query_events(
        self, filters: Dict[str, Any], limit: Optional[int] = None
    ) -> List[AuditEvent]:
        """Query audit events with filters"""
        pass

    @abstractmethod
    async def get_event_statistics(
        self, time_range: Tuple[float, float]
    ) -> Dict[str, Any]:
        """Get audit event statistics for time range"""
        pass

    @abstractmethod
    async def archive_old_events(self, older_than_days: int) -> int:
        """Archive old events and return count archived"""
        pass


class ComprehensiveAuditLogger(IAuditLogger):
    """Comprehensive audit logger with multiple storage backends"""

    def __init__(self, memory_layer: SharedMemoryLayer):
        self.memory_layer = memory_layer
        self.event_buffer: List[AuditEvent] = []
        self.event_statistics = {
            "total_events": 0,
            "events_by_type": {},
            "events_by_risk": {},
            "events_by_agent": {},
        }
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self._buffer_lock = asyncio.Lock()

    async def log_event(self, event: AuditEvent) -> bool:
        """Log audit event with multiple storage backends"""
        async with self._buffer_lock:
            try:
                # Add to buffer
                self.event_buffer.append(event)

                # Update statistics
                self._update_statistics(event)

                # Store in memory layer for real-time access
                await self.memory_layer.store_context(
                    agent_id="audit_logger",
                    context_id=f"audit_event_{event.event_type.value}",
                    session_id=event.event_id,
                    data=event.to_dict(),
                    ttl_seconds=30 * 24 * 3600,  # Keep for 30 days
                    priority=4
                    if event.risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]
                    else 2,
                )

                # Flush buffer if it gets too large
                if len(self.event_buffer) > 1000:
                    await self._flush_buffer()

                self.logger.debug(f"Logged audit event {event.event_id}")
                return True

            except Exception as e:
                self.logger.error(f"Failed to log audit event {event.event_id}: {e}")
                return False

    async def query_events(
        self, filters: Dict[str, Any], limit: Optional[int] = None
    ) -> List[AuditEvent]:
        """Query audit events with comprehensive filtering"""
        try:
            # Query from memory layer
            contexts = await self.memory_layer.get_agent_context(
                agent_id="audit_logger"
            )

            events = []
            for context in contexts:
                try:
                    event_data = context

                    # Convert back to AuditEvent
                    event = AuditEvent(
                        event_id=event_data["event_id"],
                        event_type=AuditEventType(event_data["event_type"]),
                        timestamp=event_data["timestamp"],
                        agent_id=event_data.get("agent_id"),
                        workflow_id=event_data.get("workflow_id"),
                        user_id=event_data.get("user_id"),
                        action=event_data["action"],
                        resource_id=event_data.get("resource_id"),
                        metadata=event_data.get("metadata", {}),
                        risk_level=RiskLevel(event_data["risk_level"]),
                        compliance_impact=event_data.get("compliance_impact"),
                        data_hash=event_data.get("data_hash"),
                    )

                    # Apply filters
                    if self._event_matches_filters(event, filters):
                        events.append(event)

                except Exception as e:
                    self.logger.warning(f"Failed to parse audit event: {e}")
                    continue

            # Sort by timestamp (newest first)
            events.sort(key=lambda e: e.timestamp, reverse=True)

            # Apply limit
            if limit:
                events = events[:limit]

            return events

        except Exception as e:
            self.logger.error(f"Failed to query audit events: {e}")
            return []

    async def get_event_statistics(
        self, time_range: Tuple[float, float]
    ) -> Dict[str, Any]:
        """Get comprehensive audit statistics"""
        start_time, end_time = time_range

        # Query events in time range
        events = await self.query_events(
            {"start_time": start_time, "end_time": end_time}
        )

        statistics = {
            "time_range": {"start": start_time, "end": end_time},
            "total_events": len(events),
            "events_by_type": {},
            "events_by_risk": {},
            "events_by_agent": {},
            "events_by_hour": {},
            "compliance_events": 0,
            "security_events": 0,
            "error_events": 0,
        }

        for event in events:
            # By type
            event_type = event.event_type.value
            statistics["events_by_type"][event_type] = (
                statistics["events_by_type"].get(event_type, 0) + 1
            )

            # By risk level
            risk_level = event.risk_level.value
            statistics["events_by_risk"][risk_level] = (
                statistics["events_by_risk"].get(risk_level, 0) + 1
            )

            # By agent
            if event.agent_id:
                statistics["events_by_agent"][event.agent_id] = (
                    statistics["events_by_agent"].get(event.agent_id, 0) + 1
                )

            # By hour
            hour_key = int(event.timestamp // 3600) * 3600
            statistics["events_by_hour"][hour_key] = (
                statistics["events_by_hour"].get(hour_key, 0) + 1
            )

            # Special event categories
            if event.compliance_impact:
                statistics["compliance_events"] += 1

            if event.event_type == AuditEventType.SECURITY_EVENT:
                statistics["security_events"] += 1

            if event.event_type == AuditEventType.ERROR_OCCURRENCE:
                statistics["error_events"] += 1

        return statistics

    async def archive_old_events(self, older_than_days: int) -> int:
        """Archive events older than specified days"""
        cutoff_time = time.time() - (older_than_days * 24 * 3600)

        old_events = await self.query_events({"end_time": cutoff_time})

        # In a full implementation, these would be moved to long-term storage
        # For now, we'll just count them
        archived_count = len(old_events)

        self.logger.info(
            f"Would archive {archived_count} events older than {older_than_days} days"
        )
        return archived_count

    def _update_statistics(self, event: AuditEvent):
        """Update event statistics"""
        self.event_statistics["total_events"] += 1

        # By type
        event_type = event.event_type.value
        if event_type not in self.event_statistics["events_by_type"]:
            self.event_statistics["events_by_type"][event_type] = 0
        self.event_statistics["events_by_type"][event_type] += 1

        # By risk
        risk_level = event.risk_level.value
        if risk_level not in self.event_statistics["events_by_risk"]:
            self.event_statistics["events_by_risk"][risk_level] = 0
        self.event_statistics["events_by_risk"][risk_level] += 1

        # By agent
        if event.agent_id:
            if event.agent_id not in self.event_statistics["events_by_agent"]:
                self.event_statistics["events_by_agent"][event.agent_id] = 0
            self.event_statistics["events_by_agent"][event.agent_id] += 1

    async def _flush_buffer(self):
        """Flush event buffer to persistent storage"""
        # In a full implementation, this would write to files/database
        flushed_count = len(self.event_buffer)
        self.event_buffer.clear()
        self.logger.info(f"Flushed {flushed_count} events from buffer")

    def _event_matches_filters(
        self, event: AuditEvent, filters: Dict[str, Any]
    ) -> bool:
        """Check if event matches query filters"""
        for key, value in filters.items():
            if key == "event_type" and event.event_type.value != value:
                return False
            elif key == "agent_id" and event.agent_id != value:
                return False
            elif key == "workflow_id" and event.workflow_id != value:
                return False
            elif key == "user_id" and event.user_id != value:
                return False
            elif key == "risk_level" and event.risk_level.value != value:
                return False
            elif key == "start_time" and event.timestamp < value:
                return False
            elif key == "end_time" and event.timestamp > value:
                return False
            elif key == "action_contains" and value.lower() not in event.action.lower():
                return False

        return True


# ===== COMPLIANCE MONITORING =====


class IComplianceMonitor(ABC):
    """Interface for compliance monitoring"""

    @abstractmethod
    async def check_compliance(
        self, policy_type: GovernancePolicy, target_data: Dict[str, Any]
    ) -> ComplianceCheck:
        """Perform compliance check"""
        pass

    @abstractmethod
    async def register_policy_rule(self, rule: GovernancePolicyRule) -> bool:
        """Register a new policy rule"""
        pass

    @abstractmethod
    async def get_compliance_dashboard(self) -> Dict[str, Any]:
        """Get compliance dashboard data"""
        pass

    @abstractmethod
    async def remediate_violation(self, violation_id: str) -> Dict[str, Any]:
        """Attempt to remediate a compliance violation"""
        pass


class EnterpriseComplianceMonitor(IComplianceMonitor):
    """Enterprise-grade compliance monitoring system"""

    def __init__(self, audit_logger: IAuditLogger, memory_layer: SharedMemoryLayer):
        self.audit_logger = audit_logger
        self.memory_layer = memory_layer
        self.policy_rules: Dict[str, GovernancePolicyRule] = {}
        self.compliance_history: List[ComplianceCheck] = []
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

        # Initialize default policy rules
        self._initialize_default_policies()

    async def check_compliance(
        self, policy_type: GovernancePolicy, target_data: Dict[str, Any]
    ) -> ComplianceCheck:
        """Perform comprehensive compliance check"""
        check_id = f"compliance_{policy_type.value}_{uuid.uuid4().hex[:8]}"

        # Get applicable rules for this policy type
        applicable_rules = [
            rule
            for rule in self.policy_rules.values()
            if rule.policy_type == policy_type and rule.active
        ]

        if not applicable_rules:
            # No rules defined - default to compliant
            return ComplianceCheck(
                check_id=check_id,
                policy_type=policy_type,
                timestamp=time.time(),
                compliance_level=ComplianceLevel.FULLY_COMPLIANT,
                score=1.0,
                recommendations=[
                    "Define specific policy rules for better compliance monitoring"
                ],
            )

        violations = []
        total_score = 0.0
        evidence = {}

        try:
            for rule in applicable_rules:
                rule_result = await self._evaluate_policy_rule(rule, target_data)

                if not rule_result["compliant"]:
                    violations.append(
                        {
                            "rule_id": rule.rule_id,
                            "rule_name": rule.name,
                            "severity": rule.severity.value,
                            "violation_details": rule_result.get("details", {}),
                            "suggested_actions": rule.remediation_actions,
                        }
                    )

                total_score += rule_result.get("score", 0.0)
                evidence[rule.rule_id] = rule_result.get("evidence", {})

            # Calculate overall compliance score
            final_score = (
                total_score / len(applicable_rules) if applicable_rules else 1.0
            )

            # Determine compliance level
            compliance_level = self._determine_compliance_level(final_score, violations)

            # Generate recommendations
            recommendations = self._generate_compliance_recommendations(
                violations, policy_type
            )

            compliance_check = ComplianceCheck(
                check_id=check_id,
                policy_type=policy_type,
                timestamp=time.time(),
                compliance_level=compliance_level,
                score=final_score,
                violations=violations,
                recommendations=recommendations,
                evidence=evidence,
                next_check_due=time.time() + self._get_check_interval(policy_type),
            )

            # Store compliance check result
            self.compliance_history.append(compliance_check)

            # Log audit event
            await self.audit_logger.log_event(
                AuditEvent(
                    event_id=f"compliance_check_{check_id}",
                    event_type=AuditEventType.COMPLIANCE_CHECK,
                    timestamp=time.time(),
                    agent_id=None,
                    workflow_id=target_data.get("workflow_id"),
                    user_id=target_data.get("user_id"),
                    action=f"compliance_check_{policy_type.value}",
                    metadata={
                        "policy_type": policy_type.value,
                        "compliance_level": compliance_level.value,
                        "score": final_score,
                        "violations_count": len(violations),
                    },
                    risk_level=self._get_risk_level_for_compliance(compliance_level),
                    compliance_impact=f"Compliance check for {policy_type.value}",
                )
            )

            return compliance_check

        except Exception as e:
            self.logger.error(f"Compliance check failed for {policy_type.value}: {e}")

            return ComplianceCheck(
                check_id=check_id,
                policy_type=policy_type,
                timestamp=time.time(),
                compliance_level=ComplianceLevel.NON_COMPLIANT,
                score=0.0,
                violations=[
                    {
                        "rule_id": "system_error",
                        "rule_name": "System Error",
                        "severity": RiskLevel.HIGH.value,
                        "violation_details": {"error": str(e)},
                        "suggested_actions": [
                            "Review system logs",
                            "Contact system administrator",
                        ],
                    }
                ],
                recommendations=[
                    "Fix system errors to enable proper compliance checking"
                ],
            )

    async def register_policy_rule(self, rule: GovernancePolicyRule) -> bool:
        """Register a new governance policy rule"""
        try:
            self.policy_rules[rule.rule_id] = rule

            # Store in memory layer
            await self.memory_layer.store_context(
                agent_id="compliance_monitor",
                context_id=f"policy_rule_{rule.policy_type.value}",
                session_id=rule.rule_id,
                data=rule.to_dict(),
                ttl_seconds=365 * 24 * 3600,  # Keep for 1 year
                priority=5,
            )

            self.logger.info(
                f"Registered policy rule {rule.rule_id} for {rule.policy_type.value}"
            )
            return True

        except Exception as e:
            self.logger.error(f"Failed to register policy rule {rule.rule_id}: {e}")
            return False

    async def get_compliance_dashboard(self) -> Dict[str, Any]:
        """Generate comprehensive compliance dashboard"""
        try:
            dashboard = {
                "timestamp": time.time(),
                "overall_compliance": {},
                "policy_compliance": {},
                "recent_violations": [],
                "trend_analysis": {},
                "risk_assessment": {},
            }

            # Calculate overall compliance
            if self.compliance_history:
                recent_checks = [
                    check
                    for check in self.compliance_history
                    if check.timestamp > time.time() - 24 * 3600
                ]  # Last 24 hours

                if recent_checks:
                    avg_score = sum(check.score for check in recent_checks) / len(
                        recent_checks
                    )
                    total_violations = sum(
                        len(check.violations) for check in recent_checks
                    )

                    dashboard["overall_compliance"] = {
                        "average_score": avg_score,
                        "compliance_percentage": avg_score * 100,
                        "total_checks": len(recent_checks),
                        "total_violations": total_violations,
                        "status": self._get_overall_compliance_status(avg_score),
                    }

            # Policy-specific compliance
            policy_stats = {}
            for policy_type in GovernancePolicy:
                policy_checks = [
                    check
                    for check in self.compliance_history
                    if check.policy_type == policy_type
                    and check.timestamp > time.time() - 7 * 24 * 3600
                ]  # Last 7 days

                if policy_checks:
                    latest_check = max(policy_checks, key=lambda x: x.timestamp)
                    policy_stats[policy_type.value] = {
                        "latest_score": latest_check.score,
                        "latest_level": latest_check.compliance_level.value,
                        "checks_count": len(policy_checks),
                        "violations_count": len(latest_check.violations),
                        "last_check": latest_check.timestamp,
                    }

            dashboard["policy_compliance"] = policy_stats

            # Recent violations (high and critical risk)
            high_risk_checks = [
                check
                for check in self.compliance_history
                if check.timestamp > time.time() - 24 * 3600
                and any(
                    v.get("severity") in ["high", "critical"] for v in check.violations
                )
            ]

            recent_violations = []
            for check in high_risk_checks[-10:]:  # Last 10
                for violation in check.violations:
                    if violation.get("severity") in ["high", "critical"]:
                        recent_violations.append(
                            {
                                "check_id": check.check_id,
                                "policy": check.policy_type.value,
                                "rule_name": violation.get("rule_name"),
                                "severity": violation.get("severity"),
                                "timestamp": check.timestamp,
                            }
                        )

            dashboard["recent_violations"] = recent_violations

            # Risk assessment
            risk_counts = {"low": 0, "medium": 0, "high": 0, "critical": 0}
            for check in self.compliance_history[-100:]:  # Last 100 checks
                for violation in check.violations:
                    severity = violation.get("severity", "low")
                    if severity in risk_counts:
                        risk_counts[severity] += 1

            dashboard["risk_assessment"] = risk_counts

            return dashboard

        except Exception as e:
            self.logger.error(f"Failed to generate compliance dashboard: {e}")
            return {"error": str(e), "timestamp": time.time()}

    async def remediate_violation(self, violation_id: str) -> Dict[str, Any]:
        """Attempt automated remediation of compliance violation"""
        try:
            # Find the violation
            violation_check = None
            violation_detail = None

            for check in self.compliance_history:
                for violation in check.violations:
                    if violation.get("rule_id") == violation_id:
                        violation_check = check
                        violation_detail = violation
                        break
                if violation_check:
                    break

            if not violation_check or not violation_detail:
                return {"success": False, "error": "Violation not found"}

            # Get the policy rule
            rule = self.policy_rules.get(violation_id)
            if not rule or not rule.automated_remediation:
                return {
                    "success": False,
                    "error": "No automated remediation available",
                    "manual_actions": violation_detail.get("suggested_actions", []),
                }

            # Attempt remediation
            remediation_result = await self._execute_remediation_actions(
                rule, violation_detail
            )

            # Log remediation attempt
            await self.audit_logger.log_event(
                AuditEvent(
                    event_id=f"remediation_{violation_id}_{uuid.uuid4().hex[:8]}",
                    event_type=AuditEventType.CONFIGURATION_CHANGE,
                    timestamp=time.time(),
                    agent_id="compliance_monitor",
                    workflow_id=None,
                    user_id="system",
                    action=f"remediate_violation_{rule.policy_type.value}",
                    metadata={
                        "violation_id": violation_id,
                        "rule_name": rule.name,
                        "remediation_success": remediation_result["success"],
                        "actions_executed": remediation_result.get(
                            "actions_executed", []
                        ),
                    },
                    risk_level=RiskLevel.MEDIUM,
                )
            )

            return remediation_result

        except Exception as e:
            self.logger.error(f"Remediation failed for violation {violation_id}: {e}")
            return {"success": False, "error": str(e)}

    def _initialize_default_policies(self):
        """Initialize default governance policy rules"""
        default_rules = [
            GovernancePolicyRule(
                rule_id="performance_threshold_rule",
                policy_type=GovernancePolicy.PERFORMANCE_THRESHOLD,
                name="Agent Performance Threshold",
                description="Agents must maintain minimum success rate and execution time",
                conditions={"min_success_rate": 0.8, "max_execution_time": 300},
                threshold_values={"success_rate": 0.8, "execution_time": 300},
                severity=RiskLevel.HIGH,
                automated_remediation=True,
                remediation_actions=[
                    "Restart underperforming agent",
                    "Allocate additional resources",
                    "Update agent configuration",
                ],
            ),
            GovernancePolicyRule(
                rule_id="data_privacy_rule",
                policy_type=GovernancePolicy.DATA_PRIVACY,
                name="Data Privacy Protection",
                description="Ensure PII is properly protected and anonymized",
                conditions={
                    "pii_detection": True,
                    "encryption_required": True,
                    "anonymization_required": True,
                },
                threshold_values={
                    "max_pii_exposure": 0,
                    "min_encryption_strength": 256,
                },
                severity=RiskLevel.CRITICAL,
                automated_remediation=False,
                remediation_actions=[
                    "Anonymize PII data",
                    "Apply encryption",
                    "Restrict data access",
                    "Audit data usage",
                ],
            ),
            GovernancePolicyRule(
                rule_id="resource_limits_rule",
                policy_type=GovernancePolicy.RESOURCE_LIMITS,
                name="Resource Usage Limits",
                description="Prevent resource exhaustion and ensure fair allocation",
                conditions={
                    "max_cpu_usage": 0.8,
                    "max_memory_usage": 0.85,
                    "max_storage_usage": 0.9,
                },
                threshold_values={
                    "cpu_threshold": 0.8,
                    "memory_threshold": 0.85,
                    "storage_threshold": 0.9,
                },
                severity=RiskLevel.HIGH,
                automated_remediation=True,
                remediation_actions=[
                    "Scale down resource usage",
                    "Redistribute resources",
                    "Terminate low-priority tasks",
                ],
            ),
            GovernancePolicyRule(
                rule_id="model_validation_rule",
                policy_type=GovernancePolicy.MODEL_VALIDATION,
                name="Model Validation Requirements",
                description="Ensure models meet accuracy and reliability standards",
                conditions={
                    "min_accuracy": 0.85,
                    "max_drift_score": 0.1,
                    "required_validation": True,
                },
                threshold_values={
                    "accuracy_threshold": 0.85,
                    "drift_threshold": 0.1,
                    "validation_frequency": 24,  # hours
                },
                severity=RiskLevel.HIGH,
                automated_remediation=False,
                remediation_actions=[
                    "Retrain model with new data",
                    "Validate model performance",
                    "Update model parameters",
                    "Implement model monitoring",
                ],
            ),
        ]

        for rule in default_rules:
            self.policy_rules[rule.rule_id] = rule

    async def _evaluate_policy_rule(
        self, rule: GovernancePolicyRule, target_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Evaluate a specific policy rule against target data"""

        if rule.policy_type == GovernancePolicy.PERFORMANCE_THRESHOLD:
            return await self._evaluate_performance_rule(rule, target_data)
        elif rule.policy_type == GovernancePolicy.DATA_PRIVACY:
            return await self._evaluate_data_privacy_rule(rule, target_data)
        elif rule.policy_type == GovernancePolicy.RESOURCE_LIMITS:
            return await self._evaluate_resource_limits_rule(rule, target_data)
        elif rule.policy_type == GovernancePolicy.MODEL_VALIDATION:
            return await self._evaluate_model_validation_rule(rule, target_data)
        else:
            # Default evaluation
            return {
                "compliant": True,
                "score": 1.0,
                "details": {"message": "No specific evaluation implemented"},
                "evidence": {},
            }

    async def _evaluate_performance_rule(
        self, rule: GovernancePolicyRule, target_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Evaluate performance threshold rule"""
        success_rate = target_data.get("success_rate", 1.0)
        execution_time = target_data.get("avg_execution_time", 0.0)

        min_success_rate = rule.threshold_values.get("success_rate", 0.8)
        max_execution_time = rule.threshold_values.get("execution_time", 300)

        violations = []
        if success_rate < min_success_rate:
            violations.append(
                f"Success rate {success_rate:.2f} below threshold {min_success_rate}"
            )

        if execution_time > max_execution_time:
            violations.append(
                f"Execution time {execution_time:.1f}s above threshold {max_execution_time}s"
            )

        # Calculate compliance score
        success_score = min(1.0, success_rate / min_success_rate)
        time_score = min(1.0, max_execution_time / max(execution_time, 1))
        overall_score = (success_score + time_score) / 2

        return {
            "compliant": len(violations) == 0,
            "score": overall_score,
            "details": {
                "violations": violations,
                "success_rate": success_rate,
                "execution_time": execution_time,
            },
            "evidence": {
                "success_rate_threshold": min_success_rate,
                "execution_time_threshold": max_execution_time,
            },
        }

    async def _evaluate_data_privacy_rule(
        self, rule: GovernancePolicyRule, target_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Evaluate data privacy rule"""
        # Simulate privacy checks
        has_pii = target_data.get("contains_pii", False)
        is_encrypted = target_data.get("is_encrypted", False)
        is_anonymized = target_data.get("is_anonymized", False)

        violations = []
        if has_pii and not is_encrypted:
            violations.append("PII data not encrypted")

        if has_pii and not is_anonymized:
            violations.append("PII data not anonymized")

        score = 1.0
        if has_pii:
            score = 0.0
            if is_encrypted:
                score += 0.5
            if is_anonymized:
                score += 0.5

        return {
            "compliant": len(violations) == 0,
            "score": score,
            "details": {
                "violations": violations,
                "contains_pii": has_pii,
                "privacy_measures": {
                    "encrypted": is_encrypted,
                    "anonymized": is_anonymized,
                },
            },
            "evidence": {"privacy_requirements": rule.conditions},
        }

    async def _evaluate_resource_limits_rule(
        self, rule: GovernancePolicyRule, target_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Evaluate resource limits rule"""
        cpu_usage = (
            target_data.get("cpu_usage", 0.0) / 100
        )  # Convert percentage to ratio
        memory_usage = target_data.get("memory_usage", 0.0) / 100
        storage_usage = target_data.get("storage_usage", 0.0) / 100

        cpu_threshold = rule.threshold_values.get("cpu_threshold", 0.8)
        memory_threshold = rule.threshold_values.get("memory_threshold", 0.85)
        storage_threshold = rule.threshold_values.get("storage_threshold", 0.9)

        violations = []
        if cpu_usage > cpu_threshold:
            violations.append(
                f"CPU usage {cpu_usage:.1%} exceeds threshold {cpu_threshold:.1%}"
            )

        if memory_usage > memory_threshold:
            violations.append(
                f"Memory usage {memory_usage:.1%} exceeds threshold {memory_threshold:.1%}"
            )

        if storage_usage > storage_threshold:
            violations.append(
                f"Storage usage {storage_usage:.1%} exceeds threshold {storage_threshold:.1%}"
            )

        # Calculate compliance score
        cpu_score = min(1.0, cpu_threshold / max(cpu_usage, 0.01))
        memory_score = min(1.0, memory_threshold / max(memory_usage, 0.01))
        storage_score = min(1.0, storage_threshold / max(storage_usage, 0.01))
        overall_score = (cpu_score + memory_score + storage_score) / 3

        return {
            "compliant": len(violations) == 0,
            "score": overall_score,
            "details": {
                "violations": violations,
                "resource_usage": {
                    "cpu": cpu_usage,
                    "memory": memory_usage,
                    "storage": storage_usage,
                },
            },
            "evidence": {
                "thresholds": {
                    "cpu": cpu_threshold,
                    "memory": memory_threshold,
                    "storage": storage_threshold,
                }
            },
        }

    async def _evaluate_model_validation_rule(
        self, rule: GovernancePolicyRule, target_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Evaluate model validation rule"""
        accuracy = target_data.get("model_accuracy", 0.0)
        drift_score = target_data.get("drift_score", 0.0)
        last_validation = target_data.get("last_validation", 0.0)

        min_accuracy = rule.threshold_values.get("accuracy_threshold", 0.85)
        max_drift = rule.threshold_values.get("drift_threshold", 0.1)
        validation_frequency = (
            rule.threshold_values.get("validation_frequency", 24) * 3600
        )  # Convert to seconds

        violations = []
        if accuracy < min_accuracy:
            violations.append(
                f"Model accuracy {accuracy:.3f} below threshold {min_accuracy:.3f}"
            )

        if drift_score > max_drift:
            violations.append(
                f"Drift score {drift_score:.3f} exceeds threshold {max_drift:.3f}"
            )

        if time.time() - last_validation > validation_frequency:
            violations.append(
                f"Model validation overdue by {(time.time() - last_validation - validation_frequency)/3600:.1f} hours"
            )

        # Calculate compliance score
        accuracy_score = min(1.0, accuracy / min_accuracy) if min_accuracy > 0 else 1.0
        drift_score_compliance = min(1.0, max_drift / max(drift_score, 0.001))
        validation_score = min(
            1.0, validation_frequency / max(time.time() - last_validation, 1)
        )
        overall_score = (accuracy_score + drift_score_compliance + validation_score) / 3

        return {
            "compliant": len(violations) == 0,
            "score": overall_score,
            "details": {
                "violations": violations,
                "model_metrics": {
                    "accuracy": accuracy,
                    "drift_score": drift_score,
                    "last_validation": last_validation,
                },
            },
            "evidence": {
                "requirements": {
                    "min_accuracy": min_accuracy,
                    "max_drift": max_drift,
                    "validation_frequency_hours": validation_frequency / 3600,
                }
            },
        }

    def _determine_compliance_level(
        self, score: float, violations: List[Dict[str, Any]]
    ) -> ComplianceLevel:
        """Determine compliance level based on score and violations"""
        critical_violations = [v for v in violations if v.get("severity") == "critical"]
        high_violations = [v for v in violations if v.get("severity") == "high"]

        if critical_violations:
            return ComplianceLevel.NON_COMPLIANT
        elif score < 0.5 or len(high_violations) > 2:
            return ComplianceLevel.PARTIALLY_COMPLIANT
        elif score < 0.8 or len(violations) > 0:
            return ComplianceLevel.SUBSTANTIALLY_COMPLIANT
        else:
            return ComplianceLevel.FULLY_COMPLIANT

    def _generate_compliance_recommendations(
        self, violations: List[Dict[str, Any]], policy_type: GovernancePolicy
    ) -> List[str]:
        """Generate compliance recommendations based on violations"""
        recommendations = []

        if not violations:
            recommendations.append("Continue current compliance practices")
            return recommendations

        # Generic recommendations based on policy type
        if policy_type == GovernancePolicy.PERFORMANCE_THRESHOLD:
            recommendations.extend(
                [
                    "Monitor agent performance metrics continuously",
                    "Implement auto-scaling for high-demand periods",
                    "Optimize agent algorithms for better efficiency",
                ]
            )
        elif policy_type == GovernancePolicy.DATA_PRIVACY:
            recommendations.extend(
                [
                    "Implement end-to-end encryption for all PII",
                    "Establish data anonymization procedures",
                    "Regular privacy impact assessments",
                ]
            )
        elif policy_type == GovernancePolicy.RESOURCE_LIMITS:
            recommendations.extend(
                [
                    "Implement resource monitoring and alerting",
                    "Optimize resource allocation algorithms",
                    "Consider horizontal scaling options",
                ]
            )
        elif policy_type == GovernancePolicy.MODEL_VALIDATION:
            recommendations.extend(
                [
                    "Establish automated model validation pipelines",
                    "Implement continuous model monitoring",
                    "Create model retraining procedures",
                ]
            )

        # Specific recommendations based on violations
        for violation in violations:
            if "success rate" in violation.get("violation_details", {}).get(
                "violations", []
            ):
                recommendations.append("Review and improve agent error handling")

            if "execution time" in violation.get("violation_details", {}).get(
                "violations", []
            ):
                recommendations.append("Profile and optimize slow operations")

            if "PII" in str(violation.get("violation_details", {})):
                recommendations.append("Implement PII detection and protection tools")

        return list(set(recommendations))  # Remove duplicates

    def _get_check_interval(self, policy_type: GovernancePolicy) -> int:
        """Get appropriate check interval for policy type (in seconds)"""
        intervals = {
            GovernancePolicy.PERFORMANCE_THRESHOLD: 3600,  # 1 hour
            GovernancePolicy.DATA_PRIVACY: 86400,  # 24 hours
            GovernancePolicy.RESOURCE_LIMITS: 1800,  # 30 minutes
            GovernancePolicy.MODEL_VALIDATION: 43200,  # 12 hours
            GovernancePolicy.ACCESS_CONTROL: 86400,  # 24 hours
            GovernancePolicy.AUDIT_LOGGING: 3600,  # 1 hour
            GovernancePolicy.RETENTION_POLICY: 604800,  # 7 days
            GovernancePolicy.DEPLOYMENT_APPROVAL: 86400,  # 24 hours
            GovernancePolicy.DRIFT_MONITORING: 7200,  # 2 hours
            GovernancePolicy.BIAS_DETECTION: 86400,  # 24 hours
        }

        return intervals.get(policy_type, 3600)

    def _get_risk_level_for_compliance(
        self, compliance_level: ComplianceLevel
    ) -> RiskLevel:
        """Get risk level based on compliance level"""
        mapping = {
            ComplianceLevel.NON_COMPLIANT: RiskLevel.CRITICAL,
            ComplianceLevel.PARTIALLY_COMPLIANT: RiskLevel.HIGH,
            ComplianceLevel.SUBSTANTIALLY_COMPLIANT: RiskLevel.MEDIUM,
            ComplianceLevel.FULLY_COMPLIANT: RiskLevel.LOW,
        }

        return mapping.get(compliance_level, RiskLevel.MEDIUM)

    def _get_overall_compliance_status(self, avg_score: float) -> str:
        """Get overall compliance status string"""
        if avg_score >= 0.9:
            return "Excellent"
        elif avg_score >= 0.8:
            return "Good"
        elif avg_score >= 0.6:
            return "Needs Improvement"
        else:
            return "Critical"

    async def _execute_remediation_actions(
        self, rule: GovernancePolicyRule, violation_detail: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute automated remediation actions"""
        try:
            executed_actions = []

            for action in rule.remediation_actions:
                action_result = await self._execute_single_remediation_action(
                    action, rule, violation_detail
                )

                executed_actions.append(
                    {
                        "action": action,
                        "success": action_result["success"],
                        "details": action_result.get("details", {}),
                    }
                )

            success_count = sum(1 for action in executed_actions if action["success"])
            overall_success = success_count == len(executed_actions)

            return {
                "success": overall_success,
                "actions_executed": executed_actions,
                "summary": f"Successfully executed {success_count}/{len(executed_actions)} remediation actions",
            }

        except Exception as e:
            return {"success": False, "error": str(e), "actions_executed": []}

    async def _execute_single_remediation_action(
        self, action: str, rule: GovernancePolicyRule, violation_detail: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute a single remediation action"""

        # This is a simplified implementation - in reality, these would integrate
        # with actual system management APIs

        if "restart" in action.lower():
            # Simulate agent restart
            return {"success": True, "details": {"simulated": "agent_restart"}}

        elif "allocate" in action.lower() and "resources" in action.lower():
            # Simulate resource allocation
            return {"success": True, "details": {"simulated": "resource_allocation"}}

        elif "scale" in action.lower():
            # Simulate scaling operation
            return {"success": True, "details": {"simulated": "scaling_operation"}}

        elif "encrypt" in action.lower():
            # Simulate encryption enablement
            return {"success": True, "details": {"simulated": "encryption_enabled"}}

        elif "anonymize" in action.lower():
            # Simulate data anonymization
            return {"success": True, "details": {"simulated": "data_anonymization"}}

        else:
            # Unknown action
            return {
                "success": False,
                "details": {"error": f"Unknown remediation action: {action}"},
            }


# ===== MODEL DRIFT DETECTION =====


class IModelDriftDetector(ABC):
    """Interface for model drift detection"""

    @abstractmethod
    async def detect_drift(
        self, model_id: str, new_data: Dict[str, Any], baseline_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Detect drift in model performance or data distribution"""
        pass

    @abstractmethod
    async def track_model_metrics(self, model_metrics: ModelMetrics) -> bool:
        """Track model performance metrics over time"""
        pass

    @abstractmethod
    async def get_drift_report(
        self, model_id: str, time_range: Tuple[float, float]
    ) -> Dict[str, Any]:
        """Generate drift analysis report"""
        pass


class StatisticalDriftDetector(IModelDriftDetector):
    """Statistical approach to model drift detection"""

    def __init__(self, audit_logger: IAuditLogger, memory_layer: SharedMemoryLayer):
        self.audit_logger = audit_logger
        self.memory_layer = memory_layer
        self.model_metrics_history: Dict[str, List[ModelMetrics]] = {}
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

    async def detect_drift(
        self, model_id: str, new_data: Dict[str, Any], baseline_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Detect drift using statistical methods"""
        try:
            drift_analysis = {
                "model_id": model_id,
                "timestamp": time.time(),
                "drift_detected": False,
                "drift_score": 0.0,
                "drift_type": None,
                "statistical_tests": {},
                "recommendations": [],
            }

            # Performance drift detection
            performance_drift = await self._detect_performance_drift(
                model_id, new_data, baseline_data
            )
            drift_analysis["statistical_tests"]["performance"] = performance_drift

            # Data distribution drift (simplified)
            distribution_drift = await self._detect_distribution_drift(
                new_data, baseline_data
            )
            drift_analysis["statistical_tests"]["distribution"] = distribution_drift

            # Concept drift detection
            concept_drift = await self._detect_concept_drift(new_data, baseline_data)
            drift_analysis["statistical_tests"]["concept"] = concept_drift

            # Overall drift assessment
            max_drift_score = max(
                performance_drift.get("drift_score", 0),
                distribution_drift.get("drift_score", 0),
                concept_drift.get("drift_score", 0),
            )

            drift_analysis["drift_score"] = max_drift_score
            drift_analysis["drift_detected"] = max_drift_score > 0.1  # Threshold

            if drift_analysis["drift_detected"]:
                # Determine primary drift type
                if performance_drift.get("drift_score", 0) == max_drift_score:
                    drift_analysis["drift_type"] = "performance"
                elif distribution_drift.get("drift_score", 0) == max_drift_score:
                    drift_analysis["drift_type"] = "data_distribution"
                else:
                    drift_analysis["drift_type"] = "concept"

                # Generate recommendations
                drift_analysis[
                    "recommendations"
                ] = self._generate_drift_recommendations(
                    drift_analysis["drift_type"], max_drift_score
                )

            # Log drift detection event
            await self.audit_logger.log_event(
                AuditEvent(
                    event_id=f"drift_detection_{model_id}_{uuid.uuid4().hex[:8]}",
                    event_type=AuditEventType.MODEL_DRIFT,
                    timestamp=time.time(),
                    agent_id=None,
                    workflow_id=None,
                    user_id=None,
                    action=f"drift_detection_{model_id}",
                    resource_id=model_id,
                    metadata={
                        "drift_detected": drift_analysis["drift_detected"],
                        "drift_score": drift_analysis["drift_score"],
                        "drift_type": drift_analysis["drift_type"],
                    },
                    risk_level=RiskLevel.HIGH
                    if drift_analysis["drift_detected"]
                    else RiskLevel.LOW,
                )
            )

            return drift_analysis

        except Exception as e:
            self.logger.error(f"Drift detection failed for model {model_id}: {e}")
            return {
                "model_id": model_id,
                "timestamp": time.time(),
                "error": str(e),
                "drift_detected": False,
                "drift_score": 0.0,
            }

    async def track_model_metrics(self, model_metrics: ModelMetrics) -> bool:
        """Track model performance metrics over time"""
        try:
            model_id = model_metrics.model_id

            # Add to history
            if model_id not in self.model_metrics_history:
                self.model_metrics_history[model_id] = []

            self.model_metrics_history[model_id].append(model_metrics)

            # Keep only recent metrics (last 1000 entries)
            if len(self.model_metrics_history[model_id]) > 1000:
                self.model_metrics_history[model_id] = self.model_metrics_history[
                    model_id
                ][-1000:]

            # Store in memory layer
            await self.memory_layer.store_context(
                agent_id="drift_detector",
                context_id=f"model_metrics_{model_id}",
                session_id=str(int(model_metrics.timestamp)),
                data=model_metrics.to_dict(),
                ttl_seconds=90 * 24 * 3600,  # Keep for 90 days
                priority=3,
            )

            return True

        except Exception as e:
            self.logger.error(
                f"Failed to track metrics for model {model_metrics.model_id}: {e}"
            )
            return False

    async def get_drift_report(
        self, model_id: str, time_range: Tuple[float, float]
    ) -> Dict[str, Any]:
        """Generate comprehensive drift analysis report"""
        start_time, end_time = time_range

        try:
            report = {
                "model_id": model_id,
                "time_range": {"start": start_time, "end": end_time},
                "generated_at": time.time(),
                "metrics_analyzed": 0,
                "drift_events": 0,
                "trend_analysis": {},
                "alert_summary": {},
                "recommendations": [],
            }

            # Get metrics history for the time range
            metrics_history = self.model_metrics_history.get(model_id, [])
            relevant_metrics = [
                m for m in metrics_history if start_time <= m.timestamp <= end_time
            ]

            if not relevant_metrics:
                report[
                    "error"
                ] = "No metrics data available for the specified time range"
                return report

            report["metrics_analyzed"] = len(relevant_metrics)

            # Analyze trends
            if len(relevant_metrics) >= 2:
                report["trend_analysis"] = self._analyze_performance_trends(
                    relevant_metrics
                )

            # Count drift events from audit log
            drift_events = await self.audit_logger.query_events(
                {
                    "event_type": AuditEventType.MODEL_DRIFT.value,
                    "resource_id": model_id,
                    "start_time": start_time,
                    "end_time": end_time,
                }
            )

            report["drift_events"] = len(drift_events)

            # Analyze drift patterns
            if drift_events:
                drift_types = {}
                for event in drift_events:
                    drift_type = event.metadata.get("drift_type", "unknown")
                    drift_types[drift_type] = drift_types.get(drift_type, 0) + 1

                report["alert_summary"] = {
                    "total_alerts": len(drift_events),
                    "by_type": drift_types,
                    "avg_drift_score": sum(
                        event.metadata.get("drift_score", 0) for event in drift_events
                    )
                    / len(drift_events),
                }

            # Generate recommendations based on analysis
            report["recommendations"] = self._generate_model_recommendations(
                relevant_metrics, drift_events
            )

            return report

        except Exception as e:
            self.logger.error(
                f"Failed to generate drift report for model {model_id}: {e}"
            )
            return {"model_id": model_id, "error": str(e), "generated_at": time.time()}

    async def _detect_performance_drift(
        self, model_id: str, new_data: Dict[str, Any], baseline_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Detect performance-based drift"""
        new_accuracy = new_data.get("accuracy", 0.0)
        baseline_accuracy = baseline_data.get("accuracy", 0.0)

        new_latency = new_data.get("latency_ms", 0.0)
        baseline_latency = baseline_data.get("latency_ms", 0.0)

        # Calculate drift scores
        accuracy_drift = abs(new_accuracy - baseline_accuracy) / max(
            baseline_accuracy, 0.001
        )
        latency_drift = abs(new_latency - baseline_latency) / max(baseline_latency, 1.0)

        # Overall performance drift score
        performance_drift_score = (accuracy_drift + latency_drift) / 2

        return {
            "drift_score": performance_drift_score,
            "accuracy_drift": accuracy_drift,
            "latency_drift": latency_drift,
            "significant": performance_drift_score > 0.1,
            "details": {
                "new_accuracy": new_accuracy,
                "baseline_accuracy": baseline_accuracy,
                "new_latency": new_latency,
                "baseline_latency": baseline_latency,
            },
        }

    async def _detect_distribution_drift(
        self, new_data: Dict[str, Any], baseline_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Detect data distribution drift (simplified)"""
        # This is a simplified implementation
        # In practice, would use statistical tests like KS test, Chi-square, etc.

        # Simulate distribution comparison
        new_features = new_data.get("feature_stats", {})
        baseline_features = baseline_data.get("feature_stats", {})

        if not new_features or not baseline_features:
            return {"drift_score": 0.0, "significant": False, "details": {}}

        # Simple comparison of feature statistics
        common_features = set(new_features.keys()) & set(baseline_features.keys())

        if not common_features:
            return {"drift_score": 0.0, "significant": False, "details": {}}

        drift_scores = []
        for feature in common_features:
            new_mean = new_features[feature].get("mean", 0.0)
            baseline_mean = baseline_features[feature].get("mean", 0.0)

            new_std = new_features[feature].get("std", 1.0)
            baseline_std = baseline_features[feature].get("std", 1.0)

            # Simplified drift calculation
            mean_drift = abs(new_mean - baseline_mean) / max(abs(baseline_mean), 0.001)
            std_drift = abs(new_std - baseline_std) / max(baseline_std, 0.001)

            feature_drift = (mean_drift + std_drift) / 2
            drift_scores.append(feature_drift)

        overall_drift = sum(drift_scores) / len(drift_scores) if drift_scores else 0.0

        return {
            "drift_score": overall_drift,
            "significant": overall_drift > 0.15,
            "features_analyzed": len(common_features),
            "details": {"feature_drifts": dict(zip(common_features, drift_scores))},
        }

    async def _detect_concept_drift(
        self, new_data: Dict[str, Any], baseline_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Detect concept drift (simplified)"""
        # Concept drift detection is complex and domain-specific
        # This is a placeholder implementation

        new_predictions = new_data.get("predictions_distribution", {})
        baseline_predictions = baseline_data.get("predictions_distribution", {})

        if not new_predictions or not baseline_predictions:
            return {"drift_score": 0.0, "significant": False, "details": {}}

        # Simple comparison of prediction distributions
        common_classes = set(new_predictions.keys()) & set(baseline_predictions.keys())

        if not common_classes:
            return {"drift_score": 0.0, "significant": False, "details": {}}

        distribution_drifts = []
        for class_name in common_classes:
            new_prob = new_predictions[class_name]
            baseline_prob = baseline_predictions[class_name]

            # KL divergence approximation
            if baseline_prob > 0:
                drift = new_prob * np.log(max(new_prob / baseline_prob, 0.001))
                distribution_drifts.append(abs(drift))

        concept_drift_score = sum(distribution_drifts) if distribution_drifts else 0.0

        return {
            "drift_score": concept_drift_score,
            "significant": concept_drift_score > 0.2,
            "classes_analyzed": len(common_classes),
            "details": {
                "class_distribution_changes": dict(
                    zip(common_classes, distribution_drifts)
                )
            },
        }

    def _generate_drift_recommendations(
        self, drift_type: str, drift_score: float
    ) -> List[str]:
        """Generate recommendations based on drift type and severity"""
        recommendations = []

        if drift_score > 0.3:  # High drift
            recommendations.append(
                "URGENT: Significant drift detected - immediate attention required"
            )

        if drift_type == "performance":
            recommendations.extend(
                [
                    "Review model performance metrics",
                    "Consider model retraining with recent data",
                    "Check for changes in input data quality",
                    "Validate model deployment configuration",
                ]
            )

        elif drift_type == "data_distribution":
            recommendations.extend(
                [
                    "Analyze input data distribution changes",
                    "Investigate data pipeline modifications",
                    "Consider feature engineering adjustments",
                    "Implement data validation checks",
                ]
            )

        elif drift_type == "concept":
            recommendations.extend(
                [
                    "Investigate changes in target variable patterns",
                    "Review business logic and requirements",
                    "Consider model architecture updates",
                    "Gather domain expert insights",
                ]
            )

        # General recommendations
        if drift_score > 0.1:
            recommendations.extend(
                [
                    "Increase model monitoring frequency",
                    "Set up automated drift alerts",
                    "Document drift analysis findings",
                ]
            )

        return recommendations

    def _analyze_performance_trends(
        self, metrics_history: List[ModelMetrics]
    ) -> Dict[str, Any]:
        """Analyze performance trends over time"""
        if len(metrics_history) < 2:
            return {}

        # Extract metrics over time
        timestamps = [m.timestamp for m in metrics_history]
        accuracies = [m.accuracy for m in metrics_history if m.accuracy is not None]
        latencies = [m.latency_ms for m in metrics_history if m.latency_ms is not None]

        trends = {}

        if len(accuracies) >= 2:
            # Simple trend calculation
            accuracy_trend = (
                "improving" if accuracies[-1] > accuracies[0] else "degrading"
            )
            accuracy_change = (
                ((accuracies[-1] - accuracies[0]) / accuracies[0] * 100)
                if accuracies[0] > 0
                else 0
            )

            trends["accuracy"] = {
                "trend": accuracy_trend,
                "change_percentage": accuracy_change,
                "current": accuracies[-1],
                "initial": accuracies[0],
            }

        if len(latencies) >= 2:
            latency_trend = "improving" if latencies[-1] < latencies[0] else "degrading"
            latency_change = (
                ((latencies[-1] - latencies[0]) / latencies[0] * 100)
                if latencies[0] > 0
                else 0
            )

            trends["latency"] = {
                "trend": latency_trend,
                "change_percentage": latency_change,
                "current": latencies[-1],
                "initial": latencies[0],
            }

        return trends

    def _generate_model_recommendations(
        self, metrics_history: List[ModelMetrics], drift_events: List[AuditEvent]
    ) -> List[str]:
        """Generate model-specific recommendations"""
        recommendations = []

        if len(drift_events) > 5:  # Frequent drift
            recommendations.append("Consider implementing adaptive model updates")
            recommendations.append("Review data pipeline stability")

        if metrics_history:
            latest_metrics = metrics_history[-1]

            if latest_metrics.accuracy and latest_metrics.accuracy < 0.8:
                recommendations.append(
                    "Model accuracy below acceptable threshold - retraining recommended"
                )

            if latest_metrics.latency_ms and latest_metrics.latency_ms > 1000:
                recommendations.append(
                    "Model latency high - consider optimization or scaling"
                )

            if latest_metrics.drift_score and latest_metrics.drift_score > 0.2:
                recommendations.append(
                    "Implement automated drift detection and alerting"
                )

        if not recommendations:
            recommendations.append(
                "Model performance stable - continue current monitoring"
            )

        return recommendations


# ===== MAIN MLOPS GOVERNANCE SYSTEM =====


class MLOpsGovernanceSystem:
    """
    Comprehensive MLOps Governance and Audit System
    Provides enterprise-grade governance, compliance, and audit capabilities
    """

    def __init__(self, memory_layer: SharedMemoryLayer):
        self.memory_layer = memory_layer
        self.audit_logger = ComprehensiveAuditLogger(memory_layer)
        self.compliance_monitor = EnterpriseComplianceMonitor(
            self.audit_logger, memory_layer
        )
        self.drift_detector = StatisticalDriftDetector(self.audit_logger, memory_layer)
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

        # System state
        self._initialized = False
        self.governance_statistics = {
            "total_audits": 0,
            "compliance_checks": 0,
            "drift_detections": 0,
            "violations_found": 0,
            "violations_remediated": 0,
            "system_start_time": time.time(),
        }

        # Background tasks
        self._audit_task: Optional[asyncio.Task] = None
        self._compliance_task: Optional[asyncio.Task] = None
        self._drift_monitoring_task: Optional[asyncio.Task] = None

    async def initialize(self):
        """Initialize the MLOps governance system"""
        if self._initialized:
            return

        try:
            # Start background monitoring tasks
            self._audit_task = asyncio.create_task(self._continuous_audit_monitoring())
            self._compliance_task = asyncio.create_task(
                self._continuous_compliance_monitoring()
            )
            self._drift_monitoring_task = asyncio.create_task(
                self._continuous_drift_monitoring()
            )

            self._initialized = True

            # Log system initialization
            await self.audit_logger.log_event(
                AuditEvent(
                    event_id=f"governance_init_{uuid.uuid4().hex[:8]}",
                    event_type=AuditEventType.CONFIGURATION_CHANGE,
                    timestamp=time.time(),
                    agent_id="mlops_governance_system",
                    workflow_id=None,
                    user_id="system",
                    action="initialize_governance_system",
                    metadata={
                        "initialization_time": time.time(),
                        "components": [
                            "audit_logger",
                            "compliance_monitor",
                            "drift_detector",
                        ],
                    },
                    risk_level=RiskLevel.LOW,
                )
            )

            self.logger.info("MLOps Governance System initialized successfully")

        except Exception as e:
            self.logger.error(f"Failed to initialize MLOps Governance System: {e}")
            raise

    async def shutdown(self):
        """Gracefully shutdown the governance system"""
        if not self._initialized:
            return

        self.logger.info("Shutting down MLOps Governance System")

        # Cancel background tasks
        for task in [
            self._audit_task,
            self._compliance_task,
            self._drift_monitoring_task,
        ]:
            if task:
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass

        # Final audit log
        await self.audit_logger.log_event(
            AuditEvent(
                event_id=f"governance_shutdown_{uuid.uuid4().hex[:8]}",
                event_type=AuditEventType.CONFIGURATION_CHANGE,
                timestamp=time.time(),
                agent_id="mlops_governance_system",
                workflow_id=None,
                user_id="system",
                action="shutdown_governance_system",
                metadata={
                    "shutdown_time": time.time(),
                    "uptime_seconds": time.time()
                    - self.governance_statistics["system_start_time"],
                    "final_statistics": self.governance_statistics,
                },
                risk_level=RiskLevel.LOW,
            )
        )

        self._initialized = False
        self.logger.info("MLOps Governance System shutdown complete")

    async def audit_agent_execution(
        self,
        agent_id: AgentId,
        workflow_id: str,
        agent_response: AgentResponse,
        user_id: Optional[str] = None,
    ):
        """Audit agent execution with comprehensive logging"""
        await self.audit_logger.log_event(
            AuditEvent(
                event_id=f"agent_exec_{agent_response.task_id}",
                event_type=AuditEventType.AGENT_EXECUTION,
                timestamp=time.time(),
                agent_id=agent_id,
                workflow_id=workflow_id,
                user_id=user_id,
                action=f"execute_task_{agent_response.task_id}",
                metadata={
                    "task_status": agent_response.status.value,
                    "execution_time": agent_response.execution_time_seconds,
                    "confidence_score": agent_response.confidence_score,
                    "result_hash": hashlib.sha256(
                        str(agent_response.result).encode()
                    ).hexdigest()[:16],
                },
                risk_level=RiskLevel.HIGH
                if agent_response.status == TaskStatus.FAILED
                else RiskLevel.LOW,
                data_hash=hashlib.sha256(
                    str(agent_response.result).encode()
                ).hexdigest(),
            )
        )

        self.governance_statistics["total_audits"] += 1

    async def audit_workflow_lifecycle(
        self,
        workflow_id: str,
        workflow_state: OrchestrationState,
        event_type: AuditEventType,
        user_id: Optional[str] = None,
    ):
        """Audit workflow lifecycle events"""
        await self.audit_logger.log_event(
            AuditEvent(
                event_id=f"workflow_{event_type.value}_{workflow_id}",
                event_type=event_type,
                timestamp=time.time(),
                agent_id=None,
                workflow_id=workflow_id,
                user_id=user_id,
                action=f"workflow_{event_type.value}",
                metadata={
                    "workflow_status": workflow_state.get("workflow_status"),
                    "current_step": workflow_state.get("current_step"),
                    "steps_completed": len(
                        [
                            s
                            for s in workflow_state.get("step_history", [])
                            if s.startswith("completed_")
                        ]
                    ),
                    "error_count": len(workflow_state.get("error_messages", [])),
                },
                risk_level=RiskLevel.MEDIUM
                if workflow_state.get("error_messages")
                else RiskLevel.LOW,
            )
        )

    async def check_system_compliance(
        self, system_data: Dict[str, Any]
    ) -> Dict[str, ComplianceCheck]:
        """Perform comprehensive system compliance check"""
        compliance_results = {}

        # Check all governance policies
        for policy_type in GovernancePolicy:
            try:
                compliance_check = await self.compliance_monitor.check_compliance(
                    policy_type, system_data
                )
                compliance_results[policy_type.value] = compliance_check

                self.governance_statistics["compliance_checks"] += 1

                if compliance_check.violations:
                    self.governance_statistics["violations_found"] += len(
                        compliance_check.violations
                    )

            except Exception as e:
                self.logger.error(
                    f"Compliance check failed for {policy_type.value}: {e}"
                )
                continue

        return compliance_results

    async def monitor_model_drift(
        self,
        model_id: str,
        current_metrics: ModelMetrics,
        baseline_metrics: Optional[ModelMetrics] = None,
    ) -> Dict[str, Any]:
        """Monitor model for drift and performance degradation"""

        # Track current metrics
        await self.drift_detector.track_model_metrics(current_metrics)

        # Perform drift detection if baseline provided
        drift_result = None
        if baseline_metrics:
            drift_result = await self.drift_detector.detect_drift(
                model_id, current_metrics.to_dict(), baseline_metrics.to_dict()
            )

            self.governance_statistics["drift_detections"] += 1

        return drift_result or {
            "message": "Metrics tracked, no drift analysis performed"
        }

    async def generate_governance_report(
        self, time_range: Tuple[float, float]
    ) -> Dict[str, Any]:
        """Generate comprehensive governance report"""
        start_time, end_time = time_range

        try:
            report = {
                "report_id": f"governance_report_{int(time.time())}",
                "time_range": {"start": start_time, "end": end_time},
                "generated_at": time.time(),
                "system_statistics": self.governance_statistics.copy(),
                "audit_summary": {},
                "compliance_summary": {},
                "drift_summary": {},
                "risk_assessment": {},
                "recommendations": [],
            }

            # Audit summary
            audit_stats = await self.audit_logger.get_event_statistics(time_range)
            report["audit_summary"] = audit_stats

            # Compliance dashboard
            compliance_dashboard = (
                await self.compliance_monitor.get_compliance_dashboard()
            )
            report["compliance_summary"] = compliance_dashboard

            # Risk assessment
            risk_events = await self.audit_logger.query_events(
                {"start_time": start_time, "end_time": end_time, "risk_level": "high"},
                limit=100,
            )

            critical_events = await self.audit_logger.query_events(
                {
                    "start_time": start_time,
                    "end_time": end_time,
                    "risk_level": "critical",
                },
                limit=100,
            )

            report["risk_assessment"] = {
                "high_risk_events": len(risk_events),
                "critical_events": len(critical_events),
                "total_risk_events": len(risk_events) + len(critical_events),
            }

            # Generate overall recommendations
            report["recommendations"] = self._generate_governance_recommendations(
                report
            )

            # Store report
            await self.memory_layer.store_context(
                agent_id="mlops_governance_system",
                context_id="governance_report",
                session_id=report["report_id"],
                data=report,
                ttl_seconds=365 * 24 * 3600,  # Keep for 1 year
                priority=5,
            )

            return report

        except Exception as e:
            self.logger.error(f"Failed to generate governance report: {e}")
            return {
                "error": str(e),
                "generated_at": time.time(),
                "report_id": f"error_report_{int(time.time())}",
            }

    async def remediate_compliance_violations(
        self, policy_type: GovernancePolicy
    ) -> Dict[str, Any]:
        """Attempt to remediate compliance violations for a specific policy"""
        try:
            # Get recent compliance checks for this policy
            recent_checks = [
                check
                for check in self.compliance_monitor.compliance_history
                if check.policy_type == policy_type
                and check.timestamp > time.time() - 24 * 3600
            ]

            if not recent_checks:
                return {
                    "message": "No recent compliance checks found",
                    "violations_remediated": 0,
                }

            latest_check = max(recent_checks, key=lambda x: x.timestamp)

            if not latest_check.violations:
                return {
                    "message": "No violations found to remediate",
                    "violations_remediated": 0,
                }

            remediation_results = []
            successful_remediations = 0

            for violation in latest_check.violations:
                rule_id = violation.get("rule_id")
                if rule_id:
                    result = await self.compliance_monitor.remediate_violation(rule_id)
                    remediation_results.append(result)

                    if result.get("success", False):
                        successful_remediations += 1
                        self.governance_statistics["violations_remediated"] += 1

            return {
                "policy_type": policy_type.value,
                "violations_found": len(latest_check.violations),
                "violations_remediated": successful_remediations,
                "remediation_results": remediation_results,
                "success_rate": successful_remediations / len(latest_check.violations)
                if latest_check.violations
                else 0,
            }

        except Exception as e:
            self.logger.error(
                f"Failed to remediate violations for {policy_type.value}: {e}"
            )
            return {"error": str(e), "violations_remediated": 0}

    async def get_system_health(self) -> Dict[str, Any]:
        """Get overall system health from governance perspective"""
        try:
            health_report = {
                "timestamp": time.time(),
                "governance_system_status": "operational"
                if self._initialized
                else "not_initialized",
                "uptime_seconds": time.time()
                - self.governance_statistics["system_start_time"],
                "statistics": self.governance_statistics.copy(),
                "recent_activity": {},
                "health_indicators": {},
            }

            # Recent activity (last hour)
            recent_events = await self.audit_logger.query_events(
                {"start_time": time.time() - 3600}, limit=1000
            )

            health_report["recent_activity"] = {
                "total_events": len(recent_events),
                "event_types": {},
                "risk_distribution": {},
            }

            for event in recent_events:
                event_type = event.event_type.value
                risk_level = event.risk_level.value

                health_report["recent_activity"]["event_types"][event_type] = (
                    health_report["recent_activity"]["event_types"].get(event_type, 0)
                    + 1
                )

                health_report["recent_activity"]["risk_distribution"][risk_level] = (
                    health_report["recent_activity"]["risk_distribution"].get(
                        risk_level, 0
                    )
                    + 1
                )

            # Health indicators
            critical_events = health_report["recent_activity"]["risk_distribution"].get(
                "critical", 0
            )
            high_risk_events = health_report["recent_activity"][
                "risk_distribution"
            ].get("high", 0)

            health_report["health_indicators"] = {
                "overall_health": "healthy"
                if critical_events == 0 and high_risk_events < 5
                else "degraded",
                "audit_system": "operational",
                "compliance_monitoring": "operational",
                "drift_detection": "operational",
            }

            return health_report

        except Exception as e:
            self.logger.error(f"Failed to get system health: {e}")
            return {
                "error": str(e),
                "timestamp": time.time(),
                "governance_system_status": "error",
            }

    # Background monitoring tasks

    async def _continuous_audit_monitoring(self):
        """Continuous audit monitoring background task"""
        while self._initialized:
            try:
                # Archive old audit events periodically
                archived_count = await self.audit_logger.archive_old_events(
                    90
                )  # Archive events older than 90 days

                if archived_count > 0:
                    self.logger.info(f"Archived {archived_count} old audit events")

                await asyncio.sleep(3600)  # Run every hour

            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Audit monitoring task failed: {e}")
                await asyncio.sleep(3600)

    async def _continuous_compliance_monitoring(self):
        """Continuous compliance monitoring background task"""
        while self._initialized:
            try:
                # Perform periodic compliance checks
                system_data = {"timestamp": time.time(), "system_health": "operational"}

                # Run compliance checks for critical policies
                critical_policies = [
                    GovernancePolicy.DATA_PRIVACY,
                    GovernancePolicy.PERFORMANCE_THRESHOLD,
                    GovernancePolicy.RESOURCE_LIMITS,
                ]

                for policy in critical_policies:
                    try:
                        await self.compliance_monitor.check_compliance(
                            policy, system_data
                        )
                    except Exception as e:
                        self.logger.error(
                            f"Compliance check failed for {policy.value}: {e}"
                        )

                await asyncio.sleep(1800)  # Run every 30 minutes

            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Compliance monitoring task failed: {e}")
                await asyncio.sleep(1800)

    async def _continuous_drift_monitoring(self):
        """Continuous drift monitoring background task"""
        while self._initialized:
            try:
                # Monitor for models that haven't been checked recently
                current_time = time.time()

                for (
                    model_id,
                    metrics_history,
                ) in self.drift_detector.model_metrics_history.items():
                    if metrics_history:
                        latest_metric = metrics_history[-1]

                        # If model hasn't been updated in 24 hours, create an alert
                        if current_time - latest_metric.timestamp > 24 * 3600:
                            await self.audit_logger.log_event(
                                AuditEvent(
                                    event_id=f"model_stale_{model_id}_{uuid.uuid4().hex[:8]}",
                                    event_type=AuditEventType.MODEL_DRIFT,
                                    timestamp=current_time,
                                    agent_id=None,
                                    workflow_id=None,
                                    user_id=None,
                                    action=f"stale_model_alert_{model_id}",
                                    resource_id=model_id,
                                    metadata={
                                        "last_update": latest_metric.timestamp,
                                        "hours_since_update": (
                                            current_time - latest_metric.timestamp
                                        )
                                        / 3600,
                                    },
                                    risk_level=RiskLevel.MEDIUM,
                                )
                            )

                await asyncio.sleep(7200)  # Run every 2 hours

            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Drift monitoring task failed: {e}")
                await asyncio.sleep(7200)

    def _generate_governance_recommendations(self, report: Dict[str, Any]) -> List[str]:
        """Generate governance recommendations based on report analysis"""
        recommendations = []

        # Analyze audit summary
        audit_summary = report.get("audit_summary", {})
        if audit_summary.get("security_events", 0) > 10:
            recommendations.append(
                "High number of security events detected - review security policies"
            )

        if audit_summary.get("error_events", 0) > 20:
            recommendations.append(
                "Elevated error rate - investigate system stability issues"
            )

        # Analyze compliance summary
        compliance_summary = report.get("compliance_summary", {})
        overall_compliance = compliance_summary.get("overall_compliance", {})

        if overall_compliance.get("compliance_percentage", 100) < 80:
            recommendations.append(
                "System compliance below 80% - immediate attention required"
            )

        if overall_compliance.get("total_violations", 0) > 5:
            recommendations.append(
                "Multiple compliance violations - implement remediation plan"
            )

        # Analyze risk assessment
        risk_assessment = report.get("risk_assessment", {})
        if risk_assessment.get("critical_events", 0) > 0:
            recommendations.append(
                "Critical risk events detected - escalate to security team"
            )

        if risk_assessment.get("high_risk_events", 0) > 10:
            recommendations.append(
                "High number of risk events - review risk management procedures"
            )

        # General recommendations
        if not recommendations:
            recommendations.append(
                "System governance appears healthy - continue current monitoring"
            )

        recommendations.append("Regular governance report review recommended")
        recommendations.append(
            "Consider implementing automated remediation for common violations"
        )

        return recommendations


# Factory for creating MLOps Governance System instances
class MLOpsGovernanceSystemFactory:
    """Factory for creating MLOps Governance System instances"""

    @staticmethod
    async def create_system(
        memory_layer: Optional[SharedMemoryLayer] = None,
    ) -> MLOpsGovernanceSystem:
        """Create and initialize MLOps governance system"""
        if memory_layer is None:
            from shared_memory_layer import SharedMemoryFactory

            memory_layer = SharedMemoryFactory.create_sqlite_backend()
            await memory_layer.initialize()

        system = MLOpsGovernanceSystem(memory_layer)
        await system.initialize()
        return system

    @staticmethod
    @asynccontextmanager
    async def create_with_lifecycle(memory_layer: Optional[SharedMemoryLayer] = None):
        """Create system with automatic lifecycle management"""
        system = await MLOpsGovernanceSystemFactory.create_system(memory_layer)
        try:
            yield system
        finally:
            await system.shutdown()


if __name__ == "__main__":

    async def demo():
        """Demonstration of MLOps Governance and Audit System"""

        async with MLOpsGovernanceSystemFactory.create_with_lifecycle() as governance:
            # Simulate agent execution audit
            from specialized_agents import AgentResponse, TaskStatus

            mock_response = AgentResponse(
                agent_id="test_agent",
                task_id="test_task_001",
                status=TaskStatus.COMPLETED,
                result={"output": "test result"},
                execution_time_seconds=1.5,
                confidence_score=0.9,
            )

            await governance.audit_agent_execution(
                agent_id="test_agent",
                workflow_id="test_workflow",
                agent_response=mock_response,
                user_id="demo_user",
            )

            print("✓ Agent execution audited")

            # Perform compliance check
            system_data = {
                "success_rate": 0.75,  # Below threshold
                "avg_execution_time": 250,
                "cpu_usage": 85,  # Above threshold
                "memory_usage": 80,
                "contains_pii": True,
                "is_encrypted": False,  # Privacy violation
            }

            compliance_results = await governance.check_system_compliance(system_data)

            print(
                f"✓ Compliance checks completed: {len(compliance_results)} policies checked"
            )

            for policy, result in compliance_results.items():
                print(
                    f"  - {policy}: {result.compliance_level.value} (score: {result.score:.2f})"
                )

            # Monitor model drift
            current_metrics = ModelMetrics(
                model_id="test_model_001",
                timestamp=time.time(),
                accuracy=0.82,
                precision=0.85,
                recall=0.78,
                latency_ms=150,
                drift_score=0.15,
            )

            baseline_metrics = ModelMetrics(
                model_id="test_model_001",
                timestamp=time.time() - 86400,
                accuracy=0.88,
                precision=0.87,
                recall=0.85,
                latency_ms=120,
                drift_score=0.05,
            )

            drift_result = await governance.monitor_model_drift(
                "test_model_001", current_metrics, baseline_metrics
            )

            print(
                f"✓ Model drift monitoring: Drift detected = {drift_result.get('drift_detected', False)}"
            )
            if drift_result.get("drift_detected"):
                print(f"  - Drift score: {drift_result.get('drift_score', 0):.3f}")
                print(f"  - Drift type: {drift_result.get('drift_type', 'unknown')}")

            # Generate governance report
            time_range = (time.time() - 3600, time.time())  # Last hour
            report = await governance.generate_governance_report(time_range)

            print(f"✓ Governance report generated: {report['report_id']}")
            print(f"  - Total audits: {report['system_statistics']['total_audits']}")
            print(
                f"  - Compliance checks: {report['system_statistics']['compliance_checks']}"
            )
            print(
                f"  - Violations found: {report['system_statistics']['violations_found']}"
            )

            # Get system health
            health = await governance.get_system_health()
            print(f"✓ System health: {health['health_indicators']['overall_health']}")
            print(f"  - Uptime: {health['uptime_seconds']:.0f} seconds")

    asyncio.run(demo())
