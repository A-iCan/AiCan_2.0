#!/usr/bin/env python3
"""
Enhanced Shell Integration for AiCan 2.0

Provides improved command detection, shell environment awareness,
and intelligent command parsing to enhance the tool execution system.
"""

import asyncio
import json
import logging
import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from enum import Enum, auto
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple, Union


class ShellType(Enum):
    """Detected shell types"""

    BASH = "bash"
    ZSH = "zsh"
    FISH = "fish"
    POWERSHELL = "powershell"
    CMD = "cmd"
    SH = "sh"
    UNKNOWN = "unknown"


class CommandType(Enum):
    """Types of commands detected"""

    BUILTIN = auto()
    EXECUTABLE = auto()
    ALIAS = auto()
    FUNCTION = auto()
    SCRIPT = auto()
    NOT_FOUND = auto()


@dataclass
class CommandInfo:
    """Information about a detected command"""

    name: str
    command_type: CommandType
    path: Optional[str] = None
    description: Optional[str] = None
    available: bool = False
    security_level: Optional[str] = None
    requires_approval: bool = False
    aliases: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    flags: Dict[str, str] = field(default_factory=dict)
    examples: List[str] = field(default_factory=list)


@dataclass
class ShellEnvironment:
    """Information about the shell environment"""

    shell_type: ShellType
    shell_path: str
    shell_version: Optional[str] = None
    environment_vars: Dict[str, str] = field(default_factory=dict)
    path_dirs: List[str] = field(default_factory=list)
    available_commands: Dict[str, CommandInfo] = field(default_factory=dict)
    aliases: Dict[str, str] = field(default_factory=dict)
    functions: Set[str] = field(default_factory=set)
    builtins: Set[str] = field(default_factory=set)


