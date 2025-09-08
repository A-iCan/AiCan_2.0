"""Log Tailer: pretty-print JSONL orchestrator logs with simple filters.

Usage:
  python -m aican.tools.log_tailer --file logs/orchestrator.jsonl --last 100 \
      --include message=phase_end --include workflow_id=wf_2025

This avoids shell tools like `tail` and works cross-platform.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Tuple


def parse_kv(pair: str) -> Tuple[str, str]:
    if "=" not in pair:
        raise argparse.ArgumentTypeError("Filter must be key=value")
    k, v = pair.split("=", 1)
    return k.strip(), v.strip()


def load_last_lines(path: Path, last: int) -> List[str]:
    # Efficient enough for modest log sizes; avoids OS-specific tail
    try:
        with path.open("r", encoding="utf-8") as f:
            lines = f.readlines()
        return lines[-last:] if last > 0 else lines
    except FileNotFoundError:
        return []


def match_filters(obj: Dict[str, Any], filters: List[Tuple[str, str]]) -> bool:
    for k, v in filters:
        # Try direct match or nested in 'aican' extra fields
        if str(obj.get(k, obj.get("aican", {}).get(k, ""))) != v:
            return False
    return True


def main(argv: Any = None) -> int:
    ap = argparse.ArgumentParser(
        description="Tail and pretty-print JSONL logs with filters"
    )
    ap.add_argument("--file", required=True, help="Path to JSONL log file")
    ap.add_argument(
        "--last", type=int, default=100, help="Number of last lines to read"
    )
    ap.add_argument(
        "--include",
        action="append",
        default=[],
        type=parse_kv,
        help="Filter as key=value; repeatable",
    )
    args = ap.parse_args(argv)

    path = Path(args.file)
    lines = load_last_lines(path, args.last)
    for ln in lines:
        ln = ln.strip()
        if not ln:
            continue
        try:
            obj = json.loads(ln)
        except json.JSONDecodeError:
            continue
        if args.include and not match_filters(obj, args.include):
            continue
        print(json.dumps(obj, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
