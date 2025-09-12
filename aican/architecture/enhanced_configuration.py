#!/usr/bin/env python3
"""
Enhanced Configuration Management System
Inspired by best practices from Google, AWS, Microsoft, and other top tech companies

This module implements:
- Hot configuration reloading
- Environment-specific configurations
- Secret management
- Configuration validation
- Feature flags
- Configuration versioning
"""

import asyncio
import json
import os
import yaml
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

import redis
from pydantic import BaseModel, Field, validator


class ConfigSource(Enum):
    """Configuration source types"""

    FILE = "file"
    REDIS = "redis"
    CONSUL = "consul"
    VAULT = "vault"
    ENVIRONMENT = "environment"
    DATABASE = "database"


class ConfigEnvironment(Enum):
    """Environment types"""

    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    TESTING = "testing"


@dataclass
class ConfigMetadata:
    """Configuration metadata"""

    version: str
    environment: ConfigEnvironment
    last_updated: datetime
    source: ConfigSource
    checksum: str
    tags: Dict[str, str] = field(default_factory=dict)


class ConfigValidator(ABC):
    """Abstract configuration validator"""

    @abstractmethod
    def validate(self, config: Dict[str, Any]) -> bool:
        """Validate configuration"""
        pass

    @abstractmethod
    def get_errors(self) -> List[str]:
        """Get validation errors"""
        pass


class SchemaConfigValidator(ConfigValidator):
    """Schema-based configuration validator"""

    def __init__(self, schema: Dict[str, Any]):
        self.schema = schema
        self.errors = []

    def validate(self, config: Dict[str, Any]) -> bool:
        """Validate configuration against schema"""
        self.errors = []
        return self._validate_recursive(config, self.schema, "")

    def _validate_recursive(
        self, config: Dict[str, Any], schema: Dict[str, Any], path: str
    ) -> bool:
        """Recursively validate configuration"""
        is_valid = True

        for key, value in schema.items():
            current_path = f"{path}.{key}" if path else key

            if key not in config:
                if value.get("required", False):
                    self.errors.append(f"Required field missing: {current_path}")
                    is_valid = False
                continue

            config_value = config[key]
            expected_type = value.get("type")

            if expected_type == "string" and not isinstance(config_value, str):
                self.errors.append(
                    f"Expected string at {current_path}, got {type(config_value).__name__}"
                )
                is_valid = False
            elif expected_type == "integer" and not isinstance(config_value, int):
                self.errors.append(
                    f"Expected integer at {current_path}, got {type(config_value).__name__}"
                )
                is_valid = False
            elif expected_type == "boolean" and not isinstance(config_value, bool):
                self.errors.append(
                    f"Expected boolean at {current_path}, got {type(config_value).__name__}"
                )
                is_valid = False
            elif expected_type == "object" and not isinstance(config_value, dict):
                self.errors.append(
                    f"Expected object at {current_path}, got {type(config_value).__name__}"
                )
                is_valid = False
            elif expected_type == "array" and not isinstance(config_value, list):
                self.errors.append(
                    f"Expected array at {current_path}, got {type(config_value).__name__}"
                )
                is_valid = False

            # Validate nested objects
            if (
                expected_type == "object"
                and isinstance(config_value, dict)
                and "properties" in value
            ):
                if not self._validate_recursive(
                    config_value, value["properties"], current_path
                ):
                    is_valid = False

        return is_valid

    def get_errors(self) -> List[str]:
        """Get validation errors"""
        return self.errors.copy()


class SecretManager(ABC):
    """Abstract secret manager"""

    @abstractmethod
    async def get_secret(self, key: str) -> str:
        """Get secret value"""
        pass

    @abstractmethod
    async def set_secret(self, key: str, value: str) -> None:
        """Set secret value"""
        pass


class EnvironmentSecretManager(SecretManager):
    """Environment variable secret manager"""

    async def get_secret(self, key: str) -> str:
        """Get secret from environment variable"""
        value = os.getenv(key)
        if value is None:
            raise ValueError(f"Secret {key} not found in environment")
        return value

    async def set_secret(self, key: str, value: str) -> None:
        """Set secret in environment variable"""
        os.environ[key] = value


