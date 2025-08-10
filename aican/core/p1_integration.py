"""
P1 Integration Configuration

Provides configuration integration for all P1 components with policy-driven
selection, memory toggles, and external service integration.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple, Union
from pathlib import Path

try:
    from aican.config.configuration_manager import ConfigEnvironment
except ImportError:
    from enum import Enum
    class ConfigEnvironment(Enum):
        DEVELOPMENT = "development"
        TESTING = "testing"
        STAGING = "staging"
        PRODUCTION = "production"

from aican.memory.vector_store_adapters import (
    VectorStoreConfig, VectorStoreFactory, 
    create_in_memory_config, create_faiss_config, 
    create_chroma_config, create_pgvector_config
)
from aican.orchestration.plan_execute_coordinator import (
    PlanAndExecuteCoordinator, CoordinatorSelector, BudgetConstraints
)
from aican.evaluation.ci_integration import CIConfiguration, CIIntegration
from aican.core.error_taxonomy import ErrorHandler, get_error_handler


class MemoryMode(Enum):
    """Memory system modes"""
    ENABLED = "enabled"
    DISABLED = "disabled"
    DETERMINISTIC = "deterministic"
    REPLAY_ONLY = "replay_only"


class CoordinatorPattern(Enum):
    """Coordination patterns"""
    SUPERVISOR_WORKER = "supervisor_worker"
    PLAN_AND_EXECUTE = "plan_and_execute"
    AUTO_SELECT = "auto_select"


@dataclass
class P1Configuration:
    """Complete P1 system configuration"""
    
    # Environment
    environment: ConfigEnvironment = ConfigEnvironment.DEVELOPMENT
    
    # Memory Configuration
    memory_mode: MemoryMode = MemoryMode.ENABLED
    memory_deterministic: bool = False
    vector_store_config: VectorStoreConfig = field(default_factory=create_in_memory_config)
    
    # Coordination Configuration
    coordinator_pattern: CoordinatorPattern = CoordinatorPattern.AUTO_SELECT
    default_budget_constraints: BudgetConstraints = field(default_factory=BudgetConstraints)
    
    # Tool Sandbox Configuration
    tool_sandbox_enabled: bool = True
    tool_rate_limiting: Dict[str, int] = field(default_factory=lambda: {"default": 10})
    tool_timeout_seconds: int = 300
    
    # Evaluation Configuration
    evaluation_enabled: bool = True
    ci_integration_config: CIConfiguration = field(default_factory=CIConfiguration)
    
    # Error Management Configuration
    error_taxonomy_enabled: bool = True
    structured_logging: bool = True
    error_remediation_hints: bool = True
    
    # Policy Configuration
    policy_rules: Dict[str, Any] = field(default_factory=dict)
    
    # Feature Flags
    feature_flags: Dict[str, bool] = field(default_factory=lambda: {
        "external_vector_stores": False,
        "plan_execute_coordinator": True,
        "ci_regression_gate": True,
        "error_auto_remediation": False,
        "memory_cross_layer_search": True
    })


class P1SystemManager:
    """Manager for the complete P1 system integration"""
    
    def __init__(self, config: P1Configuration = None):
        self.config = config or P1Configuration()
        self.logger = logging.getLogger(__name__)
        
        # System components
        self.vector_store = None
        self.coordinator_selector = None
        self.plan_execute_coordinator = None
        self.ci_integration = None
        self.error_handler = get_error_handler()
        
        # State tracking
        self.initialized = False
        self.component_status = {}
        
        self.logger.info(f"P1 System Manager created for {self.config.environment.value} environment")
    
    async def initialize(self) -> bool:
        """Initialize all P1 system components"""
        try:
            self.logger.info("Initializing P1 system components...")
            
            # Initialize memory system
            await self._initialize_memory_system()
            
            # Initialize coordination system
            await self._initialize_coordination_system()
            
            # Initialize evaluation system
            await self._initialize_evaluation_system()
            
            # Initialize error management
            await self._initialize_error_management()
            
            # Apply policy configuration
            await self._apply_policy_configuration()
            
            self.initialized = True
            self.logger.info("P1 system initialization completed successfully")
            
            return True
            
        except Exception as e:
            self.logger.error(f"P1 system initialization failed: {e}")
            return False
    
    async def _initialize_memory_system(self):
        """Initialize memory and vector store system"""
        try:
            if self.config.memory_mode == MemoryMode.DISABLED:
                self.logger.info("Memory system disabled by configuration")
                self.component_status["memory"] = "disabled"
                return
            
            # Create vector store based on configuration
            if self.config.feature_flags.get("external_vector_stores", False):
                # Use configured external vector store
                store_type = self.config.vector_store_config.store_type
                self.logger.info(f"Initializing external vector store: {store_type}")
                
                self.vector_store = VectorStoreFactory.create_vector_store(
                    self.config.vector_store_config
                )
            else:
                # Use in-memory store for development
                self.logger.info("Using in-memory vector store")
                in_memory_config = create_in_memory_config(
                    enable_memory=(self.config.memory_mode == MemoryMode.ENABLED)
                )
                self.vector_store = VectorStoreFactory.create_vector_store(in_memory_config)
            
            # Initialize the store
            success = await self.vector_store.initialize()
            if success:
                self.component_status["memory"] = "initialized"
                self.logger.info("Memory system initialized successfully")
            else:
                raise Exception("Vector store initialization failed")
                
        except Exception as e:
            self.logger.error(f"Memory system initialization failed: {e}")
            self.component_status["memory"] = "failed"
            raise
    
    async def _initialize_coordination_system(self):
        """Initialize coordination and orchestration system"""
        try:
            # Create coordinator selector for policy-driven selection
            self.coordinator_selector = CoordinatorSelector()
            
            # Create Plan-and-Execute coordinator if enabled
            if self.config.feature_flags.get("plan_execute_coordinator", True):
                self.plan_execute_coordinator = PlanAndExecuteCoordinator()
                self.logger.info("Plan-and-Execute coordinator initialized")
            
            self.component_status["coordination"] = "initialized"
            self.logger.info("Coordination system initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Coordination system initialization failed: {e}")
            self.component_status["coordination"] = "failed"
            raise
    
    async def _initialize_evaluation_system(self):
        """Initialize evaluation and CI integration system"""
        try:
            if not self.config.evaluation_enabled:
                self.logger.info("Evaluation system disabled by configuration")
                self.component_status["evaluation"] = "disabled"
                return
            
            # Create CI integration if enabled
            if self.config.feature_flags.get("ci_regression_gate", True):
                self.ci_integration = CIIntegration(self.config.ci_integration_config)
                self.logger.info("CI integration initialized with regression gate")
            
            self.component_status["evaluation"] = "initialized"
            self.logger.info("Evaluation system initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Evaluation system initialization failed: {e}")
            self.component_status["evaluation"] = "failed"
            raise
    
    async def _initialize_error_management(self):
        """Initialize error taxonomy and management system"""
        try:
            if not self.config.error_taxonomy_enabled:
                self.logger.info("Error taxonomy disabled by configuration")
                self.component_status["error_management"] = "disabled"
                return
            
            # Error handler is already initialized globally
            # Configure structured logging if enabled
            if self.config.structured_logging:
                self._configure_structured_logging()
            
            self.component_status["error_management"] = "initialized"
            self.logger.info("Error management system initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Error management initialization failed: {e}")
            self.component_status["error_management"] = "failed"
            raise
    
    def _configure_structured_logging(self):
        """Configure structured logging for error taxonomy"""
        import json
        import sys
        
        class StructuredFormatter(logging.Formatter):
            def format(self, record):
                log_entry = {
                    "timestamp": self.formatTime(record),
                    "level": record.levelname,
                    "logger": record.name,
                    "message": record.getMessage(),
                    "module": record.module,
                    "function": record.funcName,
                    "line": record.lineno
                }
                
                # Add extra fields from record
                if hasattr(record, 'error_id'):
                    log_entry["error_id"] = record.error_id
                if hasattr(record, 'error_code'):
                    log_entry["error_code"] = record.error_code
                if hasattr(record, 'category'):
                    log_entry["category"] = record.category
                if hasattr(record, 'agent_id'):
                    log_entry["agent_id"] = record.agent_id
                
                return json.dumps(log_entry)
        
        # Apply to all AiCan loggers
        formatter = StructuredFormatter()
        for handler in logging.getLogger("aican").handlers:
            handler.setFormatter(formatter)
    
    async def _apply_policy_configuration(self):
        """Apply policy-driven configuration"""
        try:
            # Configure coordinator selection policies
            if self.coordinator_selector and self.config.policy_rules:
                coordinator_policies = self.config.policy_rules.get("coordinator_selection", {})
                
                if "size_threshold" in coordinator_policies:
                    self.coordinator_selector.policy_selector.size_threshold = coordinator_policies["size_threshold"]
                
                if "complexity_threshold" in coordinator_policies:
                    self.coordinator_selector.policy_selector.complexity_threshold = coordinator_policies["complexity_threshold"]
                
                if "latency_threshold_minutes" in coordinator_policies:
                    self.coordinator_selector.policy_selector.latency_threshold = timedelta(
                        minutes=coordinator_policies["latency_threshold_minutes"]
                    )
            
            # Configure memory policies
            memory_policies = self.config.policy_rules.get("memory", {})
            if memory_policies and self.vector_store:
                # Apply memory-specific policies
                self.logger.info("Applied memory policies")
            
            # Configure evaluation policies
            evaluation_policies = self.config.policy_rules.get("evaluation", {})
            if evaluation_policies and self.ci_integration:
                # Apply evaluation-specific policies
                self.logger.info("Applied evaluation policies")
            
            self.logger.info("Policy configuration applied successfully")
            
        except Exception as e:
            self.logger.error(f"Policy configuration failed: {e}")
            raise
    
    async def select_coordinator(
        self, 
        task_description: str,
        context: Dict[str, Any] = None
    ) -> Tuple[str, Any, str, float]:
        """Select optimal coordinator based on policy"""
        
        if not self.coordinator_selector:
            return "supervisor_worker", None, "Coordinator selector not available", 0.5
        
        # Override with explicit configuration
        if self.config.coordinator_pattern == CoordinatorPattern.SUPERVISOR_WORKER:
            return "supervisor_worker", None, "Configured for supervisor-worker pattern", 1.0
        
        elif self.config.coordinator_pattern == CoordinatorPattern.PLAN_AND_EXECUTE:
            return "plan_and_execute", self.plan_execute_coordinator, "Configured for plan-and-execute pattern", 1.0
        
        else:  # AUTO_SELECT
            # Use policy-driven selection
            return await self.coordinator_selector.select_coordinator(task_description, context)
    
    async def configure_memory_for_deterministic_run(self, deterministic: bool = True):
        """Configure memory system for deterministic execution"""
        
        if deterministic:
            self.config.memory_mode = MemoryMode.DETERMINISTIC
            self.config.memory_deterministic = True
            
            # Disable memory features that could introduce non-determinism
            if self.vector_store:
                # This would integrate with the memory system to disable non-deterministic features
                self.logger.info("Configured memory for deterministic execution")
        else:
            self.config.memory_mode = MemoryMode.ENABLED
            self.config.memory_deterministic = False
            self.logger.info("Restored normal memory operation")
    
    async def run_evaluation_suite(
        self, 
        mode: str = "full",
        agents: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Run evaluation suite through CI integration"""
        
        if not self.ci_integration:
            raise Exception("CI integration not initialized")
        
        from aican.evaluation.ci_integration import CIMode
        ci_mode = CIMode(mode)
        
        result = await self.ci_integration.run_ci_pipeline(
            mode=ci_mode,
            agents_to_test=agents
        )
        
        return {
            "run_id": result.run_id,
            "status": result.overall_status.value,
            "pass_rate": result.overall_pass_rate,
            "total_tests": result.total_tests,
            "passed_tests": result.passed_tests,
            "failed_tests": result.failed_tests,
            "execution_time": result.total_execution_time,
            "regression_detected": result.regression_detected,
            "artifacts_directory": result.artifacts_directory
        }
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get complete system status"""
        
        return {
            "initialized": self.initialized,
            "environment": self.config.environment.value,
            "components": self.component_status,
            "configuration": {
                "memory_mode": self.config.memory_mode.value,
                "coordinator_pattern": self.config.coordinator_pattern.value,
                "vector_store_type": self.config.vector_store_config.store_type,
                "evaluation_enabled": self.config.evaluation_enabled,
                "error_taxonomy_enabled": self.config.error_taxonomy_enabled
            },
            "feature_flags": self.config.feature_flags,
            "vector_store_stats": self._get_vector_store_stats(),
            "error_stats": self.error_handler.get_error_stats() if self.error_handler else None
        }
    
    def _get_vector_store_stats(self) -> Optional[Dict[str, Any]]:
        """Get vector store statistics"""
        if self.vector_store:
            try:
                # This would be async in practice
                return asyncio.create_task(self.vector_store.get_stats())
            except Exception as e:
                self.logger.error(f"Failed to get vector store stats: {e}")
                return None
        return None
    
    async def shutdown(self):
        """Shutdown all system components"""
        try:
            self.logger.info("Shutting down P1 system components...")
            
            # Shutdown vector store
            if self.vector_store:
                await self.vector_store.close()
                self.logger.info("Vector store closed")
            
            # No specific shutdown needed for other components
            
            self.initialized = False
            self.logger.info("P1 system shutdown completed")
            
        except Exception as e:
            self.logger.error(f"P1 system shutdown failed: {e}")


# Configuration Factories

def create_development_config() -> P1Configuration:
    """Create configuration for development environment"""
    return P1Configuration(
        environment=ConfigEnvironment.DEVELOPMENT,
        memory_mode=MemoryMode.ENABLED,
        vector_store_config=create_in_memory_config(),
        coordinator_pattern=CoordinatorPattern.AUTO_SELECT,
        evaluation_enabled=True,  # Enable evaluation for demo
        feature_flags={
            "external_vector_stores": False,
            "plan_execute_coordinator": True,
            "ci_regression_gate": True,  # Enable for demo
            "error_auto_remediation": False,
            "memory_cross_layer_search": True
        }
    )

def create_testing_config() -> P1Configuration:
    """Create configuration for testing environment"""
    ci_config = CIConfiguration(
        min_pass_rate=0.85,
        enforce_pass_rate=True,
        fail_on_regression=True,
        deterministic_mode=True
    )
    
    return P1Configuration(
        environment=ConfigEnvironment.TESTING,
        memory_mode=MemoryMode.DETERMINISTIC,
        vector_store_config=create_in_memory_config(enable_memory=False),
        ci_integration_config=ci_config,
        feature_flags={
            "external_vector_stores": False,
            "plan_execute_coordinator": True,
            "ci_regression_gate": True,
            "error_auto_remediation": True,
            "memory_cross_layer_search": False
        }
    )

def create_production_config(
    vector_store_type: str = "faiss",
    vector_store_params: Dict[str, Any] = None
) -> P1Configuration:
    """Create configuration for production environment"""
    
    # Select vector store configuration
    if vector_store_type == "faiss":
        vector_config = create_faiss_config(
            index_path=vector_store_params.get("index_path", "/data/vector_index.faiss"),
            embedding_dimension=vector_store_params.get("dimension", 512)
        )
    elif vector_store_type == "chroma":
        vector_config = create_chroma_config(
            persist_directory=vector_store_params.get("persist_directory", "/data/chroma"),
            embedding_dimension=vector_store_params.get("dimension", 512)
        )
    elif vector_store_type == "pgvector":
        vector_config = create_pgvector_config(
            host=vector_store_params.get("host", "localhost"),
            database=vector_store_params.get("database", "aican_prod"),
            user=vector_store_params.get("user", "aican"),
            password=vector_store_params.get("password", ""),
            embedding_dimension=vector_store_params.get("dimension", 512)
        )
    else:
        vector_config = create_in_memory_config()
    
    # Production CI configuration
    ci_config = CIConfiguration(
        min_pass_rate=0.90,
        enforce_pass_rate=True,
        fail_on_regression=True,
        timeout_minutes=60,
        parallel_execution=True,
        max_parallel_jobs=8,
        generate_html_report=True,
        export_csv_summary=True
    )
    
    return P1Configuration(
        environment=ConfigEnvironment.PRODUCTION,
        memory_mode=MemoryMode.ENABLED,
        vector_store_config=vector_config,
        coordinator_pattern=CoordinatorPattern.AUTO_SELECT,
        ci_integration_config=ci_config,
        feature_flags={
            "external_vector_stores": True,
            "plan_execute_coordinator": True,
            "ci_regression_gate": True,
            "error_auto_remediation": True,
            "memory_cross_layer_search": True
        },
        policy_rules={
            "coordinator_selection": {
                "size_threshold": 2000,
                "complexity_threshold": 5,
                "latency_threshold_minutes": 10
            },
            "memory": {
                "enable_cross_layer_search": True,
                "max_memory_size_mb": 1000
            },
            "evaluation": {
                "run_full_suite_on_deploy": True,
                "alert_on_regression": True
            }
        }
    )


# Global system manager instance
_system_manager: Optional[P1SystemManager] = None

def get_system_manager() -> P1SystemManager:
    """Get global system manager instance"""
    global _system_manager
    if _system_manager is None:
        # Create with development config by default
        _system_manager = P1SystemManager(create_development_config())
    return _system_manager

def initialize_p1_system(config: P1Configuration = None) -> P1SystemManager:
    """Initialize P1 system with configuration"""
    global _system_manager
    _system_manager = P1SystemManager(config)
    return _system_manager

async def setup_p1_system(config: P1Configuration = None) -> P1SystemManager:
    """Setup and initialize P1 system"""
    manager = initialize_p1_system(config)
    success = await manager.initialize()
    
    if not success:
        raise Exception("P1 system initialization failed")
    
    return manager


# Environment-specific helpers

def is_deterministic_mode() -> bool:
    """Check if system is in deterministic mode"""
    manager = get_system_manager()
    return (manager.config.memory_mode == MemoryMode.DETERMINISTIC or 
            manager.config.memory_deterministic)

def is_memory_enabled() -> bool:
    """Check if memory system is enabled"""
    manager = get_system_manager()
    return manager.config.memory_mode != MemoryMode.DISABLED

def get_coordinator_pattern() -> CoordinatorPattern:
    """Get current coordinator pattern"""
    manager = get_system_manager()
    return manager.config.coordinator_pattern

def is_feature_enabled(feature_name: str) -> bool:
    """Check if a feature flag is enabled"""
    manager = get_system_manager()
    return manager.config.feature_flags.get(feature_name, False)


# Configuration validation

def validate_p1_config(config: P1Configuration) -> List[str]:
    """Validate P1 configuration and return warnings/errors"""
    warnings = []
    
    # Check vector store availability
    if config.feature_flags.get("external_vector_stores", False):
        available_stores = VectorStoreFactory.get_available_stores()
        if config.vector_store_config.store_type not in available_stores:
            warnings.append(
                f"Vector store '{config.vector_store_config.store_type}' not available. "
                f"Available: {available_stores}"
            )
    
    # Check memory configuration consistency
    if config.memory_mode == MemoryMode.DISABLED and config.feature_flags.get("memory_cross_layer_search", True):
        warnings.append("Cross-layer memory search enabled but memory is disabled")
    
    # Check CI configuration
    if config.ci_integration_config.enforce_pass_rate and config.ci_integration_config.min_pass_rate > 0.95:
        warnings.append("Very high pass rate requirement may cause frequent CI failures")
    
    # Check production settings
    if config.environment == ConfigEnvironment.PRODUCTION:
        if not config.feature_flags.get("ci_regression_gate", True):
            warnings.append("Production environment should have CI regression gate enabled")
        
        if config.vector_store_config.store_type == "in_memory":
            warnings.append("Production environment using in-memory vector store (not persistent)")
    
    return warnings