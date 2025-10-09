# AiCan Bootstrap: Relay v2.1 + H0M Validation (Python-only, no bash)
# Run as: python3 relay_v2_1_bootstrap.py

import os, sys, json, time, uuid, platform, traceback, signal, atexit
import subprocess
from datetime import datetime, timezone

ROOT = os.path.expanduser("~/DevAge/s23g")
TOOLS = os.path.join(ROOT, "tools")
LOGS = os.path.join(ROOT, "logs")
COORD = os.path.join(ROOT, "coordination")
CMDS  = os.path.join(COORD, "commands")
OUTC  = os.path.join(ROOT, "outcome_locks")
HEART = os.path.join(ROOT, "heartbeats")
TRUTH = os.path.join(ROOT, "truth_bus.jsonl")
for p in (TOOLS, LOGS, CMDS, OUTC, HEART):
    os.makedirs(p, exist_ok=True)
open(TRUTH, "a").close()

def now():
    return datetime.now(timezone.utc).isoformat()

def write(path, content, mode=0o755):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    os.chmod(path, mode)
    return path

def truth(ev: dict):
    ev = dict(ev); ev["ts"] = now()
    with open(TRUTH, "a", encoding="utf-8") as f:
        f.write(json.dumps(ev, ensure_ascii=True, separators=(",",":")) + "\n")

