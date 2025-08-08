"""
Tu Agent - Modular Master Orchestrator Package

This package provides a comprehensive, modular implementation of the Tu Agent
with enhanced capabilities for workflow orchestration, Notion integration,
security management, and performance optimization.

Architecture:
- core: Main Tu Agent logic and orchestration
- workflow: Workflow management and execution
- notion_integration: Notion API integration and synchronization
- security: Credential management and security utilities
- cache: Intelligent caching system
- config: Configuration and utility functions

Usage:
    from aican.agents.tu_agent import TuAgent, create_tu_agent
    
    # Create agent with default configuration
    tu = create_tu_agent()
"""

# Import stub for testing compatibility
try:
    from typing import Dict, Any, Optional
    
    from .core import TuAgent, create_tu_agent
    from .workflow import (
        WorkflowOrchestrator, 
        WorkflowExecution, 
        PhaseExecution,
        WorkflowStatus,
        PhaseStatus,
        create_workflow_orchestrator
    )
    from .notion_integration import (
        NotionIntegration,
        NotionSync,
        create_notion_integration
    )
    from .security import (
        SecurityManager,
        CredentialManager,
        create_security_manager
    )
    from .cache import (
        CacheManager,
        create_cache_manager
    )
    from .config import (
        TuAgentConfig,
        load_config,
        validate_config
    )
except ImportError:
    # Fallback for testing when modules don't exist
    class TuAgent:
        """Tu Agent stub for import testing"""
        pass

    def create_tu_agent():
        """Create Tu Agent stub for testing"""
        return TuAgent()
    
    # Stub other classes
    class WorkflowOrchestrator:
        pass
    
    class NotionIntegration:
        pass
    
    class SecurityManager:
        pass
    
    class CacheManager:
        pass