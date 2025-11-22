#!/usr/bin/env python3
"""
Science-led experiments: E2 (Registry fast_path_ratio) and E3 (Social guardrails dry-run)
Writes newline-delimited JSON results to logs/experiment_results.jsonl
"""
from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, Any, List

from aican.agents.registry import (
    get_agent_metadata,
    reset_registry_counters,
    get_registry_counters,
)
from aican.agents.social.base import SocialPost, SocialChannel
from aican.agents.social.facebook_agent import FacebookAgent
from aican.agents.social.instagram_agent import InstagramAgent
import aican.dev_science.runner as ds_runner


LOG_PATH = Path("/Users/nguythe/DevAge/logs/experiment_results.jsonl")
LOG_PATH.parent.mkdir(parents=True, exist_ok=True)


def log_result(obj: Dict[str, Any]) -> None:
    with LOG_PATH.open("a") as f:
        f.write(json.dumps(obj) + "\n")


def experiment_e2_registry() -> Dict[str, Any]:
    """
    E2: Registry fast_path_ratio across monetization IDs vs fallback/unknowns
    """
    reset_registry_counters()
    ids: List[str] = (
        ["H59_PRODUCT_AGENT", "H60_SALES_AGENT", "H64_FB_AGENT", "H65_IG_AGENT"] * 30
        + ["UNKNOWN_AGENT"] * 40
    )
    random.shuffle(ids)

    for agent_id in ids:
        _ = get_agent_metadata(agent_id)

    counters = get_registry_counters()
    total = counters["fast_path_hits"] + counters["fallback_hits"]
    fast_ratio = (counters["fast_path_hits"] / total) if total else 0.0

    result = {
        "experiment": "E2_registry_fast_path",
        "n": total,
        "fast_path_hits": counters["fast_path_hits"],
        "fallback_hits": counters["fallback_hits"],
        "fast_path_ratio": round(fast_ratio, 3),
    }
    log_result(result)
    return result


def experiment_e3_social(n_per_channel: int = 30) -> Dict[str, Any]:
    """
    E3: Social guardrail dry-run. Patch ds_runner.run_experiment to simulate pass/fail.
    """
    # Patch to deterministic runner: 90% pass rate
    def _run_experiment_stub(hypothesis_id: str, post: Any):
        # 10% fail probability
        passed = random.random() >= 0.10
        return type(
            "ExpResult",
            (),
            {
                "passed_guardrail": passed,
                "metrics": {"hypothesis_id": hypothesis_id, "passed": passed},
            },
        )()

    ds_runner.run_experiment = _run_experiment_stub  # type: ignore[assignment]

    fb_agent = FacebookAgent(dry_run=True)
    ig_agent = InstagramAgent(dry_run=True)

    fb_results: List[str] = []
    ig_results: List[str] = []

    for _ in range(n_per_channel):
        fb_post = SocialPost(
            channel=SocialChannel.FACEBOOK_PAGE,
            caption="Science-led FB post",
            campaign_id="exp-E3-fb",
        )
        res = fb_agent.publish(fb_post)
        fb_results.append(getattr(res, "status", "UNKNOWN"))

    for _ in range(n_per_channel):
        ig_post = SocialPost(
            channel=SocialChannel.INSTAGRAM_BUSINESS,
            caption="Science-led IG post",
            campaign_id="exp-E3-ig",
        )
        res = ig_agent.publish(ig_post)
        ig_results.append(getattr(res, "status", "UNKNOWN"))

    fb_pass = fb_results.count("SUCCESS")
    ig_pass = ig_results.count("SUCCESS")
    total = n_per_channel * 2
    pass_rate = (fb_pass + ig_pass) / total if total else 0.0

    result = {
        "experiment": "E3_social_guardrail",
        "n_fb": n_per_channel,
        "n_ig": n_per_channel,
        "fb_success": fb_pass,
        "ig_success": ig_pass,
        "pass_rate": round(pass_rate, 3),
    }
    log_result(result)
    return result


def main() -> None:
    results = {
        "E2": experiment_e2_registry(),
        "E3": experiment_e3_social(n_per_channel=30),
    }
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()


