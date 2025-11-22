"""
MergeProof SaaS: HTTP API orchestration layer.

Hosted harness that accepts CI run data and returns gating decisions.
"""

from .app import get_app, app

__all__ = ["get_app", "app"]

