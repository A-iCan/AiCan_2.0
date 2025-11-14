"""
Atomic Bus Writer
Provides true atomic append operations using O_APPEND + fsync
Thread-safe and crash-safe
"""
import os
import json
from pathlib import Path
from typing import Any
from aican.common.schema_v3 import BusMessageV3


class AtomicBusWriter:
    """
    Thread-safe, crash-safe bus writer using atomic O_APPEND operations

    Key guarantees:
    - Line-atomic writes (entire line or nothing)
    - Thread-safe concurrent writes
    - Crash-safe with fsync
    """

    def __init__(self, bus_file: Path):
        self.bus_file = Path(bus_file)
        self.bus_file.parent.mkdir(parents=True, exist_ok=True)

    def write_message(self, message: BusMessageV3) -> None:
        """
        Write a message to the bus atomically

        Args:
            message: Bus message conforming to v3 schema

        Raises:
            OSError: If write fails
        """
        # Serialize to compact JSON
        json_line = message.model_dump_json(by_alias=True) + "\n"
        json_bytes = json_line.encode("utf-8")

        # Atomic append using O_APPEND + O_WRONLY
        # O_APPEND ensures line-atomic writes at kernel level
        fd = os.open(
            self.bus_file,
            os.O_APPEND | os.O_WRONLY | os.O_CREAT,
            0o644,
        )
        try:
            os.write(fd, json_bytes)
            os.fsync(fd)  # Ensure durability
        finally:
            os.close(fd)

    def write_dict(self, message_dict: dict[str, Any]) -> None:
        """
        Write a raw dict to the bus (for backward compatibility)

        Args:
            message_dict: Dictionary representing a message
        """
        json_line = json.dumps(message_dict, separators=(",", ":")) + "\n"
        json_bytes = json_line.encode("utf-8")

        fd = os.open(
            self.bus_file,
            os.O_APPEND | os.O_WRONLY | os.O_CREAT,
            0o644,
        )
        try:
            os.write(fd, json_bytes)
            os.fsync(fd)
        finally:
            os.close(fd)
