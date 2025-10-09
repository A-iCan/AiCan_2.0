#!/usr/bin/env python3
import json, time, hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

class AiCanDevFramework:
    def __init__(self):
        self.outcomes = Path.home() / 'DevAge/s23g/outcomes'
        self.baseline = {'latency': 1.0, 'errors': 0}
        
    def test_hypothesis(self, h1, experiment_fn, metadata=None):
        lock_id = hashlib.md5(h1.encode()).hexdigest()[:8]
        baseline = self.baseline.copy()
        
        try:
            result = experiment_fn()
        except Exception as e:
            return 'PRUNED_ERROR'
        
        if result.get('latency', 999) > baseline.get('latency', 1) * 1.05:
            return 'PRUNED_REGRESSION'
        
        self.baseline = result
        (self.outcomes / f'H0M_{lock_id}_{int(time.time())}.json').write_text(
            json.dumps({'lock_id': lock_id, 'h1': h1, 'result': result}, indent=2))
        return 'KEPT'
    
    def rapid_parallel(self, hypotheses, experiment_fns, max_workers=4):
        with ThreadPoolExecutor(max_workers=max_workers) as ex:
            results = list(ex.map(lambda x: self.test_hypothesis(x[0], x[1]), 
                                 zip(hypotheses, experiment_fns)))
        return results

if __name__ == '__main__':
    print('✅ AiCan Dev Framework v2')
