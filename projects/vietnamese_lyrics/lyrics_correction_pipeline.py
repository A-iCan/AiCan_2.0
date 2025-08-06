#!/usr/bin/env python3
"""
Lyrics Correction Pipeline
Automated pipeline that connects YouTube processing with intelligent lyrics correction.
"""

import os
import sys
import json
import subprocess
import time
from pathlib import Path
from typing import Dict, Optional, List
from automated_lyrics_corrector import VietnameseLyricsCorrector
from vietnamese_lyrics_api import VietnameseLyricsAPI

class LyricsCorrectionPipeline:
    def __init__(self, karaoke_app_path: str = "/Users/nguythe/karaoke-app"):
        self.karaoke_app_path = karaoke_app_path
        self.corrector = VietnameseLyricsCorrector()
        self.api = VietnameseLyricsAPI()
        self.temp_dir = "/tmp/lyrics_correction"
        os.makedirs(self.temp_dir, exist_ok=True)
        
    def monitor_karaoke_requests(self):
        """Monitor incoming karaoke processing requests"""
        print("🎵 Starting Lyrics Correction Pipeline")
        print("📡 Monitoring for karaoke processing requests...")
        
        # Monitor log file for Vietnamese processing attempts
        log_file = os.path.join(self.karaoke_app_path, "server.log")
        
        if not os.path.exists(log_file):
            print(f"⚠️  Log file not found: {log_file}")
            print("💡 Pipeline will work in manual mode")
            return
        
        print(f"👀 Watching: {log_file}")
        
        # Monitor new lines in log file
        with open(log_file, 'r') as f:
            f.seek(0, 2)  # Go to end of file
            
            while True:
                line = f.readline()
                if line:
                    self._process_log_line(line.strip())
                else:
                    time.sleep(1)
    
    def _process_log_line(self, line: str):
        """Process a single log line for Vietnamese processing triggers"""
        # Look for Vietnamese processing attempts
        if "vietnamese-karaoke-processor.py" in line and "Processing:" in line:
            # Extract YouTube URL from log
            import re
            url_match = re.search(r'https://(?:www\.)?youtube\.com/watch\?v=[\w-]+', line)
            if url_match:
                youtube_url = url_match.group()
                print(f"\n🚨 Detected Vietnamese processing request: {youtube_url}")
                self._handle_correction_request(youtube_url)
        
        # Look for lyrics quality issues
        if "lyrics quality too low" in line.lower() or "no vietnamese lyrics found" in line.lower():
            print(f"\n⚠️  Lyrics quality issue detected")
            # Could trigger automatic reprocessing with better sources
    
    def _handle_correction_request(self, youtube_url: str):
        """Handle automatic lyrics correction for a YouTube URL"""
        print(f"🔧 Starting automatic correction for: {youtube_url}")
        
        try:
            # Step 1: Run the corrector
            result = self.corrector.correct_lyrics_automatically(youtube_url)
            
            if result.get("success"):
                print(f"✅ Correction successful!")
                print(f"   Song: {result['song_title']}")
                print(f"   Artist: {result['artist']}")
                print(f"   Confidence: {result['confidence']:.1%}")
                
                # Step 2: Update the karaoke processor with corrected lyrics
                self._update_karaoke_processor(result)
                
                # Step 3: Trigger reprocessing
                self._trigger_reprocessing(youtube_url, result)
                
            else:
                print(f"❌ Correction failed: {result.get('error')}")
                # Try alternative sources
                self._try_alternative_sources(youtube_url)
        
        except Exception as e:
            print(f"💥 Error in correction pipeline: {e}")
    
    def _update_karaoke_processor(self, lyrics_result: Dict):
        """Update the Vietnamese karaoke processor with corrected lyrics"""
        try:
            processor_file = os.path.join(self.karaoke_app_path, "vietnamese-karaoke-processor.py")
            
            if not os.path.exists(processor_file):
                print(f"⚠️  Processor file not found: {processor_file}")
                return
            
            # Read current processor file
            with open(processor_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Update the lyrics database with the corrected lyrics
            song_key = lyrics_result['song_title'].lower()
            new_lyrics = lyrics_result['lyrics']
            
            # Find the lyrics dictionary and add/update the entry
            import re
            pattern = r'(vietnamese_lyrics\s*=\s*{[^}]+})'
            match = re.search(pattern, content, re.DOTALL)
            
            if match:
                lyrics_dict = match.group(1)
                # Add new entry to the dictionary
                new_entry = f'        "{song_key}": """{new_lyrics}""",'
                
                # Insert before the closing brace
                updated_dict = lyrics_dict.replace('}', f'\n{new_entry}\n        }}')
                content = content.replace(lyrics_dict, updated_dict)
                
                # Write back to file
                with open(processor_file, 'w', encoding='utf-8') as f:
                    f.write(content)
                
                print(f"📝 Updated processor with lyrics for: {song_key}")
            
        except Exception as e:
            print(f"💥 Error updating processor: {e}")
    
    def _trigger_reprocessing(self, youtube_url: str, lyrics_result: Dict):
        """Trigger reprocessing of the video with corrected lyrics"""
        try:
            print(f"🔄 Triggering reprocessing...")
            
            # Create a marker file to indicate corrected lyrics are available
            marker_file = os.path.join(self.temp_dir, "lyrics_corrected.json")
            with open(marker_file, 'w') as f:
                json.dump({
                    'url': youtube_url,
                    'timestamp': time.time(),
                    'lyrics_result': lyrics_result
                }, f, indent=2)
            
            print(f"✅ Reprocessing marker created: {marker_file}")
            
        except Exception as e:
            print(f"💥 Error triggering reprocessing: {e}")
    
    def _try_alternative_sources(self, youtube_url: str):
        """Try alternative lyrics sources when automatic correction fails"""
        print(f"🔍 Trying alternative sources for: {youtube_url}")
        
        try:
            # Extract video info for search
            video_info = self.corrector.extract_video_info(youtube_url)
            if not video_info:
                return
            
            title = video_info.get('title', '')
            song_title, artist = self.corrector.clean_title_for_search(title)
            
            # Search all API sources
            search_query = f"{song_title} {artist}".strip()
            api_results = self.api.search_all_sources(search_query)
            
            if api_results:
                best_result = max(api_results, key=lambda x: x.get('confidence', 0))
                print(f"🎯 Found alternative lyrics from {best_result['source']}")
                
                # Convert to corrector format
                corrected_result = {
                    'success': True,
                    'song_title': best_result['track_name'],
                    'artist': best_result['artist_name'],
                    'lyrics': best_result['lyrics'],
                    'source': best_result['source'],
                    'confidence': best_result['confidence']
                }
                
                # Update processor and trigger reprocessing
                self._update_karaoke_processor(corrected_result)
                self._trigger_reprocessing(youtube_url, corrected_result)
                
            else:
                print(f"❌ No alternative sources found")
        
        except Exception as e:
            print(f"💥 Error trying alternatives: {e}")
    
    def correct_url_manually(self, youtube_url: str) -> Dict:
        """Manually correct lyrics for a specific YouTube URL"""
        print(f"🔧 Manual correction for: {youtube_url}")
        
        # Run the automatic corrector
        result = self.corrector.correct_lyrics_automatically(youtube_url)
        
        if result.get("success"):
            # Update the processor
            self._update_karaoke_processor(result)
            print(f"✅ Manual correction completed successfully!")
        else:
            # Try alternative sources
            self._try_alternative_sources(youtube_url)
        
        return result
    
    def get_correction_status(self) -> Dict:
        """Get status of the correction pipeline"""
        return {
            'pipeline_active': True,
            'karaoke_app_path': self.karaoke_app_path,
            'temp_dir': self.temp_dir,
            'corrector_ready': self.corrector is not None,
            'api_ready': self.api is not None,
            'cache_dir': self.api.cache_dir if self.api else None
        }

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Vietnamese Lyrics Correction Pipeline')
    parser.add_argument('--monitor', action='store_true', help='Monitor karaoke requests automatically')
    parser.add_argument('--correct', type=str, help='Manually correct lyrics for YouTube URL')
    parser.add_argument('--status', action='store_true', help='Show pipeline status')
    parser.add_argument('--karaoke-path', type=str, default='/Users/nguythe/karaoke-app', 
                       help='Path to karaoke app directory')
    
    args = parser.parse_args()
    
    pipeline = LyricsCorrectionPipeline(args.karaoke_path)
    
    if args.status:
        status = pipeline.get_correction_status()
        print("\n" + "="*50)
        print("LYRICS CORRECTION PIPELINE STATUS")
        print("="*50)
        for key, value in status.items():
            print(f"{key}: {value}")
    
    elif args.correct:
        result = pipeline.correct_url_manually(args.correct)
        if not result.get("success"):
            print(f"❌ Manual correction failed: {result.get('error')}")
            sys.exit(1)
    
    elif args.monitor:
        try:
            pipeline.monitor_karaoke_requests()
        except KeyboardInterrupt:
            print("\n🛑 Pipeline monitoring stopped")
    
    else:
        parser.print_help()

if __name__ == "__main__":
    main()