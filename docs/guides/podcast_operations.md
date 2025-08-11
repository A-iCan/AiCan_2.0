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
  - Override enclosure base per run: add `--public-base-url https://cdn.example.com/podcast`
  - TTS tuning flags (local): `--voice en_US --rate 170`
  - ElevenLabs provider: `--tts --tts-provider elevenlabs --eleven-voice-id <VOICE_ID>` or `--eleven-voice-name "<VOICE_NAME>"`

Outputs
- `podcast_feed/feed.xml`: RSS 2.0 with `<enclosure>`.
- `podcast_feed/feed.json`: JSON Feed with optional `attachments`.
- `podcast_feed/audio/`: episode audio files.

Configuration
- File: `configs/aios_workflow_config.yaml`
  - `agents.podcast.enabled: true`
  - `agents.podcast.feed.persist: true`
  - `agents.podcast.feed.output_dir: "podcast_feed"`
  - `agents.podcast.feed.public_base_url: "https://aican.ai/podcast"` (controls enclosure URL base)
  - `agents.podcast.feed.audio.enabled: true`
  - `agents.podcast.feed.audio.duration_seconds: 3`
  - `agents.podcast.feed.audio.subdir: "audio"`
  - `agents.podcast.feed.audio.tts.enabled: true` (default on)
  - `agents.podcast.feed.audio.tts.provider: local | elevenlabs`
  - Local TTS options: `voice`, `rate`
  - ElevenLabs options: `voice_id`, `voice_name`, `model_id`, `format` (e.g., `wav`)

TTS Notes
- Local TTS uses `pyttsx3` when installed; otherwise falls back to silence.
- To enable TTS: `pip install pyttsx3` and set `audio.tts.enabled: true`, or pass `--tts` to the CLI.
- ElevenLabs: set `ELEVENLABS_API_KEY` (required), and either `ELEVENLABS_VOICE_ID` or `ELEVENLABS_VOICE_NAME` (or pass via CLI/config), optional `ELEVENLABS_MODEL_ID`.
- Orchestrator env overrides: `PODCAST_TTS_VOICE`, `PODCAST_TTS_RATE`, `PODCAST_PUBLIC_BASE_URL`, `ELEVENLABS_VOICE_ID`, `ELEVENLABS_MODEL_ID`.

Tips
- Feeds append to existing `feed.json` automatically; RSS is rebuilt from accumulated items.
- Replace placeholder audio with production TTS/CDN by swapping URL base and generator.
 - Optional integration test: set `ELEVENLABS_INTEGRATION_TEST=1` and `ELEVENLABS_API_KEY` to run `aican/testing/test_tts_elevenlabs_integration.py`.
