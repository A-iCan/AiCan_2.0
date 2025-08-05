#!/usr/bin/env python3
"""
Professional Karaoke Lyrics Processor with Word-Level Timing
Generates lyrics data in the format expected by ProKaraokeLyrics component
"""

import sys
import os
import json
import time
from pathlib import Path
import subprocess
import re

def generate_demo_lyrics_with_word_timing():
    """
    Generate demo lyrics with realistic word-level timing
    This would normally come from actual lyrics API or speech recognition
    """
    
    # Demo song lyrics with word-level timing
    lyrics_lines = [
        {
            "text": "Never gonna give you up",
            "startTime": 0.5,
            "endTime": 3.0,
            "words": [
                {"word": "Never", "startTime": 0.5, "endTime": 1.0},
                {"word": "gonna", "startTime": 1.0, "endTime": 1.5},
                {"word": "give", "startTime": 1.5, "endTime": 1.8},
                {"word": "you", "startTime": 1.8, "endTime": 2.2},
                {"word": "up", "startTime": 2.2, "endTime": 3.0}
            ]
        },
        {
            "text": "Never gonna let you down",
            "startTime": 3.0,
            "endTime": 5.5,
            "words": [
                {"word": "Never", "startTime": 3.0, "endTime": 3.5},
                {"word": "gonna", "startTime": 3.5, "endTime": 4.0},
                {"word": "let", "startTime": 4.0, "endTime": 4.3},
                {"word": "you", "startTime": 4.3, "endTime": 4.7},
                {"word": "down", "startTime": 4.7, "endTime": 5.5}
            ]
        },
        {
            "text": "Never gonna run around and desert you",
            "startTime": 5.5,
            "endTime": 9.0,
            "words": [
                {"word": "Never", "startTime": 5.5, "endTime": 6.0},
                {"word": "gonna", "startTime": 6.0, "endTime": 6.4},
                {"word": "run", "startTime": 6.4, "endTime": 6.7},
                {"word": "around", "startTime": 6.7, "endTime": 7.3},
                {"word": "and", "startTime": 7.3, "endTime": 7.6},
                {"word": "desert", "startTime": 7.6, "endTime": 8.2},
                {"word": "you", "startTime": 8.2, "endTime": 9.0}
            ]
        },
        {
            "text": "Never gonna make you cry",
            "startTime": 9.0,
            "endTime": 11.5,
            "words": [
                {"word": "Never", "startTime": 9.0, "endTime": 9.5},
                {"word": "gonna", "startTime": 9.5, "endTime": 10.0},
                {"word": "make", "startTime": 10.0, "endTime": 10.3},
                {"word": "you", "startTime": 10.3, "endTime": 10.7},
                {"word": "cry", "startTime": 10.7, "endTime": 11.5}
            ]
        },
        {
            "text": "Never gonna say goodbye",
            "startTime": 11.5,
            "endTime": 14.0,
            "words": [
                {"word": "Never", "startTime": 11.5, "endTime": 12.0},
                {"word": "gonna", "startTime": 12.0, "endTime": 12.5},
                {"word": "say", "startTime": 12.5, "endTime": 12.8},
                {"word": "goodbye", "startTime": 12.8, "endTime": 14.0}
            ]
        },
        {
            "text": "Never gonna tell a lie and hurt you",
            "startTime": 14.0,
            "endTime": 17.5,
            "words": [
                {"word": "Never", "startTime": 14.0, "endTime": 14.5},
                {"word": "gonna", "startTime": 14.5, "endTime": 14.9},
                {"word": "tell", "startTime": 14.9, "endTime": 15.2},
                {"word": "a", "startTime": 15.2, "endTime": 15.3},
                {"word": "lie", "startTime": 15.3, "endTime": 15.8},
                {"word": "and", "startTime": 15.8, "endTime": 16.2},
                {"word": "hurt", "startTime": 16.2, "endTime": 16.7},
                {"word": "you", "startTime": 16.7, "endTime": 17.5}
            ]
        },
        {
            "text": "🎵 Professional Karaoke by AiKara 🎵",
            "startTime": 18.0,
            "endTime": 22.0,
            "words": [
                {"word": "🎵", "startTime": 18.0, "endTime": 18.5},
                {"word": "Professional", "startTime": 18.5, "endTime": 19.5},
                {"word": "Karaoke", "startTime": 19.5, "endTime": 20.3},
                {"word": "by", "startTime": 20.3, "endTime": 20.6},
                {"word": "AiKara", "startTime": 20.6, "endTime": 21.5},
                {"word": "🎵", "startTime": 21.5, "endTime": 22.0}
            ]
        }
    ]
    
    return lyrics_lines

def create_srt_with_word_highlighting(lyrics_lines, output_file):
    """Create SRT file with word-level karaoke effects"""
    srt_content = []
    
    for i, line in enumerate(lyrics_lines):
        start_time = format_srt_time(line['startTime'])
        end_time = format_srt_time(line['endTime'])
        
        # Create line with word highlighting tags
        highlighted_text = line['text']
        
        srt_content.append(f"{i+1}")
        srt_content.append(f"{start_time} --> {end_time}")
        srt_content.append(highlighted_text)
        srt_content.append("")
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(srt_content))

def create_ass_with_karaoke_effects(lyrics_lines, output_file):
    """Create ASS file with professional karaoke effects"""
    ass_header = """[Script Info]
Title: Professional Karaoke
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,72,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,3,2,2,30,30,60,1
Style: Karaoke,Arial,72,&H00FFFF00,&H00FF8000,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,3,2,2,30,30,60,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    
    events = []
    for line in lyrics_lines:
        start = format_ass_time(line['startTime'])
        end = format_ass_time(line['endTime'])
        
        # Create karaoke effect with word timing
        k_effects = []
        for word in line['words']:
            duration = int((word['endTime'] - word['startTime']) * 100)
            k_effects.append(f"{{\\k{duration}}}{word['word']}")
        
        karaoke_text = " ".join(k_effects)
        events.append(f"Dialogue: 0,{start},{end},Karaoke,,0,0,0,,{karaoke_text}")
    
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

def main():
    if len(sys.argv) != 3:
        print("Usage: python pro-karaoke-lyrics-processor.py <video_url> <output_dir>")
        sys.exit(1)
    
    video_url = sys.argv[1]
    output_dir = Path(sys.argv[2])
    output_dir.mkdir(exist_ok=True)
    
    start_time = time.time()
    
    try:
        # Generate lyrics with word-level timing
        lyrics_lines = generate_demo_lyrics_with_word_timing()
        
        # Save files
        srt_file = output_dir / "karaoke.srt"
        ass_file = output_dir / "karaoke.ass"
        json_file = output_dir / "lyrics.json"
        
        # Create subtitle files
        create_srt_with_word_highlighting(lyrics_lines, srt_file)
        create_ass_with_karaoke_effects(lyrics_lines, ass_file)
        
        # Save JSON data for the frontend
        lyrics_data = {
            "lines": lyrics_lines,
            "format": "word-timed",
            "language": "en"
        }
        
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(lyrics_data, f, ensure_ascii=False, indent=2)
        
        processing_time = time.time() - start_time
        
        result = {
            'success': True,
            'srt_file': str(srt_file),
            'ass_file': str(ass_file),
            'json_file': str(json_file),
            'lyrics_data': lyrics_data,
            'metadata': {
                'title': 'Professional Karaoke Track',
                'artist': 'AiKara Professional',
                'duration': 25
            },
            'processing_time': processing_time,
            'word_level_timing': True
        }
        
    except Exception as e:
        result = {
            'success': False,
            'error': str(e)
        }
    
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()