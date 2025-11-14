#!/usr/bin/env python3
"""
Process bus directive payloads for auto-PR creation.

This script handles various payload types from bus directive messages:
- JSON with file changes
- Code updates
- Configuration changes
"""

import sys
import json
from pathlib import Path
from typing import Dict, Any, List


def process_file_changes(changes: List[Dict[str, Any]]) -> None:
    """
    Process a list of file change directives.

    Each change should have:
    - action: 'create', 'update', 'delete'
    - path: file path relative to repo root
    - content: file content (for create/update)
    """
    for change in changes:
        action = change.get("action")
        file_path = Path(change.get("path", ""))
        content = change.get("content", "")

        if action == "create" or action == "update":
            print(f"{'Creating' if action == 'create' else 'Updating'} {file_path}")
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(content)

        elif action == "delete":
            print(f"Deleting {file_path}")
            if file_path.exists():
                file_path.unlink()
            else:
                print(f"  Warning: {file_path} does not exist")

        else:
            print(f"Unknown action: {action}")
            sys.exit(1)


def process_code_update(update: Dict[str, Any]) -> None:
    """
    Process a code update directive.

    Expected format:
    - file: target file path
    - operations: list of {'type': 'replace', 'old': '...', 'new': '...'}
    """
    file_path = Path(update.get("file", ""))

    if not file_path.exists():
        print(f"Error: {file_path} does not exist")
        sys.exit(1)

    content = file_path.read_text()
    operations = update.get("operations", [])

    for op in operations:
        op_type = op.get("type")

        if op_type == "replace":
            old_text = op.get("old", "")
            new_text = op.get("new", "")

            if old_text not in content:
                print(f"Warning: Could not find text to replace in {file_path}")
                print(f"  Looking for: {old_text[:50]}...")
                continue

            content = content.replace(old_text, new_text)
            print(f"Replaced text in {file_path}")

        elif op_type == "append":
            append_text = op.get("text", "")
            content += append_text
            print(f"Appended to {file_path}")

        elif op_type == "prepend":
            prepend_text = op.get("text", "")
            content = prepend_text + content
            print(f"Prepended to {file_path}")

        else:
            print(f"Unknown operation type: {op_type}")
            sys.exit(1)

    file_path.write_text(content)


def main():
    if len(sys.argv) != 2:
        print("Usage: process_directive_payload.py <payload.json>")
        sys.exit(1)

    payload_file = Path(sys.argv[1])

    if not payload_file.exists():
        print(f"Error: {payload_file} not found")
        sys.exit(1)

    try:
        payload = json.loads(payload_file.read_text())
    except json.JSONDecodeError as e:
        print(f"Error parsing JSON: {e}")
        sys.exit(1)

    directive_type = payload.get("type", "")

    if directive_type == "file_changes":
        changes = payload.get("changes", [])
        process_file_changes(changes)

    elif directive_type == "code_update":
        update = payload.get("update", {})
        process_code_update(update)

    elif directive_type == "batch":
        # Process multiple directive types in sequence
        for item in payload.get("items", []):
            if item.get("type") == "file_changes":
                process_file_changes(item.get("changes", []))
            elif item.get("type") == "code_update":
                process_code_update(item.get("update", {}))

    else:
        print(f"Unknown directive type: {directive_type}")
        print("Supported types: file_changes, code_update, batch")
        sys.exit(1)

    print("✅ Payload processed successfully")


if __name__ == "__main__":
    main()
