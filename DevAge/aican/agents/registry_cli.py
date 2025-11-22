#!/usr/bin/env python3
"""
Registry CLI
Operational helper to query agent metadata via the optimized registry and
inspect/reset in-process counters.
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import List

from .registry import (
    get_agent_metadata,
    get_registry_counters,
    reset_registry_counters,
    set_legacy_registry,
    clear_legacy_registry,
)


def parse_args(argv: List[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Agent Registry CLI")
    parser.add_argument(
        "agent_ids",
        nargs="*",
        help="Agent IDs to lookup (e.g., H59_PRODUCT_AGENT, H64_FACEBOOK_AGENT)",
    )
    parser.add_argument(
        "--show-counters",
        action="store_true",
        help="Display current fast_path/fallback counters",
    )
    parser.add_argument(
        "--reset-counters",
        action="store_true",
        help="Reset counters before performing any lookups",
    )
    parser.add_argument(
        "--legacy-map",
        type=str,
        default="",
        help='Optional JSON string to set a legacy registry map, e.g. \'{"H10_NON_MONETIZATION":{"class":"Other","path":"agents.other"}}\'',
    )
    parser.add_argument(
        "--clear-legacy",
        action="store_true",
        help="Clear any previously set legacy registry map",
    )
    return parser.parse_args(argv)


def main(argv: List[str]) -> int:
    args = parse_args(argv)

    if args.clear_legacy:
        clear_legacy_registry()
    if args.legacy_map:
        try:
            legacy = json.loads(args.legacy_map)
            if not isinstance(legacy, dict):
                raise ValueError("legacy_map must be a JSON object")
            set_legacy_registry(legacy)  # type: ignore[arg-type]
        except Exception as exc:
            print(f"Failed to parse legacy_map: {exc}", file=sys.stderr)
            return 2

    if args.reset_counters:
        reset_registry_counters()

    if args.agent_ids:
        for agent_id in args.agent_ids:
            meta = get_agent_metadata(agent_id)
            print(json.dumps({"agent_id": agent_id, "metadata": meta}, separators=(",", ":")))

    if args.show_counters:
        print(json.dumps({"counters": get_registry_counters()}, separators=(",", ":")))

    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))


