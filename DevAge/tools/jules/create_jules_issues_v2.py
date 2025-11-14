#!/usr/bin/env python3
"""
Generate 60 GitHub Issues for Jules Ultra Parallel Tasks (API-First Version)
Uses GitHub REST API directly - no gh CLI dependency.

This is the production-grade, robust version that eliminates fragile external dependencies.
"""
import json
import os
import sys
import time
from typing import Optional, Dict, List, Tuple

try:
    import requests
except ImportError:
    print("ERROR: 'requests' library not installed. Install with: pip install requests")
    sys.exit(1)

# Configuration
REPO_OWNER = "A-iCan"
REPO_NAME = "AiCan_2.0"
API_BASE = "https://api.github.com"

# Load hypotheses from the original script structure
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
    """Get GitHub token from environment variable"""
    token = os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN')
    if not token:
        print("ERROR: GITHUB_TOKEN or GH_TOKEN environment variable not set")
        print("Set it with: export GITHUB_TOKEN='ghp_...'")
        return None
    return token


def create_issue_via_api(hypothesis: Dict, token: str) -> Optional[str]:
    """Create a GitHub issue using REST API"""
    title = f"{hypothesis['id']}: {hypothesis['title']}"
    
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

**Labels:** `jules:auto`, `hypothesis`, `{hypothesis['category'].lower().replace(' ', '-')}`
"""
    
    # Prepare labels
    category_label = hypothesis['category'].lower().replace(' ', '-').replace('&', '')
    labels = ['jules:auto', 'hypothesis', category_label]
    
    url = f"{API_BASE}/repos/{REPO_OWNER}/{REPO_NAME}/issues"
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28"
    }
    payload = {
        "title": title,
        "body": body,
        "labels": labels
    }
    
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=15)
        response.raise_for_status()
        
        issue_data = response.json()
        issue_url = issue_data.get('html_url', '')
        issue_number = issue_data.get('number', '')
        
        print(f"✅ Created {hypothesis['id']}: #{issue_number} - {issue_url}")
        return issue_url
        
    except requests.exceptions.RequestException as e:
        error_msg = str(e)
        if hasattr(e, 'response') and e.response is not None:
            try:
                error_detail = e.response.json()
                error_msg = error_detail.get('message', error_msg)
            except:
                error_msg = e.response.text[:200] if hasattr(e.response, 'text') else error_msg
        print(f"⚠️  Failed to create {hypothesis['id']}: {error_msg}")
        return None


def main():
    print("=" * 70)
    print("Jules Issue Creator v2.0 (API-First, Production-Grade)")
    print("=" * 70)
    print(f"Repository: {REPO_OWNER}/{REPO_NAME}")
    print(f"Hypotheses to create: {len(HYPOTHESES)}")
    print()
    
    token = get_github_token()
    if not token:
        sys.exit(1)
    
    print("Creating issues via GitHub REST API...")
    print()
    
    created: List[Tuple[str, str]] = []
    failed: List[str] = []
    
    for i, hyp in enumerate(HYPOTHESES, 1):
        print(f"[{i}/{len(HYPOTHESES)}] Processing {hyp['id']}...", end=' ')
        url = create_issue_via_api(hyp, token)
        if url:
            created.append((hyp['id'], url))
        else:
            failed.append(hyp['id'])
        
        # Rate limiting: GitHub allows 5000 requests/hour for authenticated users
        # We're creating 60 issues, so we can be generous with delays
        # But to be safe, add a small delay between requests
        if i < len(HYPOTHESES):
            time.sleep(0.5)  # 500ms delay between requests
    
    print()
    print("=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"✅ Created: {len(created)} issues")
    print(f"⚠️  Failed: {len(failed)} issues")
    
    if failed:
        print(f"\nFailed IDs: {', '.join(failed)}")
    
    if created:
        print(f"\n✅ Successfully created {len(created)} issues!")
        print("\nNext steps:")
        print("1. Verify issues in GitHub: https://github.com/A-iCan/AiCan_2.0/issues")
        print("2. Queue these issues in Jules Ultra panel for parallel execution")
    else:
        print("\n❌ No issues were created. Check errors above.")
        sys.exit(1)


if __name__ == '__main__':
    main()

