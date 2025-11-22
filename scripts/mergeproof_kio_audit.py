#!/usr/bin/env python3
"""
MergeProof KIO / readiness audit.

This script is intentionally heuristic: it turns easily-measurable repository
signals into a small set of readiness scores for MergeProof specifically.

It does NOT pretend to measure the whole AiCan_2.0 system; it focuses on
the parts that matter for selling the MergeProof CI Test-Hardening Sprint.
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List


ROOT = Path(__file__).resolve().parents[1]


MERGEPROOF_CRITICAL_PATHS = [
    "scripts/monetization_sprint.py",
    "scripts/log_outcome.py",
    "scripts/measure_monetization_experiments.py",
    "scripts/verify_claim.py",
    "scripts/mergeproof_readiness_check.py",
    "scripts/scientific_pruner.py",
    "DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml",
    "DevAge/monetization/MERGEPROOF_SERVICE_DEFINITION_V1.md",
]


@dataclass
class KIOComponent:
    name: str
    score: float
    notes: str


@dataclass
class MergeProofKIOAudit:
    infra_score: float
    execution_score: float
    notimpl_count: int
    py_file_count: int
    critical_path_coverage: float
    components: List[KIOComponent]


def _count_notimplemented(root: Path) -> tuple[int, int]:
    notimpl = 0
    py_files = 0
    pattern = re.compile(r"NotImplementedError")

    for path in root.rglob("*.py"):
        py_files += 1
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        notimpl += len(pattern.findall(text))

    return notimpl, py_files


def _critical_path_coverage(root: Path) -> tuple[float, List[str]]:
    present: List[str] = []
    for rel in MERGEPROOF_CRITICAL_PATHS:
        if (root / rel).exists():
            present.append(rel)
    coverage = len(present) / len(MERGEPROOF_CRITICAL_PATHS)
    return coverage, present


def run_audit() -> MergeProofKIOAudit:
    notimpl_count, py_file_count = _count_notimplemented(ROOT)
    coverage, present = _critical_path_coverage(ROOT)

    components: List[KIOComponent] = []

    # Infra: how much of the critical path exists + notimpl density penalty.
    if py_file_count == 0:
        notimpl_density = 1.0
    else:
        notimpl_density = min(1.0, notimpl_count / max(1, py_file_count * 50))

    infra_raw = 0.7 * coverage + 0.3 * (1.0 - notimpl_density)
    infra_score = max(0.0, min(1.0, infra_raw))

    components.append(
        KIOComponent(
            name="critical_path_files",
            score=coverage,
            notes=f"{len(present)}/{len(MERGEPROOF_CRITICAL_PATHS)} MergeProof-critical files present",
        )
    )

    components.append(
        KIOComponent(
            name="not_implemented_density",
            score=1.0 - notimpl_density,
            notes=f"{notimpl_count} NotImplementedError occurrences across {py_file_count} .py files",
        )
    )

    # Execution score is initially conservative: we assume 0
    # until we see monetization logs that reference MergeProof.
    # CU can later extend this to parse DevAge/monetization logs.
    execution_score = 0.0

    return MergeProofKIOAudit(
        infra_score=infra_score,
        execution_score=execution_score,
        notimpl_count=notimpl_count,
        py_file_count=py_file_count,
        critical_path_coverage=coverage,
        components=components,
    )


def main() -> int:
    audit = run_audit()
    out_dir = ROOT / "DevAge" / "analytics"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "MERGEPROOF_KIO_AUDIT.json"

    data = {
        "infra_score": audit.infra_score,
        "execution_score": audit.execution_score,
        "notimpl_count": audit.notimpl_count,
        "py_file_count": audit.py_file_count,
        "critical_path_coverage": audit.critical_path_coverage,
        "components": [asdict(c) for c in audit.components],
    }

    out_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    print("MergeProof KIO Audit")
    print("=" * 60)
    print(f"Infra score:      {audit.infra_score:.2f}")
    print(f"Execution score:  {audit.execution_score:.2f}")
    print(f"NotImplemented:   {audit.notimpl_count} across {audit.py_file_count} .py files")
    print(f"Critical coverage: {audit.critical_path_coverage:.2f} ({len(audit.components[0].notes.split()[0].split('/')[0])} files)")

    print()
    print(f"JSON written to: {out_path}")
    
    # Exit code: 0 if infra_score >= 0.5, 1 otherwise
    return 0 if audit.infra_score >= 0.5 else 1


if __name__ == "__main__":
    sys.exit(main())

