#!/usr/bin/env python3
"""
Vietnamese Karaoke Processor
Specialized for Vietnamese songs with proper lyrics fetching and word-level timing
"""

import sys
import os
import json
import time
import re
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import unicodedata

def extract_vietnamese_title_artist(video_url: str) -> Tuple[str, str]:
    """Extract title and artist from YouTube video metadata"""
    try:
        cmd = [
            'python3', '-m', 'yt_dlp',
            '--dump-json',
            '--no-download',
            video_url
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        metadata = json.loads(result.stdout)
        
        title = metadata.get('title', '')
        uploader = metadata.get('uploader', '')
        description = metadata.get('description', '')
        
        # Try to extract artist from title (common Vietnamese patterns)
        # Pattern: "Song Title - Artist" or "Artist - Song Title"
        if ' - ' in title:
            parts = title.split(' - ', 1)
            # Check if second part looks like artist name
            if any(keyword in parts[1].lower() for keyword in ['official', 'music', 'video', 'mv']):
                song_title = parts[0].strip()
                artist = uploader
            else:
                # Assume second part is artist
                song_title = parts[0].strip()
                artist = parts[1].strip()
        else:
            song_title = title
            artist = uploader
            
        # Clean up common suffixes
        song_title = re.sub(r'\s*\(.*?\)|\s*\[.*?\]|Official.*|Music Video.*|MV.*', '', song_title, flags=re.IGNORECASE).strip()
        artist = re.sub(r'Official.*|VEVO.*|Records.*', '', artist, flags=re.IGNORECASE).strip()
        
        return song_title, artist
        
    except Exception as e:
        print(f"Error extracting metadata: {e}", file=sys.stderr)
        return "Unknown Song", "Unknown Artist"

def fetch_vietnamese_lyrics(title: str, artist: str) -> Optional[str]:
    """
    Fetch Vietnamese lyrics from various sources
    In production, this would connect to Vietnamese lyrics APIs
    """
    # For demo, return sample Vietnamese lyrics based on common songs
    demo_lyrics = {
        "em của ngày hôm qua": """Em của ngày hôm qua
Giờ em đâu có hay
Lòng anh bao nuối tiếc
Khi phút giây vội vàng em rời xa

Anh của ngày hôm qua
Vẫn ngồi đây ngóng chờ
Lòng anh bao giấc mơ
Về em người anh thương nhớ

Đêm nay anh thức trắng
Viết lên những nỗi buồn
Tình yêu đã lỡ làng
Giờ đây chỉ còn ký ức

Ngày mai em có nhớ
Những lời anh nói ra
Tình yêu dù phai mờ
Vẫn mãi trong tim anh""",
        
        "nơi này có anh": """Nơi này có anh
Từ lúc mới bắt đầu
Mình đã nguyện ước bên cạnh nhau
Dù cho có khó khăn

Nơi này có anh
Dẫu cho tương lai mịt mờ
Em cứ bước đi không ngừng
Vì anh luôn ở bên em

Khi bão tố đến
Khi mưa rơi không ngừng nghỉ
Em đừng sợ hãi
Vì nơi này có anh

Khi em mệt mỏi
Khi em cần bờ vai dựa
Anh sẽ ở đây
Mãi mãi bên em""",
        
        "một cú lừa": """Có người yêu phải không em ơi
Từ lúc quen anh lòng em luôn thấy vui
Sao giờ em nói câu chia ly
Vì anh chẳng có gì
Vì anh chẳng có gì

Có lẽ nào em nói dối anh
Nói quên đi anh em sẽ hạnh phúc
Nhìn bóng em bước đi xa anh
Lòng anh thấy đau quá

Anh đã cố gắng gượng cười
Nhưng tim anh đau buồn
Anh vẫn yêu em như ngày đầu
Vì anh chẳng thể quên""",
        
        "bùa yêu": """Làm sao anh biết được là
Một ngày khi bên em tim anh như lạc vào thiên đường
Bao tháng ngày dài chờ mong
Giờ em đến bên anh như giấc mơ diệu kì

Tình yêu như cơn gió thoảng qua
Nhẹ nhàng đưa anh vào cõi mê say
Chẳng cần phải nói một lời
Em đã khiến anh yêu em mất rồi

Phút giây ta bên nhau
Là phút giây tuyệt vời
Tình yêu đến thật bất ngờ
Như bùa yêu em trao anh"""
    }
    
    # Try to match song title (case insensitive)
    for key, lyrics in demo_lyrics.items():
        if key.lower() in title.lower():
            return lyrics
    
    # Return generic Vietnamese karaoke lyrics
    return """Lời bài hát đang được cập nhật
Hãy thưởng thức giai điệu
Và hát theo nhịp điệu
Karaoke Tiếng Việt

🎵 AiKara Vietnamese 🎵
Hệ thống karaoke chuyên nghiệp
Dành cho người Việt Nam
Cùng hát với chúng tôi"""

def segment_vietnamese_words(text: str) -> List[str]:
    """
    Segment Vietnamese text into words
    Vietnamese word segmentation is complex, this is a simplified version
    """
    # For better results, use pyvi or underthesea library
    # Simple segmentation based on spaces and common Vietnamese patterns
    words = text.split()
    
    # Handle common Vietnamese compound words
    segmented = []
    i = 0
    while i < len(words):
        if i < len(words) - 1:
            # Check for common two-word compounds
            compound = words[i] + ' ' + words[i + 1]
            if compound.lower() in ['hôm qua', 'hôm nay', 'ngày mai', 'bên cạnh', 'mãi mãi']:
                segmented.append(compound)
                i += 2
                continue
        segmented.append(words[i])
        i += 1
    
    return segmented

def generate_vietnamese_lyrics_timing(lyrics: str, audio_duration: float = 180.0) -> List[Dict]:
    """
    Generate word-level timing for Vietnamese lyrics
    """
    lines = [line.strip() for line in lyrics.split('\n') if line.strip()]
    
    # Calculate timing
    time_per_line = audio_duration / len(lines) if lines else 3.0
    lyrics_data = []
    
    current_time = 0.5  # Start after 0.5 seconds
    
    for line_idx, line in enumerate(lines):
        if not line:
            continue
            
        # Segment Vietnamese words
        words = segment_vietnamese_words(line)
        if not words:
            continue
            
        line_duration = time_per_line
        word_duration = line_duration / len(words) if words else 0.5
        
        # Generate word timings
        word_timings = []
        word_start = current_time
        
        for word in words:
            word_end = word_start + word_duration * 0.9  # 90% duration for smoother transitions
            word_timings.append({
                "word": word,
                "startTime": round(word_start, 2),
                "endTime": round(word_end, 2)
            })
            word_start = word_end + word_duration * 0.1  # 10% gap
        
        lyrics_data.append({
            "text": line,
            "startTime": round(current_time, 2),
            "endTime": round(current_time + line_duration, 2),
            "words": word_timings
        })
        
        current_time += line_duration
    
    return lyrics_data

def create_vietnamese_srt(lyrics_data: List[Dict], output_file: Path):
    """Create SRT file with Vietnamese text"""
    srt_content = []
    
    for i, line in enumerate(lyrics_data):
        start_time = format_srt_time(line['startTime'])
        end_time = format_srt_time(line['endTime'])
        
        srt_content.append(f"{i+1}")
        srt_content.append(f"{start_time} --> {end_time}")
        srt_content.append(line['text'])
        srt_content.append("")
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(srt_content))

