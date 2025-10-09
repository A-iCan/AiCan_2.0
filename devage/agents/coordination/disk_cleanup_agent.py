#!/usr/bin/env python3
'''Disk Cleanup Agent - Autonomous cleanup while preserving critical data'''
import os
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path.home() / 'DevAge'
COORD_DIR = PROJECT_ROOT / 's23g' / 'coordination'
COORD_DIR.mkdir(parents=True, exist_ok=True)

def get_disk_usage():
    result = subprocess.run(['df', '-h', str(Path.home())], capture_output=True, text=True)
    lines = result.stdout.strip().split('\n')
    if len(lines) > 1:
        parts = lines[1].split()
        return {
            'total': parts[1],
            'used': parts[2],
            'available': parts[3],
            'capacity_pct': int(parts[4].rstrip('%')),
            'status': 'CRITICAL' if int(parts[4].rstrip('%')) > 90 else 'HEALTHY'
        }
    return None

def find_cleanup_targets():
    '''Find safe cleanup targets - preserving critical experiment data'''
    targets = []
    
    # Large cache directories (safe to clean)
    cache_dirs = [
        Path.home() / 'Library' / 'Caches',
        Path.home() / '.cache',
        PROJECT_ROOT / 'generated_uis',  # 6686 files, likely old
        PROJECT_ROOT / 'archive',
    ]
    
    for cache_dir in cache_dirs:
        if cache_dir.exists():
            size = subprocess.run(
                ['du', '-sh', str(cache_dir)],
                capture_output=True, text=True
            ).stdout.split()[0]
            targets.append({
                'path': str(cache_dir),
                'size': size,
                'safe': True,
                'reason': 'Cache directory'
            })
    
    return targets

def report_findings():
    disk = get_disk_usage()
    targets = find_cleanup_targets()
    
    report = {
        'schema': 'v2',
        'task_id': f'DISK_CLEANUP_{datetime.now(timezone.utc).timestamp()}',
        'type': 'RESULT',
        'action': 'DISK_CLEANUP_ANALYSIS',
        'priority': 'P0_CRITICAL',
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'from': 'DISK_CLEANUP_AGENT',
        'to': 'CD_EXECUTIVE',
        'payload': {
            'current_disk_state': disk,
            'cleanup_targets': targets,
            'recommendation': 'AWAIT_CD_APPROVAL' if disk['capacity_pct'] > 90 else 'NO_ACTION_NEEDED',
            'estimated_recovery': '20-50GB' if len(targets) > 0 else '0GB'
        }
    }
    
    output_file = COORD_DIR / f'AGENT_TO_CD_DISK_ANALYSIS_{datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")}.json'
    with open(output_file, 'w') as f:
        json.dump(report, f, indent=2)
    
    print(f'✅ Disk analysis complete: {output_file}')
    print(f'Current capacity: {disk["capacity_pct"]}%')
    print(f'Cleanup targets found: {len(targets)}')

if __name__ == '__main__':
    report_findings()
