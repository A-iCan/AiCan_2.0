# src/aican/tts/google_tts.py
import os
import subprocess
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

def synthesize_text_to_file(text: str, output_path: str, voice_name: str = "en-US-Wavenet-D"):
    """
    Synthesizes speech from the input string of text.
    Uses Google Cloud Text-to-Speech API.
    """
    try:
        from google.cloud import texttospeech
    except ImportError:
        logger.error("google-cloud-texttospeech not installed. Please install it.")
        raise

    client = texttospeech.TextToSpeechClient()

    input_text = texttospeech.SynthesisInput(text=text)

    # Extract language code from voice name (e.g., "en-US" from "en-US-Wavenet-D")
    language_code = "-".join(voice_name.split("-")[:2])

    voice = texttospeech.VoiceSelectionParams(
        language_code=language_code,
        name=voice_name
    )

    audio_config = texttospeech.AudioConfig(
        audio_encoding=texttospeech.AudioEncoding.MP3
    )

    response = client.synthesize_speech(
        request={"input": input_text, "voice": voice, "audio_config": audio_config}
    )

    # The response's audio_content is binary.
    with open(output_path, "wb") as out:
        out.write(response.audio_content)

    logger.info(f"Audio content written to file {output_path}")

    # Normalize volume
    try:
        normalize_audio_file(output_path)
    except Exception as e:
        logger.warning(f"Audio normalization failed: {e}")

def normalize_audio_file(file_path: str):
    """Normalizes audio using ffmpeg loudnorm."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    # Check if ffmpeg is available
    try:
        subprocess.run(["ffmpeg", "-version"], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except (subprocess.CalledProcessError, FileNotFoundError):
        logger.warning("ffmpeg not found, skipping normalization.")
        return

    temp_path = path.with_suffix(".norm.mp3")

    # ffmpeg -i input.mp3 -af loudnorm=I=-16:LRA=11:TP=-1.5 -ar 44100 -ac 2 -b:a 192k output.mp3
    cmd = [
        "ffmpeg", "-y", "-i", str(path),
        "-af", "loudnorm=I=-16:LRA=11:TP=-1.5",
        "-ar", "44100", "-ac", "2", "-b:a", "192k",
        str(temp_path)
    ]

    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    # Replace original with normalized
    os.replace(temp_path, path)
    logger.info(f"Normalized audio saved to {file_path}")
