"""
ElevenLabs TTS integration (optional, via HTTP API).

Usage:
- Set env ELEVENLABS_API_KEY and provide a voice_id (env ELEVENLABS_VOICE_ID or config/CLI).
- Call synthesize_elevenlabs(text, outdir, filename, voice_id, ...)

Notes:
- Avoids external dependencies by using urllib.
- Falls back to placeholder audio at call sites on exception.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def synthesize_elevenlabs(
    text: str,
    outdir: str,
    filename: str = "episode.wav",
    *,
    api_key: Optional[str] = None,
    voice_id: Optional[str] = None,
    model_id: Optional[str] = None,
    output_format: str = "wav",
) -> Tuple[str, int]:
    """Synthesize TTS via ElevenLabs and save to file. Returns (path, size).

    output_format: 'wav' or ElevenLabs formats (e.g., 'mp3_44100_128').
    """
    if not api_key:
        api_key = os.getenv("ELEVENLABS_API_KEY")
    if not api_key:
        raise RuntimeError("ELEVENLABS_API_KEY not set")

    if not voice_id:
        voice_id = os.getenv("ELEVENLABS_VOICE_ID")
    # Support voice name resolution via env when ID absent
    if not voice_id:
        voice_name = os.getenv("ELEVENLABS_VOICE_NAME")
        if voice_name:
            voice_id = resolve_elevenlabs_voice_id_by_name(voice_name, api_key)
    if not voice_id:
        raise RuntimeError(
            "voice_id required for ElevenLabs TTS (set ELEVENLABS_VOICE_ID or ELEVENLABS_VOICE_NAME)"
        )

    p = Path(outdir)
    p.mkdir(parents=True, exist_ok=True)
    path = p / filename

    # Stream endpoint supports setting output_format via querystring
    # Docs: https://api.elevenlabs.io/docs#/text-to-speech
    base = "https://api.elevenlabs.io/v1/text-to-speech/"
    url = f"{base}{voice_id}/stream"
    qs = []
    if output_format:
        qs.append(("output_format", output_format))
    if model_id:
        qs.append(("model_id", model_id))
    if qs:
        params = "&".join(f"{k}={urllib.parse.quote(str(v))}" for k, v in qs)
        url = f"{url}?{params}"

    payload = {"text": text or ""}
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("xi-api-key", api_key)
    # Accept any audio; server respects output_format
    req.add_header("accept", "*/*")
    req.add_header("content-type", "application/json")

    # Simple retry with backoff
    last_err: Optional[Exception] = None
    for i in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp, open(path, "wb") as f:
                while True:
                    chunk = resp.read(8192)
                    if not chunk:
                        break
                    f.write(chunk)
            size = path.stat().st_size
            if size <= 0:
                raise RuntimeError("Empty audio from ElevenLabs")
            return str(path), int(size)
        except urllib.error.HTTPError as e:
            last_err = RuntimeError(f"ElevenLabs HTTP error: {e.code} {e.reason}")
        except Exception as e:
            last_err = RuntimeError(f"ElevenLabs synthesis failed: {e}")
        time.sleep(1.5 * (i + 1))
    if last_err is not None:
        raise last_err


def list_elevenlabs_voices(api_key: Optional[str] = None) -> List[Dict[str, Any]]:
    """List available ElevenLabs voices for the authenticated account.

    Returns a list of dicts with at least id and name.
    """
    if not api_key:
        api_key = os.getenv("ELEVENLABS_API_KEY")
    if not api_key:
        raise RuntimeError("ELEVENLABS_API_KEY not set")

    url = "https://api.elevenlabs.io/v1/voices"
    req = urllib.request.Request(url, method="GET")
    req.add_header("xi-api-key", api_key)
    req.add_header("accept", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            voices = data.get("voices", [])
            # Normalize keys: id, name
            out: List[Dict[str, Any]] = []
            for v in voices:
                out.append(
                    {
                        "id": v.get("voice_id") or v.get("id"),
                        "name": v.get("name"),
                        "labels": v.get("labels", {}),
                    }
                )
            return out
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"ElevenLabs HTTP error: {e.code} {e.reason}")
    except Exception as e:
        raise RuntimeError(f"ElevenLabs voices fetch failed: {e}")


def resolve_elevenlabs_voice_id_by_name(
    name: str, api_key: Optional[str] = None
) -> Optional[str]:
    """Resolve a voice ID by exact or case-insensitive name match."""
    if not name:
        return None
    voices = list_elevenlabs_voices(api_key)
    # Exact match first
    for v in voices:
        if str(v.get("name") or "") == name:
            return str(v.get("id"))
    # Case-insensitive match
    low = name.lower()
    for v in voices:
        if str(v.get("name") or "").lower() == low:
            return str(v.get("id"))
    # Prefix match
    for v in voices:
        if str(v.get("name") or "").lower().startswith(low):
            return str(v.get("id"))
    return None
