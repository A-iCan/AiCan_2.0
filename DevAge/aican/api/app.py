"""
DEPRECATED: This API module has been deprecated in favor of the canonical API.

DO NOT add new routes here. This file serves only as a thin shim for backward compatibility.

USE: aican.api:app (canonical, production-ready API at /home/user/AiCan_2.0/aican/api.py)

This module will be removed in a future release. All new development should use the canonical API.

Migration Status: DEPRECATED as of 2025-11-17
Removal Target: 2025-12-01
"""

from __future__ import annotations

# Re-export the canonical API for backward compatibility
# This allows existing code that imports from DevAge/aican/api/app.py to continue working
# while we transition to the canonical aican.api module
try:
    from aican.api import app
    __all__ = ["app"]
except ImportError:
    # Fallback: if canonical API cannot be imported, provide minimal stub
    from fastapi import FastAPI
    app = FastAPI(
        title="AiCan API (Deprecated Shim)",
        version="0.0.0-deprecated",
        description="This API endpoint is deprecated. Please use the canonical aican.api module."
    )

    @app.get("/health")
    def health():
        return {
            "status": "deprecated",
            "message": "This API is deprecated. Use canonical aican.api module.",
            "canonical_module": "aican.api:app"
        }
