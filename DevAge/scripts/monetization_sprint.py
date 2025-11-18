#!/usr/bin/env python3
"""
Monetization Sprint Engine
--------------------------
Reads experiment definitions + logged outcomes, applies Bayesian updates, and
produces a ranked execution plan for CU/CC teams.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Tuple

DEVAGE_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = DEVAGE_ROOT / "monetization" / "EXPERIMENTS_MERGEPROOF.yaml"
LOG_DIR = DEVAGE_ROOT / "monetization" / "_generated"
PLAN_DIR = LOG_DIR


def load_config() -> Tuple[Dict[str, dict], Dict[str, dict]]:
    if not CONFIG_PATH.exists():
        raise FileNotFoundError(
            f"Missing config: {CONFIG_PATH}. Create it before running the sprint engine."
        )
    with CONFIG_PATH.open("r", encoding="utf-8") as fp:
        config = json.load(fp)
    experiments: Dict[str, dict] = {}
    alias_map: Dict[str, dict] = {}
    for exp in config.get("experiments", []):
        entry = {
            "id": exp["id"],
            "aliases": exp.get("aliases", []),
            "channel": exp.get("channel", exp["id"]),
            "type": exp.get("type", "outreach"),
            "default_time_hours": exp.get("default_time_hours", 1.0),
            "baseline_ev_per_hour": exp.get("baseline_ev_per_hour", 0.0),
            "expected_revenue_per_conversion": exp.get("expected_revenue_per_conversion", 1000.0),
            "prior_alpha": exp.get("prior_alpha", 1.0),
            "prior_beta": exp.get("prior_beta", 1.0),
        }
        experiments[entry["id"]] = entry
        alias_map[entry["id"]] = entry
        for alias in entry["aliases"]:
            alias_map[alias] = entry
    return experiments, alias_map


def load_logs(alias_map: Dict[str, dict]) -> Dict[str, dict]:
    metrics: Dict[str, dict] = {}
    for csv_path in sorted(LOG_DIR.glob("monetization_log_*.csv")):
        with csv_path.open("r", encoding="utf-8") as fp:
            reader = csv.DictReader(fp)
            for row in reader:
                raw_id = row.get("experiment_id")
                if not raw_id:
                    continue
                entry = alias_map.get(raw_id)
                if entry is None:
                    continue
                canonical_id = entry["id"]
                stat = metrics.setdefault(
                    canonical_id,
                    {
                        "executions": 0,
                        "contacted": 0.0,
                        "responses": 0.0,
                        "conversions": 0.0,
                        "time_hours": 0.0,
                    },
                )
                stat["executions"] += 1
                stat["contacted"] += _to_float(row.get("reach"))
                stat["responses"] += _to_float(row.get("actual_clicks"))
                stat["conversions"] += _to_float(row.get("actual_conversions"))
                stat["time_hours"] += _to_float(row.get("time_hours"))
    return metrics


def _to_float(value) -> float:
    try:
        if value in ("", None):
            return 0.0
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def posterior_score(exp: dict, stat: dict) -> Dict[str, float]:
    contacted = stat.get("contacted", 0.0)
    conversions = stat.get("conversions", 0.0)
    failures = max(contacted - conversions, 0.0)

    alpha = exp["prior_alpha"] + conversions
    beta = exp["prior_beta"] + failures
    posterior_conv_rate = alpha / (alpha + beta) if (alpha + beta) > 0 else 0.0

    # Baseline conversion derived from EV/hour if no evidence exists
    baseline_conv = 0.0
    if exp["expected_revenue_per_conversion"] > 0 and exp["default_time_hours"] > 0:
        baseline_conv = (
            exp["baseline_ev_per_hour"] * exp["default_time_hours"]
        ) / exp["expected_revenue_per_conversion"]
    baseline_conv = max(0.0, min(baseline_conv, 1.0))

    evidence_factor = contacted > 0
    effective_conv = posterior_conv_rate if evidence_factor else baseline_conv
    posterior_ev_per_hour = (
        effective_conv * exp["expected_revenue_per_conversion"] / exp["default_time_hours"]
        if exp["default_time_hours"] > 0
        else 0.0
    )

    return {
        "posterior_conversion_rate": effective_conv,
        "posterior_ev_per_hour": posterior_ev_per_hour,
        "posterior_alpha": alpha,
        "posterior_beta": beta,
        "evidence_contacted": contacted,
        "evidence_conversions": conversions,
        "executions": stat.get("executions", 0),
        "time_hours": stat.get("time_hours", 0.0),
        "baseline_conversion_rate": baseline_conv,
    }


def generate_plan(experiments: Dict[str, dict], alias_map: Dict[str, dict]) -> Dict[str, List[dict]]:
    stats = load_logs(alias_map)
    ranked = []
    for exp_id, exp in experiments.items():
        stat = stats.get(
            exp_id,
            {"executions": 0, "contacted": 0.0, "responses": 0.0, "conversions": 0.0, "time_hours": 0.0},
        )
        score = posterior_score(exp, stat)
        ranked.append(
            {
                "id": exp_id,
                "channel": exp["channel"],
                "posterior_ev_per_hour": score["posterior_ev_per_hour"],
                "baseline_ev_per_hour": exp["baseline_ev_per_hour"],
                "posterior_conversion_rate": score["posterior_conversion_rate"],
                "baseline_conversion_rate": score["baseline_conversion_rate"],
                "default_time_hours": exp["default_time_hours"],
                "expected_revenue_per_conversion": exp["expected_revenue_per_conversion"],
                "evidence_contacted": score["evidence_contacted"],
                "evidence_conversions": score["evidence_conversions"],
                "executions": score["executions"],
                "posterior_alpha": score["posterior_alpha"],
                "posterior_beta": score["posterior_beta"],
            }
        )
    ranked.sort(key=lambda item: item["posterior_ev_per_hour"], reverse=True)
    generated_at = datetime.now(timezone.utc)
    return {"generated_at": generated_at.isoformat(), "experiments": ranked}


def save_outputs(plan: Dict[str, List[dict]]) -> Path:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    json_path = PLAN_DIR / f"sprint_plan_{timestamp}.json"
    PLAN_DIR.mkdir(parents=True, exist_ok=True)
    with json_path.open("w", encoding="utf-8") as fp:
        json.dump(plan, fp, indent=2)

    md_path = PLAN_DIR / f"sprint_plan_{timestamp}.md"
    with md_path.open("w", encoding="utf-8") as fp:
        fp.write(f"# Monetization Sprint Plan\n\nGenerated: {plan['generated_at']}\n\n")
        fp.write("| Rank | Experiment | Posterior EV/hr | Evidence (contacts) | Executions |\n")
        fp.write("|------|------------|-----------------|----------------------|------------|\n")
        for idx, exp in enumerate(plan["experiments"], start=1):
            fp.write(
                f"| {idx} | {exp['id']} | ${exp['posterior_ev_per_hour']:.2f} | "
                f"{exp['evidence_contacted']:.0f} | {exp['executions']} |\n"
            )
    return json_path


def print_summary(plan: Dict[str, List[dict]]):
    print("=== Monetization Sprint Ranking ===")
    for idx, exp in enumerate(plan["experiments"], start=1):
        evidence = exp["evidence_contacted"]
        posterior = exp["posterior_ev_per_hour"]
        baseline = exp["baseline_ev_per_hour"]
        delta = posterior - baseline
        trend = "▲" if delta > 0.1 else ("▼" if delta < -0.1 else "●")
        print(
            f"{idx:>2}. {exp['id']:20s} | EV/hr: ${posterior:7.2f} ({trend} {delta:+.2f}) "
            f"| evidence: {evidence:.0f} contacts"
        )


def main():
    parser = argparse.ArgumentParser(description="Generate monetization sprint rankings.")
    parser.add_argument(
        "--print-only",
        action="store_true",
        help="Skip writing plan files (useful for quick inspection).",
    )
    args = parser.parse_args()

    experiments, alias_map = load_config()
    plan = generate_plan(experiments, alias_map)
    print_summary(plan)
    if not args.print_only:
        output_path = save_outputs(plan)
        print(f"\n✅ Sprint plan saved to: {output_path}")


if __name__ == "__main__":
    main()

