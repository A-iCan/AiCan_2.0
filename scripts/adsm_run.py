#!/usr/bin/env python3
"""
ADSM CLI Runner

Usage:
    python3 scripts/adsm_run.py --config adsm_hypotheses.json

Config schema (JSON):
{
  "nnp_keep_threshold": 0.7,
  "hypotheses": [
    {"id":"h1","kind":"pytest_collect","target":"tests/"},
    {"id":"h2","kind":"verify_claim","target":"agents_runtime_infrastructure"},
    {"id":"h3","kind":"pytest","target":"tests/test_monetization.py::TestOffer::test_get_offer"}
  ]
}
"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from aican.adsm.framework import ADSMOrchestrator, HypothesisSpec  # noqa: E402
from aican.adsm.registry import append_record  # noqa: E402


def load_config(path: Path) -> Dict[str, Any]:
    with open(path) as f:
        return json.load(f)


def main():
    parser = argparse.ArgumentParser(description="Run ADSM hypotheses batch")
    parser.add_argument("--config", required=True, help="Path to hypotheses JSON config")
    args = parser.parse_args()

    cfg = load_config(Path(args.config))
    threshold = float(cfg.get("nnp_keep_threshold", 0.7))
    hyps_cfg: List[Dict[str, Any]] = cfg.get("hypotheses", [])
    hypotheses = [
        HypothesisSpec(
            id=h["id"],
            kind=h["kind"],
            target=h["target"],
            success_criteria=h.get("success_criteria", {}),
            metadata=h.get("metadata", {}),
        )
        for h in hyps_cfg
    ]

    orch = ADSMOrchestrator(nnp_keep_threshold=threshold)
    summary = orch.run(hypotheses)
    append_record({"type": "adsm_run_summary", "summary": summary})
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()


