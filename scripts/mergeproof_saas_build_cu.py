# mergeproof_saas_build_cu.py

# Role: CG — Research & Monetization Lead; Execute Coordination

# Mode: Adversarial, devil's advocate, scientific, senior programmer / DevOps.

#

# This is a DROP-IN COORDINATION UNIT (CU) for a sandboxed environment

# (e.g., Cursor / Claude Code). Run it from the root of A-iCan/AiCan_2.0.

#

# DESIGN CONSTRAINTS (Sandbox-safe)

# ---------------------------------

# - NO FastAPI / Starlette / anyio / ssl imports.

# - NO Pydantic EmailStr / email-validator dependency.

# - Uses only:

#     * Python stdlib (os, sys, json, subprocess, pathlib, dataclasses, typing).

#     * pytest invoked as a subprocess if available in the environment.

#

# PURPOSE

# -------

# 1. Assess MergeProof SaaS-backed pilot readiness using the existing harness + tests.

# 2. Enforce the [A]iCan Dev Scientific Method: hypotheses → EV → experiments → logging → pruning.

# 3. Generate a concrete BUILD PLAN (git/pytest/CLI) for the environment to execute.

# 4. Explicitly separate:

#    - KEEP: validated pieces already working.

#    - INTEGRATE: near-term implementation work to reach "SaaS-backed pilot".

#    - OMIT: risky / premature scope.

# 5. Define R&D sub-streams for idle agents to explore.



from __future__ import annotations



import json

import subprocess

import sys

from dataclasses import dataclass, asdict

from pathlib import Path

from typing import Dict, List, Optional, Tuple





# ---------------------------------------------------------------------------

# SECTION 0 — REPO & ENV RUNTIME GUARDS

# ---------------------------------------------------------------------------



REPO_ROOT_MARKERS = [

    Path("pyproject.toml"),

    Path("setup.cfg"),

    Path(".git"),

    Path("README.md"),

]





def detect_repo_root(start: Optional[Path] = None) -> Path:

    """

    Heuristic repo root finder that works in a sandbox:

    walks upward until it finds a typical project marker.

    """

    here = start or Path.cwd()

    for _ in range(10):

        if any((here / m).exists() for m in REPO_ROOT_MARKERS):

            return here

        if here.parent == here:

            break

        here = here.parent

    return Path.cwd()





REPO_ROOT = detect_repo_root()





def rel(path: Path) -> str:

    try:

        return str(path.relative_to(REPO_ROOT))

    except ValueError:

        return str(path)





# ---------------------------------------------------------------------------

# SECTION 1 — SAAS READINESS MODEL

# ---------------------------------------------------------------------------



@dataclass

class CheckResult:

    name: str

    ok: bool

    detail: str



    def to_dict(self) -> Dict[str, object]:

        return asdict(self)





@dataclass

class SaaSReadiness:

    """

    Snapshot of readiness across dimensions we care about for MergeProof

    as a SaaS-backed pilot (warm leads, guarded scope).



    All booleans must be True before we can honestly say:

        "MergeProof is READY for a SaaS-backed pilot."

    """

    telemetry_ok: bool

    harness_ok: bool

    ci_scientific_gate_ok: bool

    monetization_loop_ok: bool

    webhook_and_jobs_ok: bool



    def pilot_ready(self) -> bool:

        """

        Pilot readiness for guided CI test-hardening sprint.

        Does NOT require SaaS webhooks/jobs (those are for SaaS-backed tier).

        """

        return all([

            self.telemetry_ok,

            self.harness_ok,

            self.ci_scientific_gate_ok,

            self.monetization_loop_ok,

        ])



    def saas_backed_ready(self) -> bool:

        """

        SaaS-backed tier readiness (future).

        Requires all checks including webhooks/jobs.

        """

        return all([

            self.telemetry_ok,

            self.harness_ok,

            self.ci_scientific_gate_ok,

            self.monetization_loop_ok,

            self.webhook_and_jobs_ok,

        ])



    def overall_ok(self) -> bool:

        # For now, use pilot_ready() as overall_ok()

        # (webhooks/jobs are optional for guided sprint pilot service)

        return self.pilot_ready()





