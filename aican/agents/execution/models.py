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
    status: str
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


