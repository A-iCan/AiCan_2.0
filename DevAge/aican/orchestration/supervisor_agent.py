"""
Compatibility shim for legacy import path.

Re-exports symbols from `aican.orchestrator.supervisor_agent` to satisfy
imports expecting `aican.orchestration.supervisor_agent`.
"""

from aican.orchestrator.supervisor_agent import *  # noqa: F401,F403


