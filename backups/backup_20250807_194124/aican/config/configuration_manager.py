"""
Configuration Management System for AiCan 2.0
Provides centralized, secure, and environment-aware configuration management
"""

import os
import json
import yaml
import logging
import secrets
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum, auto
from pathlib import Path
from typing import Dict, List, Any, Optional, Union, Type, Generic, TypeVar
import threading
from cryptography.fernet import Fernet
import base64

T = TypeVar('T')

class ConfigEnvironment(Enum):
    """Configuration environments"""
    DEVELOPMENT = "development"
    TESTING = "testing"
    STAGING = "staging"
    PRODUCTION = "production"

class ConfigSource(Enum):
    """Configuration sources"""
    FILE = "file"
    ENVIRONMENT = "environment"
    DATABASE = "database"
    REMOTE = "remote"
    DEFAULTS = "defaults"

@dataclass
class ConfigMetadata:
    """Metadata for configuration values"""
    source: ConfigSource
    last_updated: datetime = field(default_factory=datetime.now)
    is_encrypted: bool = False
    is_sensitive: bool = False
    environment: Optional[ConfigEnvironment] = None
    validation_schema: Optional[str] = None

@dataclass
class ConfigValue:
    """Configuration value with metadata"""
    value: Any
    metadata: ConfigMetadata
    
    def __post_init__(self):
        """Post-init processing"""
        if self.metadata.is_sensitive and not self.metadata.is_encrypted:
            # Auto-encrypt sensitive values
            self.metadata.is_encrypted = True

class BaseConfigProvider(ABC):
    """Base configuration provider interface"""
    
    @abstractmethod
    def load_config(self, key: str) -> Optional[ConfigValue]:
        """Load configuration value"""
        pass
    
    @abstractmethod
    def save_config(self, key: str, value: ConfigValue) -> bool:
        """Save configuration value"""
        pass
    
    @abstractmethod
    def list_keys(self) -> List[str]:
        """List all configuration keys"""
        pass
    
    @abstractmethod
    def delete_config(self, key: str) -> bool:
        """Delete configuration value"""
        pass

class FileConfigProvider(BaseConfigProvider):
    """File-based configuration provider"""
    
    def __init__(self, config_dir: Path, file_format: str = "yaml"):
        self.config_dir = Path(config_dir)
        self.file_format = file_format.lower()
        self.configs: Dict[str, ConfigValue] = {}
        self.lock = threading.RLock()
        
        # Ensure directory exists
        self.config_dir.mkdir(parents=True, exist_ok=True)
        
        # Load existing configs
        self._load_all_configs()
    
    def load_config(self, key: str) -> Optional[ConfigValue]:
        """Load config from file"""
        with self.lock:
            if key in self.configs:
                return self.configs[key]
            
            # Try to load from file
            config_file = self.config_dir / f"{key}.{self.file_format}"
            if config_file.exists():
                try:
                    with open(config_file, 'r') as f:
                        if self.file_format == 'yaml':
                            data = yaml.safe_load(f)
                        else:
                            data = json.load(f)
                    
                    config_value = ConfigValue(
                        value=data.get('value'),
                        metadata=ConfigMetadata(
                            source=ConfigSource.FILE,
                            last_updated=datetime.fromisoformat(data.get('last_updated', datetime.now().isoformat())),
                            is_encrypted=data.get('is_encrypted', False),
                            is_sensitive=data.get('is_sensitive', False)
                        )
                    )
                    
                    self.configs[key] = config_value
                    return config_value
                
                except Exception as e:
                    logging.error(f"Failed to load config {key}: {e}")
            
            return None
    
    def save_config(self, key: str, value: ConfigValue) -> bool:
        """Save config to file"""
        with self.lock:
            try:
                config_file = self.config_dir / f"{key}.{self.file_format}"
                
                data = {
                    'value': value.value,
                    'last_updated': value.metadata.last_updated.isoformat(),
                    'is_encrypted': value.metadata.is_encrypted,
                    'is_sensitive': value.metadata.is_sensitive,
                    'source': value.metadata.source.value
                }
                
                with open(config_file, 'w') as f:
                    if self.file_format == 'yaml':
                        yaml.dump(data, f)
                    else:
                        json.dump(data, f, indent=2)
                
                self.configs[key] = value
                return True
                
            except Exception as e:
                logging.error(f"Failed to save config {key}: {e}")
                return False
    
    def list_keys(self) -> List[str]:
        """List all config keys"""
        with self.lock:
            # Combine loaded configs and files
            file_keys = [
                f.stem for f in self.config_dir.glob(f"*.{self.file_format}")
            ]
            return list(set(list(self.configs.keys()) + file_keys))
    
    def delete_config(self, key: str) -> bool:
        """Delete config"""
        with self.lock:
            try:
                # Remove from memory
                if key in self.configs:
                    del self.configs[key]
                
                # Remove file
                config_file = self.config_dir / f"{key}.{self.file_format}"
                if config_file.exists():
                    config_file.unlink()
                
                return True
                
            except Exception as e:
                logging.error(f"Failed to delete config {key}: {e}")
                return False
    
    def _load_all_configs(self):
        """Load all configs from directory"""
        for config_file in self.config_dir.glob(f"*.{self.file_format}"):
            key = config_file.stem
            self.load_config(key)

