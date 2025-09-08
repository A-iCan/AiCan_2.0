"""
CLI Interface Implementation - SOLID Principles
==============================================

Intuitive command-line interface with command discovery, help system,
interactive mode, and progress indicators following enterprise standards.
"""

import argparse
import asyncio
import json
import logging
import os
import shlex
import subprocess
import sys
import time
from abc import ABC, abstractmethod
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Union

from .core import FrameworkCore
from .interfaces import (
    IConfiguration,
    IPlugin,
    ITaskRunner,
    SecurityLevel,
    TaskContext,
    TaskResult,
    TaskStatus,
)


@dataclass
class CommandInfo:
    """Command metadata information."""

    name: str
    description: str
    usage: str
    examples: List[str]
    category: str = "general"
    aliases: List[str] = field(default_factory=list)
    deprecated: bool = False
    security_level: SecurityLevel = SecurityLevel.PUBLIC


@dataclass
class CommandResult:
    """Command execution result."""

    success: bool
    output: Optional[str] = None
    error: Optional[str] = None
    exit_code: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)


class ICommand(ABC):
    """Interface for CLI commands - Single Responsibility."""

    @abstractmethod
    def get_info(self) -> CommandInfo:
        """Return command information."""
        pass

    @abstractmethod
    async def execute(
        self, args: argparse.Namespace, context: Dict[str, Any]
    ) -> CommandResult:
        """Execute command with arguments."""
        pass

    @abstractmethod
    def configure_parser(self, parser: argparse.ArgumentParser) -> None:
        """Configure argument parser for command."""
        pass


class ICommandDiscovery(ABC):
    """Interface for command discovery - Single Responsibility."""

    @abstractmethod
    def discover_commands(self, directory: str) -> List[ICommand]:
        """Discover commands in directory."""
        pass

    @abstractmethod
    def register_command(self, command: ICommand) -> None:
        """Register command manually."""
        pass


class IProgressIndicator(ABC):
    """Interface for progress indication - Single Responsibility."""

    @abstractmethod
    def start(self, message: str) -> str:
        """Start progress indication."""
        pass

    @abstractmethod
    def update(self, progress_id: str, message: str, progress: float) -> None:
        """Update progress indication."""
        pass

    @abstractmethod
    def complete(self, progress_id: str, message: str) -> None:
        """Complete progress indication."""
        pass


class BaseCommand(ABC):
    """Base command implementation with common functionality."""

    def __init__(self, framework: Optional[FrameworkCore] = None):
        self._framework = framework
        self._logger = logging.getLogger(
            f"{self.__class__.__module__}.{self.__class__.__name__}"
        )

    @abstractmethod
    def get_info(self) -> CommandInfo:
        """Return command information - must be implemented."""
        pass

    @abstractmethod
    async def execute(
        self, args: argparse.Namespace, context: Dict[str, Any]
    ) -> CommandResult:
        """Execute command - must be implemented."""
        pass

    def configure_parser(self, parser: argparse.ArgumentParser) -> None:
        """Configure argument parser - can be overridden."""
        pass

    def _validate_security(
        self, required_level: SecurityLevel, context: Dict[str, Any]
    ) -> bool:
        """Validate security requirements."""
        if not self._framework:
            return True

        user_level = context.get("security_level", SecurityLevel.PUBLIC)
        return user_level.value >= required_level.value


