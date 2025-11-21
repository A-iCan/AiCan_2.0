"""
PodcastProductionAgent

Produces a structured AI Daily podcast episode focused on AI and healthcare.
Enhanced with ElevenLabs TTS integration, LUFS normalization, and platform submission.
Works offline with deterministic outputs and verification-friendly citations.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional

from aican.agents.specialized import BaseSpecializedAgent
from aican.state.models import AiCanAgentState, Artifact, ArtifactType
from aican.communication.podcast_audio import (
    create_podcast_episode_audio,
    generate_elevenlabs_audio,
    normalize_audio_lufs,
    convert_to_mp3
)
from aican.communication.podcast_artwork import (
    create_podcast_cover_art,
    create_episode_thumbnail
)
from aican.communication.podcast_platforms import (
    create_platform_submission_guide,
    validate_feed_for_submission
)


@dataclass
class EpisodePlan:
    title: str
    topic: str
    segments: List[str]
    duration_minutes: int
    audience: str
    target_duration_seconds: int = 480  # 8 minutes


@dataclass
class ProductionConfig:
    use_elevenlabs: bool = False
    elevenlabs_api_key: Optional[str] = None
    voice_id: Optional[str] = None
    generate_audio: bool = False
    generate_artwork: bool = False
    output_directory: str = "podcast_output"
    target_lufs: float = -16.0
    create_submission_guide: bool = False
    feed_url: Optional[str] = None
    contact_email: Optional[str] = None


class PodcastProductionAgent(BaseSpecializedAgent):
    """Agent that assembles a complete podcast episode blueprint and script with production capabilities."""

    def __init__(self, agent_id: str = "podcast_production", llm_model: Any | None = None, 
                 production_config: Optional[ProductionConfig] = None):
        self.production_config = production_config or ProductionConfig()
        super().__init__(agent_id, llm_model)

    def _define_capabilities(self) -> Dict[str, float]:
        base_capabilities = {
            "topic_analysis": 0.90,
            "episode_outlining": 0.92,
            "script_writing": 0.90,
            "show_notes": 0.88,
            "guest_scouting": 0.70,  # suggestions only, no network
            "tts_stub": 0.60,
        }
        
        # Add production capabilities if configured
        if self.production_config.use_elevenlabs:
            base_capabilities["elevenlabs_tts"] = 0.85
        if self.production_config.generate_audio:
            base_capabilities["audio_production"] = 0.80
        if self.production_config.generate_artwork:
            base_capabilities["artwork_creation"] = 0.75
        if self.production_config.create_submission_guide:
            base_capabilities["platform_submission"] = 0.85
            
        return base_capabilities

    async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
        # Extract intent/topic from latest message or task
        initial_text = ""
        if state.get("messages"):
            initial = state["messages"][0]
            initial_text = str(initial.get("content", ""))

        task = (state.get("tasks") or [{}])[-1]
        params = task.get("params", {}) if isinstance(task, dict) else {}
        topic = params.get("topic") or "AI and healthcare"
        if not topic and initial_text:
            topic = "AI and healthcare"

        # Optional episode numbering can be provided via task params
        ep_number: Optional[int] = None
        try:
            raw_num = params.get("episode_number")
            if isinstance(raw_num, int) and raw_num > 0:
                ep_number = raw_num
        except Exception:
            ep_number = None

        # Update production config from task params
        if params.get("production_config"):
            self._update_production_config(params["production_config"])

        plan = self._build_episode_plan(topic)
        research = self._build_research_summary(topic)
        outline = self._build_outline(plan)
        script, references = self._build_script(plan, research)
        show_notes = self._build_show_notes(plan, research, references)

        content: Dict[str, Any] = {
            "episode": {
                "title": plan.title,
                "topic": plan.topic,
                "number": ep_number,
                "segments": plan.segments,
                "duration_minutes": plan.duration_minutes,
                "target_duration_seconds": plan.target_duration_seconds,
                "audience": plan.audience,
            },
            "research": research,
            "outline": outline,
            "script": script,
            "show_notes": show_notes,
            # Keep citations verification-friendly: approved domains or internal IDs
            "citations": references,
        }

        # Generate production assets if configured
        production_assets = {}
        if self.production_config.generate_audio or self.production_config.generate_artwork:
            production_assets = await self._generate_production_assets(content, ep_number)
            content["production_assets"] = production_assets

        artifact = Artifact(
            id=f"podcast_episode_{datetime.now().timestamp()}",
            type=ArtifactType.DOCUMENTATION,
            content=content,
            metadata={
                "vertical": "healthcare",
                "series": "AI Daily",
                "language": "en-US",
                "production_config": self.production_config.__dict__,
            },
            created_by=self.agent_id,
            created_at=datetime.now(),
            version="1.0",
            validation_status="draft",
            confidence_score=0.9,
        )

        return {
            "success": True,
            "artifact": artifact,
            "episode_title": plan.title,
            "segments": plan.segments,
            "production_assets": production_assets,
        }

    def _build_episode_plan(self, topic: str) -> EpisodePlan:
        return EpisodePlan(
            title=f"AI Daily: {topic} — Clinical Impact and Policy Watch",
            topic=topic,
            segments=[
                "Headlines & context (2m)",
                "Deep dive: clinical workflow impact (6m)",
                "Policy & compliance watch (3m)",
                "What this means for patients (3m)",
                "Tooling & evaluation tips (2m)",
            ],
            duration_minutes=16,
            target_duration_seconds=480,  # 8 minutes actual target
            audience="Clinicians, product, and data teams",
        )

    def _build_research_summary(self, topic: str) -> Dict[str, Any]:
        # Deterministic, verification-friendly references
        return {
            "topic": topic,
            "key_themes": [
                "Model reliability and citation-backed claims",
                "Workflow integration and safety checks",
                "Data governance and patient privacy",
            ],
            "findings": [
                "Adopt verification policies requiring citations from approved domains.",
                "Map model outputs to clinical review checkpoints before action.",
                "Prefer internal IDs for internal knowledge sources.",
            ],
            "citations": [
                "https://docs.aican.local/knowledge/verification-policies",
                "KB:HEALTH-AI-CLINICAL-SAFETY-2025",
                "DOC:PODCAST-STYLE-GUIDE",
            ],
        }

    def _build_outline(self, plan: EpisodePlan) -> List[Dict[str, Any]]:
        outline: List[Dict[str, Any]] = []
        for idx, seg in enumerate(plan.segments, start=1):
            outline.append({"index": idx, "title": seg, "beats": 3})
        return outline

    def _build_script(self, plan: EpisodePlan, research: Dict[str, Any]) -> Dict[str, Any]:
        # Keep short and structured; include references for verification
        paragraphs = [
            (
                "intro",
                (
                    f"Welcome to AI Daily—today we explore {plan.topic}. "
                    "We’ll cover reliability, workflow impact, and patient outcomes. [1]"
                ),
            ),
            (
                "deep_dive",
                (
                    "In clinical workflows, pair model outputs with review gates and instrumentation "
                    "to catch drift and hallucinations before decisions. [1][2]"
                ),
            ),
            (
                "policy",
                (
                    "Use citation policies and internal IDs. Restrict outbound links to approved domains "
                    "to avoid fabricated URLs and ensure provenance. [1][3]"
                ),
            ),
            ("closing", "That’s AI Daily—subscribe for more healthcare-focused updates."),
        ]

        references = [
            "https://docs.aican.local/knowledge/verification-policies",  # [1]
            "KB:HEALTH-AI-CLINICAL-SAFETY-2025",  # [2]
            "DOC:PODCAST-STYLE-GUIDE",  # [3]
            # Optionally add a scholar reference (allowed domain)
            "https://scholar.example.com/health-ai-eval-metrics",  # [4]
        ]

        return {
            "sections": [{"id": sid, "text": txt} for sid, txt in paragraphs],
            "citations": references,
        }, references

    def _build_show_notes(
        self, plan: EpisodePlan, research: Dict[str, Any], references: List[str]
    ) -> Dict[str, Any]:
        return {
            "summary": (
                f"Episode covers {plan.topic} with a focus on verification, safety, "
                "and measurable clinical impact."
            ),
            "bullets": [
                "Adopt enforceable verification and citation policies",
                "Insert review gates before clinical decisions",
                "Use internal IDs for internal knowledge (KB:/DOC:/ADR:)",
            ],
            "resources": references,
            "citations": references,
        }

    def _update_production_config(self, config_updates: Dict[str, Any]) -> None:
        """Update production configuration from task parameters."""
        for key, value in config_updates.items():
            if hasattr(self.production_config, key):
                setattr(self.production_config, key, value)

    async def _generate_production_assets(self, content: Dict[str, Any], episode_number: Optional[int]) -> Dict[str, Any]:
        """Generate audio, artwork, and submission assets."""
        assets = {}
        
        # Create output directory
        from pathlib import Path
        output_dir = Path(self.production_config.output_directory)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        episode_id = f"episode_{episode_number or int(datetime.now().timestamp())}"
        
        try:
            # Generate artwork if requested
            if self.production_config.generate_artwork:
                assets["artwork"] = await self._generate_artwork(content, episode_id, str(output_dir))
            
            # Generate audio if requested
            if self.production_config.generate_audio:
                assets["audio"] = await self._generate_audio(content, episode_id, str(output_dir))
            
            # Create platform submission guide if requested
            if self.production_config.create_submission_guide and self.production_config.feed_url:
                assets["submission"] = await self._create_submission_guide(str(output_dir))
                
        except Exception as e:
            assets["error"] = f"Production asset generation failed: {e}"
        
        return assets

    async def _generate_artwork(self, content: Dict[str, Any], episode_id: str, output_dir: str) -> Dict[str, Any]:
        """Generate podcast artwork."""
        artwork_assets = {}
        
        try:
            # Generate main podcast cover art
            cover_path, cover_size = create_podcast_cover_art(
                outdir=f"{output_dir}/artwork",
                title="AI/O Daily",
                subtitle="Medical Education"
            )
            artwork_assets["cover_art"] = {
                "path": cover_path,
                "size_bytes": cover_size,
                "dimensions": "3000x3000",
                "format": "PNG"
            }
            
            # Generate episode-specific thumbnail
            episode_title = content.get("episode", {}).get("title", "")
            episode_number = content.get("episode", {}).get("number")
            
            if episode_title:
                thumb_path, thumb_size = create_episode_thumbnail(
                    outdir=f"{output_dir}/artwork",
                    episode_title=episode_title,
                    episode_number=episode_number,
                    filename=f"{episode_id}_thumbnail.png",
                    base_cover_path=cover_path
                )
                artwork_assets["episode_thumbnail"] = {
                    "path": thumb_path,
                    "size_bytes": thumb_size,
                    "dimensions": "1400x1400",
                    "format": "PNG"
                }
                
        except Exception as e:
            artwork_assets["error"] = f"Artwork generation failed: {e}"
        
        return artwork_assets

    async def _generate_audio(self, content: Dict[str, Any], episode_id: str, output_dir: str) -> Dict[str, Any]:
        """Generate podcast audio with ElevenLabs TTS and normalization."""
        audio_assets = {}
        
        try:
            script_sections = content.get("script", {}).get("sections", [])
            if not script_sections:
                return {"error": "No script sections found for audio generation"}
            
            # Voice settings for ElevenLabs
            voice_settings = {}
            if self.production_config.voice_id:
                voice_settings["default"] = self.production_config.voice_id
            
            # Generate episode audio
            if self.production_config.use_elevenlabs and self.production_config.elevenlabs_api_key:
                # Set API key if provided
                os.environ["ELEVENLABS_API_KEY"] = self.production_config.elevenlabs_api_key
                
                # Create full episode audio
                audio_path, audio_size = create_podcast_episode_audio(
                    script_sections=script_sections,
                    outdir=f"{output_dir}/audio",
                    episode_id=episode_id,
                    voice_settings=voice_settings,
                    target_duration_seconds=content.get("episode", {}).get("target_duration_seconds", 480)
                )
                
                audio_assets["wav_master"] = {
                    "path": audio_path,
                    "size_bytes": audio_size,
                    "format": "WAV",
                    "duration_target": "8:00",
                    "lufs_target": self.production_config.target_lufs
                }
                
                # Convert to MP3 for distribution
                mp3_path = audio_path.replace(".wav", ".mp3")
                mp3_path, mp3_size = convert_to_mp3(audio_path, mp3_path, bitrate="128k")
                
                audio_assets["mp3_distribution"] = {
                    "path": mp3_path,
                    "size_bytes": mp3_size,
                    "format": "MP3",
                    "bitrate": "128k"
                }
                
            else:
                # Generate placeholder audio if no ElevenLabs
                from aican.communication.podcast_audio import generate_placeholder_wav
                placeholder_path, placeholder_size = generate_placeholder_wav(
                    f"{output_dir}/audio",
                    f"{episode_id}.wav",
                    duration_seconds=480
                )
                
                audio_assets["placeholder_audio"] = {
                    "path": placeholder_path,
                    "size_bytes": placeholder_size,
                    "format": "WAV",
                    "note": "Placeholder audio - configure ElevenLabs for TTS generation"
                }
                
        except Exception as e:
            audio_assets["error"] = f"Audio generation failed: {e}"
        
        return audio_assets

    async def _create_submission_guide(self, output_dir: str) -> Dict[str, Any]:
        """Create platform submission guide and validation."""
        submission_assets = {}
        
        try:
            if not self.production_config.feed_url or not self.production_config.contact_email:
                return {"error": "Feed URL and contact email required for submission guide"}
            
            # Create submission guide
            guide_path, guide_info = create_platform_submission_guide(
                outdir=f"{output_dir}/submission",
                feed_url=self.production_config.feed_url,
                contact_email=self.production_config.contact_email
            )
            
            submission_assets["guide"] = {
                "path": guide_path,
                "submission_report": guide_info["submission_report"],
                "feed_url": guide_info["feed_url"],
                "contact_email": guide_info["contact_email"]
            }
            
            # Validate feed for submission readiness
            validation = validate_feed_for_submission(
                self.production_config.feed_url,
                self.production_config.contact_email
            )
            
            submission_assets["validation"] = validation
            
        except Exception as e:
            submission_assets["error"] = f"Submission guide creation failed: {e}"
        
        return submission_assets
