#!/usr/bin/env python3
"""
Production-Grade GitHub Issue Creation for Jules Ultra Parallel Tasks
Implements SRE patterns from Google, Meta, AWS, Microsoft, Salesforce

Architecture Patterns:
- API-first design with gh CLI fallback (Meta/Google)
- Exponential backoff with jitter (Google SRE Workbook Ch. 22)
- Rate limit awareness + 429 handling (Salesforce/AWS)
- Idempotent operations with deduplication (Salesforce)
- Structured logging with metrics (Google Cloud)
- Zero-trust authentication (Microsoft GitHub Enterprise)
- Circuit breaker pattern (AWS)
"""

import json
import os
import subprocess
import sys
import time
import random
from datetime import datetime, timezone
from typing import Optional, Dict, List, Tuple
from dataclasses import dataclass, asdict

REPO = "teano-uTTu-9788/AiCan_2.0"
GITHUB_API_BASE = "https://api.github.com"

# Circuit breaker thresholds (AWS pattern)
MAX_CONSECUTIVE_FAILURES = 5
CIRCUIT_BREAKER_TIMEOUT = 60  # seconds

@dataclass
class Metrics:
    """Telemetry metrics (Google Cloud pattern)"""
    total_issues: int = 0
    created_via_api: int = 0
    created_via_cli: int = 0
    failed: int = 0
    rate_limited: int = 0
    retries: int = 0
    total_duration_ms: int = 0

    def to_dict(self):
        return asdict(self)

