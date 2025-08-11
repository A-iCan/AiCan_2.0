"""Validate environment placeholders in YAML configs.

Scans YAML files for ${VAR} patterns and reports missing environment vars.

Usage:
  PYTHONPATH=. python3 aican/tools/config_env_check.py [configs/aios_workflow_config.yaml]
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from typing import List, Tuple


PLACEHOLDER = re.compile(r"\$\{([A-Z0-9_]+)\}")


def scan_file(path: Path) -> List[Tuple[str, bool]]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    vars_ = set(m.group(1) for m in PLACEHOLDER.finditer(text))
    return [(v, (os.getenv(v) is not None)) for v in sorted(vars_)]


def main() -> int:
    args = sys.argv[1:] or ["configs/aios_workflow_config.yaml"]
    base = Path(__file__).resolve().parents[2]  # repo root (AiCan_2.0)
    exit_code = 0
    for rel in args:
        p = base / rel
        if not p.exists():
            print(f"MISSING: {rel}")
            exit_code = 2
            continue
        print(f"Checking {rel}...")
        rows = scan_file(p)
        missing = [v for v, ok in rows if not ok]
        if missing:
            exit_code = 1
            print("Missing env vars:")
            for v in missing:
                print(f"  - {v}")
        else:
            print("All placeholders resolved via environment.")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())

