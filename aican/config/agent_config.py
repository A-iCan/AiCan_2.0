"""
Agent Configuration System

This module provides centralized configuration management for all agents in the AiCan 2.0 system,
supporting environment-specific settings, dynamic updates, and validation.
"""

import json
import yaml
import os
from datetime import datetime
from typing import Dict, List, Any, Optional, Union
from pathlib import Path
from enum import Enum
import jsonschema
from dataclasses import dataclass, asdict

from aican.utils.logger import get_logger


class ConfigFormat(Enum):
    """Configuration file formats"""
    JSON = "json"
    YAML = "yaml"
    ENV = "env"


class ConfigScope(Enum):
    """Configuration scope levels"""
    GLOBAL = "global"
    AGENT_TYPE = "agent_type"
    AGENT_INSTANCE = "agent_instance"
    ENVIRONMENT = "environment"


@dataclass
class ConfigSchema:
    """Configuration schema definition"""
    name: str
    version: str
    description: str
    properties: Dict[str, Any]
    required: List[str]
    additional_properties: bool = True


class ConfigValidator:
    """Configuration validator using JSON Schema"""
    
    def __init__(self):
        self.logger = get_logger("ConfigValidator")
        self.schemas: Dict[str, Dict[str, Any]] = {}
    
    def register_schema(self, name: str, schema: Union[Dict[str, Any], ConfigSchema]) -> None:
        """Register a configuration schema"""
        if isinstance(schema, ConfigSchema):
            schema_dict = {
                "type": "object",
                "properties": schema.properties,
                "required": schema.required,
                "additionalProperties": schema.additional_properties
            }
        else:
            schema_dict = schema
        
        self.schemas[name] = schema_dict
        self.logger.debug(f"Registered schema: {name}")
    
    def validate(self, config: Dict[str, Any], schema_name: str) -> bool:
        """Validate configuration against schema"""
        try:
            if schema_name not in self.schemas:
                self.logger.warning(f"Schema not found: {schema_name}")
                return True  # Allow validation to pass if schema not found
            
            jsonschema.validate(config, self.schemas[schema_name])
            return True
            
        except jsonschema.ValidationError as e:
            self.logger.error(f"Configuration validation failed for {schema_name}: {e.message}")
            return False
        except Exception as e:
            self.logger.error(f"Validation error: {e}")
            return False


