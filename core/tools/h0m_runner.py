#!/usr/bin/env python3
import sys, time, json, psutil, argparse
from datetime import datetime, timezone
from pathlib import Path

class H0MRunner:
    def __init__(self, mode, iterations, agent_name):
        self.mode = mode
        self.iterations = iterations
        self.agent = agent_name
        self.metrics = []
        
    def capture_golden_signals(self, iteration):
        proc = psutil.Process()
        mem = proc.memory_info()
        return {
            'iteration': iteration,
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'latency_ms': None,  # Captured by agent
            'error_count': 0,
            'memory_rss_mb': mem.rss / 1024 / 1024,
            'cpu_percent': proc.cpu_percent(interval=0.1)
        }
    
    def run(self):
        start_mem = psutil.Process().memory_info().rss / 1024 / 1024
        
        for i in range(self.iterations):
            signals = self.capture_golden_signals(i)
            self.metrics.append(signals)
            time.sleep(0.1)
        
        end_mem = psutil.Process().memory_info().rss / 1024 / 1024
        
        outcome = {
            'experiment_id': f'H0M_AGENT_V2_20251006_145400_{self.mode}',
            'mode': self.mode,
            'agent': self.agent,
            'n_samples': len(self.metrics),
            'golden_signals_summary': {
                'memory_growth_mb': end_mem - start_mem,
                'avg_cpu': sum(m['cpu_percent'] for m in self.metrics) / len(self.metrics)
            },
            'raw_metrics': self.metrics
        }
        
        Path(f'~/DevAge/s23g/experiments/H0M_{self.mode.upper()}_OUTCOME_20251006.json').expanduser().write_text(json.dumps(outcome, indent=2))
        print(f'{self.mode} complete: {len(self.metrics)} samples')

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', required=True)
    parser.add_argument('--iterations', type=int, required=True)
    parser.add_argument('--agent', required=True)
    args = parser.parse_args()
    H0MRunner(args.mode, args.iterations, args.agent).run()