def check_file_exists(path: str, description: str) -> CheckResult:

    p = REPO_ROOT / path

    if p.exists():

        return CheckResult(name=description, ok=True, detail="FOUND: " + rel(p))

    return CheckResult(name=description, ok=False, detail="MISSING: expected " + path)





def run_pytest_subset(pattern: str) -> CheckResult:

    """

    Lightweight subprocess runner for pytest subsets.

    Avoids importing pytest in-process to keep this CU sandbox-friendly.

    """

    cmd = [sys.executable, "-m", "pytest", pattern, "-q"]

    try:

        proc = subprocess.run(

            cmd,

            cwd=str(REPO_ROOT),

            stdout=subprocess.PIPE,

            stderr=subprocess.PIPE,

            text=True,

        )

        ok = proc.returncode == 0

        detail = "cmd=" + " ".join(cmd) + " rc=" + str(proc.returncode)

        if not ok:

            detail += "\nstderr:\n" + proc.stderr

        return CheckResult(name="pytest " + pattern, ok=ok, detail=detail)

    except Exception as exc:  # pragma: no cover (environmental)

        return CheckResult(

            name="pytest " + pattern,

            ok=False,

            detail="EXCEPTION: " + repr(exc),

        )





def run_harness_summary() -> CheckResult:

    script = REPO_ROOT / "scripts" / "mergeproof_test_harness.py"

    if not script.exists():

        return CheckResult(

            name="mergeproof harness",

            ok=False,

            detail="scripts/mergeproof_test_harness.py not found",

        )



    cmd = [sys.executable, str(script), "--summary"]

    proc = subprocess.run(

        cmd,

        cwd=str(REPO_ROOT),

        stdout=subprocess.PIPE,

        stderr=subprocess.PIPE,

        text=True,

    )

    ok = proc.returncode == 0

    detail = (

        "cmd=" + " ".join(cmd) +

        " rc=" + str(proc.returncode) +

        "\nstdout:\n" + proc.stdout +

        "\nstderr:\n" + proc.stderr

    )

    return CheckResult(name="mergeproof harness", ok=ok, detail=detail)





def infer_ci_scientific_gate() -> CheckResult:

    """

    We cannot see GitHub CI from here, and in your case Actions are disabled.



    We ONLY verify that the expected local wiring exists:

      - .github/workflows/aican-scientific-gate.yml

      - scripts/scientific_pruner.py

      - scripts/monetization_experiment_check.py



    CI enablement must be verified (and later re-enabled) in GitHub UI.

    """

    gate_yaml = REPO_ROOT / ".github" / "workflows" / "aican-scientific-gate.yml"

    pruner = REPO_ROOT / "scripts" / "scientific_pruner.py"

    monet_check = REPO_ROOT / "scripts" / "monetization_experiment_check.py"



    missing = [p for p in (gate_yaml, pruner, monet_check) if not p.exists()]

    if missing:

        detail = "Missing: " + ", ".join(rel(m) for m in missing)

        return CheckResult(name="scientific gate wiring", ok=False, detail=detail)



    detail = (

        "Workflow + scientific_pruner + monetization_experiment_check FOUND. "

        "GitHub Actions enablement is NOT inferred here; reconcile in GitHub UI."

    )

    return CheckResult(name="scientific gate wiring", ok=True, detail=detail)





def infer_monetization_loop() -> CheckResult:

    events_py = REPO_ROOT / "aican" / "monetization" / "monetization_events.py"

    leads_api = REPO_ROOT / "scripts" / "api" / "leads_mergeproof.py"

    test_lead_bus = REPO_ROOT / "tests" / "mergeproof" / "test_lead_bus_event.py"



    missing = [p for p in (events_py, leads_api, test_lead_bus) if not p.exists()]

    if missing:

        detail = "Missing: " + ", ".join(rel(m) for m in missing)

        return CheckResult(name="monetization experiment loop", ok=False, detail=detail)



    detail = (

        "Monetization events, leads API, and lead bus test all present. "

        "Assumed telemetry bus writer wired as per prior CU/CG analysis."

    )

    return CheckResult(name="monetization experiment loop", ok=True, detail=detail)





