"""
[A]iCan Scientific Method Framework

Self-contained module for rapid experimentation with strict guardrails.
"""

from .framework import (
    EVModel,
    ExperimentManifest,
    ExperimentRun,
    GatePolicy,
    GateResult,
    ManifestMetrics,
    compute_ev,
    gate_experiment,
    load_manifest,
    log_experiment_run,
    prune_experiments,
    scan_experiments,
)

__all__ = [
    "EVModel",
    "ExperimentManifest",
    "ExperimentRun",
    "GatePolicy",
    "GateResult",
    "ManifestMetrics",
    "compute_ev",
    "gate_experiment",
    "load_manifest",
    "log_experiment_run",
    "prune_experiments",
    "scan_experiments",
]
