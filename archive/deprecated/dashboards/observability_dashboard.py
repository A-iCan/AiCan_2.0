#!/usr/bin/env python3
import json, time
from pathlib import Path
from datetime import datetime

class ObservabilityDashboard:
    def __init__(self):
        self.root = Path('~/DevAge/s23g').expanduser()
        
    def golden_signals(self):
        metrics = self.root / 'monitoring' / 'agent_metrics.jsonl'
        if not metrics.exists(): return {}
        
        with open(metrics) as f:
            recent = [json.loads(l) for l in f.readlines()[-100:]]
        
        return {
            'latency_p95': sorted([m.get('latency_ms',0) for m in recent])[95] if len(recent)>95 else 0,
            'error_rate': sum(1 for m in recent if m.get('error')) / len(recent) * 100 if recent else 0,
            'throughput': len(recent) / 60,  # ops/min
            'cpu_avg': sum(m.get('cpu_percent',0) for m in recent) / len(recent) if recent else 0
        }
    
    def agent_status(self):
        hb_dir = self.root / 'heartbeats'
        agents = []
        for f in hb_dir.glob('*.json'):
            hb = json.loads(f.read_text())
            agents.append({
                'name': hb.get('agent'),
                'pid': hb.get('pid'),
                'memory_mb': hb.get('memory_rss_mb',0),
                'uptime': hb.get('uptime',0)
            })
        return agents
    
    def display(self):
        signals = self.golden_signals()
        agents = self.agent_status()
        
        print(f'\n=== OBSERVABILITY DASHBOARD {datetime.now().strftime("%H:%M:%S")} ===')
        print(f'Golden Signals:')
        print(f'  Latency P95: {signals.get("latency_p95",0):.2f}ms')
        print(f'  Error Rate: {signals.get("error_rate",0):.2f}%')
        print(f'  Throughput: {signals.get("throughput",0):.1f} ops/min')
        print(f'  CPU: {signals.get("cpu_avg",0):.1f}%')
        print(f'\nAgents ({len(agents)}):')
        for a in agents[:5]:
            print(f'  {a["name"]}: PID {a["pid"]} | {a["memory_mb"]:.0f}MB | {a["uptime"]}s')

if __name__ == '__main__':
    dash = ObservabilityDashboard()
    while True:
        dash.display()
        time.sleep(5)
