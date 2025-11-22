#!/usr/bin/env python
"""
mergeproof_market_cu.py

Role:
    CG — Research & Monetization Lead; Execute Coordination

Mode:
    Adversarial, devil's advocate, scientific, senior programmer / DevOps.

Purpose:
    This CU is a coordination + assessment unit for developing MergeProof into a
    *viable market product* under strict claims hygiene and scientific-method
    monetization.

    It does NOT ship MergeProof itself. Instead, it:

      1. Audits the current repo for MergeProof-related infra:
           - Service definition
           - Claims spec + verifier
           - MergeProof code + tests (if any)

      2. Computes readiness metrics:
           - infra_nnp: how much infra exists (0–1)
           - market_nnp: how close we are to honest pilot-market readiness (0–1)

      3. Outputs:
           - A detailed KEEP / INTEGRATE / OMIT plan
           - Concrete agent tasks for:
               - Production path (money)
               - R&D path (future SaaS)
           - A JSON summary for other tools/agents.

Design constraints:
    - No network calls.
    - No non-stdlib imports.
    - No assumptions about GitHub Actions being enabled.
    - No hand-wavy claims — everything is derived from files actually present.
"""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Repo detection
# ---------------------------------------------------------------------------

REPO_ROOT_MARKERS = [
    ".git",
    "pyproject.toml",
    "setup.cfg",
    "README.md",
]


def detect_repo_root(start: Optional[Path] = None) -> Path:
    here = start or Path.cwd()
    for _ in range(12):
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
# Data models
# ---------------------------------------------------------------------------

@dataclass
class CheckResult:
    name: str
    ok: bool
    detail: str

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


@dataclass
class MergeProofInfraStatus:
    """
    Infra-level readiness for MergeProof as an internal framework.

    This ONLY reflects:
      - Files on disk
      - Local tests
    """
    has_service_definition: bool
    has_claims_spec: bool
    has_claims_verifier: bool
    has_any_mergeproof_code: bool
    has_mergeproof_tests: bool
    mergeproof_tests_pass: bool

    def infra_nnp(self) -> float:
        """
        Compute a 0–1 "NNP-style" score for infra completeness.

        We treat each boolean as a partial contribution.
        """
        weights = {
            "has_service_definition": 0.15,
            "has_claims_spec": 0.15,
            "has_claims_verifier": 0.15,
            "has_any_mergeproof_code": 0.25,
            "has_mergeproof_tests": 0.15,
            "mergeproof_tests_pass": 0.15,
        }
        score = 0.0
        for field, w in weights.items():
            if getattr(self, field):
                score += w
        return max(0.0, min(1.0, score))


@dataclass
class MergeProofMarketReadiness:
    """
    Market-facing readiness.

    This is intentionally conservative and adversarial: we only grant
    "pilot-safe" status if infra_nnp is sufficiently high AND tests pass.
    """
    infra: MergeProofInfraStatus
    has_any_eval_artifact: bool  # DevAge/mergeproof_evals/*
    has_any_outbound_templates: bool  # DevAge/monetization/mergeproof_*.md etc.

    def market_nnp(self) -> float:
        """
        Rough heuristic:

            base = infra_nnp
            + 0.2 if eval artifacts exist
            + 0.2 if outbound templates exist

        Capped at 1.0.
        """
        base = self.infra.infra_nnp()
        extra = 0.0
        if self.has_any_eval_artifact:
            extra += 0.2
        if self.has_any_outbound_templates:
            extra += 0.2
        return max(0.0, min(1.0, base + extra))

    def pilot_safe(self) -> bool:
        """
        We only consider MergeProof "pilot-safe" for warm leads if:
            - infra_nnp >= 0.6
            - mergeproof_tests_pass == True
        """
        return bool(
            self.infra.infra_nnp() >= 0.6
            and self.infra.mergeproof_tests_pass
        )

    def product_ready(self) -> bool:
        """
        Hard adversarial: "product-ready" (SaaS) requires:
            - infra_nnp >= 0.9
            - market_nnp >= 0.9
            - has_any_eval_artifact == True
            - has_any_outbound_templates == True

        Realistically this will be False for a long time, and that's correct.
        """
        return bool(
            self.infra.infra_nnp() >= 0.9
            and self.market_nnp() >= 0.9
            and self.has_any_eval_artifact
            and self.has_any_outbound_templates
        )


