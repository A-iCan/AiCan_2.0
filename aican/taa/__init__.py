"""
TAA (Triple Agent Assessment) Quality Gate Module

Implements production-grade quality gates for:
- Workflow latency validation
- Email delivery success rate validation
- Agent performance monitoring
- Statistical validation (H0M framework)

Part of Phase 2: Pytest Hardening & Quality Gates
"""

from aican.taa.quality_gate import QualityGate

__all__ = ["QualityGate"]
