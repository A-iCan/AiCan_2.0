#!/usr/bin/env python3
"""
Enhanced Configuration Management System for AiCan Coding Agents
Provides intelligent, dynamic configuration with validation and hot-reloading.
"""

import json
import logging
import os
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List

import yaml

logger = logging.getLogger(__name__)


@dataclass
class ConfigValidationRule:
    """Configuration validation rule"""

    field_path: str
    validator: Callable[[Any], bool]
    error_message: str
    required: bool = True


@dataclass
class ConfigChangeEvent:
    """Configuration change event"""

    field_path: str
    old_value: Any
    new_value: Any
    timestamp: datetime = field(default_factory=datetime.now)
    source: str = "unknown"


class ConfigValidator:
    """Configuration validation system"""

    def __init__(self):
        self.rules: List[ConfigValidationRule] = []
        self._setup_default_rules()

    def _setup_default_rules(self):
        """Setup default validation rules"""

        # Core system rules
        self.add_rule(
            "system.scan_interval",
            lambda x: isinstance(x, int) and 60 <= x <= 3600,
            "Scan interval must be between 60 and 3600 seconds",
        )

        self.add_rule(
            "system.max_memory_mb",
            lambda x: isinstance(x, int) and x > 0,
            "Max memory must be a positive integer",
        )

        self.add_rule(
            "cache.max_entries",
            lambda x: isinstance(x, int) and x > 0,
            "Cache max entries must be a positive integer",
        )

        self.add_rule(
            "analysis.quality_threshold",
            lambda x: isinstance(x, (int, float)) and 0.0 <= x <= 1.0,
            "Quality threshold must be between 0.0 and 1.0",
        )

        # Agent-specific rules
        self.add_rule(
            "agents.*.enabled", lambda x: isinstance(x, bool), "Agent enabled flag must be boolean"
        )

        self.add_rule(
            "agents.*.priority",
            lambda x: isinstance(x, int) and 1 <= x <= 10,
            "Agent priority must be between 1 and 10",
        )

    def add_rule(
        self,
        field_path: str,
        validator: Callable[[Any], bool],
        error_message: str,
        required: bool = True,
    ):
        """Add validation rule"""
        rule = ConfigValidationRule(field_path, validator, error_message, required)
        self.rules.append(rule)

    def validate(self, config: Dict[str, Any]) -> List[str]:
        """Validate configuration against all rules"""
        errors = []

        for rule in self.rules:
            try:
                value = self._get_nested_value(config, rule.field_path)

                if value is None and rule.required:
                    errors.append(f"Required field '{rule.field_path}' is missing")
                elif value is not None and not rule.validator(value):
                    errors.append(f"{rule.field_path}: {rule.error_message}")

            except KeyError:
                if rule.required:
                    errors.append(f"Required field '{rule.field_path}' is missing")

        return errors

    def _get_nested_value(self, config: Dict[str, Any], field_path: str) -> Any:
        """Get nested configuration value by path"""
        parts = field_path.split(".")
        value = config

        for part in parts:
            if part == "*":
                # Wildcard - validate all keys at this level
                continue
            if isinstance(value, dict) and part in value:
                value = value[part]
            else:
                return None

        return value


