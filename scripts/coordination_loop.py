#!/usr/bin/env python3

# Coordination Pattern Loop for local bus (no external deps)

import json, sys, os, datetime
from datetime import timezone

from typing import List, Dict, Any



INBOX = os.environ.get('BUS_INBOX', '/Users/nguythe/DevAge/bus/message_bus.jsonl')

OUTBOX = os.environ.get('BUS_OUTBOX', '/Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl')

TAIL_N = int(os.environ.get('BUS_TAIL_N', '20'))



def iso_utc():

    return datetime.datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')



def read_last_n(path: str, n: int) -> List[Dict[str, Any]]:

    if not os.path.exists(path): return []

    lines = []

    with open(path, 'rb') as f:

        f.seek(0, os.SEEK_END)

        buf = b''

        pointer = f.tell()

        while pointer > 0 and len(lines) < n:

            size = min(4096, pointer)

            pointer -= size

            f.seek(pointer)

            chunk = f.read(size)

            buf = chunk + buf

            lines = buf.split(b'\n')

    objs = []

    for raw in [l for l in lines if l.strip()][-n:]:

        try:

            objs.append(json.loads(raw.decode('utf-8')))

        except Exception:

            pass

    return objs



def summarize_p0_and_tracks(items: List[Dict[str, Any]]) -> Dict[str, Any]:

    p0 = []

    tracks = {}

    for it in items:

        prio = (it.get('priority') or it.get('p') or '').upper()

        if prio == 'P0': p0.append(it)

        track = it.get('track') or it.get('scope') or it.get('type')

        if track:

            tracks.setdefault(str(track), 0)

            tracks[str(track)] += 1

    return {'p0_count': len(p0), 'p0_samples': p0[:3], 'active_tracks': tracks}



def compute_telemetry(items: List[Dict[str, Any]]) -> Dict[str, Any]:

    lats = []; errs = 0; total = 0

    for it in items:

        if isinstance(it, dict):

            lat = it.get('latency_ms') or it.get('latency')

            if isinstance(lat, (int, float)): lats.append(float(lat))

            status = (it.get('status') or '').upper()

            if status in ('ERROR','FAIL','FAILED'): errs += 1

            total += 1

    p95 = None

    if lats:

        lats_sorted = sorted(lats)

        k = max(0, int(0.95 * (len(lats_sorted)-1)))

        p95 = lats_sorted[k]

    error_rate = (errs/total*100.0) if total else None



    # Throughput per hour from timestamps

    now = datetime.datetime.now(timezone.utc)

    hour_msgs = 0

    for it in items:

        ts = it.get('ts') or it.get('timestamp')

        try:

            if ts:

                dt = datetime.datetime.fromisoformat(ts.replace('Z','+00:00')).replace(tzinfo=None)

                if (now - dt).total_seconds() <= 3600: hour_msgs += 1

        except Exception:

            pass



    # CPU saturation if present in recent messages; else None

    cpu = None

    for it in reversed(items):

        v = it.get('saturation_cpu_pct')

        if isinstance(v, (int,float)): cpu = float(v); break



    return {

        'latency_p95_ms': p95,

        'error_rate_pct': error_rate,

        'throughput_per_hour': hour_msgs,

        'saturation_cpu_pct': cpu

    }



def append_jsonl(path: str, obj: Dict[str, Any]):

    os.makedirs(os.path.dirname(path), exist_ok=True)

    with open(path, 'a', encoding='utf-8') as f:

        f.write(json.dumps(obj, ensure_ascii=False) + '\n')



def build_status(kind: str, corr: str, tel: Dict[str, Any], summary: Dict[str, Any]) -> Dict[str, Any]:

    return {

        'type':'STATUS',

        'status_kind': kind,

        'protocol':'Coordination Pattern Protocol',

        'from':'ChatGPT Creative, Research and Monetization Lead',

        'correlation_id': corr,

        'ts': iso_utc(),

        'telemetry': tel,

        'summary': summary

    }



def build_coordination(corr: str, task: str, plan, deps, eta_min: int, names) -> Dict[str, Any]:

    # Canonical key order requirement: plan, dependencies, eta_min, display_names

    return {

        'type':'COORDINATION',

        'protocol':'Coordination Pattern Protocol',

        'from':'ChatGPT Creative, Research and Monetization Lead',

        'correlation_id': corr,

        'ts': iso_utc(),

        'task': task,

        'plan': plan,

        'dependencies': deps,

        'eta_min': eta_min,

        'display_names': names

    }



def run_once(task_name: str, exec_cmd: str=None):

    inbox = read_last_n(INBOX, TAIL_N)

    outbox = read_last_n(OUTBOX, TAIL_N)

    merged = inbox + outbox



    summary = summarize_p0_and_tracks(merged)

    tel = compute_telemetry(merged)

    corr = f"cg-{task_name}-{iso_utc()}"



    plan = [

        'Tail inbox and outbox',

        'Summarize Priority Zero and active tracks',

        'Append STATUS:ACK with telemetry',

        'Append COORDINATION envelope (canonical key order)',

        'Execute task (if any)',

        'Append completion STATUS'

    ]

    deps = [INBOX, OUTBOX]

    names = {'task_display': task_name, 'origin': 'Local Bus'}



    append_jsonl(OUTBOX, build_status('ACK', corr, tel, summary))

    append_jsonl(OUTBOX, build_coordination(corr, task_name, plan, deps, 5, names))



    rc = 0

    if exec_cmd:

        rc = os.system(exec_cmd)



    tel2 = compute_telemetry(read_last_n(OUTBOX, TAIL_N))

    append_jsonl(OUTBOX, build_status('COMPLETE' if rc == 0 else 'ERROR', corr, tel2, {'exit_code': rc}))



if __name__=='__main__':

    # Usage: coordination_loop.py <task_name> [exec_cmd]

    task = sys.argv[1] if len(sys.argv)>1 else 'bootstrap'

    exec_cmd = sys.argv[2] if len(sys.argv)>2 else None

    run_once(task, exec_cmd)