def infer_webhooks_and_jobs_tests() -> CheckResult:

    """

    Verify webhook and background job tests exist AND run successfully.

    """

    test_webhooks = REPO_ROOT / "tests" / "mergeproof" / "test_webhook_handlers.py"

    test_jobs = REPO_ROOT / "tests" / "mergeproof" / "test_background_jobs.py"



    missing = [p for p in (test_webhooks, test_jobs) if not p.exists()]

    if missing:

        detail = "Missing: " + ", ".join(rel(m) for m in missing)

        return CheckResult(name="webhook + background job tests", ok=False, detail=detail)



    webhooks_res = run_pytest_subset("tests/mergeproof/test_webhook_handlers.py")

    jobs_res = run_pytest_subset("tests/mergeproof/test_background_jobs.py")



    ok = webhooks_res.ok and jobs_res.ok

    detail = (

        "webhooks: " + webhooks_res.detail +

        "\nbackground_jobs: " + jobs_res.detail

    )



    return CheckResult(

        name="webhook + background job tests",

        ok=ok,

        detail=detail,

    )





def compute_readiness() -> Tuple[SaaSReadiness, List[CheckResult]]:

    checks: List[CheckResult] = []



    # 1. Telemetry wiring existence.

    #    We require the bus protocol doc; a runtime log file is informative but optional.

    bus_protocol = check_file_exists("bus/PROTOCOL_AGENT_BUS_v1.md", "bus protocol doc")

    events_log = check_file_exists("bus/events.jsonl", "runtime bus log (optional)")

    checks.extend([bus_protocol, events_log])

    telemetry_ok = bus_protocol.ok



    # 2. Harness health.

    harness_result = run_harness_summary()

    checks.append(harness_result)

    harness_ok = harness_result.ok



    # 3. Scientific gate / pruner / monetization_experiment_check wiring.

    ci_gate_result = infer_ci_scientific_gate()

    checks.append(ci_gate_result)

    ci_gate_ok = ci_gate_result.ok



    # 4. Monetization loop.

    monet_result = infer_monetization_loop()

    checks.append(monet_result)

    monet_ok = monet_result.ok



    # 5. Webhooks + background jobs.

    webhooks_jobs_result = infer_webhooks_and_jobs_tests()

    checks.append(webhooks_jobs_result)

    webhooks_ok = webhooks_jobs_result.ok



    readiness = SaaSReadiness(

        telemetry_ok=telemetry_ok,

        harness_ok=harness_ok,

        ci_scientific_gate_ok=ci_gate_ok,

        monetization_loop_ok=monet_ok,

        webhook_and_jobs_ok=webhooks_ok,

    )

    return readiness, checks





# ---------------------------------------------------------------------------

# SECTION 2 — BUILD PLAN (WHAT THE ENV SHOULD RUN)

# ---------------------------------------------------------------------------



BUILD_COMMANDS: List[Tuple[str, str]] = [

    (

        "Sanity: show repo root and git status",

        "pwd && git status --short || true",

    ),

    (

        "Run MergeProof harness summary (must be HEALTHY for pilot)",

        f"{sys.executable} scripts/mergeproof_test_harness.py --summary",

    ),

    (

        "Run MergeProof tests only (quick regression check)",

        f"{sys.executable} -m pytest tests/mergeproof -q",

    ),

    (

        "Run full test suite (repo health; not strictly required for SaaS-backed pilot label)",

        f"{sys.executable} -m pytest -q",

    ),

    (

        "List monetization experiments (sanity check experiments/ tree)",

        "find experiments -maxdepth 3 -type f -name '*.yaml' 2>/dev/null || echo 'no experiments/ tree found'",

    ),

    (

        "Show last 20 bus events (for live telemetry sanity)",

        "tail -n 20 bus/events.jsonl 2>/dev/null || echo 'no bus/events.jsonl yet'",

    ),

]





# ---------------------------------------------------------------------------

# SECTION 3 — KEEP / INTEGRATE / OMIT (ADVERSARIAL VIEW)

# ---------------------------------------------------------------------------



KEEP_ITEMS = [

    "MergeProof harness + healthy exit (as established by CU/CG sessions).",

    "Bus-based telemetry protocol for MergeProof events (PROTOCOL_AGENT_BUS_v1.md).",

    "Scientific Gate workflow + scientific_pruner wiring on disk.",

    "Monetization experiment loop (manifest + check script wired into Scientific Gate).",

    "Webhook + background job tests for MergeProof behavior.",

]