class CommandDiscovery(ICommandDiscovery):
    """Command discovery system for automatic command registration."""

    def __init__(self):
        self._commands: Dict[str, ICommand] = {}
        self._aliases: Dict[str, str] = {}
        self._logger = logging.getLogger(__name__)

    def discover_commands(self, directory: str) -> List[ICommand]:
        """Discover commands in directory."""
        commands = []
        command_dir = Path(directory)

        if not command_dir.exists():
            self._logger.warning(f"Command directory not found: {directory}")
            return commands

        # Look for Python command files
        for py_file in command_dir.glob("*_command.py"):
            try:
                command = self._load_command_from_file(str(py_file))
                if command:
                    commands.append(command)
                    self.register_command(command)
            except Exception as e:
                self._logger.error(f"Failed to load command from {py_file}: {e}")

        return commands

    def register_command(self, command: ICommand) -> None:
        """Register command manually."""
        info = command.get_info()
        self._commands[info.name] = command

        # Register aliases
        for alias in info.aliases:
            self._aliases[alias] = info.name

        self._logger.info(f"Command registered: {info.name}")

    def get_command(self, name: str) -> Optional[ICommand]:
        """Get command by name or alias."""
        # Check direct name
        if name in self._commands:
            return self._commands[name]

        # Check aliases
        if name in self._aliases:
            return self._commands[self._aliases[name]]

        return None

    def list_commands(self, category: Optional[str] = None) -> List[CommandInfo]:
        """List all commands, optionally filtered by category."""
        commands_info = []

        for command in self._commands.values():
            info = command.get_info()
            if category is None or info.category == category:
                commands_info.append(info)

        return sorted(commands_info, key=lambda x: x.name)

    def get_categories(self) -> List[str]:
        """Get all command categories."""
        categories = set()
        for command in self._commands.values():
            info = command.get_info()
            categories.add(info.category)

        return sorted(list(categories))

    def _load_command_from_file(self, file_path: str) -> Optional[ICommand]:
        """Load command from Python file."""
        import importlib.util
        import inspect

        try:
            # Load module
            spec = importlib.util.spec_from_file_location("command_module", file_path)
            if spec is None or spec.loader is None:
                return None

            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            # Find command class
            for name, obj in inspect.getmembers(module, inspect.isclass):
                if issubclass(obj, ICommand) and obj != ICommand and obj != BaseCommand:
                    return obj()

        except Exception as e:
            self._logger.error(f"Error loading command from {file_path}: {e}")

        return None


class SpinnerProgressIndicator(IProgressIndicator):
    """Spinner-based progress indicator for terminal."""

    def __init__(self):
        self._active_progress: Dict[str, Dict[str, Any]] = {}
        self._executor = ThreadPoolExecutor(max_workers=5)

    def start(self, message: str) -> str:
        """Start progress indication."""
        import uuid

        progress_id = str(uuid.uuid4())

        self._active_progress[progress_id] = {
            "message": message,
            "start_time": time.time(),
            "spinner": self._create_spinner(),
        }

        # Start spinner in background thread
        future = self._executor.submit(self._spin, progress_id)
        self._active_progress[progress_id]["future"] = future

        return progress_id

    def update(self, progress_id: str, message: str, progress: float) -> None:
        """Update progress indication."""
        if progress_id in self._active_progress:
            self._active_progress[progress_id]["message"] = message
            self._active_progress[progress_id]["progress"] = progress

    def complete(self, progress_id: str, message: str) -> None:
        """Complete progress indication."""
        if progress_id in self._active_progress:
            # Stop spinner
            future = self._active_progress[progress_id].get("future")
            if future:
                future.cancel()

            # Clear spinner and show completion
            sys.stdout.write("\r" + " " * 80 + "\r")
            sys.stdout.write(f"✓ {message}\n")
            sys.stdout.flush()

            del self._active_progress[progress_id]

    def _create_spinner(self) -> List[str]:
        """Create spinner characters."""
        return ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]

    def _spin(self, progress_id: str) -> None:
        """Spinner animation loop."""
        try:
            while progress_id in self._active_progress:
                progress_data = self._active_progress[progress_id]
                spinner = progress_data["spinner"]
                message = progress_data["message"]

                for char in spinner:
                    if progress_id not in self._active_progress:
                        return

                    sys.stdout.write(f"\r{char} {message}")
                    sys.stdout.flush()
                    time.sleep(0.1)

        except Exception:
            # Silently handle cancellation
            pass