class ConfigurationManager:
    """Central configuration management system"""
    
    def __init__(self, config_dir: str = "configs", environment: str = "development"):
        """Initialize configuration manager"""
        self.config_dir = Path(config_dir)
        self.environment = environment
        self.logger = get_logger("ConfigManager")
        
        # Configuration storage
        self.configurations: Dict[str, Dict[str, Any]] = {}
        self.schema_validator = ConfigValidator()
        
        # Configuration metadata
        self.config_metadata: Dict[str, Dict[str, Any]] = {}
        
        # Environment variables prefix
        self.env_prefix = "AICAN_"
        
        # Initialize default schemas
        self._initialize_default_schemas()
        
        # Ensure config directory exists
        self.config_dir.mkdir(parents=True, exist_ok=True)
        
        self.logger.info(f"Configuration manager initialized for environment: {environment}")
    
    def _initialize_default_schemas(self) -> None:
        """Initialize default configuration schemas"""
        # Base agent schema
        base_agent_schema = ConfigSchema(
            name="base_agent",
            version="1.0.0",
            description="Base agent configuration schema",
            properties={
                "agent_id": {"type": "string", "minLength": 1},
                "agent_type": {"type": "string", "minLength": 1},
                "log_level": {"type": "string", "enum": ["DEBUG", "INFO", "WARNING", "ERROR"]},
                "health_check_interval": {"type": "integer", "minimum": 1},
                "max_retries": {"type": "integer", "minimum": 0},
                "timeout": {"type": "integer", "minimum": 1},
                "state_dir": {"type": "string"},
                "capabilities": {"type": "array", "items": {"type": "string"}},
                "tags": {"type": "array", "items": {"type": "string"}}
            },
            required=["agent_id", "agent_type"]
        )
        
        # Orchestrator schema
        orchestrator_schema = ConfigSchema(
            name="orchestrator",
            version="1.0.0",
            description="Orchestrator agent configuration schema",
            properties={
                "max_concurrent_workflows": {"type": "integer", "minimum": 1},
                "workflow_timeout": {"type": "integer", "minimum": 1},
                "retry_delay": {"type": "integer", "minimum": 1},
                "circuit_breaker_threshold": {"type": "integer", "minimum": 1},
                "agent_health_timeout": {"type": "integer", "minimum": 1}
            },
            required=[]
        )
        
        # Communication schema
        communication_schema = ConfigSchema(
            name="communication",
            version="1.0.0",
            description="Communication system configuration schema",
            properties={
                "redis": {
                    "type": "object",
                    "properties": {
                        "host": {"type": "string"},
                        "port": {"type": "integer", "minimum": 1, "maximum": 65535},
                        "db": {"type": "integer", "minimum": 0},
                        "password": {"type": "string"}
                    },
                    "required": ["host", "port"]
                },
                "message_ttl": {"type": "integer", "minimum": 1},
                "max_retry_count": {"type": "integer", "minimum": 0},
                "max_history_size": {"type": "integer", "minimum": 1}
            },
            required=["redis"]
        )
        
        # Registry schema
        registry_schema = ConfigSchema(
            name="registry",
            version="1.0.0",
            description="Agent registry configuration schema",
            properties={
                "discovery_mode": {"type": "string", "enum": ["static", "dynamic", "hybrid"]},
                "heartbeat_timeout": {"type": "integer", "minimum": 1},
                "cleanup_interval": {"type": "integer", "minimum": 1}
            },
            required=[]
        )
        
        # Monitoring schema
        monitoring_schema = ConfigSchema(
            name="monitoring",
            version="1.0.0",
            description="Monitoring system configuration schema",
            properties={
                "check_interval": {"type": "integer", "minimum": 1},
                "alert_thresholds": {
                    "type": "object",
                    "additionalProperties": {
                        "type": "object",
                        "properties": {
                            "warning": {"type": "number"},
                            "critical": {"type": "number"}
                        }
                    }
                },
                "history_retention": {"type": "integer", "minimum": 1}
            },
            required=[]
        )
        
        # Register schemas
        for schema in [base_agent_schema, orchestrator_schema, communication_schema, 
                      registry_schema, monitoring_schema]:
            self.schema_validator.register_schema(schema.name, schema)
    
    def load_configuration(
        self,
        config_name: str,
        scope: ConfigScope = ConfigScope.GLOBAL,
        agent_type: str = None,
        agent_id: str = None,
        validate: bool = True
    ) -> Dict[str, Any]:
        """Load configuration from file"""
        try:
            # Build configuration file path
            config_path = self._build_config_path(config_name, scope, agent_type, agent_id)
            
            if not config_path.exists():
                self.logger.warning(f"Configuration file not found: {config_path}")
                return {}
            
            # Load configuration based on file extension
            config_data = self._load_config_file(config_path)
            
            # Apply environment variable overrides
            config_data = self._apply_env_overrides(config_data, config_name)
            
            # Apply environment-specific overrides
            config_data = self._apply_environment_overrides(config_data, config_name)
            
            # Validate configuration
            if validate:
                schema_name = self._get_schema_name(config_name, scope)
                if not self.schema_validator.validate(config_data, schema_name):
                    self.logger.error(f"Configuration validation failed: {config_name}")
                    return {}
            
            # Cache configuration
            cache_key = self._build_cache_key(config_name, scope, agent_type, agent_id)
            self.configurations[cache_key] = config_data
            
            # Store metadata
            self.config_metadata[cache_key] = {
                "loaded_at": datetime.utcnow().isoformat(),
                "file_path": str(config_path),
                "scope": scope.value,
                "validated": validate
            }
            
            self.logger.info(f"Loaded configuration: {config_name} ({scope.value})")
            return config_data
            
        except Exception as e:
            self.logger.error(f"Failed to load configuration {config_name}: {e}")
            return {}
    
    def save_configuration(
        self,
        config_name: str,
        config_data: Dict[str, Any],
        scope: ConfigScope = ConfigScope.GLOBAL,
        agent_type: str = None,
        agent_id: str = None,
        validate: bool = True,
        format: ConfigFormat = ConfigFormat.YAML
    ) -> bool:
        """Save configuration to file"""
        try:
            # Validate configuration
            if validate:
                schema_name = self._get_schema_name(config_name, scope)
                if not self.schema_validator.validate(config_data, schema_name):
                    self.logger.error(f"Configuration validation failed: {config_name}")
                    return False
            
            # Build configuration file path
            config_path = self._build_config_path(config_name, scope, agent_type, agent_id, format)
            
            # Ensure directory exists
            config_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Save configuration based on format
            self._save_config_file(config_path, config_data, format)
            
            # Update cache
            cache_key = self._build_cache_key(config_name, scope, agent_type, agent_id)
            self.configurations[cache_key] = config_data
            
            # Update metadata
            self.config_metadata[cache_key] = {
                "saved_at": datetime.utcnow().isoformat(),
                "file_path": str(config_path),
                "scope": scope.value,
                "validated": validate
            }
            
            self.logger.info(f"Saved configuration: {config_name} ({scope.value})")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to save configuration {config_name}: {e}")
            return False
    
    def get_configuration(
        self,
        config_name: str,
        scope: ConfigScope = ConfigScope.GLOBAL,
        agent_type: str = None,
        agent_id: str = None,
        default: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Get configuration from cache or load from file"""
        cache_key = self._build_cache_key(config_name, scope, agent_type, agent_id)
        
        if cache_key in self.configurations:
            return self.configurations[cache_key]
        
        # Try to load from file
        config = self.load_configuration(config_name, scope, agent_type, agent_id)
        
        if not config and default:
            return default
        
        return config
    
    def update_configuration(
        self,
        config_name: str,
        updates: Dict[str, Any],
        scope: ConfigScope = ConfigScope.GLOBAL,
        agent_type: str = None,
        agent_id: str = None,
        persist: bool = True
    ) -> bool:
        """Update configuration with new values"""
        try:
            # Get current configuration
            current_config = self.get_configuration(config_name, scope, agent_type, agent_id)
            
            # Merge updates
            updated_config = self._deep_merge(current_config, updates)
            
            # Persist if requested
            if persist:
                return self.save_configuration(config_name, updated_config, scope, agent_type, agent_id)
            else:
                # Update cache only
                cache_key = self._build_cache_key(config_name, scope, agent_type, agent_id)
                self.configurations[cache_key] = updated_config
                return True
                
        except Exception as e:
            self.logger.error(f"Failed to update configuration {config_name}: {e}")
            return False
    
    def _build_config_path(
        self,
        config_name: str,
        scope: ConfigScope,
        agent_type: str = None,
        agent_id: str = None,
        format: ConfigFormat = None
    ) -> Path:
        """Build configuration file path"""
        # Determine file extension
        if format:
            ext = format.value
        else:
            # Try different formats
            for fmt in [ConfigFormat.YAML, ConfigFormat.JSON]:
                test_path = self._build_config_path(config_name, scope, agent_type, agent_id, fmt)
                if test_path.exists():
                    return test_path
            ext = ConfigFormat.YAML.value  # Default to YAML
        
        # Build path based on scope
        if scope == ConfigScope.GLOBAL:
            return self.config_dir / f"{config_name}.{ext}"
        elif scope == ConfigScope.ENVIRONMENT:
            return self.config_dir / self.environment / f"{config_name}.{ext}"
        elif scope == ConfigScope.AGENT_TYPE:
            return self.config_dir / "agents" / agent_type / f"{config_name}.{ext}"
        elif scope == ConfigScope.AGENT_INSTANCE:
            return self.config_dir / "agents" / agent_type / agent_id / f"{config_name}.{ext}"
        else:
            return self.config_dir / f"{config_name}.{ext}"
    
    def _build_cache_key(
        self,
        config_name: str,
        scope: ConfigScope,
        agent_type: str = None,
        agent_id: str = None
    ) -> str:
        """Build cache key for configuration"""
        parts = [config_name, scope.value, self.environment]
        if agent_type:
            parts.append(agent_type)
        if agent_id:
            parts.append(agent_id)
        return ":".join(parts)
    
    def _get_schema_name(self, config_name: str, scope: ConfigScope) -> str:
        """Get schema name for configuration"""
        # Map configuration names to schema names
        schema_mapping = {
            "agent": "base_agent",
            "orchestrator": "orchestrator",
            "communication": "communication",
            "registry": "registry",
            "monitoring": "monitoring"
        }
        
        return schema_mapping.get(config_name, config_name)
    
    def _load_config_file(self, config_path: Path) -> Dict[str, Any]:
        """Load configuration file based on extension"""
        extension = config_path.suffix.lower()
        
        with open(config_path, 'r') as f:
            if extension == '.json':
                return json.load(f)
            elif extension in ['.yaml', '.yml']:
                return yaml.safe_load(f) or {}
            else:
                raise ValueError(f"Unsupported configuration format: {extension}")
    
    def _save_config_file(
        self,
        config_path: Path,
        config_data: Dict[str, Any],
        format: ConfigFormat
    ) -> None:
        """Save configuration file in specified format"""
        with open(config_path, 'w') as f:
            if format == ConfigFormat.JSON:
                json.dump(config_data, f, indent=2, default=str)
            elif format == ConfigFormat.YAML:
                yaml.dump(config_data, f, default_flow_style=False, indent=2)
            else:
                raise ValueError(f"Unsupported save format: {format}")
    
    def _apply_env_overrides(self, config: Dict[str, Any], config_name: str) -> Dict[str, Any]:
        """Apply environment variable overrides"""
        env_prefix = f"{self.env_prefix}{config_name.upper()}_"
        
        for key, value in os.environ.items():
            if key.startswith(env_prefix):
                config_key = key[len(env_prefix):].lower()
                # Convert nested keys (e.g., DB_HOST -> db.host)
                nested_keys = config_key.split('_')
                
                # Set nested value
                current = config
                for nested_key in nested_keys[:-1]:
                    if nested_key not in current:
                        current[nested_key] = {}
                    current = current[nested_key]
                
                # Convert value type
                current[nested_keys[-1]] = self._convert_env_value(value)
        
        return config
    
    def _apply_environment_overrides(self, config: Dict[str, Any], config_name: str) -> Dict[str, Any]:
        """Apply environment-specific configuration overrides"""
        env_config_path = self.config_dir / self.environment / f"{config_name}_override"
        
        # Try different formats
        for fmt in [ConfigFormat.YAML, ConfigFormat.JSON]:
            override_path = env_config_path.with_suffix(f".{fmt.value}")
            if override_path.exists():
                try:
                    override_config = self._load_config_file(override_path)
                    config = self._deep_merge(config, override_config)
                    self.logger.debug(f"Applied environment override: {override_path}")
                    break
                except Exception as e:
                    self.logger.warning(f"Failed to load environment override {override_path}: {e}")
        
        return config
    
    def _convert_env_value(self, value: str) -> Union[str, int, float, bool]:
        """Convert environment variable string to appropriate type"""
        # Boolean conversion
        if value.lower() in ['true', 'yes', '1']:
            return True
        elif value.lower() in ['false', 'no', '0']:
            return False
        
        # Numeric conversion
        try:
            if '.' in value:
                return float(value)
            else:
                return int(value)
        except ValueError:
            pass
        
        # Return as string
        return value
    
    def _deep_merge(self, base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
        """Deep merge two dictionaries"""
        result = base.copy()
        
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value
        
        return result
    
    def list_configurations(self, scope: ConfigScope = None) -> List[Dict[str, Any]]:
        """List all available configurations"""
        configurations = []
        
        for cache_key, metadata in self.config_metadata.items():
            if scope is None or metadata.get("scope") == scope.value:
                config_info = {
                    "cache_key": cache_key,
                    "name": cache_key.split(":")[0],
                    "scope": metadata.get("scope"),
                    "loaded_at": metadata.get("loaded_at"),
                    "file_path": metadata.get("file_path")
                }
                configurations.append(config_info)
        
        return configurations
    
    def clear_cache(self, config_name: str = None) -> None:
        """Clear configuration cache"""
        if config_name:
            # Clear specific configuration
            keys_to_remove = [key for key in self.configurations.keys() if key.startswith(f"{config_name}:")]
            for key in keys_to_remove:
                del self.configurations[key]
                if key in self.config_metadata:
                    del self.config_metadata[key]
        else:
            # Clear all cache
            self.configurations.clear()
            self.config_metadata.clear()
        
        self.logger.info(f"Cleared configuration cache: {config_name or 'all'}")
    
    def get_merged_config(
        self,
        config_name: str,
        agent_type: str = None,
        agent_id: str = None
    ) -> Dict[str, Any]:
        """Get merged configuration from all applicable scopes"""
        merged_config = {}
        
        # Start with global configuration
        global_config = self.get_configuration(config_name, ConfigScope.GLOBAL)
        merged_config = self._deep_merge(merged_config, global_config)
        
        # Apply environment configuration
        env_config = self.get_configuration(config_name, ConfigScope.ENVIRONMENT)
        merged_config = self._deep_merge(merged_config, env_config)
        
        # Apply agent type configuration
        if agent_type:
            type_config = self.get_configuration(config_name, ConfigScope.AGENT_TYPE, agent_type=agent_type)
            merged_config = self._deep_merge(merged_config, type_config)
        
        # Apply agent instance configuration
        if agent_id and agent_type:
            instance_config = self.get_configuration(
                config_name, ConfigScope.AGENT_INSTANCE, agent_type=agent_type, agent_id=agent_id
            )
            merged_config = self._deep_merge(merged_config, instance_config)
        
        return merged_config