class ConfigurationManager:
    """
    Advanced configuration management system with:
    - Hot-reloading of configuration files
    - Environment variable override support
    - Configuration validation and schema enforcement
    - Change tracking and rollback capabilities
    - Multi-format support (JSON, YAML, environment)
    - Thread-safe operations
    """

    def __init__(
        self,
        config_file: str = "aican_config.yaml",
        config_dir: str = None,
        watch_changes: bool = True,
    ):
        """
        Initialize configuration manager

        Args:
            config_file: Primary configuration file name
            config_dir: Directory containing configuration files (default: auto-detect repo root or ~/.cache/aican)
            watch_changes: Whether to watch for file changes
        """
        # Auto-detect config directory if not provided
        if config_dir is None:
            config_dir = self._detect_config_dir()

        self.config_dir = Path(config_dir)
        try:
            self.config_dir.mkdir(parents=True, exist_ok=True)
        except (OSError, PermissionError) as e:
            # Fallback to user cache directory if creation fails
            logger.warning(f"Cannot create config_dir {self.config_dir}: {e}. Using fallback.")
            fallback_dir = Path.home() / ".cache" / "aican" / "config"
            fallback_dir.mkdir(parents=True, exist_ok=True)
            self.config_dir = fallback_dir
            logger.info(f"Using fallback config directory: {self.config_dir}")

        self.config_file = self.config_dir / config_file
        self.config: Dict[str, Any] = {}
        self.config_history: List[Dict[str, Any]] = []

        # Configuration components
        self.validator = ConfigValidator()
        self.change_listeners: List[Callable[[ConfigChangeEvent], None]] = []

        # Thread safety
        self._lock = threading.RLock()
        self._watch_thread = None
        self._watching = False

        # Load initial configuration
        self._load_default_config()
        self._load_config_file()
        self._apply_environment_overrides()

        if watch_changes:
            self.start_watching()

        logger.info(f"Configuration manager initialized with {len(self.config)} settings")

    def _detect_config_dir(self) -> str:
        """
        Detect appropriate config directory

        Priority:
        1. AICAN_CONFIG_DIR environment variable
        2. Repo root /config directory (if we can find it)
        3. User cache directory ~/.cache/aican/config
        """
        # Check environment variable first
        env_config_dir = os.environ.get("AICAN_CONFIG_DIR")
        if env_config_dir:
            return env_config_dir

        # Try to detect repo root by looking for marker files
        current_dir = Path(__file__).resolve()
        for parent in [current_dir] + list(current_dir.parents):
            # Look for repo markers
            if (parent / ".git").exists() or (parent / "pyproject.toml").exists():
                repo_config_dir = parent / "config"
                # Only use if writable
                try:
                    repo_config_dir.mkdir(parents=True, exist_ok=True)
                    return str(repo_config_dir)
                except (OSError, PermissionError):
                    pass

        # Fallback to user cache directory
        return str(Path.home() / ".cache" / "aican" / "config")

    def _load_default_config(self):
        """Load default configuration values"""
        default_config = {
            "system": {
                "name": "AiCan Coding Agent System",
                "version": "2.0.0",
                "scan_interval": 300,
                "max_memory_mb": 500,
                "debug_mode": False,
                "log_level": "INFO",
            },
            "cache": {
                "enabled": True,
                "max_entries": 10000,
                "max_memory_mb": 100,
                "max_age_hours": 24,
                "cache_dir": "/tmp/aican_cache",
            },
            "analysis": {
                "quality_threshold": 0.7,
                "security_threshold": 0.9,
                "auto_fix_threshold": 0.8,
                "max_file_size_mb": 10,
                "supported_languages": ["python", "javascript", "typescript", "java"],
                "analysis_timeout": 30,
            },
            "agents": {
                "autonomous_code_improver": {
                    "enabled": True,
                    "priority": 8,
                    "scan_interval": 300,
                    "auto_approve_threshold": 0.95,
                },
                "production_code_agent": {
                    "enabled": True,
                    "priority": 9,
                    "analysis_depth": "full",
                    "enable_suggestions": True,
                },
            },
            "error_handling": {
                "max_retries": 3,
                "retry_delay": 1.0,
                "circuit_breaker_threshold": 5,
                "circuit_breaker_timeout": 60.0,
                "enable_graceful_degradation": True,
            },
            "monitoring": {
                "enabled": True,
                "metrics_interval": 60,
                "health_check_interval": 30,
                "alert_thresholds": {"memory_percent": 85, "cpu_percent": 90, "error_rate": 0.1},
            },
            "security": {
                "enable_security_analysis": True,
                "security_level": "strict",
                "allowed_file_extensions": [".py", ".js", ".ts", ".java", ".cpp", ".c"],
                "max_analysis_time": 60,
            },
        }

        self.config = default_config

    def _load_config_file(self):
        """Load configuration from file"""
        if not self.config_file.exists():
            self._save_config_file()  # Create default config file
            return

        try:
            with open(self.config_file, "r") as f:
                if self.config_file.suffix.lower() == ".yaml":
                    file_config = yaml.safe_load(f) or {}
                else:
                    file_config = json.load(f)

            # Merge with existing config
            self._deep_merge(self.config, file_config)

            # Validate configuration
            errors = self.validator.validate(self.config)
            if errors:
                logger.warning(f"Configuration validation errors: {errors}")

            logger.info(f"Loaded configuration from {self.config_file}")

        except Exception as e:
            logger.error(f"Error loading config file: {e}")

    def _save_config_file(self):
        """Save current configuration to file"""
        try:
            with open(self.config_file, "w") as f:
                if self.config_file.suffix.lower() == ".yaml":
                    yaml.dump(self.config, f, default_flow_style=False, indent=2)
                else:
                    json.dump(self.config, f, indent=2)

            logger.debug(f"Saved configuration to {self.config_file}")

        except Exception as e:
            logger.error(f"Error saving config file: {e}")

    def _apply_environment_overrides(self):
        """Apply environment variable overrides"""
        env_prefix = "AICAN_"

        for key, value in os.environ.items():
            if key.startswith(env_prefix):
                config_path = key[len(env_prefix) :].lower().replace("_", ".")

                # Try to convert value to appropriate type
                converted_value = self._convert_env_value(value)

                # Set in configuration
                self._set_nested_value(self.config, config_path, converted_value)

                logger.debug(f"Applied environment override: {config_path} = {converted_value}")

    def _convert_env_value(self, value: str) -> Any:
        """Convert environment variable string to appropriate type"""
        # Try boolean
        if value.lower() in ("true", "false"):
            return value.lower() == "true"

        # Try integer
        try:
            return int(value)
        except ValueError:
            pass

        # Try float
        try:
            return float(value)
        except ValueError:
            pass

        # Return as string
        return value

    def _deep_merge(self, target: Dict[str, Any], source: Dict[str, Any]):
        """Deep merge two dictionaries"""
        for key, value in source.items():
            if key in target and isinstance(target[key], dict) and isinstance(value, dict):
                self._deep_merge(target[key], value)
            else:
                target[key] = value

    def _set_nested_value(self, config: Dict[str, Any], path: str, value: Any):
        """Set nested configuration value by path"""
        parts = path.split(".")
        current = config

        for part in parts[:-1]:
            if part not in current:
                current[part] = {}
            current = current[part]

        current[parts[-1]] = value

    def get(self, path: str, default: Any = None) -> Any:
        """
        Get configuration value by path

        Args:
            path: Dot-separated configuration path (e.g., 'system.scan_interval')
            default: Default value if path not found

        Returns:
            Configuration value or default
        """
        with self._lock:
            parts = path.split(".")
            value = self.config

            try:
                for part in parts:
                    value = value[part]
                return value
            except (KeyError, TypeError):
                return default

    def set(self, path: str, value: Any, source: str = "api") -> bool:
        """
        Set configuration value by path

        Args:
            path: Dot-separated configuration path
            value: New value
            source: Source of the change

        Returns:
            True if successful
        """
        with self._lock:
            old_value = self.get(path)

            # Validate the change
            temp_config = self.config.copy()
            self._set_nested_value(temp_config, path, value)

            errors = self.validator.validate(temp_config)
            if errors:
                logger.error(f"Configuration validation failed: {errors}")
                return False

            # Apply the change
            self._set_nested_value(self.config, path, value)

            # Record the change
            change_event = ConfigChangeEvent(path, old_value, value, source=source)
            self._notify_change_listeners(change_event)

            # Save to history
            self.config_history.append(
                {
                    "timestamp": datetime.now().isoformat(),
                    "path": path,
                    "old_value": old_value,
                    "new_value": value,
                    "source": source,
                }
            )

            # Limit history size
            if len(self.config_history) > 1000:
                self.config_history = self.config_history[-500:]

            logger.info(f"Configuration updated: {path} = {value}")
            return True

    def get_section(self, section: str) -> Dict[str, Any]:
        """Get entire configuration section"""
        return self.get(section, {})

    def reload(self) -> bool:
        """Reload configuration from file"""
        try:
            old_config = self.config.copy()
            self._load_config_file()
            self._apply_environment_overrides()

            logger.info("Configuration reloaded successfully")
            return True

        except Exception as e:
            logger.error(f"Error reloading configuration: {e}")
            self.config = old_config  # Restore previous config
            return False

    def validate_config(self) -> List[str]:
        """Validate current configuration"""
        return self.validator.validate(self.config)

    def add_change_listener(self, listener: Callable[[ConfigChangeEvent], None]):
        """Add configuration change listener"""
        self.change_listeners.append(listener)

    def _notify_change_listeners(self, event: ConfigChangeEvent):
        """Notify all change listeners"""
        for listener in self.change_listeners:
            try:
                listener(event)
            except Exception as e:
                logger.error(f"Error in change listener: {e}")

    def start_watching(self):
        """Start watching configuration file for changes"""
        if self._watching:
            return

        self._watching = True
        self._watch_thread = threading.Thread(target=self._watch_config_file, daemon=True)
        self._watch_thread.start()

        logger.info("Started watching configuration file for changes")

    def stop_watching(self):
        """Stop watching configuration file"""
        self._watching = False
        if self._watch_thread:
            self._watch_thread.join(timeout=1.0)

    def _watch_config_file(self):
        """Watch configuration file for changes"""
        last_modified = 0

        while self._watching:
            try:
                if self.config_file.exists():
                    current_modified = self.config_file.stat().st_mtime

                    if current_modified > last_modified:
                        last_modified = current_modified
                        logger.info("Configuration file changed, reloading...")
                        self.reload()

                time.sleep(1.0)  # Check every second

            except Exception as e:
                logger.error(f"Error watching config file: {e}")
                time.sleep(5.0)  # Wait longer on error

    def get_config_summary(self) -> Dict[str, Any]:
        """Get configuration summary"""
        with self._lock:
            return {
                "config_file": str(self.config_file),
                "last_loaded": datetime.now().isoformat(),
                "total_settings": len(str(self.config).split()),
                "validation_errors": len(self.validate_config()),
                "change_history_size": len(self.config_history),
                "watching_enabled": self._watching,
                "sections": list(self.config.keys()),
            }

    def export_config(self, format: str = "yaml") -> str:
        """Export configuration to string"""
        with self._lock:
            if format.lower() == "yaml":
                return yaml.dump(self.config, default_flow_style=False, indent=2)
            else:
                return json.dumps(self.config, indent=2)


# Global configuration manager instance
_global_config_manager = None


def get_config_manager() -> ConfigurationManager:
    """Get the global configuration manager instance"""
    global _global_config_manager
    if _global_config_manager is None:
        _global_config_manager = ConfigurationManager()
    return _global_config_manager


def get_config(path: str, default: Any = None) -> Any:
    """Convenience function to get configuration value"""
    return get_config_manager().get(path, default)


def set_config(path: str, value: Any, source: str = "api") -> bool:
    """Convenience function to set configuration value"""
    return get_config_manager().set(path, value, source)


# Alias for backward compatibility
ConfigManager = ConfigurationManager
