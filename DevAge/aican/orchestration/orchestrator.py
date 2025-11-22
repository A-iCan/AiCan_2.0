"""
Compatibility shim for legacy import path.

Re-exports symbols from `aican.orchestrator.orchestrator` to satisfy
imports expecting `aican.orchestration.orchestrator`.
"""

from aican.orchestrator.orchestrator import *  # noqa: F401,F403


