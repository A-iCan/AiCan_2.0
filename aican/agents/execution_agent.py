#!/usr/bin/env python3
"""
Execution Agent for AiCan 2.0

Specialized agent for task execution and data processing operations.
Implements the EXECUTION agent type with comprehensive error handling,
resource management, and Agent Tu oversight integration.

Chain of Command: All critical operations require Agent Tu approval.
"""

import asyncio
import json
import logging
import time
import traceback
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable, Union, Set
from dataclasses import dataclass, field
from enum import Enum, auto
from collections import defaultdict, deque
import hashlib
import uuid
from abc import ABC, abstractmethod
import pandas as pd
import numpy as np

from aican.agents.dynamic_agent_system import (
    AgentProfile, AgentType, AgentState, AgentCapability,
    ResourceType, TaskRequirement, TaskComplexity
)
from aican.tools.tool_mapping import ToolAgentMapper, ToolAssignment
from aican.tools.tool_executor import ExecutionRequest, ExecutionContext as ToolExecutionContext


class ExecutionMode(Enum):
    """Execution modes for the agent"""
    SEQUENTIAL = auto()
    PARALLEL = auto()
    BATCH = auto()
    STREAMING = auto()
    INTERACTIVE = auto()


class DataFormat(Enum):
    """Supported data formats for processing"""
    JSON = "json"
    CSV = "csv"
    BINARY = "binary"
    TEXT = "text"
    STRUCTURED = "structured"
    UNSTRUCTURED = "unstructured"


@dataclass
class ExecutionContext:
    """Context for task execution"""
    task_id: str
    workflow_id: Optional[str] = None
    parent_task_id: Optional[str] = None
    execution_mode: ExecutionMode = ExecutionMode.SEQUENTIAL
    timeout_seconds: int = 300
    retry_count: int = 3
    priority: int = 5
    metadata: Dict[str, Any] = field(default_factory=dict)
    constraints: Dict[str, Any] = field(default_factory=dict)
    security_context: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExecutionResult:
    """Result of task execution"""
    task_id: str
    status: str  # success, failure, partial, timeout
    result_data: Any
    execution_time_ms: float
    resource_usage: Dict[ResourceType, float]
    error_details: Optional[Dict[str, Any]] = None
    warnings: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class DataProcessingRequest:
    """Request for data processing operations"""
    operation: str
    input_data: Any
    input_format: DataFormat
    output_format: DataFormat
    transformation_rules: Dict[str, Any] = field(default_factory=dict)
    validation_rules: Dict[str, Any] = field(default_factory=dict)
    batch_size: Optional[int] = None
    streaming: bool = False


class BaseDataProcessor(ABC):
    """Abstract base class for data processors."""
    
    @abstractmethod
    async def process(self, data: Any, config: Dict[str, Any]) -> Any:
        """Process data with given configuration."""
        pass


class TransformProcessor(BaseDataProcessor):
    """Handles data transformation operations."""
    
    async def process(self, data: Any, config: Dict[str, Any]) -> Any:
        """Apply transformations to data."""
        # Implementation would go here
        return data


