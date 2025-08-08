"""
AiCan 2.0 Orchestrator Module

This module provides the core orchestration capabilities with integrated
error handling, correlation tracking, and production-ready reliability features.

Key Components:
- BaseOrchestrator: Abstract base for all orchestrators
- BaseAgent: Abstract base for all agents with error handling
- AiCanOrchestrator: Main orchestrator with comprehensive error handling
- WorkflowExecutor: Enhanced workflow execution with strategies
- ErrorHandlingSystem: Comprehensive error handling and correlation

Chain of Command: All operations follow Claude Code → Tu Agent → User approval flow.
"""

# Core orchestrator classes
from .core import (
    BaseOrchestrator,
    BaseAgent,
    AiCanOrchestrator,
    WorkflowExecutor,
    TaskManager,
    OrchestrationStrategy,
    create_orchestrator,
    get_orchestrator_health
)

# Error handling system
try:
    from .error_handling import (
        ErrorHandlingSystem,
        AiCanException,
        WorkflowException,
        AgentException,
        ExternalServiceException,
        ResourceException,
        TimeoutException,
        ErrorSeverity,
        ErrorCategory,
        RecoveryStrategy,
        ContextScope,
        ErrorContext,
        StructuredException,
        CorrelationManager,
        ErrorClassifier,
        CircuitBreaker,
        CircuitBreakerConfig,
        GracefulDegradationManager,
        ErrorReporter,
        with_correlation,
        with_error_handling,
        get_error_handler,
        setup_error_handling
    )
    
    ERROR_HANDLING_AVAILABLE = True
    
    __all__ = [
        # Core orchestrator
        'BaseOrchestrator',
        'BaseAgent', 
        'AiCanOrchestrator',
        'WorkflowExecutor',
        'TaskManager',
        'OrchestrationStrategy',
        'create_orchestrator',
        'get_orchestrator_health',
        
        # Error handling
        'ErrorHandlingSystem',
        'AiCanException',
        'WorkflowException', 
        'AgentException',
        'ExternalServiceException',
        'ResourceException',
        'TimeoutException',
        'ErrorSeverity',
        'ErrorCategory',
        'RecoveryStrategy',
        'ContextScope',
        'ErrorContext',
        'StructuredException',
        'CorrelationManager',
        'ErrorClassifier',
        'CircuitBreaker',
        'CircuitBreakerConfig', 
        'GracefulDegradationManager',
        'ErrorReporter',
        'with_correlation',
        'with_error_handling',
        'get_error_handler',
        'setup_error_handling'
    ]
    
except ImportError:
    ERROR_HANDLING_AVAILABLE = False
    
    __all__ = [
        'BaseOrchestrator',
        'BaseAgent',
        'AiCanOrchestrator', 
        'WorkflowExecutor',
        'TaskManager',
        'OrchestrationStrategy',
        'create_orchestrator',
        'get_orchestrator_health'
    ]

# Version information
__version__ = "2.0.0"
__author__ = "AiCan Development Team"
__description__ = "Production-ready orchestrator with comprehensive error handling"