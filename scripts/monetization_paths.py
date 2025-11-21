"""
Shared helpers for locating MergeProof monetization configuration and logs.

This centralizes the canonical experiment location (experiments/mergeproof/*)
while providing backward-compatible fallbacks for legacy files under
DevAge/monetization/.
"""

from __future__ import annotations

from pathlib import Path

CANONICAL_CONFIG_PATH = Path("experiments/mergeproof/EXPERIMENTS.yaml")
LEGACY_CONFIG_PATH = Path("DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml")

CANONICAL_RESULTS_PATH = Path("experiments/mergeproof/results.jsonl")
LEGACY_RESULTS_PATH = Path("DevAge/monetization/_generated/experiment_results.jsonl")

LEGACY_GENERATED_DIR = Path("DevAge/monetization/_generated")


def resolve_config_path() -> Path:
    """Return the highest-priority experiment config path."""
    if CANONICAL_CONFIG_PATH.exists():
        return CANONICAL_CONFIG_PATH
    if LEGACY_CONFIG_PATH.exists():
        return LEGACY_CONFIG_PATH
    # Prefer canonical path even if it does not exist yet (caller can create)
    return CANONICAL_CONFIG_PATH


def resolve_results_log_path(prefer_canonical: bool = True) -> Path:
    """Return the structured JSONL results path, creating directories as needed."""
    if prefer_canonical or CANONICAL_CONFIG_PATH.exists():
        CANONICAL_RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
        return CANONICAL_RESULTS_PATH

    LEGACY_RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    return LEGACY_RESULTS_PATH


def legacy_results_log_path() -> Path:
    """Return the legacy structured log path (ensuring its directory exists)."""
    LEGACY_RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    return LEGACY_RESULTS_PATH


def generated_dir() -> Path:
    """Return the legacy _generated directory (for CSV logs, plans, etc.)."""
    LEGACY_GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    return LEGACY_GENERATED_DIR