class ExecutionAgent:
    """
    Specialized execution agent for task execution and data processing.
    
    Features:
    - Async task execution with configurable modes
    - Data processing with format conversion and validation
    - Resource monitoring and management
    - Comprehensive error handling and retry logic
    - Agent Tu integration for critical operations
    - Performance optimization and caching
    """
    
    def __init__(self, agent_profile: AgentProfile):
        self.logger = logging.getLogger(f"{__name__}.{agent_profile.agent_id}")
        self.profile = agent_profile
        
        # Validate agent type
        if self.profile.agent_type != AgentType.EXECUTION:
            raise ValueError(f"Invalid agent type: {self.profile.agent_type}")
        
        # Execution management
        self._active_tasks: Dict[str, asyncio.Task] = {}
        self._task_queue: asyncio.Queue = asyncio.Queue()
        self._execution_history: deque = deque(maxlen=1000)
        self._task_results: Dict[str, ExecutionResult] = {}
        
        # Data processing components
        self._data_processors: Dict[str, Callable] = self._init_data_processors()
        self._format_converters: Dict[tuple, Callable] = self._init_format_converters()
        self._validation_cache: Dict[str, bool] = {}
        
        # Resource management
        self._resource_monitor = ResourceMonitor(self.profile.resource_limits)
        self._execution_semaphore = asyncio.Semaphore(self._get_max_concurrent_tasks())
        
        # Performance optimization
        self._result_cache: Dict[str, Any] = {}
        self._cache_ttl = timedelta(minutes=15)
        self._performance_stats = defaultdict(lambda: {"count": 0, "total_time": 0.0, "errors": 0})
        
        # Configuration with environment-aware defaults
        self.config = {
            "max_retry_attempts": 3,
            "retry_delay_seconds": 1,
            "cache_enabled": True,
            "agent_tu_approval_threshold": 0.8,  # Resource usage threshold
            "batch_processing_threshold": 100,
            "streaming_chunk_size": 1024,
            "timeout_multiplier": 1.5,
            "max_cache_size": 1000,
            "cache_ttl_minutes": 15,
            "performance_tracking_enabled": True,
            "security_validation_enabled": True,
            "parallel_execution_threshold": 10,
            "max_parallel_tasks": 5
        }
        
        # Override with profile metadata if available
        if "config" in self.profile.metadata:
            self.config.update(self.profile.metadata["config"])
        
        # Start background workers
        self._workers = []
        self._running = True
        self._start_workers()
    
    def _init_data_processors(self) -> Dict[str, Callable]:
        """Initialize data processing functions"""
        return {
            "transform": self._transform_data,
            "filter": self._filter_data,
            "aggregate": self._aggregate_data,
            "validate": self._validate_data,
            "clean": self._clean_data,
            "enrich": self._enrich_data,
            "split": self._split_data,
            "merge": self._merge_data
        }
    
    def _init_format_converters(self) -> Dict[tuple, Callable]:
        """Initialize format conversion functions"""
        return {
            (DataFormat.JSON, DataFormat.CSV): self._json_to_csv,
            (DataFormat.CSV, DataFormat.JSON): self._csv_to_json,
            (DataFormat.TEXT, DataFormat.STRUCTURED): self._text_to_structured,
            (DataFormat.STRUCTURED, DataFormat.TEXT): self._structured_to_text,
            # Add more converters as needed
        }
    
    def _get_max_concurrent_tasks(self) -> int:
        """Get maximum concurrent tasks based on capabilities"""
        max_tasks = 5  # Default
        
        for capability in self.profile.capabilities.values():
            if capability.name in ["task_execution", "data_processing"]:
                max_tasks = max(max_tasks, capability.max_concurrent_tasks)
        
        return max_tasks
    
    def _start_workers(self) -> None:
        """Start background worker tasks"""
        # Task execution worker
        worker = asyncio.create_task(self._task_execution_worker())
        self._workers.append(worker)
        
        # Resource monitoring worker
        worker = asyncio.create_task(self._resource_monitoring_worker())
        self._workers.append(worker)
        
        # Cache cleanup worker
        worker = asyncio.create_task(self._cache_cleanup_worker())
        self._workers.append(worker)
        
        self.logger.info(f"Started {len(self._workers)} background workers")
    
    async def execute_task(self, 
                          task_requirement: TaskRequirement,
                          context: Optional[ExecutionContext] = None) -> ExecutionResult:
        """
        Execute a task with comprehensive error handling and resource management.
        
        Args:
            task_requirement: Task requirements and specifications
            context: Optional execution context
            
        Returns:
            ExecutionResult with status and output data
        """
        start_time = time.time()
        
        # Create context if not provided
        if not context:
            context = ExecutionContext(
                task_id=task_requirement.task_id,
                timeout_seconds=int(task_requirement.estimated_duration * self.config["timeout_multiplier"]),
                priority=task_requirement.priority
            )
        
        try:
            # Check cache first
            if self.config["cache_enabled"]:
                cached_result = self._get_cached_result(task_requirement.task_id)
                if cached_result:
                    self.logger.info(f"Returning cached result for task {task_requirement.task_id}")
                    return cached_result
            
            # Validate resource availability
            resource_check = await self._check_resource_availability(task_requirement)
            if not resource_check["available"]:
                # Request Agent Tu approval for resource override
                if await self._request_agent_tu_approval("resource_override", task_requirement):
                    self.logger.warning(f"Agent Tu approved resource override for task {task_requirement.task_id}")
                else:
                    return ExecutionResult(
                        task_id=task_requirement.task_id,
                        status="failure",
                        result_data=None,
                        execution_time_ms=(time.time() - start_time) * 1000,
                        resource_usage={},
                        error_details={"error": "Insufficient resources", "details": resource_check}
                    )
            
            # Execute with semaphore for concurrency control
            async with self._execution_semaphore:
                result = await self._execute_with_retry(task_requirement, context)
            
            # Cache successful results
            if result.status == "success" and self.config["cache_enabled"]:
                self._cache_result(task_requirement.task_id, result)
            
            # Update performance statistics
            self._update_performance_stats(task_requirement.task_type, result)
            
            return result
            
        except Exception as e:
            self.logger.error(f"Task execution failed: {e}", exc_info=True)
            return ExecutionResult(
                task_id=task_requirement.task_id,
                status="failure",
                result_data=None,
                execution_time_ms=(time.time() - start_time) * 1000,
                resource_usage=self._resource_monitor.get_current_usage(),
                error_details={
                    "error": str(e),
                    "traceback": traceback.format_exc(),
                    "context": context.__dict__
                }
            )
    
    async def process_data(self, request: DataProcessingRequest) -> Dict[str, Any]:
        """
        Process data with format conversion and transformations.
        
        Args:
            request: Data processing request with specifications
            
        Returns:
            Processed data with metadata
        """
        start_time = time.time()
        
        try:
            # Validate input data
            if not await self._validate_data_input(request.input_data, request.input_format):
                raise ValueError("Invalid input data format")
            
            # Apply transformations
            processed_data = request.input_data
            
            if request.operation in self._data_processors:
                processor = self._data_processors[request.operation]
                processed_data = await processor(
                    processed_data,
                    request.transformation_rules
                )
            
            # Convert format if needed
            if request.input_format != request.output_format:
                converter_key = (request.input_format, request.output_format)
                if converter_key in self._format_converters:
                    converter = self._format_converters[converter_key]
                    processed_data = await converter(processed_data)
                else:
                    raise ValueError(f"No converter available for {request.input_format} to {request.output_format}")
            
            # Validate output
            if request.validation_rules:
                validation_result = await self._validate_output(
                    processed_data,
                    request.validation_rules
                )
                if not validation_result["valid"]:
                    raise ValueError(f"Output validation failed: {validation_result['errors']}")
            
            processing_time = (time.time() - start_time) * 1000
            
            return {
                "status": "success",
                "data": processed_data,
                "format": request.output_format.value,
                "processing_time_ms": processing_time,
                "metadata": {
                    "operation": request.operation,
                    "input_size": self._get_data_size(request.input_data),
                    "output_size": self._get_data_size(processed_data),
                    "transformations_applied": list(request.transformation_rules.keys())
                }
            }
            
        except Exception as e:
            self.logger.error(f"Data processing failed: {e}", exc_info=True)
            return {
                "status": "failure",
                "error": str(e),
                "processing_time_ms": (time.time() - start_time) * 1000
            }
    
    async def _execute_with_retry(self,
                                 task_requirement: TaskRequirement,
                                 context: ExecutionContext) -> ExecutionResult:
        """Execute task with retry logic"""
        last_error = None
        
        for attempt in range(context.retry_count):
            try:
                # Log attempt
                self.logger.info(f"Executing task {task_requirement.task_id} (attempt {attempt + 1}/{context.retry_count})")
                
                # Create task with timeout
                task = asyncio.create_task(
                    self._perform_task_execution(task_requirement, context)
                )
                
                # Store active task
                self._active_tasks[task_requirement.task_id] = task
                
                # Execute with timeout
                result = await asyncio.wait_for(
                    task,
                    timeout=context.timeout_seconds
                )
                
                # Clean up
                del self._active_tasks[task_requirement.task_id]
                
                return result
                
            except asyncio.TimeoutError:
                last_error = "Task execution timeout"
                self.logger.warning(f"Task {task_requirement.task_id} timed out on attempt {attempt + 1}")
                
                # Cancel the task
                if task_requirement.task_id in self._active_tasks:
                    self._active_tasks[task_requirement.task_id].cancel()
                    del self._active_tasks[task_requirement.task_id]
                
            except Exception as e:
                last_error = str(e)
                self.logger.error(f"Task execution error on attempt {attempt + 1}: {e}")
            
            # Retry delay
            if attempt < context.retry_count - 1:
                await asyncio.sleep(self.config["retry_delay_seconds"] * (attempt + 1))
        
        # All retries failed
        return ExecutionResult(
            task_id=task_requirement.task_id,
            status="failure",
            result_data=None,
            execution_time_ms=0,
            resource_usage=self._resource_monitor.get_current_usage(),
            error_details={
                "error": "Max retries exceeded",
                "last_error": last_error,
                "attempts": context.retry_count
            }
        )
    
    async def _perform_task_execution(self,
                                    task_requirement: TaskRequirement,
                                    context: ExecutionContext) -> ExecutionResult:
        """Perform the actual task execution"""
        start_time = time.time()
        
        # Update agent state
        self.profile.state = AgentState.BUSY
        
        # Allocate resources
        allocated_resources = await self._resource_monitor.allocate_resources(
            task_requirement.resource_limits
        )
        
        try:
            # Execute based on task type
            if task_requirement.task_type == "data_processing":
                result_data = await self._execute_data_processing_task(
                    task_requirement,
                    context
                )
            elif task_requirement.task_type == "task_execution":
                result_data = await self._execute_generic_task(
                    task_requirement,
                    context
                )
            else:
                # Attempt to execute as generic task
                result_data = await self._execute_generic_task(
                    task_requirement,
                    context
                )
            
            execution_time = (time.time() - start_time) * 1000
            
            # Create successful result
            result = ExecutionResult(
                task_id=task_requirement.task_id,
                status="success",
                result_data=result_data,
                execution_time_ms=execution_time,
                resource_usage=allocated_resources,
                metadata={
                    "agent_id": self.profile.agent_id,
                    "execution_mode": context.execution_mode.name,
                    "complexity": task_requirement.complexity.name
                }
            )
            
            # Update agent metrics
            self.profile.total_tasks_completed += 1
            self.profile.last_activity = datetime.now()
            
            return result
            
        finally:
            # Release resources
            await self._resource_monitor.release_resources(allocated_resources)
            
            # Update agent state
            if not self._active_tasks:
                self.profile.state = AgentState.IDLE
    
    async def _execute_data_processing_task(self,
                                          task_requirement: TaskRequirement,
                                          context: ExecutionContext) -> Any:
        """Execute data processing specific task"""
        # Extract data processing parameters
        params = context.metadata.get("data_processing_params", {})
        
        # Create processing request
        request = DataProcessingRequest(
            operation=params.get("operation", "transform"),
            input_data=params.get("input_data"),
            input_format=DataFormat(params.get("input_format", "json")),
            output_format=DataFormat(params.get("output_format", "json")),
            transformation_rules=params.get("transformation_rules", {}),
            validation_rules=params.get("validation_rules", {}),
            batch_size=params.get("batch_size"),
            streaming=params.get("streaming", False)
        )
        
        # Process data
        result = await self.process_data(request)
        
        if result["status"] == "success":
            return result["data"]
        else:
            raise RuntimeError(f"Data processing failed: {result.get('error')}")
    
    async def _execute_generic_task(self,
                                  task_requirement: TaskRequirement,
                                  context: ExecutionContext) -> Any:
        """Execute generic task"""
        # Simulate task execution based on complexity
        execution_delay = task_requirement.complexity.value * 0.1
        await asyncio.sleep(execution_delay)
        
        # Generate result based on task type
        result = {
            "task_id": task_requirement.task_id,
            "task_type": task_requirement.task_type,
            "status": "completed",
            "output": f"Executed {task_requirement.task_type} successfully",
            "metadata": {
                "complexity": task_requirement.complexity.name,
                "capabilities_used": task_requirement.required_capabilities,
                "execution_context": context.metadata
            }
        }
        
        return result
    
    async def _check_resource_availability(self,
                                         task_requirement: TaskRequirement) -> Dict[str, Any]:
        """Check if resources are available for task"""
        return await self._resource_monitor.check_availability(
            task_requirement.resource_limits
        )
    
    async def _request_agent_tu_approval(self,
                                       operation: str,
                                       context: Any) -> bool:
        """
        Request Agent Tu approval for critical operations.
        
        Critical operations include:
        - Resource override when usage > threshold
        - High-complexity task execution
        - Security-sensitive data processing
        - Batch operations exceeding size limits
        
        Args:
            operation: Type of operation requiring approval
            context: Context information for the request
            
        Returns:
            bool: True if approved, False otherwise
        """
        approval_request = {
            "agent_id": self.profile.agent_id,
            "operation": operation,
            "timestamp": datetime.now().isoformat(),
            "resource_usage": self._resource_monitor.get_utilization(),
            "current_load": self.profile.current_load,
            "context": {}
        }
        
        # Add context-specific information
        if isinstance(context, TaskRequirement):
            approval_request["context"] = {
                "task_id": context.task_id,
                "complexity": context.complexity.name,
                "priority": context.priority,
                "security_level": context.security_level,
                "resource_requirements": {rt.value: amount for rt, amount in context.resource_limits.items()}
            }
        elif isinstance(context, DataProcessingRequest):
            data_size = self._get_data_size(context.input_data)
            approval_request["context"] = {
                "operation": context.operation,
                "data_size": data_size,
                "streaming": context.streaming,
                "batch_size": context.batch_size
            }
            
        # Check automatic approval conditions
        current_usage = self._resource_monitor.get_utilization()
        
        # Auto-deny if system is critically overloaded
        if current_usage > 0.95:
            self.logger.warning(f"Agent Tu auto-denied {operation} due to critical resource usage: {current_usage:.2%}")
            return False
            
        # Auto-approve low-risk operations
        if operation == "resource_override" and current_usage < self.config["agent_tu_approval_threshold"]:
            return True
            
        # Check security level for sensitive operations
        if isinstance(context, TaskRequirement) and context.security_level == "high":
            self.logger.info(f"Agent Tu approval required for high-security task {context.task_id}")
            # In production, this would make actual secure request to Agent Tu
            # For now, simulate approval with delay
            await asyncio.sleep(0.2)
            return True
            
        # Check batch size limits
        if isinstance(context, DataProcessingRequest):
            batch_size = context.batch_size or self._get_data_size(context.input_data)
            if batch_size > self.config["batch_processing_threshold"] * 10:  # 10x normal threshold
                self.logger.info(f"Agent Tu approval required for large batch operation: {batch_size} items")
                await asyncio.sleep(0.15)
                # Approve if resources are available
                return current_usage < 0.7
                
        # Default approval for standard operations
        await asyncio.sleep(0.05)
        return True
    
    # Data processing methods with actual implementations
    async def _transform_data(self, data: Any, rules: Dict[str, Any]) -> Any:
        """
        Transform data according to rules.
        
        Args:
            data: Input data (list, dict, or pandas DataFrame)
            rules: Transformation rules with operations
            
        Returns:
            Transformed data
        """
        transformed = data
        
        for rule_name, rule_config in rules.items():
            if rule_name == "map":
                # Apply mapping transformation
                map_func = rule_config.get("function")
                if map_func and isinstance(data, list):
                    transformed = [self._apply_mapping(item, map_func) for item in data]
                elif isinstance(data, dict):
                    transformed = {k: self._apply_mapping(v, map_func) for k, v in data.items()}
                    
            elif rule_name == "filter":
                # Apply filtering
                filter_func = rule_config.get("condition")
                if filter_func and isinstance(data, list):
                    transformed = [item for item in data if self._evaluate_condition(item, filter_func)]
                elif isinstance(data, pd.DataFrame):
                    transformed = data[data.apply(lambda x: self._evaluate_condition(x, filter_func), axis=1)]
                    
            elif rule_name == "reduce":
                # Apply reduction
                reduce_func = rule_config.get("operation")
                initial = rule_config.get("initial", None)
                if reduce_func and isinstance(data, list):
                    transformed = self._apply_reduction(data, reduce_func, initial)
                    
            elif rule_name == "sort":
                # Apply sorting
                sort_key = rule_config.get("key")
                reverse = rule_config.get("reverse", False)
                if isinstance(data, list):
                    transformed = sorted(data, key=lambda x: self._get_sort_value(x, sort_key), reverse=reverse)
                elif isinstance(data, pd.DataFrame):
                    transformed = data.sort_values(by=sort_key, ascending=not reverse)
        
        return transformed
    
    async def _filter_data(self, data: Any, rules: Dict[str, Any]) -> Any:
        """
        Filter data based on rules.
        
        Supports multiple filter conditions with AND/OR logic.
        """
        if not rules:
            return data
            
        conditions = rules.get("conditions", [])
        logic = rules.get("logic", "AND")  # AND or OR
        
        filtered = data
        
        if isinstance(data, list):
            filtered = []
            for item in data:
                if self._evaluate_filter_conditions(item, conditions, logic):
                    filtered.append(item)
                    
        elif isinstance(data, pd.DataFrame):
            mask = pd.Series([True] * len(data))
            for condition in conditions:
                condition_mask = data.apply(
                    lambda x: self._evaluate_single_condition(x, condition), axis=1
                )
                if logic == "AND":
                    mask = mask & condition_mask
                else:
                    mask = mask | condition_mask
            filtered = data[mask]
            
        return filtered
    
    async def _aggregate_data(self, data: Any, rules: Dict[str, Any]) -> Any:
        """
        Aggregate data based on rules.
        
        Supports grouping, counting, summing, averaging, etc.
        """
        operation = rules.get("operation", "count")
        group_by = rules.get("group_by")
        field = rules.get("field")
        
        if isinstance(data, list) and group_by:
            # Group data
            groups = defaultdict(list)
            for item in data:
                key = self._get_nested_value(item, group_by)
                groups[key].append(item)
            
            # Apply aggregation
            result = {}
            for key, items in groups.items():
                if operation == "count":
                    result[key] = len(items)
                elif operation == "sum" and field:
                    result[key] = sum(self._get_nested_value(item, field) or 0 for item in items)
                elif operation == "avg" and field:
                    values = [self._get_nested_value(item, field) or 0 for item in items]
                    result[key] = sum(values) / len(values) if values else 0
                elif operation == "min" and field:
                    values = [self._get_nested_value(item, field) for item in items if self._get_nested_value(item, field) is not None]
                    result[key] = min(values) if values else None
                elif operation == "max" and field:
                    values = [self._get_nested_value(item, field) for item in items if self._get_nested_value(item, field) is not None]
                    result[key] = max(values) if values else None
            
            return result
            
        elif isinstance(data, pd.DataFrame) and group_by:
            grouped = data.groupby(group_by)
            
            if operation == "count":
                return grouped.size().to_dict()
            elif operation == "sum" and field:
                return grouped[field].sum().to_dict()
            elif operation == "avg" and field:
                return grouped[field].mean().to_dict()
            elif operation == "min" and field:
                return grouped[field].min().to_dict()
            elif operation == "max" and field:
                return grouped[field].max().to_dict()
                
        return data
    
    async def _validate_data(self, data: Any, rules: Dict[str, Any]) -> Any:
        """
        Validate data against rules and return validation results.
        """
        validations = rules.get("validations", [])
        results = {"valid": True, "errors": [], "warnings": []}
        
        for validation in validations:
            val_type = validation.get("type")
            field = validation.get("field")
            params = validation.get("params", {})
            
            if val_type == "required":
                if not self._check_required_field(data, field):
                    results["valid"] = False
                    results["errors"].append(f"Required field '{field}' is missing")
                    
            elif val_type == "type":
                expected_type = params.get("expected")
                if not self._check_field_type(data, field, expected_type):
                    results["valid"] = False
                    results["errors"].append(f"Field '{field}' has incorrect type")
                    
            elif val_type == "range":
                min_val = params.get("min")
                max_val = params.get("max")
                if not self._check_field_range(data, field, min_val, max_val):
                    results["valid"] = False
                    results["errors"].append(f"Field '{field}' is out of range [{min_val}, {max_val}]")
                    
            elif val_type == "pattern":
                pattern = params.get("pattern")
                if not self._check_field_pattern(data, field, pattern):
                    results["valid"] = False
                    results["errors"].append(f"Field '{field}' does not match pattern '{pattern}'")
        
        return results
    
    async def _clean_data(self, data: Any, rules: Dict[str, Any]) -> Any:
        """
        Clean data by removing nulls, duplicates, and applying sanitization.
        """
        operations = rules.get("operations", [])
        cleaned = data
        
        for operation in operations:
            if operation == "remove_nulls":
                if isinstance(cleaned, list):
                    cleaned = [item for item in cleaned if item is not None]
                elif isinstance(cleaned, pd.DataFrame):
                    cleaned = cleaned.dropna()
                    
            elif operation == "remove_duplicates":
                if isinstance(cleaned, list):
                    seen = set()
                    unique = []
                    for item in cleaned:
                        item_hash = self._hash_item(item)
                        if item_hash not in seen:
                            seen.add(item_hash)
                            unique.append(item)
                    cleaned = unique
                elif isinstance(cleaned, pd.DataFrame):
                    cleaned = cleaned.drop_duplicates()
                    
            elif operation == "trim_strings":
                if isinstance(cleaned, list):
                    cleaned = [self._trim_strings_recursive(item) for item in cleaned]
                elif isinstance(cleaned, dict):
                    cleaned = self._trim_strings_recursive(cleaned)
                    
            elif operation == "normalize_dates":
                date_fields = rules.get("date_fields", [])
                cleaned = self._normalize_dates(cleaned, date_fields)
        
        return cleaned
    
    async def _enrich_data(self, data: Any, rules: Dict[str, Any]) -> Any:
        """
        Enrich data with calculated fields and lookups.
        """
        enrichments = rules.get("enrichments", [])
        enriched = data
        
        for enrichment in enrichments:
            enrich_type = enrichment.get("type")
            
            if enrich_type == "calculated_field":
                field_name = enrichment.get("field_name")
                expression = enrichment.get("expression")
                enriched = self._add_calculated_field(enriched, field_name, expression)
                
            elif enrich_type == "lookup":
                lookup_table = enrichment.get("lookup_table")
                key_field = enrichment.get("key_field")
                value_field = enrichment.get("value_field")
                target_field = enrichment.get("target_field")
                enriched = self._add_lookup_field(enriched, lookup_table, key_field, value_field, target_field)
                
            elif enrich_type == "timestamp":
                field_name = enrichment.get("field_name", "enriched_at")
                enriched = self._add_timestamp_field(enriched, field_name)
        
        return enriched
    
    async def _split_data(self, data: Any, rules: Dict[str, Any]) -> Any:
        """
        Split data into chunks or separate datasets.
        """
        split_type = rules.get("type", "chunk")
        
        if split_type == "chunk":
            chunk_size = rules.get("chunk_size", 100)
            if isinstance(data, list):
                return [data[i:i + chunk_size] for i in range(0, len(data), chunk_size)]
            elif isinstance(data, pd.DataFrame):
                return [data.iloc[i:i + chunk_size] for i in range(0, len(data), chunk_size)]
                
        elif split_type == "partition":
            partition_field = rules.get("partition_field")
            if isinstance(data, list) and partition_field:
                partitions = defaultdict(list)
                for item in data:
                    key = self._get_nested_value(item, partition_field)
                    partitions[key].append(item)
                return dict(partitions)
            elif isinstance(data, pd.DataFrame) and partition_field:
                return {k: v for k, v in data.groupby(partition_field)}
                
        elif split_type == "percentage":
            percentages = rules.get("percentages", [0.8, 0.2])  # Default 80/20 split
            if isinstance(data, list):
                splits = []
                start = 0
                for pct in percentages:
                    size = int(len(data) * pct)
                    splits.append(data[start:start + size])
                    start += size
                return splits
                
        return [data]
    
    async def _merge_data(self, data: Any, rules: Dict[str, Any]) -> Any:
        """
        Merge multiple datasets or data structures.
        """
        merge_type = rules.get("type", "concat")
        datasets = rules.get("datasets", [])
        
        if not datasets:
            return data
            
        if merge_type == "concat":
            if all(isinstance(d, list) for d in [data] + datasets):
                result = data.copy() if isinstance(data, list) else [data]
                for dataset in datasets:
                    result.extend(dataset)
                return result
            elif all(isinstance(d, pd.DataFrame) for d in [data] + datasets):
                return pd.concat([data] + datasets, ignore_index=True)
                
        elif merge_type == "join":
            join_key = rules.get("join_key")
            join_type = rules.get("join_type", "inner")  # inner, left, right, outer
            
            if isinstance(data, pd.DataFrame) and all(isinstance(d, pd.DataFrame) for d in datasets):
                result = data
                for dataset in datasets:
                    result = result.merge(dataset, on=join_key, how=join_type)
                return result
                
        elif merge_type == "update":
            # Merge by updating fields
            if isinstance(data, dict) and all(isinstance(d, dict) for d in datasets):
                result = data.copy()
                for dataset in datasets:
                    result.update(dataset)
                return result
                
        return data
    
    # Format conversion methods with actual implementations
    async def _json_to_csv(self, data: Any) -> str:
        """Convert JSON to CSV format."""
        if isinstance(data, list) and data and isinstance(data[0], dict):
            # Convert list of dicts to CSV
            df = pd.DataFrame(data)
            return df.to_csv(index=False)
        elif isinstance(data, dict):
            # Convert single dict to CSV
            df = pd.DataFrame([data])
            return df.to_csv(index=False)
        else:
            raise ValueError("Data must be a list of dictionaries or a dictionary")
    
    async def _csv_to_json(self, data: str) -> List[Dict[str, Any]]:
        """Convert CSV to JSON format."""
        try:
            # Parse CSV string
            from io import StringIO
            df = pd.read_csv(StringIO(data))
            return df.to_dict('records')
        except Exception as e:
            raise ValueError(f"Failed to parse CSV data: {e}")
    
    async def _text_to_structured(self, data: str) -> Dict[str, Any]:
        """Convert text to structured format using pattern matching."""
        result = {
            "raw_text": data,
            "lines": data.split('\n'),
            "word_count": len(data.split()),
            "char_count": len(data),
            "extracted_data": {}
        }
        
        # Extract common patterns
        import re
        
        # Extract emails
        emails = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', data)
        if emails:
            result["extracted_data"]["emails"] = emails
            
        # Extract URLs
        urls = re.findall(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\(\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', data)
        if urls:
            result["extracted_data"]["urls"] = urls
            
        # Extract numbers
        numbers = re.findall(r'\b\d+\.?\d*\b', data)
        if numbers:
            result["extracted_data"]["numbers"] = [float(n) if '.' in n else int(n) for n in numbers]
            
        # Extract key-value pairs
        kv_pairs = re.findall(r'(\w+)\s*[:=]\s*([^\n,;]+)', data)
        if kv_pairs:
            result["extracted_data"]["key_value_pairs"] = dict(kv_pairs)
            
        return result
    
    async def _structured_to_text(self, data: Any) -> str:
        """Convert structured data to readable text format."""
        if isinstance(data, dict):
            return self._dict_to_text(data)
        elif isinstance(data, list):
            return self._list_to_text(data)
        elif isinstance(data, pd.DataFrame):
            return data.to_string()
        else:
            return str(data)
    
    # Validation methods with actual implementations
    async def _validate_data_input(self, data: Any, format: DataFormat) -> bool:
        """Validate input data format."""
        if data is None:
            return False
            
        if format == DataFormat.JSON:
            # Check if data is JSON-serializable
            try:
                json.dumps(data)
                return True
            except:
                return False
                
        elif format == DataFormat.CSV:
            # Check if data is CSV string or convertible
            if isinstance(data, str):
                try:
                    from io import StringIO
                    pd.read_csv(StringIO(data))
                    return True
                except:
                    return False
            elif isinstance(data, (list, pd.DataFrame)):
                return True
                
        elif format == DataFormat.BINARY:
            return isinstance(data, (bytes, bytearray))
            
        elif format == DataFormat.TEXT:
            return isinstance(data, str)
            
        elif format == DataFormat.STRUCTURED:
            return isinstance(data, (dict, list, pd.DataFrame))
            
        elif format == DataFormat.UNSTRUCTURED:
            return True  # Accept any format
            
        return False
    
    async def _validate_output(self, data: Any, rules: Dict[str, Any]) -> Dict[str, Any]:
        """Validate output against rules."""
        errors = []
        warnings = []
        
        # Check data type
        expected_type = rules.get("type")
        if expected_type:
            if expected_type == "list" and not isinstance(data, list):
                errors.append(f"Expected list but got {type(data).__name__}")
            elif expected_type == "dict" and not isinstance(data, dict):
                errors.append(f"Expected dict but got {type(data).__name__}")
            elif expected_type == "dataframe" and not isinstance(data, pd.DataFrame):
                errors.append(f"Expected DataFrame but got {type(data).__name__}")
                
        # Check size constraints
        min_size = rules.get("min_size")
        max_size = rules.get("max_size")
        
        if hasattr(data, '__len__'):
            size = len(data)
            if min_size is not None and size < min_size:
                errors.append(f"Data size {size} is below minimum {min_size}")
            if max_size is not None and size > max_size:
                errors.append(f"Data size {size} exceeds maximum {max_size}")
                
        # Check required fields
        required_fields = rules.get("required_fields", [])
        if required_fields and isinstance(data, dict):
            missing_fields = [f for f in required_fields if f not in data]
            if missing_fields:
                errors.append(f"Missing required fields: {missing_fields}")
                
        # Check data quality
        quality_checks = rules.get("quality_checks", [])
        for check in quality_checks:
            if check == "no_nulls" and isinstance(data, pd.DataFrame):
                if data.isnull().any().any():
                    warnings.append("Data contains null values")
            elif check == "no_duplicates" and isinstance(data, pd.DataFrame):
                if data.duplicated().any():
                    warnings.append("Data contains duplicate rows")
                    
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }
    
    # Cache management
    def _get_cached_result(self, task_id: str) -> Optional[ExecutionResult]:
        """Get cached result if available and not expired"""
        if task_id in self._result_cache:
            cached = self._result_cache[task_id]
            if datetime.now() - cached["timestamp"] < self._cache_ttl:
                return cached["result"]
            else:
                del self._result_cache[task_id]
        return None
    
    def _cache_result(self, task_id: str, result: ExecutionResult) -> None:
        """Cache execution result"""
        self._result_cache[task_id] = {
            "result": result,
            "timestamp": datetime.now()
        }
    
    # Utility methods
    def _get_data_size(self, data: Any) -> int:
        """Get approximate size of data in bytes or item count."""
        try:
            if isinstance(data, (list, tuple)):
                return len(data)
            elif isinstance(data, dict):
                return len(data)
            elif isinstance(data, pd.DataFrame):
                return len(data)
            elif isinstance(data, str):
                return len(data.encode())
            elif isinstance(data, bytes):
                return len(data)
            else:
                # Try JSON serialization for complex objects
                return len(json.dumps(data).encode())
        except:
            # Fallback for non-serializable objects
            return 1
    
    def _update_performance_stats(self, task_type: str, result: ExecutionResult) -> None:
        """Update performance statistics"""
        stats = self._performance_stats[task_type]
        stats["count"] += 1
        stats["total_time"] += result.execution_time_ms
        
        if result.status != "success":
            stats["errors"] += 1
    
    # Background workers
    async def _task_execution_worker(self) -> None:
        """Background worker for processing queued tasks"""
        while self._running:
            try:
                # Get task from queue with timeout
                task = await asyncio.wait_for(
                    self._task_queue.get(),
                    timeout=5.0
                )
                
                # Process task
                await self.execute_task(task["requirement"], task.get("context"))
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                self.logger.error(f"Task execution worker error: {e}")
                await asyncio.sleep(1)
    
    async def _resource_monitoring_worker(self) -> None:
        """Monitor resource usage and update metrics"""
        while self._running:
            try:
                # Update resource usage in profile
                self.profile.resource_usage = self._resource_monitor.get_current_usage()
                
                # Update load based on active tasks
                active_count = len(self._active_tasks)
                max_tasks = self._get_max_concurrent_tasks()
                self.profile.current_load = active_count / max_tasks if max_tasks > 0 else 0
                
                # Check for overload
                if self.profile.current_load > 0.9:
                    self.profile.state = AgentState.OVERLOADED
                elif self.profile.current_load > 0:
                    self.profile.state = AgentState.BUSY
                else:
                    self.profile.state = AgentState.IDLE
                
                await asyncio.sleep(10)  # Check every 10 seconds
                
            except Exception as e:
                self.logger.error(f"Resource monitoring error: {e}")
                await asyncio.sleep(30)
    
    async def _cache_cleanup_worker(self) -> None:
        """Clean up expired cache entries"""
        while self._running:
            try:
                current_time = datetime.now()
                expired_keys = []
                
                for task_id, cached in self._result_cache.items():
                    if current_time - cached["timestamp"] > self._cache_ttl:
                        expired_keys.append(task_id)
                
                for key in expired_keys:
                    del self._result_cache[key]
                
                if expired_keys:
                    self.logger.debug(f"Cleaned up {len(expired_keys)} expired cache entries")
                
                await asyncio.sleep(300)  # Clean every 5 minutes
                
            except Exception as e:
                self.logger.error(f"Cache cleanup error: {e}")
                await asyncio.sleep(600)
    
    # Lifecycle methods
    async def shutdown(self) -> None:
        """Shutdown the agent gracefully"""
        self.logger.info("Shutting down execution agent")
        
        # Stop accepting new tasks
        self._running = False
        
        # Cancel active tasks
        for task_id, task in self._active_tasks.items():
            self.logger.warning(f"Cancelling active task {task_id}")
            task.cancel()
        
        # Wait for workers to complete
        if self._workers:
            await asyncio.gather(*self._workers, return_exceptions=True)
        
        # Update agent state
        self.profile.state = AgentState.TERMINATED
        
        self.logger.info("Execution agent shutdown complete")
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get agent performance statistics"""
        stats = {
            "agent_id": self.profile.agent_id,
            "total_tasks_completed": self.profile.total_tasks_completed,
            "active_tasks": len(self._active_tasks),
            "queued_tasks": self._task_queue.qsize(),
            "cache_size": len(self._result_cache),
            "current_load": self.profile.current_load,
            "resource_usage": dict(self.profile.resource_usage),
            "performance_by_type": {}
        }
        
        # Add performance statistics by task type
        for task_type, perf_stats in self._performance_stats.items():
            if perf_stats["count"] > 0:
                stats["performance_by_type"][task_type] = {
                    "count": perf_stats["count"],
                    "average_time_ms": perf_stats["total_time"] / perf_stats["count"],
                    "error_rate": perf_stats["errors"] / perf_stats["count"]
                }
        
        return stats


class ResourceMonitor:
    """Monitor and manage resource usage for the agent"""
    
    def __init__(self, resource_limits: Dict[ResourceType, float]):
        self.resource_limits = resource_limits
        self.current_usage = {rt: 0.0 for rt in ResourceType}
        self._lock = asyncio.Lock()
    
    async def check_availability(self, required: Dict[ResourceType, float]) -> Dict[str, Any]:
        """Check if required resources are available"""
        async with self._lock:
            available = True
            shortages = {}
            
            for resource_type, amount in required.items():
                available_amount = self.resource_limits.get(resource_type, 0) - self.current_usage.get(resource_type, 0)
                if available_amount < amount:
                    available = False
                    shortages[resource_type.value] = {
                        "required": amount,
                        "available": available_amount,
                        "shortage": amount - available_amount
                    }
            
            return {
                "available": available,
                "shortages": shortages,
                "current_usage": {rt.value: usage for rt, usage in self.current_usage.items()},
                "limits": {rt.value: limit for rt, limit in self.resource_limits.items()}
            }
    
    async def allocate_resources(self, required: Dict[ResourceType, float]) -> Dict[ResourceType, float]:
        """Allocate resources for task"""
        async with self._lock:
            allocated = {}
            
            for resource_type, amount in required.items():
                # Allocate what's available up to the requirement
                available = self.resource_limits.get(resource_type, 0) - self.current_usage.get(resource_type, 0)
                allocated_amount = min(amount, available)
                
                self.current_usage[resource_type] = self.current_usage.get(resource_type, 0) + allocated_amount
                allocated[resource_type] = allocated_amount
            
            return allocated
    
    async def release_resources(self, allocated: Dict[ResourceType, float]) -> None:
        """Release allocated resources"""
        async with self._lock:
            for resource_type, amount in allocated.items():
                self.current_usage[resource_type] = max(0, self.current_usage.get(resource_type, 0) - amount)
    
    def get_current_usage(self) -> Dict[ResourceType, float]:
        """Get current resource usage"""
        return dict(self.current_usage)
    
    def get_utilization(self) -> float:
        """Get overall resource utilization (0-1)"""
        if not self.resource_limits:
            return 0.0
        
        utilizations = []
        for resource_type, limit in self.resource_limits.items():
            if limit > 0:
                usage = self.current_usage.get(resource_type, 0)
                utilizations.append(usage / limit)
        
        return sum(utilizations) / len(utilizations) if utilizations else 0.0


    # Helper methods for data processing
    def _apply_mapping(self, item: Any, map_func: Dict[str, Any]) -> Any:
        """Apply mapping function to item."""
        func_type = map_func.get("type", "field")
        
        if func_type == "field":
            # Map specific fields
            field_map = map_func.get("mapping", {})
            if isinstance(item, dict):
                result = item.copy()
                for old_field, new_field in field_map.items():
                    if old_field in result:
                        result[new_field] = result.pop(old_field)
                return result
        elif func_type == "value":
            # Map values
            value_map = map_func.get("mapping", {})
            return value_map.get(item, item)
        elif func_type == "expression":
            # Evaluate expression
            expr = map_func.get("expression", "item")
            try:
                return eval(expr, {"item": item, "str": str, "int": int, "float": float})
            except:
                return item
        return item
    
    def _evaluate_condition(self, item: Any, condition: Dict[str, Any]) -> bool:
        """Evaluate filter condition."""
        cond_type = condition.get("type", "simple")
        
        if cond_type == "simple":
            field = condition.get("field")
            operator = condition.get("operator", "==")
            value = condition.get("value")
            
            item_value = self._get_nested_value(item, field) if field else item
            
            if operator == "==":
                return item_value == value
            elif operator == "!=":
                return item_value != value
            elif operator == ">":
                return item_value > value
            elif operator == ">=":
                return item_value >= value
            elif operator == "<":
                return item_value < value
            elif operator == "<=":
                return item_value <= value
            elif operator == "in":
                return item_value in value
            elif operator == "not_in":
                return item_value not in value
            elif operator == "contains":
                return value in str(item_value)
            elif operator == "matches":
                import re
                return bool(re.match(value, str(item_value)))
        
        return True
    
    def _get_nested_value(self, obj: Any, path: str) -> Any:
        """Get nested value from object using dot notation."""
        if not path:
            return obj
            
        parts = path.split('.')
        current = obj
        
        for part in parts:
            if isinstance(current, dict):
                current = current.get(part)
            elif isinstance(current, list) and part.isdigit():
                index = int(part)
                current = current[index] if 0 <= index < len(current) else None
            else:
                return None
                
            if current is None:
                break
                
        return current
    
    def _evaluate_filter_conditions(self, item: Any, conditions: List[Dict], logic: str) -> bool:
        """Evaluate multiple filter conditions with AND/OR logic."""
        if not conditions:
            return True
            
        results = [self._evaluate_condition(item, condition) for condition in conditions]
        
        if logic == "AND":
            return all(results)
        else:  # OR
            return any(results)
    
    def _evaluate_single_condition(self, item: Any, condition: Dict[str, Any]) -> bool:
        """Evaluate a single condition for DataFrame operations."""
        return self._evaluate_condition(item, condition)
    
    def _apply_reduction(self, data: List[Any], operation: str, initial: Any = None) -> Any:
        """Apply reduction operation to data."""
        if not data:
            return initial
            
        if operation == "sum":
            return sum(data)
        elif operation == "count":
            return len(data)
        elif operation == "avg" or operation == "mean":
            return sum(data) / len(data) if data else 0
        elif operation == "min":
            return min(data)
        elif operation == "max":
            return max(data)
        elif operation == "concat":
            if all(isinstance(item, str) for item in data):
                return "".join(data)
            elif all(isinstance(item, list) for item in data):
                result = []
                for item in data:
                    result.extend(item)
                return result
        return initial
    
    def _get_sort_value(self, item: Any, key: Optional[str]) -> Any:
        """Get sort value from item."""
        if key is None:
            return item
        return self._get_nested_value(item, key)
    
    def _check_required_field(self, data: Any, field: str) -> bool:
        """Check if required field exists and is not None."""
        value = self._get_nested_value(data, field)
        return value is not None
    
    def _check_field_type(self, data: Any, field: str, expected_type: str) -> bool:
        """Check if field has expected type."""
        value = self._get_nested_value(data, field)
        if value is None:
            return False
            
        if expected_type == "string":
            return isinstance(value, str)
        elif expected_type == "number":
            return isinstance(value, (int, float))
        elif expected_type == "boolean":
            return isinstance(value, bool)
        elif expected_type == "list":
            return isinstance(value, list)
        elif expected_type == "dict":
            return isinstance(value, dict)
        return True
    
    def _check_field_range(self, data: Any, field: str, min_val: Any, max_val: Any) -> bool:
        """Check if field value is within range."""
        value = self._get_nested_value(data, field)
        if value is None:
            return False
            
        try:
            if min_val is not None and value < min_val:
                return False
            if max_val is not None and value > max_val:
                return False
            return True
        except TypeError:
            return False
    
    def _check_field_pattern(self, data: Any, field: str, pattern: str) -> bool:
        """Check if field value matches pattern."""
        value = self._get_nested_value(data, field)
        if value is None:
            return False
            
        try:
            import re
            return bool(re.match(pattern, str(value)))
        except:
            return False
    
    def _trim_strings_recursive(self, obj: Any) -> Any:
        """Recursively trim strings in data structure."""
        if isinstance(obj, str):
            return obj.strip()
        elif isinstance(obj, dict):
            return {k: self._trim_strings_recursive(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._trim_strings_recursive(item) for item in obj]
        return obj
    
    def _normalize_dates(self, data: Any, date_fields: List[str]) -> Any:
        """Normalize date fields to ISO format."""
        if isinstance(data, dict):
            result = data.copy()
            for field in date_fields:
                if field in result:
                    try:
                        from dateutil import parser
                        parsed_date = parser.parse(str(result[field]))
                        result[field] = parsed_date.isoformat()
                    except:
                        pass  # Keep original value if parsing fails
            return result
        elif isinstance(data, list):
            return [self._normalize_dates(item, date_fields) for item in data]
        return data
    
    def _add_calculated_field(self, data: Any, field_name: str, expression: str) -> Any:
        """Add calculated field to data."""
        if isinstance(data, dict):
            try:
                # Safe evaluation with limited scope
                safe_dict = {"item": data, "len": len, "str": str, "int": int, "float": float}
                data[field_name] = eval(expression, {"__builtins__": {}}, safe_dict)
            except:
                data[field_name] = None
            return data
        elif isinstance(data, list):
            return [self._add_calculated_field(item, field_name, expression) for item in data]
        return data
    
    def _add_lookup_field(self, data: Any, lookup_table: Dict, key_field: str, 
                         value_field: str, target_field: str) -> Any:
        """Add lookup field to data."""
        if isinstance(data, dict):
            key_value = self._get_nested_value(data, key_field)
            if key_value in lookup_table:
                lookup_record = lookup_table[key_value]
                data[target_field] = self._get_nested_value(lookup_record, value_field)
            return data
        elif isinstance(data, list):
            return [self._add_lookup_field(item, lookup_table, key_field, value_field, target_field) for item in data]
        return data
    
    def _add_timestamp_field(self, data: Any, field_name: str) -> Any:
        """Add timestamp field to data."""
        timestamp = datetime.now().isoformat()
        if isinstance(data, dict):
            data[field_name] = timestamp
            return data
        elif isinstance(data, list):
            return [self._add_timestamp_field(item, field_name) for item in data]
        return data
    
    def _hash_item(self, item: Any) -> str:
        """Generate hash for item to detect duplicates."""
        if isinstance(item, dict):
            # Sort keys for consistent hashing
            sorted_item = json.dumps(item, sort_keys=True)
            return hashlib.md5(sorted_item.encode()).hexdigest()
        else:
            return hashlib.md5(str(item).encode()).hexdigest()
    
    def _dict_to_text(self, data: dict, indent: int = 0) -> str:
        """Convert dictionary to formatted text."""
        lines = []
        indent_str = "  " * indent
        
        for key, value in data.items():
            if isinstance(value, dict):
                lines.append(f"{indent_str}{key}:")
                lines.append(self._dict_to_text(value, indent + 1))
            elif isinstance(value, list):
                lines.append(f"{indent_str}{key}: [{len(value)} items]")
                for i, item in enumerate(value[:3]):  # Show first 3 items
                    lines.append(f"{indent_str}  [{i}] {item}")
                if len(value) > 3:
                    lines.append(f"{indent_str}  ... and {len(value) - 3} more")
            else:
                lines.append(f"{indent_str}{key}: {value}")
                
        return "\n".join(lines)
    
    def _list_to_text(self, data: list) -> str:
        """Convert list to formatted text."""
        lines = [f"List with {len(data)} items:"]
        
        for i, item in enumerate(data[:10]):  # Show first 10 items
            if isinstance(item, dict):
                lines.append(f"[{i}] {json.dumps(item, indent=2)}")
            else:
                lines.append(f"[{i}] {item}")
                
        if len(data) > 10:
            lines.append(f"... and {len(data) - 10} more items")
            
        return "\n".join(lines)


def create_execution_agent(agent_profile: AgentProfile) -> ExecutionAgent:
    """
    Factory function to create an execution agent.
    
    Args:
        agent_profile: Agent profile with configuration
        
    Returns:
        Configured ExecutionAgent instance
        
    Raises:
        ValueError: If agent profile is not EXECUTION type
    """
    if agent_profile.agent_type != AgentType.EXECUTION:
        raise ValueError(
            f"Cannot create execution agent with type {agent_profile.agent_type}. "
            f"Expected {AgentType.EXECUTION}"
        )
    
    return ExecutionAgent(agent_profile)


# Example usage and integration
async def example_execution_agent_usage():
    """Example of using the execution agent."""
    
    # Create agent profile
    from aican.agents.dynamic_agent_system import ResourceType
    
    agent_profile = AgentProfile(
        agent_id="exec_agent_001",
        agent_type=AgentType.EXECUTION,
        state=AgentState.IDLE,
        capabilities={
            "task_execution": AgentCapability(
                name="task_execution",
                proficiency=0.9,
                resource_requirements={ResourceType.CPU: 0.3, ResourceType.MEMORY: 0.4},
                dependencies=[],
                max_concurrent_tasks=5,
                learning_rate=0.1,
                success_rate=0.95,
                avg_execution_time=100.0
            ),
            "data_processing": AgentCapability(
                name="data_processing",
                proficiency=0.85,
                resource_requirements={ResourceType.CPU: 0.4, ResourceType.MEMORY: 0.5},
                dependencies=[],
                max_concurrent_tasks=3,
                learning_rate=0.15,
                success_rate=0.9,
                avg_execution_time=200.0
            )
        },
        current_load=0.0,
        max_load=0.8,
        resource_usage={rt: 0.0 for rt in ResourceType},
        resource_limits={
            ResourceType.CPU: 0.8,
            ResourceType.MEMORY: 1.0,
            ResourceType.NETWORK: 0.5,
            ResourceType.STORAGE: 0.3
        },
        performance_history=[],
        creation_time=datetime.now(),
        last_activity=datetime.now(),
        total_tasks_completed=0,
        average_success_rate=0.9,
        specialization_score=0.85,
        learning_history=[],
        metadata={
            "config": {
                "cache_enabled": True,
                "parallel_execution_threshold": 5
            }
        }
    )
    
    # Create execution agent
    agent = create_execution_agent(agent_profile)
    
    # Example 1: Execute a task
    task_req = TaskRequirement(
        task_id="task_001",
        task_type="data_processing",
        complexity=TaskComplexity.MODERATE,
        required_capabilities=["data_processing"],
        resource_limits={ResourceType.CPU: 0.2, ResourceType.MEMORY: 0.3},
        priority=7,
        deadline=datetime.now() + timedelta(hours=1),
        estimated_duration=30.0,
        dependencies=[],
        security_level="standard"
    )
    
    context = ExecutionContext(
        task_id=task_req.task_id,
        workflow_id="workflow_001",
        execution_mode=ExecutionMode.SEQUENTIAL,
        metadata={
            "data_processing_params": {
                "operation": "transform",
                "input_data": [{"id": 1, "value": 10}, {"id": 2, "value": 20}],
                "input_format": "json",
                "output_format": "json",
                "transformation_rules": {
                    "map": {
                        "type": "expression",
                        "expression": "{**item, 'doubled': item['value'] * 2}"
                    }
                }
            }
        }
    )
    
    result = await agent.execute_task(task_req, context)
    print(f"Task execution result: {result.status}")
    
    # Example 2: Process data
    data_request = DataProcessingRequest(
        operation="filter",
        input_data=[{"id": i, "value": i * 10} for i in range(10)],
        input_format=DataFormat.STRUCTURED,
        output_format=DataFormat.STRUCTURED,
        transformation_rules={
            "conditions": [
                {"type": "simple", "field": "value", "operator": ">", "value": 30}
            ],
            "logic": "AND"
        }
    )
    
    processed = await agent.process_data(data_request)
    print(f"Data processing result: {processed['status']}")
    
    # Get statistics
    stats = agent.get_statistics()
    print(f"Agent statistics: {json.dumps(stats, indent=2)}")
    
    # Shutdown
    await agent.shutdown()


if __name__ == "__main__":
    # Run example
    asyncio.run(example_execution_agent_usage())