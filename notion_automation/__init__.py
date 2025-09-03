"""
[A]iCan Notion Automation System
A comprehensive automation framework for Notion
"""

__version__ = "1.0.0"
__author__ = "[A]iCan Development Team"

from .database_schema import (
    Project,
    Feature,
    Task,
    TeamMember,
    PodcastVideo,
    Transcript,
    AutomationLog,
    ProjectStatus,
    TaskStatus,
    FeaturePhase,
    ContentStatus,
    DatabaseSchemaManager,
)

from .native_automations import (
    NewTaskAssignmentAutomation,
    TaskStatusChangeAutomation,
    DefaultTasksForFeatureAutomation,
    ProjectKickoffAutomation,
    NewMediaProcessingAutomation,
    TranscriptCompletionAutomation,
    AutomationManager,
)

from .formula_automations import (
    ProgressCalculationFormula,
    TimeTrackingFormula,
    DueDateAlertFormula,
    TeamWorkloadFormula,
    VelocityFormula,
    FormulaAutomationManager,
)

from .external_integrations import (
    N8NIntegration,
    ZapierIntegration,
    MakeIntegration,
    GitHubIntegration,
    SpeechToTextIntegration,
    ExternalIntegrationManager,
)

from .monitoring_system import (
    PerformanceMonitor,
    ResourceMonitor,
    AutomationMonitor,
    AlertManager,
    AlertSeverity,
    MonitoringSystem,
    InMemoryMetricStore,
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
