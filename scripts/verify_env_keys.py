#!/usr/bin/env python3
"""
Verify presence of Notion and ElevenLabs env keys without printing secrets.
Prints a simple status report and redacts values.
"""
import os
from typing import List, Optional

KEYS = [
    "NOTION_API_KEY",
    "NOTION_DATABASE_ID",
    "ELEVENLABS_API_KEY",
    "ELEVENLABS_VOICE_ID",
]


def redacted(val: Optional[str]) -> str:
    if not val:
        return "<missing>"
    if len(val) <= 6:
        return "***"
    return f"{val[:3]}***{val[-3:]}"


def main() -> int:
    print("Env keys status:")
    missing: List[str] = []
    for k in KEYS:
        v = os.getenv(k)
        is_set = bool(v)
        print(f"- {k}: {'SET' if is_set else 'MISSING'}", end="")
        if is_set:
            print(f" (value: {redacted(v)})")
        else:
            print()
            missing.append(k)
    if missing:
        print("\nMissing keys:")
        for k in missing:
            print(f"  - {k}")
        return 1
    print("\nAll keys present.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
