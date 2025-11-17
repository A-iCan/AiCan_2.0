"""
LangGraph State Management Utilities

Helper functions for managing AiCanAgentState in LangGraph workflows.
"""

from typing import Any, Dict, List, Optional
from aican.state.models import AiCanAgentState, Task, TaskStatus, Message


class StateManager:
    """
    Utility class for managing AiCanAgentState in LangGraph workflows.

    Provides helper methods for common state operations:
    - Adding tasks
    - Updating task status
    - Managing message history
    - Tracking workflow metadata
    """

    @staticmethod
    def add_task(
        state: AiCanAgentState,
        task_id: str,
        description: str,
        **kwargs
    ) -> AiCanAgentState:
        """
        Add a new task to state.

        Args:
            state: Current agent state
            task_id: Unique task identifier
            description: Task description
            **kwargs: Additional task attributes

        Returns:
            Updated state with new task
        """
        if "tasks" not in state:
            state["tasks"] = []

        task = Task(
            task_id=task_id,
            description=description,
            status=TaskStatus.PENDING,
            **kwargs
        )

        state["tasks"].append(task)
        return state

    @staticmethod
    def update_task_status(
        state: AiCanAgentState,
        task_id: str,
        status: TaskStatus,
        result: Optional[Any] = None
    ) -> AiCanAgentState:
        """
        Update task status in state.

        Args:
            state: Current agent state
            task_id: Task to update
            status: New status
            result: Optional task result

        Returns:
            Updated state
        """
        if "tasks" not in state:
            state["tasks"] = []

        for task in state["tasks"]:
            if task.task_id == task_id:
                task.status = status
                if result is not None:
                    task.result = result
                break

        return state

    @staticmethod
    def add_message(
        state: AiCanAgentState,
        role: str,
        content: str,
        **kwargs
    ) -> AiCanAgentState:
        """
        Add message to state history.

        Args:
            state: Current agent state
            role: Message role (user, assistant, system)
            content: Message content
            **kwargs: Additional message attributes

        Returns:
            Updated state with new message
        """
        if "messages" not in state:
            state["messages"] = []

        message = Message(
            role=role,
            content=content,
            **kwargs
        )

        state["messages"].append(message)
        return state

    @staticmethod
    def get_active_tasks(state: AiCanAgentState) -> List[Task]:
        """
        Get all active (non-completed) tasks.

        Args:
            state: Current agent state

        Returns:
            List of active tasks
        """
        if "tasks" not in state:
            return []

        return [
            task for task in state["tasks"]
            if task.status not in [TaskStatus.COMPLETED, TaskStatus.FAILED]
        ]

    @staticmethod
    def set_metadata(
        state: AiCanAgentState,
        key: str,
        value: Any
    ) -> AiCanAgentState:
        """
        Set metadata key-value pair.

        Args:
            state: Current agent state
            key: Metadata key
            value: Metadata value

        Returns:
            Updated state
        """
        if "metadata" not in state:
            state["metadata"] = {}

        state["metadata"][key] = value
        return state

    @staticmethod
    def get_metadata(
        state: AiCanAgentState,
        key: str,
        default: Any = None
    ) -> Any:
        """
        Get metadata value.

        Args:
            state: Current agent state
            key: Metadata key
            default: Default value if key not found

        Returns:
            Metadata value or default
        """
        if "metadata" not in state:
            return default

        return state["metadata"].get(key, default)

    @staticmethod
    def merge_states(
        *states: AiCanAgentState
    ) -> AiCanAgentState:
        """
        Merge multiple states (for parallel execution).

        Args:
            *states: States to merge

        Returns:
            Merged state

        Note:
            - Tasks are combined (deduplicated by task_id)
            - Messages are combined in chronological order
            - Metadata is merged (later states override)
        """
        merged = AiCanAgentState()

        # Merge tasks (deduplicate by task_id)
        seen_task_ids = set()
        merged["tasks"] = []
        for state in states:
            for task in state.get("tasks", []):
                if task.task_id not in seen_task_ids:
                    merged["tasks"].append(task)
                    seen_task_ids.add(task.task_id)

        # Merge messages (chronological order)
        merged["messages"] = []
        for state in states:
            merged["messages"].extend(state.get("messages", []))

        # Merge metadata (later states override)
        merged["metadata"] = {}
        for state in states:
            merged["metadata"].update(state.get("metadata", {}))

        return merged
