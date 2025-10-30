"""
Autonomy policy module for bounded autonomy sandbox.

Purpose:
- Provide path whitelist, thresholds, and helpers used by autonomous agents and the auto-merge worker.
- Keep policy simple and auditable; loadable from YAML/env if you want runtime edits.
"""

from typing import Any, Mapping, Sequence

# Default whitelist prefixes (safe paths)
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

# Forbidden prefixes (never auto-merge)
FORBIDDEN_PREFIXES = [
    ".github/",
    "secrets/",
    "infrastructure/",
    "deploy/",
    "k8s/",
    "terraform/",
    "ci/secrets/",
    "bridge/",
]

# Policy thresholds
# minimum confidence required from agent to allow auto-merge
DEFAULT_CONFIDENCE_THRESHOLD = 0.95
# maximum size of changes (lines) allowed for auto-merge
DEFAULT_MAX_LINES_CHANGED = 200


def paths_allowed_for_automerge(changed_paths: Sequence[str]) -> bool:
    """Return True if all changed paths are allowed by the whitelist/forbidden rules."""
    for p in changed_paths:
        for forb in FORBIDDEN_PREFIXES:
            if p.startswith(forb):
                return False
        # must match at least one whitelist prefix
        allowed = any(p.startswith(pref) for pref in DEFAULT_WHITELIST)
        if not allowed:
            return False
    return True


def meets_thresholds(task_meta: Mapping[str, Any]) -> bool:
    """
    task_meta expected keys:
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
    """
    Combined gate: path whitelist + thresholds.
    Use this to decide whether to auto-merge.
    """
    if not paths_allowed_for_automerge(changed_paths):
        return False
    if not meets_thresholds(task_meta):
        return False
    return True
