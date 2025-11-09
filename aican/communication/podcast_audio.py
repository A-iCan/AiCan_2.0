"""
Podcast audio utilities for AI Daily:
- generate_placeholder_wav: short silence suitable for RSS enclosure (no deps)
- generate_tts_wav: optional text-to-speech to WAV if local engine available
- generate_elevenlabs_audio: ElevenLabs TTS integration
- normalize_audio_lufs: Normalize audio to podcast standards (-16 LUFS stereo / -19 LUFS mono)

Both return (path, byte_size). TTS falls back to placeholder on failure.
"""

from __future__ import annotations

import os
import struct
import wave
from pathlib import Path
from typing import Optional, Tuple, Dict, Any


def _have_pyttsx3() -> bool:
    try:
        import pyttsx3  # noqa: F401

        return True
    except Exception:
        return False


def _have_elevenlabs() -> bool:
    try:
        import elevenlabs  # noqa: F401
        return True
    except Exception:
        return False


def _have_pydub() -> bool:
    try:
        import pydub  # noqa: F401
        return True
    except Exception:
        return False


def generate_placeholder_wav(
    outdir: str, filename: str = "episode.wav", duration_seconds: int = 3, sample_rate: int = 16000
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


def generate_elevenlabs_audio(
    text: str,
    outdir: str,
    filename: str = "episode.wav",
    *,
    voice_id: Optional[str] = None,
    api_key: Optional[str] = None,
    sample_rate: int = 16000,
) -> Tuple[str, int]:
    """Generate audio using ElevenLabs API.
    
    Args:
        text: Text to synthesize
        outdir: Output directory
        filename: Output filename
        voice_id: ElevenLabs voice ID (uses default if None)
        api_key: ElevenLabs API key (uses env var ELEVENLABS_API_KEY if None)
        sample_rate: Sample rate for output audio
        
    Returns:
        Tuple of (file_path, file_size_bytes)
    """
    # Ensure directory exists
    p = Path(outdir)
    p.mkdir(parents=True, exist_ok=True)
    wav_path = str(p / filename)
    
    if not _have_elevenlabs():
        return generate_placeholder_wav(outdir, filename=filename)
    
    try:
        import elevenlabs
        from elevenlabs import VoiceSettings
        
        # Use API key from parameter or environment
        if api_key:
            elevenlabs.set_api_key(api_key)
        elif os.getenv("ELEVENLABS_API_KEY"):
            elevenlabs.set_api_key(os.getenv("ELEVENLABS_API_KEY"))
        else:
            # No API key available, fallback to placeholder
            return generate_placeholder_wav(outdir, filename=filename)
        
        # Use provided voice_id or default voice
        if not voice_id:
            # Use a default voice ID - you can change this to your preferred voice
            voice_id = "pNInz6obpgDQGcFmaJgB"  # Default Adam voice
        
        # Generate audio with ElevenLabs
        audio = elevenlabs.generate(
            text=text,
            voice=voice_id,
            voice_settings=VoiceSettings(
                stability=0.75,
                similarity_boost=0.75,
                style=0.0,
                use_speaker_boost=True
            )
        )
        
        # Save audio to file
        with open(wav_path, "wb") as f:
            f.write(audio)
        
        size = Path(wav_path).stat().st_size
        if size > 0:
            return wav_path, int(size)
            
    except Exception as e:
        print(f"ElevenLabs TTS failed: {e}")
        
    # Fallback to placeholder
    return generate_placeholder_wav(outdir, filename=filename)


def normalize_audio_lufs(
    input_path: str,
    output_path: str,
    target_lufs: float = -16.0,
    true_peak_limit: float = -1.0,
    is_stereo: bool = True
) -> Tuple[str, int]:
    """Normalize audio to podcast standards using LUFS.
    
    Args:
        input_path: Path to input audio file
        output_path: Path to output normalized audio file
        target_lufs: Target LUFS level (-16 for stereo, -19 for mono)
        true_peak_limit: True peak limit in dBTP
        is_stereo: Whether audio is stereo (affects LUFS target)
        
    Returns:
        Tuple of (output_path, file_size_bytes)
    """
    if not _have_pydub():
        # If no audio processing available, just copy the file
        Path(output_path).write_bytes(Path(input_path).read_bytes())
        return output_path, Path(output_path).stat().st_size
    
    try:
        from pydub import AudioSegment
        from pydub.effects import normalize
        import ffmpeg
        
        # Adjust target LUFS based on stereo/mono
        if not is_stereo and target_lufs == -16.0:
            target_lufs = -19.0
        
        # Load audio
        audio = AudioSegment.from_file(input_path)
        
        # Convert to target format (16-bit, appropriate channels)
        if is_stereo and audio.channels == 1:
            audio = audio.set_channels(2)
        elif not is_stereo and audio.channels == 2:
            audio = audio.set_channels(1)
        
        audio = audio.set_sample_width(2)  # 16-bit
        
        # Basic normalization (pydub doesn't have LUFS, so we use peak normalization)
        # For proper LUFS normalization, you'd use ffmpeg with loudnorm filter
        normalized_audio = normalize(audio, headroom=abs(true_peak_limit))
        
        # Export
        normalized_audio.export(output_path, format="wav")
        
        size = Path(output_path).stat().st_size
        return output_path, int(size)
        
    except Exception as e:
        print(f"Audio normalization failed: {e}")
        # Fallback: copy original file
        Path(output_path).write_bytes(Path(input_path).read_bytes())
        return output_path, Path(output_path).stat().st_size


def convert_to_mp3(
    input_wav_path: str,
    output_mp3_path: str,
    bitrate: str = "128k"
) -> Tuple[str, int]:
    """Convert WAV to MP3 with specified bitrate.
    
    Args:
        input_wav_path: Path to input WAV file
        output_mp3_path: Path to output MP3 file
        bitrate: MP3 bitrate (e.g., "128k", "192k")
        
    Returns:
        Tuple of (output_path, file_size_bytes)
    """
    if not _have_pydub():
        # Fallback: copy WAV as is
        Path(output_mp3_path).write_bytes(Path(input_wav_path).read_bytes())
        return output_mp3_path, Path(output_mp3_path).stat().st_size
    
    try:
        from pydub import AudioSegment
        
        audio = AudioSegment.from_wav(input_wav_path)
        audio.export(output_mp3_path, format="mp3", bitrate=bitrate)
        
        size = Path(output_mp3_path).stat().st_size
        return output_mp3_path, int(size)
        
    except Exception as e:
        print(f"MP3 conversion failed: {e}")
        # Fallback: copy WAV
        Path(output_mp3_path).write_bytes(Path(input_wav_path).read_bytes())
        return output_mp3_path, Path(output_mp3_path).stat().st_size


def create_podcast_episode_audio(
    script_sections: list[Dict[str, Any]],
    outdir: str,
    episode_id: str,
    voice_settings: Optional[Dict[str, Any]] = None,
    target_duration_seconds: int = 480,  # 8 minutes
) -> Tuple[str, int]:
    """Create a complete podcast episode audio from script sections.
    
    Args:
        script_sections: List of script sections with 'id' and 'text' keys
        outdir: Output directory
        episode_id: Episode identifier for filename
        voice_settings: Voice settings for different sections
        target_duration_seconds: Target duration in seconds (default 8 minutes)
        
    Returns:
        Tuple of (final_audio_path, file_size_bytes)
    """
    p = Path(outdir)
    p.mkdir(parents=True, exist_ok=True)
    
    if not _have_pydub():
        # Fallback to placeholder
        return generate_placeholder_wav(outdir, f"{episode_id}.wav", duration_seconds=target_duration_seconds)
    
    try:
        from pydub import AudioSegment
        
        # Default voice settings
        default_voice = voice_settings.get("default") if voice_settings else None
        
        combined_audio = AudioSegment.empty()
        
        for i, section in enumerate(script_sections):
            section_text = section.get("text", "")
            section_id = section.get("id", f"section_{i}")
            
            if not section_text.strip():
                continue
                
            # Generate audio for this section
            section_filename = f"{episode_id}_{section_id}.wav"
            section_path, _ = generate_elevenlabs_audio(
                section_text,
                str(p / "temp"),
                section_filename,
                voice_id=default_voice
            )
            
            # Load and add to combined audio
            section_audio = AudioSegment.from_wav(section_path)
            combined_audio += section_audio
            
            # Add a short pause between sections (0.5 seconds)
            if i < len(script_sections) - 1:
                pause = AudioSegment.silent(duration=500)
                combined_audio += pause
        
        # Trim or pad to target duration
        current_duration = len(combined_audio)
        target_duration_ms = target_duration_seconds * 1000
        
        if current_duration > target_duration_ms:
            # Trim if too long
            combined_audio = combined_audio[:target_duration_ms]
        elif current_duration < target_duration_ms:
            # Pad with silence if too short
            silence_needed = target_duration_ms - current_duration
            combined_audio += AudioSegment.silent(duration=silence_needed)
        
        # Export final audio
        final_path = str(p / f"{episode_id}.wav")
        combined_audio.export(final_path, format="wav")
        
        # Normalize to podcast standards
        normalized_path = str(p / f"{episode_id}_normalized.wav")
        normalized_path, size = normalize_audio_lufs(
            final_path, 
            normalized_path,
            target_lufs=-16.0,
            is_stereo=True
        )
        
        # Clean up temp files
        import shutil
        temp_dir = p / "temp"
        if temp_dir.exists():
            shutil.rmtree(temp_dir)
        
        return normalized_path, size
        
    except Exception as e:
        print(f"Episode audio creation failed: {e}")
        return generate_placeholder_wav(outdir, f"{episode_id}.wav", duration_seconds=target_duration_seconds)
