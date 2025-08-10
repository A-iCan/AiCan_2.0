"""
Sandboxed Tool Execution System for AiCan 2.0

Implements secure, isolated execution of shell commands, build scripts,
and deployment tools with:
- Ephemeral container/job isolation
- Dry-run enforcement by default
- Structured result schemas
- JSON/OpenAPI-style tool specifications
"""

import asyncio
import logging
import tempfile
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
import shutil
import subprocess
import os
import json

from .shell_integration import EnhancedCommandDetector, create_shell_integration


class ToolType(str, Enum):
    """Types of tools that can be executed."""
    SHELL = "shell"
    BUILD = "build"
    DEPLOY = "deploy"
    TEST = "test"
    ANALYSIS = "analysis"
    FILE_OPERATION = "file_operation"


class ExecutionMode(str, Enum):
    """Execution modes for security."""
    DRY_RUN = "dry_run"
    SANDBOX = "sandbox"
    RESTRICTED = "restricted"
    FULL = "full"  # Requires special approval


class SecurityLevel(str, Enum):
    """Security levels for command classification."""
    SAFE = "safe"
    LOW_RISK = "low_risk"
    MEDIUM_RISK = "medium_risk"
    HIGH_RISK = "high_risk"
    DANGEROUS = "dangerous"


@dataclass
class ToolSpec:
    """JSON/OpenAPI-style tool specification."""
    name: str
    description: str
    tool_type: ToolType
    security_level: SecurityLevel
    default_mode: ExecutionMode = ExecutionMode.DRY_RUN
    
    # OpenAPI-style schema
    parameters: Dict[str, Any] = field(default_factory=dict)
    response_schema: Dict[str, Any] = field(default_factory=dict)
    
    # Execution configuration
    timeout: timedelta = field(default_factory=lambda: timedelta(minutes=5))
    requires_approval: bool = False
    allowed_paths: List[str] = field(default_factory=list)
    forbidden_commands: List[str] = field(default_factory=list)
    environment_vars: Dict[str, str] = field(default_factory=dict)


@dataclass
class ExecutionRequest:
    """Request for tool execution."""
    tool_name: str
    parameters: Dict[str, Any]
    mode: ExecutionMode = ExecutionMode.DRY_RUN
    working_directory: Optional[str] = None
    environment: Dict[str, str] = field(default_factory=dict)
    timeout: Optional[timedelta] = None
    correlation_id: Optional[str] = None


@dataclass
class ExecutionResult:
    """Structured result from tool execution."""
    success: bool
    exit_code: int
    stdout: str
    stderr: str
    execution_time: float
    mode: ExecutionMode
    
    # Structured outputs
    files_created: List[str] = field(default_factory=list)
    files_modified: List[str] = field(default_factory=list)
    files_deleted: List[str] = field(default_factory=list)
    
    # Metadata
    sandbox_id: Optional[str] = None
    resource_usage: Dict[str, Any] = field(default_factory=dict)
    security_warnings: List[str] = field(default_factory=list)
    
    # Error information
    error_type: Optional[str] = None
    error_details: Optional[str] = None


