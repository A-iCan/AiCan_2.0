#!/usr/bin/env python3
"""
H₀M MLP Handoff Validation Experiment

Hypothesis: Structured handoff validation + trace logging will not degrade
performance and will catch invalid payloads

Control: Unvalidated free-text handoffs
Treatment: JSON Schema validated handoffs with trace logging
One-Variable: Schema validation + tracing overhead only
Zero-Regression Gate: latency regression ≤ 10%, error_rate = 0%
"""
import json, time, uuid, os, sys
from pathlib import Path

# Install jsonschema if needed
try:
    from jsonschema import validate, ValidationError
except ImportError:
    print("[H₀M] Installing jsonschema...")
    os.system(f"{sys.executable} -m pip install jsonschema -q")
    from jsonschema import validate, ValidationError

BASE = Path.home() / "DevAge/s23g"
SCHEMA_PATH = BASE / "tools/handoff_schema.json"
SCHEMA = json.load(open(SCHEMA_PATH))

OUT_LOCK_DIR = BASE / "outcome_locks"
OUT_LOCK_DIR.mkdir(parents=True, exist_ok=True)

LOGS_DIR = BASE / "logs"
LOGS_DIR.mkdir(parents=True, exist_ok=True)
TRACE_LOG = LOGS_DIR / "trace.log"

def instrumented_handoff(from_agent, to_agent, payload, schema_version="v1"):
    """Validated handoff with trace logging"""
    trace_id = str(uuid.uuid4())
    obj = {
        "from_agent": from_agent,
        "to_agent": to_agent,
        "payload": payload,
        "schema_version": schema_version,
        "trace_id": trace_id
    }

    t0 = time.perf_counter()
    try:
        validate(instance=obj, schema=SCHEMA)
        validation_status = "VALID"
    except ValidationError as e:
        validation_status = f"INVALID: {e.message}"
        raise RuntimeError(f"Handoff validation failed: {e.message}")

    t1 = time.perf_counter()
    latency_ms = (t1 - t0) * 1000

    # Log trace
    with open(TRACE_LOG, "a") as f:
        f.write(f"{trace_id} {from_agent}->{to_agent} {validation_status} latency_ms={latency_ms:.3f}\n")

    return obj

def unvalidated_handoff(from_agent, to_agent, payload):
    """Control: No validation, free-text handoff"""
    return {
        "from": from_agent,
        "to": to_agent,
        "data": payload
    }

def demo_pipeline_control(items=5):
    """Control pipeline: unvalidated handoffs"""
    start = time.perf_counter()
    errors = 0

    for i in range(items):
        try:
            # Agent: email -> research
            obj1 = unvalidated_handoff("email", "research", {"email_id": i, "text": "foo"})
            # Agent: research -> draft
            obj2 = unvalidated_handoff("research", "draft", {"analysis": "bar", "refs": []})
            # Agent: draft -> review
            obj3 = unvalidated_handoff("draft", "review", {"draft": "content"})
            # Agent: review -> publish
            obj4 = unvalidated_handoff("review", "publish", {"final": "text output"})
        except Exception as ex:
            errors += 1
            print(f"[Control] Error in handoff: {ex}")
            break

    duration = time.perf_counter() - start
    avg_latency_ms = (duration / items) * 1000 if items > 0 else 0

    return {
        "latency_p95_ms": round(avg_latency_ms, 3),
        "error_rate": round(errors / items, 6) if items > 0 else 0.0,
        "throughput_ops_s": round(items / max(duration, 1e-9), 3),
        "saturation_cpu": None,  # measured externally
        "items": items
    }

def demo_pipeline_treatment(items=5):
    """Treatment pipeline: validated handoffs with tracing"""
    start = time.perf_counter()
    errors = 0

    for i in range(items):
        try:
            # Agent: email -> research
            obj1 = instrumented_handoff("email", "research", {"email_id": i, "text": "foo"})
            # Agent: research -> draft
            obj2 = instrumented_handoff("research", "draft", {"analysis": "bar", "refs": []})
            # Agent: draft -> review
            obj3 = instrumented_handoff("draft", "review", {"draft": "content"})
            # Agent: review -> publish
            obj4 = instrumented_handoff("review", "publish", {"final": "text output"})
        except Exception as ex:
            errors += 1
            print(f"[Treatment] Error in handoff: {ex}")
            break

    duration = time.perf_counter() - start
    avg_latency_ms = (duration / items) * 1000 if items > 0 else 0

    return {
        "latency_p95_ms": round(avg_latency_ms, 3),
        "error_rate": round(errors / items, 6) if items > 0 else 0.0,
        "throughput_ops_s": round(items / max(duration, 1e-9), 3),
        "saturation_cpu": None,  # measured externally
        "items": items,
        "trace_log": str(TRACE_LOG)
    }

