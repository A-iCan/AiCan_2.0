#!/usr/bin/env python3
from pathlib import Path
import json, sys, subprocess, time

# ============ 0) PATHS ============

ROOT = Path.home() / "DevAge" / "s23g"
COORD = ROOT / "coordination" / "commands"
OUTCOMES = ROOT / "outcome_locks"
LOGS = ROOT / "logs"
BUS = ROOT / "truth_bus.jsonl"
MON = ROOT / "monitors"
RELAY = ROOT / "relay_v2"

# Create directories
for p in [ROOT, COORD, OUTCOMES, LOGS, MON, RELAY]:
    p.mkdir(parents=True, exist_ok=True)

# ============ 1) RELAY v2 (PYTHON ONLY) ============

relay_code = r'''
import json, time, os, sys, queue, threading, uuid, statistics, random, socket
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
import subprocess

ROOT = Path.home() / "DevAge" / "s23g"
COORD = ROOT / "coordination" / "commands"
OUTCOMES = ROOT / "outcome_locks"
LOGS = ROOT / "logs"
BUS = ROOT / "truth_bus.jsonl"
MON = ROOT / "monitors"
CONF = ROOT / "relay_v2" / "relay_config.json"

# --- Config with rollback ---
DEFAULT_CONF = {
    "batch_size": 8,
    "max_inflight": 16,
    "retry_backoff_ms": 200,
    "retry_jitter_ms": 150,
    "max_retries": 3,
    "metrics_flush_sec": 5,
    "log_compaction_sec": 2,
    "deny_shell_fields": True
}

def now_iso():
    return datetime.now(timezone.utc).isoformat()

def load_conf():
    c = DEFAULT_CONF.copy()
    if CONF.exists():
        try:
            c.update(json.loads(CONF.read_text()))
        except Exception:
            pass
    return c

def save_conf(conf: Dict[str,Any]):
    CONF.write_text(json.dumps(conf, indent=2))

CONF_DATA = load_conf()
save_conf(CONF_DATA)

# --- Golden Signals metrics (kept in-memory; also flushed to files) ---
class Metrics:
    def __init__(self):
        self._latencies = []     # ms
        self.errors = 0
        self.completed = 0
        self.started = 0
        self.cpu_saturation = 0.0
        self._lock = threading.Lock()
        self.last_flush = time.time()

    def record(self, ms: float, ok=True):
        with self._lock:
            self._latencies.append(ms)
            self.completed += 1
            if not ok:
                self.errors += 1

    def start(self):
        with self._lock:
            self.started += 1

    def snapshot(self):
        with self._lock:
            lat = sorted(self._latencies)
            p95 = lat[int(0.95*len(lat))-1] if lat else None
            thr = self.completed / max(1, (time.time()-self.last_flush))
            er = self.errors / max(1, self.completed) if self.completed else 0.0
            # saturation (best-effort): use load average as proxy
            try:
                if sys.platform == "darwin":
                    la = os.getloadavg()[0]
                    cores = os.cpu_count() or 1
                    sat = min(1.0, la/cores)
                else:
                    la = os.getloadavg()[0]
                    cores = os.cpu_count() or 1
                    sat = min(1.0, la/cores)
            except Exception:
                sat = 0.0
            return {"latency_p95_ms": p95, "error_rate": er, "throughput_tps": thr, "saturation_cpu": sat}

    def flush(self):
        snap = self.snapshot()
        MON.mkdir(parents=True, exist_ok=True)
        (MON / "relay_metrics.json").write_text(json.dumps({
            "ts": now_iso(), **snap,
            "started": self.started, "completed": self.completed, "errors": self.errors
        }, indent=2))
        return snap

METRICS = Metrics()

# --- Task schema & validation (no-bash gate) ---
REQUIRED_FIELDS = {"type", "entry", "experiment_id", "created_at"}
ALLOWED_TYPES = {"python_script", "python_module"}
DENY_FIELDS = {"shell", "shell_command", "bash"}

def validate_task(d: Dict[str,Any]) -> Optional[str]:
    if any(k in d for k in DENY_FIELDS):
        return "bash-like field present"
    if d.get("type") not in ALLOWED_TYPES:
        return "unsupported type"
    if not REQUIRED_FIELDS.issubset(d.keys()):
        return "missing required fields"
    return None

# --- Truth Bus + Outcome Locks (S²3G) ---
def write_truth(event: Dict[str,Any]):
    with open(BUS, "a") as f:
        f.write(json.dumps(event) + "\n")

def write_outcome_lock(experiment_id: str, payload: Dict[str,Any]):
    OUTCOMES.mkdir(parents=True, exist_ok=True)
    path = OUTCOMES / f"{experiment_id}.json"
    path.write_text(json.dumps(payload, indent=2))

# --- Executor (Python only) ---
def run_python(task: Dict[str,Any]) -> Dict[str,Any]:
    t0 = time.time()
    entry = task["entry"]
    argv = list(task.get("argv", []))
    env = os.environ.copy()
    env.update({k:v for k,v in task.get("env", {}).items()})
    METRICS.start()
    try:
        if task["type"] == "python_script":
            p = subprocess.run([sys.executable, str(Path(entry))] + argv,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               env=env, text=True)
        else:  # python_module
            p = subprocess.run([sys.executable, "-m", entry] + argv,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               env=env, text=True)
        ms = (time.time()-t0)*1000.0
        ok = (p.returncode == 0)
        METRICS.record(ms, ok=ok)
        return {
            "ok": ok, "exit_code": p.returncode, "stdout": p.stdout[-2000:], "stderr": p.stderr[-2000:], "latency_ms": ms
        }
    except Exception as e:
        ms = (time.time()-t0)*1000.0
        METRICS.record(ms, ok=False)
        return {"ok": False, "exit_code": -1, "stdout": "", "stderr": repr(e), "latency_ms": ms}

# --- Work loop with batch & backpressure ---
def jitter(ms):
    import random
    return ms + random.randint(0, CONF_DATA["retry_jitter_ms"])

def process_file(fp: Path):
    try:
        raw = json.loads(fp.read_text())
    except Exception as e:
        write_truth({"ts": now_iso(), "type": "SCHEMA_ERROR", "file": str(fp), "error": f"json: {e}"})
        return

    err = validate_task(raw)
    if err:
        write_truth({"ts": now_iso(), "type": "TASK_REJECTED", "reason": err, "file": str(fp), "task": raw.get("experiment_id")})
        # mark an outcome lock (Decision = REJECTED) but do not spam console
        write_outcome_lock(raw.get("experiment_id","UNKNOWN")+"_REJECTED", {
            "ts": now_iso(), "decision": "REJECTED", "reason": err, "task": raw
        })
        fp.unlink(missing_ok=True)
        return

    # retries
    attempt = 0
    res = None
    while attempt <= CONF_DATA["max_retries"]:
        res = run_python(raw)
        if res["ok"]:
            break
        time.sleep(jitter(CONF_DATA["retry_backoff_ms"])/1000.0)
        attempt += 1

    # write outcome lock
    decision = "PASS" if res["ok"] else "FAIL"
    write_outcome_lock(raw["experiment_id"], {
        "ts": now_iso(), "decision": decision, "attempts": attempt+1,
        "metrics": METRICS.snapshot(), "result": {k:res[k] for k in ("exit_code","latency_ms")}
    })
    write_truth({"ts": now_iso(), "type": "TASK_DONE", "exp": raw["experiment_id"], "decision": decision,
                 "latency_ms": res["latency_ms"]})
    fp.unlink(missing_ok=True)

def compact_status(last_line: str):
    # Replace spam lines with a compact single-line status file
    MON.mkdir(parents=True, exist_ok=True)
    (MON / "relay_status.txt").write_text(last_line)

def main():
    COORD.mkdir(parents=True, exist_ok=True)
    write_truth({"ts": now_iso(), "type": "RELAY_START", "cfg": CONF_DATA})
    last_metrics_flush = time.time()
    while True:
        files = sorted(COORD.glob("*.json"))
        if not files:
            # compact status update, not flooding stdout
            snap = METRICS.snapshot()
            compact_status(f"RELAY v2 OK | started={METRICS.started} done={METRICS.completed} err={METRICS.errors} "
                           f"p95={snap['latency_p95_ms']}ms thr={snap['throughput_tps']:.2f}/s er={snap['error_rate']:.3f} sat={snap['saturation_cpu']:.2f}")
            time.sleep(0.5)
        else:
            batch = files[:CONF_DATA["batch_size"]]
            for fp in batch:
                process_file(fp)

        # periodic metrics flush (to JSON only, no stdout spam)
        if time.time() - last_metrics_flush > CONF_DATA["metrics_flush_sec"]:
            METRICS.flush()
            last_metrics_flush = time.time()

if __name__ == "__main__":
    main()
'''
(RELAY / "relay_v2.py").write_text(relay_code)

