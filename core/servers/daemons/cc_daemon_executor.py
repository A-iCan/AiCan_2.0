#!/usr/bin/env python3
import os, time, json, subprocess, threading, queue
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path.home() / 'DevAge'
CMD_DIR = ROOT / 's23g' / 'coordination' / 'commands'
OUTCOME_DIR = ROOT / 's23g' / 'outcomes'
LOG_DIR = ROOT / 's23g' / 'logs'

CMD_DIR.mkdir(parents=True, exist_ok=True)
OUTCOME_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)

task_queue = queue.Queue()

def execute_intent(intent_path):
    with open(intent_path) as f:
        obj = json.load(f)
    cmd = obj.get('shell_command')
    exp_id = intent_path.stem
    
    log_path = LOG_DIR / f'exec_{exp_id}.log'
    outcome_path = OUTCOME_DIR / f'outcome_{exp_id}.json'
    
    time_start = time.time()
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=300)
        exit_code = result.returncode
        stdout = result.stdout
        stderr = result.stderr
    except Exception as e:
        exit_code = -1
        stdout = ''
        stderr = str(e)
    
    latency_ms = int((time_start - intent_path.stat().st_mtime) * 1000)
    
    log_path.write_text(f'CMD: {cmd}\nEXIT: {exit_code}\nSTDOUT:\n{stdout}\nSTDERR:\n{stderr}')
    
    outcome = {
        'experiment_id': exp_id,
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'exit_code': exit_code,
        'latency_ms': latency_ms,
        'status': 'PASS' if exit_code == 0 else 'FAIL'
    }
    outcome_path.write_text(json.dumps(outcome, indent=2))
    print(f'[{datetime.now().strftime("%H:%M:%S")}] Executed {exp_id}: {outcome["status"]}')

def worker():
    while True:
        intent_path = task_queue.get()
        try:
            execute_intent(intent_path)
        except Exception as e:
            print(f'Error: {e}')
        task_queue.task_done()

def dispatcher():
    for _ in range(2):
        threading.Thread(target=worker, daemon=True).start()
    
    seen = set()
    print(f'CC Daemon Executor active: watching {CMD_DIR}')
    while True:
        for f in CMD_DIR.glob('*.json'):
            if f not in seen:
                seen.add(f)
                task_queue.put(f)
        time.sleep(1)

if __name__ == '__main__':
    dispatcher()
