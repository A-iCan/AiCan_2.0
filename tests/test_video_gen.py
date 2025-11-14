#!/usr/bin/env python3
"""
Test script to debug video generation issues
"""

import tempfile
from pathlib import Path

def test_video_generation():
    try:
        from moviepy.editor import (
            ColorClip, TextClip, CompositeVideoClip, 
            concatenate_videoclips
        )
        from PIL import Image, ImageDraw, ImageFont
        import numpy as np
        
        print("✅ All imports successful")
        
        # Video settings
        duration = 5  # 5 second test
        width, height = 1280, 720
        fps = 24
        
        # Create simple background
        background = ColorClip(
            size=(width, height), 
            color=(102, 126, 234),
            duration=duration
        )
        print("✅ Background created")
        
        # Create simple title text
        title_text = TextClip(
            "Test Vietnamese Karaoke",
            fontsize=60,
            color='white',
            font='Arial-Bold'
        ).set_position(('center', 200)).set_duration(duration)
        print("✅ Title text created")
        
        # Create simple artist text
        artist_text = TextClip(
            "Test Artist",
            fontsize=40,
            color='white',
            font='Arial'
        ).set_position(('center', 300)).set_duration(duration)
        print("✅ Artist text created")
        
        # Composite video
        final_video = CompositeVideoClip([
            background,
            title_text,
            artist_text
        ])
        print("✅ Video composite created")
        
        # Create test output path
        processing_dir = Path(tempfile.gettempdir()) / "aikara_real_videos"
        processing_dir.mkdir(exist_ok=True)
        output_path = processing_dir / "test_video.mp4"
        
        # Write video
        print(f"🎬 Writing video to: {output_path}")
        final_video.write_videofile(
            str(output_path),
            fps=fps,
            codec='libx264',
            verbose=False,
            logger=None
        )
        
        print(f"✅ Video generation successful: {output_path}")
        print(f"📁 File size: {output_path.stat().st_size} bytes")
        
        return True
        
    except Exception as e:
        print(f"❌ Video generation failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_video_generation()