class RedisSecretManager(SecretManager):
    """Redis-based secret manager"""

    def __init__(self, redis_client: redis.Redis, prefix: str = "secrets:"):
        self.redis_client = redis_client
        self.prefix = prefix

    async def get_secret(self, key: str) -> str:
        """Get secret from Redis"""
        full_key = f"{self.prefix}{key}"
        value = await self.redis_client.get(full_key)
        if value is None:
            raise ValueError(f"Secret {key} not found in Redis")
        return value.decode("utf-8")

    async def set_secret(self, key: str, value: str) -> None:
        """Set secret in Redis"""
        full_key = f"{self.prefix}{key}"
        await self.redis_client.set(full_key, value)


class FeatureFlag:
    """Feature flag implementation"""

    def __init__(
        self, name: str, enabled: bool = False, conditions: Dict[str, Any] = None
    ):
        self.name = name
        self.enabled = enabled
        self.conditions = conditions or {}
        self.created_at = datetime.now()
        self.last_updated = datetime.now()

    def is_enabled(self, context: Dict[str, Any] = None) -> bool:
        """Check if feature flag is enabled for given context"""
        if not self.enabled:
            return False

        if not self.conditions:
            return True

        context = context or {}

        # Check user-based conditions
        if "users" in self.conditions:
            user_id = context.get("user_id")
            if user_id and user_id not in self.conditions["users"]:
                return False

        # Check role-based conditions
        if "roles" in self.conditions:
            user_roles = context.get("roles", [])
            if not any(role in self.conditions["roles"] for role in user_roles):
                return False

        # Check percentage rollout
        if "percentage" in self.conditions:
            user_id = context.get("user_id", "")
            hash_value = hash(f"{self.name}:{user_id}") % 100
            if hash_value >= self.conditions["percentage"]:
                return False

        # Check time-based conditions
        if "start_time" in self.conditions:
            if datetime.now() < datetime.fromisoformat(self.conditions["start_time"]):
                return False

        if "end_time" in self.conditions:
            if datetime.now() > datetime.fromisoformat(self.conditions["end_time"]):
                return False

        return True


class ConfigurationChangeHandler(FileSystemEventHandler):
    """File system event handler for configuration changes"""

    def __init__(self, config_manager):
        self.config_manager = config_manager

    def on_modified(self, event):
        """Handle file modification events"""
        if not event.is_directory and event.src_path.endswith(
            (".yaml", ".yml", ".json")
        ):
            asyncio.create_task(self.config_manager.reload_config())


