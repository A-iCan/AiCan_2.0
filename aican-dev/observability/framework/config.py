"""
Configuration Management System - SOLID Principles
=================================================

YAML-based configuration with schema validation, environment-specific configs,
template system, and inheritance/composition support.
"""

import json
import logging
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import jsonschema
import yaml
from jsonschema import ValidationError, validate

from .interfaces import IConfiguration


@dataclass
class ConfigurationSchema:
    """Configuration schema definition."""

    name: str
    version: str
    schema: Dict[str, Any]
    description: str = ""
    required_fields: List[str] = field(default_factory=list)


class IConfigurationLoader(ABC):
    """Interface for configuration loaders - Single Responsibility."""

    @abstractmethod
    def load(self, source: str) -> Dict[str, Any]:
        """Load configuration from source."""
        pass

    @abstractmethod
    def supports(self, source: str) -> bool:
        """Check if loader supports the source."""
        pass


class IConfigurationValidator(ABC):
    """Interface for configuration validators - Single Responsibility."""

    @abstractmethod
    def validate(self, config: Dict[str, Any], schema: ConfigurationSchema) -> bool:
        """Validate configuration against schema."""
        pass

    @abstractmethod
    def get_errors(self) -> List[str]:
        """Get validation errors from last validation."""
        pass


class YamlConfigurationLoader(IConfigurationLoader):
    """YAML configuration loader implementation."""

    def __init__(self):
        self._logger = logging.getLogger(__name__)

    def load(self, source: str) -> Dict[str, Any]:
        """Load configuration from YAML file or string."""
        try:
            if self._is_file_path(source):
                return self._load_from_file(source)
            else:
                return self._load_from_string(source)
        except Exception as e:
            self._logger.error(f"Failed to load YAML configuration: {e}")
            raise

    def supports(self, source: str) -> bool:
        """Check if source is supported YAML."""
        if self._is_file_path(source):
            path = Path(source)
            return path.suffix.lower() in [".yaml", ".yml"]
        else:
            # Try to parse as YAML string
            try:
                yaml.safe_load(source)
                return True
            except yaml.YAMLError:
                return False

    def _is_file_path(self, source: str) -> bool:
        """Check if source is a file path."""
        return os.path.exists(source) or "/" in source or "\\" in source

    def _load_from_file(self, file_path: str) -> Dict[str, Any]:
        """Load configuration from YAML file."""
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Configuration file not found: {file_path}")

        with open(path, "r", encoding="utf-8") as file:
            content = yaml.safe_load(file)
            return content if content is not None else {}

    def _load_from_string(self, yaml_string: str) -> Dict[str, Any]:
        """Load configuration from YAML string."""
        content = yaml.safe_load(yaml_string)
        return content if content is not None else {}


class JsonConfigurationLoader(IConfigurationLoader):
    """JSON configuration loader implementation."""

    def __init__(self):
        self._logger = logging.getLogger(__name__)

    def load(self, source: str) -> Dict[str, Any]:
        """Load configuration from JSON file or string."""
        try:
            if self._is_file_path(source):
                return self._load_from_file(source)
            else:
                return self._load_from_string(source)
        except Exception as e:
            self._logger.error(f"Failed to load JSON configuration: {e}")
            raise

    def supports(self, source: str) -> bool:
        """Check if source is supported JSON."""
        if self._is_file_path(source):
            path = Path(source)
            return path.suffix.lower() == ".json"
        else:
            # Try to parse as JSON string
            try:
                json.loads(source)
                return True
            except json.JSONDecodeError:
                return False

    def _is_file_path(self, source: str) -> bool:
        """Check if source is a file path."""
        return os.path.exists(source) or "/" in source or "\\" in source

    def _load_from_file(self, file_path: str) -> Dict[str, Any]:
        """Load configuration from JSON file."""
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Configuration file not found: {file_path}")

        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)

    def _load_from_string(self, json_string: str) -> Dict[str, Any]:
        """Load configuration from JSON string."""
        return json.loads(json_string)