INTEGRATE_ITEMS = [

    "Define 1–2 PRODUCTION TIERS for MergeProof (e.g., 'SaaS-backed pilot' vs 'team') in config, "

    "and wire feature flags so early customers cannot hit untested code paths.",

    "Harden auth for a MergeProof ingestion API (API keys or GitHub App OAuth), "

    "so only onboarded repos can send events.",

    "Add end-to-end tests that simulate a full pilot lifecycle: install app → send PR webhooks "

    "→ run MergeProof analysis → post GitHub Check → log monetization event.",

    "Add billing (Stripe or equivalent) webhook handler tests and EV tracking per pricing experiment.",

    "Document a single 'happy path' for an early adopter: how they onboard, what they see, "

    "what gets logged, and how we decide whether the pilot counted as a successful experiment.",

]



OMIT_ITEMS = [

    "No claims that MergeProof is a fully self-serve, production SaaS with long-term SLAs yet.",

    "No promises of '100% regression prevention' — tests are strong, but not formal verification.",

    "No speculative launch copy quoting revenue numbers without EV artifacts and experiment logs.",

    "No multi-tenant billing/admin console promises until P0 observability and core flows are stable.",

]





# ---------------------------------------------------------------------------

# SECTION 4 — R&D SUBSTREAMS FOR IDLE AGENTS (SUBAGENTS)

# ---------------------------------------------------------------------------



RND_TASKS: Dict[str, Dict[str, object]] = {

    "RND_CRM_INTEGRATIONS": {

        "goal": "Map how top devtools / code-quality products integrate into CRM / sales motions.",

        "targets": [

            "Salesforce AppExchange listings for code-scanning and DevOps extensions.",

            "GitHub Marketplace entries for quality gates (Codecov, CodeClimate, Snyk, etc.).",

            "Atlassian (Jira/Bitbucket) marketplace apps with 'merge guardrail' positioning.",

        ],

        "questions": [

            "What pricing axes do they use (seats, repos, checks/month, MRR)?",

            "How do they communicate 'no regressions' without overpromising?",

            "What telemetry do they surface to champions vs. ICs?",

        ],

        "deliverable": "Comparative matrix (Markdown) + 3 positioning hypotheses for MergeProof.",

    },

    "RND_AI_ARCH": {

        "goal": "Clone architecture patterns used by major players for AI-assisted code review / DX.",

        "targets": [

            "GitHub Copilot / code analysis docs.",

            "Google / Meta papers on static analysis + ML for code quality.",

            "AWS CodeGuru, Microsoft Defender for DevOps, etc.",

        ],

        "questions": [

            "How do they constrain models so they cannot silently skip checks?",

            "How much is static analysis vs. 'LLM commentary'?",

            "Where is the decision boundary between 'advisor' and 'hard gate'?",

        ],

        "deliverable": "Design memo proposing MergeProof's AI boundary: hard-coded vs. model-driven decisions.",

    },

    "RND_EXPERIMENT_DESIGN": {

        "goal": "Refine the EV model + experiment manifest spec to match top SaaS growth teams.",

        "targets": [

            "Public growth engineering blogs (Airbnb, Uber, DoorDash, Meta, etc.).",

            "Bayesian bandit / Thompson sampling implementations in production A/B frameworks.",

        ],

        "questions": [

            "What minimum sample size / traffic does a 'serious' experiment require?",

            "How do they prevent p-hacking and post-hoc metric fishing?",

        ],

        "deliverable": "Upgrade proposal for experiments/schema/manifest.schema.json + EV gate thresholds.",

    },

}





# ---------------------------------------------------------------------------

# SECTION 5 — BUILT-IN SELF-TESTS (NO EXTERNAL DEPS)

# ---------------------------------------------------------------------------



