import base64
import json
import os
import re
import sys
import time
from pathlib import Path

import requests

SAGE_TAG = "SAGE:"
PLAY_TAG = "PLAYFUL:"
MAX_CHARS = 1800  # keep chunks small for expressive prosody


def chunk_text(text, max_len=MAX_CHARS):
    parts, buf = [], []
    count = 0
    for ln in text.splitlines():
        if not ln.strip():
            continue
        if count + len(ln) + 1 > max_len:
            parts.append("\n".join(buf))
            buf, count = [], 0
        buf.append(ln)
        count += len(ln) + 1
    if buf:
        parts.append("\n".join(buf))
    return parts


def synth(voice_id, text, out_path, api_key):
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    headers = {
        "xi-api-key": api_key,
        "accept": "audio/mpeg",
        "content-type": "application/json",
    }
    payload = {
        "text": text,
        "model_id": "eleven_monolingual_v1",
        "voice_settings": {"stability": 0.35, "similarity_boost": 0.8, "style": 0.05},
    }
    r = requests.post(url, headers=headers, json=payload, timeout=120)
    r.raise_for_status()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(r.content)


def main(script_md, out_dir):
    api = os.environ["ELEVENLABS_API_KEY"]
    sage = os.environ["ELEVENLABS_SAGE_VOICE_ID"]
    play = os.environ["ELEVENLABS_PLAYFUL_VOICE_ID"]

    text = Path(script_md).read_text(encoding="utf-8")
    # Extract speaker lines
    sage_lines, play_lines = [], []
    for ln in text.splitlines():
        if ln.startswith(SAGE_TAG):
            sage_lines.append(ln.replace(SAGE_TAG, "", 1).strip())
        elif ln.startswith(PLAY_TAG):
            play_lines.append(ln.replace(PLAY_TAG, "", 1).strip())

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    # SAGE
    idx = 1
    for chunk in chunk_text("\n".join(sage_lines)):
        synth(sage, chunk, out / f"sage_{idx:02d}.mp3", api)
        idx += 1
        time.sleep(0.3)

    # PLAYFUL
    idx = 1
    for chunk in chunk_text("\n".join(play_lines)):
        synth(play, chunk, out / f"playful_{idx:02d}.mp3", api)
        idx += 1
        time.sleep(0.3)


if __name__ == "__main__":
    script_md = sys.argv[1]
    out_dir = sys.argv[2]
    main(script_md, out_dir)