class JsonSchemaValidator(IConfigurationValidator):
    """JSON Schema-based configuration validator."""

    def __init__(self):
        self._logger = logging.getLogger(__name__)
        self._errors: List[str] = []

    def validate(self, config: Dict[str, Any], schema: ConfigurationSchema) -> bool:
        """Validate configuration against JSON schema."""
        self._errors.clear()

        try:
            validate(instance=config, schema=schema.schema)
            return True
        except ValidationError as e:
            self._errors.append(f"Validation error: {e.message}")
            self._logger.error(f"Configuration validation failed: {e.message}")
            return False
        except Exception as e:
            self._errors.append(f"Schema validation error: {str(e)}")
            self._logger.error(f"Schema validation error: {e}")
            return False

    def get_errors(self) -> List[str]:
        """Get validation errors from last validation."""
        return self._errors.copy()


class ConfigurationManager(IConfiguration):
    """
    Main configuration management system.
    Implements Single Responsibility and Dependency Inversion principles.
    """

    def __init__(
        self, loaders: List[IConfigurationLoader], validator: IConfigurationValidator
    ):
        # Dependency injection
        self._loaders = loaders
        self._validator = validator
        self._config: Dict[str, Any] = {}
        self._schema: Optional[ConfigurationSchema] = None
        self._logger = logging.getLogger(__name__)
        self._environment = os.environ.get("AICAN_ENV", "development")

    def load(self, source: str) -> Dict[str, Any]:
        """Load configuration from source using appropriate loader."""
        loader = self._find_loader(source)
        if not loader:
            raise ValueError(f"No loader found for configuration source: {source}")

        config = loader.load(source)

        # Apply environment-specific overrides
        config = self._apply_environment_overrides(config)

        # Apply variable substitution
        config = self._apply_variable_substitution(config)

        # Store loaded configuration
        self._config = config

        self._logger.info(f"Configuration loaded from: {source}")
        return config

    def validate(self, config: Dict[str, Any]) -> bool:
        """Validate configuration against schema."""
        if not self._schema:
            self._logger.warning("No schema defined for validation")
            return True

        return self._validator.validate(config, self._schema)

    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by dot notation key."""
        return self._get_nested_value(self._config, key, default)

    def set(self, key: str, value: Any) -> None:
        """Set configuration value by dot notation key."""
        self._set_nested_value(self._config, key, value)

    def load_schema(self, schema_path: str) -> None:
        """Load configuration schema."""
        try:
            with open(schema_path, "r", encoding="utf-8") as file:
                schema_data = yaml.safe_load(file)

            self._schema = ConfigurationSchema(
                name=schema_data.get("name", "default"),
                version=schema_data.get("version", "1.0.0"),
                schema=schema_data.get("schema", {}),
                description=schema_data.get("description", ""),
                required_fields=schema_data.get("required_fields", []),
            )

            self._logger.info(f"Configuration schema loaded: {schema_path}")
        except Exception as e:
            self._logger.error(f"Failed to load schema: {e}")
            raise

    def get_all(self) -> Dict[str, Any]:
        """Get complete configuration dictionary."""
        return self._config.copy()

    def merge(self, other_config: Dict[str, Any]) -> None:
        """Merge another configuration into current one."""
        self._config = self._deep_merge(self._config, other_config)

    def save(self, file_path: str, format: str = "yaml") -> None:
        """Save current configuration to file."""
        path = Path(file_path)

        try:
            if format.lower() == "yaml":
                with open(path, "w", encoding="utf-8") as file:
                    yaml.dump(self._config, file, default_flow_style=False, indent=2)
            elif format.lower() == "json":
                with open(path, "w", encoding="utf-8") as file:
                    json.dump(self._config, file, indent=2)
            else:
                raise ValueError(f"Unsupported format: {format}")

            self._logger.info(f"Configuration saved to: {file_path}")
        except Exception as e:
            self._logger.error(f"Failed to save configuration: {e}")
            raise

    def _find_loader(self, source: str) -> Optional[IConfigurationLoader]:
        """Find appropriate loader for source."""
        for loader in self._loaders:
            if loader.supports(source):
                return loader
        return None

    def _apply_environment_overrides(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Apply environment-specific configuration overrides."""
        if "environments" not in config:
            return config

        environments = config["environments"]
        if self._environment not in environments:
            return config

        env_config = environments[self._environment]
        return self._deep_merge(config, env_config)

    def _apply_variable_substitution(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Apply variable substitution using environment variables."""
        config_str = json.dumps(config)

        # Replace ${VAR} with environment variable values
        import re

        pattern = r"\$\{([^}]+)\}"

        def replace_var(match):
            var_name = match.group(1)
            default_value = None

            # Handle ${VAR:default} syntax
            if ":" in var_name:
                var_name, default_value = var_name.split(":", 1)

            return os.environ.get(var_name, default_value or match.group(0))

        substituted_str = re.sub(pattern, replace_var, config_str)
        return json.loads(substituted_str)

    def _get_nested_value(self, data: Dict[str, Any], key: str, default: Any) -> Any:
        """Get nested value using dot notation."""
        keys = key.split(".")
        current = data

        for k in keys:
            if isinstance(current, dict) and k in current:
                current = current[k]
            else:
                return default

        return current

    def _set_nested_value(self, data: Dict[str, Any], key: str, value: Any) -> None:
        """Set nested value using dot notation."""
        keys = key.split(".")
        current = data

        for k in keys[:-1]:
            if k not in current:
                current[k] = {}
            current = current[k]

        current[keys[-1]] = value

    def _deep_merge(
        self, base: Dict[str, Any], override: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Deep merge two dictionaries."""
        result = base.copy()

        for key, value in override.items():
            if (
                key in result
                and isinstance(result[key], dict)
                and isinstance(value, dict)
            ):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value

        return result


class ConfigurationTemplate:
    """Configuration template system for common patterns."""

    def __init__(self):
        self._templates: Dict[str, Dict[str, Any]] = {}
        self._logger = logging.getLogger(__name__)

    def register_template(self, name: str, template: Dict[str, Any]) -> None:
        """Register configuration template."""
        self._templates[name] = template
        self._logger.info(f"Template registered: {name}")

    def apply_template(self, name: str, variables: Dict[str, Any]) -> Dict[str, Any]:
        """Apply template with variables."""
        if name not in self._templates:
            raise ValueError(f"Template not found: {name}")

        template = self._templates[name]
        template_str = json.dumps(template)

        # Replace template variables
        for var_name, var_value in variables.items():
            template_str = template_str.replace(f"{{{var_name}}}", str(var_value))

        return json.loads(template_str)

    def list_templates(self) -> List[str]:
        """List available templates."""
        return list(self._templates.keys())


# Predefined Configuration Schemas

FRAMEWORK_SCHEMA = ConfigurationSchema(
    name="framework",
    version="1.0.0",
    description="AiCan Framework Configuration Schema",
    schema={
        "type": "object",
        "properties": {
            "framework": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "version": {"type": "string"},
                    "environment": {
                        "type": "string",
                        "enum": ["development", "staging", "production"],
                    },
                },
                "required": ["name", "version"],
            },
            "plugins": {
                "type": "object",
                "properties": {
                    "directories": {"type": "array", "items": {"type": "string"}},
                    "enabled": {"type": "array", "items": {"type": "string"}},
                },
            },
            "security": {
                "type": "object",
                "properties": {
                    "provider": {"type": "string"},
                    "rbac_enabled": {"type": "boolean"},
                    "audit_logging": {"type": "boolean"},
                },
            },
            "performance": {
                "type": "object",
                "properties": {
                    "cache_ttl": {"type": "integer", "minimum": 0},
                    "max_workers": {"type": "integer", "minimum": 1},
                    "timeout": {"type": "integer", "minimum": 1},
                },
            },
            "logging": {
                "type": "object",
                "properties": {
                    "level": {
                        "type": "string",
                        "enum": ["DEBUG", "INFO", "WARNING", "ERROR"],
                    },
                    "format": {"type": "string"},
                    "handlers": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
        "required": ["framework"],
    },
    required_fields=["framework.name", "framework.version"],
)


# Configuration Factory


class ConfigurationFactory:
    """Factory for creating configuration managers - Open/Closed Principle."""

    @staticmethod
    def create_default() -> ConfigurationManager:
        """Create default configuration manager."""
        loaders = [YamlConfigurationLoader(), JsonConfigurationLoader()]
        validator = JsonSchemaValidator()

        return ConfigurationManager(loaders, validator)

    @staticmethod
    def create_with_schema(schema: ConfigurationSchema) -> ConfigurationManager:
        """Create configuration manager with predefined schema."""
        manager = ConfigurationFactory.create_default()

        # Create temporary schema file
        import tempfile

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as temp_file:
            schema_data = {
                "name": schema.name,
                "version": schema.version,
                "description": schema.description,
                "schema": schema.schema,
                "required_fields": schema.required_fields,
            }
            yaml.dump(schema_data, temp_file)
            temp_file.flush()

            manager.load_schema(temp_file.name)

        return manager
