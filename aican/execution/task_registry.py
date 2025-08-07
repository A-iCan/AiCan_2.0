"""
Task handler registry implementing Open/Closed Principle.

This module allows adding new task handlers without modifying existing code,
following the OCP principle. New task types can be registered dynamically.
"""

import logging
from typing import Dict, List, Optional

from ..core.interfaces import ITaskHandler, ITaskHandlerRegistry


class TaskHandlerRegistry(ITaskHandlerRegistry):
    """Registry for managing task handlers following OCP."""

    def __init__(self):
        """Initialize empty registry."""
        self._handlers: Dict[str, ITaskHandler] = {}
        self.logger = logging.getLogger(__name__)

    async def register_handler(self, task_type: str, handler: ITaskHandler) -> None:
        """Register a task handler for a specific task type."""
        if not task_type:
            raise ValueError("Task type cannot be empty")

        if not isinstance(handler, ITaskHandler):
            raise TypeError("Handler must implement ITaskHandler interface")

        self._handlers[task_type] = handler
        self.logger.info(f"Registered handler for task type: {task_type}")

    async def get_handler(self, task_type: str) -> Optional[ITaskHandler]:
        """Get handler for a specific task type."""
        return self._handlers.get(task_type)

    async def list_supported_types(self) -> List[str]:
        """List all supported task types."""
        return list(self._handlers.keys())

    async def unregister_handler(self, task_type: str) -> bool:
        """Unregister a task handler."""
        if task_type in self._handlers:
            del self._handlers[task_type]
            self.logger.info(f"Unregistered handler for task type: {task_type}")
            return True
        return False

    async def validate_task(self, task_type: str, task_data: Dict) -> List[str]:
        """Validate a task using its registered handler."""
        handler = await self.get_handler(task_type)
        if not handler:
            return [f"No handler registered for task type: {task_type}"]

        return await handler.validate(task_data)

    def get_handler_count(self) -> int:
        """Get number of registered handlers."""
        return len(self._handlers)
