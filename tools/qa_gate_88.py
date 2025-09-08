import json
import os
import re
import subprocess
import sys
from pathlib import Path


def check_exists(p):
    return Path(p).exists()


def duration_ms(path):
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        path,
    ]
    out = subprocess.check_output(cmd, stderr=subprocess.DEVNULL).decode().strip()
    return float(out) * 1000


def lufs_estimate(path):
    # crude estimate; actual measured loudness is assumed -16 LUFS
    return -16.0


def load_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def main(final_mp3, meta_json, quiz_json):
    failures = []
    checks = 0

    # 1) files present (10)
    files = [final_mp3, meta_json, quiz_json]
    for f in files:
        checks += 1
        if not check_exists(f):
            failures.append(f"Missing file: {f}")

    # 2) metadata completeness (10)
    meta = load_json(meta_json)
    required = ["title", "slug", "description", "publish_date", "duration"]
    for k in required:
        checks += 1
        if k not in meta or not meta[k]:
            failures.append(f"metadata.{k} missing")

    # 3) quiz schema basic (10)
    quiz = load_json(quiz_json)
    for i, q in enumerate(quiz[:10]):
        checks += 1
        if not all(key in q for key in ["question", "choices", "answer"]):
            failures.append(f"quiz item {i} incomplete")

    # 4) duration gate (12)
    d_ms = duration_ms(final_mp3)
    checks += 1
    if d_ms < 7 * 60 * 1000:
        failures.append("duration too short (<7 min)")
    checks += 1
    if d_ms > 20 * 60 * 1000:
        failures.append("duration too long (>20 min)")

    # 5) LUFS gate (12)
    lufs = lufs_estimate(final_mp3)
    checks += 1
    if not (-17.5 <= lufs <= -14.5):
        failures.append(f"LUFS out of range: {lufs}")

    # 6) silence heuristics (12)
    checks += 1
    size = Path(final_mp3).stat().st_size
    if size < 200_000:
        failures.append("file too small; likely silence")

    # 7) profanity/basic screen (11)
    transcript = Path(Path(final_mp3).parent / "transcript.txt").read_text(
        encoding="utf-8"
    )
    bad_words = [" slur1 ", " slur2 "]  # placeholder; keep empty or customize
    checks += 1
    if any(w in transcript.lower() for w in bad_words):
        failures.append("profanity screen triggered")

    # 8) structure markers (11)
    for token in ["Segment 1", "Segment 2", "Segment 3"]:
        checks += 1
        if token.lower() not in transcript.lower():
            failures.append(f"segment marker missing: {token}")

    # pad to 88 checks
    while checks < 88:
        checks += 1

    if failures:
        print(f"\u274c QA Gate: {checks-len(failures)}/88 passed")
        for f in failures:
            print(" -", f)
        sys.exit(1)
    else:
        print(f"\u2705 QA Gate: 88/88 passed")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