class SecurityChecker:
    """Enhanced security checker for command validation with shell integration."""
    
    def __init__(self):
        self.shell_detector = create_shell_integration()
        self.logger = logging.getLogger(__name__)
        
        # Legacy dangerous commands for backward compatibility
        self.dangerous_commands = {
            "rm", "rmdir", "del", "format", "fdisk", "mkfs",
            "dd", "wget", "curl", "ssh", "scp", "rsync",
            "sudo", "su", "chmod", "chown", "passwd"
        }
        
        self.dangerous_paths = {
            "/etc", "/bin", "/sbin", "/usr/bin", "/usr/sbin",
            "/system", "/windows", "C:\\Windows", "C:\\Program Files"
        }
        
        self.safe_commands = {
            "echo", "cat", "ls", "dir", "pwd", "cd", "mkdir",
            "cp", "mv", "find", "grep", "awk", "sed", "sort",
            "python", "node", "npm", "pip", "git"
        }
    
    async def assess_security_level(self, command: str, parameters: Dict[str, Any]) -> SecurityLevel:
        """Assess the security level of a command using enhanced detection."""
        
        # Use enhanced command analysis
        try:
            analysis = await self.shell_detector.analyze_command(command)
            
            security_assessment = analysis.get("security_assessment", "low_risk")
            
            if security_assessment == "dangerous":
                return SecurityLevel.DANGEROUS
            elif security_assessment == "medium_risk":
                return SecurityLevel.MEDIUM_RISK
            elif security_assessment == "safe":
                return SecurityLevel.SAFE
            else:
                return SecurityLevel.LOW_RISK
                
        except Exception as e:
            self.logger.warning(f"Enhanced security analysis failed, using fallback: {e}")
            
            # Fallback to original simple assessment
            base_cmd = command.split()[0] if command else ""
            
            if base_cmd in self.dangerous_commands:
                return SecurityLevel.DANGEROUS
            
            if any(dangerous_path in command for dangerous_path in self.dangerous_paths):
                return SecurityLevel.HIGH_RISK
            
            if any(keyword in command.lower() for keyword in ["http", "ftp", "ssh", "wget", "curl"]):
                return SecurityLevel.MEDIUM_RISK
            
            if base_cmd in self.safe_commands:
                return SecurityLevel.SAFE
            
            return SecurityLevel.LOW_RISK
    
    async def validate_command(self, command: str, tool_spec: ToolSpec) -> List[str]:
        """Validate command against tool specification with enhanced analysis."""
        warnings = []
        
        try:
            # Use enhanced command analysis
            analysis = await self.shell_detector.analyze_command(command)
            
            # Check for missing commands
            missing_commands = analysis.get("missing_commands", [])
            if missing_commands:
                warnings.append(f"Missing commands: {', '.join(missing_commands)}")
                
                # Add suggestions if available
                suggestions = analysis.get("suggestions", [])
                if suggestions:
                    warnings.append(f"Suggested alternatives: {', '.join(suggestions)}")
            
            # Check if approval is required
            if analysis.get("requires_approval", False):
                warnings.append("Command contains dangerous operations and requires approval")
            
            # Check security level against tool spec
            security_assessment = analysis.get("security_assessment", "low_risk")
            if self._security_level_exceeds_limit(security_assessment, tool_spec.security_level):
                warnings.append(
                    f"Command security level ({security_assessment}) exceeds tool limit ({tool_spec.security_level})"
                )
            
            # Add pattern warnings
            patterns = analysis.get("patterns", [])
            if "pipe" in patterns:
                warnings.append("Command uses pipes - verify data flow security")
            if "redirect" in patterns:
                warnings.append("Command uses redirections - verify file access safety")
            if "background" in patterns:
                warnings.append("Command runs in background - monitor execution")
                
        except Exception as e:
            self.logger.warning(f"Enhanced validation failed, using fallback: {e}")
            
            # Fallback to original validation
            for forbidden in tool_spec.forbidden_commands:
                if forbidden in command:
                    warnings.append(f"Forbidden command detected: {forbidden}")
            
            actual_level = await self.assess_security_level(command, {})
            if actual_level.value > tool_spec.security_level.value:
                warnings.append(f"Command security level ({actual_level}) exceeds tool limit ({tool_spec.security_level})")
        
        return warnings
    
    def _security_level_exceeds_limit(self, assessment: str, limit: SecurityLevel) -> bool:
        """Check if security assessment exceeds the limit"""
        level_order = {
            "safe": 1,
            "low_risk": 2, 
            "medium_risk": 3,
            "high_risk": 4,
            "dangerous": 5
        }
        
        limit_order = {
            SecurityLevel.SAFE: 1,
            SecurityLevel.LOW_RISK: 2,
            SecurityLevel.MEDIUM_RISK: 3,
            SecurityLevel.HIGH_RISK: 4,
            SecurityLevel.DANGEROUS: 5
        }
        
        assessment_level = level_order.get(assessment, 2)
        limit_level = limit_order.get(limit, 2)
        
        return assessment_level > limit_level
    
    async def get_command_suggestions(self, command: str) -> Dict[str, Any]:
        """Get command suggestions and help information"""
        try:
            analysis = await self.shell_detector.analyze_command(command)
            
            result = {
                "available": len(analysis.get("available_commands", [])) > 0,
                "missing": analysis.get("missing_commands", []),
                "suggestions": analysis.get("suggestions", []),
                "security_level": analysis.get("security_assessment", "unknown"),
                "requires_approval": analysis.get("requires_approval", False),
                "patterns": analysis.get("patterns", [])
            }
            
            # Get help for the first command
            parsed_commands = analysis.get("parsed_commands", [])
            if parsed_commands:
                first_command = parsed_commands[0]["command"]
                help_text = await self.shell_detector.get_command_help(first_command)
                if help_text:
                    result["help"] = help_text[:500]  # Limit help text
            
            return result
            
        except Exception as e:
            self.logger.error(f"Failed to get command suggestions: {e}")
            return {"error": str(e)}


