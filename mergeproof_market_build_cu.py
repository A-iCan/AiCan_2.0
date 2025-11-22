# mergeproof_market_build_cu.py
# Role: CG — Research & Monetization Lead; Execute Coordination
# Mode: Adversarial, devil's advocate, scientific, senior programmer / DevOps.
# Target: Claude Code Async / GitHub Codespaces / local dev.
#
# This CU is a SELF-CONTAINED COORDINATION SCRIPT you can paste and run.
# It does NOT depend on FastAPI/ssl/email-validator. It only uses stdlib + subprocess.
#
# PURPOSE
# -------
# Turn the current MergeProof state into a viable market product by:
#   1) Auditing repo reality vs "SaaS-ready" claims.
#   2) Identifying KEEP / INTEGRATE / OMIT workstreams.
#   3) Generating concrete TASK LISTS + SPRINT BACKLOG as JSON files.
#   4) Emitting shell commands that Claude Code / Codex agents can execute.
#
# You run this script from the root of A-iCan/AiCan_2.0.

from __future__ import annotations

import json
import os
import subprocess
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple


REPO_ROOT_MARKERS = [
    Path("pyproject.toml"),
    Path("setup.cfg"),
    Path(".git"),
    Path("README.md"),
]


def detect_repo_root(start: Optional[Path] = None) -> Path:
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
# SECTION 1 — DATA MODELS
# ---------------------------------------------------------------------------

@dataclass
class CheckResult:
    name: str
    ok: bool
    detail: str

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


@dataclass
class WorkItem:
    id: str
    category: str  # e.g. "P0-bug", "P1-feature", "P2-doc", "R&D"
    title: str
    description: str
    acceptance: List[str]

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


@dataclass
class SaaSReadiness:
    telemetry_ok: bool
    harness_ok: bool
    ci_scientific_gate_ok: bool
    monetization_loop_ok: bool
    webhook_and_jobs_ok: bool
    agent_core_ok: bool

    def overall_ok(self) -> bool:
        return all([
            self.telemetry_ok,
            self.harness_ok,
            self.ci_scientific_gate_ok,
            self.monetization_loop_ok,
            self.webhook_and_jobs_ok,
            self.agent_core_ok,
        ])


# ---------------------------------------------------------------------------
# SECTION 2 — LIGHTWEIGHT REPO CHECKS
# ---------------------------------------------------------------------------


def check_file(path: str, desc: str) -> CheckResult:
    p = REPO_ROOT / path
    if p.exists():
        return CheckResult(desc, True, f"FOUND {rel(p)}")
    return CheckResult(desc, False, f"MISSING {path}")


def run_pytest(pattern: str) -> CheckResult:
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
        detail = f"cmd={' '.join(cmd)} rc={proc.returncode}"
        if not ok:
            detail += f"\nstdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
        return CheckResult(name=f"pytest {pattern}", ok=ok, detail=detail)
    except Exception as exc:  # pragma: no cover
        return CheckResult(name=f"pytest {pattern}", ok=False, detail=f"EXC: {exc!r}")


def run_harness() -> CheckResult:
    script = REPO_ROOT / "scripts" / "mergeproof_test_harness.py"
    if not script.exists():
        return CheckResult("mergeproof harness", False, "scripts/mergeproof_test_harness.py missing")
    cmd = [sys.executable, str(script)]
    proc = subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    ok = proc.returncode == 0
    detail = f"cmd={' '.join(cmd)} rc={proc.returncode}\nstdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
    return CheckResult("mergeproof harness", ok, detail)


