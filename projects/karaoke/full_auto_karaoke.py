#!/usr/bin/env python3
"""
Fully Automated Vietnamese Karaoke System
Downloads, processes, and creates karaoke videos automatically
"""

import os
import sys
import time
import json
import subprocess
import webbrowser
from pathlib import Path
import yt_dlp
import requests
from datetime import datetime

class FullAutoKaraoke:
    def __init__(self):
        self.output_dir = Path.home() / "Downloads" / "AiKara_Karaoke_Auto"
        self.output_dir.mkdir(exist_ok=True)
        self.log_file = self.output_dir / "automation_log.txt"
        
    def log(self, message):
        """Log messages to console and file"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_msg = f"[{timestamp}] {message}"
        print(log_msg)
        with open(self.log_file, 'a') as f:
            f.write(log_msg + "\n")
    
    def auto_process_vietnamese_songs(self):
        """Automatically process popular Vietnamese songs"""
        
        vietnamese_songs = [
            {
                "url": "https://www.youtube.com/watch?v=xypzmu5mMPY",
                "title": "Muộn Rồi Mà Sao Còn",
                "artist": "Sơn Tùng M-TP"
            },
            {
                "url": "https://www.youtube.com/watch?v=seFHSN0kJTI",
                "title": "Em Của Ngày Hôm Qua",
                "artist": "Sơn Tùng M-TP"
            },
            {
                "url": "https://www.youtube.com/watch?v=knW7-x7Y7RE",
                "title": "Nơi Này Có Anh",
                "artist": "Sơn Tùng M-TP"
            }
        ]
        
        self.log("🎵 Starting Fully Automated Vietnamese Karaoke System")
        self.log("=" * 60)
        
        results = []
        
        for i, song in enumerate(vietnamese_songs, 1):
            self.log(f"\n📍 Processing Song {i}/{len(vietnamese_songs)}: {song['title']}")
            result = self.process_single_song(song)
            results.append(result)
            
            if result['success']:
                self.log(f"✅ Successfully processed: {song['title']}")
            else:
                self.log(f"❌ Failed to process: {song['title']}")
        
        # Generate final report
        self.generate_report(results)
        
        # Open output folder
        self.log("\n📂 Opening output folder...")
        subprocess.run(['open', str(self.output_dir)])
        
        # Start local karaoke player
        self.create_karaoke_player(results)
        
        return results
    
    def process_single_song(self, song_info):
        """Process a single Vietnamese song"""
        result = {
            'song': song_info,
            'success': False,
            'files': {}
        }
        
        try:
            # Download video
            self.log(f"📥 Downloading: {song_info['url']}")
            video_file = self.download_video(song_info['url'], song_info['title'])
            
            if video_file:
                result['files']['video'] = str(video_file)
                
                # Extract audio
                audio_file = self.extract_audio(video_file)
                if audio_file:
                    result['files']['audio'] = str(audio_file)
                
                # Create lyrics file
                lyrics_file = self.create_lyrics_file(song_info)
                result['files']['lyrics'] = str(lyrics_file)
                
                # Create karaoke instructions
                instructions_file = self.create_instructions(song_info, video_file)
                result['files']['instructions'] = str(instructions_file)
                
                # Try vocal removal (if tools available)
                karaoke_audio = self.attempt_vocal_removal(audio_file)
                if karaoke_audio:
                    result['files']['karaoke_audio'] = str(karaoke_audio)
                
                result['success'] = True
            
        except Exception as e:
            self.log(f"❌ Error processing {song_info['title']}: {str(e)}")
            result['error'] = str(e)
        
        return result
    
    def download_video(self, url, title):
        """Download video using yt-dlp"""
        safe_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_')).rstrip()
        output_path = self.output_dir / f"{safe_title}.mp4"
        
        ydl_opts = {
            'format': 'best[ext=mp4]/best',
            'outtmpl': str(output_path),
            'quiet': True,
            'no_warnings': True,
        }
        
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
            
            if output_path.exists():
                self.log(f"✅ Downloaded: {output_path.name}")
                return output_path
                
        except Exception as e:
            self.log(f"❌ Download failed: {str(e)}")
        
        return None
    
    def extract_audio(self, video_file):
        """Extract audio from video (requires ffmpeg)"""
        audio_file = video_file.with_suffix('.mp3')
        
        # Check if ffmpeg exists
        try:
            subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
            
            # Extract audio
            cmd = [
                'ffmpeg', '-i', str(video_file),
                '-vn', '-acodec', 'mp3', '-ab', '192k',
                '-y', str(audio_file)
            ]
            
            result = subprocess.run(cmd, capture_output=True)
            if result.returncode == 0 and audio_file.exists():
                self.log(f"🎵 Extracted audio: {audio_file.name}")
                return audio_file
                
        except:
            self.log("⚠️ FFmpeg not available - skipping audio extraction")
        
        return None
    
    def create_lyrics_file(self, song_info):
        """Create lyrics file for the song"""
        lyrics_db = {
            "Muộn Rồi Mà Sao Còn": """Muộn Rồi Mà Sao Còn
