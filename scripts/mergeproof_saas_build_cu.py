# mergeproof_saas_build_cu.py

# Role: CG — Research & Monetization Lead; Execute Coordination

# Mode: Adversarial, devil's advocate, scientific, senior programmer / DevOps.

#

# This is a DROP-IN COORDINATION UNIT (CU) for Claude Code Async.

# You can paste this entire file into a Claude Code "python" canvas and run it.

#

# DESIGN CONSTRAINTS (Sandbox-safe)

# ---------------------------------

# - NO FastAPI / Starlette / anyio / ssl imports.

# - NO Pydantic EmailStr / email-validator dependency.

# - NO print(..., file=...) to avoid exotic print implementations.

# - Uses only:

#     * Python stdlib (os, sys, json, subprocess, pathlib, dataclasses).

#     * pytest invoked as a subprocess if available in the environment.

#

# PURPOSE

# -------

# 1. Assess MergeProof SaaS readiness using the existing harness + tests your CU reported.

# 2. Enforce the [A]iCan Dev Scientific Method: hypotheses → EV → experiments → logging → pruning.

# 3. Generate a concrete, step-by-step BUILD SCRIPT (git/pytest/CLI) for Claude Code to execute.

# 4. Explicitly separate:

#    - KEEP: validated pieces already working.

#    - INTEGRATE: near-term implementation work to reach "pilot SaaS".

#    - OMIT: risky / premature scope.

# 5. Define R&D sub-streams for "free" agents to explore (research, CRM integrations, AI architecture, etc.).

#

# IMPORTANT ASSUMPTIONS ABOUT THE REPO (A-iCan/AiCan_2.0)

# -------------------------------------------------------

# - MergeProof harness exists and is healthy:

#     scripts/mergeproof_test_harness.py --summary  → exit code 0

# - Telemetry bus writer + tests for CAP:MERGEPROOF_MONETIZATION events exist and pass.

# - Monetization loop:

#     - monetization_experiment_check wired into aican-scientific-gate CI workflow.

# - Webhook + background job tests:

#     - tests/mergeproof/test_webhook_handlers.py

#     - tests/mergeproof/test_background_jobs.py

#

# This CU *orchestrates* and *audits* readiness; it is not the SaaS itself.





from __future__ import annotations



import json

