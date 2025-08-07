"""
SOLID Configuration System

This module provides a configuration system that follows SOLID principles
and enables proper dependency injection setup.
"""

from typing import Dict, Any, Type, Optional, Protocol
from abc import ABC, abstractmethod
import logging
import json
from pathlib import Path

from ..di import DIContainer, register_singleton, register_transient
from ..protocols.agent_protocols import AgentInterface, EmailProcessorInterface
from ..protocols.service_protocols import HTTPHandlerInterface, HealthCheckInterface
from ..protocols.orchestration_protocols import OrchestratorInterface


class ConfigurationError(Exception):
    """Raised when configuration is invalid or missing."""

    pass


class ConfigurationProvider(Protocol):
    """Protocol for configuration providers."""

    def get_config(self, key: str, default: Any = None) -> Any:
        """Get configuration value by key."""
        ...

    def has_config(self, key: str) -> bool:
        """Check if configuration key exists."""
        ...


class JSONConfigurationProvider:
    """JSON-based configuration provider."""

    def __init__(self, config_path: Path):
        self._config_path = config_path
        self._config: Dict[str, Any] = {}
        self._load_config()

    def get_config(self, key: str, default: Any = None) -> Any:
        """Get configuration value by key with dot notation support."""
        keys = key.split(".")
        value = self._config

        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default

    def has_config(self, key: str) -> bool:
        """Check if configuration key exists."""
        return self.get_config(key) is not None

    def _load_config(self) -> None:
        """Load configuration from JSON file."""
        try:
            if self._config_path.exists():
                with open(self._config_path, "r") as f:
                    self._config = json.load(f)
            else:
                self._config = self._get_default_config()
                self._save_default_config()
        except Exception as e:
            raise ConfigurationError(f"Failed to load configuration: {e}")

    def _save_default_config(self) -> None:
        """Save default configuration to file."""
        try:
            self._config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self._config_path, "w") as f:
                json.dump(self._config, f, indent=2)
        except Exception as e:
            logging.warning(f"Failed to save default configuration: {e}")

    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration."""
        return {
            "agents": {
                "email": {
                    "enabled": True,
                    "implementation": "aican.email.solid_services.SOLIDEmailProcessor",
                    "config": {
                        "analyzer_config": {},
                        "security_config": {"threat_patterns_file": "config/threat_patterns.json"},
                    },
                }
            },
            "services": {
                "karaoke": {
                    "enabled": True,
                    "implementation": "aican.karaoke.solid_server.SOLIDKaraokeServer",
                    "config": {"port": 8887, "processing_dir": "/tmp/karaoke_processing"},
                },
                "http": {
                    "enabled": True,
                    "handlers": [
                        {
                            "type": "karaoke_page",
                            "implementation": "aican.karaoke.solid_handlers.KaraokePageHandler",
                        },
                        {
                            "type": "health_check",
                            "implementation": "aican.karaoke.solid_handlers.HealthCheckHandler",
                        },
                    ],
                },
            },
            "orchestration": {
                "main_orchestrator": {
                    "implementation": "aican.orchestrator.core.AiCanOrchestrator",
                    "config": {"max_agents": 10, "error_handling": "default"},
                }
            },
            "logging": {
                "level": "INFO",
                "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            },
        }


class SOLIDDependencyConfigurator:
    """Configures dependency injection following SOLID principles."""

    def __init__(self, config_provider: ConfigurationProvider, container: DIContainer):
        self._config = config_provider
        self._container = container
        self._logger = logging.getLogger(__name__)

    def configure_all(self) -> None:
        """Configure all dependencies from configuration."""
        self._configure_logging()
        self._configure_agents()
        self._configure_services()
        self._configure_orchestration()

        self._logger.info("SOLID dependency configuration completed")

    def _configure_logging(self) -> None:
        """Configure logging system."""
        log_level = self._config.get_config("logging.level", "INFO")
        log_format = self._config.get_config(
            "logging.format", "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )

        logging.basicConfig(level=getattr(logging, log_level), format=log_format)
        self._logger.info("Logging configured")

    def _configure_agents(self) -> None:
        """Configure agent dependencies."""
        agents_config = self._config.get_config("agents", {})

        for agent_name, agent_config in agents_config.items():
            if not agent_config.get("enabled", False):
                continue

            try:
                implementation_path = agent_config["implementation"]
                agent_class = self._resolve_class(implementation_path)

                # Register agent with specific configuration
                if agent_name == "email":
                    self._configure_email_agent(agent_class, agent_config.get("config", {}))
                else:
                    self._container.register_singleton(AgentInterface, agent_class)

                self._logger.info(f"Configured agent: {agent_name}")

            except Exception as e:
                self._logger.error(f"Failed to configure agent {agent_name}: {e}")

    def _configure_email_agent(self, agent_class: Type, config: Dict[str, Any]) -> None:
        """Configure email agent with its dependencies."""
        # Import here to avoid circular dependencies
        from ..email.solid_services import (
            EmailAnalyzer,
            EmailCategorizer,
            EmailResponseGenerator,
            EmailSecurityScanner,
            SOLIDEmailProcessor,
        )

        # Register individual email services
        self._container.register_singleton(EmailAnalyzer, EmailAnalyzer)
        self._container.register_singleton(EmailSecurityScanner, EmailSecurityScanner)
        self._container.register_singleton(EmailResponseGenerator, EmailResponseGenerator)

        # Register composite email processor
        self._container.register_singleton(EmailProcessorInterface, SOLIDEmailProcessor)

        self._logger.info("Email agent dependencies configured")

    def _configure_services(self) -> None:
        """Configure service dependencies."""
        services_config = self._config.get_config("services", {})

        for service_name, service_config in services_config.items():
            if not service_config.get("enabled", False):
                continue

            try:
                if service_name == "karaoke":
                    self._configure_karaoke_service(service_config)
                elif service_name == "http":
                    self._configure_http_handlers(service_config)
                else:
                    self._logger.warning(f"Unknown service: {service_name}")

            except Exception as e:
                self._logger.error(f"Failed to configure service {service_name}: {e}")

    def _configure_karaoke_service(self, config: Dict[str, Any]) -> None:
        """Configure karaoke service dependencies."""
        from ..karaoke.solid_handlers import SongRepository, KaraokeHealthChecker
        from ..karaoke.solid_server import SOLIDKaraokeServer

        # Register karaoke dependencies
        self._container.register_singleton(SongRepository, SongRepository)
        self._container.register_singleton(HealthCheckInterface, KaraokeHealthChecker)

        self._logger.info("Karaoke service dependencies configured")

    def _configure_http_handlers(self, config: Dict[str, Any]) -> None:
        """Configure HTTP handler dependencies."""
        handlers_config = config.get("handlers", [])

        for handler_config in handlers_config:
            handler_type = handler_config["type"]
            implementation_path = handler_config["implementation"]

            try:
                handler_class = self._resolve_class(implementation_path)
                self._container.register_transient(HTTPHandlerInterface, handler_class)
                self._logger.info(f"Configured HTTP handler: {handler_type}")

            except Exception as e:
                self._logger.error(f"Failed to configure HTTP handler {handler_type}: {e}")

    def _configure_orchestration(self) -> None:
        """Configure orchestration dependencies."""
        orchestration_config = self._config.get_config("orchestration", {})

        main_orchestrator_config = orchestration_config.get("main_orchestrator", {})
        if main_orchestrator_config:
            try:
                implementation_path = main_orchestrator_config["implementation"]
                orchestrator_class = self._resolve_class(implementation_path)

                self._container.register_singleton(OrchestratorInterface, orchestrator_class)
                self._logger.info("Main orchestrator configured")

            except Exception as e:
                self._logger.error(f"Failed to configure main orchestrator: {e}")

    def _resolve_class(self, class_path: str) -> Type:
        """Resolve class from string path."""
        try:
            module_path, class_name = class_path.rsplit(".", 1)
            module = __import__(module_path, fromlist=[class_name])
            return getattr(module, class_name)
        except Exception as e:
            raise ConfigurationError(f"Failed to resolve class {class_path}: {e}")


class SOLIDConfigurationManager:
    """Main configuration manager for SOLID compliance."""

    def __init__(self, config_path: Optional[Path] = None):
        self._config_path = config_path or Path("config/aican_config.json")
        self._config_provider = JSONConfigurationProvider(self._config_path)
        self._container = DIContainer()
        self._configurator = SOLIDDependencyConfigurator(self._config_provider, self._container)
        self._initialized = False

    def initialize(self) -> None:
        """Initialize the configuration system."""
        if self._initialized:
            return

        try:
            self._configurator.configure_all()
            self._initialized = True
            logging.info("SOLID configuration system initialized")

        except Exception as e:
            raise ConfigurationError(f"Configuration initialization failed: {e}")

    def get_container(self) -> DIContainer:
        """Get the configured dependency injection container."""
        if not self._initialized:
            self.initialize()
        return self._container

    def get_config(self, key: str, default: Any = None) -> Any:
        """Get configuration value."""
        return self._config_provider.get_config(key, default)

    def is_initialized(self) -> bool:
        """Check if configuration is initialized."""
        return self._initialized


# Global configuration manager instance
_config_manager: Optional[SOLIDConfigurationManager] = None


def get_config_manager(config_path: Optional[Path] = None) -> SOLIDConfigurationManager:
    """Get the global configuration manager."""
    global _config_manager
    if _config_manager is None:
        _config_manager = SOLIDConfigurationManager(config_path)
    return _config_manager


def initialize_solid_system(config_path: Optional[Path] = None) -> DIContainer:
    """
    Initialize the SOLID-compliant AiCan system.

    Returns the configured dependency injection container.
    """
    config_manager = get_config_manager(config_path)
    config_manager.initialize()
    return config_manager.get_container()
