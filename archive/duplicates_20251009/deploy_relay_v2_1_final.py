#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# AiCan Relay v2.1 + Agent Monitor (python-only, no shell)
# H0M-gated execution with Golden Signals, S²3G, Truth Bus
# Paste into P1 (Claude Code CLI). It writes files under ~/DevAge/s23g and starts the in-process relay.

import json, os, sys, time, uuid, traceback, random, statistics, subprocess, platform, threading, pathlib, shutil, signal
from datetime import datetime

HOME = pathlib.Path(os.path.expanduser("~"))
ROOT = HOME / "DevAge" / "s23g"
CMDS = ROOT / "coordination" / "commands"
OUTC = ROOT / "outcomes"
MON  = ROOT / "mon"
P2D  = ROOT / "p2_dashboard"
DASH = P2D
LOGS = ROOT / "logs"
TBUS = ROOT / "truth_bus.jsonl"
SCHEMA_VERSION = "S2-3G-1.0"  # Simple S²3G metadata tag

for d in (ROOT, CMDS, OUTC, MON, P2D, LOGS):
    d.mkdir(parents=True, exist_ok=True)

EVENTS = DASH / "events.log"
AGENT_STATUS = MON / "agent_status.json"
ROLLBACK_FLAG = ROOT / "ROLLBACK_REQUEST"
HEALTH_SCRIPT = ROOT / "tools" / "relay_health_check.py"
(HEALTH_SCRIPT.parent).mkdir(parents=True, exist_ok=True)

def now():
    return datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

def write_truth(obj: dict):
    obj = dict(obj)
    obj.setdefault("ts", now())
    with open(TBUS, "a", encoding="utf-8") as fp:
        fp.write(json.dumps(obj, ensure_ascii=False) + "\n")

def write_event(line: str):
    EVENTS.parent.mkdir(parents=True, exist_ok=True)
    with open(EVENTS, "a", encoding="utf-8") as fp:
        fp.write(line.rstrip() + "\n")

def outcome_lock(lock_id: str, decision: str, golden_signals: dict, meta: dict):
    OUTC.mkdir(parents=True, exist_ok=True)
    payload = {
        "outcome_id": lock_id,
        "decision": decision,  # PASS | FAIL (never UNKNOWN)
        "golden_signals": {
            "latency_p95_ms": float(golden_signals.get("latency_p95_ms", 0.0)),
            "error_rate_pct": float(golden_signals.get("error_rate_pct", 0.0)),
            "throughput": float(golden_signals.get("throughput", 0.0)),
            "saturation_cpu": golden_signals.get("saturation_cpu"),  # optional
        },
        "s2_3g": {
            "spec_version": SCHEMA_VERSION,
            "trace_id": uuid.uuid4().hex,
            "span_id": uuid.uuid4().hex[:16],
            "toc_alignment": True,
            "assessed_by": "programmer_review_pending",
            "env": {
                "platform": platform.platform(),
                "python": sys.version.split()[0],
                "hostname": platform.node(),
            },
            "research_foundation": ["Google SRE Golden Signals", "OpenTelemetry signals"]
        },
        "meta": dict(meta or {}),
        "ts": now(),
    }
    out_path = OUTC / f"outcome_{lock_id}.json"
    with open(out_path, "w", encoding="utf-8") as fp:
        json.dump(payload, fp, ensure_ascii=False, indent=2)
    write_truth({"type":"outcome_lock","id":lock_id,"decision":decision,"gs":payload["golden_signals"]})
    write_event(f"✅ OUTCOME: {lock_id}\n   Decision: {decision}\n   Latency_p95: {payload['golden_signals']['latency_p95_ms']} ms\n   Error Rate: {payload['golden_signals']['error_rate_pct']}%\n")

# minimal health check script (no external deps)
HEALTH_SCRIPT.write_text(
    "import time,sys; t=time.time();\n"
    "print('relay_health_ok', round((time.time()-t)*1000,3),'ms');\n", encoding="utf-8"
)

# Strict command schema
# {
#   "coordination_id": "unique_id",
#   "coordination_type": "BATCH",
#   "commands": [
#     { "exec_policy":"python_script", "entry":"agents/email_agent.py",
#       "argv":["--mode","triage"], "cwd":"~/DevAge/s23g" }
#   ]
# }

