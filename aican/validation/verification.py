#!/usr/bin/env python3
"""
Lightweight verification utilities to reduce hallucination and drift.

No external deps; works with simulated results. Validation returns a report dict.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from urllib.parse import urlparse


def _collect_citations(obj: Any) -> List[str]:
    found: List[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "citations" and isinstance(v, list):
                found.extend([str(x) for x in v])
            else:
                found.extend(_collect_citations(v))
    elif isinstance(obj, list):
        for item in obj:
            found.extend(_collect_citations(item))
    return found


def verify_citations(result: Dict[str, Any], min_citations: int = 0) -> Dict[str, Any]:
    citations = _collect_citations(result)
    return {
        "citations_count": len(citations),
        "citations_ok": len(citations) >= min_citations,
        "sample": citations[:5],
    }


def validate_phase_schema(phase_result: Dict[str, Any]) -> Dict[str, Any]:
    required_keys = {
        "workflow_id",
        "phase",
        "status",
        "duration",
        "result",
        "performance_snapshot",
    }
    missing = [k for k in required_keys if k not in phase_result]
    return {
        "schema_ok": len(missing) == 0,
        "missing_keys": missing,
    }


def build_verification_report(
    phase_result: Dict[str, Any],
    min_citations: int = 0,
    allowed_domains: Optional[List[str]] = None,
) -> Dict[str, Any]:
    schema = validate_phase_schema(phase_result)
    citations = verify_citations(
        phase_result.get("result", {}), min_citations=min_citations
    )

    def is_valid_citation(c: str) -> bool:
        c = c.strip()
        if c.startswith(("http://", "https://", "file://", "aican://")):
            if c.startswith(("http://", "https://")) and allowed_domains:
                try:
                    netloc = urlparse(c).netloc.lower()
                    if netloc not in [d.lower() for d in allowed_domains]:
                        return False
                except Exception:
                    return False
            invalid_tokens = ["example.invalid", "fake", "notreal", "lorem"]
            return not any(tok in c.lower() for tok in invalid_tokens)
        if any(c.upper().startswith(p) for p in ("KB:", "DOC:", "ADR:")):
            return True
        return False

    all_cites = _collect_citations(phase_result.get("result", {}))
    fabricated = [c for c in all_cites if not is_valid_citation(c)]

    report = {
        "schema": schema,
        "citations": citations,
        "fabricated_links_detected": len(fabricated) > 0,
        "fabricated_samples": fabricated[:5],
        "ok": schema["schema_ok"]
        and citations["citations_ok"]
        and len(fabricated) == 0,
    }
    return report
