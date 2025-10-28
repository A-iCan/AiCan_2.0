#!/usr/bin/env python3
"""
Extract fenced ```bus block from GitHub comment body.

Reads from stdin, extracts first ```bus ... ``` block, validates JSON,
checks required fields, and outputs canonical JSON to stdout.

Required fields: type, target_path, body, correlation_id

Usage:
  echo "$COMMENT_BODY" | python3 extract_bus_block.py > /tmp/envelope.json
"""
import sys
import json
import re

def main():
    src = sys.stdin.read()
    
    # Extract first ```bus ... ``` block
    pattern = r'```bus\s*\n([\s\S]*?)\n```'
    match = re.search(pattern, src, re.IGNORECASE)
    
    if not match:
        print("::error::No ```bus block found in comment", file=sys.stderr)
        sys.exit(1)
    
    raw = match.group(1).strip()
    
    # Parse JSON
    try:
        obj = json.loads(raw)
    except Exception as e:
        print(f"::error::Invalid JSON in bus block: {e}", file=sys.stderr)
        sys.exit(2)
    
    # Validate required fields (varies by type)
    required_always = ["type", "correlation_id"]
    
    # DIRECTIVE messages need target_path and body
    if obj.get("type") == "DIRECTIVE":
        required_always.extend(["target_path", "body"])
    
    # STATUS messages don't need target_path
    # All messages need correlation_id for tracking
    
    missing = [k for k in required_always if k not in obj]
    if missing:
        print(f"::error::Missing required fields for type '{obj.get('type')}': {missing}", file=sys.stderr)
        sys.exit(3)
    
    # Output canonical JSON (sorted keys, compact)
    output = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    print(output)
    sys.exit(0)

if __name__ == "__main__":
    main()

