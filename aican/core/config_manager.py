#!/usr/bin/env python3
"""
Consolidated Configuration Management System
Replaces scattered config files with a unified, efficient system
"""

import json
import logging
import os
import yaml
from typing import Dict, Any, Optional, List, Union
from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path
import tempfile

class Environment(Enum):
    """Environment types"""
    DEVELOPMENT = "development"
    TESTING = "testing"
    STAGING = "staging"
    PRODUCTION = "production"

@dataclass
class DatabaseConfig:
    """Database configuration"""
    host: str = "localhost"
    port: int = 5432
    database: str = "aican"
    username: str = "aican_user"
    password: str = ""
    pool_size: int = 10
    max_overflow: int = 20
    pool_timeout: int = 30

@dataclass
class RedisConfig:
    """Redis configuration"""
    host: str = "localhost"
    port: int = 6379
    database: int = 0
    password: str = ""
    max_connections: int = 100
    socket_timeout: int = 30

@dataclass
class APIConfig:
    """API server configuration"""
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 4
    timeout: int = 300
    max_request_size: int = 16 * 1024 * 1024  # 16MB
    cors_origins: List[str] = field(default_factory=list)
    debug: bool = False

@dataclass
class AgentConfig:
    """Agent configuration"""
    max_concurrent_tasks: int = 5
    memory_limit_mb: int = 512
    timeout_seconds: int = 300
    retry_attempts: int = 3
    cache_ttl_seconds: int = 3600
    enable_monitoring: bool = True

@dataclass
class OrchestrationConfig:
    """Orchestration configuration"""
    max_concurrent_tasks: int = 10
    task_timeout_seconds: int = 600
    worker_count: int = 4
    queue_size_limit: int = 1000
    health_check_interval: int = 60

@dataclass
class PerformanceConfig:
    """Performance monitoring configuration"""
    memory_threshold_percent: float = 75.0
    cpu_threshold_percent: float = 70.0
    monitoring_interval_seconds: int = 30
    metrics_retention_count: int = 100
    enable_optimization: bool = True

@dataclass
class SecurityConfig:
    """Security configuration"""
    enable_auth: bool = True
    jwt_secret_key: str = ""
    jwt_expiration_hours: int = 24
    api_rate_limit: int = 1000  # requests per hour
    enable_https: bool = False
    ssl_cert_path: str = ""
    ssl_key_path: str = ""

@dataclass
class LoggingConfig:
    """Logging configuration"""
    level: str = "INFO"
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    file_path: Optional[str] = None
    max_file_size_mb: int = 100
    backup_count: int = 5
    enable_console: bool = True

@dataclass
class KaraokeConfig:
    """Karaoke-specific configuration"""
    enable_video_processing: bool = True
    max_video_length_minutes: int = 10
    supported_formats: List[str] = field(default_factory=lambda: ["mp4", "avi", "mkv"])
    output_quality: str = "high"
    temp_dir: str = "/tmp/karaoke"

@dataclass
class EmailConfig:
    """Email agent configuration"""
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    use_tls: bool = True
    max_attachment_size_mb: int = 25
    template_dir: str = "templates/email"