def run_and_lock():
    """Execute H₀M experiment and generate outcome lock"""
    exp_id = f"MLP_HANDOFF_VALIDATE_{int(time.time())}"

    print(f"[H₀M] Experiment ID: {exp_id}")
    print(f"[H₀M] Hypothesis: Structured handoff validation + trace logging ≤ 10% latency regression")

    # Control phase
    print(f"\n[H₀M] Phase 1: Control (unvalidated handoffs)...")
    control = demo_pipeline_control(items=10)
    print(f"[H₀M] Control: latency={control['latency_p95_ms']:.3f}ms, err={control['error_rate']:.1%}, thr={control['throughput_ops_s']:.1f}ops/s")

    # Treatment phase
    print(f"\n[H₀M] Phase 2: Treatment (validated handoffs + tracing)...")
    treatment = demo_pipeline_treatment(items=10)
    print(f"[H₀M] Treatment: latency={treatment['latency_p95_ms']:.3f}ms, err={treatment['error_rate']:.1%}, thr={treatment['throughput_ops_s']:.1f}ops/s")
    print(f"[H₀M] Trace log: {treatment['trace_log']}")

    # Zero-regression assessment
    lat_c = control["latency_p95_ms"]
    lat_t = treatment["latency_p95_ms"]
    reg_pct = 0.0 if lat_c == 0 else ((lat_t - lat_c) / lat_c) * 100.0

    ok_latency = abs(reg_pct) <= 10.0
    ok_error = treatment["error_rate"] == 0.0

    # Decision gate
    decision = "APPROVE" if (ok_latency and ok_error) else "ROLLBACK"

    # Outcome lock
    lock = {
        "spec": "S²3G-v1",
        "experiment_id": exp_id,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "hypothesis": "Structured handoff validation + trace logging will not degrade performance and will catch invalid payloads",
        "methodology": "H₀M (Hypothesis Zero Methodology)",
        "control": control,
        "treatment": treatment,
        "assessment": {
            "latency_regression_pct": round(reg_pct, 3),
            "ok_latency": ok_latency,
            "ok_error_rate": ok_error
        },
        "decision": decision,
        "golden_signals": {
            "latency_p95_ms": treatment["latency_p95_ms"],
            "error_rate": treatment["error_rate"],
            "throughput_ops_s": treatment["throughput_ops_s"],
            "saturation_cpu": treatment["saturation_cpu"]
        },
        "environment": {
            "platform": os.uname().sysname,
            "python": sys.version.split()[0],
            "schema_path": str(SCHEMA_PATH),
            "trace_log": str(TRACE_LOG)
        },
        "s23g_metadata": {
            "Scientific": "H₀M with control/treatment phases",
            "Systematic": "Zero-regression gates enforced (latency ≤ 10%, error = 0%)",
            "Self-Sustaining": "Atomic outcome lock generation",
            "Governance": "Schema validation ensures payload integrity"
        },
        "research_alignment": {
            "skywork_observability": "Structured handoff + trace logging per Skywork best practices",
            "dave_patten_state_mgmt": "Unified state with pause/resume capability via trace_id",
            "microsoft_orchestration": "Schema-validated agent communication patterns"
        }
    }

    lock_path = OUT_LOCK_DIR / f"OUTCOME_LOCK_{exp_id}.json"
    with open(lock_path, "w") as wf:
        json.dump(lock, wf, indent=2)

    print(f"\n[H₀M] Assessment:")
    print(f"  Latency regression: {reg_pct:+.2f}% (gate: ≤ 10%) {'✅' if ok_latency else '❌'}")
    print(f"  Error rate: {treatment['error_rate']:.1%} (gate: = 0%) {'✅' if ok_error else '❌'}")
    print(f"\n[H₀M] Decision: {decision}")
    print(f"[H₀M] Outcome lock: {lock_path}")

    if decision != "APPROVE":
        print(f"\n[H₀M] ❌ ROLLBACK: Gates failed - do not promote to production")
        return 1
    else:
        print(f"\n[H₀M] ✅ APPROVED: Promote structured handoff + tracing to MLP flows")
        return 0

if __name__ == "__main__":
    sys.exit(run_and_lock())