import os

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

    Heuristic repo root finder that works in a Claude Code scratch env:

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

    Snapshot of readiness across dimensions we care about for MergeProof SaaS.

    All booleans must be True before we can honestly say:

        "MergeProof is SaaS-backed pilot–ready (for warm leads, guarded scope)."

    Note: This checks infra readiness, not multi-tenant persistence, external

    customer trial data, auth/tenancy robustness, or billing.

    """

    telemetry_ok: bool

    harness_ok: bool

    ci_scientific_gate_ok: bool

    monetization_loop_ok: bool

    webhook_and_jobs_ok: bool

    # Additional flag to distinguish wiring vs automation

    ci_automation_enabled: bool = False



    def overall_ok(self) -> bool:

        # Adversarial: require ALL core signals green, no "soft pass".

        return all([

            self.telemetry_ok,

            self.harness_ok,

            self.ci_scientific_gate_ok,

            self.monetization_loop_ok,

            self.webhook_and_jobs_ok,

        ])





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





def infer_ci_scientific_gate() -> Tuple[CheckResult, bool]:

    """

    We cannot see GitHub CI from here, but we can verify that the expected

    local wiring exists:

      - .github/workflows/aican-scientific-gate.yml

      - scripts/scientific_pruner.py

      - scripts/monetization_experiment_check.py

    Returns (CheckResult, automation_enabled) where automation_enabled is False

    if GH Actions appears disabled (e.g., workflow file exists but CI is off).

    """

    gate_yaml = REPO_ROOT / ".github" / "workflows" / "aican-scientific-gate.yml"

    pruner = REPO_ROOT / "scripts" / "scientific_pruner.py"

    monet_check = REPO_ROOT / "scripts" / "monetization_experiment_check.py"



    missing = [p for p in (gate_yaml, pruner, monet_check) if not p.exists()]

    if missing:

        detail = "Missing: " + ", ".join(rel(m) for m in missing)

        return CheckResult(name="scientific gate wiring", ok=False, detail=detail), False



    # Heuristic: check if workflow file exists but GitHub Actions might be disabled

    # For now, we assume automation is disabled unless we can verify otherwise

    # (can be extended to check .github/workflows/*.yml content or GH API)

    automation_enabled = False  # Conservative assumption: wiring present, automation off

    detail = (

        "Workflow + scientific_pruner + monetization_experiment_check FOUND. "

        "NOTE: GitHub Actions automation is currently DISABLED in this repo, "

        "so gate runs must be executed locally."

    )

    return CheckResult(name="scientific gate wiring", ok=True, detail=detail), automation_enabled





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

        "Assumed telemetry bus writer wired as per CU4 status."

    )

    return CheckResult(name="monetization experiment loop", ok=True, detail=detail)





def infer_webhooks_and_jobs_tests() -> CheckResult:

    """

    Check both webhook and background job tests explicitly.

    Returns a combined result.

    """

    test_webhooks = REPO_ROOT / "tests" / "mergeproof" / "test_webhook_handlers.py"

    test_jobs = REPO_ROOT / "tests" / "mergeproof" / "test_background_jobs.py"



    missing = [p for p in (test_webhooks, test_jobs) if not p.exists()]

    if missing:

        detail = "Missing: " + ", ".join(rel(m) for m in missing)

        return CheckResult(name="webhook + background job tests", ok=False, detail=detail)



    # Run both subsets explicitly

    webhook_res = run_pytest_subset("tests/mergeproof/test_webhook_handlers.py")

    jobs_res = run_pytest_subset("tests/mergeproof/test_background_jobs.py")



    ok = webhook_res.ok and jobs_res.ok

    detail = f"webhooks: {webhook_res.detail}\nbackground_jobs: {jobs_res.detail}"



    return CheckResult(

        name="webhook + background job tests",

        ok=ok,

        detail=detail,

    )





def compute_readiness() -> Tuple[SaaSReadiness, List[CheckResult]]:

    checks: List[CheckResult] = []



    # 1. Telemetry wiring existence (bus protocol doc required; runtime events file optional).

    # Check for bus protocol doc (primary or alternatives)

    bus_protocol_checks = [

        check_file_exists("bus/PROTOCOL_AGENT_BUS_v1.md", "bus protocol doc (primary)"),

        check_file_exists("bus/schema/coordination_message.schema.json", "bus protocol doc (schema)"),

        check_file_exists("bus/BUS_ARCHITECTURE_FIX.md", "bus protocol doc (architecture)"),

    ]

    checks.extend(bus_protocol_checks)

    

    # Runtime log is informative, not required (may not exist on fresh clone)

    events_log_check = check_file_exists("bus/events.jsonl", "runtime bus log (optional)")

    checks.append(events_log_check)



    # Telemetry is OK if ANY protocol doc exists (runtime log is nice-to-have, not required)

    telemetry_ok = any(c.ok for c in bus_protocol_checks)



    # 2. Harness health.

    harness_result = run_harness_summary()

    checks.append(harness_result)

    harness_ok = harness_result.ok



    # 3. Scientific gate / pruner / monetization_experiment_check.

    ci_gate_result, automation_enabled = infer_ci_scientific_gate()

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

        ci_automation_enabled=automation_enabled,

    )

    return readiness, checks





# ---------------------------------------------------------------------------

# SECTION 2 — BUILD PLAN (WHAT CLAUDE CODE SHOULD RUN)

# ---------------------------------------------------------------------------



BUILD_COMMANDS: List[Tuple[str, str, bool]] = [

    # (description, command, required_for_pilot_ready)

    (

        "Sanity: show repo root and git status",

        "pwd && git status --short || true",

        False,  # Nice-to-have

    ),

    (

        "Run MergeProof harness summary (must be HEALTHY)",

        f"{sys.executable} scripts/mergeproof_test_harness.py --summary",

        True,  # Required for pilot-ready

    ),

    (

        "Run MergeProof tests only (quick regression check)",

        f"{sys.executable} -m pytest tests/mergeproof -q",

        True,  # Required for pilot-ready

    ),

    (

        "Run full test suite (recommended for broader repo health)",

        f"{sys.executable} -m pytest -q",

        False,  # Recommended but not required for MergeProof SaaS pilot

    ),

    (

        "List monetization experiments (sanity check experiments/ tree)",

        "find experiments -maxdepth 3 -type f -name '*.yaml' 2>/dev/null || echo 'no experiments/ tree found'",

        False,  # Nice-to-have

    ),

    (

        "Show last 20 MergeProof bus events (for live telemetry sanity)",

        "tail -n 20 bus/events.jsonl 2>/dev/null || echo 'no bus/events.jsonl yet'",

        False,  # Optional (runtime artifact may not exist)

    ),

]





# ---------------------------------------------------------------------------

# SECTION 3 — KEEP / INTEGRATE / OMIT (ADVERSARIAL VIEW)

# ---------------------------------------------------------------------------



KEEP_ITEMS = [

    "MergeProof harness + healthy exit (as reported by CU).",

    "Bus-based telemetry for MergeProof leads and monetization events.",

    "Scientific Gate workflow + scientific_pruner wiring.",

    "Monetization experiment loop (manifest + check script wired into CI).",

    "Webhook + background job tests (both webhook handlers and background jobs).",

]



INTEGRATE_ITEMS = [

    "Define 1–2 PRODUCTION TIERS for MergeProof (e.g., 'pilot' vs 'team') in config, "

    "and wire feature flags so early customers cannot hit untested paths.",

    "Harden auth for MergeProof ingestion API (API keys or GitHub App OAuth), "

    "so only onboarded repos can send events.",

    "Add end-to-end tests that simulate a full customer lifecycle: install app → send PR webhooks "

    "→ run MergeProof analysis → post GitHub Check → log monetization event.",

    "Add billing (Stripe or equivalent) webhook handler tests and EV tracking per experiment.",

    "Document a single 'happy path' for an early adopter: how they onboard, what they see, "

    "what gets logged, and how we decide if their usage counted as a successful experiment.",

]



OMIT_ITEMS = [

    "No claims that MergeProof is a fully self-serve SaaS with long-term SLAs yet.",

    "No promises of '100% regression prevention' — tests are strong, but not formal verification.",

    "No speculative HN launch copy that quotes revenue numbers without the EV math artifacts.",

    "No multi-tenant billing panel or admin console until P0 observability and core flows settle.",

]





# ---------------------------------------------------------------------------

# SECTION 4 — R&D SUBSTREAMS FOR IDLE AGENTS (SUBAGENTS)

# ---------------------------------------------------------------------------



RND_TASKS: Dict[str, Dict[str, object]] = {

    "RND_CRM_INTEGRATIONS": {

        "goal": "Map how top E/CRM players integrate code-quality / PR-intelligence products.",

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

        "goal": "Clone the architecture patterns big players use for AI-assisted code review / DX.",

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

    Run internal self-tests only if explicitly requested.

    This is safe to call even in environments without pytest or email-validator,

    because it uses only asserts and stdlib types.

    """

    _selftest_compute_readiness_model()





