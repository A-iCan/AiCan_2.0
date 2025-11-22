"""
Autonomy Matrix Loader

Purpose: Load agent autonomy configuration from YAML matrix and apply to registry.

Design:
    - Reads AGENT_AUTONOMY_MATRIX.yaml
    - Updates AGENT_REGISTRY with autonomy levels from matrix
    - Uses existing TAA/KIO assessment data to set readiness scores

Usage:
    from aican.agents.autonomy_loader import apply_autonomy_matrix

    apply_autonomy_matrix("DevAge/assessment/AGENT_AUTONOMY_MATRIX.yaml")
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, Optional

try:
    import yaml
except ImportError:
    yaml = None
    print("⚠️  PyYAML not installed. Install with: pip install PyYAML", file=sys.stderr)
    sys.exit(1)

from aican.agents.autonomy import (
    AGENT_REGISTRY,
    AutonomyLevel,
    AgentMeta,
    AgentRole,
    register_agent,
)


def apply_autonomy_matrix(
    config_path: str = "DevAge/assessment/AGENT_AUTONOMY_MATRIX.yaml",
    merge: bool = True,
) -> None:
    """
    Load agent autonomy matrix from YAML and apply to registry.

    Args:
        config_path: Path to AGENT_AUTONOMY_MATRIX.yaml
        merge: If True, update existing registry entries. If False, skip if already registered.

    Raises:
        FileNotFoundError: If config file not found
        ValueError: If config format is invalid
    """
    config_file = Path(config_path)
    if not config_file.exists():
        raise FileNotFoundError(f"Autonomy matrix not found: {config_path}")

    with open(config_file, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}

    agents_config = data.get("agents", {})

    if not agents_config:
        print(f"⚠️  No agents found in autonomy matrix: {config_path}", file=sys.stderr)
        return

    updated = 0
    skipped = 0
    errors = 0

    for key, meta_config in agents_config.items():
        try:
            # Parse autonomy level
            autonomy_str = meta_config.get("autonomy", "disabled")
            try:
                autonomy = AutonomyLevel(autonomy_str)
            except ValueError:
                print(
                    f"⚠️  Invalid autonomy level '{autonomy_str}' for agent '{key}', skipping",
                    file=sys.stderr,
                )
                errors += 1
                continue

            # Parse role
            role_str = meta_config.get("role", "devlab")
            try:
                role = AgentRole(role_str)
            except ValueError:
                print(
                    f"⚠️  Invalid role '{role_str}' for agent '{key}', skipping",
                    file=sys.stderr,
                )
                errors += 1
                continue

            # Get existing agent or create placeholder
            existing_meta = AGENT_REGISTRY.get(key)

            if existing_meta:
                if not merge:
                    skipped += 1
                    continue

                # Update existing metadata
                existing_meta.autonomy = autonomy
                existing_meta.role = role
                existing_meta.max_cost_usd = float(meta_config.get("max_cost_usd", existing_meta.max_cost_usd))
                existing_meta.max_runtime_s = int(meta_config.get("max_runtime_s", existing_meta.max_runtime_s))
                existing_meta.readiness_score = float(meta_config.get("readiness_score", existing_meta.readiness_score))
                existing_meta.description = meta_config.get("description", existing_meta.description)
                existing_meta.notes = meta_config.get("notes", existing_meta.notes)
                updated += 1
            else:
                # Agent not yet registered - log warning but don't fail
                print(
                    f"⚠️  Agent '{key}' in matrix not found in registry, skipping (register agent first)",
                    file=sys.stderr,
                )
                skipped += 1
                continue

        except (KeyError, ValueError, TypeError) as e:
            print(f"⚠️  Error processing agent '{key}' in matrix: {e}", file=sys.stderr)
            errors += 1
            continue

    print(f"✅ Autonomy matrix applied: {updated} updated, {skipped} skipped, {errors} errors")


def load_autonomy_matrix(
    config_path: str = "DevAge/assessment/AGENT_AUTONOMY_MATRIX.yaml",
) -> Dict[str, Any]:
    """
    Load autonomy matrix from YAML without applying to registry.

    Args:
        config_path: Path to AGENT_AUTONOMY_MATRIX.yaml

    Returns:
        Dictionary with agent configurations

    Raises:
        FileNotFoundError: If config file not found
    """
    config_file = Path(config_path)
    if not config_file.exists():
        raise FileNotFoundError(f"Autonomy matrix not found: {config_path}")

    with open(config_file, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}

    return data


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Load and apply agent autonomy matrix")
    parser.add_argument(
        "--config",
        default="DevAge/assessment/AGENT_AUTONOMY_MATRIX.yaml",
        help="Path to AGENT_AUTONOMY_MATRIX.yaml",
    )
    parser.add_argument("--dry-run", action="store_true", help="Load but don't apply")
    args = parser.parse_args()

    if args.dry_run:
        data = load_autonomy_matrix(args.config)
        print(f"Loaded {len(data.get('agents', {}))} agents from matrix")
    else:
        apply_autonomy_matrix(args.config)
        print(f"Registry now has {len(AGENT_REGISTRY)} agents")