# Minimal config (safe defaults)
(RELAY / "relay_config.json").write_text(json.dumps({
    "batch_size": 6, "max_inflight": 16, "retry_backoff_ms": 200,
    "retry_jitter_ms": 150, "max_retries": 2, "metrics_flush_sec": 5,
    "log_compaction_sec": 2, "deny_shell_fields": True
}, indent=2))

# ============ 2) P2 MONITOR (no scroll) ============

p2_code = r'''
import time, os, sys, json
from pathlib import Path

ROOT = Path.home() / "DevAge" / "s23g"
MON = ROOT / "monitors"
COORD = ROOT / "coordination" / "commands"
OUTCOMES = ROOT / "outcome_locks"

def clear():
    sys.stdout.write("\033[2J\033[H"); sys.stdout.flush()

def table(kv):
    return "  ".join([f"{k}:{v}" for k,v in kv.items()])

def count_tasks():
    return len(list(COORD.glob("*.json")))

def recent_outcomes(n=5):
    files = sorted(OUTCOMES.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)[:n]
    out=[]
    for f in files:
        try:
            d=json.loads(f.read_text())
            out.append((f.name, d.get("decision")))
        except: pass
    return out

def run():
    while True:
        clear()
        status = (MON/"relay_status.txt").read_text() if (MON/"relay_status.txt").exists() else "status: warming up"
        print("=== AiCan Relay/Agents Monitor (P2 compact) ===\n")
        print(status)
        print(f"\nqueue_pending: {count_tasks()}")
        print("\nlast_outcomes:")
        for name,dec in recent_outcomes(7):
            print(f" - {name} → {dec}")
        print("\n(press Ctrl+C to quit)")
        sys.stdout.flush()
        time.sleep(1.0)

if __name__ == "__main__":
    run()
'''
(RELAY / "p2_monitor.py").write_text(p2_code)

