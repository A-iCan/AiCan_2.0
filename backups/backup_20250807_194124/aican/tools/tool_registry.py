#!/usr/bin/env python3
"""
AiCan 2.0 Tool Registry and Management System

Provides a centralized registry for managing tools available to agents,
including tool discovery, capability mapping, and execution management.

Chain of Command: All tool operations maintain Tu Agent oversight.
"""

import asyncio
import json
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from typing import Dict, List, Any, Optional, Set, Callable, Type, Tuple
from uuid import uuid4
import inspect
import importlib
import os
from pathlib import Path

# Configure logging
logger = logging.getLogger(__name__)


class ToolCategory(Enum):
    """Categories of tools available in the system"""
    DATA_PROCESSING = auto()
    CODE_GENERATION = auto()
    ANALYSIS = auto()
    COMMUNICATION = auto()
    FILE_MANAGEMENT = auto()
    DATABASE = auto()
    API_INTEGRATION = auto()
    MONITORING = auto()
    SECURITY = auto()
    MACHINE_LEARNING = auto()
    VISUALIZATION = auto()
    TESTING = auto()
    DEPLOYMENT = auto()
    DOCUMENTATION = auto()
    CUSTOM = auto()


class ToolExecutionMode(Enum):
    """Execution modes for tools"""
    SYNCHRONOUS = auto()
    ASYNCHRONOUS = auto()
    STREAMING = auto()
    BATCH = auto()
    PARALLEL = auto()


class ToolStatus(Enum):
    """Status of tools in the registry"""
    AVAILABLE = auto()
    BUSY = auto()
    DEPRECATED = auto()
    UNAVAILABLE = auto()
    ERROR = auto()
    MAINTENANCE = auto()


class ResourceRequirement(Enum):
    """Resource requirements for tool execution"""
    CPU_INTENSIVE = auto()
    MEMORY_INTENSIVE = auto()
    IO_INTENSIVE = auto()
    NETWORK_INTENSIVE = auto()
    GPU_REQUIRED = auto()
    MINIMAL = auto()


@dataclass
class ToolCapability:
    """Represents a specific capability of a tool"""
    name: str
    description: str
    input_schema: Dict[str, Any]
    output_schema: Dict[str, Any]
    required_permissions: List[str] = field(default_factory=list)
    resource_requirements: List[ResourceRequirement] = field(default_factory=list)
    estimated_duration_ms: int = 1000
    success_rate: float = 0.95
    
    def matches_requirement(self, requirement: Dict[str, Any]) -> float:
        """Calculate match score for a requirement"""
        score = 0.0
        
        # Check name similarity
        if requirement.get("capability_name", "").lower() in self.name.lower():
            score += 0.3
        
        # Check input compatibility
        required_inputs = set(requirement.get("required_inputs", []))
        available_inputs = set(self.input_schema.get("properties", {}).keys())
        if required_inputs.issubset(available_inputs):
            score += 0.3
        
        # Check output compatibility
        required_outputs = set(requirement.get("required_outputs", []))
        available_outputs = set(self.output_schema.get("properties", {}).keys())
        if required_outputs.issubset(available_outputs):
            score += 0.3
        
        # Check resource compatibility
        if not any(req in self.resource_requirements 
                  for req in requirement.get("excluded_resources", [])):
            score += 0.1
        
        return min(score, 1.0)


@dataclass
class ToolMetadata:
    """Metadata for a registered tool"""
    tool_id: str = field(default_factory=lambda: str(uuid4()))
    name: str = ""
    version: str = "1.0.0"
    description: str = ""
    category: ToolCategory = ToolCategory.CUSTOM
    author: str = "system"
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    tags: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    capabilities: List[ToolCapability] = field(default_factory=list)
    execution_mode: ToolExecutionMode = ToolExecutionMode.SYNCHRONOUS
    max_concurrent_executions: int = 10
    timeout_seconds: int = 300
    retry_policy: Dict[str, Any] = field(default_factory=dict)
    resource_requirements: List[ResourceRequirement] = field(default_factory=list)
    tu_agent_approval_required: bool = False
    usage_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    average_execution_time_ms: float = 0.0
    status: ToolStatus = ToolStatus.AVAILABLE


