#!/usr/bin/env python3
'''Disk Cleanup Executor - Execute cleanup after CD approval'''
import subprocess
from pathlib import Path

def execute_cleanup():
    '''Execute safe cleanup of cache directories'''
    cleanup_targets = [
        Path.home() / 'Library' / 'Caches',
        Path.home() / '.cache',
    ]
    
    print('⚠️  Cleanup requires user approval - preparing cleanup plan...')
    for target in cleanup_targets:
        if target.exists():
            size = subprocess.run(
                ['du', '-sh', str(target)],
                capture_output=True, text=True
            ).stdout.split()[0]
            print(f'Target: {target} ({size})')
    
    print('\nRecommended command:')
    print('rm -rf ~/Library/Caches/* ~/.cache/*')
    print('\n⚠️  Execute ONLY after user approval')

if __name__ == '__main__':
    execute_cleanup()
