#!/usr/bin/env python3
"""
scripts/pilot_generate_episode.py

Orchestrates a pilot episode creation pipeline:
- Optionally drafts a script via LLMClient (dry-run mode will create a static script)
- Creates TTS (Google) if configured
- Normalizes audio with ffmpeg (if available)
- Constructs podcast episode JSON and optionally calls producer publish dry-run
- Generates OfferSlot via MergeProof adapter

Usage:
  python scripts/pilot_generate_episode.py --topic "44:1 Email ROI" --dry-run
"""

import os
import argparse
import json
import logging
from pathlib import Path
import sys

logger = logging.getLogger("pilot")
logging.basicConfig(level=logging.INFO)

# Local imports
from aican.autonomy.llm_client import get_llm_client, LLMRequest
from aican.monetization.mergeproof_adapter import MergeProofToMonetizationAdapter
from aican.tts.google_tts import synthesize_text_to_file

def generate_script_via_llm(topic: str, dry_run: bool = True) -> str:
    if dry_run:
        return f"Welcome to the pilot on {topic}. This is a dry-run script. Replace with human-edited content."
    client = get_llm_client()
    req = LLMRequest(prompt=f"Draft a 20-25 minute podcast script about: {topic}", max_tokens=2000)
    resp = client.request(req)
    return resp.text

def ensure_dir(p):
    Path(p).parent.mkdir(parents=True, exist_ok=True)

def normalize_audio(file_path: str) -> str:
    # We use ffmpeg loudnorm as implemented in google_tts wrapper (called inside)
    # This function is a small wrapper to verify file exists
    if not Path(file_path).exists():
        raise FileNotFoundError(file_path)
    return file_path

def publish_dry_run_publish_endpoint(episode_obj: dict):
    import requests
    url = os.getenv("PRODUCER_PUBLISH_URL", "http://localhost:3000/api/publish/transistor")
    try:
        resp = requests.post(url, json={"episode": episode_obj, "dryRun": True}, timeout=10)
        logger.info("Publish dry-run response: %s %s", resp.status_code, resp.text[:200])
    except Exception as e:
        logger.warning("Publish dry-run failed: %s", e)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--topic", required=True)
    parser.add_argument("--dry-run", action="store_true", default=False)
    parser.add_argument("--voice", default="en-US-Wavenet-D")
    parser.add_argument("--output-dir", default="podcast_feed/audio")
    args = parser.parse_args()

    script = generate_script_via_llm(args.topic, dry_run=args.dry_run)
    episode_id = f"pilot-{args.topic.lower().replace(' ','-')}"
    episode_meta = {
        "title": f"Pilot: {args.topic}",
        "description": f"Pilot episode for {args.topic}",
        "content_id": episode_id,
        "language": "en-US",
    }

    audio_out = Path(args.output_dir) / f"{episode_id}.mp3"
    ensure_dir(audio_out)
    try:
        if args.dry_run:
            # write a placeholder file
            with open(audio_out, "wb") as fh:
                fh.write(b"")
            logger.info("Dry-run: placeholder audio created at %s", audio_out)
        else:
            # Synthesize via Google TTS and normalize
            synthesize_text_to_file(script, str(audio_out), voice_name=args.voice)
            normalize_audio(str(audio_out))
            logger.info("Audio synthesized and normalized at %s", audio_out)
    except Exception as e:
        logger.error("Audio creation failed: %s", e)

    episode_meta["audio_url"] = f"https://cdn.example.com/{audio_out.name}" if args.dry_run else f"/podcast_feed/audio/{audio_out.name}"

    # Create offer via MergeProof adapter
    # Note: OfferSlotEngine stub in src/aican/monetization/offer_slots.py will be used
    adapter = MergeProofToMonetizationAdapter()
    engagement_result = {
        "repo_url": "https://github.com/org/repo",
        "lighthouse_delta": {"performance": 12, "accessibility": 3},
        "case_study_mentioned": True,
        "engagement_id": f"pilot_{episode_id}"
    }
    monetization = adapter.process_engagement(engagement_result)
    episode_meta["offer_id"] = monetization["offer_config"]["slot_id"]

    # Build episode JSON and write
    episodes_dir = Path("podcast/episodes")
    episodes_dir.mkdir(parents=True, exist_ok=True)
    episode_file = episodes_dir / f"{episode_id}.json"
    with open(episode_file, "w", encoding="utf8") as fh:
        json.dump({**episode_meta, "script": script}, fh, indent=2)
    logger.info("Episode JSON written to %s", episode_file)

    # Call producer publish dry-run
    publish_dry_run_publish_endpoint({**episode_meta, "script": script})

    logger.info("Pilot orchestration completed. Offer: %s", monetization["offer_summary"])

if __name__ == "__main__":
    main()
