#!/usr/bin/env python3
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