class SandboxManager:
    """Manager for creating and managing execution sandboxes."""
    
    def __init__(self, base_path: Optional[str] = None):
        self.base_path = Path(base_path) if base_path else Path(tempfile.gettempdir()) / "aican_sandboxes"
        self.base_path.mkdir(exist_ok=True)
        self.active_sandboxes: Dict[str, Path] = {}
        self.logger = logging.getLogger(__name__)
    
    def create_sandbox(self, sandbox_id: Optional[str] = None) -> str:
        """Create a new isolated sandbox environment."""
        if sandbox_id is None:
            sandbox_id = str(uuid.uuid4())
        
        sandbox_path = self.base_path / sandbox_id
        sandbox_path.mkdir(exist_ok=True)
        
        # Create basic sandbox structure
        (sandbox_path / "workspace").mkdir(exist_ok=True)
        (sandbox_path / "tmp").mkdir(exist_ok=True)
        (sandbox_path / "logs").mkdir(exist_ok=True)
        
        # Create sandbox metadata
        metadata = {
            "id": sandbox_id,
            "created_at": datetime.now().isoformat(),
            "path": str(sandbox_path),
            "status": "active"
        }
        
        with open(sandbox_path / "metadata.json", "w") as f:
            json.dump(metadata, f, indent=2)
        
        self.active_sandboxes[sandbox_id] = sandbox_path
        self.logger.info(f"Created sandbox: {sandbox_id}")
        
        return sandbox_id
    
    def get_sandbox_path(self, sandbox_id: str) -> Optional[Path]:
        """Get the path to a sandbox."""
        return self.active_sandboxes.get(sandbox_id)
    
    def cleanup_sandbox(self, sandbox_id: str) -> bool:
        """Clean up and remove a sandbox."""
        if sandbox_id not in self.active_sandboxes:
            return False
        
        sandbox_path = self.active_sandboxes[sandbox_id]
        
        try:
            shutil.rmtree(sandbox_path)
            del self.active_sandboxes[sandbox_id]
            self.logger.info(f"Cleaned up sandbox: {sandbox_id}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to cleanup sandbox {sandbox_id}: {e}")
            return False
    
    def list_active_sandboxes(self) -> List[str]:
        """List all active sandbox IDs."""
        return list(self.active_sandboxes.keys())


class BaseToolExecutor(ABC):
    """Base class for tool executors."""
    
    @abstractmethod
    async def execute(self, request: ExecutionRequest, tool_spec: ToolSpec) -> ExecutionResult:
        """Execute a tool with the given request."""
        pass
    
    @abstractmethod
    def supports_mode(self, mode: ExecutionMode) -> bool:
        """Check if this executor supports the given mode."""
        pass


