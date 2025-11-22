# aican/mergeproof/auth_stub.py

"""
Minimal auth stub for pilot SaaS.

For pilot use, this implements simple API key validation.
Production systems should use proper OAuth/JWT.
"""

from __future__ import annotations

import os
from typing import Optional


def validate_api_key(api_key: Optional[str]) -> tuple[bool, Optional[str]]:
    """
    Validate an API key.

    For pilot: checks against MERGEPROOF_API_KEY env var.
    Returns (is_valid, error_message).
    """
    if not api_key:
        return False, "API key required"

    expected_key = os.getenv("MERGEPROOF_API_KEY")
    if not expected_key:
        # If no key set, allow any key for development
        return True, None

    if api_key != expected_key:
        return False, "Invalid API key"

    return True, None


def require_api_key(api_key: Optional[str]) -> None:
    """
    Require valid API key, raise ValueError if invalid.

    For use in API handlers.
    """
    is_valid, error = validate_api_key(api_key)
    if not is_valid:
        raise ValueError(error or "API key required")

