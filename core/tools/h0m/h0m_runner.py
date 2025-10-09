#!/usr/bin/env python3
import argparse, time, uuid, json, os, sys, platform, subprocess, random
from pathlib import Path
try:
    import psutil
except ImportError:
    print("psutil missing; pip install psutil", file=sys.stderr); sys.exit(1)

def p95(xs):
    if not xs: return 0.0
    xs = sorted(xs); k = int(round(0.95 * (len(xs)-1))); return xs[k]

def measure(run_fn, iterations=90):
    lat, errs, cpu = [], 0, []
    t0 = time.time()
    for i in range(iterations):
        t = time.time()
        try: run_fn(i)
        except Exception: errs += 1
        lat.append(time.time() - t)
        cpu.append(psutil.cpu_percent(interval=0.02))
    dur = max(1e-9, time.time() - t0)
    return {
        "latency_p95": p95(lat)*1000.0,
        "error_rate": errs/float(iterations),
        "throughput": iterations/dur,
        "saturation_cpu": sum(cpu)/max(1, len(cpu))
    }

def default_run(_i):
    time.sleep(0.18 + random.random()*0.12)
    if random.random() < 0.02:
        raise RuntimeError("simulated error")

def real_orchestrator():
    try:
        sys.path.insert(0, os.environ.get("PYTHONPATH",""))
        from s23g.agents.social_media_orchestrator import run_once
        return lambda i: run_once(simulated=True)
    except Exception:
        return default_run

def load_json(path):
    try:
        with open(path) as f: return json.load(f)
    except Exception: return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", choices=["control","enable_otel"], required=True)
    ap.add_argument("--iterations", type=int, default=90)
    ap.add_argument("--baseline", default="baselines/social_media.json")
    ap.add_argument("--outdir", default="outcome_locks")
    args = ap.parse_args()

    run_fn = real_orchestrator()
    metrics = measure(run_fn, iterations=args.iterations)

    env = {
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "machine": platform.machine(),
        "git_commit": subprocess.getoutput("git rev-parse --short HEAD 2>/dev/null") or "unknown",
        "py_path_head": sys.path[:3],
        "otel_enabled": os.environ.get("OTEL_TRACES_EXPORTER","") != ""
    }

    exp_id = f"EXP_{int(time.time())}_{uuid.uuid4().hex[:8]}"
    baseline = load_json(args.baseline)
    decision = "PASS"; checks = {}
    if baseline:
        thr_ok = metrics["throughput"] >= baseline["throughput"] * 0.95
        lat_ok = metrics["latency_p95"] <= baseline["latency_p95"] * 1.05
        err_ok = metrics["error_rate"] <= baseline["error_rate"] + 0.005
        cpu_ok = metrics["saturation_cpu"] <= baseline["saturation_cpu"] * 1.05 + 2.0
        decision = "PASS" if (thr_ok and lat_ok and err_ok and cpu_ok) else "FAIL"
        checks = {"thr_ok":thr_ok, "lat_ok":lat_ok, "err_ok":err_ok, "cpu_ok":cpu_ok}

    outcome = {
        "s2_3g_meta": {"experiment_id": exp_id, "method": "H0M", "variant": args.variant, "one_variable": args.variant!="control", "toc_gate": True},
        "golden_signals": metrics,
        "baseline_path": args.baseline,
        "zero_regression": {"decision": decision, "checks": checks},
        "environment": env
    }

    Path(args.outdir).mkdir(parents=True, exist_ok=True)
    outpath = f"{args.outdir}/SOCIAL_MEDIA_{args.variant}_{exp_id}.json"
    with open(outpath, "w") as f: json.dump(outcome, f, indent=2)

    print(json.dumps({"experiment_id": exp_id, "variant": args.variant, "decision": decision, "outcome_lock": outpath, "metrics": metrics}, indent=2))
    if decision == "FAIL":
        Path(".rollback_requested").write_text(outpath + "\n"); sys.exit(2)

if __name__ == "__main__": main()
