"""
Configuration for MergeProof SaaS API.

For v0 we keep this deliberately small. Later you can add DB URLs, queues, etc.
"""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Optional

try:
    from pydantic import BaseSettings, AnyHttpUrl
except ImportError:
    # Fallback for environments without pydantic
    from dataclasses import dataclass
    from typing import Any

    @dataclass
    class BaseSettings:
        pass

    AnyHttpUrl = Any


class MergeProofSaasSettings(BaseSettings):
    """
    Settings for the MergeProof SaaS API.

    For v0 we keep this deliberately small. Later you can add DB URLs, queues, etc.
    """

    api_key: str = os.getenv("MERGEPROOF_SAAS_API_KEY", "dev-mergeproof-key")
    # For multi-tenant later; for now, env-based single-tenant is fine.
    environment: str = os.getenv("MERGEPROOF_SAAS_ENV", "dev")
    public_base_url: Optional[AnyHttpUrl] = None

    class Config:
        env_prefix = "MERGEPROOF_SAAS_"


@lru_cache(maxsize=1)
def get_settings() -> MergeProofSaasSettings:
    return MergeProofSaasSettings()