# --- Relay v2.1 source (minimal, embeds decision+signals+no-bash+compat) ---
RELAY_PATH = os.path.join(TOOLS, "cc_command_relay_v2_1.py")
RELAY_SRC = r'''#!/usr/bin/env python3
import os, sys, json, time, uuid, re, platform, subprocess, traceback
from datetime import datetime, timezone

ROOT=os.path.expanduser("~/DevAge/s23g")
CMDS=os.path.join(ROOT,"coordination","commands")
OUTC=os.path.join(ROOT,"outcome_locks")
HEART=os.path.join(ROOT,"heartbeats")
TRUTH=os.path.join(ROOT,"truth_bus.jsonl")
os.makedirs(CMDS,exist_ok=True); os.makedirs(OUTC,exist_ok=True)
os.makedirs(HEART,exist_ok=True)

LAT_P95_MS_MAX=500.0
ERR_RATE_MAX=1.0
ENV={"os":platform.platform(),"python":sys.version.split()[0],"host":platform.node(),"relay":"v2.1"}

def now(): return datetime.now(timezone.utc).isoformat()
def sanitize(s:str): return re.sub(r'[\x00-\x08\x0b-\x1f\x7f]', '', s)

def load_json(path):
    raw=open(path,"r",encoding="utf-8",errors="ignore").read()
    return json.loads(sanitize(raw))

def truth(ev):
    ev=dict(ev); ev["ts"]=now()
    with open(TRUTH,"a",encoding="utf-8") as f:
        f.write(json.dumps(ev,separators=(",",":"))+"\n")

def heartbeat(**k):
    k["ts"]=now()
    open(os.path.join(HEART,"cc_command_relay_v2.json"),"w",encoding="utf-8").write(json.dumps(k,indent=2))

def outcome_lock(exp_id, decision, metrics, why):
    lock={
        "experiment_id":exp_id,
        "timestamp":now(),
        "decision":decision,
        "golden_signals":metrics,
        "s2_3g":{"source":"cc_command_relay","scope":"task_batch","signal":metrics,
                 "guardrails":{"latency_p95_ms_max":LAT_P95_MS_MAX,"error_rate_pct_max":ERR_RATE_MAX}},
        "environment":ENV,
        "why":why
    }
    path=os.path.join(OUTC,f"outcome_{exp_id}.json")
    open(path,"w",encoding="utf-8").write(json.dumps(lock,indent=2))
    truth({"type":"outcome_lock","experiment_id":exp_id,"decision":decision,"metrics":metrics})
    return path

def to_items(env):
    items=[]
    if "command" in env: items.append(env["command"])
    for k in ("commands","commands_to_execute","tasks","batch"):
        v=env.get(k)
        if isinstance(v,list): items.extend(v)
    return items

def parse(it):
    if not isinstance(it,dict): return ("invalid","not_object")
    if "shell_command" in it or "execution_command" in it:
        return ("reject","shell_command_forbidden")
    if it.get("exec_policy")=="python_script" and isinstance(it.get("entry"),str):
        return ("py_script",it)
    if it.get("exec_policy")=="python_module" and isinstance(it.get("module"),str):
        return ("py_module",it)
    if it.get("note"): return ("noop","note")
    return ("invalid","unknown_exec_policy")

def launch(spec, mode):
    if mode=="py_script":
        argv=["python3", spec["entry"]] + list(spec.get("argv",[]))
    else:
        argv=["python3","-m", spec["module"]] + list(spec.get("argv",[]))
    return subprocess.Popen(argv, cwd=spec.get("cwd",ROOT),
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def handle(path):
    t0=time.time(); base=os.path.basename(path)
    exp_id=f"RELAYV2_{int(t0)}_{uuid.uuid4().hex[:8]}"
    metrics={"latency_p95_ms":None,"error_rate_pct":None,"throughput":0}
    try:
        env=load_json(path)
    except Exception as e:
        outcome_lock(exp_id,"ROLLBACK",metrics,{"error":"json_parse","file":base,"detail":str(e)})
        truth({"type":"relay_error","file":base,"why":"json_parse"}); return False

    to_agent=env.get("to_agent","CC_COMMAND_RELAY")
    if to_agent not in {"CC","CC_COMMAND_RELAY","CC_RELAY","CC_COMMAND_RELAY_V2"}:
        outcome_lock(exp_id,"ROLLBACK",metrics,{"error":"bad_to_agent","value":to_agent})
        truth({"type":"relay_error","file":base,"why":"bad_to_agent","to_agent":to_agent}); return False

    items=to_items(env)
    ok=fail=rej=0
    for it in items:
        tag,val = parse(it)
        if tag in ("py_script","py_module"):
            try: launch(val, tag); ok+=1; truth({"type":"dispatch","mode":tag})
            except Exception as e: fail+=1; truth({"type":"dispatch_error","detail":str(e)})
        elif tag=="noop": ok+=1; truth({"type":"noop"})
        elif tag=="reject": rej+=1; truth({"type":"reject","reason":val})
        else: fail+=1; truth({"type":"invalid_item","reason":val})

    dt=(time.time()-t0)*1000.0
    metrics.update({"latency_p95_ms":round(dt,2),
                    "error_rate_pct": round(((fail+rej)/max(1,(ok+fail+rej)))*100.0,2),
                    "throughput": ok})
    decision="PASS"
    if metrics["latency_p95_ms"]>LAT_P95_MS_MAX or metrics["error_rate_pct"]>ERR_RATE_MAX:
        decision="ROLLBACK"

    outcome_lock(exp_id,decision,metrics,{"ok":ok,"fail":fail,"rejected":rej,"file":base})
    if decision=="PASS":
        try: os.remove(path)
        except: pass
    heartbeat(last_file=base,last_decision=decision,
              queue=len([x for x in os.listdir(CMDS) if x.endswith(".json")]))
    return decision=="PASS"

def main():
    truth({"type":"relay_start","version":"v2.1"})
    seen=set()
    while True:
        try:
            for name in sorted(os.listdir(CMDS)):
                if not name.endswith(".json"): continue
                p=os.path.join(CMDS,name)
                if p in seen: continue
                handle(p); seen.add(p)
        except Exception:
            truth({"type":"relay_loop_error","detail":traceback.format_exc()})
        time.sleep(0.5)

if __name__=="__main__": main()
'''

write(RELAY_PATH, RELAY_SRC, 0o755)

# --- tiny health script for one-variable H0M test (no external deps) ---
HEALTH_PATH = os.path.join(TOOLS, "relay_health_echo.py")
HEALTH_SRC = r'''#!/usr/bin/env python3
# Minimal CPU+IO touch; prints then sleeps a hair so the relay has work to do.
import time, sys
print("health-ok"); sys.stdout.flush(); time.sleep(0.05)
'''
write(HEALTH_PATH, HEALTH_SRC, 0o755)

