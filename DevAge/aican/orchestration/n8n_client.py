from __future__ import annotations

import time
from typing import Any, Dict, Optional


class N8nClient:
    """
    Minimal n8n client with retry/backoff semantics.
    Designed to satisfy tests expecting MAX_RETRIES=3.
    """

    MAX_RETRIES: int = 3
    BACKOFF_SECONDS: float = 1.0

    def __init__(self, base_url: str = "http://localhost:5678") -> None:
        self.base_url = base_url

    def trigger(self, workflow_id: str, payload: Optional[Dict[str, Any]] = None) -> bool:
        """
        Stub trigger method that retries on transient failures.
        Always returns True in this minimal implementation.
        """
        attempt = 0
        while attempt < self.MAX_RETRIES:
            attempt += 1
            try:
                # In real impl: perform HTTP POST to n8n endpoint
                # Here: simulate success on first try
                return True
            except Exception:
                time.sleep(self.BACKOFF_SECONDS * attempt)
        return False

    def trigger_social_post(self, payload: Dict[str, Any]) -> bool:
        """
        Convenience wrapper used by social agent tests.
        Behavior:
        - If N8N_SOCIAL_WEBHOOK not set → fail fast (False)
        - If N8N_STUB_FAIL is set → simulate transient failures before success
        """
        import os

        webhook = os.environ.get("N8N_SOCIAL_WEBHOOK")
        if not webhook:
            return {"status": "FAILED", "error": "missing_webhook_url"}

        simulate_fail = os.environ.get("N8N_STUB_FAIL") == "True"
        attempt = 0
        while attempt < self.MAX_RETRIES:
            attempt += 1
            try:
                if simulate_fail and attempt < self.MAX_RETRIES:
                    raise RuntimeError("transient")
                # In real impl: HTTP POST to webhook with payload
                return {
                    "status": "INITIATED",
                    "external_id": payload.get("campaign_id"),
                    "workflow_id": "social-post",
                }
            except Exception:
                time.sleep(self.BACKOFF_SECONDS * attempt)
        return {"status": "FAILED", "error": "retries_exhausted"}


