#!/usr/bin/env python3
"""
Simple video generation test without text rendering
"""

import tempfile
from pathlib import Path

def test_simple_video():
    try:
        from moviepy.editor import ColorClip
        import numpy as np
        
        print("✅ Simple imports successful")
        
        # Video settings
        duration = 5  # 5 second test
        width, height = 1280, 720
        fps = 24
        
        # Create simple colorful background
        background = ColorClip(
            size=(width, height), 
            color=(102, 126, 234),
            duration=duration
        )
        print("✅ Background created")
        
        # Create test output path
        processing_dir = Path(tempfile.gettempdir()) / "aikara_real_videos"
        processing_dir.mkdir(exist_ok=True)
        output_path = processing_dir / "simple_test.mp4"
        
        # Write video
        print(f"🎬 Writing simple video to: {output_path}")
        background.write_videofile(
            str(output_path),
            fps=fps,
            codec='libx264',
            verbose=False,
            logger=None
        )
        
        print(f"✅ Simple video generation successful: {output_path}")
        print(f"📁 File size: {output_path.stat().st_size} bytes")
        
        return True
        
    except Exception as e:
        print(f"❌ Simple video generation failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_simple_video()