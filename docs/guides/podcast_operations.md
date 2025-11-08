AI Daily Podcast: Operations Guide

Overview
- Generate and publish podcast episodes with optional TTS audio.
- Builds both RSS (with enclosure) and JSON Feed (with attachments).

Quick Start
- Orchestrator run:
  - `cd AiCan_2.0 && PYTHONPATH=. python3 aican/workflows/aios_orchestrator.py --name "AiOS Dev" --description "AI Daily podcast on AI and healthcare"`
  - Outputs feed preview under `phase_results.execution.result.podcast` and persists to `podcast_feed/` when enabled.
- CLI run:
  - `cd AiCan_2.0 && PYTHONPATH=. python3 -m aican.tools.podcast_cli --topic "AI in radiology" --persist --audio`
  - Use TTS if available: add `--tts`.

Outputs
- `podcast_feed/feed.xml`: RSS 2.0 with `<enclosure>`.
- `podcast_feed/feed.json`: JSON Feed with optional `attachments`.
- `podcast_feed/audio/`: episode audio files.

Configuration
- File: `configs/aios_workflow_config.yaml`
  - `agents.podcast.enabled: true`
  - `agents.podcast.feed.persist: true`
  - `agents.podcast.feed.output_dir: "podcast_feed"`
  - `agents.podcast.feed.audio.enabled: true`
  - `agents.podcast.feed.audio.duration_seconds: 3`
  - `agents.podcast.feed.audio.subdir: "audio"`
  - `agents.podcast.feed.audio.tts.enabled: false` (enable to synthesize from script)
  - Optional: `voice`, `rate` for TTS when supported.

TTS Notes
- Local TTS uses `pyttsx3` when installed; otherwise falls back to silence.
- To enable TTS: `pip install pyttsx3` and set `audio.tts.enabled: true`, or pass `--tts` to the CLI.

Tips
- Feeds append to existing `feed.json` automatically; RSS is rebuilt from accumulated items.
- Replace placeholder audio with production TTS/CDN by swapping URL base and generator.

