from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Optional
from pathlib import Path


class CheckpointStore(ABC):
    """Abstract base for workflow checkpoint storage."""
    
    @abstractmethod
    async def save_checkpoint(
        self,
        workflow_id: str,
        step_id: str,
        data: Any,
    ) -> None:
        """Save workflow checkpoint."""
        pass
    
    @abstractmethod
    async def load_checkpoint(
        self,
        workflow_id: str,
        step_id: str,
    ) -> Optional[Any]:
        """Load workflow checkpoint."""
        pass
    
    @abstractmethod
    async def delete_checkpoint(
        self,
        workflow_id: str,
        step_id: Optional[str] = None,
    ) -> None:
        """Delete workflow checkpoint(s)."""
        pass
    
    @abstractmethod
    async def list_checkpoints(
        self,
        workflow_id: str,
    ) -> list[str]:
        """List checkpoint step IDs for workflow."""
        pass


class InMemoryCheckpointStore(CheckpointStore):
    """In-memory checkpoint store for development."""
    
    def __init__(self):
        self._checkpoints: dict[str, dict[str, Any]] = {}
    
    async def save_checkpoint(
        self,
        workflow_id: str,
        step_id: str,
        data: Any,
    ) -> None:
        """Save workflow checkpoint."""
        if workflow_id not in self._checkpoints:
            self._checkpoints[workflow_id] = {}
        self._checkpoints[workflow_id][step_id] = data
    
    async def load_checkpoint(
        self,
        workflow_id: str,
        step_id: str,
    ) -> Optional[Any]:
        """Load workflow checkpoint."""
        return self._checkpoints.get(workflow_id, {}).get(step_id)
    
    async def delete_checkpoint(
        self,
        workflow_id: str,
        step_id: Optional[str] = None,
    ) -> None:
        """Delete workflow checkpoint(s)."""
        if workflow_id not in self._checkpoints:
            return
        
        if step_id is None:
            # Delete all checkpoints for workflow
            del self._checkpoints[workflow_id]
        else:
            # Delete specific checkpoint
            self._checkpoints[workflow_id].pop(step_id, None)
    
    async def list_checkpoints(
        self,
        workflow_id: str,
    ) -> list[str]:
        """List checkpoint step IDs for workflow."""
        return list(self._checkpoints.get(workflow_id, {}).keys())


class FileCheckpointStore(CheckpointStore):
    """File-based checkpoint store."""
    
    def __init__(self, base_path: str = "./checkpoints"):
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
    
    def _get_checkpoint_path(self, workflow_id: str, step_id: str) -> Path:
        """Get path for checkpoint file."""
        workflow_dir = self.base_path / workflow_id
        workflow_dir.mkdir(exist_ok=True)
        return workflow_dir / f"{step_id}.json"
    
    async def save_checkpoint(
        self,
        workflow_id: str,
        step_id: str,
        data: Any,
    ) -> None:
        """Save workflow checkpoint."""
        checkpoint_path = self._get_checkpoint_path(workflow_id, step_id)
        
        import json
        with open(checkpoint_path, "w") as f:
            f.write(json.dumps(data, default=str, indent=2))
    
    async def load_checkpoint(
        self,
        workflow_id: str,
        step_id: str,
    ) -> Optional[Any]:
        """Load workflow checkpoint."""
        checkpoint_path = self._get_checkpoint_path(workflow_id, step_id)
        
        if not checkpoint_path.exists():
            return None
        
        import json
        try:
            with open(checkpoint_path, "r") as f:
                content = f.read()
                return json.loads(content)
        except (json.JSONDecodeError, FileNotFoundError):
            return None
    
    async def delete_checkpoint(
        self,
        workflow_id: str,
        step_id: Optional[str] = None,
    ) -> None:
        """Delete workflow checkpoint(s)."""
        import shutil
        
        if step_id is None:
            # Delete entire workflow directory
            workflow_dir = self.base_path / workflow_id
            if workflow_dir.exists():
                shutil.rmtree(workflow_dir)
        else:
            # Delete specific checkpoint
            checkpoint_path = self._get_checkpoint_path(workflow_id, step_id)
            if checkpoint_path.exists():
                checkpoint_path.unlink()
    
    async def list_checkpoints(
        self,
        workflow_id: str,
    ) -> list[str]:
        """List checkpoint step IDs for workflow."""
        workflow_dir = self.base_path / workflow_id
        if not workflow_dir.exists():
            return []
        
        return [
            f.stem for f in workflow_dir.glob("*.json")
            if f.is_file()
        ]