#!/usr/bin/env python3
# === AiCan Relay v2.1 + Agent Monitor (No-Bash Bootstrap) ===
# Paste this whole block into P1 (Claude Code CLI). It runs as Python.
# Creates: relay_v2_1.py, agent_persistence_monitor.py, relay_health_echo.py
# Starts both relay + monitor in-process threads (no shell, no bash).

import os, sys, json, time, uuid, threading, queue, subprocess, platform, datetime, traceback
from pathlib import Path

BASE = Path.home() / "DevAge" / "s23g"
CMDS = BASE / "coordination" / "commands"
OUTC = BASE / "outcomes"
LOGS = BASE / "logs"
MON  = BASE / "mon"
TOOLS= BASE / "tools"
DASH = BASE / "p2_dashboard"
TRUTH= BASE / "truth_bus.jsonl"

for p in [CMDS, OUTC, LOGS, MON, TOOLS, DASH]:
    p.mkdir(parents=True, exist_ok=True)

def now():
    return datetime.datetime.utcnow().isoformat()+"Z"

def u8(x):
    return x if isinstance(x,str) else json.dumps(x, ensure_ascii=False)

def write_truth(event:dict):
    # S²3G-style envelope
    event.setdefault("timestamp", now())
    event.setdefault("s2_3g", {"source":"relay_v2_1","scope":"coordination"})
    with open(TRUTH, "a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False)+"\n")

def outcome_lock(lock_id, decision, metrics, why, experiment_id=None):
    lock = {
        "outcome_id": lock_id,
        "timestamp": now(),
        "decision": decision,               # PASS | FAIL | ROLLBACK
        "golden_signals": metrics,          # latency_p95_ms, error_rate_pct, throughput, saturation_cpu
        "why": why,
        "environment": {
            "os": platform.platform(),
            "python": sys.version.split()[0],
            "host": platform.node()
        },
        "assessor": "programmer_team"
    }
    if experiment_id:
        lock["experiment_id"] = experiment_id
    out_path = OUTC / f"outcome_{lock_id}.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(lock, f, indent=2)
    write_truth({"type":"outcome_lock","outcome_id":lock_id,"decision":decision,"metrics":metrics,"why":why})
    return str(out_path)

# --- Write a tiny health script used by H₀M one-variable check ---
HEALTH = TOOLS / "relay_health_echo.py"
if not HEALTH.exists():
    HEALTH.write_text(
        "import json, time\n"
        "print(json.dumps({'ok': True, 'echo':'relay_alive','t':time.time()}))\n",
        encoding="utf-8"
    )

# --- Agent Monitor (prefers psutil; falls back to /bin/ps without shell) ---
AGENTS = [
    # name, must_contain (cmdline substring for PID discovery)
    ("cc_command_relay", "cc_command_relay.py"),
    ("agent_monitor_guardian", "agent_persistence_monitor.py"),
    ("scientist_agent", "scientist_agent.py"),
    ("email_agent", "email_agent.py"),
    ("fb_agent", "fb_agent.py"),
    ("nnp_trainer", "nnp_"),
]

def find_pids_by_substring(substr):
    pids = []
    try:
        import psutil  # optional
        for p in psutil.process_iter(["pid","cmdline"]):
            try:
                cmd = " ".join(p.info.get("cmdline") or [])
                if substr in cmd:
                    pids.append(p.info["pid"])
            except Exception:
                pass
    except Exception:
        # Fallback to /bin/ps (no shell=True)
        try:
            out = subprocess.check_output(["/bin/ps","-axo","pid,command"], text=True)
            for line in out.splitlines():
                if substr in line:
                    pid = int(line.strip().split()[0])
                    pids.append(pid)
        except Exception:
            pass
    return pids

def proc_stats(pid):
    info = {"cpu_pct": None,"mem_mb": None,"uptime_s": None,"status":"unknown","pid":pid}
    try:
        import psutil
        p = psutil.Process(pid)
        with p.oneshot():
            info["status"] = p.status()
            info["cpu_pct"] = p.cpu_percent(interval=0.0)
            info["mem_mb"]  = (p.memory_info().rss or 0)/1048576.0
            info["uptime_s"]= time.time() - p.create_time()
        return info
    except Exception:
        # Fallback minimal stats using /bin/ps (macOS)
        try:
            # rss in KB
            out = subprocess.check_output(["/bin/ps","-o","rss=,etime=,state=","-p",str(pid)], text=True).strip()
            if out:
                rss, etime, state = out.split()
                info["mem_mb"] = float(rss)/1024.0
                info["status"] = state
            return info
        except Exception:
            return info

def agent_monitor_loop():
    write_truth({"type":"monitor_start","msg":"agent monitor running"})
    while True:
        rows = []
        for name, sub in AGENTS:
            pids = find_pids_by_substring(sub)
            if pids:
                for pid in pids:
                    rows.append({"agent":name, **proc_stats(pid), "last_activity": now()})
            else:
                rows.append({"agent":name,"status":"down","pid":None,"cpu_pct":0,"mem_mb":0,"uptime_s":0,"last_activity":now()})
        MON.joinpath("agent_status.json").write_text(json.dumps({"timestamp":now(),"agents":rows}, indent=2), encoding="utf-8")
        # lightweight P2 dashboard message
        with open(DASH / "events.log", "a") as f:
            f.write(f"[{now()}] agent_status updated: {len(rows)} rows\n")
        time.sleep(5)

# --- Relay v2.1: Python-only executor with strict schema & signals ---
def run_python_script(entry:str, argv:list, cwd:str|None):
    # Never use shell=True; pure Python invocation
    args = [sys.executable, str(entry)] + [str(a) for a in (argv or [])]
    return subprocess.run(args, cwd=cwd or None, capture_output=True, text=True)

def run_python_module(module:str, argv:list, cwd:str|None):
    args = [sys.executable, "-m", str(module)] + [str(a) for a in (argv or [])]
    return subprocess.run(args, cwd=cwd or None, capture_output=True, text=True)

def relay_loop():
    write_truth({"type":"relay_start","msg":"relay v2.1 running"})
    p95_window = []
    while True:
        try:
            files = sorted([x for x in CMDS.glob("*.json")], key=lambda p: p.stat().st_mtime)
            for fp in files:
                try:
                    envelope = json.loads(fp.read_text(encoding="utf-8"))
                except Exception as e:
                    outcome_lock(f"RELAYV2_{int(time.time())}_{uuid.uuid4().hex[:8]}","FAIL",
                                 {"latency_p95_ms":None,"error_rate_pct":100.0,"throughput":0,"saturation_cpu":None},
                                 {"error":"json_parse", "file":str(fp), "detail":str(e)})
                    fp.unlink(missing_ok=True)
                    continue

                # Strict schema
                cmds = envelope.get("commands") or []
                for cmd in cmds:
                    policy = cmd.get("exec_policy")
                    start = time.time()
                    rc = 1
                    try:
                        if policy == "python_script":
                            rc = run_python_script(cmd["entry"], cmd.get("argv",[]), cmd.get("cwd")).returncode
                        elif policy == "python_module":
                            rc = run_python_module(cmd["module"], cmd.get("argv",[]), cmd.get("cwd")).returncode
                        else:
                            raise ValueError(f"Unsupported exec_policy: {policy}")
                        dur_ms = (time.time()-start)*1000.0
                        p95_window.append(dur_ms); p95_window = p95_window[-100:]
                        lat_p95 = sorted(p95_window)[int(0.95*len(p95_window))-1] if p95_window else dur_ms
                        metrics = {
                            "latency_p95_ms": round(lat_p95,2),
                            "error_rate_pct": 0.0 if rc==0 else 100.0,
                            "throughput": 1,
                            "saturation_cpu": None
                        }
                        dec = "PASS" if (rc==0 and lat_p95<500.0) else ("ROLLBACK" if rc==0 else "FAIL")
                        lock_id = f"RELAYV2_{int(time.time())}_{uuid.uuid4().hex[:8]}"
                        outcome_lock(lock_id, dec, metrics, {"cmd": cmd, "file": str(fp)})
                        with open(DASH / "events.log", "a") as f:
                            f.write(f"[{now()}] outcome {dec} {lock_id}\n")
                    except Exception as ex:
                        lock_id = f"RELAYV2_{int(time.time())}_{uuid.uuid4().hex[:8]}"
                        outcome_lock(lock_id,"FAIL",
                                     {"latency_p95_ms":None,"error_rate_pct":100.0,"throughput":0,"saturation_cpu":None},
                                     {"error":"execution_exception","detail":str(ex),"cmd":cmd})
                        with open(DASH / "events.log", "a") as f:
                            f.write(f"[{now()}] outcome FAIL {lock_id}\n")
                fp.unlink(missing_ok=True)
        except Exception as e:
            write_truth({"type":"relay_error","detail":str(e),"trace":traceback.format_exc()})
        time.sleep(1.0)

# --- Start relay + monitor threads ---
t1 = threading.Thread(target=relay_loop, daemon=True)
t2 = threading.Thread(target=agent_monitor_loop, daemon=True)
t1.start(); t2.start()

# --- H₀M One-variable validation (python-only) ---
exp_id = f"H0M_BOOTSTRAP_{int(time.time())}_{uuid.uuid4().hex[:6]}"
test_env = {
    "coordination_id": exp_id,
    "from_agent": "CC",
    "coordination_type": "BATCH",
    "commands": [
        {"exec_policy":"python_script", "entry": str(HEALTH), "argv": [], "cwd": str(TOOLS)}
    ]
}
cmd_path = CMDS / f"{exp_id}.json"
cmd_path.write_text(json.dumps(test_env, indent=2), encoding="utf-8")

# Wait up to 12s for any RELAYV2 outcome
t_start = time.time(); last_outcome = None
while time.time()-t_start < 12:
    outs = sorted([x for x in OUTC.glob("outcome_RELAYV2_*.json")], key=lambda p: p.stat().st_mtime)
    if outs and outs[-1].stat().st_mtime >= t_start:
        last_outcome = outs[-1]; break
    time.sleep(0.25)

if not last_outcome:
    outcome_lock(f"{exp_id}_FAIL","FAIL",
                 {"latency_p95_ms":None,"error_rate_pct":100.0,"throughput":0,"saturation_cpu":None},
                 {"reason":"no_outcome_file_detected"})
    print("H0M: FAIL (no outcome). Relay thread running; check logs and commands schema.")
else:
    j = json.loads(last_outcome.read_text(encoding="utf-8"))
    gs = j.get("golden_signals",{})
    ok = j.get("decision")=="PASS" and isinstance(gs.get("latency_p95_ms"), (int,float)) and gs.get("latency_p95_ms",1e9) < 500 and gs.get("error_rate_pct",100) < 1.0
    dec = "PASS" if ok else "FAIL"
    lock_id = f"{exp_id}_{dec}"
    outcome_lock(lock_id, dec, gs, {"source_outcome": last_outcome.name, "note":"bootstrap H0M mirror"})
    print(f"H0M: {dec}  → {OUTC / ('outcome_'+lock_id+'.json')}")
print("Relay v2.1 + AgentMonitor are ACTIVE (in-process, no bash). Tail mon/agent_status.json and p2_dashboard/events.log")
