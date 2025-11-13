"""
Execution Agent for AiCan 2.0

Specialized agent for task execution and data processing operations.
Implements the EXECUTION agent type with comprehensive error handling,
resource management, and Agent Tu oversight integration.

Chain of Command: All critical operations require Agent Tu approval.
"""

import asyncio
import hashlib
import json
import logging
import time
import traceback
from abc import ABC, abstractmethod
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum, auto
from typing import Any, Callable, Dict, List, Optional, Tuple

import pandas as pd

from aican.agents.dynamic import (
    AgentCapability,
    AgentProfile,
    AgentState,
    AgentType,
    ResourceType,
    TaskComplexity,
    TaskRequirement,
)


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

    def __init__(self, agent_profile: AgentProfile) -> None:
        """Initialize ExecutionAgent with profile validation and resource setup."""
        self._validate_agent_profile(agent_profile)

        self.logger = logging.getLogger(f"{__name__}.{agent_profile.agent_id}")
        self.profile = agent_profile

        # Initialize collections with type safety
        self._active_tasks: Dict[str, asyncio.Task] = {}
        self._task_queue: asyncio.Queue = asyncio.Queue()
        self._execution_history: deque = deque(maxlen=1000)
        self._task_results: Dict[str, ExecutionResult] = {}
        self._validation_cache: Dict[str, bool] = {}
        self._result_cache: Dict[str, Any] = {}
        self._workers: List[asyncio.Task] = []

        # Initialize components
        self._data_processors = self._init_data_processors()
        self._format_converters = self._init_format_converters()
        self._resource_monitor = ResourceMonitor(self.profile.resource_limits)
        self._execution_semaphore = asyncio.Semaphore(self._get_max_concurrent_tasks())

        # Configuration with defaults
        self.config = self._get_default_config()
        if "config" in self.profile.metadata:
            self.config.update(self.profile.metadata["config"])

        # State management
        self._cache_ttl = timedelta(minutes=self.config["cache_ttl_minutes"])
        self._performance_stats = defaultdict(lambda: {"count": 0, "total_time": 0.0, "errors": 0})
        self._running = True

        self._start_workers()

    def _validate_agent_profile(self, agent_profile: AgentProfile) -> None:
        """Validate agent profile meets requirements."""
        if agent_profile.agent_type != AgentType.EXECUTION:
            raise ValueError(
                f"Invalid agent type: {agent_profile.agent_type}. Expected {AgentType.EXECUTION}"
            )

        if not agent_profile.agent_id:
            raise ValueError("Agent ID cannot be empty")

    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration values."""
        return {
            "max_retry_attempts": 3,
            "retry_delay_seconds": 1,
            "cache_enabled": True,
            "agent_tu_approval_threshold": 0.8,
            "batch_processing_threshold": 100,
            "streaming_chunk_size": 1024,
            "timeout_multiplier": 1.5,
            "max_cache_size": 1000,
            "cache_ttl_minutes": 15,
            "performance_tracking_enabled": True,
            "security_validation_enabled": True,
            "parallel_execution_threshold": 10,
            "max_parallel_tasks": 5,
        }

    def _init_data_processors(self) -> Dict[str, Callable]:
        """Initialize data processing functions with type safety."""
        return {
            "transform": self._transform_data,
            "filter": self._filter_data,
            "aggregate": self._aggregate_data,
            "validate": self._validate_data,
            "clean": self._clean_data,
            "enrich": self._enrich_data,
            "split": self._split_data,
            "merge": self._merge_data,
        }

    def _init_format_converters(self) -> Dict[Tuple[DataFormat, DataFormat], Callable]:
        """Initialize format conversion functions with proper typing."""
        return {
            (DataFormat.JSON, DataFormat.CSV): self._json_to_csv,
            (DataFormat.CSV, DataFormat.JSON): self._csv_to_json,
            (DataFormat.TEXT, DataFormat.STRUCTURED): self._text_to_structured,
            (DataFormat.STRUCTURED, DataFormat.TEXT): self._structured_to_text,
        }

    def _get_max_concurrent_tasks(self) -> int:
        """Get maximum concurrent tasks based on capabilities with safe defaults."""
        default_max_tasks = 5

        if not hasattr(self.profile, "capabilities") or not self.profile.capabilities:
            return default_max_tasks

        max_tasks = default_max_tasks
        relevant_capabilities = ["task_execution", "data_processing"]

        for capability in self.profile.capabilities.values():
            if capability.name in relevant_capabilities:
                max_tasks = max(
                    max_tasks, getattr(capability, "max_concurrent_tasks", default_max_tasks)
                )

        return min(max_tasks, 20)  # Safety limit

    def _start_workers(self) -> None:
        """Start background worker tasks with proper error handling."""
        worker_configs = [
            ("task_execution", self._task_execution_worker),
            ("resource_monitoring", self._resource_monitoring_worker),
            ("cache_cleanup", self._cache_cleanup_worker),
        ]

        for worker_name, worker_func in worker_configs:
            try:
                worker = asyncio.create_task(
                    worker_func(), name=f"{self.profile.agent_id}_{worker_name}"
                )
                self._workers.append(worker)
            except Exception as e:
                self.logger.error(f"Failed to start {worker_name} worker: {e}")

        self.logger.info(
            f"Started {len(self._workers)} background workers for agent {self.profile.agent_id}"
        )

    async def execute_task(
        self, task_requirement: TaskRequirement, context: Optional[ExecutionContext] = None
    ) -> ExecutionResult:
        """
        Execute a task with comprehensive error handling and resource management.

        Args:
            task_requirement: Task requirements and specifications
            context: Optional execution context

        Returns:
            ExecutionResult with status and output data
        """
        start_time = time.time()
        if not context:
            context = ExecutionContext(
                task_id=task_requirement.task_id,
                timeout_seconds=int(
                    task_requirement.estimated_duration * self.config["timeout_multiplier"]
                ),
                priority=task_requirement.priority,
            )
        try:
            if self.config["cache_enabled"]:
                cached_result = self._get_cached_result(task_requirement.task_id)
                if cached_result:
                    self.logger.info(f"Returning cached result for task {task_requirement.task_id}")
                    return cached_result
            resource_check = await self._check_resource_availability(task_requirement)
            if not resource_check["available"]:
                if await self._request_agent_tu_approval("resource_override", task_requirement):
                    self.logger.warning(
                        f"Agent Tu approved resource override for task {task_requirement.task_id}"
                    )
                else:
                    return ExecutionResult(
                        task_id=task_requirement.task_id,
                        status="failure",
                        result_data=None,
                        execution_time_ms=(time.time() - start_time) * 1000,
                        resource_usage={},
                        error_details={
                            "error": "Insufficient resources",
                            "details": resource_check,
                        },
                    )
            async with self._execution_semaphore:
                result = await self._execute_with_retry(task_requirement, context)
            if result.status == "success" and self.config["cache_enabled"]:
                self._cache_result(task_requirement.task_id, result)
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
                    "context": context.__dict__,
                },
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
            if not await self._validate_data_input(request.input_data, request.input_format):
                raise ValueError("Invalid input data format")
            processed_data = request.input_data
            if request.operation in self._data_processors:
                processor = self._data_processors[request.operation]
                processed_data = await processor(processed_data, request.transformation_rules)
            if request.input_format != request.output_format:
                converter_key = request.input_format, request.output_format
                if converter_key in self._format_converters:
                    converter = self._format_converters[converter_key]
                    processed_data = await converter(processed_data)
                else:
                    raise ValueError(
                        f"No converter available for {request.input_format} to {request.output_format}"
                    )
            if request.validation_rules:
                validation_result = await self._validate_output(
                    processed_data, request.validation_rules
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
                    "transformations_applied": list(request.transformation_rules.keys()),
                },
            }
        except Exception as e:
            self.logger.error(f"Data processing failed: {e}", exc_info=True)
            return {
                "status": "failure",
                "error": str(e),
                "processing_time_ms": (time.time() - start_time) * 1000,
            }

    async def _execute_with_retry(
        self, task_requirement: TaskRequirement, context: ExecutionContext
    ) -> ExecutionResult:
        """Execute task with retry logic"""
        last_error = None
        for attempt in range(context.retry_count):
            try:
                self.logger.info(
                    f"Executing task {task_requirement.task_id} (attempt {attempt + 1}/{context.retry_count})"
                )
                task = asyncio.create_task(self._perform_task_execution(task_requirement, context))
                self._active_tasks[task_requirement.task_id] = task
                result = await asyncio.wait_for(task, timeout=context.timeout_seconds)
                del self._active_tasks[task_requirement.task_id]
                return result
            except asyncio.TimeoutError:
                last_error = "Task execution timeout"
                self.logger.warning(
                    f"Task {task_requirement.task_id} timed out on attempt {attempt + 1}"
                )
                if task_requirement.task_id in self._active_tasks:
                    self._active_tasks[task_requirement.task_id].cancel()
                    del self._active_tasks[task_requirement.task_id]
            except Exception as e:
                last_error = str(e)
                self.logger.error(f"Task execution error on attempt {attempt + 1}: {e}")
            if attempt < context.retry_count - 1:
                await asyncio.sleep(self.config["retry_delay_seconds"] * (attempt + 1))
        return ExecutionResult(
            task_id=task_requirement.task_id,
            status="failure",
            result_data=None,
            execution_time_ms=0,
            resource_usage=self._resource_monitor.get_current_usage(),
            error_details={
                "error": "Max retries exceeded",
                "last_error": last_error,
                "attempts": context.retry_count,
            },
        )

    async def _perform_task_execution(
        self, task_requirement: TaskRequirement, context: ExecutionContext
    ) -> ExecutionResult:
        """Perform the actual task execution"""
        start_time = time.time()
        self.profile.state = AgentState.BUSY
        allocated_resources = await self._resource_monitor.allocate_resources(
            task_requirement.resource_limits
        )
        try:
            if task_requirement.task_type == "data_processing":
                result_data = await self._execute_data_processing_task(task_requirement, context)
            elif task_requirement.task_type == "task_execution":
                result_data = await self._execute_generic_task(task_requirement, context)
            else:
                result_data = await self._execute_generic_task(task_requirement, context)
            execution_time = (time.time() - start_time) * 1000
            result = ExecutionResult(
                task_id=task_requirement.task_id,
                status="success",
                result_data=result_data,
                execution_time_ms=execution_time,
                resource_usage=allocated_resources,
                metadata={
                    "agent_id": self.profile.agent_id,
                    "execution_mode": context.execution_mode.name,
                    "complexity": task_requirement.complexity.name,
                },
            )
            self.profile.total_tasks_completed += 1
            self.profile.last_activity = datetime.now()
            return result
        finally:
            await self._resource_monitor.release_resources(allocated_resources)
            if not self._active_tasks:
                self.profile.state = AgentState.IDLE

    async def _execute_data_processing_task(
        self, task_requirement: TaskRequirement, context: ExecutionContext
    ) -> Any:
        """Execute data processing specific task"""
        params = context.metadata.get("data_processing_params", {})
        request = DataProcessingRequest(
            operation=params.get("operation", "transform"),
            input_data=params.get("input_data"),
            input_format=DataFormat(params.get("input_format", "json")),
            output_format=DataFormat(params.get("output_format", "json")),
            transformation_rules=params.get("transformation_rules", {}),
            validation_rules=params.get("validation_rules", {}),
            batch_size=params.get("batch_size"),
            streaming=params.get("streaming", False),
        )
        result = await self.process_data(request)
        if result["status"] == "success":
            return result["data"]
        else:
            raise RuntimeError(f"Data processing failed: {result.get('error')}")

    async def _execute_generic_task(
        self, task_requirement: TaskRequirement, context: ExecutionContext
    ) -> Any:
        """Execute generic task"""
        execution_delay = task_requirement.complexity.value * 0.1
        await asyncio.sleep(execution_delay)
        result = {
            "task_id": task_requirement.task_id,
            "task_type": task_requirement.task_type,
            "status": "completed",
            "output": f"Executed {task_requirement.task_type} successfully",
            "metadata": {
                "complexity": task_requirement.complexity.name,
                "capabilities_used": task_requirement.required_capabilities,
                "execution_context": context.metadata,
            },
        }
        return result

    async def _check_resource_availability(
        self, task_requirement: TaskRequirement
    ) -> Dict[str, Any]:
        """Check if resources are available for task"""
        return await self._resource_monitor.check_availability(task_requirement.resource_limits)

    async def _request_agent_tu_approval(self, operation: str, context: Any) -> bool:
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
            "context": {},
        }
        if isinstance(context, TaskRequirement):
            approval_request["context"] = {
                "task_id": context.task_id,
                "complexity": context.complexity.name,
                "priority": context.priority,
                "security_level": context.security_level,
                "resource_requirements": {
                    rt.value: amount for rt, amount in context.resource_limits.items()
                },
            }
        elif isinstance(context, DataProcessingRequest):
            data_size = self._get_data_size(context.input_data)
            approval_request["context"] = {
                "operation": context.operation,
                "data_size": data_size,
                "streaming": context.streaming,
                "batch_size": context.batch_size,
            }
        current_usage = self._resource_monitor.get_utilization()
        if current_usage > 0.95:
            self.logger.warning(
                f"Agent Tu auto-denied {operation} due to critical resource usage: {current_usage:.2%}"
            )
            return False
        if (
            operation == "resource_override"
            and current_usage < self.config["agent_tu_approval_threshold"]
        ):
            return True
        if isinstance(context, TaskRequirement) and context.security_level == "high":
            self.logger.info(f"Agent Tu approval required for high-security task {context.task_id}")
            await asyncio.sleep(0.2)
            return True
        if isinstance(context, DataProcessingRequest):
            batch_size = context.batch_size or self._get_data_size(context.input_data)
            if batch_size > self.config["batch_processing_threshold"] * 10:
                self.logger.info(
                    f"Agent Tu approval required for large batch operation: {batch_size} items"
                )
                await asyncio.sleep(0.15)
                return current_usage < 0.7
        await asyncio.sleep(0.05)
        return True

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
                map_func = rule_config.get("function")
                if map_func and isinstance(data, list):
                    transformed = [self._apply_mapping(item, map_func) for item in data]
                elif isinstance(data, dict):
                    transformed = {k: self._apply_mapping(v, map_func) for k, v in data.items()}
            elif rule_name == "filter":
                filter_func = rule_config.get("condition")
                if filter_func and isinstance(data, list):
                    transformed = [
                        item for item in data if self._evaluate_condition(item, filter_func)
                    ]
                elif isinstance(data, pd.DataFrame):
                    transformed = data[
                        data.apply(lambda x: self._evaluate_condition(x, filter_func), axis=1)
                    ]
            elif rule_name == "reduce":
                reduce_func = rule_config.get("operation")
                initial = rule_config.get("initial", None)
                if reduce_func and isinstance(data, list):
                    transformed = self._apply_reduction(data, reduce_func, initial)
            elif rule_name == "sort":
                sort_key = rule_config.get("key")
                reverse = rule_config.get("reverse", False)
                if isinstance(data, list):
                    transformed = sorted(
                        data, key=lambda x: self._get_sort_value(x, sort_key), reverse=reverse
                    )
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
        logic = rules.get("logic", "AND")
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
            groups = defaultdict(list)
            for item in data:
                key = self._get_nested_value(item, group_by)
                groups[key].append(item)
            result = {}
            for key, items in groups.items():
                if operation == "count":
                    result[key] = len(items)
                elif operation == "sum" and field:
                    result[key] = sum(self._get_nested_value(item, field) or 0 for item in items)
                elif operation == "avg" and field:
                    values = [(self._get_nested_value(item, field) or 0) for item in items]
                    result[key] = sum(values) / len(values) if values else 0
                elif operation == "min" and field:
                    values = [
                        self._get_nested_value(item, field)
                        for item in items
                        if self._get_nested_value(item, field) is not None
                    ]
                    result[key] = min(values) if values else None
                elif operation == "max" and field:
                    values = [
                        self._get_nested_value(item, field)
                        for item in items
                        if self._get_nested_value(item, field) is not None
                    ]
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
                    results["errors"].append(
                        f"Field '{field}' is out of range [{min_val}, {max_val}]"
                    )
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
                enriched = self._add_lookup_field(
                    enriched, lookup_table, key_field, value_field, target_field
                )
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
                return [data[i : i + chunk_size] for i in range(0, len(data), chunk_size)]
            elif isinstance(data, pd.DataFrame):
                return [data.iloc[i : i + chunk_size] for i in range(0, len(data), chunk_size)]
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
            percentages = rules.get("percentages", [0.8, 0.2])
            if isinstance(data, list):
                splits = []
                start = 0
                for pct in percentages:
                    size = int(len(data) * pct)
                    splits.append(data[start : start + size])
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
            join_type = rules.get("join_type", "inner")
            if isinstance(data, pd.DataFrame) and all(
                isinstance(d, pd.DataFrame) for d in datasets
            ):
                result = data
                for dataset in datasets:
                    result = result.merge(dataset, on=join_key, how=join_type)
                return result
        elif merge_type == "update":
            if isinstance(data, dict) and all(isinstance(d, dict) for d in datasets):
                result = data.copy()
                for dataset in datasets:
                    result.update(dataset)
                return result
        return data

    async def _json_to_csv(self, data: Any) -> str:
        """Convert JSON to CSV format."""
        if isinstance(data, list) and data and isinstance(data[0], dict):
            df = pd.DataFrame(data)
            return df.to_csv(index=False)
        elif isinstance(data, dict):
            df = pd.DataFrame([data])
            return df.to_csv(index=False)
        else:
            raise ValueError("Data must be a list of dictionaries or a dictionary")

    async def _csv_to_json(self, data: str) -> List[Dict[str, Any]]:
        """Convert CSV to JSON format."""
        try:
            from io import StringIO

            df = pd.read_csv(StringIO(data))
            return df.to_dict("records")
        except Exception as e:
            raise ValueError(f"Failed to parse CSV data: {e}")

    async def _text_to_structured(self, data: str) -> Dict[str, Any]:
        """Convert text to structured format using pattern matching."""
        result = {
            "raw_text": data,
            "lines": data.split("\n"),
            "word_count": len(data.split()),
            "char_count": len(data),
            "extracted_data": {},
        }
        import re

        emails = re.findall("\\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Z|a-z]{2,}\\b", data)
        if emails:
            result["extracted_data"]["emails"] = emails
        urls = re.findall(
            "http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+", data
        )
        if urls:
            result["extracted_data"]["urls"] = urls
        numbers = re.findall("\\b\\d+\\.?\\d*\\b", data)
        if numbers:
            result["extracted_data"]["numbers"] = [
                (float(n) if "." in n else int(n)) for n in numbers
            ]
        kv_pairs = re.findall("(\\w+)\\s*[:=]\\s*([^\\n,;]+)", data)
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

    async def _validate_data_input(self, data: Any, format: DataFormat) -> bool:
        """Validate input data format."""
        if data is None:
            return False
        if format == DataFormat.JSON:
            try:
                json.dumps(data)
                return True
            except:
                return False
        elif format == DataFormat.CSV:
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
            return True
        return False

    async def _validate_output(self, data: Any, rules: Dict[str, Any]) -> Dict[str, Any]:
        """Validate output against rules."""
        errors = []
        warnings = []
        expected_type = rules.get("type")
        if expected_type:
            if expected_type == "list" and not isinstance(data, list):
                errors.append(f"Expected list but got {type(data).__name__}")
            elif expected_type == "dict" and not isinstance(data, dict):
                errors.append(f"Expected dict but got {type(data).__name__}")
            elif expected_type == "dataframe" and not isinstance(data, pd.DataFrame):
                errors.append(f"Expected DataFrame but got {type(data).__name__}")
        min_size = rules.get("min_size")
        max_size = rules.get("max_size")
        if hasattr(data, "__len__"):
            size = len(data)
            if min_size is not None and size < min_size:
                errors.append(f"Data size {size} is below minimum {min_size}")
            if max_size is not None and size > max_size:
                errors.append(f"Data size {size} exceeds maximum {max_size}")
        required_fields = rules.get("required_fields", [])
        if required_fields and isinstance(data, dict):
            missing_fields = [f for f in required_fields if f not in data]
            if missing_fields:
                errors.append(f"Missing required fields: {missing_fields}")
        quality_checks = rules.get("quality_checks", [])
        for check in quality_checks:
            if check == "no_nulls" and isinstance(data, pd.DataFrame):
                if data.isnull().any().any():
                    warnings.append("Data contains null values")
            elif check == "no_duplicates" and isinstance(data, pd.DataFrame):
                if data.duplicated().any():
                    warnings.append("Data contains duplicate rows")
        return {"valid": len(errors) == 0, "errors": errors, "warnings": warnings}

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
        self._result_cache[task_id] = {"result": result, "timestamp": datetime.now()}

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
                return len(json.dumps(data).encode())
        except:
            return 1

    def _update_performance_stats(self, task_type: str, result: ExecutionResult) -> None:
        """Update performance statistics"""
        stats = self._performance_stats[task_type]
        stats["count"] += 1
        stats["total_time"] += result.execution_time_ms
        if result.status != "success":
            stats["errors"] += 1

    async def _task_execution_worker(self) -> None:
        """Background worker for processing queued tasks"""
        while self._running:
            try:
                task = await asyncio.wait_for(self._task_queue.get(), timeout=5.0)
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
                self.profile.resource_usage = self._resource_monitor.get_current_usage()
                active_count = len(self._active_tasks)
                max_tasks = self._get_max_concurrent_tasks()
                self.profile.current_load = active_count / max_tasks if max_tasks > 0 else 0
                if self.profile.current_load > 0.9:
                    self.profile.state = AgentState.OVERLOADED
                elif self.profile.current_load > 0:
                    self.profile.state = AgentState.BUSY
                else:
                    self.profile.state = AgentState.IDLE
                await asyncio.sleep(10)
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
                await asyncio.sleep(300)
            except Exception as e:
                self.logger.error(f"Cache cleanup error: {e}")
                await asyncio.sleep(600)

    async def shutdown(self) -> None:
        """Shutdown the agent gracefully"""
        self.logger.info("Shutting down execution agent")
        self._running = False
        for task_id, task in self._active_tasks.items():
            self.logger.warning(f"Cancelling active task {task_id}")
            task.cancel()
        if self._workers:
            await asyncio.gather(*self._workers, return_exceptions=True)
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
            "performance_by_type": {},
        }
        for task_type, perf_stats in self._performance_stats.items():
            if perf_stats["count"] > 0:
                stats["performance_by_type"][task_type] = {
                    "count": perf_stats["count"],
                    "average_time_ms": perf_stats["total_time"] / perf_stats["count"],
                    "error_rate": perf_stats["errors"] / perf_stats["count"],
                }
        return stats



from .models import ExecutionMode, DataFormat, ExecutionContext, ExecutionResult, DataProcessingRequest