class CommandLineInterface:
    """
    Main CLI interface implementation.
    Orchestrates command discovery, parsing, and execution.
    """

    def __init__(
        self,
        framework: FrameworkCore,
        command_discovery: ICommandDiscovery,
        progress_indicator: IProgressIndicator,
    ):
        # Dependency injection
        self._framework = framework
        self._command_discovery = command_discovery
        self._progress_indicator = progress_indicator

        self._parser = argparse.ArgumentParser(
            prog="aican",
            description="AiCan Terminal Automation Framework",
            formatter_class=argparse.RawDescriptionHelpFormatter,
        )

        self._logger = logging.getLogger(__name__)
        self._setup_global_args()
        self._interactive_mode = False

    def run(self, args: Optional[List[str]] = None) -> int:
        """Run CLI with provided arguments."""
        try:
            # Parse arguments
            if args is None:
                args = sys.argv[1:]

            # Handle empty args (interactive mode)
            if not args:
                return asyncio.run(self._run_interactive())

            # Parse and execute command
            return asyncio.run(self._run_command(args))

        except KeyboardInterrupt:
            print("\n\nOperation cancelled by user")
            return 130
        except Exception as e:
            self._logger.error(f"CLI execution failed: {e}")
            print(f"Error: {e}", file=sys.stderr)
            return 1

    async def _run_command(self, args: List[str]) -> int:
        """Run single command."""
        try:
            # Special handling for help
            if args and args[0] in ["help", "--help", "-h"]:
                self._show_help(args[1:] if len(args) > 1 else [])
                return 0

            # Special handling for command listing
            if args and args[0] == "list":
                self._list_commands()
                return 0

            # Parse arguments
            parsed_args = self._parser.parse_args(args)

            # Initialize framework if needed
            if not self._framework._is_initialized:
                progress_id = self._progress_indicator.start(
                    "Initializing framework..."
                )
                await self._framework.initialize()
                self._progress_indicator.complete(progress_id, "Framework initialized")

            # Find and execute command
            command_name = getattr(parsed_args, "command", None)
            if not command_name:
                self._parser.print_help()
                return 1

            command = self._command_discovery.get_command(command_name)
            if not command:
                print(f"Unknown command: {command_name}", file=sys.stderr)
                return 1

            # Execute command
            context = {
                "framework": self._framework,
                "security_level": SecurityLevel.INTERNAL,  # TODO: Get from auth
                "user_id": os.environ.get("USER", "unknown"),
            }

            result = await command.execute(parsed_args, context)

            if result.output:
                print(result.output)

            if result.error:
                print(result.error, file=sys.stderr)

            return result.exit_code

        except Exception as e:
            self._logger.error(f"Command execution failed: {e}")
            print(f"Error executing command: {e}", file=sys.stderr)
            return 1

    async def _run_interactive(self) -> int:
        """Run in interactive mode."""
        print("AiCan Interactive Mode")
        print("Type 'help' for commands, 'exit' to quit")
        print()

        self._interactive_mode = True

        # Initialize framework
        progress_id = self._progress_indicator.start("Initializing framework...")
        await self._framework.initialize()
        self._progress_indicator.complete(progress_id, "Framework ready")

        while True:
            try:
                # Get user input
                command_line = input("aican> ").strip()

                if not command_line:
                    continue

                if command_line.lower() in ["exit", "quit"]:
                    print("Goodbye!")
                    break

                # Parse and execute command
                args = shlex.split(command_line)
                exit_code = await self._run_command(args)

                if exit_code != 0:
                    print(f"Command failed with exit code: {exit_code}")

            except EOFError:
                print("\nGoodbye!")
                break
            except KeyboardInterrupt:
                print("\nUse 'exit' to quit")
                continue
            except Exception as e:
                print(f"Error: {e}", file=sys.stderr)

        return 0

    def _setup_global_args(self) -> None:
        """Setup global CLI arguments."""
        self._parser.add_argument("--version", action="version", version="aican 1.0.0")

        self._parser.add_argument(
            "--verbose", "-v", action="store_true", help="Enable verbose output"
        )

        self._parser.add_argument(
            "--config", "-c", type=str, help="Configuration file path"
        )

        self._parser.add_argument(
            "--profile", type=str, help="Configuration profile to use"
        )

        # Add subparsers for commands
        self._subparsers = self._parser.add_subparsers(
            dest="command",
            title="Available Commands",
            description='Use "aican <command> --help" for command-specific help',
        )

    def register_commands(self, commands_dir: str) -> None:
        """Register commands from directory."""
        # Discover and register commands
        commands = self._command_discovery.discover_commands(commands_dir)

        # Add commands to CLI parser
        for command in commands:
            info = command.get_info()

            # Create subparser for command
            cmd_parser = self._subparsers.add_parser(
                info.name,
                help=info.description,
                aliases=info.aliases,
                formatter_class=argparse.RawDescriptionHelpFormatter,
            )

            # Let command configure its parser
            command.configure_parser(cmd_parser)

    def _show_help(self, args: List[str]) -> None:
        """Show help information."""
        if not args:
            # General help
            self._parser.print_help()
            print("\nAvailable command categories:")
            for category in self._command_discovery.get_categories():
                print(f"  {category}")
            print("\nUse 'aican help <command>' for command-specific help")
        else:
            # Command-specific help
            command_name = args[0]
            command = self._command_discovery.get_command(command_name)

            if command:
                info = command.get_info()
                print(f"Command: {info.name}")
                print(f"Description: {info.description}")
                print(f"Usage: {info.usage}")

                if info.aliases:
                    print(f"Aliases: {', '.join(info.aliases)}")

                if info.examples:
                    print("Examples:")
                    for example in info.examples:
                        print(f"  {example}")
            else:
                print(f"Unknown command: {command_name}", file=sys.stderr)

    def _list_commands(self) -> None:
        """List all available commands."""
        categories = self._command_discovery.get_categories()

        for category in categories:
            commands = self._command_discovery.list_commands(category)
            if commands:
                print(f"\n{category.title()} Commands:")
                for cmd_info in commands:
                    status = " (deprecated)" if cmd_info.deprecated else ""
                    print(f"  {cmd_info.name:<20} {cmd_info.description}{status}")