def compute_readiness() -> Tuple[SaaSReadiness, List[CheckResult]]:
    checks: List[CheckResult] = []

    # Telemetry / bus protocol presence
    checks.append(check_file("bus/PROTOCOL_AGENT_BUS_v1.md", "bus protocol doc"))
    telemetry_ok = all(c.ok for c in checks if "bus" in c.detail)

    # Harness health
    harness_res = run_harness()
    checks.append(harness_res)
    harness_ok = harness_res.ok

    # Scientific gate wiring
    sci_gate = check_file(".github/workflows/aican-scientific-gate.yml", "scientific gate workflow")
    pruner = check_file("scripts/scientific_pruner.py", "scientific_pruner script")
    monet_check = check_file("scripts/monetization_experiment_check.py", "monetization_experiment_check script")
    checks.extend([sci_gate, pruner, monet_check])
    ci_scientific_gate_ok = sci_gate.ok and pruner.ok and monet_check.ok

    # Monetization loop
    monet_mod = check_file("aican/monetization/monetization_events.py", "monetization events module")
    leads_api = check_file("scripts/api/leads_mergeproof.py", "leads ingestion API")
    tests_lead = check_file("tests/mergeproof/test_lead_bus_event.py", "lead bus tests")
    checks.extend([monet_mod, leads_api, tests_lead])
    monetization_loop_ok = monet_mod.ok and leads_api.ok and tests_lead.ok

    # Webhooks & jobs
    tests_webhooks = check_file("tests/mergeproof/test_webhook_handlers.py", "webhook tests")
    tests_jobs = check_file("tests/mergeproof/test_background_jobs.py", "background job tests")
    checks.extend([tests_webhooks, tests_jobs])
    # Optionally run them
    if tests_webhooks.ok:
        checks.append(run_pytest("tests/mergeproof/test_webhook_handlers.py"))
    if tests_jobs.ok:
        checks.append(run_pytest("tests/mergeproof/test_background_jobs.py"))
    webhook_and_jobs_ok = all(
        c.ok for c in checks if "webhook" in c.name or "background job" in c.name or "pytest tests/mergeproof" in c.name
    )

    # Agent core / ultrathink status (we know from CC2: currently broken)
    # Here we verify by running a small subset and expecting failures.
    agent_tests_path = REPO_ROOT / "tests" / "test_core_agent_orchestrator.py"
    if agent_tests_path.exists():
        agent_test_res = run_pytest("tests/test_core_agent_orchestrator.py")
        checks.append(agent_test_res)
        agent_core_ok = agent_test_res.ok
    else:
        checks.append(CheckResult("core agent orchestrator tests", False, "tests/test_core_agent_orchestrator.py missing"))
        agent_core_ok = False

    readiness = SaaSReadiness(
        telemetry_ok=telemetry_ok,
        harness_ok=harness_ok,
        ci_scientific_gate_ok=ci_scientific_gate_ok,
        monetization_loop_ok=monetization_loop_ok,
        webhook_and_jobs_ok=webhook_and_jobs_ok,
        agent_core_ok=agent_core_ok,
    )
    return readiness, checks


# ---------------------------------------------------------------------------
# SECTION 3 — WORK ITEMS: KEEP / INTEGRATE / OMIT
# ---------------------------------------------------------------------------


def build_work_items(readiness: SaaSReadiness, checks: List[CheckResult]) -> List[WorkItem]:
    items: List[WorkItem] = []

    # P0: Fix core agent / ultrathink test failures
    if not readiness.agent_core_ok:
        items.append(
            WorkItem(
                id="P0-AGENT-CORE-001",
                category="P0-bug",
                title="Unbreak core agent orchestrator + cost tracker + db bootstrap",
                description=(
                    "Fix the 5 critical blockers identified by ultrathink/CC2: "
                    "functional marker missing, normalize_state import error, core orchestrator SyntaxError, "
                    "missing cost_tracker module, missing cloud_init module. Tests must pass and discovery must be unblocked."
                ),
                acceptance=[
                    "pytest tests/test_core_agent_orchestrator.py passes",
                    "pytest tests/test_cost_tracker.py passes (or is updated to target existing module)",
                    "pytest tests/test_database_bootstrap.py passes",
                    "pytest -q discovers full suite without import-time errors",
                ],
            )
        )

    # P0: Stabilize MergeProof harness (guardrail for market claims)
    if not readiness.harness_ok:
        items.append(
            WorkItem(
                id="P0-HARNESS-001",
                category="P0-bug",
                title="Get mergeproof_test_harness.py to green on main",
                description=(
                    "scripts/mergeproof_test_harness.py must exit 0 on main, produce stable JSON artifacts, "
                    "and fail-fast on missing dependencies. This is the safety net for all MergeProof claims."
                ),
                acceptance=[
                    "python scripts/mergeproof_test_harness.py exits with code 0",
                    "Harness outputs machine-readable summary (JSON or structured log)",
                    "Harness is invoked at least in one CI workflow on PRs touching MergeProof code",
                ],
            )
        )

    # P1: Minimal hosted envelope / pilot productization
    items.append(
        WorkItem(
            id="P1-SaaS-ENVELOPE-001",
            category="P1-feature",
            title="Define minimal MergeProof 'pilot SaaS' envelope",
            description=(
                "Design and implement a single-tenant or low-volume MergeProof instance that can: "
                "(1) receive a trigger (manual or webhook), (2) run the harness for a given repo, and "
                "(3) surface results to a human (e.g., GitHub check, comment, or dashboard)."
            ),
            acceptance=[
                "A single CLI or script (e.g., scripts/mergeproof_run_for_repo.py) exists and is documented",
                "At least one CI workflow or GitHub Action uses this entrypoint for a real repo",
                "Logs for each run are captured, with clear success/failure status",
            ],
        )
    )

    # P1: Commercial clarity / packaging
    items.append(
        WorkItem(
            id="P1-GTM-001",
            category="P1-feature",
            title="Create GTM definition for MergeProof pilot offering",
            description=(
                "Produce a concise GTM doc that defines: target customer, pricing axes, pilot constraints, "
                "and claims we are allowed to make. Must be aligned with engineering realities revealed by checks."
            ),
            acceptance=[
                "Written doc exists (Markdown/Notion) with sections: Target, Problem, Solution, Scope, Limits, Pricing",
                "Engineering lead signs off that claims are technically accurate",
                "At least one experiment manifest is drafted for the first 1–2 design partners",
            ],
        )
    )

    # P2: R&D streams (can be parallelized to idle agents)
    items.append(
        WorkItem(
            id="P2-RND-CRM-001",
            category="R&D",
            title="Competitive scan of merge-gate / code-quality SaaS offerings",
            description=(
                "Research GitHub Marketplace, Salesforce, Jira, and similar ecosystems to map pricing, positioning, "
                "and feature sets for code-quality and CI gate products. Output a short comparative matrix and 3 positioning hypotheses."
            ),
            acceptance=[
                "Matrix of at least 10 products with pricing + positioning",
                "3–5 hypotheses on how MergeProof should position and price itself",
            ],
        )
    )

    items.append(
        WorkItem(
            id="P2-RND-AI-BOUNDARY-001",
            category="R&D",
            title="Define AI vs deterministic boundary inside MergeProof",
            description=(
                "Design an explicit boundary for how MergeProof may eventually use AI (LLMs) for suggestions "
                "without owning final gate decisions. Document which decisions must remain deterministic."
            ),
            acceptance=[
                "Written 'AI Boundary Charter' exists",
                "Charter lists decisions reserved for deterministic logic vs advisory AI",
            ],
        )
    )

    return items


