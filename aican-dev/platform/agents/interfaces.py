#!/usr/bin/env python3
"""
SOLID-compliant interfaces for AiCan Dev platform agents.
Following Interface Segregation and Dependency Inversion principles.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional, Protocol


# Data Transfer Objects (Single Responsibility)
@dataclass
class AnalysisResult:
    """Single responsibility: Data container for analysis results"""

    score: float
    issues: List[str]
    recommendations: List[str]
    metadata: Dict[str, Any]
    timestamp: datetime


@dataclass
class TaskRequest:
    """Single responsibility: Data container for task requests"""

    task_id: str
    task_type: str
    data: Dict[str, Any]
    priority: int = 1


@dataclass
class HealthStatus:
    """Single responsibility: Data container for health status"""

    agent_name: str
    status: str
    tasks_completed: int
    current_task: Optional[str]
    timestamp: datetime
    capabilities: List[str]


# Interface Segregation - Separate concerns into specific interfaces
class IAnalyzer(Protocol):
    """Interface for code analysis functionality"""

    @abstractmethod
    async def analyze(self, code: str, context: Dict[str, Any]) -> AnalysisResult:
        """Analyze code and return results"""
        pass


class IHealthChecker(Protocol):
    """Interface for health checking functionality"""

    @abstractmethod
    async def check_health(self) -> HealthStatus:
        """Check and return health status"""
        pass


class ITaskProcessor(Protocol):
    """Interface for task processing functionality"""

    @abstractmethod
    async def process_task(self, task: TaskRequest) -> AnalysisResult:
        """Process a task and return results"""
        pass


class IMetricsCollector(Protocol):
    """Interface for metrics collection"""

    @abstractmethod
    def collect_metrics(self) -> Dict[str, float]:
        """Collect and return metrics"""
        pass


class IResearchDatabase(Protocol):
    """Interface for research data management"""

    @abstractmethod
    async def store_research(self, key: str, data: Any) -> bool:
        """Store research data"""
        pass

    @abstractmethod
    async def get_research(self, key: str) -> Optional[Any]:
        """Retrieve research data"""
        pass


class ISecurityAnalyzer(Protocol):
    """Interface for security analysis"""

    @abstractmethod
    async def scan_security_vulnerabilities(self, code: str) -> AnalysisResult:
        """Scan for security vulnerabilities"""
        pass


class IPerformanceAnalyzer(Protocol):
    """Interface for performance analysis"""

    @abstractmethod
    async def analyze_performance(self, code: str) -> AnalysisResult:
        """Analyze performance characteristics"""
        pass


class ISOLIDAnalyzer(Protocol):
    """Interface for SOLID principles analysis"""

    @abstractmethod
    async def analyze_solid_compliance(self, code: str) -> AnalysisResult:
        """Analyze SOLID principles compliance"""
        pass


# Abstract base classes for concrete implementations
class BaseAnalyzer(ABC):
    """Base class providing common analyzer functionality"""

    def __init__(self, name: str):
        self._name = name
        self._metrics: Dict[str, float] = {}

    @property
    def name(self) -> str:
        return self._name

    def collect_metrics(self) -> Dict[str, float]:
        return self._metrics.copy()

    @abstractmethod
    async def analyze(self, code: str, context: Dict[str, Any]) -> AnalysisResult:
        pass


class BaseAgent(ABC):
    """Base class for all agents following SOLID principles"""

    def __init__(self, name: str, port: int):
        self._name = name
        self._port = port
        self._status = "initializing"
        self._tasks_completed = 0
        self._current_task: Optional[str] = None
        self._capabilities: List[str] = []

    @property
    def name(self) -> str:
        return self._name

    @property
    def port(self) -> int:
        return self._port

    async def check_health(self) -> HealthStatus:
        """Default health check implementation"""
        return HealthStatus(
            agent_name=self._name,
            status=self._status,
            tasks_completed=self._tasks_completed,
            current_task=self._current_task,
            timestamp=datetime.now(),
            capabilities=self._capabilities.copy(),
        )

    @abstractmethod
    async def process_task(self, task: TaskRequest) -> AnalysisResult:
        """Process task - must be implemented by concrete agents"""
        pass


# Export all interfaces and base classes
__all__ = [
    "AnalysisResult",
    "TaskRequest",
    "HealthStatus",
    "IAnalyzer",
    "IHealthChecker",
    "ITaskProcessor",
    "IMetricsCollector",
    "IResearchDatabase",
    "ISecurityAnalyzer",
    "IPerformanceAnalyzer",
    "ISOLIDAnalyzer",
    "BaseAnalyzer",
    "BaseAgent",
]
