#!/usr/bin/env python3
"""
Convert GitHub Issue Comments to Bus v3 JSONL
==============================================

Reads GitHub issue comments JSON (from `gh api`) and extracts bus v3 messages
from fenced code blocks (```json, ```jsonc).

Usage:
    # Fetch issue comments
    gh api repos/A-iCan/AiCan_2.0/issues/525/comments --paginate > issue_525_raw.json

    # Convert to bus JSONL
    python tools/convert_issue_to_bus.py issue_525_raw.json > message_bus.jsonl

    # Or direct pipe
    gh api repos/A-iCan/AiCan_2.0/issues/525/comments --paginate | \
      python tools/convert_issue_to_bus.py - > message_bus.jsonl
"""

import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List


def extract_fenced_json_blocks(markdown: str) -> List[str]:
    """
    Extract JSON/JSONC fenced code blocks from markdown.

    Looks for:
    ```json
    {...}
    ```

    ```jsonc
    {...}
    ```
    """
    # Pattern: ```json or ```jsonc followed by content, then ```
    pattern = r'```(?:json|jsonc)\s*\n(.*?)\n```'
    matches = re.findall(pattern, markdown, re.DOTALL | re.MULTILINE)
    return matches


def parse_json_block(json_str: str) -> Dict[str, Any]:
    """
    Parse JSON block, handling JSONC comments.

    Returns:
        Parsed dict, or None if invalid
    """
    # Remove JSONC comments (// and /* */)
    # Simple approach: remove lines starting with //
    lines = []
    for line in json_str.split('\n'):
        stripped = line.strip()
        if not stripped.startswith('//'):
            lines.append(line)

    cleaned = '\n'.join(lines)

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        print(f"WARNING: Failed to parse JSON block: {e}", file=sys.stderr)
        print(f"  Block preview: {cleaned[:100]}...", file=sys.stderr)
        return None


def is_valid_bus_v3_message(msg: Dict[str, Any]) -> bool:
    """
    Check if message is valid bus v3 format.

    Minimal check:
    - Has 'schema' == 'v3'
    - Has required fields
    """
    if not isinstance(msg, dict):
        return False

    schema = msg.get("schema")
    if schema != "v3":
        return False

    # Check required fields
    required = ["kind", "role", "from", "to", "priority", "idempotency_key", "correlation_id", "ts"]
    for field in required:
        if field not in msg:
            print(f"WARNING: Missing required field '{field}' in message", file=sys.stderr)
            return False

    return True


def convert_issue_to_bus(issue_json: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Convert GitHub issue comments to bus v3 messages.

    Args:
        issue_json: List of comment objects from GitHub API

    Returns:
        List of valid bus v3 messages
    """
    bus_messages = []

    for comment in issue_json:
        body = comment.get("body", "")
        if not body:
            continue

        # Extract fenced JSON blocks
        json_blocks = extract_fenced_json_blocks(body)

        for block in json_blocks:
            msg = parse_json_block(block)
            if msg and is_valid_bus_v3_message(msg):
                bus_messages.append(msg)

    return bus_messages


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: python convert_issue_to_bus.py <issue_comments.json>", file=sys.stderr)
        print("       python convert_issue_to_bus.py - (read from stdin)", file=sys.stderr)
        sys.exit(1)

    input_path = sys.argv[1]

    # Read input
    if input_path == "-":
        input_data = sys.stdin.read()
    else:
        with open(input_path, "r", encoding="utf-8") as f:
            input_data = f.read()

    # Parse JSON
    try:
        issue_comments = json.loads(input_data)
    except json.JSONDecodeError as e:
        print(f"ERROR: Invalid JSON input: {e}", file=sys.stderr)
        sys.exit(2)

    # Handle both single comment object and array
    if isinstance(issue_comments, dict):
        issue_comments = [issue_comments]

    # Convert to bus messages
    bus_messages = convert_issue_to_bus(issue_comments)

    # Output as JSONL
    for msg in bus_messages:
        print(json.dumps(msg, separators=(",", ":")))

    # Summary to stderr
    print(f"✅ Extracted {len(bus_messages)} bus v3 messages from {len(issue_comments)} comments", file=sys.stderr)


if __name__ == "__main__":
    main()
