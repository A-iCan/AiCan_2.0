import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import requests
from pydub import AudioSegment

TARGET_LUFS = -16.0


def download(url, path):
    r = requests.get(url, timeout=60)
    r.raise_for_status()
    Path(path).write_bytes(r.content)


def loudnorm(in_file, out_file, target=TARGET_LUFS):
    # EBU R128
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        in_file,
        "-filter:a",
        f"loudnorm=I={target}:TP=-1.5:LRA=11",
        "-c:a",
        "mp3",
        "-b:a",
        "192k",
        out_file,
    ]
    subprocess.run(
        cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )


def main(ep_dir, build_dir):
    ep = Path(ep_dir)
    bld = Path(build_dir)
    bld.mkdir(parents=True, exist_ok=True)
    seg_dir = ep / ".build" / "segments"

    # Gather speaker segments
    sage = sum(
        [AudioSegment.from_mp3(p) for p in sorted(seg_dir.glob("sage_*.mp3"))],
        AudioSegment.silent(200),
    )
    playful = sum(
        [AudioSegment.from_mp3(p) for p in sorted(seg_dir.glob("playful_*.mp3"))],
        AudioSegment.silent(200),
    )

    # Simple weave (alternating): sage first then playful; for real shows you’ll align by timestamps or markers
    combined = AudioSegment.silent(300)
    for a, b in ((sage, playful),):
        combined += a + AudioSegment.silent(150) + b

    # Intro/outro music (optional secrets)
    intro = os.environ.get("INTRO_MUSIC_URL")
    outro = os.environ.get("OUTRO_MUSIC_URL")

    if intro:
        intro_path = bld / "intro.mp3"
        download(intro, intro_path)
        intro_seg = AudioSegment.from_mp3(intro_path) - 20  # base level
        # duck intro under first 10s dialogue
        intro_len = min(len(intro_seg), 10000)
        bed = intro_seg[:intro_len] - 6
        combined = bed.overlay(combined[:intro_len]) + combined[intro_len:]

    if outro:
        outro_path = bld / "outro.mp3"
        download(outro, outro_path)
        outro_seg = AudioSegment.from_mp3(outro_path) - 18
        combined = combined + outro_seg[:6000]

    tmp = bld / "tmp_pre_norm.mp3"
    combined.export(tmp, format="mp3", bitrate="192k")

    final = bld / "final.mp3"
    loudnorm(str(tmp), str(final))

    # teaser 30s
    teaser = bld / "teaser_30s.mp3"
    AudioSegment.from_mp3(final)[:30000].export(teaser, format="mp3", bitrate="192k")

    # rudimentary transcript via script text (swap with Whisper if you want STT)
    script = (ep / "episode1_script.md").read_text(encoding="utf-8")
    (bld / "transcript.txt").write_text(script, encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
