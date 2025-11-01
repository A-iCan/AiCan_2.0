#!/usr/bin/env python3
"""
Redis-based replay store for Bridge verifier.
Env:
  REDIS_URL=redis://localhost:6379/0
  VERIFY_REPLAY_TTL_S=3600
"""
from __future__ import annotations

import base64
import hashlib
import os
import time
from typing import Optional

import redis  # pip install redis

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
REPLAY_TTL_S = int(os.getenv("VERIFY_REPLAY_TTL_S", "3600"))


def _client() -> "redis.Redis":
    return redis.from_url(REDIS_URL, decode_responses=True)


def _hex_sig(sig_value: str, fmt: str) -> str:
    if fmt == "b64":
        return base64.b64decode(sig_value).hex()
    return sig_value.lower()


def seen(correlation_id: Optional[str], signature_value: str, fmt: str) -> bool:
    r = _client()
    sig_hex = _hex_sig(signature_value, fmt)
    key = f"bridge:seen:{correlation_id or 'none'}:{sig_hex}"
    return r.exists(key) == 1


def record(correlation_id: Optional[str], signature_value: str, fmt: str) -> None:
    r = _client()
    sig_hex = _hex_sig(signature_value, fmt)
    key = f"bridge:seen:{correlation_id or 'none'}:{sig_hex}"
    r.set(key, int(time.time()), ex=REPLAY_TTL_S, nx=True)
