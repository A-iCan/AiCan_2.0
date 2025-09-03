"""
Podcast audio utilities for AI Daily:
- generate_placeholder_wav: short silence suitable for RSS enclosure (no deps)
- generate_tts_wav: optional text-to-speech to WAV if local engine available

Both return (path, byte_size). TTS falls back to placeholder on failure.
"""

from __future__ import annotations

from typing import Tuple, Optional
from pathlib import Path
import wave
import struct
import os


def _have_pyttsx3() -> bool:
    try:
        import pyttsx3  # noqa: F401

        return True
    except Exception:
        return False


def generate_placeholder_wav(
    outdir: str,
    filename: str = "episode.wav",
    duration_seconds: int = 3,
    sample_rate: int = 16000,
) -> Tuple[str, int]:
    """Generate a mono 16-bit PCM WAV of silence.

    Returns (path, byte_size).
    """
    p = Path(outdir)
    p.mkdir(parents=True, exist_ok=True)
    path = p / filename

    n_channels = 1
    sampwidth = 2  # 16-bit
    n_frames = int(duration_seconds * sample_rate)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(n_channels)
        w.setsampwidth(sampwidth)
        w.setframerate(sample_rate)
        silence_frame = struct.pack("<h", 0)
        w.writeframes(silence_frame * n_frames)

    size = path.stat().st_size
    return str(path), int(size)


def generate_tts_wav(
    text: str,
    outdir: str,
    filename: str = "episode.wav",
    *,
    voice: Optional[str] = None,
    rate: Optional[int] = None,
    sample_rate: int = 16000,
) -> Tuple[str, int]:
    """Generate a WAV file using local TTS if available; fallback to silence.

    Implementation prefers pyttsx3 when installed, otherwise falls back to
    generate_placeholder_wav to keep behavior deterministic/offline.
    """
    # Ensure directory exists
    p = Path(outdir)
    p.mkdir(parents=True, exist_ok=True)
    wav_path = str(p / filename)

    if _have_pyttsx3():
        try:
            import pyttsx3

            engine = pyttsx3.init()
            if rate is not None:
                try:
                    engine.setProperty("rate", int(rate))
                except Exception:
                    pass
            if voice is not None:
                try:
                    # Attempt to find a matching voice id/name
                    vid = None
                    for v in engine.getProperty("voices") or []:
                        if voice.lower() in (
                            str(v.id).lower(),
                            str(getattr(v, "name", "")).lower(),
                        ):
                            vid = v.id
                            break
                    if vid:
                        engine.setProperty("voice", vid)
                except Exception:
                    pass
            # Save to file then synthesize
            engine.save_to_file(text or "", wav_path)
            engine.runAndWait()
            # Validate file and return
            size = Path(wav_path).stat().st_size
            if size > 0:
                return wav_path, int(size)
        except Exception:
            # Fall through to placeholder
            pass

    # Fallback to placeholder if TTS unavailable or failed
    return generate_placeholder_wav(
        outdir, filename=filename, duration_seconds=3, sample_rate=sample_rate
    )
