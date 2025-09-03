"""
Enterprise Workflow Templates for AiCan 2.0

Provides production-ready workflow templates that integrate with the enhanced
optimization and monitoring systems.

Chain of Command: All templates follow Claude Code → Tu Agent → User approval flow.
Tu Agent has primary approval authority for template execution and configuration.
"""

import json
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from enum import Enum

from aican.agents.workflow_configuration_agent import (
    WorkflowTemplate,
    WorkflowType,
    CoordinationPattern,
)


class TemplateCategory(Enum):
    """Categories of enterprise workflow templates"""

    PRODUCTION = "production"
    DEVELOPMENT = "development"
    TESTING = "testing"
    MONITORING = "monitoring"
    SECURITY = "security"
    INTEGRATION = "integration"
    BACKUP = "backup"
    INCIDENT_RESPONSE = "incident_response"


@dataclass
class WorkflowSchema:
    """Schema definition for workflow validation"""

    required_inputs: List[str]
    optional_inputs: List[str]
    output_schema: Dict[str, str]
    validation_rules: List[Dict[str, Any]]
    resource_requirements: Dict[str, Any]
    security_requirements: List[str]


class EnterpriseWorkflowTemplates:
    """Factory for creating enterprise-grade workflow templates"""

    @staticmethod
    def create_production_deployment_template() -> WorkflowTemplate:
        """Create production deployment workflow with zero-downtime strategy"""
        return WorkflowTemplate(
            id=f"production_deployment_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            name="Production Deployment (Zero-Downtime)",
            description="Enterprise-grade production deployment with blue-green strategy, monitoring, and automatic rollback",
            type=WorkflowType.DEPLOYMENT,
            coordination_pattern=CoordinationPattern.PIPELINE,
            agents=[
                "TuNotionAgent",  # Master orchestrator
                "DeploymentOrchestrationAgent",
                "EnvironmentAgent",
                "MonitoringAgent",
                "SecurityAgent",
                "BackupAgent",
            ],
            steps=[
                {
                    "step": 1,
                    "agent": "TuNotionAgent",
                    "action": "approve_deployment",
                    "inputs": ["deployment_request", "change_log"],
                    "outputs": ["deployment_approval"],
                    "approval_required": True,
                    "timeout": 300,
                },
                {
                    "step": 2,
                    "agent": "BackupAgent",
                    "action": "create_backup",
                    "inputs": ["current_environment"],
                    "outputs": ["backup_snapshot"],
                    "parallel": False,
                    "critical": True,
                },
                {
                    "step": 3,
                    "agent": "SecurityAgent",
                    "action": "security_scan",
                    "inputs": ["deployment_artifacts"],
                    "outputs": ["security_clearance"],
                    "parallel": True,
                    "timeout": 180,
                },
                {
                    "step": 4,
                    "agent": "EnvironmentAgent",
                    "action": "prepare_blue_environment",
                    "inputs": ["deployment_config"],
                    "outputs": ["blue_environment_ready"],
                    "parallel": True,
                    "depends_on": ["security_clearance"],
                },
                {
                    "step": 5,
                    "agent": "DeploymentOrchestrationAgent",
                    "action": "deploy_to_blue",
                    "inputs": ["deployment_artifacts", "blue_environment_ready"],
                    "outputs": ["blue_deployment_complete"],
                    "timeout": 600,
                },
                {
                    "step": 6,
                    "agent": "MonitoringAgent",
                    "action": "health_check_blue",
                    "inputs": ["blue_deployment_complete"],
                    "outputs": ["blue_health_status"],
                    "timeout": 120,
                    "retry_attempts": 3,
                },
                {
                    "step": 7,
                    "agent": "DeploymentOrchestrationAgent",
                    "action": "traffic_switch",
                    "inputs": ["blue_health_status"],
                    "outputs": ["traffic_switched"],
                    "condition": "blue_health_status.healthy == true",
                    "rollback_on_failure": True,
                },
                {
                    "step": 8,
                    "agent": "MonitoringAgent",
                    "action": "post_deployment_monitoring",
                    "inputs": ["traffic_switched"],
                    "outputs": ["deployment_verification"],
                    "duration": 300,
                    "alert_on_anomaly": True,
                },
                {
                    "step": 9,
                    "agent": "TuNotionAgent",
                    "action": "deployment_complete",
                    "inputs": ["deployment_verification"],
                    "outputs": ["deployment_report"],
                    "notification_required": True,
                },
            ],
            triggers=[
                {
                    "type": "api",
                    "endpoint": "/workflows/production/deploy",
                    "authentication": "required",
                },
                {"type": "git", "event": "tag", "pattern": "v*.*.*", "branch": "main"},
                {
                    "type": "schedule",
                    "cron": "0 2 * * 1",  # Monday 2 AM
                    "description": "Weekly production deployment window",
                },
            ],
            outputs=[
                "deployment_approval",
                "backup_snapshot",
                "deployment_report",
                "performance_metrics",
            ],
            metadata={
                "estimated_duration": "15-30 minutes",
                "complexity": "high",
                "criticality": "high",
                "rollback_strategy": "blue_green",
                "approval_required": True,
                "tu_agent_oversight": True,
                "success_criteria": [
                    "zero_downtime_achieved",
                    "performance_maintained",
                    "security_validated",
                    "monitoring_healthy",
                ],
            },
            created_at=datetime.now(),
            version="2.0",
        )

    @staticmethod
    def create_incident_response_template() -> WorkflowTemplate:
        """Create incident response workflow with automatic escalation"""
        return WorkflowTemplate(
            id=f"incident_response_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            name="Incident Response Workflow",
            description="Automated incident detection, analysis, response, and escalation with Tu Agent oversight",
            type=WorkflowType.MONITORING,
            coordination_pattern=CoordinationPattern.EVENT_DRIVEN,
            agents=[
                "TuNotionAgent",  # Primary coordinator for critical incidents
                "IncidentDetectionAgent",
                "DiagnosticAgent",
                "RecoveryAgent",
                "AlertAgent",
                "DocumentationAgent",
            ],
            steps=[
                {
                    "step": 1,
                    "agent": "IncidentDetectionAgent",
                    "action": "detect_incident",
                    "inputs": ["system_metrics", "error_logs"],
                    "outputs": ["incident_classification"],
                    "timeout": 30,
                    "priority": "critical",
                },
                {
                    "step": 2,
                    "agent": "AlertAgent",
                    "action": "immediate_alert",
                    "inputs": ["incident_classification"],
                    "outputs": ["alert_sent"],
                    "parallel": True,
                    "condition": "incident_classification.severity >= 'high'",
                },
                {
                    "step": 3,
                    "agent": "TuNotionAgent",
                    "action": "assess_incident",
                    "inputs": ["incident_classification"],
                    "outputs": ["incident_assessment"],
                    "timeout": 60,
                    "escalate_immediately": True,
                },
                {
                    "step": 4,
                    "agent": "DiagnosticAgent",
                    "action": "analyze_root_cause",
                    "inputs": ["incident_classification", "system_state"],
                    "outputs": ["diagnostic_report"],
                    "parallel": True,
                    "timeout": 180,
                },
                {
                    "step": 5,
                    "agent": "RecoveryAgent",
                    "action": "attempt_auto_recovery",
                    "inputs": ["diagnostic_report", "incident_assessment"],
                    "outputs": ["recovery_result"],
                    "condition": "incident_assessment.auto_recovery_approved == true",
                    "timeout": 300,
                },
                {
                    "step": 6,
                    "agent": "TuNotionAgent",
                    "action": "evaluate_recovery",
                    "inputs": ["recovery_result", "system_metrics"],
                    "outputs": ["recovery_assessment"],
                    "timeout": 60,
                },
                {
                    "step": 7,
                    "agent": "DocumentationAgent",
                    "action": "create_incident_report",
                    "inputs": [
                        "incident_classification",
                        "diagnostic_report",
                        "recovery_result",
                    ],
                    "outputs": ["incident_report"],
                    "parallel": True,
                },
                {
                    "step": 8,
                    "agent": "TuNotionAgent",
                    "action": "post_incident_review",
                    "inputs": ["incident_report", "recovery_assessment"],
                    "outputs": ["action_items"],
                    "schedule_delay": 3600,  # 1 hour after incident
                },
            ],
            triggers=[
                {
                    "type": "threshold",
                    "metric": "error_rate",
                    "operator": ">",
                    "value": 0.05,
                    "window": "5m",
                },
                {
                    "type": "threshold",
                    "metric": "response_time",
                    "operator": ">",
                    "value": 5000,
                    "window": "1m",
                },
                {"type": "event", "source": "system", "event": "service_down"},
                {"type": "alert", "source": "monitoring", "severity": "critical"},
            ],
            outputs=[
                "incident_classification",
                "diagnostic_report",
                "recovery_result",
                "incident_report",
                "action_items",
            ],
            metadata={
                "estimated_duration": "5-60 minutes",
                "complexity": "high",
                "criticality": "critical",
                "auto_escalation": True,
                "tu_agent_required": True,
                "sla_requirements": {
                    "detection_time": "< 1 minute",
                    "response_time": "< 5 minutes",
                    "resolution_time": "< 30 minutes",
                },
            },
            created_at=datetime.now(),
            version="2.0",
        )

    @staticmethod
    def create_security_audit_template() -> WorkflowTemplate:
        """Create comprehensive security audit workflow"""
        return WorkflowTemplate(
            id=f"security_audit_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            name="Security Audit Workflow",
            description="Comprehensive security audit with vulnerability scanning, compliance checking, and remediation",
            type=WorkflowType.SECURITY,
            coordination_pattern=CoordinationPattern.PARALLEL,
            agents=[
                "TuNotionAgent",  # Approval authority for security changes
                "SecurityScannerAgent",
                "ComplianceAgent",
                "VulnerabilityAgent",
                "RemediationAgent",
                "DocumentationAgent",
            ],
            steps=[
                {
                    "step": 1,
                    "agent": "TuNotionAgent",
                    "action": "authorize_audit",
                    "inputs": ["audit_scope", "security_requirements"],
                    "outputs": ["audit_authorization"],
                    "approval_required": True,
                },
                {
                    "step": 2,
                    "agent": "SecurityScannerAgent",
                    "action": "infrastructure_scan",
                    "inputs": ["audit_authorization", "target_systems"],
                    "outputs": ["infrastructure_report"],
                    "parallel_group": "scanning",
                    "timeout": 1800,
                },
                {
                    "step": 3,
                    "agent": "VulnerabilityAgent",
                    "action": "vulnerability_assessment",
                    "inputs": ["audit_authorization", "codebase"],
                    "outputs": ["vulnerability_report"],
                    "parallel_group": "scanning",
                    "timeout": 3600,
                },
                {
                    "step": 4,
                    "agent": "ComplianceAgent",
                    "action": "compliance_check",
                    "inputs": ["audit_authorization", "policies"],
                    "outputs": ["compliance_report"],
                    "parallel_group": "scanning",
                    "timeout": 900,
                },
                {
                    "step": 5,
                    "agent": "TuNotionAgent",
                    "action": "review_findings",
                    "inputs": [
                        "infrastructure_report",
                        "vulnerability_report",
                        "compliance_report",
                    ],
                    "outputs": ["security_assessment"],
                    "depends_on": ["scanning"],
                    "timeout": 300,
                },
                {
                    "step": 6,
                    "agent": "RemediationAgent",
                    "action": "generate_remediation_plan",
                    "inputs": ["security_assessment"],
                    "outputs": ["remediation_plan"],
                    "condition": "security_assessment.issues_found == true",
                },
                {
                    "step": 7,
                    "agent": "TuNotionAgent",
                    "action": "approve_remediation",
                    "inputs": ["remediation_plan"],
                    "outputs": ["remediation_approval"],
                    "approval_required": True,
                    "condition": "remediation_plan.exists == true",
                },
                {
                    "step": 8,
                    "agent": "RemediationAgent",
                    "action": "implement_fixes",
                    "inputs": ["remediation_approval"],
                    "outputs": ["remediation_results"],
                    "condition": "remediation_approval.approved == true",
                    "timeout": 7200,
                },
                {
                    "step": 9,
                    "agent": "DocumentationAgent",
                    "action": "generate_audit_report",
                    "inputs": ["security_assessment", "remediation_results"],
                    "outputs": ["audit_report"],
                    "parallel": True,
                },
            ],
            triggers=[
                {
                    "type": "schedule",
                    "cron": "0 3 1 * *",  # Monthly on 1st at 3 AM
                    "description": "Monthly security audit",
                },
                {
                    "type": "api",
                    "endpoint": "/workflows/security/audit",
                    "authentication": "admin_required",
                },
                {
                    "type": "event",
                    "source": "security",
                    "event": "vulnerability_detected",
                },
            ],
            outputs=[
                "infrastructure_report",
                "vulnerability_report",
                "compliance_report",
                "security_assessment",
                "remediation_results",
                "audit_report",
            ],
            metadata={
                "estimated_duration": "2-6 hours",
                "complexity": "high",
                "criticality": "high",
                "compliance_standards": ["SOC2", "ISO27001", "NIST"],
                "tu_agent_oversight": True,
                "approval_checkpoints": 3,
                "confidentiality": "high",
            },
            created_at=datetime.now(),
            version="2.0",
        )

    @staticmethod
    def create_ci_cd_optimization_template() -> WorkflowTemplate:
        """Create CI/CD pipeline optimization workflow"""
        return WorkflowTemplate(
            id=f"cicd_optimization_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            name="CI/CD Pipeline Optimization",
            description="Intelligent CI/CD pipeline with caching, parallel execution, and smart testing",
            type=WorkflowType.DEVELOPMENT,
            coordination_pattern=CoordinationPattern.PIPELINE,
            agents=[
                "TuNotionAgent",  # Pipeline oversight
                "CacheOptimizationAgent",
                "TestOptimizationAgent",
                "BuildAgent",
                "QualityGateAgent",
                "DeploymentAgent",
            ],
            steps=[
                {
                    "step": 1,
                    "agent": "CacheOptimizationAgent",
                    "action": "analyze_cache_strategy",
                    "inputs": ["code_changes", "dependency_tree"],
                    "outputs": ["cache_strategy"],
                    "timeout": 60,
                },
                {
                    "step": 2,
                    "agent": "BuildAgent",
                    "action": "optimized_build",
                    "inputs": ["code_changes", "cache_strategy"],
                    "outputs": ["build_artifacts"],
                    "parallel_workers": 4,
                    "cache_enabled": True,
                    "timeout": 600,
                },
                {
                    "step": 3,
                    "agent": "TestOptimizationAgent",
                    "action": "smart_test_selection",
                    "inputs": ["code_changes", "test_history"],
                    "outputs": ["test_plan"],
                    "parallel": True,
                    "timeout": 120,
                },
                {
                    "step": 4,
                    "agent": "TestOptimizationAgent",
                    "action": "execute_tests",
                    "inputs": ["build_artifacts", "test_plan"],
                    "outputs": ["test_results"],
                    "depends_on": ["build_artifacts", "test_plan"],
                    "parallel_workers": 8,
                    "timeout": 900,
                },
                {
                    "step": 5,
                    "agent": "QualityGateAgent",
                    "action": "quality_analysis",
                    "inputs": ["build_artifacts", "test_results"],
                    "outputs": ["quality_report"],
                    "parallel": True,
                    "timeout": 300,
                },
                {
                    "step": 6,
                    "agent": "TuNotionAgent",
                    "action": "approve_for_deployment",
                    "inputs": ["quality_report", "test_results"],
                    "outputs": ["deployment_approval"],
                    "condition": "quality_report.gate_passed == true",
                    "approval_required": True,
                },
                {
                    "step": 7,
                    "agent": "DeploymentAgent",
                    "action": "deploy_to_staging",
                    "inputs": ["build_artifacts", "deployment_approval"],
                    "outputs": ["staging_deployment"],
                    "condition": "deployment_approval.approved == true",
                    "timeout": 300,
                },
                {
                    "step": 8,
                    "agent": "TestOptimizationAgent",
                    "action": "integration_tests",
                    "inputs": ["staging_deployment"],
                    "outputs": ["integration_results"],
                    "timeout": 600,
                },
                {
                    "step": 9,
                    "agent": "TuNotionAgent",
                    "action": "pipeline_complete",
                    "inputs": ["integration_results", "quality_report"],
                    "outputs": ["pipeline_report"],
                    "notification_required": True,
                },
            ],
            triggers=[
                {
                    "type": "git",
                    "event": "push",
                    "branch": ["main", "develop", "feature/*"],
                },
                {
                    "type": "git",
                    "event": "pull_request",
                    "action": ["opened", "synchronize"],
                },
                {
                    "type": "schedule",
                    "cron": "0 0 * * *",  # Nightly builds
                    "description": "Nightly integration build",
                },
            ],
            outputs=[
                "build_artifacts",
                "test_results",
                "quality_report",
                "integration_results",
                "pipeline_report",
            ],
            metadata={
                "estimated_duration": "5-20 minutes",
                "complexity": "medium",
                "optimization_features": [
                    "intelligent_caching",
                    "parallel_execution",
                    "smart_test_selection",
                    "incremental_builds",
                ],
                "performance_targets": {
                    "build_time": "< 5 minutes",
                    "test_time": "< 10 minutes",
                    "cache_hit_rate": "> 80%",
                },
                "tu_agent_checkpoints": ["deployment_approval"],
            },
            created_at=datetime.now(),
            version="2.0",
        )

    @staticmethod
    def get_workflow_schema(template_type: str) -> WorkflowSchema:
        """Get validation schema for workflow template type"""
        schemas = {
            "production_deployment": WorkflowSchema(
                required_inputs=[
                    "deployment_request",
                    "change_log",
                    "deployment_config",
                ],
                optional_inputs=["rollback_plan", "maintenance_window"],
                output_schema={
                    "deployment_approval": "object",
                    "backup_snapshot": "string",
                    "deployment_report": "object",
                    "performance_metrics": "object",
                },
                validation_rules=[
                    {"field": "deployment_request.version", "type": "semver"},
                    {"field": "change_log", "min_length": 10},
                    {
                        "field": "deployment_config.environment",
                        "enum": ["staging", "production"],
                    },
                ],
                resource_requirements={
                    "cpu": "2 cores",
                    "memory": "4GB",
                    "disk": "10GB",
                    "network": "1Gbps",
                },
                security_requirements=[
                    "deployment_approval_required",
                    "backup_verification",
                    "security_scan_passed",
                    "tu_agent_oversight",
                ],
            ),
            "incident_response": WorkflowSchema(
                required_inputs=["incident_trigger", "system_metrics"],
                optional_inputs=["context_data", "previous_incidents"],
                output_schema={
                    "incident_classification": "object",
                    "diagnostic_report": "object",
                    "recovery_result": "object",
                    "incident_report": "object",
                },
                validation_rules=[
                    {
                        "field": "incident_trigger.severity",
                        "enum": ["low", "medium", "high", "critical"],
                    },
                    {"field": "system_metrics", "required": True},
                ],
                resource_requirements={
                    "cpu": "1 core",
                    "memory": "2GB",
                    "response_time": "< 30s",
                },
                security_requirements=[
                    "incident_logging",
                    "access_audit",
                    "tu_agent_notification",
                ],
            ),
            "security_audit": WorkflowSchema(
                required_inputs=["audit_scope", "target_systems"],
                optional_inputs=["compliance_requirements", "previous_audits"],
                output_schema={
                    "infrastructure_report": "object",
                    "vulnerability_report": "object",
                    "compliance_report": "object",
                    "audit_report": "object",
                },
                validation_rules=[
                    {"field": "audit_scope", "required": True},
                    {"field": "target_systems", "min_items": 1},
                ],
                resource_requirements={
                    "cpu": "4 cores",
                    "memory": "8GB",
                    "disk": "20GB",
                    "duration": "2-6 hours",
                },
                security_requirements=[
                    "admin_authorization_required",
                    "audit_trail_enabled",
                    "secure_communication",
                    "data_encryption",
                    "tu_agent_approval",
                ],
            ),
            "cicd_optimization": WorkflowSchema(
                required_inputs=["code_changes", "dependency_tree"],
                optional_inputs=["test_history", "performance_baseline"],
                output_schema={
                    "build_artifacts": "object",
                    "test_results": "object",
                    "quality_report": "object",
                    "pipeline_report": "object",
                },
                validation_rules=[
                    {"field": "code_changes", "required": True},
                    {"field": "dependency_tree", "type": "object"},
                ],
                resource_requirements={
                    "cpu": "8 cores",
                    "memory": "16GB",
                    "disk": "50GB",
                    "parallel_workers": 8,
                },
                security_requirements=[
                    "code_scanning",
                    "dependency_audit",
                    "quality_gates",
                    "deployment_approval",
                ],
            ),
        }

        return schemas.get(
            template_type,
            WorkflowSchema(
                required_inputs=["input"],
                optional_inputs=[],
                output_schema={"output": "object"},
                validation_rules=[],
                resource_requirements={"cpu": "1 core", "memory": "1GB"},
                security_requirements=["basic_logging"],
            ),
        )

    @staticmethod
    def get_all_templates() -> List[WorkflowTemplate]:
        """Get all available enterprise templates"""
        return [
            EnterpriseWorkflowTemplates.create_production_deployment_template(),
            EnterpriseWorkflowTemplates.create_incident_response_template(),
            EnterpriseWorkflowTemplates.create_security_audit_template(),
            EnterpriseWorkflowTemplates.create_ci_cd_optimization_template(),
        ]

    @staticmethod
    def export_templates_config() -> Dict[str, Any]:
        """Export all templates as configuration file"""
        templates = EnterpriseWorkflowTemplates.get_all_templates()

        return {
            "version": "2.0",
            "generated_at": datetime.now().isoformat(),
            "tu_agent_integration": True,
            "chain_of_command": "Claude Code → Tu Agent → User",
            "templates": [asdict(template) for template in templates],
            "schemas": {
                "production_deployment": asdict(
                    EnterpriseWorkflowTemplates.get_workflow_schema(
                        "production_deployment"
                    )
                ),
                "incident_response": asdict(
                    EnterpriseWorkflowTemplates.get_workflow_schema("incident_response")
                ),
                "security_audit": asdict(
                    EnterpriseWorkflowTemplates.get_workflow_schema("security_audit")
                ),
                "cicd_optimization": asdict(
                    EnterpriseWorkflowTemplates.get_workflow_schema("cicd_optimization")
                ),
            },
            "metadata": {
                "total_templates": len(templates),
                "enterprise_ready": True,
                "production_validated": True,
                "tu_agent_compliance": True,
            },
        }


# Export configuration on module import
def save_enterprise_config():
    """Save enterprise configuration to file"""
    config = EnterpriseWorkflowTemplates.export_templates_config()

    with open("/Users/nguythe/AiCan_2.0/enterprise_workflow_config.json", "w") as f:
        json.dump(config, f, indent=2, default=str)

    return config


if __name__ == "__main__":
    # Generate and save configuration
    config = save_enterprise_config()
    print(
        f"Enterprise workflow configuration saved with {config['metadata']['total_templates']} templates"
    )