# --- start relay v2.1 as background python process (no bash) ---
PIDFILE = os.path.join(HEART, "cc_relay_v2_1.pid")
def start_relay():
    # try to stop a same-PID instance if pidfile exists and is stale
    if os.path.exists(PIDFILE):
        try:
            old = int(open(PIDFILE).read().strip())
            os.kill(old, 0)  # probe
            # If it didn't raise, something is alive; leave it, we will still spawn a new one only if needed.
        except Exception:
            pass
    log_path = os.path.join(LOGS, "cc_relay_v2_1.log")
    f_out = open(log_path, "a")
    # detach new relay
    p = subprocess.Popen(
        ["python3", RELAY_PATH],
        stdout=f_out, stderr=f_out,
        preexec_fn=os.setsid if hasattr(os, "setsid") else None
    )
    with open(PIDFILE, "w") as f: f.write(str(p.pid))
    return p.pid, log_path

pid, log = start_relay()
truth({"type":"bootstrap_start","relay_pid":pid,"log":log})

# --- H0M: one-variable validation (only python task) ---
exp_id = f"H0M_RELAY_V2_VALIDATION_{int(time.time())}_{uuid.uuid4().hex[:6]}"
envelope = {
    "coordination_id": exp_id,
    "from_agent": "CC",
    "to_agent": "CC_COMMAND_RELAY",
    "coordination_type": "BATCH",
    "commands": [
        {
            "exec_policy": "python_script",
            "entry": HEALTH_PATH,
            "argv": [],
            "cwd": TOOLS
        }
    ]
}
cmd_path = os.path.join(CMDS, f"{exp_id}.json")
with open(cmd_path, "w", encoding="utf-8") as f:
    json.dump(envelope, f, indent=2)

# Wait up to 20s for a new relay outcome file referencing RELAYV2_*
t_start = time.time()
new_files = []
while time.time() - t_start < 20:
    files = [os.path.join(OUTC, x) for x in os.listdir(OUTC) if x.startswith("outcome_RELAYV2_")]
    files.sort(key=os.path.getmtime)
    if files:
        new_files = files[-3:]  # last few
    if new_files and os.path.getmtime(new_files[-1]) >= t_start:
        break
    time.sleep(0.25)

# Compose H0M outcome
def write_outcome(decision, metrics, why):
    lock = {
        "experiment_id": exp_id,
        "timestamp": now(),
        "decision": decision,
        "golden_signals": metrics,
        "s2_3g": {"source":"bootstrap_validator","scope":"relay_health"},
        "environment": {
            "os": platform.platform(),
            "python": sys.version.split()[0],
            "host": platform.node()
        },
        "why": why,
        "assessor": "programmer_team"
    }
    out_path = os.path.join(OUTC, f"outcome_{exp_id}.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(lock, f, indent=2)
    truth({"type":"experiment_outcome","experiment_id":exp_id,"decision":decision,"metrics":metrics})
    print(f"\nH0M OUTCOME: {decision}\nOutcome lock: {out_path}\nMetrics: {json.dumps(metrics)}\n")

if not new_files:
    write_outcome("FAIL", {"latency_p95_ms": None, "error_rate_pct": 100.0, "throughput": 0},
                  {"reason":"no_outcome_file_detected","relay_pid":pid})
    sys.exit(0)

# Read the last relay outcome and mirror its signals
try:
    last = new_files[-1]
    with open(last, "r", encoding="utf-8") as f:
        j = json.load(f)
    gs = j.get("golden_signals", {})
    dec = j.get("decision", "UNKNOWN")
    # Zero-regression gate
    ok = (dec=="PASS" and
          isinstance(gs.get("latency_p95_ms"), (int,float)) and gs["latency_p95_ms"] < 500.0 and
          isinstance(gs.get("error_rate_pct"), (int,float)) and gs["error_rate_pct"] < 1.0 and
          j.get("why",{}).get("rejected",0)==0)
    write_outcome("PASS" if ok else "FAIL", gs, {"source_outcome": os.path.basename(last), "relay_pid": pid})
except Exception as e:
    write_outcome("FAIL", {"latency_p95_ms": None, "error_rate_pct": 100.0, "throughput": 0},
                  {"error":"parse_last_outcome","detail":str(e),"relay_pid":pid})
