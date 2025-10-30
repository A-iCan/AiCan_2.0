#!/usr/bin/env python3
"""
Podcast CLI: generate an AI Daily healthcare episode and optional feed.

Usage examples:
  PYTHONPATH=. python3 -m aican.tools.podcast_cli --topic "AI in radiology" --persist --outdir podcast_feed
  PYTHONPATH=. python3 -m aican.tools.podcast_cli --topic "AI and healthcare"
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from aican.agents.podcast_production_agent import PodcastProductionAgent, ProductionConfig
from aican.communication.podcast_audio import generate_placeholder_wav, generate_tts_wav
from aican.communication.podcast_feed import (
    build_json_feed,
    build_rss_feed,
    episode_from_artifact,
    json_items_to_episodes,
    load_existing_json_items,
    persist_feed,
)
from aican.state.models import create_initial_state


def _load_existing_items(outdir: Path) -> List[Dict[str, Any]]:
    return load_existing_json_items(str(outdir))


def generate_podcast(
    topic: str,
    persist: bool = False,
    outdir: str = "podcast_feed",
    episode_number: Optional[int] = None,
    audio: bool = False,
    tts: bool = False,
    elevenlabs: bool = False,
    elevenlabs_api_key: Optional[str] = None,
    voice_id: Optional[str] = None,
    artwork: bool = False,
    submission_guide: bool = False,
    feed_url: Optional[str] = None,
    contact_email: Optional[str] = None,
    target_lufs: float = -16.0,
) -> Dict[str, Any]:
    state = create_initial_state("wf_podcast_cli", f"Produce AI Daily podcast: {topic}")
    params: Dict[str, Any] = {"topic": topic}
    out_path = Path(outdir)

    # If no number provided and we will persist, pick next number from existing items
    if episode_number is None and persist:
        existing_items = _load_existing_items(out_path)
        episode_number = len(existing_items) + 1 if existing_items is not None else 1
    if episode_number is not None:
        params["episode_number"] = int(episode_number)

    # Set up production configuration
    production_config = ProductionConfig(
        use_elevenlabs=elevenlabs,
        elevenlabs_api_key=elevenlabs_api_key,
        voice_id=voice_id,
        generate_audio=audio or elevenlabs,
        generate_artwork=artwork,
        output_directory=outdir,
        target_lufs=target_lufs,
        create_submission_guide=submission_guide,
        feed_url=feed_url,
        contact_email=contact_email,
    )

    params["production_config"] = production_config.__dict__

    state.setdefault("tasks", []).append(
        {
            "id": "task_podcast",
            "description": "produce ai daily episode",
            "params": params,
        }
    )

    agent = PodcastProductionAgent(production_config=production_config)
    # Synchronous-like execution of async agent since CLI is short-lived
    import asyncio

    asyncio.get_event_loop().run_until_complete(agent.initialize())
    res = asyncio.get_event_loop().run_until_complete(agent.run(state))

    artifact = res.get("artifact")
    episode = episode_from_artifact(artifact) if artifact else None

    feed_preview = None
    feed_files = None
    if episode is not None:
        feed_info = {
            "title": "AI Daily Podcast",
            "link": "https://aican.ai/podcast",
            "description": "AI and healthcare updates",
            "language": "en-US",
        }
        # Optional audio enclosure
        if audio:
            audio_dir = out_path / "audio"
            audio_dir.mkdir(parents=True, exist_ok=True)
            # Try TTS with script content when requested
            wav_fname = f"{episode.get('guid') or 'episode'}.wav"
            wav_path: str
            wav_size: int
            if tts and artifact:
                try:
                    content = artifact.get("content") or {}
                    script = content.get("script") or {}
                    sections = script.get("sections") or []
                    script_text = "\n\n".join(
                        str(s.get("text", "")) for s in sections if isinstance(s, dict)
                    )
                    wav_path, wav_size = generate_tts_wav(
                        script_text, str(audio_dir), filename=wav_fname
                    )
                except Exception:
                    wav_path, wav_size = generate_placeholder_wav(
                        str(audio_dir), filename=wav_fname
                    )
            else:
                wav_path, wav_size = generate_placeholder_wav(str(audio_dir), filename=wav_fname)
            # In a real deployment this would be a CDN URL
            episode["enclosure_url"] = f"https://aican.ai/podcast/audio/{Path(wav_path).name}"
            episode["enclosure_length"] = wav_size
            episode["enclosure_type"] = "audio/wav"
        rss_str = build_rss_feed([episode], feed_info)
        json_feed = build_json_feed([episode], feed_info)
        feed_preview = {
            "rss": rss_str[:5000],
            "json": {"title": json_feed.get("title"), "items": json_feed.get("items", [])[:1]},
        }

        if persist:
            out_path.mkdir(parents=True, exist_ok=True)
            # append to existing JSON feed items if present
            existing_items = _load_existing_items(out_path)
            new_item = {
                "id": episode.get("guid"),
                "url": episode.get("link"),
                "title": episode.get("title"),
                "content_text": episode.get("description", ""),
                "date_published": episode.get("pubDate") or datetime.utcnow().isoformat() + "Z",
            }
            # Include JSON Feed attachment if audio present
            if episode.get("enclosure_url") and episode.get("enclosure_length"):
                new_item["attachments"] = [
                    {
                        "url": episode["enclosure_url"],
                        "mime_type": episode.get("enclosure_type", "audio/wav"),
                        "size_in_bytes": int(episode["enclosure_length"]),
                    }
                ]
            all_items = existing_items + [new_item]
            # Build full JSON/RSS from accumulated items
            full_json = {
                "version": "https://jsonfeed.org/version/1",
                "title": feed_info["title"],
                "home_page_url": feed_info["link"],
                "description": feed_info["description"],
                "language": feed_info["language"],
                "items": all_items,
            }
            full_rss = build_rss_feed(json_items_to_episodes(all_items), feed_info)
            feed_files = {}
            rss_path, json_path = persist_feed(full_rss, full_json, str(out_path))
            feed_files = {"rss": rss_path, "json": json_path}

    return {
        "success": bool(res.get("success")),
        "episode_title": res.get("episode_title"),
        "episode_number": (
            (artifact.get("content") or {}).get("episode", {}).get("number") if artifact else None
        ),
        "segments": res.get("segments", []),
        "feed_preview": feed_preview,
        "feed_files": feed_files,
        "production_assets": res.get("production_assets", {}),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate AI Daily podcast episode with production capabilities"
    )
    parser.add_argument("--topic", default="AI and healthcare")
    parser.add_argument(
        "--persist", action="store_true", help="Persist feed files (feed.xml, feed.json)"
    )
    parser.add_argument("--outdir", default="podcast_feed")
    parser.add_argument(
        "--number",
        type=int,
        default=None,
        help="Episode number (auto if --persist and not provided)",
    )
    parser.add_argument(
        "--audio",
        action="store_true",
        help="Generate audio and include enclosure (placeholder when --tts not set)",
    )
    parser.add_argument("--tts", action="store_true", help="Use local TTS for audio if available")

    # New production arguments
    parser.add_argument(
        "--elevenlabs", action="store_true", help="Use ElevenLabs TTS for high-quality audio"
    )
    parser.add_argument(
        "--elevenlabs-api-key", help="ElevenLabs API key (or use ELEVENLABS_API_KEY env var)"
    )
    parser.add_argument("--voice-id", help="ElevenLabs voice ID (uses default if not provided)")
    parser.add_argument(
        "--artwork", action="store_true", help="Generate podcast cover art and episode thumbnails"
    )
    parser.add_argument(
        "--submission-guide", action="store_true", help="Create platform submission guide"
    )
    parser.add_argument("--feed-url", help="RSS feed URL for submission guide")
    parser.add_argument("--contact-email", help="Contact email for platform verification")
    parser.add_argument(
        "--target-lufs", type=float, default=-16.0, help="Target LUFS for audio normalization"
    )

    args = parser.parse_args()

    result = generate_podcast(
        args.topic,
        persist=args.persist,
        outdir=args.outdir,
        episode_number=args.number,
        audio=args.audio,
        tts=args.tts,
        elevenlabs=args.elevenlabs,
        elevenlabs_api_key=args.elevenlabs_api_key,
        voice_id=args.voice_id,
        artwork=args.artwork,
        submission_guide=args.submission_guide,
        feed_url=args.feed_url,
        contact_email=args.contact_email,
        target_lufs=args.target_lufs,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
