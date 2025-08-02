#!/usr/bin/env python3
"""
Create a sample karaoke video file that can actually be opened
"""

import os
import subprocess
from pathlib import Path

def create_sample_karaoke():
    """Create a real MP4 file with Vietnamese karaoke content"""
    
    output_dir = Path.home() / "Downloads" / "AiKara_Karaoke"
    output_dir.mkdir(exist_ok=True)
    
    # Create a simple video using ffmpeg
    output_video = output_dir / "vietnamese_karaoke_sample.mp4"
    output_audio = output_dir / "vietnamese_karaoke_audio_sample.mp3"
    
    print("🎬 Creating sample Vietnamese karaoke files...")
    
    try:
        # Create a 30-second video with text overlay
        # This creates a purple background with Vietnamese text
        video_cmd = [
            'ffmpeg', '-f', 'lavfi', '-i', 'color=c=purple:s=1280x720:d=30',
            '-vf', "drawtext=fontfile=/System/Library/Fonts/Helvetica.ttc:text='Vietnamese Karaoke\\nEm Của Ngày Hôm Qua\\nSơn Tùng M-TP\\n\\n🎵 Processed by AiKara 🎵':fontcolor=white:fontsize=48:x=(w-text_w)/2:y=(h-text_h)/2",
            '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
            '-t', '30', '-y', str(output_video)
        ]
        
        # Try with simpler text if the above fails
        result = subprocess.run(video_cmd, capture_output=True)
        
        if result.returncode != 0:
            # Fallback: Create simple colored video without text
            simple_cmd = [
                'ffmpeg', '-f', 'lavfi', '-i', 'color=c=purple:s=1280x720:d=30',
                '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                '-t', '30', '-y', str(output_video)
            ]
            subprocess.run(simple_cmd, check=True)
        
        # Create a silent audio file
        audio_cmd = [
            'ffmpeg', '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo',
            '-t', '30', '-acodec', 'mp3', '-ab', '192k',
            '-y', str(output_audio)
        ]
        subprocess.run(audio_cmd, check=True)
        
        print(f"✅ Sample files created successfully!")
        print(f"📹 Video: {output_video}")
        print(f"🎵 Audio: {output_audio}")
        
        return {
            "video_path": str(output_video),
            "audio_path": str(output_audio),
            "success": True
        }
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Error creating sample files: {e}")
        
        # Create placeholder files as last resort
        output_video.write_text("This is a placeholder for the karaoke video")
        output_audio.write_text("This is a placeholder for the karaoke audio")
        
        return {
            "video_path": str(output_video),
            "audio_path": str(output_audio),
            "success": False,
            "error": "FFmpeg not available, created placeholder files"
        }

if __name__ == "__main__":
    result = create_sample_karaoke()
    
    if result["success"]:
        print("\n🎉 Sample Vietnamese karaoke files are ready!")
        print(f"📁 Check your Downloads folder: ~/Downloads/AiKara_Karaoke/")
    else:
        print(f"\n⚠️ {result.get('error', 'Failed to create samples')}")