#!/usr/bin/env python3
"""
Fix CU Agent Name Abbreviation

Convert "CU" to "Cursor User Agent" in message bus.
Part of Option A completion (SOP v24.1 compliance).
"""

import json
import sys
from pathlib import Path


def fix_cu_abbreviation(input_file: Path, output_file: Path) -> dict:
    """Fix CU agent abbreviation violations."""
    stats = {'total': 0, 'fixed': 0, 'errors': 0}

    with open(input_file, 'r') as infile:
        with open(output_file, 'w') as outfile:
            for line in infile:
                if not line.strip():
                    continue

                stats['total'] += 1

                try:
                    msg = json.loads(line)

                    # Fix CU abbreviation
                    if msg.get('from') == 'CU':
                        msg['from'] = 'Cursor User Agent'

                    outfile.write(json.dumps(msg) + '\n')
                    if msg.get('from') == 'Cursor User Agent':
                        stats['fixed'] += 1

                except json.JSONDecodeError:
                    stats['errors'] += 1
                    outfile.write(line)

    return stats


if __name__ == '__main__':
    input_file = Path('/Users/nguythe/DevAge/bus/message_bus.jsonl')
    output_file = Path('/Users/nguythe/DevAge/bus/message_bus_fixed.jsonl')

    print(f"[FIX-CU] Fixing CU abbreviations in: {input_file}")
    stats = fix_cu_abbreviation(input_file, output_file)

    print(f"[FIX-CU] Total messages: {stats['total']}")
    print(f"[FIX-CU] Fixed: {stats['fixed']}")
    print(f"[FIX-CU] Errors: {stats['errors']}")

    if stats['fixed'] > 0:
        # Backup and replace
        import subprocess
        subprocess.run(['cp', str(input_file), str(input_file) + '.backup.cu-fix'], check=True)
        subprocess.run(['mv', str(output_file), str(input_file)], check=True)
        print(f"[FIX-CU] ✅ Replaced original file")
    else:
        print(f"[FIX-CU] No CU abbreviations found to fix")
