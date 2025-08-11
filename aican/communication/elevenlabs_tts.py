"""
ElevenLabs TTS integration for professional podcast audio generation.
Supports Host A/B voice generation with streaming and file output.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Optional, Tuple, Dict, Any
import requests
import json


class ElevenLabsTTS:
    """ElevenLabs Text-to-Speech client for podcast production."""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.environ.get('ELEVENLABS_API_KEY')
        if not self.api_key:
            raise ValueError("ElevenLabs API key required. Set ELEVENLABS_API_KEY env var.")
        
        self.base_url = "https://api.elevenlabs.io/v1"
        self.headers = {
            "Accept": "audio/mpeg",
            "Content-Type": "application/json",
            "xi-api-key": self.api_key
        }
    
    def get_voices(self) -> Dict[str, Any]:
        """Get available voices from ElevenLabs."""
        url = f"{self.base_url}/voices"
        response = requests.get(url, headers={
            "xi-api-key": self.api_key
        })
        response.raise_for_status()
        return response.json()
    
    def generate_speech(
        self,
        text: str,
        voice_id: str,
        output_path: str,
        *,
        model_id: str = "eleven_monolingual_v1",
        voice_settings: Optional[Dict[str, float]] = None,
        optimize_streaming_latency: int = 0,
        output_format: str = "mp3_44100_128"
    ) -> Tuple[str, int]:
        """
        Generate speech from text using ElevenLabs.
        
        Args:
            text: Text to convert to speech
            voice_id: ElevenLabs voice ID  
            output_path: Path to save audio file
            model_id: ElevenLabs model ID
            voice_settings: Voice configuration (stability, similarity_boost, style, use_speaker_boost)
            optimize_streaming_latency: Latency optimization (0-4)
            output_format: Audio format (mp3_44100_128, pcm_16000, etc.)
        
        Returns:
            Tuple of (file_path, file_size_bytes)
        """
        if voice_settings is None:
            voice_settings = {
                "stability": 0.5,
                "similarity_boost": 0.8,
                "style": 0.0,
                "use_speaker_boost": True
            }
        
        url = f"{self.base_url}/text-to-speech/{voice_id}"
        
        data = {
            "text": text,
            "model_id": model_id,
            "voice_settings": voice_settings
        }
        
        headers = {
            "Accept": f"audio/{output_format.split('_')[0]}",
            "Content-Type": "application/json", 
            "xi-api-key": self.api_key
        }
        
        if optimize_streaming_latency > 0:
            headers["xi-optimize-streaming-latency"] = str(optimize_streaming_latency)
        
        response = requests.post(url, json=data, headers=headers)
        response.raise_for_status()
        
        # Ensure output directory exists
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Write audio data to file
        with open(output_file, 'wb') as f:
            f.write(response.content)
        
        file_size = output_file.stat().st_size
        return str(output_file), file_size


# Predefined voice configurations for podcast hosts
PODCAST_VOICES = {
    "host_a": {
        "description": "Professional male host voice",
        "voice_id": "21m00Tcm4TlvDq8ikWAM",  # Rachel (placeholder - replace with preferred voice)
        "settings": {
            "stability": 0.71,
            "similarity_boost": 0.5,
            "style": 0.0,
            "use_speaker_boost": True
        }
    },
    "host_b": {
        "description": "Professional female host voice",  
        "voice_id": "AZnzlk1XvdvUeBnXmlld",  # Domi (placeholder - replace with preferred voice)
        "settings": {
            "stability": 0.71,
            "similarity_boost": 0.5, 
            "style": 0.0,
            "use_speaker_boost": True
        }
    }
}


def generate_podcast_audio(
    host_a_text: str,
    host_b_text: str,
    output_dir: str,
    episode_name: str = "episode",
    *,
    api_key: Optional[str] = None,
    voice_config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Generate podcast audio with Host A and Host B segments.
    
    Args:
        host_a_text: Text for Host A
        host_b_text: Text for Host B  
        output_dir: Directory to save audio files
        episode_name: Base name for episode files
        api_key: ElevenLabs API key
        voice_config: Custom voice configuration
        
    Returns:
        Dict with file paths and metadata
    """
    if not (host_a_text.strip() or host_b_text.strip()):
        raise ValueError("At least one host must have text content")
    
    try:
        tts = ElevenLabsTTS(api_key)
    except ValueError:
        # Fallback to placeholder if no API key
        from .podcast_audio import generate_placeholder_wav
        placeholder_path, placeholder_size = generate_placeholder_wav(
            output_dir, filename=f"{episode_name}_placeholder.wav", duration_seconds=30
        )
        return {
            "success": False,
            "error": "ElevenLabs API key not available",
            "placeholder_audio": placeholder_path,
            "placeholder_size": placeholder_size
        }
    
    config = voice_config or PODCAST_VOICES
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    results = {
        "success": True,
        "files": {},
        "total_size": 0
    }
    
    # Generate Host A audio if text provided
    if host_a_text.strip():
        host_a_config = config.get("host_a", PODCAST_VOICES["host_a"])
        host_a_file = output_path / f"{episode_name}_host_a.mp3"
        
        try:
            path, size = tts.generate_speech(
                host_a_text,
                host_a_config["voice_id"],
                str(host_a_file),
                voice_settings=host_a_config["settings"]
            )
            results["files"]["host_a"] = {
                "path": path,
                "size": size,
                "text_length": len(host_a_text)
            }
            results["total_size"] += size
        except Exception as e:
            results["files"]["host_a"] = {"error": str(e)}
    
    # Generate Host B audio if text provided  
    if host_b_text.strip():
        host_b_config = config.get("host_b", PODCAST_VOICES["host_b"])
        host_b_file = output_path / f"{episode_name}_host_b.mp3" 
        
        try:
            path, size = tts.generate_speech(
                host_b_text,
                host_b_config["voice_id"], 
                str(host_b_file),
                voice_settings=host_b_config["settings"]
            )
            results["files"]["host_b"] = {
                "path": path,
                "size": size,
                "text_length": len(host_b_text)
            }
            results["total_size"] += size
        except Exception as e:
            results["files"]["host_b"] = {"error": str(e)}
    
    return results


def check_elevenlabs_available() -> bool:
    """Check if ElevenLabs API is available and configured."""
    api_key = os.environ.get('ELEVENLABS_API_KEY')
    if not api_key:
        return False
    
    try:
        tts = ElevenLabsTTS(api_key)
        # Try a simple API call to verify
        tts.get_voices()
        return True
    except Exception:
        return False