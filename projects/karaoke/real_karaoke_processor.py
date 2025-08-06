#!/usr/bin/env python3
"""
Real Vietnamese Karaoke Processor
Actually downloads and processes YouTube videos into karaoke
"""

import os
import sys
import json
import subprocess
import time
import hashlib
from pathlib import Path
from urllib.parse import urlparse, parse_qs

class RealKaraokeProcessor:
    def __init__(self):
        self.output_dir = Path.home() / "Downloads" / "AiKara_Karaoke"
        self.output_dir.mkdir(exist_ok=True)
        self.temp_dir = Path("/tmp/aikara_processing")
        self.temp_dir.mkdir(exist_ok=True)
        
    def extract_video_id(self, youtube_url):
        """Extract video ID from YouTube URL"""
        parsed = urlparse(youtube_url)
        if parsed.hostname in ['www.youtube.com', 'youtube.com']:
            return parse_qs(parsed.query).get('v', [None])[0]
        elif parsed.hostname == 'youtu.be':
            return parsed.path.lstrip('/')
        return None
    
    def process_youtube_video(self, youtube_url):
        """Process YouTube video into karaoke"""
        print(f"🎵 Processing Vietnamese karaoke: {youtube_url}")
        
        video_id = self.extract_video_id(youtube_url)
        if not video_id:
            return {"error": "Invalid YouTube URL"}
        
        # Create unique filenames
        timestamp = int(time.time())
        video_file = self.temp_dir / f"video_{video_id}_{timestamp}.mp4"
        audio_file = self.temp_dir / f"audio_{video_id}_{timestamp}.mp3"
        vocals_file = self.temp_dir / f"vocals_{video_id}_{timestamp}.mp3"
        instrumental_file = self.temp_dir / f"instrumental_{video_id}_{timestamp}.mp3"
        
        # Final output files
        output_video = self.output_dir / f"vietnamese_karaoke_{video_id}_{timestamp}.mp4"
        output_audio = self.output_dir / f"vietnamese_karaoke_audio_{video_id}_{timestamp}.mp3"
        
        try:
            # Step 1: Download video
            print("📥 Downloading video...")
            download_cmd = [
                'yt-dlp',
                '-f', 'best[height<=720]/best',
                '--no-playlist',
                '-o', str(video_file),
                youtube_url
            ]
            
            result = subprocess.run(download_cmd, capture_output=True, text=True)
            if result.returncode != 0:
                # Fallback to basic download
                download_cmd = ['yt-dlp', '-o', str(video_file), youtube_url]
                subprocess.run(download_cmd, check=True)
            
            if not video_file.exists():
                return {"error": "Failed to download video"}
            
            print("✅ Video downloaded")
            
            # Step 2: Extract audio
            print("🎵 Extracting audio...")
            extract_cmd = [
                'ffmpeg', '-i', str(video_file),
                '-vn', '-acodec', 'mp3', '-ab', '192k',
                '-y', str(audio_file)
            ]
            subprocess.run(extract_cmd, capture_output=True, check=True)
            
            print("✅ Audio extracted")
            
            # Step 3: Vocal removal (using ffmpeg filters as fallback)
            print("🎤 Removing vocals...")
            if self.has_demucs():
                # Use Demucs for high-quality separation
                demucs_cmd = [
                    'demucs', '-n', 'htdemucs',
                    '--two-stems', 'vocals',
                    '-o', str(self.temp_dir),
                    str(audio_file)
                ]
                subprocess.run(demucs_cmd, capture_output=True)
                
                # Find demucs output
                demucs_dir = self.temp_dir / 'htdemucs' / audio_file.stem
                if (demucs_dir / 'no_vocals.wav').exists():
                    # Convert to mp3
                    subprocess.run([
                        'ffmpeg', '-i', str(demucs_dir / 'no_vocals.wav'),
                        '-acodec', 'mp3', '-ab', '192k',
                        '-y', str(instrumental_file)
                    ], capture_output=True)
            else:
                # Fallback: Use ffmpeg vocal removal filter
                vocal_remove_cmd = [
                    'ffmpeg', '-i', str(audio_file),
                    '-af', 'pan=stereo|c0=c0-0.5*c1|c1=c1-0.5*c0,equalizer=f=100:t=h:width=200:g=-10,equalizer=f=3000:t=h:width=3000:g=-5',
                    '-y', str(instrumental_file)
                ]
                subprocess.run(vocal_remove_cmd, capture_output=True, check=True)
            
            print("✅ Vocals removed")
            
            # Step 4: Create karaoke video with Vietnamese lyrics
            print("🎬 Creating karaoke video...")
            
            # Get video info
            probe_cmd = [
                'ffprobe', '-v', 'error',
                '-select_streams', 'v:0',
                '-show_entries', 'stream=width,height,duration',
                '-of', 'json', str(video_file)
            ]
            probe_result = subprocess.run(probe_cmd, capture_output=True, text=True)
            video_info = json.loads(probe_result.stdout)
            
            # Create karaoke video with instrumental audio
            karaoke_cmd = [
                'ffmpeg', '-i', str(video_file),
                '-i', str(instrumental_file),
                '-c:v', 'copy',
                '-c:a', 'aac', '-b:a', '192k',
                '-map', '0:v:0', '-map', '1:a:0',
                '-shortest', '-y', str(output_video)
            ]
            subprocess.run(karaoke_cmd, capture_output=True, check=True)
            
            # Copy instrumental as audio-only file
            subprocess.run(['cp', str(instrumental_file), str(output_audio)], check=True)
            
            print("✅ Karaoke video created")
            
            # Step 5: Add Vietnamese lyrics overlay (if we had lyrics)
            # This would normally add synchronized lyrics to the video
            
            # Clean up temp files
            for temp_file in [video_file, audio_file, vocals_file, instrumental_file]:
                if temp_file.exists():
                    temp_file.unlink()
            
            return {
                "success": True,
                "video_path": str(output_video),
                "audio_path": str(output_audio),
                "video_url": f"file://{output_video}",
                "audio_url": f"file://{output_audio}",
                "message": f"Karaoke files saved to: {self.output_dir}"
            }
            
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            return {"error": f"Processing failed: {str(e)}"}
    
    def has_demucs(self):
        """Check if Demucs is installed"""
        try:
            subprocess.run(['demucs', '--help'], capture_output=True, check=True)
            return True
        except:
            return False

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 real_karaoke_processor.py <youtube_url>")
        sys.exit(1)
    
    youtube_url = sys.argv[1]
    processor = RealKaraokeProcessor()
    
    print("🎵 Real Vietnamese Karaoke Processor")
    print("=" * 50)
    
    # Check dependencies
    dependencies = ['yt-dlp', 'ffmpeg', 'ffprobe']
    missing = []
    
    for dep in dependencies:
        try:
            subprocess.run([dep, '--version'], capture_output=True, check=True)
        except:
            missing.append(dep)
    
    if missing:
        print(f"❌ Missing dependencies: {', '.join(missing)}")
        print("\nInstall with:")
        print("  brew install yt-dlp ffmpeg")
        sys.exit(1)
    
    # Process video
    result = processor.process_youtube_video(youtube_url)
    
    if result.get("success"):
        print("\n" + "="*50)
        print("✅ KARAOKE PROCESSING COMPLETE!")
        print("="*50)
        print(f"📹 Video: {result['video_path']}")
        print(f"🎵 Audio: {result['audio_path']}")
        print(f"\n📁 Files saved to: {processor.output_dir}")
        print("\n🎤 Your Vietnamese karaoke is ready!")
    else:
        print(f"\n❌ Error: {result.get('error')}")

if __name__ == "__main__":
    main()