@dataclass
class AgentTask:
    id: str
    category: str  # "PRODUCTION" or "RND"
    priority: str  # "P0" | "P1" | "P2"
    title: str
    description: str

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def run_pytest_subset(pattern: str) -> CheckResult:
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
        detail = (
            f"cmd={' '.join(cmd)} rc={proc.returncode}\n"
            f"stdout:\n{proc.stdout}\n"
            f"stderr:\n{proc.stderr}"
        )
        return CheckResult(name=f"pytest {pattern}", ok=ok, detail=detail)
    except Exception as exc:  # pragma: no cover (environmental)
        return CheckResult(
            name=f"pytest {pattern}",
            ok=False,
            detail=f"EXCEPTION: {exc!r}",
        )


def path_exists(relative: str) -> bool:
    return (REPO_ROOT / relative).exists()


def any_glob_exists(patterns: List[str]) -> bool:
    for pat in patterns:
        for p in REPO_ROOT.glob(pat):
            if p.is_file():
                return True
    return False


# ---------------------------------------------------------------------------
# Infra assessment
# ---------------------------------------------------------------------------

def assess_mergeproof_infra() -> Tuple[MergeProofInfraStatus, List[CheckResult]]:
    checks: List[CheckResult] = []

    # 1. Service definition
    service_candidates = [
        "DevAge/monetization/MERGEPROOF_SERVICE_DEFINITION_V1.md",
        "DevAge/monetization/MERGEPROOF_SERVICE_DEFINITION.md",
        "DevAge/serverless/MERGEPROOF_SERVICE_DEFINITION.md",
    ]
    has_service_def = any(path_exists(p) for p in service_candidates)
    checks.append(
        CheckResult(
            name="service_definition",
            ok=has_service_def,
            detail=("found" if has_service_def else "missing")
            + " (candidates: "
            + ", ".join(service_candidates)
            + ")",
        )
    )

    # 2. Claims spec
    claims_spec_candidates = [
        "DevAge/coordination/MERGEPROOF_CLAIMS_SPEC.md",
    ]
    has_claims_spec = any(path_exists(p) for p in claims_spec_candidates)
    checks.append(
        CheckResult(
            name="claims_spec",
            ok=has_claims_spec,
            detail=("found" if has_claims_spec else "missing")
            + " (candidates: "
            + ", ".join(claims_spec_candidates)
            + ")",
        )
    )

    # 3. Claims verifier
    claims_verifier_candidates = [
        "scripts/verify_mergeproof_claims.py",
        "scripts/_mergeproof_claims.py",
    ]
    has_claims_verifier = any(path_exists(p) for p in claims_verifier_candidates)
    checks.append(
        CheckResult(
            name="claims_verifier",
            ok=has_claims_verifier,
            detail=("found" if has_claims_verifier else "missing")
            + " (candidates: "
            + ", ".join(claims_verifier_candidates)
            + ")",
        )
    )

    # 4. Any MergeProof code
    has_any_code = any_glob_exists(
        [
            "aican/mergeproof/*.py",
            "DevAge/mergeproof*/*",
            "scripts/mergeproof_*.py",
        ]
    )
    checks.append(
        CheckResult(
            name="mergeproof_code_present",
            ok=has_any_code,
            detail="found some mergeproof-related code"
            if has_any_code
            else "no mergeproof code modules found",
        )
    )

    # 5. MergeProof tests
    tests_dir = REPO_ROOT / "tests" / "mergeproof"
    has_mergeproof_tests = tests_dir.exists() and tests_dir.is_dir()
    checks.append(
        CheckResult(
            name="mergeproof_tests_dir",
            ok=has_mergeproof_tests,
            detail="found tests/mergeproof"
            if has_mergeproof_tests
            else "tests/mergeproof not found",
        )
    )

    # 6. MergeProof tests pass (if they exist)
    if has_mergeproof_tests:
        pytest_res = run_pytest_subset("tests/mergeproof")
        checks.append(pytest_res)
        mergeproof_tests_pass = pytest_res.ok
    else:
        mergeproof_tests_pass = False

    status = MergeProofInfraStatus(
        has_service_definition=has_service_def,
        has_claims_spec=has_claims_spec,
        has_claims_verifier=has_claims_verifier,
        has_any_mergeproof_code=has_any_code,
        has_mergeproof_tests=has_mergeproof_tests,
        mergeproof_tests_pass=mergeproof_tests_pass,
    )

    return status, checks


