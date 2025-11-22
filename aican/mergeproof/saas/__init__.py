"""
MergeProof SaaS - Hosted API for CI test-hardening evaluation.

Core features:
- Single-tenant v0 (multi-tenant ready for v1)
- SQLite persistence for tenant records
- API key authentication
- Webhook support for GitHub Actions
- Structured evaluation results

Usage:
  from aican.mergeproof.saas import create_app
  app = create_app()
  # uvicorn aican.mergeproof.saas:app --host 0.0.0.0 --port 8000
"""

from .app import create_app

__all__ = ["create_app"]