class EnhancedConfigurationManager:
    """Enhanced configuration manager with enterprise features"""

    def __init__(
        self,
        environment: ConfigEnvironment = ConfigEnvironment.DEVELOPMENT,
        config_source: ConfigSource = ConfigSource.FILE,
        secret_manager: SecretManager = None,
        validator: ConfigValidator = None,
    ):
        self.environment = environment
        self.config_source = config_source
        self.secret_manager = secret_manager or EnvironmentSecretManager()
        self.validator = validator
        self.config = {}
        self.metadata = None
        self.feature_flags = {}
        self.watchers = []
        self.observer = None
        self.config_path = None

        # Default configuration schema
        self.default_schema = {
            "workflow": {
                "type": "object",
                "required": True,
                "properties": {
                    "name": {"type": "string", "required": True},
                    "version": {"type": "string", "required": True},
                    "methodology": {"type": "string", "required": True},
                },
            },
            "orchestration": {
                "type": "object",
                "required": False,
                "properties": {
                    "n8n": {
                        "type": "object",
                        "properties": {
                            "enabled": {"type": "boolean"},
                            "base_url": {"type": "string"},
                            "api_key": {"type": "string"},
                        },
                    }
                },
            },
            "monitoring": {
                "type": "object",
                "required": False,
                "properties": {
                    "metrics": {"type": "array"},
                    "alerts": {"type": "array"},
                },
            },
        }

    async def load_config(self, config_path: str = None):
        """Load configuration from source"""
        if self.config_source == ConfigSource.FILE:
            await self._load_from_file(config_path)
        elif self.config_source == ConfigSource.REDIS:
            await self._load_from_redis()
        elif self.config_source == ConfigSource.ENVIRONMENT:
            await self._load_from_environment()

        # Validate configuration
        if self.validator and not self.validator.validate(self.config):
            errors = self.validator.get_errors()
            raise ValueError(f"Configuration validation failed: {', '.join(errors)}")

        # Process secrets
        await self._process_secrets()

        # Load feature flags
        await self._load_feature_flags()

        # Set up file watching if loading from file
        if self.config_source == ConfigSource.FILE and config_path:
            self._setup_file_watching(config_path)

    async def _load_from_file(self, config_path: str):
        """Load configuration from file"""
        self.config_path = config_path
        path = Path(config_path)

        if not path.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")

        with open(path, "r") as f:
            if path.suffix in [".yaml", ".yml"]:
                self.config = yaml.safe_load(f)
            elif path.suffix == ".json":
                self.config = json.load(f)
            else:
                raise ValueError(
                    f"Unsupported configuration file format: {path.suffix}"
                )

        self.metadata = ConfigMetadata(
            version=self.config.get("version", "1.0.0"),
            environment=self.environment,
            last_updated=datetime.fromtimestamp(path.stat().st_mtime),
            source=ConfigSource.FILE,
            checksum=self._calculate_checksum(self.config),
        )

    async def _load_from_redis(self):
        """Load configuration from Redis"""
        # Implementation would load from Redis
        pass

    async def _load_from_environment(self):
        """Load configuration from environment variables"""
        self.config = {}

        # Load from environment variables with prefix
        prefix = "AICAN_"
        for key, value in os.environ.items():
            if key.startswith(prefix):
                config_key = key[len(prefix) :].lower().replace("_", ".")
                self._set_nested_value(self.config, config_key, value)

        self.metadata = ConfigMetadata(
            version=os.getenv("AICAN_VERSION", "1.0.0"),
            environment=self.environment,
            last_updated=datetime.now(),
            source=ConfigSource.ENVIRONMENT,
            checksum=self._calculate_checksum(self.config),
        )

    async def _process_secrets(self):
        """Process secret references in configuration"""
        await self._process_secrets_recursive(self.config)

    async def _process_secrets_recursive(self, obj: Any):
        """Recursively process secret references"""
        if isinstance(obj, dict):
            for key, value in obj.items():
                if (
                    isinstance(value, str)
                    and value.startswith("${")
                    and value.endswith("}")
                ):
                    # Extract secret key
                    secret_key = value[2:-1]
                    try:
                        secret_value = await self.secret_manager.get_secret(secret_key)
                        obj[key] = secret_value
                    except ValueError:
                        # If secret not found, keep original value
                        pass
                else:
                    await self._process_secrets_recursive(value)
        elif isinstance(obj, list):
            for item in obj:
                await self._process_secrets_recursive(item)

    async def _load_feature_flags(self):
        """Load feature flags from configuration"""
        feature_flags_config = self.config.get("feature_flags", {})

        for name, config in feature_flags_config.items():
            flag = FeatureFlag(
                name=name,
                enabled=config.get("enabled", False),
                conditions=config.get("conditions", {}),
            )
            self.feature_flags[name] = flag

    def _setup_file_watching(self, config_path: str):
        """Set up file system watching for configuration changes"""
        self.observer = Observer()
        handler = ConfigurationChangeHandler(self)
        self.observer.schedule(handler, str(Path(config_path).parent), recursive=False)
        self.observer.start()

    async def reload_config(self):
        """Reload configuration from source"""
        try:
            await self.load_config(self.config_path)

            # Notify watchers
            for watcher in self.watchers:
                try:
                    await watcher(self.config)
                except Exception as e:
                    print(f"Error in configuration watcher: {e}")

            print(f"Configuration reloaded at {datetime.now()}")
        except Exception as e:
            print(f"Error reloading configuration: {e}")

    def watch(self, callback):
        """Add configuration change watcher"""
        self.watchers.append(callback)

    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by key"""
        keys = key.split(".")
        value = self.config

        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default

        return value

    def set(self, key: str, value: Any):
        """Set configuration value"""
        keys = key.split(".")
        config = self.config

        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]

        config[keys[-1]] = value

    def get_feature_flag(self, name: str, context: Dict[str, Any] = None) -> bool:
        """Get feature flag value"""
        if name not in self.feature_flags:
            return False

        return self.feature_flags[name].is_enabled(context)

    def set_feature_flag(
        self, name: str, enabled: bool, conditions: Dict[str, Any] = None
    ):
        """Set feature flag"""
        self.feature_flags[name] = FeatureFlag(
            name=name, enabled=enabled, conditions=conditions or {}
        )

    def get_metadata(self) -> Optional[ConfigMetadata]:
        """Get configuration metadata"""
        return self.metadata

    def _set_nested_value(self, obj: Dict, key: str, value: Any):
        """Set nested dictionary value using dot notation"""
        keys = key.split(".")
        current = obj

        for k in keys[:-1]:
            if k not in current:
                current[k] = {}
            current = current[k]

        current[keys[-1]] = value

    def _calculate_checksum(self, config: Dict[str, Any]) -> str:
        """Calculate configuration checksum"""
        import hashlib

        config_str = json.dumps(config, sort_keys=True)
        return hashlib.md5(config_str.encode()).hexdigest()

    def export_config(self, format: str = "yaml") -> str:
        """Export configuration in specified format"""
        if format == "yaml":
            return yaml.dump(self.config, default_flow_style=False)
        elif format == "json":
            return json.dumps(self.config, indent=2)
        else:
            raise ValueError(f"Unsupported export format: {format}")

    def validate_config(self, config: Dict[str, Any] = None) -> bool:
        """Validate configuration"""
        config_to_validate = config or self.config

        if not self.validator:
            return True

        return self.validator.validate(config_to_validate)

    def get_validation_errors(self) -> List[str]:
        """Get configuration validation errors"""
        if not self.validator:
            return []

        return self.validator.get_errors()

    def cleanup(self):
        """Cleanup resources"""
        if self.observer:
            self.observer.stop()
            self.observer.join()


# ============================================================================
# FACTORY FUNCTIONS
# ============================================================================


def create_config_manager(
    environment: str = "development",
    config_source: str = "file",
    redis_url: str = None,
    schema: Dict[str, Any] = None,
) -> EnhancedConfigurationManager:
    """Create enhanced configuration manager"""

    env = ConfigEnvironment(environment)
    source = ConfigSource(config_source)

    # Create secret manager
    secret_manager = None
    if config_source == "redis" and redis_url:
        redis_client = redis.from_url(redis_url)
        secret_manager = RedisSecretManager(redis_client)
    else:
        secret_manager = EnvironmentSecretManager()

    # Create validator
    validator = None
    if schema:
        validator = SchemaConfigValidator(schema)

    return EnhancedConfigurationManager(
        environment=env,
        config_source=source,
        secret_manager=secret_manager,
        validator=validator,
    )


# ============================================================================
# USAGE EXAMPLE
# ============================================================================


async def main():
    """Example usage of enhanced configuration manager"""

    # Create configuration manager
    config_manager = create_config_manager(
        environment="development",
        config_source="file",
        schema={
            "workflow": {
                "type": "object",
                "required": True,
                "properties": {
                    "name": {"type": "string", "required": True},
                    "version": {"type": "string", "required": True},
                },
            }
        },
    )

    # Load configuration
    await config_manager.load_config("configs/aios_workflow_config.yaml")

    # Get configuration values
    workflow_name = config_manager.get("workflow.name")
    print(f"Workflow name: {workflow_name}")

    # Set feature flags
    config_manager.set_feature_flag("new_ui", True, {"percentage": 50})

    # Check feature flag
    if config_manager.get_feature_flag("new_ui", {"user_id": "user123"}):
        print("New UI is enabled for this user")

    # Watch for configuration changes
    async def config_changed(new_config):
        print("Configuration changed!")
        print(f"New workflow name: {new_config.get('workflow.name')}")

    config_manager.watch(config_changed)

    # Keep running to watch for changes
    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        config_manager.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
