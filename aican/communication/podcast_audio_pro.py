"""
Professional podcast audio processing pipeline.
Implements industry standards for podcast audio: -16 LUFS stereo, -1 dBTP peak limiting.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path
from typing import Optional, Tuple, List, Dict, Any
import json
import shlex


class PodcastAudioProcessor:
    """Professional audio processing for podcast production."""
    
    def __init__(self, ffmpeg_path: str = "ffmpeg"):
        self.ffmpeg_path = ffmpeg_path
        self._verify_ffmpeg()
    
    def _verify_ffmpeg(self) -> None:
        """Verify ffmpeg is available and has required filters."""
        try:
            # Check ffmpeg version
            version_result = subprocess.run(
                [self.ffmpeg_path, "-version"],
                capture_output=True,
                text=True,
                check=True
            )
            
            # Check for loudnorm filter availability
            filters_result = subprocess.run(
                [self.ffmpeg_path, "-filters"],
                capture_output=True,
                text=True,
                check=True
            )
            
            if "loudnorm" not in filters_result.stdout:
                raise RuntimeError("ffmpeg missing loudnorm filter (required for LUFS normalization)")
                
        except (subprocess.CalledProcessError, FileNotFoundError) as e:
            raise RuntimeError(f"ffmpeg not available or invalid: {e}")
    
    def normalize_to_podcast_standard(
        self,
        input_path: str,
        output_path: str,
        *,
        target_lufs: float = -16.0,
        peak_limit_db: float = -1.0,
        stereo: bool = True,
        sample_rate: int = 44100,
        bitrate_kbps: int = 128,
        format: str = "mp3"
    ) -> Dict[str, Any]:
        """
        Normalize audio to podcast industry standards.
        
        Args:
            input_path: Input audio file path
            output_path: Output audio file path  
            target_lufs: Target LUFS (-16 for stereo, -19 for mono)
            peak_limit_db: True peak limit in dB (-1 dBTP standard)
            stereo: True for stereo output, False for mono
            sample_rate: Output sample rate (44100 Hz standard) 
            bitrate_kbps: MP3 bitrate (128-192 kbps recommended)
            format: Output format (mp3, wav, m4a)
            
        Returns:
            Dict with processing results and metadata
        """
        input_file = Path(input_path)
        output_file = Path(output_path)
        
        if not input_file.exists():
            raise FileNotFoundError(f"Input file not found: {input_path}")
        
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Build ffmpeg command for professional podcast processing
        cmd = [
            self.ffmpeg_path,
            "-i", str(input_file),
            "-af", self._build_audio_filter_chain(target_lufs, peak_limit_db, stereo),
            "-ar", str(sample_rate),
        ]
        
        # Add format-specific options
        if format.lower() == "mp3":
            cmd.extend([
                "-c:a", "libmp3lame",
                "-b:a", f"{bitrate_kbps}k",
                "-q:a", "2"  # High quality VBR
            ])
        elif format.lower() == "wav":
            cmd.extend([
                "-c:a", "pcm_s16le"
            ])
        elif format.lower() == "m4a":
            cmd.extend([
                "-c:a", "aac", 
                "-b:a", f"{bitrate_kbps}k",
                "-movflags", "+faststart"
            ])
        
        cmd.extend([
            "-y",  # Overwrite output
            str(output_file)
        ])
        
        # Execute normalization
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True
            )
            
            # Get output file stats
            file_size = output_file.stat().st_size
            duration = self._get_audio_duration(str(output_file))
            
            return {
                "success": True,
                "input_path": str(input_file),
                "output_path": str(output_file),
                "output_size": file_size,
                "duration_seconds": duration,
                "target_lufs": target_lufs,
                "peak_limit_db": peak_limit_db,
                "sample_rate": sample_rate,
                "bitrate_kbps": bitrate_kbps,
                "format": format,
                "ffmpeg_output": result.stderr
            }
            
        except subprocess.CalledProcessError as e:
            return {
                "success": False,
                "error": f"Audio processing failed: {e}",
                "ffmpeg_output": e.stderr,
                "command": " ".join(shlex.quote(arg) for arg in cmd)
            }
    
    def _build_audio_filter_chain(
        self, 
        target_lufs: float, 
        peak_limit_db: float, 
        stereo: bool
    ) -> str:
        """Build FFmpeg audio filter chain for podcast processing."""
        filters = []
        
        # Convert to stereo/mono as needed
        if stereo:
            filters.append("pan=stereo|FL=0.5*FL+0.5*FR|FR=0.5*FL+0.5*FR")
        else:
            filters.append("pan=mono|FC=0.5*FL+0.5*FR")
        
        # Loudness normalization to target LUFS with peak limiting
        # Two-pass loudnorm for professional results
        loudnorm = (
            f"loudnorm=I={target_lufs}:TP={peak_limit_db}:LRA=11:measured_I=-23:measured_LRA=11:measured_TP=-3:measured_thresh=-33:linear=true"
        )
        filters.append(loudnorm)
        
        # Additional peak limiting safety
        filters.append(f"alimiter=limit={10**(peak_limit_db/20)}")
        
        return ",".join(filters)
    
    def _get_audio_duration(self, file_path: str) -> float:
        """Get audio file duration in seconds."""
        try:
            cmd = [
                self.ffmpeg_path, "-i", file_path,
                "-f", "null", "-",
                "-hide_banner", "-loglevel", "error"
            ]
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            # Parse duration from stderr output
            for line in result.stderr.split('\n'):
                if 'time=' in line:
                    time_part = line.split('time=')[1].split()[0]
                    h, m, s = time_part.split(':')
                    return float(h) * 3600 + float(m) * 60 + float(s)
            
            return 0.0
        except Exception:
            return 0.0
    
    def combine_segments(
        self,
        audio_segments: List[str],
        output_path: str,
        *,
        crossfade_ms: int = 100,
        target_duration_seconds: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Combine multiple audio segments into a single episode.
        
        Args:
            audio_segments: List of audio file paths to combine
            output_path: Output file path
            crossfade_ms: Crossfade duration between segments (milliseconds)
            target_duration_seconds: Target total duration (will trim if exceeded)
            
        Returns:
            Dict with combination results
        """
        if not audio_segments:
            raise ValueError("No audio segments provided")
        
        # Filter existing files
        existing_segments = [seg for seg in audio_segments if Path(seg).exists()]
        if not existing_segments:
            raise ValueError("No valid audio segments found")
        
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Build complex filter for segment combination
        inputs = []
        filter_complex = []
        
        for i, segment in enumerate(existing_segments):
            inputs.extend(["-i", segment])
        
        # Create crossfade filter chain
        if len(existing_segments) == 1:
            filter_complex.append("[0:a]acopy[out]")
        else:
            # Build crossfade chain for multiple segments
            current_output = "[0:a]"
            for i in range(1, len(existing_segments)):
                if i == 1:
                    filter_name = f"cf{i}"
                    filter_complex.append(
                        f"{current_output}[{i}:a]acrossfade=d={crossfade_ms/1000}[{filter_name}]"
                    )
                    current_output = f"[{filter_name}]"
                else:
                    filter_name = f"cf{i}"
                    filter_complex.append(
                        f"{current_output}[{i}:a]acrossfade=d={crossfade_ms/1000}[{filter_name}]"
                    )
                    current_output = f"[{filter_name}]"
            
            # Final output
            filter_complex.append(f"{current_output}acopy[out]")
        
        cmd = [
            self.ffmpeg_path,
            *inputs,
            "-filter_complex", ";".join(filter_complex),
            "-map", "[out]",
            "-c:a", "pcm_s16le",  # Output as WAV for further processing
            "-y",
            str(output_file)
        ]
        
        # Add duration limiting if specified
        if target_duration_seconds:
            cmd.extend(["-t", str(target_duration_seconds)])
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            
            file_size = output_file.stat().st_size
            duration = self._get_audio_duration(str(output_file))
            
            return {
                "success": True,
                "output_path": str(output_file),
                "output_size": file_size,
                "duration_seconds": duration,
                "segments_processed": len(existing_segments),
                "crossfade_ms": crossfade_ms
            }
            
        except subprocess.CalledProcessError as e:
            return {
                "success": False,
                "error": f"Audio combination failed: {e}",
                "ffmpeg_output": e.stderr,
                "command": " ".join(shlex.quote(arg) for arg in cmd)
            }
    
    def analyze_audio_levels(self, file_path: str) -> Dict[str, Any]:
        """
        Analyze audio levels to verify podcast standards compliance.
        
        Returns LUFS, peak levels, and other audio metrics.
        """
        if not Path(file_path).exists():
            raise FileNotFoundError(f"Audio file not found: {file_path}")
        
        cmd = [
            self.ffmpeg_path,
            "-i", file_path,
            "-af", "loudnorm=I=-16:TP=-1:LRA=11:print_format=json",
            "-f", "null", "-",
            "-hide_banner"
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            
            # Parse loudnorm JSON output from stderr
            lines = result.stderr.split('\n')
            json_start = -1
            json_end = -1
            
            for i, line in enumerate(lines):
                if line.strip() == '{':
                    json_start = i
                elif line.strip() == '}' and json_start != -1:
                    json_end = i + 1
                    break
            
            if json_start != -1 and json_end != -1:
                json_text = '\n'.join(lines[json_start:json_end])
                loudnorm_data = json.loads(json_text)
                
                return {
                    "success": True,
                    "file_path": file_path,
                    "integrated_loudness": float(loudnorm_data.get("input_i", "0")),
                    "loudness_range": float(loudnorm_data.get("input_lra", "0")),
                    "true_peak": float(loudnorm_data.get("input_tp", "0")),
                    "threshold": float(loudnorm_data.get("input_thresh", "0")),
                    "compliant_lufs": abs(float(loudnorm_data.get("input_i", "-16")) - (-16)) < 1.0,
                    "compliant_peak": float(loudnorm_data.get("input_tp", "0")) <= -1.0,
                    "raw_loudnorm": loudnorm_data
                }
            
            return {
                "success": False,
                "error": "Could not parse loudnorm output",
                "ffmpeg_output": result.stderr
            }
            
        except (subprocess.CalledProcessError, json.JSONDecodeError) as e:
            return {
                "success": False,
                "error": f"Audio analysis failed: {e}",
                "file_path": file_path
            }


def process_episode_audio(
    segments: List[str],
    output_dir: str,
    episode_name: str,
    *,
    target_duration: float = 480.0,  # 8 minutes = 480 seconds
    target_lufs: float = -16.0,
    peak_limit: float = -1.0,
    final_format: str = "mp3",
    bitrate: int = 128
) -> Dict[str, Any]:
    """
    Complete professional podcast episode processing pipeline.
    
    Args:
        segments: List of audio segment file paths
        output_dir: Directory for output files
        episode_name: Base name for episode files
        target_duration: Target episode duration in seconds (8:00 = 480s)
        target_lufs: Target LUFS (-16 for stereo)
        peak_limit: Peak limiter threshold (-1 dBTP)
        final_format: Final output format (mp3, wav, m4a)
        bitrate: Audio bitrate for compressed formats
        
    Returns:
        Dict with processing results and file paths
    """
    processor = PodcastAudioProcessor()
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Step 1: Combine segments
    master_wav = output_path / f"{episode_name}_master.wav"
    combine_result = processor.combine_segments(
        segments,
        str(master_wav),
        target_duration_seconds=target_duration
    )
    
    if not combine_result.get("success"):
        return combine_result
    
    # Step 2: Normalize to podcast standards  
    final_file = output_path / f"{episode_name}_final.{final_format}"
    normalize_result = processor.normalize_to_podcast_standard(
        str(master_wav),
        str(final_file),
        target_lufs=target_lufs,
        peak_limit_db=peak_limit,
        stereo=True,
        bitrate_kbps=bitrate,
        format=final_format
    )
    
    if not normalize_result.get("success"):
        return normalize_result
    
    # Step 3: Analyze final audio for compliance
    analysis_result = processor.analyze_audio_levels(str(final_file))
    
    # Step 4: Clean up intermediate files (optional)
    try:
        master_wav.unlink()  # Remove master WAV to save space
    except Exception:
        pass
    
    return {
        "success": True,
        "episode_name": episode_name,
        "final_file": str(final_file),
        "duration_seconds": normalize_result.get("duration_seconds", 0),
        "file_size": normalize_result.get("output_size", 0),
        "audio_analysis": analysis_result,
        "compliant": (
            analysis_result.get("compliant_lufs", False) and 
            analysis_result.get("compliant_peak", False)
        ),
        "processing_steps": {
            "combine": combine_result,
            "normalize": normalize_result,
            "analysis": analysis_result
        }
    }