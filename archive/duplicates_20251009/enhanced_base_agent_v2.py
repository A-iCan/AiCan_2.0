#!/usr/bin/env python3
import os, sys, time, json, signal, sqlite3, gc, threading, tracemalloc
from datetime import datetime, timezone
from pathlib import Path
import psutil

class EnhancedAutonomousAgent:
    def __init__(self, name, root_dir='~/DevAge/s23g'):
        self.name = name
        self.root = Path(root_dir).expanduser()
        tracemalloc.start()
        gc.disable()
        gc.set_threshold(50000, 100, 100)
        self.process = psutil.Process()
        self._init()
    
    def _init(self):
        # Core setup
        self.db = self.root / 'monitoring' / f'{self.name}.db'
        self.start_time = time.time()
        self.iterations = 0
        signal.signal(signal.SIGTERM, lambda s,f: self._shutdown())
        self._start_gc_loop()
    
    def _start_gc_loop(self):
        def gc_cycle():
            gc.collect()
            threading.Timer(300, gc_cycle).start()
        gc_cycle()
    
    def _truth_gate_heartbeat(self):
        mem = self.process.memory_info()
        hb = {
            'agent': self.name,
            'pid': os.getpid(),
            'memory_rss_mb': mem.rss / 1024 / 1024,
            'cpu_percent': self.process.cpu_percent(),
            'timestamp': datetime.now(timezone.utc).isoformat()
        }
        path = self.root / 'heartbeats' / f'{self.name}.json'
        path.parent.mkdir(exist_ok=True)
        with open(path, 'w') as f:
            json.dump(hb, f)
