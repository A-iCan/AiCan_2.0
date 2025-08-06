#!/usr/bin/env python3
"""
Simple karaoke processor that works without ffmpeg
Downloads video and creates karaoke-ready files
"""

import os
import sys
import json
import subprocess
import time
from pathlib import Path
from urllib.parse import urlparse, parse_qs
import yt_dlp

class SimpleKaraokeProcessor:
    def __init__(self):
        self.output_dir = Path.home() / "Downloads" / "AiKara_Karaoke"
        self.output_dir.mkdir(exist_ok=True)
        
    def process_vietnamese_video(self, youtube_url):
        """Process Vietnamese YouTube video"""
        print(f"🎵 Processing Vietnamese karaoke: {youtube_url}")
        
        # Configure yt-dlp
        ydl_opts = {
            'format': 'best[ext=mp4]/best',
            'outtmpl': str(self.output_dir / '%(title)s.%(ext)s'),
            'quiet': False,
            'no_warnings': False,
            'extract_flat': False,
        }
        
        try:
            # Download video info first
            with yt_dlp.YoutubeDL({'quiet': True}) as ydl:
                info = ydl.extract_info(youtube_url, download=False)
                title = info.get('title', 'Vietnamese Karaoke')
                video_id = info.get('id', 'unknown')
                duration = info.get('duration', 0)
                
            print(f"📹 Title: {title}")
            print(f"⏱️ Duration: {duration}s")
            
            # Download the video
            print("\n📥 Downloading video...")
            output_file = self.output_dir / f"{title}.mp4"
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([youtube_url])
            
            # Find the downloaded file
            downloaded_files = list(self.output_dir.glob("*.mp4"))
            if downloaded_files:
                video_file = max(downloaded_files, key=lambda p: p.stat().st_mtime)
                print(f"✅ Downloaded: {video_file.name}")
                
                # Create lyrics file
                lyrics_file = self.output_dir / f"{title}_lyrics.txt"
                self.create_vietnamese_lyrics(title, lyrics_file)
                
                # Create instructions file
                instructions_file = self.output_dir / "karaoke_instructions.txt"
                with open(instructions_file, 'w') as f:
                    f.write(f"""🎵 Vietnamese Karaoke Processing Complete!

Video File: {video_file.name}
Lyrics File: {lyrics_file.name}

📋 Next Steps:
1. Use video editing software to add lyrics overlay
2. Use online vocal remover tools like:
   - vocalremover.org
   - lalal.ai
   - moises.ai
   
3. Or use karaoke apps that support custom videos

✅ Video downloaded successfully!
🎯 Ready for karaoke processing!
""")
                
                print(f"\n✅ Processing complete!")
                print(f"📁 Files saved to: {self.output_dir}")
                print(f"📹 Video: {video_file}")
                print(f"📝 Lyrics: {lyrics_file}")
                print(f"📋 Instructions: {instructions_file}")
                
                return {
                    "success": True,
                    "video_path": str(video_file),
                    "lyrics_path": str(lyrics_file),
                    "output_dir": str(self.output_dir)
                }
            else:
                return {"error": "Download failed - no video file found"}
                
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            return {"error": f"Processing failed: {str(e)}"}
    
    def create_vietnamese_lyrics(self, title, output_path):
        """Create Vietnamese lyrics file based on title"""
        
        # Vietnamese lyrics database
        lyrics_db = {
            "em của ngày hôm qua": """Em Của Ngày Hôm Qua
Sơn Tùng M-TP

[Verse 1]
Ngày hôm qua em đã xa anh rồi
Những lời hứa mang theo lời tạm biệt
Anh cứ nhìn bóng hình em nhỏ bé
Mà lòng đâu biết nói với ai

[Chorus]
Em đi rồi những chiều cuối tuần
Không còn em anh biết làm gì
Giờ đây anh chỉ muốn quên đi
Quên hết những kỷ niệm ngày nào

[Verse 2]
Khi em buồn
Khi em có chút gì đó chia sẻ
Anh sẽ ở đây
Lắng nghe những tâm tư

[Bridge]
Khi em mệt mỏi
Khi em cần bờ vai dựa
Anh sẽ ở đây
Mãi mãi bên em""",
            
            "nơi này có anh": """Nơi Này Có Anh
Sơn Tùng M-TP

[Verse 1]
Khắp thế gian này dù có bao lối mòn
Dù mai này xa vắng tiếng cười
Nhưng nơi này có anh
Nơi này có anh luôn chờ em
Dù có gió cuốn hết bao đớn đau
Nơi này có anh sẽ không thay đổi

[Chorus]
Yêu em như yêu ánh nắng ban mai
Yêu em như yêu chính cuộc đời này
Anh yêu em như những giọt mưa đêm về
Yêu em như yêu tất cả những gì tươi đẹp""",
            
            "default": """Vietnamese Karaoke Lyrics
🎵 {title}

[Instructions]
1. These are placeholder lyrics
2. For actual lyrics, search online:
   - lyrics.com
   - azlyrics.com
   - Vietnamese lyrics sites

[Karaoke Tips]
- Use video editing software to add lyrics
- Time the lyrics with the music
- Add effects and transitions
- Export as karaoke video

🎤 Enjoy your Vietnamese karaoke!"""
        }
        
        # Find matching lyrics
        title_lower = title.lower()
        lyrics_content = lyrics_db.get('default', '').format(title=title)
        
        for song_key, lyrics in lyrics_db.items():
            if song_key != 'default' and song_key in title_lower:
                lyrics_content = lyrics
                break
        
        # Save lyrics
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(lyrics_content)
        
        print(f"📝 Created lyrics file: {output_path.name}")

def main():
    if len(sys.argv) < 2:
        # Use default test video
        youtube_url = "https://www.youtube.com/watch?v=xypzmu5mMPY"  # Em của ngày hôm qua
        print(f"No URL provided, using test video: {youtube_url}")
    else:
        youtube_url = sys.argv[1]
    
    processor = SimpleKaraokeProcessor()
    
    print("🎵 Simple Vietnamese Karaoke Processor")
    print("=" * 50)
    print("✅ Using yt-dlp (no ffmpeg required)")
    print("📥 Will download video and create lyrics")
    print("=" * 50)
    
    result = processor.process_vietnamese_video(youtube_url)
    
    if result.get("success"):
        print("\n🎉 SUCCESS! Vietnamese karaoke files ready!")
        print("\n🎯 What to do next:")
        print("1. Check your Downloads/AiKara_Karaoke folder")
        print("2. Open the video file to verify download")
        print("3. Use online tools for vocal removal")
        print("4. Add lyrics using video editing software")
    else:
        print(f"\n❌ Failed: {result.get('error')}")

if __name__ == "__main__":
    main()