# ---------------------------------------------------------------------------
# SECTION 4 — BUILD COMMANDS FOR CLAUDE / CODEX AGENTS
# ---------------------------------------------------------------------------

BUILD_COMMANDS: List[Tuple[str, str]] = [
    ("Sanity: show repo root & git status", "pwd && git status --short || true"),
    ("Run MergeProof harness", f"{sys.executable} scripts/mergeproof_test_harness.py"),
    ("Run MergeProof-specific tests", f"{sys.executable} -m pytest tests/mergeproof -q"),
    ("Probe core agent orchestrator tests", f"{sys.executable} -m pytest tests/test_core_agent_orchestrator.py -q"),
    ("Full test sweep (optional / slower)", f"{sys.executable} -m pytest -q"),
]


# ---------------------------------------------------------------------------
# SECTION 5 — MAIN
# ---------------------------------------------------------------------------


def main() -> int:
    print(f"Repo root detected: {REPO_ROOT}")
    readiness, checks = compute_readiness()

    print("\n=== READINESS CHECKS ===")
    for c in checks:
        print(f"- [{'OK' if c.ok else 'FAIL'}] {c.name}: {c.detail}")

    print("\n=== SAAS READINESS SUMMARY ===")
    print(f"telemetry_ok          = {readiness.telemetry_ok}")
    print(f"harness_ok            = {readiness.harness_ok}")
    print(f"ci_scientific_gate_ok = {readiness.ci_scientific_gate_ok}")
    print(f"monetization_loop_ok  = {readiness.monetization_loop_ok}")
    print(f"webhook_and_jobs_ok   = {readiness.webhook_and_jobs_ok}")
    print(f"agent_core_ok         = {readiness.agent_core_ok}")
    print(f"OVERALL_OK            = {readiness.overall_ok()}")

    work_items = build_work_items(readiness, checks)

    # Dump work backlog so Claude / Codex agents can pick them up.
    backlog_path = REPO_ROOT / "mergeproof_market_backlog.json"
    backlog_data = {
        "readiness": {
            "telemetry_ok": readiness.telemetry_ok,
            "harness_ok": readiness.harness_ok,
            "ci_scientific_gate_ok": readiness.ci_scientific_gate_ok,
            "monetization_loop_ok": readiness.monetization_loop_ok,
            "webhook_and_jobs_ok": readiness.webhook_and_jobs_ok,
            "agent_core_ok": readiness.agent_core_ok,
            "overall_ok": readiness.overall_ok(),
        },
        "checks": [c.to_dict() for c in checks],
        "work_items": [w.to_dict() for w in work_items],
        "build_commands": [
            {"description": desc, "cmd": cmd} for (desc, cmd) in BUILD_COMMANDS
        ],
    }
    backlog_path.write_text(json.dumps(backlog_data, indent=2), encoding="utf-8")
    print(f"\nBacklog written to {rel(backlog_path)}")

    print("\n=== BUILD COMMANDS (run these in order) ===")
    for i, (desc, cmd) in enumerate(BUILD_COMMANDS, start=1):
        print(f"{i}. {desc}\n   {cmd}")

    if not readiness.overall_ok():
        print("\nNOTE: OVERALL_OK is False. MergeProof is NOT SaaS-ready yet.")
        print("Focus on P0 and P1 work_items in mergeproof_market_backlog.json before any 'SaaS' claims.")
        return 1

    print("\nMergeProof passes core readiness checks. You may proceed to offer a constrained pilot to design partners.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
