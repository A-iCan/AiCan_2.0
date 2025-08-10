"""
Podcast audio utilities: generate a placeholder WAV file for episodes.
No external deps; produces short silence suitable for RSS enclosure.
"""
from __future__ import annotations

from typing import Tuple
from pathlib import Path
import wave
import struct


def generate_placeholder_wav(outdir: str, filename: str = "episode.wav", duration_seconds: int = 3, sample_rate: int = 16000) -> Tuple[str, int]:
    """Generate a mono 16-bit PCM WAV of silence.

    Returns (path, byte_size).
    """
    p = Path(outdir)
    p.mkdir(parents=True, exist_ok=True)
    path = p / filename

    n_channels = 1
    sampwidth = 2  # 16-bit
    n_frames = int(duration_seconds * sample_rate)
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(n_channels)
        w.setsampwidth(sampwidth)
        w.setframerate(sample_rate)
        silence_frame = struct.pack('<h', 0)
        w.writeframes(silence_frame * n_frames)

    size = path.stat().st_size
    return str(path), int(size)