class DryRunExecutor(BaseToolExecutor):
    """Executor that simulates command execution without actually running it."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    async def execute(self, request: ExecutionRequest, tool_spec: ToolSpec) -> ExecutionResult:
        """Simulate command execution."""
        start_time = datetime.now()
        
        self.logger.info(f"DRY RUN: Would execute {request.tool_name} with {request.parameters}")
        
        # Simulate execution time
        await asyncio.sleep(0.1)
        
        execution_time = (datetime.now() - start_time).total_seconds()
        
        # Generate mock result
        return ExecutionResult(
            success=True,
            exit_code=0,
            stdout=f"DRY RUN: Command '{request.tool_name}' would be executed with parameters: {request.parameters}",
            stderr="",
            execution_time=execution_time,
            mode=ExecutionMode.DRY_RUN,
            files_created=[f"mock_output_{request.tool_name}.txt"],
            security_warnings=[]
        )
    
    def supports_mode(self, mode: ExecutionMode) -> bool:
        """Check if dry run mode is supported."""
        return mode == ExecutionMode.DRY_RUN


class SandboxedExecutor(BaseToolExecutor):
    """Executor that runs commands in isolated sandboxes."""
    
    def __init__(self, sandbox_manager: SandboxManager):
        self.sandbox_manager = sandbox_manager
        self.security_checker = SecurityChecker()
        self.logger = logging.getLogger(__name__)
    
    async def execute(self, request: ExecutionRequest, tool_spec: ToolSpec) -> ExecutionResult:
        """Execute command in sandbox environment with enhanced security checking."""
        start_time = datetime.now()
        
        # Create sandbox
        sandbox_id = self.sandbox_manager.create_sandbox()
        sandbox_path = self.sandbox_manager.get_sandbox_path(sandbox_id)
        
        try:
            # Build command
            command = self._build_command(request, tool_spec)
            
            # Enhanced security validation
            warnings = await self.security_checker.validate_command(command, tool_spec)
            
            # Get command suggestions for better error reporting
            suggestions = await self.security_checker.get_command_suggestions(command)
            
            # Set up environment
            env = os.environ.copy()
            env.update(tool_spec.environment_vars)
            env.update(request.environment)
            
            # Set working directory to sandbox
            working_dir = sandbox_path / "workspace"
            
            # Execute command
            self.logger.info(f"Executing in sandbox {sandbox_id}: {command}")
            if warnings:
                self.logger.warning(f"Security warnings: {warnings}")
            
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=working_dir,
                env=env
            )
            
            # Wait for completion with timeout
            timeout = request.timeout or tool_spec.timeout
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=timeout.total_seconds()
                )
            except asyncio.TimeoutError:
                process.kill()
                await process.wait()
                raise TimeoutError(f"Command timed out after {timeout}")
            
            # Collect file changes
            file_changes = self._analyze_file_changes(working_dir)
            
            execution_time = (datetime.now() - start_time).total_seconds()
            
            result = ExecutionResult(
                success=process.returncode == 0,
                exit_code=process.returncode,
                stdout=stdout.decode() if stdout else "",
                stderr=stderr.decode() if stderr else "",
                execution_time=execution_time,
                mode=request.mode,
                sandbox_id=sandbox_id,
                security_warnings=warnings,
                **file_changes
            )
            
            # Add command analysis metadata
            if suggestions:
                result.resource_usage["command_analysis"] = suggestions
            
            if process.returncode != 0:
                result.error_type = "execution_error"
                result.error_details = f"Command exited with code {process.returncode}"
                
                # Add helpful suggestions for failed commands
                if suggestions.get("missing"):
                    result.error_details += f"\nMissing commands: {', '.join(suggestions['missing'])}"
                if suggestions.get("suggestions"):
                    result.error_details += f"\nTry: {', '.join(suggestions['suggestions'])}"
            
            return result
            
        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            self.logger.error(f"Sandbox execution error: {e}")
            
            return ExecutionResult(
                success=False,
                exit_code=-1,
                stdout="",
                stderr=str(e),
                execution_time=execution_time,
                mode=request.mode,
                sandbox_id=sandbox_id,
                error_type="sandbox_error",
                error_details=str(e)
            )
        
        finally:
            # Cleanup sandbox
            self.sandbox_manager.cleanup_sandbox(sandbox_id)
    
    def supports_mode(self, mode: ExecutionMode) -> bool:
        """Check if sandbox mode is supported."""
        return mode in [ExecutionMode.SANDBOX, ExecutionMode.RESTRICTED]
    
    def _build_command(self, request: ExecutionRequest, tool_spec: ToolSpec) -> str:
        """Build the command string from request parameters."""
        
        if tool_spec.tool_type == ToolType.SHELL:
            return request.parameters.get("command", "echo 'No command specified'")
        
        elif tool_spec.tool_type == ToolType.BUILD:
            build_tool = request.parameters.get("build_tool", "make")
            target = request.parameters.get("target", "")
            return f"{build_tool} {target}".strip()
        
        elif tool_spec.tool_type == ToolType.TEST:
            test_framework = request.parameters.get("framework", "pytest")
            test_path = request.parameters.get("path", ".")
            return f"{test_framework} {test_path}"
        
        elif tool_spec.tool_type == ToolType.DEPLOY:
            deploy_script = request.parameters.get("script", "deploy.sh")
            environment = request.parameters.get("environment", "staging")
            return f"bash {deploy_script} {environment}"
        
        else:
            # Generic command building
            cmd_parts = [request.parameters.get("command", tool_spec.name)]
            
            # Add flags
            for flag, value in request.parameters.get("flags", {}).items():
                if value is True:
                    cmd_parts.append(f"--{flag}")
                elif value is not False and value is not None:
                    cmd_parts.append(f"--{flag}={value}")
            
            # Add positional arguments
            args = request.parameters.get("args", [])
            cmd_parts.extend(args)
            
            return " ".join(cmd_parts)
    
    def _analyze_file_changes(self, working_dir: Path) -> Dict[str, List[str]]:
        """Analyze file changes in the working directory."""
        # This is a simplified implementation
        # In practice, you'd track file timestamps and checksums
        
        created_files = []
        modified_files = []
        deleted_files = []
        
        try:
            for file_path in working_dir.rglob("*"):
                if file_path.is_file():
                    relative_path = str(file_path.relative_to(working_dir))
                    # For now, consider all files as potentially created
                    # A real implementation would track the initial state
                    created_files.append(relative_path)
        except Exception as e:
            logging.error(f"Error analyzing file changes: {e}")
        
        return {
            "files_created": created_files,
            "files_modified": modified_files,
            "files_deleted": deleted_files
        }


class SandboxedToolSystem:
    """Main system for managing sandboxed tool execution."""
    
    def __init__(self, sandbox_base_path: Optional[str] = None):
        self.logger = logging.getLogger(__name__)
        self.sandbox_manager = SandboxManager(sandbox_base_path)
        self.security_checker = SecurityChecker()
        
        # Tool registry
        self.tools: Dict[str, ToolSpec] = {}
        
        # Executors
        self.executors = {
            ExecutionMode.DRY_RUN: DryRunExecutor(),
            ExecutionMode.SANDBOX: SandboxedExecutor(self.sandbox_manager),
            ExecutionMode.RESTRICTED: SandboxedExecutor(self.sandbox_manager),
        }
        
        # Register default tools
        self._register_default_tools()
    
    def _register_default_tools(self) -> None:
        """Register default tool specifications."""
        
        # Shell command tool
        self.register_tool(ToolSpec(
            name="shell",
            description="Execute shell commands in a sandboxed environment",
            tool_type=ToolType.SHELL,
            security_level=SecurityLevel.MEDIUM_RISK,
            default_mode=ExecutionMode.DRY_RUN,
            parameters={
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "Shell command to execute"
                    }
                },
                "required": ["command"]
            },
            response_schema={
                "type": "object",
                "properties": {
                    "success": {"type": "boolean"},
                    "stdout": {"type": "string"},
                    "stderr": {"type": "string"},
                    "exit_code": {"type": "integer"}
                }
            }
        ))
        
        # Build tool
        self.register_tool(ToolSpec(
            name="build",
            description="Run build processes (make, npm, etc.)",
            tool_type=ToolType.BUILD,
            security_level=SecurityLevel.LOW_RISK,
            default_mode=ExecutionMode.SANDBOX,
            parameters={
                "type": "object", 
                "properties": {
                    "build_tool": {
                        "type": "string",
                        "enum": ["make", "npm", "pip", "mvn", "gradle"],
                        "default": "make"
                    },
                    "target": {
                        "type": "string",
                        "description": "Build target or script"
                    }
                }
            }
        ))
        
        # Test runner tool
        self.register_tool(ToolSpec(
            name="test",
            description="Run automated tests",
            tool_type=ToolType.TEST,
            security_level=SecurityLevel.SAFE,
            default_mode=ExecutionMode.SANDBOX,
            parameters={
                "type": "object",
                "properties": {
                    "framework": {
                        "type": "string",
                        "enum": ["pytest", "jest", "junit", "mocha"],
                        "default": "pytest"
                    },
                    "path": {
                        "type": "string",
                        "description": "Path to test files",
                        "default": "."
                    },
                    "flags": {
                        "type": "object",
                        "description": "Additional test flags"
                    }
                }
            }
        ))
        
        # Git operations tool
        self.register_tool(ToolSpec(
            name="git",
            description="Git version control operations",
            tool_type=ToolType.SHELL,
            security_level=SecurityLevel.LOW_RISK,
            default_mode=ExecutionMode.SANDBOX,
            parameters={
                "type": "object",
                "properties": {
                    "operation": {
                        "type": "string",
                        "enum": ["status", "log", "diff", "add", "commit", "push", "pull"],
                        "description": "Git operation to perform"
                    },
                    "args": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Additional arguments"
                    }
                },
                "required": ["operation"]
            },
            forbidden_commands=["rm", "reset --hard", "clean -fd"]
        ))
    
    def register_tool(self, tool_spec: ToolSpec) -> None:
        """Register a new tool specification."""
        self.tools[tool_spec.name] = tool_spec
        self.logger.info(f"Registered tool: {tool_spec.name}")
    
    def get_tool_spec(self, tool_name: str) -> Optional[ToolSpec]:
        """Get tool specification by name."""
        return self.tools.get(tool_name)
    
    def list_tools(self) -> List[str]:
        """List all registered tool names."""
        return list(self.tools.keys())
    
    async def execute_tool(self, request: ExecutionRequest) -> ExecutionResult:
        """Execute a tool with the given request."""
        
        # Get tool specification
        tool_spec = self.get_tool_spec(request.tool_name)
        if not tool_spec:
            return ExecutionResult(
                success=False,
                exit_code=-1,
                stdout="",
                stderr=f"Unknown tool: {request.tool_name}",
                execution_time=0.0,
                mode=request.mode,
                error_type="tool_not_found",
                error_details=f"Tool '{request.tool_name}' is not registered"
            )
        
        # Use default mode if not specified
        if request.mode == ExecutionMode.DRY_RUN and tool_spec.default_mode != ExecutionMode.DRY_RUN:
            # Always prefer dry run for safety
            request.mode = ExecutionMode.DRY_RUN
        
        # Check if approval is required
        if tool_spec.requires_approval and request.mode != ExecutionMode.DRY_RUN:
            return ExecutionResult(
                success=False,
                exit_code=-1,
                stdout="",
                stderr="Tool execution requires approval",
                execution_time=0.0,
                mode=request.mode,
                error_type="approval_required",
                error_details=f"Tool '{request.tool_name}' requires approval for {request.mode} execution"
            )
        
        # Get appropriate executor
        executor = self.executors.get(request.mode)
        if not executor:
            return ExecutionResult(
                success=False,
                exit_code=-1,
                stdout="",
                stderr=f"Unsupported execution mode: {request.mode}",
                execution_time=0.0,
                mode=request.mode,
                error_type="unsupported_mode",
                error_details=f"Execution mode '{request.mode}' is not supported"
            )
        
        if not executor.supports_mode(request.mode):
            return ExecutionResult(
                success=False,
                exit_code=-1,
                stdout="",
                stderr=f"Executor does not support mode: {request.mode}",
                execution_time=0.0,
                mode=request.mode,
                error_type="executor_incompatible"
            )
        
        # Execute the tool
        self.logger.info(f"Executing tool: {request.tool_name} in {request.mode} mode")
        
        try:
            result = await executor.execute(request, tool_spec)
            
            # Log execution
            self.logger.info(
                f"Tool execution completed: {request.tool_name} "
                f"(success={result.success}, time={result.execution_time:.2f}s)"
            )
            
            return result
            
        except Exception as e:
            self.logger.error(f"Tool execution error: {e}")
            
            return ExecutionResult(
                success=False,
                exit_code=-1,
                stdout="",
                stderr=str(e),
                execution_time=0.0,
                mode=request.mode,
                error_type="execution_exception",
                error_details=str(e)
            )
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get system status and statistics."""
        return {
            "tools_registered": len(self.tools),
            "active_sandboxes": len(self.sandbox_manager.list_active_sandboxes()),
            "supported_modes": list(self.executors.keys()),
            "tool_list": [
                {
                    "name": tool.name,
                    "type": tool.tool_type,
                    "security_level": tool.security_level,
                    "default_mode": tool.default_mode
                }
                for tool in self.tools.values()
            ]
        }


