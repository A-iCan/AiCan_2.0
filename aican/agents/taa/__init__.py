"""Triple Assessment Agents (TAA) package."""

from .activity_parser import ActivityParseError, ActivityParser, NotebookActivity
from .git_worktree_manager import (
    GitWorktreeManager,
    GitWorktreeManagerError,
    WorktreeHandle,
)
from .notebook_reader import NotebookReaderStateStore, ScientificNotebookReader
from .semantic_search import (
    CodeMatch,
    CodeSearchResult,
    NotebookSearchResult,
    SemanticSearchError,
    SemanticSearchTool,
)

__all__ = [
    "ScientificNotebookReader",
    "NotebookReaderStateStore",
    "ActivityParser",
    "NotebookActivity",
    "ActivityParseError",
    "GitWorktreeManager",
    "GitWorktreeManagerError",
    "WorktreeHandle",
    "SemanticSearchTool",
    "SemanticSearchError",
    "CodeSearchResult",
    "CodeMatch",
    "NotebookSearchResult",
]