def assess_market_readiness(infra: MergeProofInfraStatus) -> Tuple[MergeProofMarketReadiness, List[CheckResult]]:
    checks: List[CheckResult] = []

    # Evals
    has_eval_artifact = any_glob_exists(
        [
            "DevAge/mergeproof_evals/*.json",
            "DevAge/mergeproof_evals/*.md",
            "DevAge/monetization/mergeproof_pilot_results.json",
        ]
    )
    checks.append(
        CheckResult(
            name="eval_artifacts",
            ok=has_eval_artifact,
            detail="found mergeproof eval artifact(s)"
            if has_eval_artifact
            else "no mergeproof eval artifacts found",
        )
    )

    # Outbound templates (for GTM)
    has_outbound_templates = any_glob_exists(
        [
            "DevAge/monetization/mergeproof_*.*",
            "DevAge/monetization/MERGEPROOF_OUTBOUND_*.*",
            "docs/MERGEPROOF_WEBSITE_COPY.md",
        ]
    )
    checks.append(
        CheckResult(
            name="outbound_templates",
            ok=has_outbound_templates,
            detail="found mergeproof outbound template(s)"
            if has_outbound_templates
            else "no mergeproof outbound templates found",
        )
    )

    mr = MergeProofMarketReadiness(
        infra=infra,
        has_any_eval_artifact=has_eval_artifact,
        has_any_outbound_templates=has_outbound_templates,
    )
    return mr, checks


# ---------------------------------------------------------------------------
# Agent task planner
# ---------------------------------------------------------------------------

