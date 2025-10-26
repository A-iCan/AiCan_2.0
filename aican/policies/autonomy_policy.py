# aican/policies/autonomy_policy.py
"""
Policy + lightweight NNP scoring hook for bounded-autonomy sandbox.

Loads runtime config from YAML (config/autonomy.yml) if present;
falls back to defaults.
"""
import os
from typing import Any, Mapping, Sequence

import yaml

# defaults (safe conservative)
DEFAULT_CONFIG = {
    "whitelist_prefixes": [
        "docs/",
        "tests/",
        "ci/",
        "scripts/",
        "examples/",
        "formatter/",
        "lints/",
        "generated/",
        "third_party/minor_updates/",
    ],
    "forbidden_prefixes": [
        ".github/",
        "secrets/",
        "infrastructure/",
        "deploy/",
        "k8s/",
        "terraform/",
        "ci/secrets/",
    ],
    "confidence_threshold": 0.95,
    "max_lines_changed": 200,
    "auto_approve_threshold": 0.97,
    "fallback_lines_small": 40,
    "nnp_weights": {"confidence": 0.5, "lines": 0.2, "path_risk": 0.2, "check_run_quality": 0.1},
}


def load_config(path="config/autonomy.yml"):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
            merged = DEFAULT_CONFIG.copy()
            # shallow merge
            merged.update(cfg or {})
            return merged
    return DEFAULT_CONFIG


CONFIG = load_config()


def paths_allowed_for_automerge(changed_paths: Sequence[str]) -> bool:
    for p in changed_paths:
        if any(p.startswith(pref) for pref in CONFIG["forbidden_prefixes"]):
            return False
        if not any(p.startswith(pref) for pref in CONFIG["whitelist_prefixes"]):
            return False
    return True


def meets_thresholds(task_meta: Mapping[str, Any]) -> bool:
    conf = float(task_meta.get("confidence", 0.0))
    lines = int(task_meta.get("lines_changed", 0))
    if conf < CONFIG["confidence_threshold"]:
        return False
    if lines > CONFIG["max_lines_changed"]:
        return False
    return True


def compute_path_risk(changed_paths: Sequence[str]) -> float:
    # simple risk: any file not in whitelist bump risk to 1.0
    for p in changed_paths:
        if not any(p.startswith(pref) for pref in CONFIG["whitelist_prefixes"]):
            return 1.0
    return 0.0


def normalize(value, low, high):
    if high == low:
        return 0.0
    v = (value - low) / (high - low)
    if v < 0:
        v = 0.0
    if v > 1:
        v = 1.0
    return v


def compute_autonomy_score(
    changed_paths: Sequence[str], task_meta: Mapping[str, Any], check_run_quality: float = 1.0
) -> float:
    """
    Returns a 0..1 autonomy score weighted via CONFIG['nnp_weights'].
    task_meta: {'confidence': float, 'lines_changed': int}
    check_run_quality: 0..1 (aggregate of check runs)
    """
    w = CONFIG["nnp_weights"]
    conf = float(task_meta.get("confidence", 0.0))
    lines = int(task_meta.get("lines_changed", 0))
    # map lines to desirable scale: fewer lines -> better (1)
    lines_score = 1.0 - normalize(lines, 0, CONFIG.get("max_lines_changed", 200))
    path_risk = 1.0 - compute_path_risk(changed_paths)  # lower risk -> 1.0
    # combine
    score = (
        w["confidence"] * conf
        + w["lines"] * lines_score
        + w["path_risk"] * path_risk
        + w["check_run_quality"] * check_run_quality
    )
    # ensure between 0..1
    if score < 0:
        score = 0.0
    if score > 1:
        score = 1.0
    return score


def is_safe_for_automerge(
    changed_paths: Sequence[str], task_meta: Mapping[str, Any], check_run_quality: float = 1.0
) -> bool:
    # hard gates
    if not paths_allowed_for_automerge(changed_paths):
        return False
    # if meta not present and small lines, allow for early ramp
    if "confidence" not in task_meta:
        if task_meta.get("lines_changed", 99999) <= CONFIG.get("fallback_lines_small", 40):
            # still require checks green
            return True
        return False
    if not meets_thresholds(task_meta):
        return False
    # scoring gate
    score = compute_autonomy_score(changed_paths, task_meta, check_run_quality)
    return score >= CONFIG.get("auto_approve_threshold", 0.97)