class EnvironmentConfigProvider(BaseConfigProvider):
    """Environment variable configuration provider"""
    
    def __init__(self, prefix: str = "AICAN_"):
        self.prefix = prefix
        self.logger = logging.getLogger(__name__)
    
    def load_config(self, key: str) -> Optional[ConfigValue]:
        """Load config from environment variable"""
        env_key = f"{self.prefix}{key.upper()}"
        value = os.getenv(env_key)
        
        if value is not None:
            # Try to parse as JSON, fallback to string
            try:
                parsed_value = json.loads(value)
            except json.JSONDecodeError:
                parsed_value = value
            
            return ConfigValue(
                value=parsed_value,
                metadata=ConfigMetadata(
                    source=ConfigSource.ENVIRONMENT,
                    is_sensitive=key.lower() in ['password', 'secret', 'key', 'token']
                )
            )
        
        return None
    
    def save_config(self, key: str, value: ConfigValue) -> bool:
        """Save config to environment (session only)"""
        env_key = f"{self.prefix}{key.upper()}"
        try:
            if isinstance(value.value, (dict, list)):
                os.environ[env_key] = json.dumps(value.value)
            else:
                os.environ[env_key] = str(value.value)
            return True
        except Exception as e:
            self.logger.error(f"Failed to set environment variable {env_key}: {e}")
            return False
    
    def list_keys(self) -> List[str]:
        """List all environment config keys"""
        return [
            key[len(self.prefix):].lower()
            for key in os.environ.keys()
            if key.startswith(self.prefix)
        ]
    
    def delete_config(self, key: str) -> bool:
        """Delete environment variable"""
        env_key = f"{self.prefix}{key.upper()}"
        if env_key in os.environ:
            del os.environ[env_key]
            return True
        return False

class EncryptionManager:
    """Handles encryption/decryption of sensitive configuration values"""
    
    def __init__(self, key: Optional[bytes] = None):
        if key:
            self.fernet = Fernet(key)
        else:
            # Generate key from environment or create new
            key_env = os.getenv('AICAN_ENCRYPTION_KEY')
            if key_env:
                self.fernet = Fernet(key_env.encode())
            else:
                # Generate new key (should be persisted in production)
                self.fernet = Fernet(Fernet.generate_key())
                logging.warning("Generated new encryption key - should be persisted for production")
    
    def encrypt(self, value: str) -> str:
        """Encrypt sensitive value"""
        return self.fernet.encrypt(value.encode()).decode()
    
    def decrypt(self, encrypted_value: str) -> str:
        """Decrypt sensitive value"""
        return self.fernet.decrypt(encrypted_value.encode()).decode()
    
    def get_key(self) -> bytes:
        """Get encryption key (for persistence)"""
        return base64.urlsafe_b64decode(self.fernet._signing_key + self.fernet._encryption_key)

@dataclass
class DatabaseConfig:
    """Database configuration"""
    host: str
    port: int
    database: str
    username: str
    password: str = field(repr=False)  # Hide in repr
    ssl_enabled: bool = True
    connection_pool_size: int = 5

@dataclass
class SecurityConfig:
    """Security configuration"""
    jwt_secret: str = field(repr=False)
    encryption_key: str = field(repr=False)
    session_timeout: int = 3600
    rate_limit_requests: int = 100
    rate_limit_window: int = 3600
    enable_audit_logging: bool = True

@dataclass
class AgentConfig:
    """Agent configuration"""
    max_concurrent_tasks: int = 10
    task_timeout: int = 300
    memory_limit_mb: int = 512
    enable_metrics: bool = True
    log_level: str = "INFO"

@dataclass
class WorkflowConfig:
    """Workflow configuration"""
    max_execution_time: int = 1800
    default_strategy: str = "adaptive"
    enable_rollback: bool = True
    snapshot_interval: int = 60

