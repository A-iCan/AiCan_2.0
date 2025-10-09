
import json, sys
from pathlib import Path

def validate_outcome_lock(lock_path):
    lock = json.loads(Path(lock_path).read_text())
    required = ['spec', 'experiment_id', 'outcome_id', 'decision', 'golden_signals']
    missing = [k for k in required if k not in lock]
    valid_decision = lock.get('decision') in ['PASS', 'FAIL']
    return len(missing) == 0 and valid_decision

if __name__ == '__main__':
    result = validate_outcome_lock(sys.argv[1])
    sys.exit(0 if result else 1)