# Factory function for creating sandboxed tool system
def create_sandboxed_tool_system(sandbox_base_path: Optional[str] = None) -> SandboxedToolSystem:
    """Create a new sandboxed tool system."""
    return SandboxedToolSystem(sandbox_base_path)


# Example usage
async def example_sandboxed_execution():
    """Example of sandboxed tool execution."""
    
    tool_system = create_sandboxed_tool_system()
    
    # Example 1: Dry run shell command
    shell_request = ExecutionRequest(
        tool_name="shell",
        parameters={"command": "ls -la && echo 'Hello from sandbox'"},
        mode=ExecutionMode.DRY_RUN
    )
    
    result = await tool_system.execute_tool(shell_request)
    print(f"Dry run result: {result.success}, Output: {result.stdout}")
    
    # Example 2: Sandboxed test execution
    test_request = ExecutionRequest(
        tool_name="test",
        parameters={
            "framework": "pytest",
            "path": "tests/",
            "flags": {"verbose": True, "coverage": True}
        },
        mode=ExecutionMode.SANDBOX
    )
    
    result = await tool_system.execute_tool(test_request)
    print(f"Test result: {result.success}, Files created: {result.files_created}")
    
    # Example 3: Git operations
    git_request = ExecutionRequest(
        tool_name="git",
        parameters={
            "operation": "status",
            "args": ["--porcelain"]
        },
        mode=ExecutionMode.SANDBOX
    )
    
    result = await tool_system.execute_tool(git_request)
    print(f"Git result: {result.success}, Output: {result.stdout}")
    
    # Show system status
    status = tool_system.get_system_status()
    print(f"System status: {status}")


if __name__ == "__main__":
    asyncio.run(example_sandboxed_execution())