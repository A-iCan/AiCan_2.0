#!/usr/bin/env python3
"""
AiCan Terminal Automation Framework - Main Entry Point
====================================================

Enterprise-grade modular terminal automation framework for macOS with
CI/CD integration, plugin architecture, and comprehensive security features.
"""

import argparse
import asyncio
import logging
import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional

# Add framework to Python path
framework_dir = Path(__file__).parent / "framework"
sys.path.insert(0, str(framework_dir.parent))

from framework import (
    FRAMEWORK_SCHEMA,
    CommandDiscovery,
    CommandLineInterface,
    ConfigurationFactory,
    FrameworkCore,
    HelpCommand,
    InMemoryCacheProvider,
    InMemoryEventBus,
    InMemoryPerformanceMonitor,
    PluginLoader,
    PluginManager,
    SpinnerProgressIndicator,
    StatusCommand,
    TaskEngine,
)
from framework.interfaces import SecurityLevel
from framework.utils import TaskContextBuilder


class AiCanFramework:
    """
    Main framework application class.
    Orchestrates all components and provides unified entry point.
    """

    def __init__(self, config_path: Optional[str] = None):
        self._config_path = config_path
        self._framework_core: Optional[FrameworkCore] = None
        self._cli: Optional[CommandLineInterface] = None
        self._logger = self._setup_logging()

    async def initialize(self) -> None:
        """Initialize the framework with all components."""
        try:
            self._logger.info("Initializing AiCan Terminal Automation Framework")

            # Initialize configuration
            config_manager = ConfigurationFactory.create_with_schema(FRAMEWORK_SCHEMA)

            # Load configuration
            if self._config_path and os.path.exists(self._config_path):
                config_manager.load(self._config_path)
            else:
                # Load default configuration
                self._load_default_config(config_manager)

            # Validate configuration
            if not config_manager.validate(config_manager.get_all()):
                raise ValueError("Configuration validation failed")

            # Initialize core components with dependency injection
            event_bus = InMemoryEventBus()
            performance_monitor = InMemoryPerformanceMonitor()
            cache_provider = InMemoryCacheProvider()

            # Initialize security provider (simplified for demo)
            security_provider = SimpleSecurityProvider()

            # Initialize plugin loader
            plugin_loader = PluginLoader()

            # Create framework core
            self._framework_core = FrameworkCore(
                config_provider=config_manager,
                security_provider=security_provider,
                plugin_loader=plugin_loader,
                event_bus=event_bus,
                performance_monitor=performance_monitor,
                cache_provider=cache_provider,
            )

            # Initialize framework
            await self._framework_core.initialize()

            # Setup CLI
            self._setup_cli()

            self._logger.info("Framework initialization completed successfully")

        except Exception as e:
            self._logger.error(f"Framework initialization failed: {e}")
            raise

    def run(self, args: Optional[list] = None) -> int:
        """Run the framework with provided arguments."""
        if not self._cli:
            print(
                "Framework not initialized. Call initialize() first.", file=sys.stderr
            )
            return 1

        return self._cli.run(args)

    async def shutdown(self) -> None:
        """Gracefully shutdown the framework."""
        if self._framework_core:
            await self._framework_core.shutdown()

        self._logger.info("Framework shutdown completed")

    def _setup_logging(self) -> logging.Logger:
        """Setup logging configuration."""
        log_level = os.environ.get("AICAN_LOG_LEVEL", "INFO").upper()

        logging.basicConfig(
            level=getattr(logging, log_level),
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        return logging.getLogger(__name__)

    def _load_default_config(self, config_manager) -> None:
        """Load default framework configuration."""
        default_config = {
            "framework": {
                "name": "aican",
                "version": "1.0.0",
                "environment": os.environ.get("AICAN_ENV", "development"),
            },
            "plugins": {
                "directories": [
                    str(Path(__file__).parent / "framework" / "plugins"),
                    str(Path.home() / ".aican" / "plugins"),
                    "/usr/local/lib/aican/plugins",
                ],
                "enabled": ["shell_command", "git_operations"],
            },
            "security": {
                "provider": "simple",
                "rbac_enabled": True,
                "audit_logging": True,
            },
            "performance": {"cache_ttl": 300, "max_workers": 10, "timeout": 30},
            "logging": {
                "level": "INFO",
                "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                "handlers": ["console"],
            },
            "homebrew": {
                "formulas": {
                    "aican": {
                        "homepage": "https://github.com/aican/framework",
                        "description": "AiCan Terminal Automation Framework",
                        "license": "MIT",
                        "dependencies": ["python@3.11"],
                        "build_dependencies": [],
                        "test_dependencies": ["pytest"],
                    }
                },
                "repository_url": "https://github.com/aican/homebrew-tap",
            },
        }

        # Convert to YAML string for loading
        import yaml

        config_yaml = yaml.dump(default_config)
        config_manager.load(config_yaml)

    def _setup_cli(self) -> None:
        """Setup command-line interface."""
        # Initialize CLI components
        command_discovery = CommandDiscovery()
        progress_indicator = SpinnerProgressIndicator()

        # Register built-in commands
        command_discovery.register_command(HelpCommand(self._framework_core))
        command_discovery.register_command(StatusCommand(self._framework_core))

        # Create CLI
        self._cli = CommandLineInterface(
            framework=self._framework_core,
            command_discovery=command_discovery,
            progress_indicator=progress_indicator,
        )

        # Register commands from plugins directory
        plugin_commands_dir = Path(__file__).parent / "framework" / "commands"
        if plugin_commands_dir.exists():
            self._cli.register_commands(str(plugin_commands_dir))


class SimpleSecurityProvider:
    """
    Simplified security provider for demonstration.
    In production, this would integrate with enterprise authentication systems.
    """

    def __init__(self):
        self._logger = logging.getLogger(__name__)

    def authenticate(self, credentials: Dict[str, Any]) -> bool:
        """Authenticate user with provided credentials."""
        # For demo, always authenticate successfully
        # In production, integrate with LDAP, OAuth, etc.
        return True

    def authorize(self, user_id: str, resource: str, action: str) -> bool:
        """Authorize user action on resource."""
        # For demo, allow all actions
        # In production, implement RBAC
        self._logger.debug(f"Authorization check: {user_id} -> {action} on {resource}")
        return True

    def get_security_level(self, user_id: str) -> SecurityLevel:
        """Get user's security clearance level."""
        # For demo, return INTERNAL level
        return SecurityLevel.INTERNAL

    def audit_log(self, user_id: str, action: str, resource: str) -> None:
        """Log security event for auditing."""
        self._logger.info(f"AUDIT: {user_id} performed {action} on {resource}")


def create_sample_config() -> None:
    """Create sample configuration file."""
    config_dir = Path.home() / ".aican"
    config_dir.mkdir(exist_ok=True)

    config_file = config_dir / "config.yaml"

    if config_file.exists():
        print(f"Configuration file already exists: {config_file}")
        return

    sample_config = """
# AiCan Framework Configuration
framework:
  name: aican
  version: 1.0.0
  environment: development

plugins:
  directories:
    - ~/.aican/plugins
    - /usr/local/lib/aican/plugins
  enabled:
    - shell_command
    - git_operations

security:
  provider: simple
  rbac_enabled: true
  audit_logging: true

performance:
  cache_ttl: 300
  max_workers: 10
  timeout: 30

logging:
  level: INFO
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  handlers:
    - console

homebrew:
  formulas:
    aican:
      homepage: https://github.com/aican/framework
      description: AiCan Terminal Automation Framework
      license: MIT
      dependencies:
        - python@3.11
      build_dependencies: []
      test_dependencies:
        - pytest
  repository_url: https://github.com/aican/homebrew-tap
""".strip()

    config_file.write_text(sample_config)
    print(f"Sample configuration created: {config_file}")


async def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        prog="aican",
        description="AiCan Terminal Automation Framework",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  aican status                    # Show framework status
  aican --config custom.yaml     # Use custom configuration
  aican init                      # Create sample configuration

For more information, visit: https://github.com/aican/framework
        """,
    )

    parser.add_argument("--config", "-c", type=str, help="Configuration file path")

    parser.add_argument(
        "--init", action="store_true", help="Create sample configuration file"
    )

    parser.add_argument("--version", action="version", version="aican 1.0.0")

    # Parse known args to allow for sub-commands
    args, remaining = parser.parse_known_args()

    # Handle special commands
    if args.init:
        create_sample_config()
        return 0

    # Initialize framework
    framework = AiCanFramework(config_path=args.config)

    try:
        await framework.initialize()

        # Run with remaining arguments
        if remaining:
            return framework.run(remaining)
        else:
            return framework.run()

    except KeyboardInterrupt:
        print("\nShutdown requested by user")
        return 0
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    finally:
        await framework.shutdown()


if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\nInterrupted by user")
        sys.exit(130)
