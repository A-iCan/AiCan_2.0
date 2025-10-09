
import json, uuid, time
from datetime import datetime, timezone
from pathlib import Path

def write_outcome(root, exp_id, decision, signals):
    assert decision in ('PASS', 'FAIL')
    lock = {
        'experiment_id': exp_id,
        'decision': decision,
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'golden_signals': signals,
        'schema': 'S23G_v1'
    }
    fn = Path(root) / 'outcome_locks' / f'{exp_id}_{uuid.uuid4().hex[:8]}.json'
    fn.write_text(json.dumps(lock, indent=2))
    return str(fn)
