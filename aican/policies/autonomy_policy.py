"""
Autonomy policy module for bounded autonomy sandbox (Option C).

Purpose:
- Provide path whitelist, thresholds, and helpers used by autonomous agents and the auto-merge worker.
- Keep policy simple and auditable; can be extended later to load from YAML/env.
"""

from typing import Any, Mapping, Sequence

# Default whitelist prefixes (safe paths for auto-merge)
DEFAULT_WHITELIST = [
    "docs/",
    "tests/",
    "ci/",
    "scripts/",
    "examples/",
    "formatter/",
    "lints/",
    "generated/",
    "third_party/minor_updates/",
]

# Forbidden prefixes (never allow auto-merge)
FORBIDDEN_PREFIXES = [
    ".github/secrets",
    "secrets/",
    "infrastructure/",
    "deploy/",
    "k8s/",
    "terraform/",
    "ci/secrets/",
    ".github/workflows/",  # keep Actions changes manual
]

# Policy thresholds
DEFAULT_CONFIDENCE_THRESHOLD = 0.95  # agent-provided confidence
DEFAULT_MAX_LINES_CHANGED = 200  # guard size


def paths_allowed_for_automerge(changed_paths: Sequence[str]) -> bool:
    """True if every changed file is whitelisted and not forbidden."""
    for p in changed_paths:
        if any(p.startswith(forb) for forb in FORBIDDEN_PREFIXES):
            return False
        if not any(p.startswith(pref) for pref in DEFAULT_WHITELIST):
            return False
    return True


def meets_thresholds(task_meta: Mapping[str, Any]) -> bool:
    """
    task_meta keys:
      - confidence: float (0..1)
      - lines_changed: int
    """
    conf = float(task_meta.get("confidence", 0.0))
    lines = int(task_meta.get("lines_changed", 0))
    if conf < DEFAULT_CONFIDENCE_THRESHOLD:
        return False
    if lines > DEFAULT_MAX_LINES_CHANGED:
        return False
    return True


def is_safe_for_automerge(changed_paths: Sequence[str], task_meta: Mapping[str, Any]) -> bool:
    """Combined gate: whitelist + thresholds."""
    return paths_allowed_for_automerge(changed_paths) and meets_thresholds(task_meta)
