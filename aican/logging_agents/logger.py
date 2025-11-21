import json
import os
import sys
import threading
import time
from dataclasses import dataclass, asdict
from typing import Any, Dict, Optional

_write_lock = threading.Lock()


@dataclass
class LogEvent:
    timestamp: float
    level: str
    source: str
    message: str
    data: Dict[str, Any]


class AiCanLogger:
    """
    Minimal, dependency-light structured logger for AiCan.
    - Writes newline-delimited JSON to stdout (default) and optional file.
    - Thread-safe writes with a short critical section.
    - Designed to be cheap (P95 < 5ms per write on typical dev machines).
    """

    def __init__(self, source: str = "aican", level: str = "INFO"):
        self.source = source
        self.level = level.upper()
        self.log_path = os.getenv("AICAN_LOG_PATH", "").strip()

    def _should_log(self, level: str) -> bool:
        order = ["DEBUG", "INFO", "WARN", "ERROR"]
        try:
            return order.index(level) >= order.index(self.level)
        except ValueError:
            return True

    def _serialize(self, event: LogEvent) -> str:
        obj = asdict(event)
        return json.dumps(obj, separators=(",", ":"), ensure_ascii=False)

    def _write(self, line: str) -> None:
        with _write_lock:
            sys.stdout.write(line + "\n")
            sys.stdout.flush()
            if self.log_path:
                try:
                    os.makedirs(os.path.dirname(self.log_path), exist_ok=True)
                    with open(self.log_path, "a", encoding="utf-8") as f:
                        f.write(line + "\n")
                except Exception:
                    # Logging must never crash hot paths
                    pass

    def log(self, level: str, message: str, data: Optional[Dict[str, Any]] = None) -> None:
        level = level.upper()
        if not self._should_log(level):
            return
        event = LogEvent(
            timestamp=time.time(),
            level=level,
            source=self.source,
            message=message,
            data=data or {},
        )
        self._write(self._serialize(event))

    def debug(self, message: str, data: Optional[Dict[str, Any]] = None) -> None:
        self.log("DEBUG", message, data)

    def info(self, message: str, data: Optional[Dict[str, Any]] = None) -> None:
        self.log("INFO", message, data)

    def warn(self, message: str, data: Optional[Dict[str, Any]] = None) -> None:
        self.log("WARN", message, data)

    def error(self, message: str, data: Optional[Dict[str, Any]] = None) -> None:
        self.log("ERROR", message, data)


_global_logger: Optional[AiCanLogger] = None


def get_logger(source: str = "aican", level: str = "INFO") -> AiCanLogger:
    global _global_logger
    if _global_logger is None:
        _global_logger = AiCanLogger(source=source, level=level)
    return _global_logger


def log_event(level: str, message: str, data: Optional[Dict[str, Any]] = None) -> None:
    get_logger().log(level, message, data)