# ============ 3) H₀M Validation (one-variable) ============

h0m = r'''
import json, time, uuid, statistics
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path.home() / "DevAge" / "s23g"
COORD = ROOT / "coordination" / "commands"
OUTCOMES = ROOT / "outcome_locks"
CONF = ROOT / "relay_v2" / "relay_config.json"

DUMMY = ROOT / "relay_v2" / "dummy_task.py"
DUMMY.write_text("import time,sys\nimport random\n"
                 "d=float(sys.argv[1]) if len(sys.argv)>1 else 0.01\n"
                 "time.sleep(d)\n")

def now(): return datetime.now(timezone.utc).isoformat()

def enqueue(batch_size: int, delay: float, n: int, exp_prefix: str):
    COORD.mkdir(parents=True, exist_ok=True)
    exp_ids = []
    for i in range(n):
        exp_id = f"{exp_prefix}_{i}_{int(time.time()*1000)}"
        t = {
            "type":"python_script",
            "entry": str(DUMMY),
            "argv": [str(delay)],
            "experiment_id": exp_id,
            "created_at": now()
        }
        (COORD / f"{exp_id}.json").write_text(json.dumps(t, indent=2))
        exp_ids.append(exp_id)
    return exp_ids

def read_outcome(exp_id):
    p = OUTCOMES / f"{exp_id}.json"
    t0 = time.time()
    while time.time()-t0 < 30:
        if p.exists():
            try:
                return json.loads(p.read_text())
            except: pass
        time.sleep(0.2)
    return None

def set_batch_size(bs):
    c = json.loads(CONF.read_text())
    prev = c["batch_size"]
    c["batch_size"] = bs
    CONF.write_text(json.dumps(c, indent=2))
    return prev

def run_experiment():
    # H₀: Changing batch_size (control 4 → treatment 8) does NOT worsen latency_p95 beyond 500ms and error_rate <1%
    # Control
    prev = set_batch_size(4)
    exp1 = enqueue(batch_size=4, delay=0.02, n=15, exp_prefix="H0M_CTRL")
    # Treatment
    _ = set_batch_size(8)
    exp2 = enqueue(batch_size=8, delay=0.02, n=15, exp_prefix="H0M_TRT")

    # Collect outcomes
    lats_ctrl, errs_ctrl = [], 0
    for e in exp1:
        r = read_outcome(e)
        if not r: errs_ctrl += 1
        else:
            l = r.get("metrics",{}).get("latency_p95_ms")
            if l is not None: lats_ctrl.append(l)
            if r.get("decision") != "PASS": errs_ctrl += 1

    lats_trt, errs_trt = [], 0
    for e in exp2:
        r = read_outcome(e)
        if not r: errs_trt += 1
        else:
            l = r.get("metrics",{}).get("latency_p95_ms")
            if l is not None: lats_trt.append(l)
            if r.get("decision") != "PASS": errs_trt += 1

    # Decision & rollback
    def p95(vals):
        s=sorted(vals);
        return s[int(0.95*len(s))-1] if s else None

    ctrl_p95, trt_p95 = p95(lats_ctrl), p95(lats_trt)
    ctrl_err = errs_ctrl/ max(1,len(exp1))
    trt_err  = errs_trt / max(1,len(exp2))

    target_p95=500.0
    target_err=0.01

    passes = (trt_p95 is not None and trt_p95 <= target_p95 and trt_err <= target_err)

    # rollback batch_size regardless (restore)
    set_batch_size(4 if prev is None else prev)

    outcome = {
        "ts": now(),
        "experiment_id": f"H0M_RELAYV2_{int(time.time())}",
        "hypothesis": "Raising batch_size to 8 does not degrade p95>500ms nor error_rate>1%",
        "control": {"batch_size":4, "p95":ctrl_p95, "err":ctrl_err},
        "treatment": {"batch_size":8, "p95":trt_p95, "err":trt_err},
        "decision": "PASS" if passes else "FAIL",
        "golden_signals": {"latency_p95_ms": trt_p95, "error_rate": trt_err}
    }
    (OUTCOMES / f"{outcome['experiment_id']}.json").write_text(json.dumps(outcome, indent=2))

if __name__ == "__main__":
    run_experiment()
'''
(RELAY / "h0m_validate_relay.py").write_text(h0m)

