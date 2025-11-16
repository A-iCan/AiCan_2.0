"""
[A]iCan Dev Scientific Method – Logging utilities.

This logger writes experiment runs as JSONL records.

Design:
- Small, file-based logger by default (dev_science_logs.jsonl)
- Structured output so TAA / Scientific Notebook can ingest later
- No dependency on external services to avoid regressions
"""

from __future__ import annotations

import json
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, Optional

from .hypothesis import Hypothesis, ExperimentResult


class DevScienceLogger:
    def __init__(self, log_path: Optional[str | Path] = None):
        if log_path is None:
            log_path = "dev_science_logs.jsonl"
        self.log_path = Path(log_path)

    def log_experiment(
        self,
        hypothesis: Hypothesis,
        result: ExperimentResult,
        extra: Optional[Dict[str, Any]] = None,
    ) -> None:
        record = {
            "ts": time.time(),
            "hypothesis": asdict(hypothesis),
            "result": asdict(result),
            "extra": extra or {},
        }
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")


_default_logger: Optional[DevScienceLogger] = None


def get_default_logger() -> DevScienceLogger:
    global _default_logger
    if _default_logger is None:
        _default_logger = DevScienceLogger()
    return _default_logger