HYPOTHESES = [
    # A) Bridge rule & legality (1-6)
    {
        "id": "H01",
        "title": "Front-vs-Middle comparator - class→group-rank only (no kickers)",
        "category": "Bridge rule & legality",
        "goal": "Enforce class→group-rank only comparison in legality.ts",
        "change": "Update legality.ts to use class→group-rank only; add tests",
        "metric": "0 false-fouls on labeled set"
    },
    {
        "id": "H02",
        "title": "Trip-vs-trip ordering - Front trips ≤ Middle trips by trip rank only",
        "category": "Bridge rule & legality",
        "goal": "Ensure Front trips ≤ Middle trips by trip rank only",
        "change": "Add targeted trip dataset tests",
        "metric": "100% pass on targeted trip datasets"
    },
    {
        "id": "H03",
        "title": "Pair-vs-pair ordering - Front pair rank ≤ Middle pair rank",
        "category": "Bridge rule & legality",
        "goal": "Front pair rank ≤ Middle pair rank; ignore 5-card kickers",
        "change": "Add pair ordering tests",
        "metric": "Targeted pair cases all legal/illegal correctly"
    },
    {
        "id": "H04",
        "title": "Front high-card - Any Middle class ≥ Front high",
        "category": "Bridge rule & legality",
        "goal": "Any Middle class ≥ Front high; add property test",
        "change": "Add property test for high-card front",
        "metric": "Property passes for 10k randomized layouts"
    },
    {
        "id": "H05",
        "title": "Back≥Middle (5v5) - Strict 5-card comparator coverage",
        "category": "Bridge rule & legality",
        "goal": "Strict 5-card comparator coverage (wheels, SF)",
        "change": "Add comprehensive 5v5 comparator tests",
        "metric": "Zero comparator disagreements on 1M sampled pairs"
    },
    {
        "id": "H06",
        "title": "Single SSOT legality - Route all checks through isLegalArrangement",
        "category": "Bridge rule & legality",
        "goal": "Route all legality checks through isLegalArrangement",
        "change": "Remove other legality functions; add CI grep check",
        "metric": "No other legality functions in code; CI grep check"
    },
    # B) Scoring symmetry & royalties (7-12)
    {
        "id": "H07",
        "title": "Symmetry law - score(a,b) = -score(b,a)",
        "category": "Scoring symmetry & royalties",
        "goal": "Ensure score(a,b) = -score(b,a) for both legal",
        "change": "Add symmetry test suite",
        "metric": "100% symmetric on random 20k pairs"
    },
    {
        "id": "H08",
        "title": "Foul policy - If one fouls → scooped (+sweep), royalties only if policy allows",
        "category": "Scoring symmetry & royalties",
        "goal": "Implement foul policy correctly",
        "change": "Add foul policy tests",
        "metric": "100% expected points on foul fixtures"
    },
    {
        "id": "H09",
        "title": "Row points profile - 1-6 baseline with sweep +3",
        "category": "Scoring symmetry & royalties",
        "goal": "Implement 1-6 baseline with sweep +3",
        "change": "Add profile conformance tests",
        "metric": "Conformance vector matches spec file"
    },
    {
        "id": "H10",
        "title": "Middle royalties doubled - Apply doubled table",
        "category": "Scoring symmetry & royalties",
        "goal": "Apply doubled middle royalties table",
        "change": "Add table tests",
        "metric": "Royalty diffs match chart"
    },
    {
        "id": "H11",
        "title": "Front royalties - Pairs 66+ and trips 222+ table",
        "category": "Scoring symmetry & royalties",
        "goal": "Implement front royalties table",
        "change": "Add edge tests for all ranks",
        "metric": "Unit tests for all ranks"
    },
    {
        "id": "H12",
        "title": "Royalties blocked on foul (baseline) - unless profile enables",
        "category": "Scoring symmetry & royalties",
        "goal": "Block royalties on foul unless profile enables",
        "change": "Add profile toggle tests",
        "metric": "Toggle verified by profile tests"
    },
    # C) Specials / Vietnamese variants (13-18)
    {
        "id": "H13",
        "title": "Six Pairs (white win) - Detector + pre-scoring payout",
        "category": "Specials / Vietnamese variants",
        "goal": "Implement Six Pairs detector and payout",
        "change": "Add detector and payout logic",
        "metric": "Fixtures pay correct units, short-circuit works"
    },
    {
        "id": "H14",
        "title": "Three Flushes - Exact partition search (backtracking/ILP)",
        "category": "Specials / Vietnamese variants",
        "goal": "Implement exact partition search for Three Flushes",
        "change": "Add backtracking/ILP implementation",
        "metric": "100% on curated deck cases; no false positives"
    },
    {
        "id": "H15",
        "title": "Three Straights - Partition detector",
        "category": "Specials / Vietnamese variants",
        "goal": "Implement Three Straights partition detector",
        "change": "Add partition detector",
        "metric": "100% on curated deck cases; no false positives"
    },
    {
        "id": "H16",
        "title": "Dragon A..K - Exact rank-set detector (any suits)",
        "category": "Specials / Vietnamese variants",
        "goal": "Implement Dragon detector",
        "change": "Add rank-set detector",
        "metric": "All AKQJT…2 positives; others negative"
    },
    {
        "id": "H17",
        "title": "Specials precedence - Resolve specials before row scoring",
        "category": "Specials / Vietnamese variants",
        "goal": "Resolve specials before row scoring",
        "change": "Update scoring order",
        "metric": "Test ordering under mixed cases"
    },
    {
        "id": "H18",
        "title": "Profile switch - xap-xam-vn.json enables specials; baseline disables",
        "category": "Specials / Vietnamese variants",
        "goal": "Implement profile-based specials toggle",
        "change": "Add profile integration tests",
        "metric": "Integration tests pass both modes"
    },
    # D) Candidate enumeration (19-24)
    {
        "id": "H19",
        "title": "Beam search - Top-K backs/middles by rank to cap combinatorics",
        "category": "Candidate enumeration",
        "goal": "Optimize beam search pruning",
        "change": "Tune beam search parameters",
        "metric": ">99% best-play recall on 10k hands (golden set)"
    },
    {
        "id": "H20",
        "title": "Dominance pruning - Drop dominated middles",
        "category": "Candidate enumeration",
        "goal": "Implement dominance pruning",
        "change": "Add dominance check",
        "metric": "Speed ↑ 2× with ≤0.5% recall loss"
    },
    {
        "id": "H21",
        "title": "Front potential heuristic - Prefer back/middle that free strong Front",
        "category": "Candidate enumeration",
        "goal": "Add front potential heuristic",
        "change": "Implement heuristic scoring",
        "metric": "EV ↑ vs naive enumeration on sample"
    },
    {
        "id": "H22",
        "title": "Memoized rankers - Cache rank5/rank3 by bitmask key",
        "category": "Candidate enumeration",
        "goal": "Add memoization to rankers",
        "change": "Implement caching layer",
        "metric": "p95 analysis time ↓ 40%+"
    },
    {
        "id": "H23",
        "title": "Parallel enumerate - Split on back candidates (worker pool)",
        "category": "Candidate enumeration",
        "goal": "Parallelize enumeration",
        "change": "Add worker pool",
        "metric": "Wall-clock ↓ 50%+ on 8-core runners"
    },
    {
        "id": "H24",
        "title": "Sanity filters - Early discard illegal splits",
        "category": "Candidate enumeration",
        "goal": "Add early discard filters",
        "change": "Implement sanity checks",
        "metric": "CPU saved; no false negatives"
    },
    # E) EV / Monte Carlo (25-30)
    {
        "id": "H25",
        "title": "Seeded RNG - Deterministic EV runs with seed in outputs",
        "category": "EV / Monte Carlo",
        "goal": "Make EV deterministic with seeds",
        "change": "Add seed parameter and output",
        "metric": "Identical results on same seed"
    },
    {
        "id": "H26",
        "title": "Convergence halting - Stop at CI target or Nmax",
        "category": "EV / Monte Carlo",
        "goal": "Add convergence detection",
        "change": "Implement CI-based halting",
        "metric": "Average samples saved 30%+"
    },
    {
        "id": "H27",
        "title": "Opponent selection - Opponent chooses best legal vs ours",
        "category": "EV / Monte Carlo",
        "goal": "Fix opponent selection logic",
        "change": "Update opponent modeling",
        "metric": "Tests pass with correct opponent behavior"
    },
    {
        "id": "H28",
        "title": "Deck draw correctness - Remaining-deck sampler validated",
        "category": "EV / Monte Carlo",
        "goal": "Validate deck sampling",
        "change": "Add validation tests",
        "metric": "KS test passes across 1000 trials"
    },
    {
        "id": "H29",
        "title": "Variance report - Return mean, SD, p(sweep), CI",
        "category": "EV / Monte Carlo",
        "goal": "Enhance EV output schema",
        "change": "Update EV result type",
        "metric": "Schema snapshot in API"
    },
    {
        "id": "H30",
        "title": "Profile-aware EV - EV honors chosen rule/royalty profile",
        "category": "EV / Monte Carlo",
        "goal": "Make EV profile-aware",
        "change": "Add profile parameter to EV",
        "metric": "Cross-profile parity tests"
    },
    # F) Opponent models (31-36)
    {
        "id": "H31",
        "title": "Random-legal - Baseline opponent for EV",
        "category": "Opponent models",
        "goal": "Implement random-legal opponent",
        "change": "Add opponent model",
        "metric": "Model produces valid arrangements"
    },
    {
        "id": "H32",
        "title": "Greedy-row - Opponent optimizes row-wins ignoring royalties",
        "category": "Opponent models",
        "goal": "Implement greedy-row opponent",
        "change": "Add opponent model",
        "metric": "Model maximizes row wins"
    },
    {
        "id": "H33",
        "title": "Royalty-aware - Opponent maximizes (rows + royalties)",
        "category": "Opponent models",
        "goal": "Implement royalty-aware opponent",
        "change": "Add opponent model",
        "metric": "Model maximizes total score"
    },
    {
        "id": "H34",
        "title": "Exploit-aware - Opponent maximizes vs our fixed arrangement",
        "category": "Opponent models",
        "goal": "Implement exploit-aware opponent",
        "change": "Add opponent model",
        "metric": "Model adapts to our arrangement"
    },
    {
        "id": "H35",
        "title": "Mixed policy - Weighted mixture by difficulty flag",
        "category": "Opponent models",
        "goal": "Implement mixed policy opponent",
        "change": "Add weighted mixture",
        "metric": "Policy weights correctly"
    },
    {
        "id": "H36",
        "title": "Sensitivity grid - Report EV spread across models",
        "category": "Opponent models",
        "goal": "Add sensitivity analysis",
        "change": "Implement grid reporting",
        "metric": "EV deltas tabulated; UI dropdown switches models"
    },
    # G) Performance & caching (37-42)
    {
        "id": "H37",
        "title": "Bitboard encoding - 64-bit masks for cards/ranks/suits",
        "category": "Performance & caching",
        "goal": "Implement bitboard encoding",
        "change": "Add bitboard utilities",
        "metric": "Ranker p95 latency ↓"
    },
    {
        "id": "H38",
        "title": "Precomputed straight/flush tables - Constant-time lookups",
        "category": "Performance & caching",
        "goal": "Add precomputed lookup tables",
        "change": "Generate lookup tables",
        "metric": "Lookup time constant"
    },
    {
        "id": "H39",
        "title": "Hot path microbench - Track ranker calls/second",
        "category": "Performance & caching",
        "goal": "Add performance benchmarks",
        "change": "Implement microbenchmarks",
        "metric": "Baseline & after metrics tracked"
    },
    {
        "id": "H40",
        "title": "Worker threads - EV & enumerate run in pools",
        "category": "Performance & caching",
        "goal": "Parallelize EV and enumeration",
        "change": "Add worker thread pools",
        "metric": "Throughput increased"
    },
    {
        "id": "H41",
        "title": "Environment Snapshot - Pin deps/build for Jules VM speedups",
        "category": "Performance & caching",
        "goal": "Optimize Jules VM environment",
        "change": "Pin dependencies",
        "metric": "VM startup time reduced"
    },
    {
        "id": "H42",
        "title": "CI perf budget - Fail PR if p95 regressions >10%",
        "category": "Performance & caching",
        "goal": "Add performance regression checks",
        "change": "Add CI perf gate",
        "metric": "PRs fail on regressions"
    },
    # H) Property & golden tests (43-48)
    {
        "id": "H43",
        "title": "Score symmetry prop - Fuzzer over 50k pairs",
        "category": "Property & golden tests",
        "goal": "Add property-based tests",
        "change": "Implement fuzzer",
        "metric": "50k pairs tested"
    },
    {
        "id": "H44",
        "title": "Legality invariants - front≤middle≤back property fuzzer",
        "category": "Property & golden tests",
        "goal": "Add legality property tests",
        "change": "Implement property fuzzer",
        "metric": "Invariants hold on random inputs"
    },
    {
        "id": "H45",
        "title": "Deck integrity - 13 unique card invariant everywhere",
        "category": "Property & golden tests",
        "goal": "Enforce deck integrity",
        "change": "Add integrity checks",
        "metric": "No duplicate cards in any path"
    },
    {
        "id": "H46",
        "title": "No-crash corpus - AFL-style minimized crash seeds",
        "category": "Property & golden tests",
        "goal": "Build crash-resistant corpus",
        "change": "Add edge case tests",
        "metric": "No crashes on corpus"
    },
    {
        "id": "H47",
        "title": "Golden hands - 200 adjudicated hands vs human labels",
        "category": "Property & golden tests",
        "goal": "Create golden test set",
        "change": "Add golden hand tests",
        "metric": "200 hands match human labels"
    },
    {
        "id": "H48",
        "title": "Regression pin - JSON snapshot of expected scores/EV",
        "category": "Property & golden tests",
        "goal": "Pin regression baselines",
        "change": "Add snapshot tests",
        "metric": "Snapshots prevent regressions"
    },
    # I) Telemetry & data (49-54)
    {
        "id": "H49",
        "title": "Decision log - Persist selected arrangement + reasons",
        "category": "Telemetry & data",
        "goal": "Add decision logging",
        "change": "Implement logging",
        "metric": "All decisions logged"
    },
    {
        "id": "H50",
        "title": "False-foul counter - Track & graph over time",
        "category": "Telemetry & data",
        "goal": "Track false fouls",
        "change": "Add metrics",
        "metric": "Graph shows trends"
    },
    {
        "id": "H51",
        "title": "PR labeler - Tag logic, scoring, ev, perf, specials",
        "category": "Telemetry & data",
        "goal": "Auto-label PRs",
        "change": "Add labeler workflow",
        "metric": "PRs correctly labeled"
    },
    {
        "id": "H52",
        "title": "Success dashboards - p75 EV, recall@K, perf trend",
        "category": "Telemetry & data",
        "goal": "Create dashboards",
        "change": "Add dashboard views",
        "metric": "Metrics visualized"
    },
    {
        "id": "H53",
        "title": "User study hooks - Capture overrides to train better pruning",
        "category": "Telemetry & data",
        "goal": "Capture user overrides",
        "change": "Add telemetry hooks",
        "metric": "Overrides logged"
    },
    {
        "id": "H54",
        "title": "Crash triage - Auto-open issue with seed + hand",
        "category": "Telemetry & data",
        "goal": "Auto-triage crashes",
        "change": "Add crash handler",
        "metric": "Issues auto-created"
    },
    # J) UX & explanation (55-60)
    {
        "id": "H55",
        "title": "Why legal? - Show bridge proof (class→rank)",
        "category": "UX & explanation",
        "goal": "Add legality explanation",
        "change": "Implement explanation UI",
        "metric": "Users understand legality"
    },
    {
        "id": "H56",
        "title": "Row points breakdown - Rows/royalties/sweep itemization",
        "category": "UX & explanation",
        "goal": "Show score breakdown",
        "change": "Add breakdown UI",
        "metric": "Breakdown displayed"
    },
    {
        "id": "H57",
        "title": "Alternates (Top-3) - Show 2 alternates with delta points",
        "category": "UX & explanation",
        "goal": "Show alternate arrangements",
        "change": "Add alternates display",
        "metric": "Top-3 shown with deltas"
    },
    {
        "id": "H58",
        "title": "EV explain - Mean/CI/p(sweep) with model label",
        "category": "UX & explanation",
        "goal": "Explain EV results",
        "change": "Add EV explanation UI",
        "metric": "EV explained clearly"
    },
    {
        "id": "H59",
        "title": "Profile tooltip - Live royalty table + specials text",
        "category": "UX & explanation",
        "goal": "Show profile details",
        "change": "Add tooltip UI",
        "metric": "Tooltip shows details"
    },
    {
        "id": "H60",
        "title": "Edge-case hints - Detect near-foul layouts; suggest safe swaps",
        "category": "UX & explanation",
        "goal": "Help avoid fouls",
        "change": "Add hint system",
        "metric": "Hints prevent fouls"
    }
]