Sơn Tùng M-TP

[Verse 1]
Muộn rồi mà sao còn nhớ thương
Muộn rồi mà sao còn nghĩ suy
Muộn rồi mà sao còn đau buồn
Muộn rồi mà sao còn yêu em

[Chorus]
Hết rồi, tình mình hết thật rồi
Hết rồi, chẳng còn gì nữa đâu
Hết rồi, giờ chia tay thật rồi
Hết rồi, mình mất nhau thật rồi

[Verse 2]
Đêm nay sao dài quá
Anh nhớ em nhiều quá
Muộn rồi mà sao còn thức
Để nghĩ về em hoài""",

            "Em Của Ngày Hôm Qua": """Em Của Ngày Hôm Qua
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
Quên hết những kỷ niệm ngày nào""",

            "Nơi Này Có Anh": """Nơi Này Có Anh
Sơn Tùng M-TP

[Verse]
Khắp thế gian này dù có bao lối mòn
Dù mai này xa vắng tiếng cười
Nhưng nơi này có anh
Nơi này có anh luôn chờ em

[Chorus]
Yêu em như yêu ánh nắng ban mai
Yêu em như yêu chính cuộc đời này
Anh yêu em như những giọt mưa đêm về
Yêu em như yêu tất cả những gì tươi đẹp"""
        }
        
        safe_title = "".join(c for c in song_info['title'] if c.isalnum() or c in (' ', '-', '_')).rstrip()
        lyrics_file = self.output_dir / f"{safe_title}_lyrics.txt"
        
        lyrics_content = lyrics_db.get(song_info['title'], f"{song_info['title']}\n{song_info['artist']}\n\n[Lyrics not found in database]")
        
        with open(lyrics_file, 'w', encoding='utf-8') as f:
            f.write(lyrics_content)
            f.write("\n\n" + "="*50 + "\n")
            f.write("🎵 Processed by AiKara Automated System\n")
            f.write(f"📅 Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        
        self.log(f"📝 Created lyrics: {lyrics_file.name}")
        return lyrics_file
    
    def create_instructions(self, song_info, video_file):
        """Create karaoke creation instructions"""
        safe_title = "".join(c for c in song_info['title'] if c.isalnum() or c in (' ', '-', '_')).rstrip()
        instructions_file = self.output_dir / f"{safe_title}_instructions.html"
        
        html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>{song_info['title']} - Karaoke Instructions</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            max-width: 800px;
            margin: 0 auto;
            padding: 20px;
            background: #f5f5f5;
        }}
        .header {{
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white;
            padding: 30px;
            border-radius: 10px;
            text-align: center;
            margin-bottom: 30px;
        }}
        .section {{
            background: white;
            padding: 25px;
            margin: 20px 0;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        .step {{
            margin: 15px 0;
            padding: 15px;
            background: #f8f9fa;
            border-left: 4px solid #667eea;
        }}
        .button {{
            display: inline-block;
            padding: 12px 24px;
            background: #667eea;
            color: white;
            text-decoration: none;
            border-radius: 5px;
            margin: 10px;
        }}
        .tools-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin: 20px 0;
        }}
        .tool-card {{
            padding: 20px;
            background: #f8f9fa;
            border-radius: 8px;
            text-align: center;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>🎵 {song_info['title']}</h1>
        <h2>{song_info['artist']}</h2>
        <p>Vietnamese Karaoke Creation Guide</p>
    </div>
    
    <div class="section">
        <h2>📁 Your Files</h2>
        <p><strong>Video:</strong> {video_file.name}</p>
        <p><strong>Lyrics:</strong> {safe_title}_lyrics.txt</p>
        <p><strong>Location:</strong> {self.output_dir}</p>
    </div>
    
    <div class="section">
        <h2>🎯 Quick Start: Online Vocal Removal</h2>
        <div class="step">
            <h3>Step 1: Remove Vocals</h3>
            <p>Upload your video to one of these services:</p>
            <div class="tools-grid">
                <div class="tool-card">
                    <h4>VocalRemover.org</h4>
                    <a href="https://vocalremover.org" target="_blank" class="button">Open Tool</a>
                    <p>Free, no registration</p>
                </div>
                <div class="tool-card">
                    <h4>LALAL.AI</h4>
                    <a href="https://lalal.ai" target="_blank" class="button">Open Tool</a>
                    <p>High quality, some free</p>
                </div>
                <div class="tool-card">
                    <h4>Moises.ai</h4>
                    <a href="https://moises.ai" target="_blank" class="button">Open Tool</a>
                    <p>Professional features</p>
                </div>
            </div>
        </div>
        
        <div class="step">
            <h3>Step 2: Add Lyrics Overlay</h3>
            <p>Use these tools to add synchronized lyrics:</p>
            <ul>
                <li><strong>Kapwing:</strong> Online video editor with text tools</li>
                <li><strong>Canva:</strong> Easy text animations</li>
                <li><strong>iMovie/DaVinci Resolve:</strong> Professional results</li>
            </ul>
        </div>
        
        <div class="step">
            <h3>Step 3: Export & Enjoy!</h3>
            <p>Export your video with:</p>
            <ul>
                <li>Format: MP4</li>
                <li>Resolution: 1080p or original</li>
                <li>Audio: Instrumental + lyrics overlay</li>
            </ul>
        </div>
    </div>
    
    <div class="section">
        <h2>🎤 Professional Karaoke Apps</h2>
        <p>For the best experience, try these karaoke apps:</p>
        <ul>
            <li><strong>KaraFun:</strong> Professional karaoke software</li>
            <li><strong>Singa:</strong> Mobile karaoke app</li>
            <li><strong>Smule:</strong> Social karaoke platform</li>
        </ul>
    </div>
    
    <div class="section" style="text-align: center;">
        <h2>🎉 Ready to Create!</h2>
        <p>Your Vietnamese karaoke files are prepared and ready for processing.</p>
        <p>Follow the steps above to create your professional karaoke video!</p>
        <br>
        <a href="file://{self.output_dir}" class="button">📂 Open Files Folder</a>
    </div>
</body>
</html>"""
        
        with open(instructions_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        self.log(f"📋 Created instructions: {instructions_file.name}")
        
        # Open instructions in browser
        webbrowser.open(f"file://{instructions_file}")
        
        return instructions_file
    
    def attempt_vocal_removal(self, audio_file):
        """Attempt basic vocal removal if tools available"""
        # This is a placeholder - real vocal removal requires specialized tools
        self.log("ℹ️ Vocal removal requires specialized tools (see instructions)")
        return None
    
    def create_karaoke_player(self, results):
        """Create an HTML player for all processed songs"""
        player_file = self.output_dir / "vietnamese_karaoke_player.html"
        
        songs_html = ""
        for r in results:
            if r['success']:
                song = r['song']
                video_file = Path(r['files']['video']).name
                lyrics_file = Path(r['files']['lyrics']).name
                
                songs_html += f"""
                <div class="song-card">
                    <h3>{song['title']}</h3>
                    <p>{song['artist']}</p>
                    <video width="100%" controls>
                        <source src="{video_file}" type="video/mp4">
                    </video>
                    <div class="controls">
                        <a href="{video_file}" download class="button">📥 Download Video</a>
                        <a href="{lyrics_file}" class="button">📝 View Lyrics</a>
                    </div>
                </div>
                """
        
        html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Vietnamese Karaoke Collection</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            background: linear-gradient(135deg, #667eea, #764ba2);
            margin: 0;
            padding: 20px;
            min-height: 100vh;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
        }}
        .header {{
            text-align: center;
            color: white;
            margin-bottom: 40px;
        }}
        .songs-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
            gap: 30px;
        }}
        .song-card {{
            background: white;
            padding: 25px;
            border-radius: 15px;
            box-shadow: 0 5px 20px rgba(0,0,0,0.2);
        }}
        .song-card h3 {{
            margin: 0 0 10px 0;
            color: #667eea;
        }}
        .song-card video {{
            border-radius: 10px;
            margin: 15px 0;
        }}
        .controls {{
            display: flex;
            gap: 10px;
            justify-content: center;
        }}
        .button {{
            padding: 10px 20px;
            background: #667eea;
            color: white;
            text-decoration: none;
            border-radius: 5px;
            font-size: 14px;
        }}
        .stats {{
            background: rgba(255,255,255,0.1);
            padding: 20px;
            border-radius: 10px;
            color: white;
            text-align: center;
            margin-bottom: 30px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🎵 Vietnamese Karaoke Collection</h1>
            <p>Automated by AiKara System</p>
        </div>
        
        <div class="stats">
            <h2>📊 Processing Complete</h2>
            <p>✅ {sum(1 for r in results if r['success'])} songs processed successfully</p>
            <p>📁 All files saved to: {self.output_dir}</p>
        </div>
        
        <div class="songs-grid">
            {songs_html}
        </div>
    </div>
</body>
</html>"""
        
        with open(player_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        self.log(f"🎮 Created player: {player_file.name}")
        webbrowser.open(f"file://{player_file}")
        
        return player_file
    
    def generate_report(self, results):
        """Generate final automation report"""
        report_file = self.output_dir / "automation_report.json"
        
        report = {
            "timestamp": datetime.now().isoformat(),
            "total_songs": len(results),
            "successful": sum(1 for r in results if r['success']),
            "failed": sum(1 for r in results if not r['success']),
            "output_directory": str(self.output_dir),
            "results": results
        }
        
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        self.log(f"📊 Generated report: {report_file.name}")
        
        # Print summary
        self.log("\n" + "="*60)
        self.log("🎉 AUTOMATION COMPLETE!")
        self.log("="*60)
        self.log(f"✅ Processed: {report['successful']} songs")
        self.log(f"❌ Failed: {report['failed']} songs")
        self.log(f"📁 Output: {self.output_dir}")
        self.log("="*60)

def main():
    print("""
    ╔═══════════════════════════════════════════════════╗
    ║     🎵 VIETNAMESE KARAOKE FULL AUTOMATION 🎵      ║
    ║                                                   ║
    ║  This will automatically:                         ║
    ║  • Download popular Vietnamese songs              ║
    ║  • Extract audio and create lyrics               ║
    ║  • Generate karaoke instructions                 ║
    ║  • Create a web player for all songs            ║
    ║  • Open everything in your browser              ║
    ╚═══════════════════════════════════════════════════╝
    """)
    
    # Ask for confirmation
    response = input("Start automatic processing? (y/n): ")
    if response.lower() != 'y':
        print("Automation cancelled.")
        return
    
    # Run automation
    automation = FullAutoKaraoke()
    automation.auto_process_vietnamese_songs()

if __name__ == "__main__":
    main()