@dataclass
class AiCanConfig:
    """Main AiCan configuration container"""
    environment: Environment = Environment.DEVELOPMENT
    debug: bool = False
    
    # Component configurations
    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    redis: RedisConfig = field(default_factory=RedisConfig)
    api: APIConfig = field(default_factory=APIConfig)
    agents: AgentConfig = field(default_factory=AgentConfig)
    orchestration: OrchestrationConfig = field(default_factory=OrchestrationConfig)
    performance: PerformanceConfig = field(default_factory=PerformanceConfig)
    security: SecurityConfig = field(default_factory=SecurityConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    karaoke: KaraokeConfig = field(default_factory=KaraokeConfig)
    email: EmailConfig = field(default_factory=EmailConfig)
    
    # Additional custom settings
    custom_settings: Dict[str, Any] = field(default_factory=dict)

class ConfigManager:
    """Centralized configuration management"""
    
    def __init__(self, config_dir: Optional[str] = None):
        self.config_dir = Path(config_dir) if config_dir else Path.cwd() / "config"
        self.config_dir.mkdir(exist_ok=True)
        
        self.logger = logging.getLogger("aican.config")
        self._config: Optional[AiCanConfig] = None
        self._config_file_path: Optional[Path] = None
        
        # Environment variable prefix
        self.env_prefix = "AICAN_"
    
    def load_config(self, config_file: Optional[str] = None, 
                   environment: Optional[Environment] = None) -> AiCanConfig:
        """Load configuration from file and environment variables"""
        
        # Determine environment
        if environment is None:
            env_str = os.getenv(f"{self.env_prefix}ENVIRONMENT", "development")
            environment = Environment(env_str.lower())
        
        # Determine config file
        if config_file is None:
            config_file = f"config_{environment.value}.yaml"
        
        config_path = self.config_dir / config_file
        self._config_file_path = config_path
        
        # Start with default config
        config = AiCanConfig(environment=environment)
        
        # Load from file if exists
        if config_path.exists():
            try:
                config = self._load_from_file(config_path, config)
                self.logger.info(f"Loaded configuration from {config_path}")
            except Exception as e:
                self.logger.error(f"Error loading config file {config_path}: {str(e)}")
        else:
            self.logger.info(f"Config file {config_path} not found, using defaults")
        
        # Override with environment variables
        config = self._apply_environment_variables(config)
        
        # Apply environment-specific optimizations
        config = self._apply_environment_optimizations(config)
        
        self._config = config
        return config
    
    def _load_from_file(self, config_path: Path, base_config: AiCanConfig) -> AiCanConfig:
        """Load configuration from YAML or JSON file"""
        with open(config_path, 'r') as f:
            if config_path.suffix.lower() in ['.yaml', '.yml']:
                data = yaml.safe_load(f)
            else:
                data = json.load(f)
        
        # Merge with base config
        return self._merge_config_data(base_config, data)
    
    def _merge_config_data(self, base_config: AiCanConfig, data: Dict[str, Any]) -> AiCanConfig:
        """Merge configuration data with base config"""
        
        # Helper function to update dataclass from dict
        def update_dataclass(obj, updates):
            for key, value in updates.items():
                if hasattr(obj, key):
                    current_value = getattr(obj, key)
                    if isinstance(current_value, dict) and isinstance(value, dict):
                        current_value.update(value)
                    elif hasattr(current_value, '__dict__') and isinstance(value, dict):
                        # Nested dataclass
                        update_dataclass(current_value, value)
                    else:
                        setattr(obj, key, value)
        
        update_dataclass(base_config, data)
        return base_config
    
    def _apply_environment_variables(self, config: AiCanConfig) -> AiCanConfig:
        """Apply environment variable overrides"""
        
        # Define environment variable mappings
        env_mappings = {
            f"{self.env_prefix}DEBUG": ("debug", bool),
            f"{self.env_prefix}DB_HOST": ("database.host", str),
            f"{self.env_prefix}DB_PORT": ("database.port", int),
            f"{self.env_prefix}DB_NAME": ("database.database", str),
            f"{self.env_prefix}DB_USER": ("database.username", str),
            f"{self.env_prefix}DB_PASSWORD": ("database.password", str),
            f"{self.env_prefix}REDIS_HOST": ("redis.host", str),
            f"{self.env_prefix}REDIS_PORT": ("redis.port", int),
            f"{self.env_prefix}API_HOST": ("api.host", str),
            f"{self.env_prefix}API_PORT": ("api.port", int),
            f"{self.env_prefix}API_WORKERS": ("api.workers", int),
            f"{self.env_prefix}LOG_LEVEL": ("logging.level", str),
            f"{self.env_prefix}JWT_SECRET": ("security.jwt_secret_key", str),
            f"{self.env_prefix}ENABLE_HTTPS": ("security.enable_https", bool),
        }
        
        for env_var, (config_path, value_type) in env_mappings.items():
            env_value = os.getenv(env_var)
            if env_value is not None:
                try:
                    # Convert value to appropriate type
                    if value_type == bool:
                        converted_value = env_value.lower() in ('true', '1', 'yes', 'on')
                    elif value_type == int:
                        converted_value = int(env_value)
                    else:
                        converted_value = env_value
                    
                    # Set nested attribute
                    self._set_nested_attribute(config, config_path, converted_value)
                    
                except (ValueError, AttributeError) as e:
                    self.logger.warning(f"Invalid environment variable {env_var}={env_value}: {str(e)}")
        
        return config
    
    def _set_nested_attribute(self, obj, path: str, value):
        """Set nested attribute using dot notation"""
        parts = path.split('.')
        for part in parts[:-1]:
            obj = getattr(obj, part)
        setattr(obj, parts[-1], value)
    
    def _apply_environment_optimizations(self, config: AiCanConfig) -> AiCanConfig:
        """Apply environment-specific optimizations"""
        
        if config.environment == Environment.PRODUCTION:
            # Production optimizations
            config.debug = False
            config.api.debug = False
            config.logging.level = "WARNING"
            config.performance.enable_optimization = True
            config.security.enable_auth = True
            config.agents.enable_monitoring = True
            
        elif config.environment == Environment.DEVELOPMENT:
            # Development optimizations
            config.debug = True
            config.api.debug = True
            config.logging.level = "DEBUG"
            config.logging.enable_console = True
            config.performance.monitoring_interval_seconds = 10
            
        elif config.environment == Environment.TESTING:
            # Testing optimizations
            config.debug = False
            config.api.debug = False
            config.logging.level = "INFO"
            config.database.database = "aican_test"
            config.redis.database = 1
            
        return config
    
    def save_config(self, config: Optional[AiCanConfig] = None, 
                   config_file: Optional[str] = None):
        """Save configuration to file"""
        if config is None:
            config = self._config
        
        if config is None:
            raise ValueError("No configuration to save")
        
        if config_file is None and self._config_file_path:
            config_path = self._config_file_path
        else:
            config_file = config_file or f"config_{config.environment.value}.yaml"
            config_path = self.config_dir / config_file
        
        # Convert to dict
        config_dict = asdict(config)
        
        # Remove sensitive information
        sensitive_keys = ['password', 'secret_key', 'jwt_secret_key']
        config_dict = self._remove_sensitive_data(config_dict, sensitive_keys)
        
        # Save to file
        with open(config_path, 'w') as f:
            yaml.dump(config_dict, f, default_flow_style=False, indent=2)
        
        self.logger.info(f"Configuration saved to {config_path}")
    
    def _remove_sensitive_data(self, data: Any, sensitive_keys: List[str]) -> Any:
        """Remove sensitive data from configuration before saving"""
        if isinstance(data, dict):
            return {
                key: "***REDACTED***" if any(sensitive in key.lower() for sensitive in sensitive_keys)
                else self._remove_sensitive_data(value, sensitive_keys)
                for key, value in data.items()
            }
        elif isinstance(data, list):
            return [self._remove_sensitive_data(item, sensitive_keys) for item in data]
        else:
            return data
    
    def get_config(self) -> Optional[AiCanConfig]:
        """Get current configuration"""
        return self._config
    
    def reload_config(self):
        """Reload configuration from file"""
        if self._config:
            environment = self._config.environment
            config_file = self._config_file_path.name if self._config_file_path else None
            self.load_config(config_file, environment)
    
    def validate_config(self, config: Optional[AiCanConfig] = None) -> List[str]:
        """Validate configuration and return list of issues"""
        if config is None:
            config = self._config
        
        if config is None:
            return ["No configuration loaded"]
        
        issues = []
        
        # Validate database config
        if not config.database.host:
            issues.append("Database host is required")
        if config.database.port <= 0 or config.database.port > 65535:
            issues.append("Database port must be between 1 and 65535")
        
        # Validate API config
        if config.api.port <= 0 or config.api.port > 65535:
            issues.append("API port must be between 1 and 65535")
        if config.api.workers <= 0:
            issues.append("API workers must be greater than 0")
        
        # Validate security config
        if config.security.enable_auth and not config.security.jwt_secret_key:
            issues.append("JWT secret key is required when authentication is enabled")
        
        # Validate performance config
        if config.performance.memory_threshold_percent <= 0 or config.performance.memory_threshold_percent > 100:
            issues.append("Memory threshold must be between 0 and 100 percent")
        
        return issues
    
    def create_example_config(self, environment: Environment = Environment.DEVELOPMENT):
        """Create an example configuration file"""
        config = AiCanConfig(environment=environment)
        
        # Set some example values
        config.database.password = "example_password"
        config.security.jwt_secret_key = "example_secret_key"
        config.email.smtp_password = "example_email_password"
        
        config_file = f"config_{environment.value}_example.yaml"
        
        # Save with example values
        config_dict = asdict(config)
        config_path = self.config_dir / config_file
        
        with open(config_path, 'w') as f:
            yaml.dump(config_dict, f, default_flow_style=False, indent=2)
        
        self.logger.info(f"Example configuration created at {config_path}")

# Global configuration manager
global_config_manager = ConfigManager()

# Convenience functions
def load_config(config_file: Optional[str] = None, 
               environment: Optional[Environment] = None) -> AiCanConfig:
    """Load configuration using global manager"""
    return global_config_manager.load_config(config_file, environment)

def get_config() -> Optional[AiCanConfig]:
    """Get current configuration"""
    return global_config_manager.get_config()

def save_config(config: Optional[AiCanConfig] = None, config_file: Optional[str] = None):
    """Save configuration using global manager"""
    global_config_manager.save_config(config, config_file)

def validate_config(config: Optional[AiCanConfig] = None) -> List[str]:
    """Validate configuration"""
    return global_config_manager.validate_config(config)

def create_example_configs():
    """Create example configuration files for all environments"""
    for env in Environment:
        global_config_manager.create_example_config(env)