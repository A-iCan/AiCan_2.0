from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Optional, Dict
import json
import pickle
from pathlib import Path


class CheckpointStore(ABC):
    """Abstract base class for checkpoint storage."""
    
    @abstractmethod
    async def save_checkpoint(self, key: str, data: Any) -> None:
        """Save a checkpoint with the given key."""
        pass
    
    @abstractmethod
    async def load_checkpoint(self, key: str) -> Optional[Any]:
        """Load a checkpoint by key. Returns None if not found."""
        pass
    
    @abstractmethod
    async def delete_checkpoint(self, key: str) -> bool:
        """Delete a checkpoint. Returns True if deleted, False if not found."""
        pass
    
    @abstractmethod
    async def list_checkpoints(self) -> list[str]:
        """List all checkpoint keys."""
        pass


class FileCheckpointStore(CheckpointStore):
    """File-based checkpoint store using JSON serialization."""
    
    def __init__(self, storage_dir: str = "checkpoints"):
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(exist_ok=True)
    
    def _get_checkpoint_path(self, key: str) -> Path:
        """Get the file path for a checkpoint key."""
        # Sanitize the key to be filesystem-safe
        safe_key = "".join(c for c in key if c.isalnum() or c in "._-")
        return self.storage_dir / f"{safe_key}.json"
    
    async def save_checkpoint(self, key: str, data: Any) -> None:
        """Save checkpoint as JSON file."""
        checkpoint_path = self._get_checkpoint_path(key)
        
        # Try to serialize the data
        try:
            serialized_data = json.dumps(data, default=str, indent=2)
        except (TypeError, ValueError) as e:
            raise ValueError(f"Cannot serialize checkpoint data to JSON: {e}")
        
        with open(checkpoint_path, "w") as f:
            f.write(serialized_data)
    
    async def load_checkpoint(self, key: str) -> Optional[Any]:
        """Load checkpoint from JSON file."""
        checkpoint_path = self._get_checkpoint_path(key)
        
        if not checkpoint_path.exists():
            return None
        
        try:
            with open(checkpoint_path, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return None
    
    async def delete_checkpoint(self, key: str) -> bool:
        """Delete checkpoint file."""
        checkpoint_path = self._get_checkpoint_path(key)
        
        if checkpoint_path.exists():
            checkpoint_path.unlink()
            return True
        return False
    
    async def list_checkpoints(self) -> list[str]:
        """List all checkpoint keys."""
        checkpoint_files = self.storage_dir.glob("*.json")
        return [f.stem for f in checkpoint_files]


class PickleCheckpointStore(CheckpointStore):
    """File-based checkpoint store using pickle serialization (more flexible but less safe)."""
    
    def __init__(self, storage_dir: str = "checkpoints"):
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(exist_ok=True)
    
    def _get_checkpoint_path(self, key: str) -> Path:
        """Get the file path for a checkpoint key."""
        safe_key = "".join(c for c in key if c.isalnum() or c in "._-")
        return self.storage_dir / f"{safe_key}.pkl"
    
    async def save_checkpoint(self, key: str, data: Any) -> None:
        """Save checkpoint as pickle file."""
        checkpoint_path = self._get_checkpoint_path(key)
        
        with open(checkpoint_path, "wb") as f:
            pickle.dump(data, f)
    
    async def load_checkpoint(self, key: str) -> Optional[Any]:
        """Load checkpoint from pickle file."""
        checkpoint_path = self._get_checkpoint_path(key)
        
        if not checkpoint_path.exists():
            return None
        
        try:
            with open(checkpoint_path, "rb") as f:
                return pickle.load(f)
        except (pickle.PickleError, FileNotFoundError):
            return None
    
    async def delete_checkpoint(self, key: str) -> bool:
        """Delete checkpoint file."""
        checkpoint_path = self._get_checkpoint_path(key)
        
        if checkpoint_path.exists():
            checkpoint_path.unlink()
            return True
        return False
    
    async def list_checkpoints(self) -> list[str]:
        """List all checkpoint keys."""
        checkpoint_files = self.storage_dir.glob("*.pkl")
        return [f.stem for f in checkpoint_files]


class InMemoryCheckpointStore(CheckpointStore):
    """In-memory checkpoint store for testing."""
    
    def __init__(self):
        self._checkpoints: Dict[str, Any] = {}
    
    async def save_checkpoint(self, key: str, data: Any) -> None:
        """Save checkpoint in memory."""
        # Deep copy to avoid reference issues
        import copy
        self._checkpoints[key] = copy.deepcopy(data)
    
    async def load_checkpoint(self, key: str) -> Optional[Any]:
        """Load checkpoint from memory."""
        if key in self._checkpoints:
            import copy
            return copy.deepcopy(self._checkpoints[key])
        return None
    
    async def delete_checkpoint(self, key: str) -> bool:
        """Delete checkpoint from memory."""
        if key in self._checkpoints:
            del self._checkpoints[key]
            return True
        return False
    
    async def list_checkpoints(self) -> list[str]:
        """List all checkpoint keys."""
        return list(self._checkpoints.keys())