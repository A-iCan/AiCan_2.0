"""
BaseAgent for AiCan 2.0 Multi-Agent System
Provides the minimal base class for all agents.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict

class BaseAgent(ABC):
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.agent_id = self.config.get("agent_id", self.__class__.__name__)
        self.status = "READY"

    @abstractmethod
    async def _agent_specific_init(self) -> None:
        pass

    @abstractmethod
    async def _agent_specific_shutdown(self) -> None:
        pass

    @abstractmethod
    async def _agent_specific_health_check(self) -> Dict[str, Any]:
        pass