def validate_cmds(j: dict):
    if not isinstance(j, dict):
        raise ValueError("Command file must be JSON object")
    if j.get("coordination_type") not in ("BATCH","SINGLE"):
        raise ValueError("coordination_type must be BATCH|SINGLE")
    cmds = j.get("commands", [])
    if not isinstance(cmds, list) or not cmds:
        raise ValueError("commands must be non-empty list")
    for c in cmds:
        if c.get("exec_policy") not in ("python_script","python_module"):
            raise ValueError("exec_policy must be python_script|python_module")
        if "entry" not in c:
            raise ValueError("missing 'entry'")
        # normalize cwd
        if c.get("cwd"):
            c["cwd"] = os.path.expanduser(c["cwd"])
    return True

def run_one(c: dict):
    t0 = time.time()
    policy = c["exec_policy"]
    entry  = os.path.expanduser(c["entry"])
    argv   = list(c.get("argv") or [])
    cwd    = c.get("cwd") or ROOT
    if not os.path.isabs(entry):
        entry = str((ROOT / entry).resolve())

    # python-only execution (no shell=True)
    if policy == "python_script":
        cmd = [sys.executable, entry] + argv
    elif policy == "python_module":
        cmd = [sys.executable, "-m", entry] + argv
    else:
        raise ValueError("unsupported policy")

    try:
        proc = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        out, err = proc.communicate()
        rc = proc.returncode
        dt_ms = (time.time()-t0)*1000.0
        return {
            "rc": rc, "latency_ms": dt_ms,
            "stdout": out.decode("utf-8", errors="ignore")[:2000],
            "stderr": err.decode("utf-8", errors="ignore")[:2000]
        }
    except Exception as e:
        return {"rc": 999, "latency_ms": (time.time()-t0)*1000.0, "stderr": str(e)}

def p95(samples):
    if not samples: return None
    xs = sorted(samples)
    k = max(0, min(len(xs)-1, int(0.95*(len(xs)-1))))
    return float(xs[k])

def decide(gs: dict):
    # H₀M pass/fail: latency_p95_ms < 500, error_rate_pct < 1.0
    lat_ok  = (gs.get("latency_p95_ms") is not None) and (gs["latency_p95_ms"] < 500.0)
    err_ok  = gs.get("error_rate_pct", 100.0) < 1.0
    thr_ok  = gs.get("throughput", 0.0) >= 1.0
    return "PASS" if (lat_ok and err_ok and thr_ok) else "FAIL"

def agent_pids_snapshot():
    # portable, no psutil; use 'ps' output
    # returns list of dicts {pid, cpu:None, mem:None, cmd, uptime:None}
    rows = []
    try:
        out = subprocess.check_output(["ps","-axo","pid,etime,comm"], text=True)
        now_ts = time.time()
        for line in out.splitlines()[1:]:
            parts = line.strip().split(None,2)
            if len(parts) < 3: continue
            pid, etime, comm = parts[0], parts[1], parts[2]
            try: pid_i = int(pid)
            except: continue
            rows.append({
                "pid": pid_i,
                "status": "RUNNING",
                "cpu_pct": None,
                "mem_mb": None,
                "uptime": etime,
                "cmd": comm
            })
    except Exception as e:
        rows.append({"error":"ps_failed","detail":str(e)})
    return rows

def write_agent_status():
    snap = agent_pids_snapshot()
    data = {
        "ts": now(),
        "agents_observed": snap[:200],
        "note": "Lightweight ps-based snapshot; integrate psutil later if desired."
    }
    with open(AGENT_STATUS, "w", encoding="utf-8") as fp:
        json.dump(data, fp, ensure_ascii=False, indent=2)

