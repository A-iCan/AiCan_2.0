from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Optional


class CheckpointStore(ABC):
    @abstractmethod
    async def load(self, run_id: str) -> Optional[dict[str, Any]]:
        ...

    @abstractmethod
    async def save(self, run_id: str, data: dict[str, Any]) -> None:
        ...


class IdempotencyStore(ABC):
    @abstractmethod
    async def exists(self, key: str) -> bool:
        ...

    @abstractmethod
    async def put(self, key: str) -> None:
        ...


class InMemoryCheckpoint(CheckpointStore):
    def __init__(self) -> None:
        self._db: dict[str, dict[str, Any]] = {}

    async def load(self, run_id: str) -> Optional[dict[str, Any]]:
        return self._db.get(run_id)

    async def save(self, run_id: str, data: dict[str, Any]) -> None:
        self._db[run_id] = data


class InMemoryIdempotency(IdempotencyStore):
    def __init__(self) -> None:
        self._keys: set[str] = set()

    async def exists(self, key: str) -> bool:
        return key in self._keys

    async def put(self, key: str) -> None:
        self._keys.add(key)
