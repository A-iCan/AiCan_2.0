#!/usr/bin/env python3
import re, shutil
from pathlib import Path

def fix_file(path):
    with open(path) as f:
        content = f.read()
    
    # Pattern: logger.debug(f"...") -> logger.debug("...", vars)
    pattern = r'logger\.(\w+)\(f["\']([^"\']*)\{([^}]+)\}([^"\']*)["\'](.*?)\)'
    
    def replace(m):
        level, pre, var, post, rest = m.groups()
        return f'logger.{level}("{pre}%s{post}", {var}{rest})'
    
    fixed = re.sub(pattern, replace, content)
    
    if fixed != content:
        shutil.copy(path, f'{path}.bak')
        with open(path, 'w') as f:
            f.write(fixed)
        return True
    return False

root = Path('~/DevAge/s23g').expanduser()
fixed_count = 0
for f in root.glob('**/*.py'):
    try:
        if fix_file(f):
            fixed_count += 1
    except: pass

print(f'Fixed {fixed_count} files')
