import os, json, tempfile, shutil, glob
from atomic_json import atomic_write

DATA = os.path.expanduser('~/DevAge')
TEST_DIR = os.path.join(DATA, 'test_cycles_fixed')
os.makedirs(TEST_DIR, exist_ok=True)

files = glob.glob(os.path.join(DATA, 'test_cycle_*.json'))
repaired, failed = 0, 0

for f in files:
    try:
        with open(f) as infile:
            content = infile.read().strip()
            if content and (content[0] in '{['):
                data = json.loads(content)
                atomic_write(os.path.join(TEST_DIR, os.path.basename(f)), data)
                repaired += 1
            else:
                failed += 1
    except:
        failed += 1

print(f"✅ Repaired: {repaired}, Failed: {failed}")