class EnhancedCommandDetector:
    """Enhanced command detection with shell integration"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.shell_env: Optional[ShellEnvironment] = None

        # Enhanced command classifications
        self.builtin_commands = {
            # Bash/sh builtins
            "bash": {
                "cd",
                "pwd",
                "echo",
                "export",
                "set",
                "unset",
                "alias",
                "history",
                "jobs",
                "fg",
                "bg",
                "type",
                "which",
                "command",
                "builtin",
                "source",
                ".",
                "exec",
                "eval",
                "test",
                "[",
                "true",
                "false",
                ":",
                "exit",
                "return",
                "break",
                "continue",
                "shift",
                "getopts",
                "read",
                "printf",
                "declare",
                "local",
                "readonly",
                "typeset",
                "let",
                "times",
                "trap",
                "wait",
                "kill",
                "suspend",
                "disown",
                "help",
                "bind",
                "complete",
                "compgen",
                "dirs",
                "popd",
                "pushd",
                "shopt",
                "umask",
                "ulimit",
            },
            # PowerShell cmdlets
            "powershell": {
                "Get-Command",
                "Get-Help",
                "Get-Location",
                "Set-Location",
                "Get-ChildItem",
                "New-Item",
                "Remove-Item",
                "Copy-Item",
                "Move-Item",
                "Get-Content",
                "Set-Content",
                "Add-Content",
                "Clear-Content",
                "Get-Process",
                "Start-Process",
                "Stop-Process",
                "Get-Service",
                "Start-Service",
                "Stop-Service",
                "Restart-Service",
                "Get-Module",
                "Import-Module",
                "Export-Module",
                "Get-Variable",
                "Set-Variable",
                "New-Variable",
                "Remove-Variable",
                "Write-Host",
                "Write-Output",
            },
            # Windows CMD
            "cmd": {
                "cd",
                "dir",
                "copy",
                "move",
                "del",
                "md",
                "rd",
                "type",
                "echo",
                "set",
                "path",
                "cls",
                "exit",
                "help",
                "vol",
                "ver",
                "date",
                "time",
                "title",
                "color",
                "prompt",
                "doskey",
                "assoc",
                "ftype",
                "start",
                "call",
                "goto",
                "if",
                "for",
                "rem",
                "pause",
                "break",
            },
        }

        # Extended dangerous commands
        self.dangerous_commands = {
            # File system destructive
            "rm",
            "rmdir",
            "del",
            "rd",
            "erase",
            "format",
            "fdisk",
            "mkfs",
            "mkfs.ext4",
            "parted",
            "gparted",
            "cfdisk",
            "sfdisk",
            "wipefs",
            "dd",
            "shred",
            "srm",
            # System modification
            "sudo",
            "su",
            "doas",
            "runas",
            "chmod",
            "chown",
            "chgrp",
            "chattr",
            "setfacl",
            "passwd",
            "usermod",
            "useradd",
            "userdel",
            "groupadd",
            "groupdel",
            "mount",
            "umount",
            "swapon",
            "swapoff",
            "modprobe",
            "rmmod",
            "insmod",
            "depmod",
            # Network/remote access
            "ssh",
            "scp",
            "rsync",
            "wget",
            "curl",
            "nc",
            "netcat",
            "ncat",
            "socat",
            "telnet",
            "ftp",
            "sftp",
            "rcp",
            "scp",
            "rsh",
            "rlogin",
            # Package management (potentially dangerous)
            "apt-get",
            "yum",
            "dnf",
            "pacman",
            "zypper",
            "emerge",
            "portage",
            "brew",
            "pip",
            "npm",
            "gem",
            "cargo",
            "go",
            "composer",
            # Compilation/execution
            "gcc",
            "g++",
            "clang",
            "make",
            "cmake",
            "ninja",
            "meson",
            "python",
            "python3",
            "node",
            "ruby",
            "perl",
            "php",
            "java",
            "javac",
            "rustc",
            "dotnet",
        }

        # Safe commands that are generally okay
        self.safe_commands = {
            # File viewing/listing
            "cat",
            "less",
            "more",
            "head",
            "tail",
            "ls",
            "dir",
            "find",
            "locate",
            "which",
            "whereis",
            "type",
            "file",
            "stat",
            "du",
            "df",
            "tree",
            "pwd",
            # Text processing
            "grep",
            "egrep",
            "fgrep",
            "awk",
            "sed",
            "sort",
            "uniq",
            "wc",
            "cut",
            "tr",
            "paste",
            "join",
            "split",
            "csplit",
            "expand",
            "unexpand",
            "fold",
            "fmt",
            # Archive operations (read-only)
            "tar",
            "gzip",
            "gunzip",
            "zip",
            "unzip",
            "7z",
            "rar",
            "unrar",
            # System information
            "ps",
            "top",
            "htop",
            "uptime",
            "who",
            "w",
            "id",
            "groups",
            "whoami",
            "uname",
            "lscpu",
            "lsmem",
            "lsblk",
            "lsusb",
            "lspci",
            "dmesg",
            "journalctl",
            # Network information (read-only)
            "ping",
            "traceroute",
            "nslookup",
            "dig",
            "host",
            "ip",
            "ifconfig",
            "netstat",
            "ss",
            "arp",
            "route",
            # Version control (read operations)
            "git",
            "svn",
            "hg",
            "bzr",
        }

        # Command patterns for better detection
        self.command_patterns = {
            "pipe": re.compile(r"\|"),
            "redirect": re.compile(r"[<>]"),
            "background": re.compile(r"&\s*$"),
            "command_substitution": re.compile(r"\$\(.*?\)|`.*?`"),
            "variable_expansion": re.compile(r"\$\{.*?\}|\$\w+"),
            "glob": re.compile(r"[*?]|\[.*?\]"),
            "brace_expansion": re.compile(r"\{.*,.*\}"),
            "process_substitution": re.compile(r"<\(.*?\)|>\(.*?\)"),
            "arithmetic": re.compile(r"\$\(\(.*?\)\)"),
        }

    async def detect_shell_environment(self) -> ShellEnvironment:
        """Detect and analyze the current shell environment"""
        if self.shell_env:
            return self.shell_env

        # Detect shell type
        shell_type = await self._detect_shell_type()
        shell_path = await self._get_shell_path(shell_type)
        shell_version = await self._get_shell_version(shell_type, shell_path)

        # Get environment information
        env_vars = dict(os.environ)
        path_dirs = env_vars.get("PATH", "").split(os.pathsep)

        # Detect available commands
        available_commands = await self._scan_available_commands(path_dirs)

        # Get shell-specific information
        aliases = await self._get_aliases(shell_type)
        functions = await self._get_functions(shell_type)
        builtins = await self._get_builtins(shell_type)

        self.shell_env = ShellEnvironment(
            shell_type=shell_type,
            shell_path=shell_path,
            shell_version=shell_version,
            environment_vars=env_vars,
            path_dirs=path_dirs,
            available_commands=available_commands,
            aliases=aliases,
            functions=functions,
            builtins=builtins,
        )

        self.logger.info(f"Detected shell environment: {shell_type.value} at {shell_path}")
        return self.shell_env

    async def _detect_shell_type(self) -> ShellType:
        """Detect the current shell type"""
        # Check SHELL environment variable
        shell_env = os.environ.get("SHELL", "")

        if "bash" in shell_env:
            return ShellType.BASH
        elif "zsh" in shell_env:
            return ShellType.ZSH
        elif "fish" in shell_env:
            return ShellType.FISH
        elif "powershell" in shell_env or "pwsh" in shell_env:
            return ShellType.POWERSHELL
        elif "cmd" in shell_env or os.name == "nt":
            return ShellType.CMD
        elif "sh" in shell_env:
            return ShellType.SH

        # Try to detect by running shell commands
        try:
            # Check if we're in PowerShell
            result = await asyncio.create_subprocess_shell(
                "Get-Host", stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
            )
            if result.returncode == 0:
                return ShellType.POWERSHELL
        except:
            pass

        # Default fallback
        if os.name == "nt":
            return ShellType.CMD
        else:
            return ShellType.BASH

    async def _get_shell_path(self, shell_type: ShellType) -> str:
        """Get the path to the shell executable"""
        shell_names = {
            ShellType.BASH: "bash",
            ShellType.ZSH: "zsh",
            ShellType.FISH: "fish",
            ShellType.POWERSHELL: "pwsh",
            ShellType.CMD: "cmd",
            ShellType.SH: "sh",
        }

        shell_name = shell_names.get(shell_type, "bash")
        path = shutil.which(shell_name)
        return path or f"/bin/{shell_name}"

    async def _get_shell_version(self, shell_type: ShellType, shell_path: str) -> Optional[str]:
        """Get shell version information"""
        try:
            if shell_type == ShellType.BASH:
                result = await asyncio.create_subprocess_exec(
                    shell_path,
                    "--version",
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                stdout, _ = await result.communicate()
                if result.returncode == 0:
                    return stdout.decode().split("\n")[0]

            elif shell_type == ShellType.POWERSHELL:
                result = await asyncio.create_subprocess_exec(
                    shell_path,
                    "-Command",
                    "$PSVersionTable.PSVersion",
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                stdout, _ = await result.communicate()
                if result.returncode == 0:
                    return stdout.decode().strip()

        except Exception as e:
            self.logger.debug(f"Could not get shell version: {e}")

        return None

    async def _scan_available_commands(self, path_dirs: List[str]) -> Dict[str, CommandInfo]:
        """Scan PATH directories for available commands"""
        commands = {}

        for path_dir in path_dirs:
            if not path_dir or not os.path.isdir(path_dir):
                continue

            try:
                for entry in os.listdir(path_dir):
                    full_path = os.path.join(path_dir, entry)
                    if os.path.isfile(full_path) and os.access(full_path, os.X_OK):
                        if entry not in commands:
                            commands[entry] = CommandInfo(
                                name=entry,
                                command_type=CommandType.EXECUTABLE,
                                path=full_path,
                                available=True,
                                security_level=self._assess_command_security(entry),
                            )
            except (PermissionError, OSError):
                continue

        return commands

    async def _get_aliases(self, shell_type: ShellType) -> Dict[str, str]:
        """Get shell aliases"""
        aliases = {}

        try:
            if shell_type in [ShellType.BASH, ShellType.ZSH, ShellType.SH]:
                result = await asyncio.create_subprocess_shell(
                    "alias", stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
                )
                stdout, _ = await result.communicate()
                if result.returncode == 0:
                    for line in stdout.decode().split("\n"):
                        if "=" in line:
                            # Parse alias format: alias name='command'
                            match = re.match(r"alias\s+([^=]+)='([^']*)'", line)
                            if match:
                                aliases[match.group(1)] = match.group(2)
        except Exception as e:
            self.logger.debug(f"Could not get aliases: {e}")

        return aliases

    async def _get_functions(self, shell_type: ShellType) -> Set[str]:
        """Get shell functions"""
        functions = set()

        try:
            if shell_type in [ShellType.BASH, ShellType.ZSH]:
                result = await asyncio.create_subprocess_shell(
                    "declare -F", stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
                )
                stdout, _ = await result.communicate()
                if result.returncode == 0:
                    for line in stdout.decode().split("\n"):
                        if line.startswith("declare -f "):
                            func_name = line.split()[-1]
                            functions.add(func_name)
        except Exception as e:
            self.logger.debug(f"Could not get functions: {e}")

        return functions

    async def _get_builtins(self, shell_type: ShellType) -> Set[str]:
        """Get shell builtin commands"""
        builtins = set()

        # Use predefined builtin sets
        shell_name = shell_type.value
        if shell_name in self.builtin_commands:
            builtins.update(self.builtin_commands[shell_name])

        # Try to get actual builtins from shell
        try:
            if shell_type in [ShellType.BASH, ShellType.ZSH]:
                result = await asyncio.create_subprocess_shell(
                    "compgen -b", stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
                )
                stdout, _ = await result.communicate()
                if result.returncode == 0:
                    for line in stdout.decode().split("\n"):
                        if line.strip():
                            builtins.add(line.strip())
        except Exception as e:
            self.logger.debug(f"Could not get builtins: {e}")

        return builtins

    def _assess_command_security(self, command: str) -> str:
        """Assess the security level of a command"""
        if command in self.dangerous_commands:
            return "dangerous"
        elif command in self.safe_commands:
            return "safe"
        elif any(pattern in command for pattern in ["install", "remove", "delete", "format"]):
            return "medium_risk"
        else:
            return "low_risk"

    async def analyze_command(self, command_line: str) -> Dict[str, any]:
        """Analyze a command line for security and capabilities"""
        if not self.shell_env:
            await self.detect_shell_environment()

        # Parse the command line
        parsed = self._parse_command_line(command_line)

        # Analyze each component
        analysis = {
            "original_command": command_line,
            "parsed_commands": parsed,
            "security_assessment": self._assess_command_line_security(command_line, parsed),
            "available_commands": [],
            "missing_commands": [],
            "suggestions": [],
            "patterns": self._detect_patterns(command_line),
            "requires_approval": False,
        }

        for cmd_info in parsed:
            cmd_name = cmd_info["command"]

            # Check if command is available
            if self._is_command_available(cmd_name):
                cmd_details = self._get_command_details(cmd_name)
                analysis["available_commands"].append(cmd_details)

                if cmd_details.security_level == "dangerous":
                    analysis["requires_approval"] = True
            else:
                analysis["missing_commands"].append(cmd_name)
                suggestions = self._suggest_alternatives(cmd_name)
                if suggestions:
                    analysis["suggestions"].extend(suggestions)

        return analysis

    def _parse_command_line(self, command_line: str) -> List[Dict[str, any]]:
        """Parse a command line into individual commands"""
        commands = []

        # Split by pipes, semicolons, and && / ||
        parts = re.split(r"[|;&]|\&\&|\|\|", command_line)

        for part in parts:
            part = part.strip()
            if not part:
                continue

            # Extract command and arguments
            tokens = part.split()
            if tokens:
                commands.append({"command": tokens[0], "args": tokens[1:], "full_text": part})

        return commands

    def _assess_command_line_security(self, command_line: str, parsed_commands: List[Dict]) -> str:
        """Assess overall security level of command line"""
        has_dangerous = False
        has_medium_risk = False

        for cmd_info in parsed_commands:
            cmd_name = cmd_info["command"]
            security = self._assess_command_security(cmd_name)

            if security == "dangerous":
                has_dangerous = True
            elif security == "medium_risk":
                has_medium_risk = True

        # Check for dangerous patterns
        if self._has_dangerous_patterns(command_line):
            has_dangerous = True

        if has_dangerous:
            return "dangerous"
        elif has_medium_risk:
            return "medium_risk"
        elif any(cmd["command"] in self.safe_commands for cmd in parsed_commands):
            return "safe"
        else:
            return "low_risk"

    def _has_dangerous_patterns(self, command_line: str) -> bool:
        """Check for dangerous command patterns"""
        dangerous_patterns = [
            r"rm\s+.*-r.*/",  # Recursive remove
            r">\s*/dev/",  # Writing to device files
            r"chmod\s+777",  # Overly permissive permissions
            r"curl.*\|\s*sh",  # Pipe to shell
            r"wget.*\|\s*sh",  # Pipe to shell
            r"eval\s+\$",  # Dynamic evaluation
            r":\(\)\{.*\}",  # Fork bomb pattern
        ]

        return any(re.search(pattern, command_line) for pattern in dangerous_patterns)

    def _detect_patterns(self, command_line: str) -> List[str]:
        """Detect shell patterns in command line"""
        patterns = []

        for pattern_name, regex in self.command_patterns.items():
            if regex.search(command_line):
                patterns.append(pattern_name)

        return patterns

    def _is_command_available(self, command: str) -> bool:
        """Check if a command is available in the current environment"""
        if not self.shell_env:
            return False

        return (
            command in self.shell_env.available_commands
            or command in self.shell_env.aliases
            or command in self.shell_env.functions
            or command in self.shell_env.builtins
        )

    def _get_command_details(self, command: str) -> CommandInfo:
        """Get detailed information about a command"""
        if not self.shell_env:
            return CommandInfo(name=command, command_type=CommandType.NOT_FOUND)

        # Check available commands first
        if command in self.shell_env.available_commands:
            return self.shell_env.available_commands[command]

        # Check aliases
        if command in self.shell_env.aliases:
            return CommandInfo(
                name=command,
                command_type=CommandType.ALIAS,
                description=f"Alias for: {self.shell_env.aliases[command]}",
                available=True,
            )

        # Check functions
        if command in self.shell_env.functions:
            return CommandInfo(name=command, command_type=CommandType.FUNCTION, available=True)

        # Check builtins
        if command in self.shell_env.builtins:
            return CommandInfo(
                name=command,
                command_type=CommandType.BUILTIN,
                available=True,
                security_level="safe",
            )

        return CommandInfo(name=command, command_type=CommandType.NOT_FOUND)

    def _suggest_alternatives(self, command: str) -> List[str]:
        """Suggest alternative commands for missing ones"""
        suggestions = []

        # Common command alternatives
        alternatives = {
            "ll": ["ls -l", "dir /w"],
            "la": ["ls -la", "dir /a"],
            "cls": ["clear"],
            "clear": ["cls"],
            "dir": ["ls"],
            "ls": ["dir"],
            "type": ["cat", "more"],
            "cat": ["type", "more"],
            "cp": ["copy"],
            "copy": ["cp"],
            "mv": ["move", "ren"],
            "move": ["mv"],
            "rm": ["del", "erase"],
            "del": ["rm"],
            "mkdir": ["md"],
            "md": ["mkdir"],
            "rmdir": ["rd"],
            "rd": ["rmdir"],
        }

        if command in alternatives:
            for alt in alternatives[command]:
                alt_cmd = alt.split()[0]
                if self._is_command_available(alt_cmd):
                    suggestions.append(alt)

        # Fuzzy matching for similar commands
        if not suggestions and self.shell_env:
            for available_cmd in self.shell_env.available_commands:
                if self._are_similar(command, available_cmd):
                    suggestions.append(available_cmd)

        return suggestions[:3]  # Limit to top 3 suggestions

    def _are_similar(self, cmd1: str, cmd2: str) -> bool:
        """Check if two commands are similar (simple heuristic)"""
        if len(cmd1) < 3 or len(cmd2) < 3:
            return False

        # Check if one is substring of other
        if cmd1 in cmd2 or cmd2 in cmd1:
            return True

        # Check if they start with same letters
        if cmd1[:2] == cmd2[:2]:
            return True

        return False

    async def get_command_help(self, command: str) -> Optional[str]:
        """Get help information for a command"""
        try:
            # Try --help first
            result = await asyncio.create_subprocess_shell(
                f"{command} --help", stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await result.communicate()

            if result.returncode == 0 and stdout:
                return stdout.decode()[:1000]  # Limit output

            # Try -h
            result = await asyncio.create_subprocess_shell(
                f"{command} -h", stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await result.communicate()

            if result.returncode == 0 and stdout:
                return stdout.decode()[:1000]

            # Try man page
            result = await asyncio.create_subprocess_shell(
                f"man {command}", stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await result.communicate()

            if result.returncode == 0 and stdout:
                return stdout.decode()[:1000]

        except Exception as e:
            self.logger.debug(f"Could not get help for {command}: {e}")

        return None

    def get_environment_info(self) -> Dict[str, any]:
        """Get comprehensive environment information"""
        if not self.shell_env:
            return {"error": "Shell environment not detected"}

        return {
            "shell_type": self.shell_env.shell_type.value,
            "shell_path": self.shell_env.shell_path,
            "shell_version": self.shell_env.shell_version,
            "command_count": len(self.shell_env.available_commands),
            "alias_count": len(self.shell_env.aliases),
            "function_count": len(self.shell_env.functions),
            "builtin_count": len(self.shell_env.builtins),
            "path_directories": len(self.shell_env.path_dirs),
            "dangerous_commands_available": [
                cmd for cmd in self.dangerous_commands if self._is_command_available(cmd)
            ],
        }


# Factory function
def create_shell_integration() -> EnhancedCommandDetector:
    """Create an enhanced command detector with shell integration"""
    return EnhancedCommandDetector()


# Example usage
async def example_shell_integration():
    """Example of using the enhanced shell integration"""
    detector = create_shell_integration()

    # Detect shell environment
    env = await detector.detect_shell_environment()
    print(f"Detected shell: {env.shell_type.value}")
    print(f"Available commands: {len(env.available_commands)}")

    # Analyze a command
    analysis = await detector.analyze_command("ls -la | grep test")
    print(f"Command analysis: {json.dumps(analysis, indent=2, default=str)}")

    # Get environment info
    env_info = detector.get_environment_info()
    print(f"Environment info: {json.dumps(env_info, indent=2)}")


if __name__ == "__main__":
    asyncio.run(example_shell_integration())
