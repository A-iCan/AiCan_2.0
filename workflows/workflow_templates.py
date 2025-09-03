#!/usr/bin/env python3
"""
AiCan Workflow Templates
Based on the comprehensive Notion framework with 10/80/10 strategic model
"""

from typing import Dict, List, Any
from enum import Enum


class WorkflowPhase(Enum):
    """Workflow execution phases"""

    PLANNING = "planning"  # 10% - Human Input
    EXECUTION = "execution"  # 80% - AI Build
    REFINEMENT = "refinement"  # 10% - Human Polish


class WorkflowTemplate:
    """Base template for all workflows"""

    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
        self.phases = {}
        self.tools = []
        self.metrics = {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "phases": self.phases,
            "tools": self.tools,
            "metrics": self.metrics,
        }


# Workflow Templates based on Notion Framework
WORKFLOW_TEMPLATES = {
    "data_pipeline": {
        "name": "Data Processing Pipeline",
        "description": "Transform, validate, and analyze data with ML capabilities",
        "phases": {
            WorkflowPhase.PLANNING: {
                "tools": ["DocumentationGenerator"],
                "duration_percentage": 10,
            },
            WorkflowPhase.EXECUTION: {
                "tools": [
                    "DataTransformer",
                    "DataValidator",
                    "MLModel",
                    "DatabaseOperator",
                ],
                "duration_percentage": 80,
            },
            WorkflowPhase.REFINEMENT: {
                "tools": ["TestingFramework", "SystemMonitor"],
                "duration_percentage": 10,
            },
        },
        "tools": [
            "DataTransformer",
            "DataValidator",
            "MLModel",
            "DatabaseOperator",
            "TestingFramework",
            "SystemMonitor",
            "DocumentationGenerator",
        ],
        "parameters": {
            "input_format": "json",
            "output_format": "parquet",
            "validation_rules": ["schema", "completeness", "consistency"],
            "ml_operations": ["feature_engineering", "training", "prediction"],
        },
    },
    "code_quality_workflow": {
        "name": "Code Quality & Deployment",
        "description": "Analyze, test, secure, and deploy code with continuous improvement",
        "phases": {
            WorkflowPhase.PLANNING: {
                "tools": ["CodeQualityAnalyzer", "SecurityAnalyzer"],
                "duration_percentage": 10,
            },
            WorkflowPhase.EXECUTION: {
                "tools": ["TestingFramework", "DeploymentManager", "APIIntegrator"],
                "duration_percentage": 80,
            },
            WorkflowPhase.REFINEMENT: {
                "tools": ["DocumentationGenerator", "SystemMonitor"],
                "duration_percentage": 10,
            },
        },
        "tools": [
            "CodeQualityAnalyzer",
            "SecurityAnalyzer",
            "TestingFramework",
            "DeploymentManager",
            "APIIntegrator",
            "DocumentationGenerator",
            "SystemMonitor",
        ],
        "parameters": {
            "language": "python",
            "quality_metrics": ["complexity", "coverage", "duplication"],
            "security_checks": ["vulnerabilities", "dependencies", "secrets"],
            "deployment_target": "production",
        },
    },
    "multi_agent_orchestration": {
        "name": "Multi-Agent Orchestration",
        "description": "Coordinate multiple AI agents with LangGraph decision-making",
        "phases": {
            WorkflowPhase.PLANNING: {
                "tools": ["DocumentationGenerator"],
                "duration_percentage": 10,
                "agents": ["BabyAGI", "Notion AI"],
            },
            WorkflowPhase.EXECUTION: {
                "tools": ["APIIntegrator", "DataTransformer", "MLModel"],
                "duration_percentage": 80,
                "agents": ["ChatGPT", "Gemini Agent", "Grok Think", "LangGraph"],
            },
            WorkflowPhase.REFINEMENT: {
                "tools": ["SystemMonitor", "TestingFramework"],
                "duration_percentage": 10,
                "agents": ["MLflow", "TrustArc"],
            },
        },
        "tools": [
            "APIIntegrator",
            "DataTransformer",
            "MLModel",
            "SystemMonitor",
            "TestingFramework",
            "DocumentationGenerator",
        ],
        "parameters": {
            "orchestration_mode": "hierarchical",
            "communication_protocol": "async",
            "task_routing": "dynamic",
            "feedback_loop": True,
        },
    },
    "continuous_improvement": {
        "name": "Continuous Improvement Pipeline",
        "description": "Feedback collection, analysis, and automated optimization",
        "phases": {
            WorkflowPhase.PLANNING: {
                "tools": ["SystemMonitor", "DataValidator"],
                "duration_percentage": 10,
            },
            WorkflowPhase.EXECUTION: {
                "tools": ["MLModel", "DataTransformer", "CodeQualityAnalyzer"],
                "duration_percentage": 80,
            },
            WorkflowPhase.REFINEMENT: {
                "tools": ["DeploymentManager", "DocumentationGenerator"],
                "duration_percentage": 10,
            },
        },
        "tools": [
            "SystemMonitor",
            "DataValidator",
            "MLModel",
            "DataTransformer",
            "CodeQualityAnalyzer",
            "DeploymentManager",
            "DocumentationGenerator",
        ],
        "parameters": {
            "metrics": ["performance", "accuracy", "response_time"],
            "optimization_threshold": 0.95,
            "auto_deploy": True,
            "ab_testing": True,
        },
    },
    "full_stack_development": {
        "name": "Full Stack Development Workflow",
        "description": "End-to-end application development with testing and deployment",
        "phases": {
            WorkflowPhase.PLANNING: {
                "tools": ["DocumentationGenerator", "CodeQualityAnalyzer"],
                "duration_percentage": 10,
            },
            WorkflowPhase.EXECUTION: {
                "tools": [
                    "APIIntegrator",
                    "DatabaseOperator",
                    "FileManager",
                    "TestingFramework",
                ],
                "duration_percentage": 80,
            },
            WorkflowPhase.REFINEMENT: {
                "tools": ["SecurityAnalyzer", "DeploymentManager", "SystemMonitor"],
                "duration_percentage": 10,
            },
        },
        "tools": [
            "DocumentationGenerator",
            "CodeQualityAnalyzer",
            "APIIntegrator",
            "DatabaseOperator",
            "FileManager",
            "TestingFramework",
            "SecurityAnalyzer",
            "DeploymentManager",
            "SystemMonitor",
        ],
        "parameters": {
            "frontend": "react",
            "backend": "python",
            "database": "postgresql",
            "testing": ["unit", "integration", "e2e"],
            "ci_cd": True,
        },
    },
    "security_compliance": {
        "name": "Security & Compliance Workflow",
        "description": "Security analysis, vulnerability scanning, and compliance checking",
        "phases": {
            WorkflowPhase.PLANNING: {
                "tools": ["SecurityAnalyzer", "DocumentationGenerator"],
                "duration_percentage": 10,
            },
            WorkflowPhase.EXECUTION: {
                "tools": ["CodeQualityAnalyzer", "TestingFramework", "DataValidator"],
                "duration_percentage": 80,
            },
            WorkflowPhase.REFINEMENT: {
                "tools": ["SystemMonitor", "DeploymentManager"],
                "duration_percentage": 10,
            },
        },
        "tools": [
            "SecurityAnalyzer",
            "DocumentationGenerator",
            "CodeQualityAnalyzer",
            "TestingFramework",
            "DataValidator",
            "SystemMonitor",
            "DeploymentManager",
        ],
        "parameters": {
            "compliance_standards": ["SOC2", "GDPR", "HIPAA"],
            "vulnerability_scan": True,
            "penetration_testing": False,
            "audit_logging": True,
        },
    },
    "performance_monitoring": {
        "name": "Performance Monitoring & Optimization",
        "description": "System monitoring with automated performance optimization",
        "phases": {
            WorkflowPhase.PLANNING: {
                "tools": ["SystemMonitor", "DataValidator"],
                "duration_percentage": 10,
            },
            WorkflowPhase.EXECUTION: {
                "tools": ["MLModel", "DataTransformer", "APIIntegrator"],
                "duration_percentage": 80,
            },
            WorkflowPhase.REFINEMENT: {
                "tools": ["DeploymentManager", "DocumentationGenerator"],
                "duration_percentage": 10,
            },
        },
        "tools": [
            "SystemMonitor",
            "DataValidator",
            "MLModel",
            "DataTransformer",
            "APIIntegrator",
            "DeploymentManager",
            "DocumentationGenerator",
        ],
        "parameters": {
            "metrics": ["cpu", "memory", "disk", "network", "response_time"],
            "alert_thresholds": {"cpu": 80, "memory": 85, "disk": 90},
            "auto_scaling": True,
            "predictive_analytics": True,
        },
    },
    "n8n_integration": {
        "name": "n8n Workflow Orchestration",
        "description": "Integrate with n8n for complex workflow automation",
        "phases": {
            WorkflowPhase.PLANNING: {
                "tools": ["DocumentationGenerator"],
                "duration_percentage": 10,
            },
            WorkflowPhase.EXECUTION: {
                "tools": [
                    "APIIntegrator",
                    "DataTransformer",
                    "DatabaseOperator",
                    "FileManager",
                ],
                "duration_percentage": 80,
            },
            WorkflowPhase.REFINEMENT: {
                "tools": ["SystemMonitor", "TestingFramework"],
                "duration_percentage": 10,
            },
        },
        "tools": [
            "DocumentationGenerator",
            "APIIntegrator",
            "DataTransformer",
            "DatabaseOperator",
            "FileManager",
            "SystemMonitor",
            "TestingFramework",
        ],
        "parameters": {
            "n8n_webhook": "http://localhost:5678/webhook",
            "trigger_type": "webhook",
            "error_handling": "retry_with_backoff",
            "parallel_execution": True,
        },
    },
}


def get_workflow_template(template_name: str) -> Dict[str, Any]:
    """Get a specific workflow template"""
    return WORKFLOW_TEMPLATES.get(template_name, {})


def list_workflow_templates() -> List[str]:
    """List all available workflow templates"""
    return list(WORKFLOW_TEMPLATES.keys())


def create_custom_workflow(
    name: str, tools: List[str], parameters: Dict[str, Any]
) -> Dict[str, Any]:
    """Create a custom workflow with specified tools and parameters"""
    return {
        "name": name,
        "description": "Custom workflow",
        "tools": tools,
        "parameters": parameters,
        "phases": {
            WorkflowPhase.PLANNING: {
                "tools": tools[:2] if len(tools) > 2 else tools,
                "duration_percentage": 10,
            },
            WorkflowPhase.EXECUTION: {"tools": tools, "duration_percentage": 80},
            WorkflowPhase.REFINEMENT: {
                "tools": tools[-2:] if len(tools) > 2 else tools,
                "duration_percentage": 10,
            },
        },
    }