def build_agent_tasks(mr: MergeProofMarketReadiness) -> List[AgentTask]:
    tasks: List[AgentTask] = []

    infra = mr.infra
    infra_score = infra.infra_nnp()
    market_score = mr.market_nnp()

    # --- PRODUCTION PATH (money now, within guardrails) ---

    # P0: Establish minimal MergeProof kernel (if missing).
    if not infra.has_any_mergeproof_code:
        tasks.append(
            AgentTask(
                id="MP-P0-KERNEL",
                category="PRODUCTION",
                priority="P0",
                title="Implement minimal MergeProof kernel (harness + module + tests)",
                description=(
                    "Create a self-contained MergeProof core:\n"
                    "- scripts/mergeproof_test_harness.py (calls existing test suite and emits JSON summary)\n"
                    "- aican/mergeproof/service.py (wrap harness run into a callable function)\n"
                    "- tests/mergeproof/test_harness_integration.py (ensures harness and service behave deterministically)\n"
                    "Goal: Get infra_nnp >= 0.5 with passing tests."
                ),
            )
        )

    # P0: Claims spec + verifier
    if not infra.has_claims_spec or not infra.has_claims_verifier:
        tasks.append(
            AgentTask(
                id="MP-P0-CLAIMS",
                category="PRODUCTION",
                priority="P0",
                title="Lock in MergeProof claims spec + verifier",
                description=(
                    "Add MERGEPROOF_CLAIMS_SPEC.md and verify_mergeproof_claims.py "
                    "so that any marketing/outbound text mentioning MergeProof is filtered for over-claiming.\n"
                    "Wire this into the local 'Scientific Method' loop by running it against website/docs/outbound templates."
                ),
            )
        )

    # P1: First pilot eval artifact
    if not mr.has_any_eval_artifact and infra.mergeproof_tests_pass:
        tasks.append(
            AgentTask(
                id="MP-P1-FIRST-EVAL",
                category="PRODUCTION",
                priority="P1",
                title="Create first MergeProof pilot evaluation artifact",
                description=(
                    "Once a real pilot or internal dogfood run is complete, "
                    "create DevAge/mergeproof_evals/pilot_001_summary.json containing:\n"
                    "- baseline vs treatment CI pass rate\n"
                    "- baseline vs treatment time-to-green\n"
                    "- flake/retry rates\n"
                    "- PR counts\n"
                    "This unlocks specific, evidence-backed language like "
                    "'In one pilot, we observed ...'."
                ),
            )
        )

    # P1: Outbound templates (carefully constrained)
    if not mr.has_any_outbound_templates and infra.infra_nnp() >= 0.4:
        tasks.append(
            AgentTask(
                id="MP-P1-OUTBOUND",
                category="PRODUCTION",
                priority="P1",
                title="Draft MergeProof pilot outbound templates (claims-safe)",
                description=(
                    "Draft MergeProof outbound templates under DevAge/monetization/:\n"
                    "- mergeproof_pilot_outreach_email.md\n"
                    "- mergeproof_pilot_linkedin_dm.md\n"
                    "Templates MUST pass verify_mergeproof_claims.py and only use language allowed by the spec."
                ),
            )
        )

    # P2: Market-facing abstract + webpage section
    if mr.has_any_eval_artifact and market_score >= 0.5:
        tasks.append(
            AgentTask(
                id="MP-P2-WEB-ABSTRACT",
                category="PRODUCTION",
                priority="P2",
                title="Publish MergeProof pilot abstract + webpage section",
                description=(
                    "Using real eval artifacts, create a MergeProof pilot abstract (DevAge/monetization/MERGEPROOF_PILOT_ABSTRACT_*.md) "
                    "and a website section that summarizes the pilot results with appropriate caveats "
                    "(single pilot, limited sample, no guarantees)."
                ),
            )
        )

    # --- R&D PATH (future SaaS, not blocking revenue) ---

    # RND: Full SaaS architecture (only once infra_nnp >= 0.5)
    if infra_score >= 0.5:
        tasks.append(
            AgentTask(
                id="MP-RND-SAAS-ARCH",
                category="RND",
                priority="P1",
                title="Design MergeProof V1 SaaS architecture",
                description=(
                    "Draft an architecture doc for MergeProof SaaS V1 covering:\n"
                    "- Single-tenant vs multi-tenant decisions\n"
                    "- API surface (register repo, trigger analysis, fetch results)\n"
                    "- Background worker model\n"
                    "- Persistence and multi-tenant isolation\n"
                    "- Minimal auth (GitHub App / API keys)\n"
                    "This must be explicitly marked as 'R&D; not yet productized'."
                ),
            )
        )

    # RND: Experiment design for pricing
    tasks.append(
        AgentTask(
            id="MP-RND-PRICING-EXP",
            category="RND",
            priority="P1",
            title="Design monetization experiments for MergeProof pilots",
            description=(
                "Using the Scientific Method loop, design 2–3 pricing experiments for MergeProof pilots:\n"
                "- Different fixed-fee levels\n"
                "- Inclusion/exclusion of follow-on maintenance\n"
                "- Different ICP segments (e.g., early-stage startups vs established teams)\n"
                "Express each experiment in a machine-readable manifest so it can be evaluated over time."
            ),
        )
    )

    return tasks


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    infra_status, infra_checks = assess_mergeproof_infra()
    market_status, market_checks = assess_market_readiness(infra_status)
    tasks = build_agent_tasks(market_status)

    print("=== MergeProof to Market — Adversarial Readiness Snapshot ===")
    print(f"Repo root: {REPO_ROOT}")
    print()

    print("Infra checks:")
    for c in infra_checks:
        status = "OK" if c.ok else "FAIL"
        print(f"- [{status}] {c.name}: {c.detail}")
    print()

    print("Market checks:")
    for c in market_checks:
        status = "OK" if c.ok else "FAIL"
        print(f"- [{status}] {c.name}: {c.detail}")
    print()

    infra_score = infra_status.infra_nnp()
    market_score = market_status.market_nnp()
    print(f"infra_nnp:  {infra_score:.2f}")
    print(f"market_nnp: {market_score:.2f}")
    print(f"pilot_safe: {market_status.pilot_safe()}")
    print(f"product_ready (SaaS): {market_status.product_ready()}")
    print()

    # KEEP / INTEGRATE / OMIT guidance
    print("KEEP (do NOT re-invent, build on these once they exist):")
    print("- MergeProof service definition as the canonical description of what is promised in pilots.")
    print("- MERGEPROOF_CLAIMS_SPEC + verify_mergeproof_claims as the outer guardrail for all messaging.")
    print("- Any existing MergeProof harness + tests that already pass.")
    print()

    print("INTEGRATE (short-term priorities to unlock honest pilot revenue):")
    if infra_score < 0.5:
        print("- Implement a minimal MergeProof kernel (harness + service module + tests).")
    if not infra_status.has_claims_spec or not infra_status.has_claims_verifier:
        print("- Add and enforce claims spec + verifier before publishing any MergeProof marketing.")
    if infra_status.mergeproof_tests_pass and not market_status.has_any_eval_artifact:
        print("- Run at least one internal/partner pilot and commit an evaluation artifact.")
    if infra_score >= 0.4 and not market_status.has_any_outbound_templates:
        print("- Draft outbound templates that strictly comply with the claims spec.")
    print()

    print("OMIT (for now, until metrics + infra justify it):")
    print("- Any language implying MergeProof is a fully GA, self-serve SaaS product.")
    print("- Guarantees of 'no regressions', '100% reliability', or similar absolutes.")
    print("- Claims of broad adoption or consistent uplift without committed evaluation artifacts.")
    print()

    print("Agent task backlog (for Claude Code / Codex agents):")
    for t in tasks:
        print(f"- [{t.category}/{t.priority}] {t.id}: {t.title}")
    print()

    # JSON artifact for other tools / agents
    summary = {
        "repo_root": str(REPO_ROOT),
        "infra": {
            "has_service_definition": infra_status.has_service_definition,
            "has_claims_spec": infra_status.has_claims_spec,
            "has_claims_verifier": infra_status.has_claims_verifier,
            "has_any_mergeproof_code": infra_status.has_any_mergeproof_code,
            "has_mergeproof_tests": infra_status.has_mergeproof_tests,
            "mergeproof_tests_pass": infra_status.mergeproof_tests_pass,
            "infra_nnp": infra_score,
        },
        "market": {
            "has_any_eval_artifact": market_status.has_any_eval_artifact,
            "has_any_outbound_templates": market_status.has_any_outbound_templates,
            "market_nnp": market_score,
            "pilot_safe": market_status.pilot_safe(),
            "product_ready": market_status.product_ready(),
        },
        "tasks": [t.to_dict() for t in tasks],
    }

    out_path = REPO_ROOT / "mergeproof_market_summary.json"
    try:
        out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(f"JSON summary written to {rel(out_path)}")
    except Exception as exc:  # pragma: no cover
        print(f"WARNING: failed to write JSON summary: {exc!r}")

    # Exit code policy (adversarial):
    #   - 0 if at least pilot_safe (OK to start monetization experiments with warm leads)
    #   - 1 otherwise (do NOT sell MergeProof yet)
    return 0 if market_status.pilot_safe() else 1


if __name__ == "__main__":
    raise SystemExit(main())