# Built-in Commands


class HelpCommand(BaseCommand):
    """Built-in help command."""

    def get_info(self) -> CommandInfo:
        return CommandInfo(
            name="help",
            description="Show help information",
            usage="aican help [command]",
            examples=["aican help", "aican help deploy", "aican help list"],
            category="core",
            aliases=["h"],
        )

    def configure_parser(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("topic", nargs="?", help="Help topic or command name")

    async def execute(
        self, args: argparse.Namespace, context: Dict[str, Any]
    ) -> CommandResult:
        # This is handled by the main CLI interface
        return CommandResult(success=True, output="Help displayed")


class StatusCommand(BaseCommand):
    """Built-in status command."""

    def get_info(self) -> CommandInfo:
        return CommandInfo(
            name="status",
            description="Show framework status",
            usage="aican status",
            examples=["aican status"],
            category="core",
        )

    async def execute(
        self, args: argparse.Namespace, context: Dict[str, Any]
    ) -> CommandResult:
        if not self._framework or not self._framework._is_initialized:
            return CommandResult(
                success=False, error="Framework not initialized", exit_code=1
            )

        # Collect status information
        status_info = {
            "framework": {
                "initialized": self._framework._is_initialized,
                "version": "1.0.0",
            },
            "plugins": [],
            "performance": {},
        }

        # Get plugin status
        if hasattr(self._framework, "_plugin_manager"):
            plugins = self._framework._plugin_manager.list_plugins()
            for plugin_info in plugins:
                status_info["plugins"].append(
                    {
                        "name": plugin_info.name,
                        "version": plugin_info.version,
                        "status": "active",
                    }
                )

        # Format output
        output = f"""Framework Status:
  Initialized: {status_info['framework']['initialized']}
  Version: {status_info['framework']['version']}

Loaded Plugins: {len(status_info['plugins'])}"""

        for plugin in status_info["plugins"]:
            output += (
                f"\n  - {plugin['name']} v{plugin['version']} ({plugin['status']})"
            )

        return CommandResult(success=True, output=output)
