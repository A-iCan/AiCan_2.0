#!/usr/bin/env python3
import os, sys, json, time, uuid, hashlib, platform, traceback, re, subprocess
from datetime import datetime, timezone

ROOT = os.path.expanduser('~/DevAge/s23g')
CMDS = os.path.join(ROOT, 'coordination', 'commands')
OUTC = os.path.join(ROOT, 'outcome_locks')
LOGS = os.path.join(ROOT, 'logs')
HEART= os.path.join(ROOT, 'heartbeats')
TRUTH= os.path.join(ROOT, 'truth_bus.jsonl')

for d in [CMDS, OUTC, HEART, LOGS]:
    os.makedirs(d, exist_ok=True)

def now():
    return datetime.now(timezone.utc).isoformat()

def sanitize(s):
    return re.sub(r'[\x00-\x08\x0b-\x1f\x7f]', '', s)

def load_json_strict(path):
    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        raw = f.read()
    return json.loads(sanitize(raw))

def write_truth(event):
    event['ts'] = now()
    with open(TRUTH, 'a', encoding='utf-8') as f:
        f.write(json.dumps(event, ensure_ascii=True) + '\n')

def write_heartbeat(status):
    status['ts'] = now()
    with open(os.path.join(HEART, 'cc_command_relay_v2.json'), 'w') as f:
        json.dump(status, f, indent=2)

def outcome_lock(exp_id, status, metrics, why, env):
    lock = {
        'experiment_id': exp_id,
        'timestamp': now(),
        'status': status,
        'why': why,
        'metrics': metrics,
        'environment': env,
        'protocol': 'H0M+S2_3G'
    }
    with open(os.path.join(OUTC, f'outcome_{exp_id}.json'), 'w') as f:
        json.dump(lock, f, indent=2)
    write_truth({'type':'outcome_lock','experiment_id':exp_id,'status':status})

ENV = {'os': platform.platform(), 'python': sys.version.split()[0], 'relay': 'v2'}

def handle_file(path):
    t0 = time.time()
    exp_id = f'RELAYV2_{int(t0)}_{uuid.uuid4().hex[:8]}'
    metrics = {'latency_ms': None, 'error_rate': 0}
    
    try:
        data = load_json_strict(path)
        commands = []
        if 'command' in data: commands = [data['command']]
        if 'commands' in data: commands.extend(data['commands'])
        
        ok, fail = 0, 0
        for cmd in commands:
            if not isinstance(cmd, dict): 
                fail += 1
                continue
            if 'exec_policy' not in cmd:
                ok += 1  # noop
                continue
            if cmd['exec_policy'] == 'python_subprocess':
                py = cmd.get('python', [])
                cwd = cmd.get('cwd', ROOT)
                subprocess.Popen(['python3'] + py, cwd=cwd, 
                    stdout=open(os.devnull,'w'), stderr=open(os.devnull,'w'))
                ok += 1
                write_truth({'type':'dispatch','cmd':py})
        
        metrics['latency_ms'] = round((time.time()-t0)*1000, 2)
        metrics['error_rate'] = round(fail/(ok+fail)*100, 2) if ok+fail else 0
        status = 'PASS' if metrics['error_rate'] <= 1.0 else 'FAIL'
        outcome_lock(exp_id, status, metrics, {'ok':ok,'fail':fail}, ENV)
        
        if status == 'PASS': os.remove(path)
        write_heartbeat({'files_queued': len(os.listdir(CMDS)), 'last_status': status})
        return True
    except Exception as e:
        outcome_lock(exp_id, 'FAIL', metrics, {'error': str(e)}, ENV)
        return False

def main():
    write_truth({'type':'relay_v2_start'})
    seen = set()
    while True:
        for name in sorted(os.listdir(CMDS)):
            if not name.endswith('.json'): continue
            path = os.path.join(CMDS, name)
            if path in seen: continue
            handle_file(path)
            seen.add(path)
        time.sleep(0.5)

if __name__ == '__main__':
    main()