@dataclass
class AiCanConfig:
    """Main AiCan configuration"""
    environment: ConfigEnvironment = ConfigEnvironment.DEVELOPMENT
    database: Optional[DatabaseConfig] = None
    security: Optional[SecurityConfig] = None
    agents: AgentConfig = field(default_factory=AgentConfig)
    workflows: WorkflowConfig = field(default_factory=WorkflowConfig)
    custom: Dict[str, Any] = field(default_factory=dict)

class ConfigurationManager:
    """Main configuration management system"""
    
    def __init__(self, 
                 environment: ConfigEnvironment = ConfigEnvironment.DEVELOPMENT,
                 config_dir: Optional[Path] = None):
        self.environment = environment
        self.config_dir = config_dir or Path.home() / ".aican" / "config"
        
        # Initialize providers
        self.providers: Dict[ConfigSource, BaseConfigProvider] = {
            ConfigSource.FILE: FileConfigProvider(self.config_dir),
            ConfigSource.ENVIRONMENT: EnvironmentConfigProvider()
        }
        
        # Provider priority (higher index = higher priority)
        self.provider_priority = [
            ConfigSource.DEFAULTS,
            ConfigSource.FILE,
            ConfigSource.ENVIRONMENT
        ]
        
        # Encryption manager for sensitive values
        self.encryption_manager = EncryptionManager()
        
        # Cache for resolved configurations
        self.config_cache: Dict[str, ConfigValue] = {}
        self.cache_lock = threading.RLock()
        
        # Configuration schemas
        self.config_schemas: Dict[str, Type] = {
            'database': DatabaseConfig,
            'security': SecurityConfig,
            'agents': AgentConfig,
            'workflows': WorkflowConfig,
            'main': AiCanConfig
        }
        
        self.logger = logging.getLogger(__name__)
        
        # Load default configuration
        self._initialize_defaults()
    
    def get(self, key: str, default: Any = None, 
           config_type: Optional[Type[T]] = None) -> Union[T, Any]:
        """Get configuration value with type safety"""
        
        with self.cache_lock:
            # Check cache first
            if key in self.config_cache:
                cached = self.config_cache[key]
                if self._is_cache_valid(cached):
                    return self._deserialize_value(cached.value, config_type)
            
            # Load from providers in priority order
            config_value = None
            for source in reversed(self.provider_priority):
                if source in self.providers:
                    provider_value = self.providers[source].load_config(key)
                    if provider_value:
                        config_value = provider_value
                        break
            
            if config_value:
                # Decrypt if needed
                if config_value.metadata.is_encrypted:
                    try:
                        decrypted = self.encryption_manager.decrypt(config_value.value)
                        config_value.value = decrypted
                    except Exception as e:
                        self.logger.error(f"Failed to decrypt config {key}: {e}")
                        return default
                
                # Cache the result
                self.config_cache[key] = config_value
                
                return self._deserialize_value(config_value.value, config_type)
            
            return default
    
    def set(self, key: str, value: Any, 
           is_sensitive: bool = False,
           source: ConfigSource = ConfigSource.FILE) -> bool:
        """Set configuration value"""
        
        # Prepare value for storage
        storage_value = value
        is_encrypted = False
        
        if is_sensitive:
            # Encrypt sensitive values
            try:
                storage_value = self.encryption_manager.encrypt(str(value))
                is_encrypted = True
            except Exception as e:
                self.logger.error(f"Failed to encrypt config {key}: {e}")
                return False
        
        config_value = ConfigValue(
            value=storage_value,
            metadata=ConfigMetadata(
                source=source,
                is_sensitive=is_sensitive,
                is_encrypted=is_encrypted,
                environment=self.environment
            )
        )
        
        # Save to provider
        if source in self.providers:
            success = self.providers[source].save_config(key, config_value)
            
            if success:
                # Update cache
                with self.cache_lock:
                    self.config_cache[key] = config_value
            
            return success
        
        return False
    
    def delete(self, key: str, 
              source: ConfigSource = ConfigSource.FILE) -> bool:
        """Delete configuration value"""
        
        success = False
        if source in self.providers:
            success = self.providers[source].delete_config(key)
        
        if success:
            # Remove from cache
            with self.cache_lock:
                if key in self.config_cache:
                    del self.config_cache[key]
        
        return success
    
    def get_config_object(self, config_type: Type[T], 
                         prefix: str = "") -> T:
        """Get typed configuration object"""
        
        # Get all keys for this config type
        all_keys = self._get_all_keys()
        relevant_keys = [k for k in all_keys if k.startswith(prefix)]
        
        # Build configuration dict
        config_dict = {}
        for key in relevant_keys:
            config_key = key[len(prefix):] if prefix else key
            config_dict[config_key] = self.get(key)
        
        # Create typed object
        try:
            return config_type(**config_dict)
        except Exception as e:
            self.logger.error(f"Failed to create config object {config_type}: {e}")
            return config_type()
    
    def reload_config(self):
        """Reload all configuration from sources"""
        with self.cache_lock:
            self.config_cache.clear()
        
        self.logger.info("Configuration reloaded")
    
    def get_environment_config(self) -> AiCanConfig:
        """Get complete environment configuration"""
        return self.get_config_object(AiCanConfig, "")
    
    def validate_config(self, key: str) -> bool:
        """Validate configuration value"""
        # Basic validation - can be extended
        value = self.get(key)
        return value is not None
    
    def export_config(self, include_sensitive: bool = False) -> Dict[str, Any]:
        """Export configuration for backup/migration"""
        exported = {}
        all_keys = self._get_all_keys()
        
        for key in all_keys:
            config_value = None
            
            # Find the config value
            for source in reversed(self.provider_priority):
                if source in self.providers:
                    provider_value = self.providers[source].load_config(key)
                    if provider_value:
                        config_value = provider_value
                        break
            
            if config_value:
                if config_value.metadata.is_sensitive and not include_sensitive:
                    exported[key] = "***REDACTED***"
                else:
                    exported[key] = {
                        'value': config_value.value,
                        'metadata': asdict(config_value.metadata)
                    }
        
        return exported
    
    def _initialize_defaults(self):
        """Initialize default configuration values"""
        defaults = {
            'agents.max_concurrent_tasks': 10,
            'agents.task_timeout': 300,
            'agents.memory_limit_mb': 512,
            'agents.enable_metrics': True,
            'agents.log_level': 'INFO',
            
            'workflows.max_execution_time': 1800,
            'workflows.default_strategy': 'adaptive',
            'workflows.enable_rollback': True,
            'workflows.snapshot_interval': 60,
            
            'security.session_timeout': 3600,
            'security.rate_limit_requests': 100,
            'security.rate_limit_window': 3600,
            'security.enable_audit_logging': True
        }
        
        # Set defaults only if not already configured
        for key, value in defaults.items():
            if self.get(key) is None:
                self.set(key, value, source=ConfigSource.DEFAULTS)
    
    def _get_all_keys(self) -> List[str]:
        """Get all configuration keys from all providers"""
        all_keys = set()
        
        for provider in self.providers.values():
            try:
                all_keys.update(provider.list_keys())
            except Exception as e:
                self.logger.error(f"Failed to list keys from provider: {e}")
        
        return list(all_keys)
    
    def _is_cache_valid(self, cached_value: ConfigValue, 
                       max_age_seconds: int = 300) -> bool:
        """Check if cached value is still valid"""
        age = (datetime.now() - cached_value.metadata.last_updated).total_seconds()
        return age <= max_age_seconds
    
    def _deserialize_value(self, value: Any, config_type: Optional[Type[T]]) -> Union[T, Any]:
        """Deserialize value to specified type"""
        if config_type is None:
            return value
        
        try:
            if config_type in [int, float, str, bool]:
                return config_type(value)
            elif hasattr(config_type, '__dataclass_fields__'):
                # Handle dataclass
                if isinstance(value, dict):
                    return config_type(**value)
            
            return value
        except Exception as e:
            self.logger.error(f"Failed to deserialize value to {config_type}: {e}")
            return value

# Global configuration manager
config_manager = ConfigurationManager()

# Convenience functions
def get_config(key: str, default: Any = None, config_type: Optional[Type[T]] = None) -> Union[T, Any]:
    """Get configuration value"""
    return config_manager.get(key, default, config_type)

def set_config(key: str, value: Any, is_sensitive: bool = False) -> bool:
    """Set configuration value"""
    return config_manager.set(key, value, is_sensitive)

def get_database_config() -> DatabaseConfig:
    """Get database configuration"""
    return config_manager.get_config_object(DatabaseConfig, "database.")

def get_security_config() -> SecurityConfig:
    """Get security configuration"""
    return config_manager.get_config_object(SecurityConfig, "security.")

def get_agent_config() -> AgentConfig:
    """Get agent configuration"""
    return config_manager.get_config_object(AgentConfig, "agents.")

def get_workflow_config() -> WorkflowConfig:
    """Get workflow configuration"""
    return config_manager.get_config_object(WorkflowConfig, "workflows.")