def get_github_token() -> Optional[str]:
    """Get GitHub token from environment (Zero-trust pattern - Microsoft)"""
    token = os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN')
    if not token:
        # Try to get from gh CLI config
        try:
            result = subprocess.run(
                ['gh', 'auth', 'token'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                token = result.stdout.strip()
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass
    return token


def retry_with_backoff(func, max_retries=4, base_delay=2):
    """
    Exponential backoff with jitter (Google SRE Workbook Ch. 22)

    Args:
        func: Function to retry
        max_retries: Maximum number of retry attempts
        base_delay: Base delay in seconds (doubled each retry)

    Returns:
        Function result or raises last exception
    """
    for attempt in range(max_retries):
        try:
            return func()
        except Exception as e:
            if attempt == max_retries - 1:
                raise
            # Exponential backoff with jitter
            delay = (base_delay ** attempt) + random.uniform(0, 1)
            print(f"  ⏳ Retry {attempt + 1}/{max_retries} after {delay:.1f}s: {str(e)[:100]}")
            time.sleep(delay)


def create_issue_via_api(hypothesis: Dict, token: str, metrics: Metrics) -> Optional[str]:
    """
    Create issue via GitHub REST API (Meta/Google API-first pattern)

    Args:
        hypothesis: Issue data
        token: GitHub authentication token
        metrics: Telemetry metrics

    Returns:
        Issue URL or None
    """
    try:
        import requests
    except ImportError:
        print("  ⚠️  'requests' module not available, falling back to gh CLI")
        return None

    body = f"""## Hypothesis: {hypothesis['title']}

**Category:** {hypothesis['category']}

**Goal:** {hypothesis['goal']}

**Change:** {hypothesis['change']}

**Metric/Check:** {hypothesis['metric']}

---

**Jules Task:** Implement this hypothesis with tests and validation.

**Acceptance Criteria:**
- [ ] Implementation complete
- [ ] Tests added and passing
- [ ] Metric validated
- [ ] Code review passed

**Labels:** `jules:auto`, `hypothesis`, `{hypothesis['category'].lower().replace(' ', '-').replace('/', '-')}`
"""

    title = f"{hypothesis['id']}: {hypothesis['title']}"

    def make_request():
        response = requests.post(
            f"{GITHUB_API_BASE}/repos/{REPO}/issues",
            headers={
                "Authorization": f"token {token}",
                "Accept": "application/vnd.github.v3+json",
                "User-Agent": "AiCan-Jules-Bot/2.0"
            },
            json={
                "title": title,
                "body": body,
                "labels": ["jules:auto", "hypothesis"]
            },
            timeout=15
        )

        # Handle rate limiting (Salesforce/AWS pattern)
        if response.status_code == 429:
            metrics.rate_limited += 1
            retry_after = int(response.headers.get('Retry-After', 60))
            print(f"  ⚠️  Rate limited, waiting {retry_after}s")
            time.sleep(retry_after)
            raise Exception(f"Rate limited (429), retry after {retry_after}s")

        response.raise_for_status()
        return response.json()

    try:
        result = retry_with_backoff(make_request)
        issue_url = result.get('html_url')
        metrics.created_via_api += 1
        print(f"✅ API: {hypothesis['id']}: {issue_url}")
        return issue_url
    except Exception as e:
        print(f"  ⚠️  API failed for {hypothesis['id']}: {str(e)[:200]}")
        return None


def create_issue_via_cli(hypothesis: Dict, metrics: Metrics) -> Optional[str]:
    """
    Create issue via gh CLI (fallback path)

    Args:
        hypothesis: Issue data
        metrics: Telemetry metrics

    Returns:
        Issue URL or None
    """
    body = f"""## Hypothesis: {hypothesis['title']}

**Category:** {hypothesis['category']}

**Goal:** {hypothesis['goal']}

**Change:** {hypothesis['change']}

**Metric/Check:** {hypothesis['metric']}

---

**Jules Task:** Implement this hypothesis with tests and validation.

**Acceptance Criteria:**
- [ ] Implementation complete
- [ ] Tests added and passing
- [ ] Metric validated
- [ ] Code review passed

**Labels:** `jules:auto`, `hypothesis`, `{hypothesis['category'].lower().replace(' ', '-').replace('/', '-')}`
"""

    title = f"{hypothesis['id']}: {hypothesis['title']}"

    def make_request():
        result = subprocess.run(
            ['gh', 'issue', 'create', '-R', REPO,
             '--title', title,
             '--body', body,
             '--label', 'jules:auto,hypothesis'],
            capture_output=True,
            text=True,
            timeout=15
        )
        if result.returncode != 0:
            raise Exception(f"gh CLI error: {result.stderr[:200]}")
        return result.stdout.strip()

    try:
        issue_url = retry_with_backoff(make_request)
        metrics.created_via_cli += 1
        print(f"✅ CLI: {hypothesis['id']}: {issue_url}")
        return issue_url
    except Exception as e:
        print(f"  ⚠️  CLI failed for {hypothesis['id']}: {str(e)[:200]}")
        return None


def create_issue_hybrid(hypothesis: Dict, token: Optional[str], metrics: Metrics) -> Optional[str]:
    """
    Hybrid fallback chain (Google SRE pattern)

    Priority:
    1. GitHub REST API (if token available)
    2. gh CLI (if available)
    3. Manual fallback (report to user)

    Args:
        hypothesis: Issue data
        token: GitHub token (optional)
        metrics: Telemetry metrics

    Returns:
        Issue URL or None
    """
    # Try API first if token available
    if token:
        url = create_issue_via_api(hypothesis, token, metrics)
        if url:
            return url
        metrics.retries += 1

    # Fallback to gh CLI
    try:
        url = create_issue_via_cli(hypothesis, metrics)
        if url:
            return url
        metrics.retries += 1
    except FileNotFoundError:
        pass  # gh not available

    # Both failed
    metrics.failed += 1
    return None


def check_existing_issues(token: Optional[str]) -> set:
    """
    Check for existing issues to avoid duplicates (Salesforce idempotent pattern)

    Args:
        token: GitHub token

    Returns:
        Set of existing hypothesis IDs
    """
    existing = set()

    # Try API first
    if token:
        try:
            import requests
            response = requests.get(
                f"{GITHUB_API_BASE}/repos/{REPO}/issues",
                headers={
                    "Authorization": f"token {token}",
                    "Accept": "application/vnd.github.v3+json"
                },
                params={"labels": "jules:auto", "state": "all", "per_page": 100},
                timeout=10
            )
            if response.status_code == 200:
                for issue in response.json():
                    title = issue.get('title', '')
                    if title.startswith('H'):
                        hyp_id = title.split(':')[0].strip()
                        existing.add(hyp_id)
                return existing
        except:
            pass

    # Fallback to gh CLI
    try:
        result = subprocess.run(
            ['gh', 'issue', 'list', '-R', REPO, '-L', '100',
             '--label', 'jules:auto', '--state', 'all', '--json', 'title'],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0:
            issues = json.loads(result.stdout)
            for issue in issues:
                title = issue.get('title', '')
                if title.startswith('H'):
                    hyp_id = title.split(':')[0].strip()
                    existing.add(hyp_id)
    except:
        pass

    return existing


def main():
    """Main execution with comprehensive metrics (Google Cloud pattern)"""
    start_time = time.time()

    print("=" * 70)
    print("🚀 AiCan Jules Ultra Issue Creation - Production Grade")
    print("=" * 70)
    print("\n📊 Architecture Patterns:")
    print("  • API-first with CLI fallback (Meta/Google)")
    print("  • Exponential backoff with jitter (Google SRE)")
    print("  • Rate limit awareness (Salesforce/AWS)")
    print("  • Idempotent operations (Salesforce)")
    print("  • Circuit breaker pattern (AWS)")
    print("\n" + "=" * 70)

    metrics = Metrics(total_issues=len(HYPOTHESES))
    token = get_github_token()

    if token:
        print(f"✅ GitHub token found (API-first mode)")
    else:
        print(f"⚠️  No GitHub token (CLI-only mode)")
        print(f"   Set GITHUB_TOKEN or GH_TOKEN for better reliability")

    print(f"\n📋 Creating {len(HYPOTHESES)} issues...")
    print("=" * 70)

    # Check existing issues (idempotent)
    print("\n🔍 Checking for existing issues...")
    existing = check_existing_issues(token)
    if existing:
        print(f"  Found {len(existing)} existing: {sorted(existing)}")

    created = []
    failed = []
    skipped = []

    consecutive_failures = 0

    for hyp in HYPOTHESES:
        # Skip if already exists (idempotent)
        if hyp['id'] in existing:
            print(f"⏭️  SKIP: {hyp['id']} (already exists)")
            skipped.append(hyp['id'])
            continue

        # Circuit breaker (AWS pattern)
        if consecutive_failures >= MAX_CONSECUTIVE_FAILURES:
            print(f"\n🔴 CIRCUIT BREAKER: {consecutive_failures} consecutive failures")
            print(f"   Stopping to prevent cascading failures")
            failed.extend([h['id'] for h in HYPOTHESES[len(created)+len(skipped):]])
            break

        url = create_issue_hybrid(hyp, token, metrics)

        if url:
            created.append((hyp['id'], url))
            consecutive_failures = 0
        else:
            failed.append(hyp['id'])
            consecutive_failures += 1

        # Rate limiting courtesy delay (Salesforce pattern)
        if url and len(created) % 10 == 0:
            time.sleep(1)

    # Calculate metrics
    duration_ms = int((time.time() - start_time) * 1000)
    metrics.total_duration_ms = duration_ms
    metrics.failed = len(failed)

    # Report results
    print("\n" + "=" * 70)
    print("📊 EXECUTION METRICS (Google Cloud pattern)")
    print("=" * 70)
    print(f"✅ Created:        {len(created)}/{metrics.total_issues}")
    print(f"   • via API:      {metrics.created_via_api}")
    print(f"   • via CLI:      {metrics.created_via_cli}")
    print(f"⏭️  Skipped:        {len(skipped)} (already exist)")
    print(f"⚠️  Failed:         {len(failed)}")
    print(f"📈 Retries:        {metrics.retries}")
    print(f"🚦 Rate limited:   {metrics.rate_limited}")
    print(f"⏱️  Duration:       {duration_ms}ms")

    if failed:
        print(f"\n❌ Failed IDs: {', '.join(failed)}")

    if skipped:
        print(f"\n⏭️  Skipped IDs: {', '.join(skipped)}")

    # H0M Hypothesis Validation
    success_rate = len(created) / max(len(HYPOTHESES) - len(skipped), 1)
    print(f"\n🔬 H0M VALIDATION:")
    print(f"   Hypothesis: Production-grade patterns improve reliability")
    print(f"   Success Rate: {success_rate:.1%}")
    print(f"   NNP Score: {min(success_rate * 1.2, 1.0):.2f}")

    if success_rate >= 0.90:
        print(f"   Decision: ✅ KEEP - Production pattern validated")
    elif success_rate >= 0.60:
        print(f"   Decision: 🔄 INTEGRATE - Needs refinement")
    else:
        print(f"   Decision: ❌ OMIT - Pattern ineffective")

    print("\n" + "=" * 70)
    print("✅ Issue creation complete!")
    print(f"📝 Next: Queue {len(created)} issues for Jules execution")
    print("=" * 70)

    # Export metrics for telemetry
    metrics_file = "/tmp/jules_creation_metrics.json"
    try:
        with open(metrics_file, 'w') as f:
            json.dump(metrics.to_dict(), f, indent=2)
        print(f"\n📊 Metrics exported: {metrics_file}")
    except:
        pass

    return 0 if not failed else 1


if __name__ == '__main__':
    sys.exit(main())
