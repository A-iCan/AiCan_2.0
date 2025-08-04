#!/usr/bin/env python3
"""Test YouTube download functionality"""

import yt_dlp
import tempfile
import os

def test_youtube_download():
    """Test basic YouTube download functionality"""
    # Use a reliable test video
    test_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"  # Rick Roll - always available
    
    print(f"Testing YouTube download with: {test_url}")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        output_path = os.path.join(temp_dir, "test_audio.%(ext)s")
        
        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': output_path,
            'extractaudio': True,
            'audioformat': 'wav',
            'audioquality': 192,
            'noplaylist': True,
            'verbose': True
        }
        
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                print("Attempting download...")
                ydl.download([test_url])
                
                # Check if file was created
                files = os.listdir(temp_dir)
                print(f"Files created: {files}")
                
                if files:
                    print("✅ Download successful!")
                    return True
                else:
                    print("❌ No files created")
                    return False
                    
        except Exception as e:
            print(f"❌ Download failed: {e}")
            return False

if __name__ == "__main__":
    test_youtube_download()