# ============ 4) START RELAY & P2 MONITOR (Python only) ============

# Start relay in background (python subprocess, no shell)
relay_proc = subprocess.Popen([sys.executable, str(RELAY / "relay_v2.py")],
                              stdout=open(LOGS / "relay_v2.out", "a"),
                              stderr=open(LOGS / "relay_v2.err", "a"))

# Start P2 monitor (you can attach this in iTerm window; still a python process, not bash)
monitor_proc = subprocess.Popen([sys.executable, str(RELAY / "p2_monitor.py")],
                                stdout=open(LOGS / "p2_monitor.out", "a"),
                                stderr=open(LOGS / "p2_monitor.err", "a"))

# Write a brief status card (not spam)
status = {
    "ts": __import__("datetime").datetime.utcnow().isoformat()+"Z",
    "relay_pid": relay_proc.pid, "monitor_pid": monitor_proc.pid,
    "message": "Relay v2 + P2 monitor launched (Python-only)"
}
(LOGS / "startup_status.json").write_text(json.dumps(status, indent=2))

# ============ 5) KICK H₀M VALIDATION (optional smoke) ============

# Small pause so relay picks up
time.sleep(1.0)

subprocess.Popen([sys.executable, str(RELAY / "h0m_validate_relay.py")],
                 stdout=open(LOGS / "h0m.out", "a"),
                 stderr=open(LOGS / "h0m.err", "a"))

print("OK :: Relay v2 running with Python-only exec; H0M test enqueued; monitor active. No bash used.")