def relay_loop():
    fail_streak = 0
    write_event(f"[{now()}] Relay v2.1 starting (python-only)")
    while True:
        try:
            if ROLLBACK_FLAG.exists():
                write_event(f"[{now()}] ROLLBACK_REQUEST present → pausing execution.")
                time.sleep(2.0); continue

            files = sorted([p for p in CMDS.glob("*.json")], key=lambda x: x.stat().st_mtime)
            if not files:
                time.sleep(0.5); continue

            # process oldest file
            fp = files[0]
            try:
                job = json.loads(fp.read_text(encoding="utf-8"))
                validate_cmds(job)
            except Exception as ve:
                write_truth({"type":"bad_command_schema","file":fp.name,"detail":str(ve)})
                write_event(f"❌ BAD CMD: {fp.name} – {ve}")
                fp.unlink(missing_ok=True)
                continue

            cid = job.get("coordination_id") or uuid.uuid4().hex
            t_batch0 = time.time()
            latencies, errors = [], 0
            for c in job["commands"]:
                r = run_one(c)
                latencies.append(max(0.0, r.get("latency_ms", 0.0)))
                if r.get("rc", 1) != 0: errors += 1

            # Golden Signals for batch
            gs = {
                "latency_p95_ms": p95(latencies) if latencies else None,
                "error_rate_pct": (errors/len(job["commands"])) * 100.0 if job["commands"] else 100.0,
                "throughput": len(job["commands"]) / max(0.001, (time.time()-t_batch0)),
                "saturation_cpu": None  # leave null; integrate later
            }
            decision = decide(gs)
            lock_id = f"RELAYV2_{int(time.time())}_{uuid.uuid4().hex[:8]}"
            outcome_lock(lock_id, decision, gs, {"coordination_id": cid, "file": fp.name})

            if decision == "PASS":
                fail_streak = 0
            else:
                fail_streak += 1
                if fail_streak >= 3:
                    ROLLBACK_FLAG.write_text(now())
                    write_event(f"⚠️  FAIL STREAK = {fail_streak}. Created ROLLBACK_REQUEST. Pausing new executions.")
            fp.unlink(missing_ok=True)
        except Exception as ex:
            write_truth({"type":"relay_error","detail":str(ex),"trace":traceback.format_exc()})
            time.sleep(0.5)

def agent_monitor_loop():
    write_event(f"[{now()}] Agent monitor active")
    while True:
        try:
            write_agent_status()
        except Exception as e:
            write_truth({"type":"monitor_error","detail":str(e)})
        time.sleep(5.0)

# --- Start threads ---
t1 = threading.Thread(target=relay_loop, daemon=True)
t2 = threading.Thread(target=agent_monitor_loop, daemon=True)
t1.start(); t2.start()

# --- H₀M bootstrap (single-variable) ---
exp_id = f"H0M_BOOTSTRAP_{int(time.time())}_{uuid.uuid4().hex[:6]}"
bootstrap = {
    "coordination_id": exp_id,
    "coordination_type": "BATCH",
    "commands": [
        {"exec_policy":"python_script","entry": str(HEALTH_SCRIPT), "argv": [], "cwd": str(ROOT)}
    ]
}
test_cmd = CMDS / f"{exp_id}.json"
test_cmd.write_text(json.dumps(bootstrap, indent=2), encoding="utf-8")

# Wait briefly for an outcome
start = time.time(); got = None
while time.time()-start < 10:
    outs = sorted(OUTC.glob("outcome_RELAYV2_*.json"), key=lambda p: p.stat().st_mtime)
    if outs and outs[-1].stat().st_mtime >= start:
        got = outs[-1]; break
    time.sleep(0.25)

if not got:
    # produce explicit FAIL lock
    lock_id = f"{exp_id}_FAIL"
    outcome_lock(lock_id, "FAIL",
                 {"latency_p95_ms":None,"error_rate_pct":100.0,"throughput":0.0,"saturation_cpu":None},
                 {"reason":"no_outcome_detected"})
    print("H0M: FAIL (no outcome) – check commands schema and relay logs.")
else:
    j = json.loads(got.read_text(encoding="utf-8"))
    gs = j.get("golden_signals", {})
    ok = (j.get("decision") == "PASS")
    lock_id = f"{exp_id}_{'PASS' if ok else 'FAIL'}"
    outcome_lock(lock_id, 'PASS' if ok else 'FAIL', gs, {"source_outcome": got.name})
    print(f"H0M: {'PASS' if ok else 'FAIL'} – see { (OUTC / ('outcome_'+lock_id+'.json')) }")

print("Relay v2.1 + AgentMonitor ACTIVE. Tail mon/agent_status.json and p2_dashboard/events.log.")
# Keep the process alive so CC/CLI session runs it
while True:
    time.sleep(1.0)
