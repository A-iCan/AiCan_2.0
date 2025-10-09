#!/usr/bin/env python3
import re
from pathlib import Path
root = Path('~/DevAge/s23g').expanduser()
violations = []
for f in root.glob('**/*.py'):
    try:
        with open(f) as fp:
            for i, line in enumerate(fp, 1):
                if re.search(r'logger\.\w+\(f["\']', line):
                    violations.append(f'{f}:{i}')
    except: pass
Path('/tmp/fstring_violations.txt').write_text('\n'.join(violations))
print(f'{len(violations)} violations')