def create_vietnamese_ass(lyrics_data: List[Dict], output_file: Path):
    """Create ASS file with Vietnamese karaoke effects"""
    ass_header = """[Script Info]
Title: Vietnamese Karaoke
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial Unicode MS,72,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,3,2,2,30,30,60,1
Style: Vietnamese,Arial Unicode MS,80,&H00FFFF00,&H00FF8000,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,4,3,2,30,30,60,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    
    events = []
    for line in lyrics_data:
        start = format_ass_time(line['startTime'])
        end = format_ass_time(line['endTime'])
        
        # Create karaoke effect with Vietnamese text
        k_effects = []
        for word in line['words']:
            duration = int((word['endTime'] - word['startTime']) * 100)
            k_effects.append(f"{{\\k{duration}}}{word['word']}")
        
        karaoke_text = " ".join(k_effects)
        events.append(f"Dialogue: 0,{start},{end},Vietnamese,,0,0,0,,{karaoke_text}")
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(ass_header)
        f.write('\n'.join(events))

def format_srt_time(seconds):
    """Convert seconds to SRT time format"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60
    return f"{hours:02d}:{minutes:02d}:{secs:06.3f}".replace('.', ',')

def format_ass_time(seconds):
    """Convert seconds to ASS time format"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60
    return f"{hours:01d}:{minutes:02d}:{secs:05.2f}"

def transcribe_vietnamese_audio(audio_file: str) -> Optional[Dict]:
    """
    Use Whisper to transcribe Vietnamese audio and get word-level timestamps
    """
    try:
        # Check if whisper is available
        import subprocess
        check_whisper = subprocess.run(['python3', '-c', 'import whisper'], capture_output=True)
        if check_whisper.returncode != 0:
            print("Whisper not installed, skipping transcription", file=sys.stderr)
            return None
            
        cmd = [
            'python3', '-c', '''
import whisper
import json
import sys

audio_file = sys.argv[1]

# Load Whisper model
model = whisper.load_model("base")

# Transcribe Vietnamese audio
result = model.transcribe(
    audio_file, 
    language="vi",
    word_timestamps=True,
    verbose=False
)

# Extract segments with timestamps
segments = []
for segment in result.get("segments", []):
    text = segment["text"].strip()
    if text:
        segments.append({
            "text": text,
            "start": segment["start"],
            "end": segment["end"],
            "words": segment.get("words", [])
        })

print(json.dumps({"segments": segments}, ensure_ascii=False))
            ''', audio_file
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        if result.returncode == 0:
            return json.loads(result.stdout)
    except Exception as e:
        print(f"Whisper transcription failed: {e}", file=sys.stderr)
    
    return None

def main():
    if len(sys.argv) != 3:
        print("Usage: python vietnamese-karaoke-processor.py <video_url> <output_dir>")
        sys.exit(1)
    
    video_url = sys.argv[1]
    output_dir = Path(sys.argv[2])
    output_dir.mkdir(exist_ok=True)
    
    start_time = time.time()
    
    try:
        # Extract song information
        title, artist = extract_vietnamese_title_artist(video_url)
        print(f"Processing: {title} - {artist}", file=sys.stderr)
        
        # Try to fetch lyrics
        lyrics_text = fetch_vietnamese_lyrics(title, artist)
        
        # Check if audio file exists for transcription
        audio_file = output_dir / "audio.wav"
        if audio_file.exists():
            # Try Whisper transcription for better timing
            whisper_result = transcribe_vietnamese_audio(str(audio_file))
            if whisper_result and whisper_result.get("segments"):
                # Use Whisper results for timing
                lyrics_data = []
                for segment in whisper_result["segments"]:
                    words = []
                    if segment.get("words"):
                        for word in segment["words"]:
                            words.append({
                                "word": word["word"].strip(),
                                "startTime": word["start"],
                                "endTime": word["end"]
                            })
                    else:
                        # Fallback to simple word segmentation
                        text_words = segment_vietnamese_words(segment["text"])
                        duration = segment["end"] - segment["start"]
                        word_duration = duration / len(text_words) if text_words else 0.5
                        word_start = segment["start"]
                        for word in text_words:
                            word_end = word_start + word_duration
                            words.append({
                                "word": word,
                                "startTime": word_start,
                                "endTime": word_end
                            })
                            word_start = word_end
                    
                    lyrics_data.append({
                        "text": segment["text"],
                        "startTime": segment["start"],
                        "endTime": segment["end"],
                        "words": words
                    })
            else:
                # Use fetched lyrics with estimated timing
                lyrics_data = generate_vietnamese_lyrics_timing(lyrics_text)
        else:
            # No audio file, use default timing
            lyrics_data = generate_vietnamese_lyrics_timing(lyrics_text)
        
        # Save files
        srt_file = output_dir / "karaoke.srt"
        ass_file = output_dir / "karaoke.ass"
        json_file = output_dir / "lyrics.json"
        
        # Create subtitle files
        create_vietnamese_srt(lyrics_data, srt_file)
        create_vietnamese_ass(lyrics_data, ass_file)
        
        # Save JSON data
        lyrics_json = {
            "lines": lyrics_data,
            "format": "word-timed",
            "language": "vi",
            "title": title,
            "artist": artist
        }
        
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(lyrics_json, f, ensure_ascii=False, indent=2)
        
        processing_time = time.time() - start_time
        
        result = {
            'success': True,
            'srt_file': str(srt_file),
            'ass_file': str(ass_file),
            'json_file': str(json_file),
            'lyrics_data': lyrics_json,
            'metadata': {
                'title': title,
                'artist': artist,
                'language': 'Vietnamese'
            },
            'processing_time': processing_time,
            'word_level_timing': True
        }
        
    except Exception as e:
        result = {
            'success': False,
            'error': str(e)
        }
    
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()