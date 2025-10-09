import os
import json
from datetime import datetime

LOG_DIR = os.path.expanduser('~/DevAge/s23g/logs')
os.makedirs(LOG_DIR, exist_ok=True)

# Create bash intrusion detection module
code = '''
def detect_bash_intrusion(task):
    forbidden = ["bash", "/bin/bash", "sh", "osascript", "do shell script"]
    for field in ["shell_command", "command", "exec", "script", "cmd", "execution_command"]:
        if field in task:
            val = str(task[field])
            for f in forbidden:
                if f in val:
                    return True, f"{field} contains forbidden '{f}'"
    entry = task.get("entry", "")
    for f in forbidden:
        if f in str(entry):
            return True, f"entry contains forbidden '{f}'"
    return False, None
'''

detector_path = os.path.expanduser('~/DevAge/s23g/tools/bash_detector.py')
with open(detector_path, 'w') as f:
    f.write(code)

print(f"Deployed: {detector_path}")
print("SUCCESS: Bash detection module created")
