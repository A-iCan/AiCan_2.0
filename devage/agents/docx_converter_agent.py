#!/usr/bin/env python3
'''DOCX Converter Agent - Extract .docx files for Master SOP v2.0 integration'''
import os
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path.home() / 'DevAge'
COORD_DIR = PROJECT_ROOT / 's23g' / 'coordination'

# Search for .docx files mentioned in Master SOP v2.0
docx_patterns = [
    'P1_Phase*.docx',
    'Phase*.docx',
    '*Master*.docx',
    '*SOP*.docx'
]

def find_docx_files():
    found = []
    for pattern in docx_patterns:
        result = subprocess.run(
            ['find', str(PROJECT_ROOT), '-name', pattern, '-type', 'f'],
            capture_output=True, text=True
        )
        files = [f for f in result.stdout.strip().split('\n') if f]
        found.extend(files)
    return found

def report_findings():
    docx_files = find_docx_files()
    
    report = {
        'schema': 'v2',
        'task_id': f'DOCX_CONVERSION_{datetime.now(timezone.utc).timestamp()}',
        'type': 'RESULT',
        'action': 'DOCX_FILES_LOCATED',
        'priority': 'P1_HIGH',
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'from': 'DOCX_CONVERTER_AGENT',
        'to': 'CD_EXECUTIVE',
        'payload': {
            'docx_files_found': docx_files,
            'count': len(docx_files),
            'next_action': 'USE_MCP_TOOLS_FOR_CONVERSION' if len(docx_files) > 0 else 'NO_FILES_FOUND',
            'note': 'Master SOP v2.0 references 3 .docx files needing conversion'
        }
    }
    
    output_file = COORD_DIR / f'AGENT_TO_CD_DOCX_ANALYSIS_{datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")}.json'
    with open(output_file, 'w') as f:
        json.dump(report, f, indent=2)
    
    print(f'✅ DOCX analysis complete: {output_file}')
    print(f'Files found: {len(docx_files)}')
    for f in docx_files:
        print(f'  - {f}')

if __name__ == '__main__':
    report_findings()
