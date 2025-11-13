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


class ResourceMonitor:
    """Monitor and manage resource usage for the agent"""

    def __init__(self, resource_limits: Dict[ResourceType, float]):
        self.resource_limits = resource_limits
        self.current_usage = dict.fromkeys(ResourceType, 0.0)
        self._lock = asyncio.Lock()

    async def check_availability(self, required: Dict[ResourceType, float]) -> Dict[str, Any]:
        """Check if required resources are available"""
        async with self._lock:
            available = True
            shortages = {}
            for resource_type, amount in required.items():
                available_amount = self.resource_limits.get(
                    resource_type, 0
                ) - self.current_usage.get(resource_type, 0)
                if available_amount < amount:
                    available = False
                    shortages[resource_type.value] = {
                        "required": amount,
                        "available": available_amount,
                        "shortage": amount - available_amount,
                    }
            return {
                "available": available,
                "shortages": shortages,
                "current_usage": {rt.value: usage for rt, usage in self.current_usage.items()},
                "limits": {rt.value: limit for rt, limit in self.resource_limits.items()},
            }

    async def allocate_resources(
        self, required: Dict[ResourceType, float]
    ) -> Dict[ResourceType, float]:
        """Allocate resources for task"""
        async with self._lock:
            allocated = {}
            for resource_type, amount in required.items():
                available = self.resource_limits.get(resource_type, 0) - self.current_usage.get(
                    resource_type, 0
                )
                allocated_amount = min(amount, available)
                self.current_usage[resource_type] = (
                    self.current_usage.get(resource_type, 0) + allocated_amount
                )
                allocated[resource_type] = allocated_amount
            return allocated

    async def release_resources(self, allocated: Dict[ResourceType, float]) -> None:
        """Release allocated resources"""
        async with self._lock:
            for resource_type, amount in allocated.items():
                self.current_usage[resource_type] = max(
                    0, self.current_usage.get(resource_type, 0) - amount
                )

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

    def _apply_mapping(self, item: Any, map_func: Dict[str, Any]) -> Any:
        """Apply mapping function to item."""
        func_type = map_func.get("type", "field")
        if func_type == "field":
            field_map = map_func.get("mapping", {})
            if isinstance(item, dict):
                result = item.copy()
                for old_field, new_field in field_map.items():
                    if old_field in result:
                        result[new_field] = result.pop(old_field)
                return result
        elif func_type == "value":
            value_map = map_func.get("mapping", {})
            return value_map.get(item, item)
        elif func_type == "expression":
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
        parts = path.split(".")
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
        else:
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
                        pass
            return result
        elif isinstance(data, list):
            return [self._normalize_dates(item, date_fields) for item in data]
        return data

    def _add_calculated_field(self, data: Any, field_name: str, expression: str) -> Any:
        """Add calculated field to data."""
        if isinstance(data, dict):
            try:
                safe_dict = {"item": data, "len": len, "str": str, "int": int, "float": float}
                data[field_name] = eval(expression, {"__builtins__": {}}, safe_dict)
            except:
                data[field_name] = None
            return data
        elif isinstance(data, list):
            return [self._add_calculated_field(item, field_name, expression) for item in data]
        return data

    def _add_lookup_field(
        self, data: Any, lookup_table: Dict, key_field: str, value_field: str, target_field: str
    ) -> Any:
        """Add lookup field to data."""
        if isinstance(data, dict):
            key_value = self._get_nested_value(data, key_field)
            if key_value in lookup_table:
                lookup_record = lookup_table[key_value]
                data[target_field] = self._get_nested_value(lookup_record, value_field)
            return data
        elif isinstance(data, list):
            return [
                self._add_lookup_field(item, lookup_table, key_field, value_field, target_field)
                for item in data
            ]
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
                for i, item in enumerate(value[:3]):
                    lines.append(f"{indent_str}  [{i}] {item}")
                if len(value) > 3:
                    lines.append(f"{indent_str}  ... and {len(value) - 3} more")
            else:
                lines.append(f"{indent_str}{key}: {value}")
        return "\n".join(lines)

    def _list_to_text(self, data: list) -> str:
        """Convert list to formatted text."""
        lines = [f"List with {len(data)} items:"]
        for i, item in enumerate(data[:10]):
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
            f"Cannot create execution agent with type {agent_profile.agent_type}. Expected {AgentType.EXECUTION}"
        )
    return ExecutionAgent(agent_profile)


async def example_execution_agent_usage():
    """Example of using the execution agent."""
    from aican.agents.dynamic import ResourceType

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
                avg_execution_time=100.0,
            ),
            "data_processing": AgentCapability(
                name="data_processing",
                proficiency=0.85,
                resource_requirements={ResourceType.CPU: 0.4, ResourceType.MEMORY: 0.5},
                dependencies=[],
                max_concurrent_tasks=3,
                learning_rate=0.15,
                success_rate=0.9,
                avg_execution_time=200.0,
            ),
        },
        current_load=0.0,
        max_load=0.8,
        resource_usage=dict.fromkeys(ResourceType, 0.0),
        resource_limits={
            ResourceType.CPU: 0.8,
            ResourceType.MEMORY: 1.0,
            ResourceType.NETWORK: 0.5,
            ResourceType.STORAGE: 0.3,
        },
        performance_history=[],
        creation_time=datetime.now(),
        last_activity=datetime.now(),
        total_tasks_completed=0,
        average_success_rate=0.9,
        specialization_score=0.85,
        learning_history=[],
        metadata={"config": {"cache_enabled": True, "parallel_execution_threshold": 5}},
    )
    agent = create_execution_agent(agent_profile)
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
        security_level="standard",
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
                        "expression": "{**item, 'doubled': item['value'] * 2}",
                    }
                },
            }
        },
    )
    result = await agent.execute_task(task_req, context)
    print(f"Task execution result: {result.status}")
    data_request = DataProcessingRequest(
        operation="filter",
        input_data=[{"id": i, "value": i * 10} for i in range(10)],
        input_format=DataFormat.STRUCTURED,
        output_format=DataFormat.STRUCTURED,
        transformation_rules={
            "conditions": [{"type": "simple", "field": "value", "operator": ">", "value": 30}],
            "logic": "AND",
        },
    )
    processed = await agent.process_data(data_request)
    print(f"Data processing result: {processed['status']}")
    stats = agent.get_statistics()
    print(f"Agent statistics: {json.dumps(stats, indent=2)}")
    await agent.shutdown()


if __name__ == "__main__":
    asyncio.run(example_execution_agent_usage())

from .models import ResourceType