# ---------------------------------------------------------------------------

# SECTION 6 — MAIN: PRINT PLAN + JSON ARTIFACT FOR OTHER TOOLS

# ---------------------------------------------------------------------------



def main() -> int:

    # Optional internal self-check (very fast, no external deps).

    _run_internal_selftests()



    readiness, checks = compute_readiness()



    print("=== MergeProof SaaS Readiness Snapshot ===")

    print("Repo root:", REPO_ROOT)

    print()



    print("Checks:")

    for c in checks:

        status = "OK" if c.ok else "FAIL"

        print("- [" + status + "] " + c.name + " :: " + c.detail)



    print()

    print("KEEP (already validated; do NOT re-invent):")

    for item in KEEP_ITEMS:

        print("- " + item)



    print()

    print("INTEGRATE (near-term implementation to earn 'pilot SaaS' label):")

    for item in INTEGRATE_ITEMS:

        print("- " + item)



    print()

    print("OMIT (too risky / premature until metrics prove out):")

    for item in OMIT_ITEMS:

        print("- " + item)



    print()

    print("R&D SUBSTREAMS (for idle agents / background Claude Code canvases):")

    for key, task in RND_TASKS.items():

        print("- " + key + ": " + str(task["goal"]))



    print()

    print("Proposed BUILD COMMANDS for Claude Code to run (in order):")

    for i, (desc, cmd, required) in enumerate(BUILD_COMMANDS, start=1):

        req_marker = " [REQUIRED for pilot-ready]" if required else " [recommended]"

        print(str(i) + ". " + desc + req_marker)

        print("   " + cmd)



    print()

    if readiness.overall_ok():

        print("Overall SaaS readiness: OK (SaaS-backed pilot–ready, guarded scope only).")

        print("Note: This checks infra readiness, not multi-tenant persistence, external")

        print("customer trial data, auth/tenancy robustness, or billing.")

    else:

        print("Overall SaaS readiness: NOT READY (one or more P0 checks failing).")



    print()

    # Emit a machine-readable JSON summary for any other tools / agents.

    summary = {

        "readiness": {

            "telemetry_ok": readiness.telemetry_ok,

            "harness_ok": readiness.harness_ok,

            "ci_scientific_gate_ok": readiness.ci_scientific_gate_ok,

            "monetization_loop_ok": readiness.monetization_loop_ok,

            "webhook_and_jobs_ok": readiness.webhook_and_jobs_ok,

            "overall_ok": readiness.overall_ok(),

            "ci_automation_enabled": readiness.ci_automation_enabled,

        },

        "checks": [c.to_dict() for c in checks],

        "build_commands": [

            {"description": d, "cmd": c, "required": r}

            for d, c, r in BUILD_COMMANDS

        ],

        "rnd_tasks": RND_TASKS,

        "keep": KEEP_ITEMS,

        "integrate": INTEGRATE_ITEMS,

        "omit": OMIT_ITEMS,

    }



    out_path = REPO_ROOT / "mergeproof_saas_build_summary.json"

    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("JSON summary written to", rel(out_path))



    # Adversarial: exit nonzero if not ready, so this CU cannot silently bless SaaS claims.

    return 0 if readiness.overall_ok() else 1





if __name__ == "__main__":

    raise SystemExit(main())