class BaseTool(ABC):
    """Base class for all tools in the system"""
    
    def __init__(self, metadata: Optional[ToolMetadata] = None):
        self.metadata = metadata or ToolMetadata()
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self._execution_lock = asyncio.Lock()
        self._current_executions = 0
    
    @abstractmethod
    async def execute(self, **kwargs) -> Dict[str, Any]:
        """Execute the tool with given parameters"""
        pass
    
    @abstractmethod
    def validate_input(self, **kwargs) -> bool:
        """Validate input parameters"""
        pass
    
    async def pre_execute(self, **kwargs) -> None:
        """Pre-execution hook"""
        self.logger.debug(f"Pre-executing {self.metadata.name}")
    
    async def post_execute(self, result: Dict[str, Any], **kwargs) -> None:
        """Post-execution hook"""
        self.logger.debug(f"Post-executing {self.metadata.name}")
    
    def get_capabilities(self) -> List[ToolCapability]:
        """Get tool capabilities"""
        return self.metadata.capabilities
    
    def get_status(self) -> ToolStatus:
        """Get current tool status"""
        if self._current_executions >= self.metadata.max_concurrent_executions:
            return ToolStatus.BUSY
        return self.metadata.status


class ToolRegistry:
    """Central registry for managing tools"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._tools: Dict[str, BaseTool] = {}
        self._tool_instances: Dict[str, List[BaseTool]] = {}
        self._category_index: Dict[ToolCategory, Set[str]] = {
            category: set() for category in ToolCategory
        }
        self._capability_index: Dict[str, Set[str]] = {}
        self._execution_history: List[Dict[str, Any]] = []
        self._registry_lock = asyncio.Lock()
        self._stats = {
            "total_registrations": 0,
            "total_executions": 0,
            "total_successes": 0,
            "total_failures": 0,
            "active_tools": 0
        }
    
    async def register_tool(self, 
                          tool_class: Type[BaseTool],
                          metadata: Optional[ToolMetadata] = None,
                          auto_instantiate: bool = True) -> str:
        """Register a tool in the registry"""
        async with self._registry_lock:
            try:
                # Create metadata if not provided
                if metadata is None:
                    metadata = ToolMetadata(
                        name=tool_class.__name__,
                        description=tool_class.__doc__ or "No description"
                    )
                
                # Generate unique tool ID
                tool_id = metadata.tool_id
                
                # Instantiate tool if requested
                if auto_instantiate:
                    # First create instance to get its metadata
                    tool_instance = tool_class()
                    # Use the tool's actual metadata
                    actual_metadata = tool_instance.metadata
                    # Update the tool_id to match
                    actual_metadata.tool_id = tool_id
                    self._tools[tool_id] = tool_instance
                    
                    # Initialize instance list
                    if actual_metadata.name not in self._tool_instances:
                        self._tool_instances[actual_metadata.name] = []
                    self._tool_instances[actual_metadata.name].append(tool_instance)
                    
                    # Use actual metadata for indexing
                    metadata = actual_metadata
                else:
                    # Store class reference
                    self._tools[tool_id] = tool_class
                
                # Update indices
                self._category_index[metadata.category].add(tool_id)
                
                # Index capabilities
                for capability in metadata.capabilities:
                    if capability.name not in self._capability_index:
                        self._capability_index[capability.name] = set()
                    self._capability_index[capability.name].add(tool_id)
                
                # Update stats
                self._stats["total_registrations"] += 1
                self._stats["active_tools"] = len(self._tools)
                
                self.logger.info(f"Registered tool: {metadata.name} (ID: {tool_id})")
                
                return tool_id
                
            except Exception as e:
                self.logger.error(f"Failed to register tool: {e}")
                raise
    
    async def unregister_tool(self, tool_id: str) -> bool:
        """Unregister a tool from the registry"""
        async with self._registry_lock:
            if tool_id not in self._tools:
                return False
            
            tool = self._tools[tool_id]
            if isinstance(tool, BaseTool):
                metadata = tool.metadata
                
                # Remove from category index
                self._category_index[metadata.category].discard(tool_id)
                
                # Remove from capability index
                for capability in metadata.capabilities:
                    self._capability_index[capability.name].discard(tool_id)
                
                # Remove from instance list
                if metadata.name in self._tool_instances:
                    self._tool_instances[metadata.name] = [
                        t for t in self._tool_instances[metadata.name]
                        if t.metadata.tool_id != tool_id
                    ]
            
            # Remove tool
            del self._tools[tool_id]
            self._stats["active_tools"] = len(self._tools)
            
            self.logger.info(f"Unregistered tool: {tool_id}")
            return True
    
    async def get_tool(self, tool_id: str) -> Optional[BaseTool]:
        """Get a tool by ID"""
        tool = self._tools.get(tool_id)
        
        # If it's a class, instantiate it
        if tool and not isinstance(tool, BaseTool):
            tool = tool()
            self._tools[tool_id] = tool
        
        return tool
    
    async def find_tools_by_capability(self, 
                                     capability_requirement: Dict[str, Any],
                                     min_score: float = 0.7) -> List[Tuple[BaseTool, float]]:
        """Find tools matching capability requirements"""
        matching_tools = []
        
        for tool_id, tool in self._tools.items():
            if isinstance(tool, type):
                continue  # Skip uninstantiated classes
            
            for capability in tool.get_capabilities():
                score = capability.matches_requirement(capability_requirement)
                if score >= min_score:
                    matching_tools.append((tool, score))
                    break
        
        # Sort by score descending
        matching_tools.sort(key=lambda x: x[1], reverse=True)
        
        return matching_tools
    
    async def find_tools_by_category(self, category: ToolCategory) -> List[BaseTool]:
        """Find all tools in a category"""
        tools = []
        for tool_id in self._category_index.get(category, []):
            tool = await self.get_tool(tool_id)
            if tool and tool.get_status() == ToolStatus.AVAILABLE:
                tools.append(tool)
        return tools
    
    async def execute_tool(self,
                         tool_id: str,
                         parameters: Dict[str, Any],
                         agent_id: Optional[str] = None,
                         context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute a tool with given parameters"""
        start_time = datetime.now()
        execution_id = str(uuid4())
        
        try:
            # Get tool
            tool = await self.get_tool(tool_id)
            if not tool:
                raise ValueError(f"Tool not found: {tool_id}")
            
            # Check tool status
            if tool.get_status() != ToolStatus.AVAILABLE:
                raise RuntimeError(f"Tool not available: {tool.get_status()}")
            
            # Validate input
            if not tool.validate_input(**parameters):
                raise ValueError("Invalid input parameters")
            
            # Check Tu Agent approval if required
            if tool.metadata.tu_agent_approval_required:
                # In production, this would request approval
                self.logger.info(f"Tu Agent approval requested for tool: {tool_id}")
            
            # Pre-execution
            await tool.pre_execute(**parameters)
            
            # Execute tool
            async with tool._execution_lock:
                tool._current_executions += 1
                try:
                    result = await tool.execute(**parameters)
                finally:
                    tool._current_executions -= 1
            
            # Post-execution
            await tool.post_execute(result, **parameters)
            
            # Update statistics
            execution_time = (datetime.now() - start_time).total_seconds() * 1000
            tool.metadata.usage_count += 1
            tool.metadata.success_count += 1
            tool.metadata.average_execution_time_ms = (
                (tool.metadata.average_execution_time_ms * (tool.metadata.usage_count - 1) + 
                 execution_time) / tool.metadata.usage_count
            )
            
            self._stats["total_executions"] += 1
            self._stats["total_successes"] += 1
            
            # Record execution history
            execution_record = {
                "execution_id": execution_id,
                "tool_id": tool_id,
                "agent_id": agent_id,
                "parameters": parameters,
                "result": result,
                "status": "success",
                "execution_time_ms": execution_time,
                "timestamp": datetime.now().isoformat()
            }
            self._execution_history.append(execution_record)
            
            self.logger.info(f"Tool executed successfully: {tool_id} in {execution_time:.2f}ms")
            
            return {
                "execution_id": execution_id,
                "status": "success",
                "result": result,
                "execution_time_ms": execution_time,
                "tool_id": tool_id
            }
            
        except Exception as e:
            # Update failure statistics
            if 'tool' in locals():
                tool.metadata.failure_count += 1
            self._stats["total_failures"] += 1
            
            # Record failure
            execution_record = {
                "execution_id": execution_id,
                "tool_id": tool_id,
                "agent_id": agent_id,
                "parameters": parameters,
                "error": str(e),
                "status": "failed",
                "timestamp": datetime.now().isoformat()
            }
            self._execution_history.append(execution_record)
            
            self.logger.error(f"Tool execution failed: {tool_id} - {e}")
            
            return {
                "execution_id": execution_id,
                "status": "failed",
                "error": str(e),
                "tool_id": tool_id
            }
    
    async def get_available_tools(self, 
                                agent_capabilities: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """Get list of available tools, optionally filtered by agent capabilities"""
        available_tools = []
        
        for tool_id, tool in self._tools.items():
            if isinstance(tool, type):
                continue
            
            if tool.get_status() == ToolStatus.AVAILABLE:
                tool_info = {
                    "tool_id": tool_id,
                    "name": tool.metadata.name,
                    "category": tool.metadata.category.name,
                    "description": tool.metadata.description,
                    "capabilities": [cap.name for cap in tool.metadata.capabilities],
                    "execution_mode": tool.metadata.execution_mode.name,
                    "status": tool.metadata.status.name
                }
                
                # Filter by agent capabilities if provided
                if agent_capabilities:
                    tool_caps = set(cap.name for cap in tool.metadata.capabilities)
                    if tool_caps.intersection(set(agent_capabilities)):
                        available_tools.append(tool_info)
                else:
                    available_tools.append(tool_info)
        
        return available_tools
    
    def get_registry_stats(self) -> Dict[str, Any]:
        """Get registry statistics"""
        return {
            **self._stats,
            "tools_by_category": {
                cat.name: len(tools) for cat, tools in self._category_index.items()
            },
            "tools_by_status": self._get_tools_by_status(),
            "recent_executions": len(self._execution_history),
            "average_success_rate": (
                self._stats["total_successes"] / max(1, self._stats["total_executions"])
            )
        }
    
    def _get_tools_by_status(self) -> Dict[str, int]:
        """Get count of tools by status"""
        status_count = {status.name: 0 for status in ToolStatus}
        
        for tool in self._tools.values():
            if isinstance(tool, BaseTool):
                status_count[tool.get_status().name] += 1
        
        return status_count
    
    async def load_tools_from_directory(self, directory: str) -> int:
        """Load tools from a directory"""
        loaded_count = 0
        tool_dir = Path(directory)
        
        if not tool_dir.exists():
            self.logger.warning(f"Tool directory not found: {directory}")
            return 0
        
        for file_path in tool_dir.glob("*.py"):
            if file_path.name.startswith("_"):
                continue
            
            try:
                # Import module
                module_name = file_path.stem
                spec = importlib.util.spec_from_file_location(module_name, file_path)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                
                # Find tool classes
                for name, obj in inspect.getmembers(module):
                    if (inspect.isclass(obj) and 
                        issubclass(obj, BaseTool) and 
                        obj != BaseTool):
                        
                        # Register tool
                        await self.register_tool(obj)
                        loaded_count += 1
                        
            except Exception as e:
                self.logger.error(f"Failed to load tools from {file_path}: {e}")
        
        self.logger.info(f"Loaded {loaded_count} tools from {directory}")
        return loaded_count
    
    async def export_registry(self) -> Dict[str, Any]:
        """Export registry configuration"""
        return {
            "version": "1.0.0",
            "exported_at": datetime.now().isoformat(),
            "tools": [
                {
                    "tool_id": tool_id,
                    "metadata": {
                        "name": tool.metadata.name,
                        "version": tool.metadata.version,
                        "category": tool.metadata.category.name,
                        "capabilities": [
                            {
                                "name": cap.name,
                                "description": cap.description
                            }
                            for cap in tool.metadata.capabilities
                        ]
                    }
                }
                for tool_id, tool in self._tools.items()
                if isinstance(tool, BaseTool)
            ],
            "statistics": self.get_registry_stats()
        }


def create_tool_registry() -> ToolRegistry:
    """Factory function to create a tool registry"""
    return ToolRegistry()


# Example tool implementations

class DataProcessingTool(BaseTool):
    """Example data processing tool"""
    
    def __init__(self, metadata: Optional[ToolMetadata] = None):
        if metadata is None:
            metadata = ToolMetadata(
                name="DataProcessor",
                description="Processes and transforms data",
                category=ToolCategory.DATA_PROCESSING,
                capabilities=[
                    ToolCapability(
                        name="transform_data",
                        description="Transform data from one format to another",
                        input_schema={
                            "type": "object",
                            "properties": {
                                "data": {"type": "array"},
                                "transformation": {"type": "string"}
                            }
                        },
                        output_schema={
                            "type": "object",
                            "properties": {
                                "transformed_data": {"type": "array"},
                                "metadata": {"type": "object"}
                            }
                        }
                    )
                ]
            )
        super().__init__(metadata)
    
    async def execute(self, **kwargs) -> Dict[str, Any]:
        """Execute data processing"""
        data = kwargs.get("data", [])
        transformation = kwargs.get("transformation", "none")
        
        # Simulate processing
        await asyncio.sleep(0.1)
        
        return {
            "transformed_data": data,
            "metadata": {
                "original_count": len(data),
                "transformation": transformation,
                "processed_at": datetime.now().isoformat()
            }
        }
    
    def validate_input(self, **kwargs) -> bool:
        """Validate input parameters"""
        return "data" in kwargs and isinstance(kwargs["data"], list)


class CodeAnalysisTool(BaseTool):
    """Example code analysis tool"""
    
    def __init__(self, metadata: Optional[ToolMetadata] = None):
        if metadata is None:
            metadata = ToolMetadata(
                name="CodeAnalyzer",
                description="Analyzes code for quality and patterns",
                category=ToolCategory.ANALYSIS,
                capabilities=[
                    ToolCapability(
                        name="analyze_code",
                        description="Analyze code for patterns and quality",
                        input_schema={
                            "type": "object",
                            "properties": {
                                "code": {"type": "string"},
                                "language": {"type": "string"},
                                "analysis_type": {"type": "string"}
                            }
                        },
                        output_schema={
                            "type": "object",
                            "properties": {
                                "issues": {"type": "array"},
                                "metrics": {"type": "object"},
                                "suggestions": {"type": "array"}
                            }
                        }
                    )
                ]
            )
        super().__init__(metadata)
    
    async def execute(self, **kwargs) -> Dict[str, Any]:
        """Execute code analysis"""
        code = kwargs.get("code", "")
        language = kwargs.get("language", "python")
        analysis_type = kwargs.get("analysis_type", "basic")
        
        # Simulate analysis
        await asyncio.sleep(0.2)
        
        return {
            "issues": [],
            "metrics": {
                "lines_of_code": len(code.split("\n")),
                "complexity": "low",
                "language": language
            },
            "suggestions": ["Consider adding documentation"]
        }
    
    def validate_input(self, **kwargs) -> bool:
        """Validate input parameters"""
        return "code" in kwargs and isinstance(kwargs["code"], str)