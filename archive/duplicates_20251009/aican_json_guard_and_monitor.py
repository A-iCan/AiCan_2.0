#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AiCAN JSON Guard + Monitor + H0M Experiment (no-bash, P1-safe)
- Atomic writes (temp -> fsync -> rename) + dir fsync for durability
- Safe reads with quarantine (.bad + reason)
- Bounded monitor with jittered backoff & real timestamps (no '$(date ...)')
- H₀M one-variable experiment + outcome lock + Golden Signals

Golden Signals recorded: latency_p95_ms, error_rate, throughput_eps, saturation_cpu_pct (best-effort)
"""

from __future__ import annotations
import os, sys, json, time, math, random, tempfile, shutil, glob, statistics, datetime
from pathlib import Path

# ---------- Config ----------
BASE = Path("~/DevAge/s23g").expanduser()
OUTCOME_LOCKS = BASE / "outcome_locks"
QUARANTINE_SUFFIX = ".bad"
DEFAULT_GLOB = "test_cycle_*.json"
MAX_MONITOR_LOOPS = 300            # ~2.5 minutes at 0.5–1.2s sleep
BACKOFF_MIN = 0.5                   # seconds
BACKOFF_MAX = 1.2                   # seconds (truncated exponential with jitter window)
H0M_WRITES = 120                    # treatment sample size
# ----------------------------

def _fsync_dir(path: Path):
    """Fsync the directory so the rename is durable on POSIX."""
    try:
        dirfd = os.open(str(path), os.O_DIRECTORY)
        try:
            os.fsync(dirfd)
        finally:
            os.close(dirfd)
    except Exception:
        # Best effort on non-POSIX or restricted FS; still safe enough for our case.
        pass

def atomic_json_write(path: Path, obj):
    """
    Only accept dict/list roots; write atomically: temp -> fsync -> rename -> dir fsync.
    """
    if not isinstance(obj, (dict, list)):
        raise ValueError(f"Invalid JSON root {type(obj).__name__} for {path}. Must be dict or list.")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    # Write to temp file in same dir for atomic rename.
    fd, tmpname = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".", suffix=".tmp", text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as tmp:
            json.dump(obj, tmp, ensure_ascii=False, indent=2)
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(tmpname, path)  # atomic on POSIX
        _fsync_dir(path.parent)
    finally:
        if os.path.exists(tmpname):
            try:
                os.unlink(tmpname)
            except Exception:
                pass

def quarantine(path: Path, reason: str):
    """Move bad JSON to *.bad with a reason sidecar."""
    path = Path(path)
    qpath = path.with_suffix(path.suffix + QUARANTINE_SUFFIX)
    try:
        if qpath.exists():
            qpath.unlink()
    except Exception:
        pass
    try:
        os.replace(path, qpath)
    except Exception:
        # If replace fails, try rename or copy+remove.
        try:
            os.rename(path, qpath)
        except Exception:
            try:
                shutil.copy2(path, qpath)
                os.remove(path)
            except Exception:
                pass
    # write reason
    try:
        with open(str(qpath) + ".reason.txt", "w", encoding="utf-8") as rf:
            ts = datetime.datetime.utcnow().isoformat() + "Z"
            rf.write(f"[{ts}] quarantined {path.name} :: {reason}\n")
    except Exception:
        pass

def safe_json_read(path: Path):
    """
    Read JSON; if parse fails or root is not dict/list, quarantine and return None.
    """
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, (dict, list)):
            quarantine(path, f"invalid_root:{type(data).__name__}")
            return None
        return data
    except Exception as e:
        quarantine(path, f"parse_error:{e.__class__.__name__}")
        return None

def scan_and_quarantine(base: Path, pattern: str = DEFAULT_GLOB):
    """Scan existing files, quarantine bad ones; return (checked, quarantined)."""
    files = sorted(base.glob(pattern))
    checked = 0
    bad = 0
    for fp in files:
        checked += 1
        _ = safe_json_read(fp)
        if _ is None:
            bad += 1
    return checked, bad

def _now():
    return datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

def monitor_directory(base: Path, pattern: str = DEFAULT_GLOB, max_loops: int = MAX_MONITOR_LOOPS):
    """
    Bounded monitor: prints structured lines with ISO timestamps, sleeps with jitter.
    Avoids infinite loop + avoids shell-style placeholders.
    """
    seen = set()
    loops = 0
    while loops < max_loops:
        loops += 1
        files = sorted(base.glob(pattern))
        new = 0
        for fp in files:
            if fp in seen:
                continue
            seen.add(fp)
            tag = "OK"
            payload = safe_json_read(fp)
            if payload is None:
                tag = "QUARANTINED"
            print(f"🟢 [{_now()}] MONITOR file={fp.name} status={tag}")
            new += 1

        total = len(seen)
        print(f"--- Monitoring active: {total} events processed (loop {loops}/{max_loops}) ---")
        # truncated exponential backoff with jitter (keep small window for snappy UX)
        sleep_s = min(BACKOFF_MAX, BACKOFF_MIN * (2 ** min(loops, 3))) + random.random() * 0.05
        time.sleep(sleep_s)

def p95(latencies):
    if not latencies:
        return 0.0
    return statistics.quantiles(latencies, n=100)[94]

def try_import_psutil():
    try:
        import psutil  # noqa
        return psutil
    except Exception:
        return None

def saturation_cpu_pct():
    psutil = try_import_psutil()
    if not psutil:
        return None
    try:
        return psutil.cpu_percent(interval=0.2)
    except Exception:
        return None

def h0m_experiment(base: Path, pattern: str = DEFAULT_GLOB, n_writes: int = H0M_WRITES):
    """
    H₀M one-variable test:
    - Control: current parse error rate from existing files.
    - Treatment: write+read n_writes files with atomic writer and measure latency_p95 + errors.
    - Outcome lock: OUTCOME_LOCKS/H0M_JSON_INTEGRITY_FIX_<ts>.json
    """
    base.mkdir(parents=True, exist_ok=True)
    OUTCOME_LOCKS.mkdir(parents=True, exist_ok=True)

    # Control
    c_total, c_bad = scan_and_quarantine(base, pattern)
    control_error_rate = (c_bad / c_total) if c_total else 0.0

    # Treatment
    t_bad = 0
    write_lat = []
    t0 = time.time()
    for i in range(n_writes):
        payload = {
            "cycle": i,
            "result": {"ok": True, "value": i * 1.0},
            "ts": _now(),
        }
        fn = base / f"test_cycle_fix_{i}.json"
        s = time.perf_counter()
        try:
            atomic_json_write(fn, payload)
        except Exception as e:
            # If we can't even write, count as bad and continue.
            t_bad += 1
        else:
            # read back to verify and quarantine if somehow invalid
            if safe_json_read(fn) is None:
                t_bad += 1
        write_lat.append((time.perf_counter() - s) * 1000.0)

    dur = time.time() - t0
    treatment_error_rate = (t_bad / max(1, n_writes))
    latency_p95_ms = round(p95(write_lat), 3)
    throughput_eps = round(n_writes / max(dur, 1e-3), 3)
    cpu = saturation_cpu_pct()

    # Zero-regression gate: ensure p95 doesn't regress >10% vs control's observed write p95
    # (We don't have control latency series; we gate on absolute: p95 < 500ms default.)
    regression = latency_p95_ms > 500.0 or treatment_error_rate > control_error_rate

    lock = {
        "experiment_id": f"H0M_JSON_INTEGRITY_FIX_{int(time.time())}",
        "timestamp_utc": _now(),
        "h0m": {
            "hypothesis": "Atomic writes + safe read reduces JSON parse errors to 0% with no perf regression",
            "control": {"files_checked": c_total, "error_rate": round(control_error_rate, 6)},
            "treatment": {
                "writes": n_writes,
                "error_rate": round(treatment_error_rate, 6),
                "latency_p95_ms": latency_p95_ms,
                "throughput_eps": throughput_eps,
                "saturation_cpu_pct": cpu,
            },
            "decision": "PASS" if not regression else "ROLLBACK",
        },
        "golden_signals": {
            "latency_p95_ms": latency_p95_ms,
            "error_rate": round(treatment_error_rate, 6),
            "throughput_eps": throughput_eps,
            "saturation_cpu_pct": cpu,
        },
        "s2_3g": {
            "env": {
                "base": str(base),
                "pattern": pattern,
                "python": sys.version.split()[0],
                "platform": sys.platform,
            },
            "zero_regression_enforced": True,
        },
    }
    lock_path = OUTCOME_LOCKS / f"{lock['experiment_id']}.json"
    atomic_json_write(lock_path, lock)
    print(f"✅ Outcome lock written: {lock_path}")
    print(json.dumps(lock, indent=2))
    return lock

def main():
    print(f"🔧 AiCAN JSON Guard starting at {BASE}")
    # 1) Scan existing and quarantine bad files
    checked, bad = scan_and_quarantine(BASE, DEFAULT_GLOB)
    print(f"Scan complete: checked={checked} quarantined={bad}")

    # 2) Run bounded monitor so user sees progress in P2 without infinite loop
    monitor_directory(BASE, DEFAULT_GLOB, MAX_MONITOR_LOOPS)

    # 3) H₀M one-variable experiment + outcome lock
    _ = h0m_experiment(BASE, DEFAULT_GLOB, H0M_WRITES)
    print("🏁 H0M experiment complete.")

if __name__ == "__main__":
    main()
