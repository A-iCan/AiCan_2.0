"""
AiCan Terminal Automation Framework
==================================

A modular, enterprise-grade CI/CD terminal automation framework for macOS.
Built with SOLID principles, plugin architecture, and comprehensive enterprise features.

Key Features:
- Modular plugin-based architecture
- YAML configuration with validation
- GitHub Actions integration
- Homebrew distribution
- Enterprise security and RBAC
- Performance optimization and monitoring
"""

__version__ = "1.0.0"
__author__ = "AiCan Development Team"
__email__ = "dev@aican.com"

from .cli import CommandDiscovery, CommandLineInterface
from .config import ConfigurationManager, SchemaValidator
from .core import FrameworkCore, PluginManager, TaskEngine
from .interfaces import IConfiguration, IPlugin, ISecurityProvider, ITaskRunner
from .plugins import BasePlugin, PluginLoader, PluginRegistry

__all__ = [
    # Core Framework
    "FrameworkCore",
    "TaskEngine",
    "PluginManager",
    # Interfaces
    "IPlugin",
    "ITaskRunner",
    "IConfiguration",
    "ISecurityProvider",
    # Configuration
    "ConfigurationManager",
    "SchemaValidator",
    # CLI
    "CommandLineInterface",
    "CommandDiscovery",
    # Plugins
    "BasePlugin",
    "PluginLoader",
    "PluginRegistry",
]