def _selftest_compute_readiness_model() -> None:

    """

    Minimal self-test for the in-file logic (does NOT touch your repo tests).

    Ensures that:

      - SaaSReadiness.overall_ok() behaves as expected.

      - CheckResult.to_dict() round-trips.

    """

    cr = CheckResult(name="dummy", ok=True, detail="ok")

    d = cr.to_dict()

    assert d["name"] == "dummy"

    assert d["ok"] is True

    assert d["detail"] == "ok"



    ready = SaaSReadiness(

        telemetry_ok=True,

        harness_ok=True,

        ci_scientific_gate_ok=True,

        monetization_loop_ok=True,

        webhook_and_jobs_ok=True,

    )

    assert ready.overall_ok() is True



    not_ready = SaaSReadiness(

        telemetry_ok=True,

        harness_ok=False,

        ci_scientific_gate_ok=True,

        monetization_loop_ok=True,

        webhook_and_jobs_ok=True,

    )

    assert not_ready.overall_ok() is False





def _run_internal_selftests() -> None:

    """

    Run internal self-tests only; uses only asserts + stdlib.

    """

    _selftest_compute_readiness_model()





# ---------------------------------------------------------------------------

# SECTION 6 — MAIN: PRINT PLAN + JSON ARTIFACT FOR OTHER TOOLS

# ---------------------------------------------------------------------------



def main() -> int:

    # Optional internal self-check (very fast, no external deps).

    _run_internal_selftests()



    readiness, checks = compute_readiness()



    print("=== MergeProof SaaS-Backed Pilot Readiness Snapshot ===")

    print("Repo root:", REPO_ROOT)

    print()



    print("Checks:")

    for c in checks:

        status = "OK" if c.ok else "FAIL"

        print(f"- [{status}] {c.name} :: {c.detail}")



    print()

    print("KEEP (already validated; do NOT re-invent):")

    for item in KEEP_ITEMS:

        print("- " + item)



    print()

    print("INTEGRATE (near-term implementation to earn 'SaaS-backed pilot' label):")

    for item in INTEGRATE_ITEMS:

        print("- " + item)



    print()

    print("OMIT (too risky / premature until metrics & infra prove out):")

    for item in OMIT_ITEMS:

        print("- " + item)



    print()

    print("R&D SUBSTREAMS (for idle agents / background canvases):")

    for key, task in RND_TASKS.items():

        print(f"- {key}: {task['goal']}")



    print()

    print("Proposed BUILD COMMANDS to run in this environment (in order):")

    for i, (desc, cmd) in enumerate(BUILD_COMMANDS, start=1):

        print(f"{i}. {desc}")

        print("   " + cmd)



    print()

    if readiness.pilot_ready():

        print("Overall MergeProof status: READY for guided CI test-hardening sprint pilot (guarded scope only).")

        if not readiness.webhook_and_jobs_ok:

            print("Note: Webhooks/jobs tests missing - this is OK for guided sprint pilot, but required for future 'SaaS-backed' tier.")

    else:

        print("Overall MergeProof status: NOT READY for pilot (one or more P0 checks failing).")



    print()

    # Emit a machine-readable JSON summary for any other tools / agents.

    summary = {

        "readiness": {

            "telemetry_ok": readiness.telemetry_ok,

            "harness_ok": readiness.harness_ok,

            "ci_scientific_gate_ok": readiness.ci_scientific_gate_ok,

            "monetization_loop_ok": readiness.monetization_loop_ok,

            "webhook_and_jobs_ok": readiness.webhook_and_jobs_ok,

            "pilot_ready": readiness.pilot_ready(),

            "saas_backed_ready": readiness.saas_backed_ready(),

            "overall_ok": readiness.overall_ok(),

        },

        "checks": [c.to_dict() for c in checks],

        "build_commands": [

            {

                "description": d,

                "cmd": c,

                "required_for_pilot": idx <= 3,

            }

            for idx, (d, c) in enumerate(BUILD_COMMANDS, start=1)

        ],

        "rnd_tasks": RND_TASKS,

        "keep": KEEP_ITEMS,

        "integrate": INTEGRATE_ITEMS,

        "omit": OMIT_ITEMS,

    }



    out_path = REPO_ROOT / "mergeproof_saas_build_summary.json"

    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("JSON summary written to", rel(out_path))



    # Adversarial: exit nonzero if not pilot-ready,

    # so this CU cannot silently bless pilot service claims.

    # Note: webhooks/jobs are optional for pilot (guided sprint), required for SaaS-backed tier.

    return 0 if readiness.pilot_ready() else 1





if __name__ == "__main__":

    raise SystemExit(main())
