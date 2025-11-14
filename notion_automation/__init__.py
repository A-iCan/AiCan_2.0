"""
[A]iCan Notion Automation System
A comprehensive automation framework for Notion
"""

__version__ = "1.0.0"
__author__ = "[A]iCan Development Team"

from .database_schema import (
    AutomationLog,
    ContentStatus,
    DatabaseSchemaManager,
    Feature,
    FeaturePhase,
    PodcastVideo,
    Project,
    ProjectStatus,
    Task,
    TaskStatus,
    TeamMember,
    Transcript,
)
from .external_integrations import (
    ExternalIntegrationManager,
    GitHubIntegration,
    MakeIntegration,
    N8NIntegration,
    SpeechToTextIntegration,
    ZapierIntegration,
)
from .formula_automations import (
    DueDateAlertFormula,
    FormulaAutomationManager,
    ProgressCalculationFormula,
    TeamWorkloadFormula,
    TimeTrackingFormula,
    VelocityFormula,
)
from .monitoring_system import (
    AlertManager,
    AlertSeverity,
    AutomationMonitor,
    InMemoryMetricStore,
    MonitoringSystem,
    PerformanceMonitor,
    ResourceMonitor,
)
from .native_automations import (
    AutomationManager,
    DefaultTasksForFeatureAutomation,
    NewMediaProcessingAutomation,
    NewTaskAssignmentAutomation,
    ProjectKickoffAutomation,
    TaskStatusChangeAutomation,
    TranscriptCompletionAutomation,
)

__all__ = [
    # Schema
    "Project",
    "Feature",
    "Task",
    "TeamMember",
    "PodcastVideo",
    "Transcript",
    "AutomationLog",
    "ProjectStatus",
    "TaskStatus",
    "FeaturePhase",
    "ContentStatus",
    "DatabaseSchemaManager",
    # Native Automations
    "NewTaskAssignmentAutomation",
    "TaskStatusChangeAutomation",
    "DefaultTasksForFeatureAutomation",
    "ProjectKickoffAutomation",
    "NewMediaProcessingAutomation",
    "TranscriptCompletionAutomation",
    "AutomationManager",
    # Formula Automations
    "ProgressCalculationFormula",
    "TimeTrackingFormula",
    "DueDateAlertFormula",
    "TeamWorkloadFormula",
    "VelocityFormula",
    "FormulaAutomationManager",
    # External Integrations
    "N8NIntegration",
    "ZapierIntegration",
    "MakeIntegration",
    "GitHubIntegration",
    "SpeechToTextIntegration",
    "ExternalIntegrationManager",
    # Monitoring
    "PerformanceMonitor",
    "ResourceMonitor",
    "AutomationMonitor",
    "AlertManager",
    "AlertSeverity",
    "MonitoringSystem",
    "InMemoryMetricStore",
]
