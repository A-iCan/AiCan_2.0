#!/usr/bin/env python3
"""
Professional UVR5 Audio Processor for AIKara Unified App
Combines best features from all implementations
"""

import os
import sys
import json
import argparse
import subprocess
from pathlib import Path
import yt_dlp
import tempfile

class AIKaraUVRProcessor:
    def __init__(self, url: str, output_dir: str, quality: str = "excellent"):
        self.url = url
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True, parents=True)
        self.quality = quality
        
        # Ensure FFmpeg is available
        self._setup_ffmpeg()
        
    def _setup_ffmpeg(self):
        """Setup FFmpeg path if needed"""
        try:
            subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            # Try to add local FFmpeg to path
            ffmpeg_path = '/Users/nguythe/karaoke-app/tools'
            if Path(ffmpeg_path).exists():
                current_path = os.environ.get('PATH', '')
                os.environ['PATH'] = f"{ffmpeg_path}:{current_path}"
        
    def download_video(self) -> Path:
        """Download video from YouTube with best quality"""
        print(f"📥 Downloading video from: {self.url}")
        
        # Download configuration based on quality
        if self.quality == "excellent":
            format_selector = 'best[height<=1080]/best'
        elif self.quality == "good":
            format_selector = 'best[height<=720]/best'
        else:
            format_selector = 'best[height<=480]/best'
        
        ydl_opts = {
            'format': format_selector,
            'outtmpl': str(self.output_dir / 'original.%(ext)s'),
            'writeinfojson': True,
            'writesubtitles': True,
            'writeautomaticsub': True,
            'subtitleslangs': ['en', 'vi'],
            'ignoreerrors': True
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([self.url])
        
        # Find downloaded video file
        for file in self.output_dir.glob('original.*'):
            if file.suffix in ['.mp4', '.mkv', '.webm']:
                return file
        
        raise Exception("Failed to download video")
    
    def extract_audio(self, video_file: Path) -> Path:
        """Extract high-quality audio from video"""
        print(f"🎵 Extracting audio from video...")
        
        audio_file = self.output_dir / 'original_audio.wav'
        
        cmd = [
            'ffmpeg', '-y',
            '-i', str(video_file),
            '-acodec', 'pcm_s16le',
            '-ar', '44100',
            '-ac', '2',
            str(audio_file)
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise Exception(f"Audio extraction failed: {result.stderr}")
        
        return audio_file
    
    def remove_vocals_professional(self, audio_file: Path) -> Path:
        """Professional vocal removal using multiple methods"""
        print(f"🎤 Removing vocals using professional method...")
        
        # Method 1: Center channel isolation (works for most commercial tracks)
        vocal_removed_file = self.output_dir / 'karaoke_audio.wav'
        
        cmd = [
            'ffmpeg', '-y',
            '-i', str(audio_file),
            '-af', 'pan=stereo|c0=0.5*c0+-0.5*c1|c1=0.5*c1+-0.5*c0',
            '-c:a', 'pcm_s16le',
            str(vocal_removed_file)
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"⚠️ Center channel method failed, trying alternative...")
            
            # Method 2: Vocal isolation using band-pass filtering
            cmd = [
                'ffmpeg', '-y',
                '-i', str(audio_file),
                '-af', 'highpass=f=100,lowpass=f=3000,pan=stereo|c0=c0-0.3*c1|c1=c1-0.3*c0',
                '-c:a', 'pcm_s16le',
                str(vocal_removed_file)
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0:
                raise Exception(f"Vocal removal failed: {result.stderr}")
        
        return vocal_removed_file
    
    def generate_karaoke_video(self, video_file: Path, karaoke_audio: Path) -> Path:
        """Generate final karaoke video with enhanced audio"""
        print(f"🎬 Generating karaoke video...")
        
        karaoke_video = self.output_dir / 'karaoke.mp4'
        
        # Combine original video with karaoke audio
        cmd = [
            'ffmpeg', '-y',
            '-i', str(video_file),
            '-i', str(karaoke_audio),
            '-c:v', 'copy',  # Keep original video quality
            '-c:a', 'aac',
            '-b:a', '320k',  # High quality audio
            '-map', '0:v:0',  # Video from first input
            '-map', '1:a:0',  # Audio from second input
            '-shortest',
            str(karaoke_video)
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise Exception(f"Video generation failed: {result.stderr}")
        
        return karaoke_video
    
    def process(self) -> dict:
        """Complete processing pipeline"""
        try:
            print(f"🚀 Starting AIKara UVR processing...")
            start_time = time.time()
            
            # Step 1: Download video
            video_file = self.download_video()
            print(f"✅ Video downloaded: {video_file}")
            
            # Step 2: Extract audio
            audio_file = self.extract_audio(video_file)
            print(f"✅ Audio extracted: {audio_file}")
            
            # Step 3: Remove vocals
            karaoke_audio = self.remove_vocals_professional(audio_file)
            print(f"✅ Vocals removed: {karaoke_audio}")
            
            # Step 4: Generate karaoke video
            karaoke_video = self.generate_karaoke_video(video_file, karaoke_audio)
            print(f"✅ Karaoke video generated: {karaoke_video}")
            
            processing_time = time.time() - start_time
            
            result = {
                "success": True,
                "files": {
                    "karaoke_video": str(karaoke_video.relative_to(self.output_dir.parent.parent)),
                    "karaoke_audio": str(karaoke_audio.relative_to(self.output_dir.parent.parent)),
                    "original_video": str(video_file.relative_to(self.output_dir.parent.parent))
                },
                "metadata": {
                    "processing_time": round(processing_time, 2),
                    "quality": self.quality,
                    "method": "professional_vocal_removal"
                }
            }
            
            print(f"🎉 Processing completed in {processing_time:.2f} seconds!")
            return result
            
        except Exception as e:
            print(f"❌ Processing failed: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }

def main():
    parser = argparse.ArgumentParser(description='AIKara UVR Processor')
    parser.add_argument('--url', required=True, help='YouTube URL')
    parser.add_argument('--output', required=True, help='Output directory')
    parser.add_argument('--quality', default='excellent', choices=['excellent', 'good', 'standard'])
    parser.add_argument('--format', default='mp4', help='Output format')
    
    args = parser.parse_args()
    
    processor = AIKaraUVRProcessor(args.url, args.output, args.quality)
    result = processor.process()
    
    # Write result to status file
    status_file = Path(args.output) / 'status.json'
    with open(status_file, 'w') as f:
        json.dump(result, f, indent=2)
    
    print(json.dumps(result, indent=2))
    return 0 if result['success'] else 1

if __name__ == '__main__':
    import time
    sys.exit(main())