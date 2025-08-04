#!/usr/bin/env python3
"""
Professional Karaoke Video Generator
High-quality video generation with synchronized lyrics and visual effects
"""

import asyncio
import logging
import tempfile
import subprocess
import numpy as np
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
import json
import time
import hashlib
from PIL import Image, ImageDraw, ImageFont
import cv2

class KaraokeVideoGenerator:
    """Professional video generator for karaoke with synchronized lyrics"""
    
    def __init__(self, cache_dir: str = None, quality: str = 'hd'):
        self.cache_dir = Path(cache_dir or "video_cache")
        self.cache_dir.mkdir(exist_ok=True)
        
        # Video quality settings
        self.quality_settings = {
            'sd': {
                'width': 1280,
                'height': 720,
                'fps': 24,
                'bitrate': '2M',
                'codec': 'libx264'
            },
            'hd': {
                'width': 1920,
                'height': 1080,
                'fps': 30,
                'bitrate': '5M',
                'codec': 'libx264'
            },
            'ultra': {
                'width': 3840,
                'height': 2160,
                'fps': 60,
                'bitrate': '15M',
                'codec': 'libx265'
            }
        }
        
        self.current_quality = self.quality_settings.get(quality, self.quality_settings['hd'])
        
        # Setup logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
        
        # Font settings for different languages
        self.font_settings = {
            'vietnamese': {
                'primary_font': 'Arial Unicode MS',
                'fallback_fonts': ['DejaVu Sans', 'Noto Sans CJK', 'Arial'],
                'title_size': 72,
                'lyrics_size': 48,
                'artist_size': 36
            },
            'english': {
                'primary_font': 'Arial Bold',
                'fallback_fonts': ['Helvetica', 'DejaVu Sans'],
                'title_size': 80,
                'lyrics_size': 52,
                'artist_size': 40
            }
        }
        
        # Visual themes
        self.visual_themes = {
            'vietnamese_modern': {
                'background_color': (67, 126, 234),  # Beautiful blue
                'gradient_end': (118, 75, 162),      # Purple
                'text_color': (255, 255, 255),       # White
                'highlight_color': (255, 215, 0),    # Gold
                'accent_color': (16, 185, 129)       # Green
            },
            'classic': {
                'background_color': (30, 30, 50),
                'gradient_end': (60, 60, 100),
                'text_color': (255, 255, 255),
                'highlight_color': (255, 100, 100),
                'accent_color': (100, 200, 255)
            },
            'warm': {
                'background_color': (180, 120, 60),
                'gradient_end': (220, 180, 120),
                'text_color': (255, 255, 255),
                'highlight_color': (255, 200, 100),
                'accent_color': (200, 100, 50)
            }
        }
        
        # Processing statistics
        self.stats = {
            'total_generated': 0,
            'successful_generations': 0,
            'average_generation_time': 0,
            'cache_hits': 0
        }
    
    def get_cache_key(self, song_data: Dict[str, Any], theme: str) -> str:
        """Generate cache key for video generation"""
        key_data = f"{song_data.get('title', '')}_{song_data.get('artist', '')}_{theme}_{self.current_quality['width']}x{self.current_quality['height']}"
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def detect_language(self, text: str) -> str:
        """Detect language for appropriate font selection"""
        vietnamese_chars = set('àáảãạăắằẳẵặâấầẩẫậèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵđ')
        
        if any(char.lower() in vietnamese_chars for char in text):
            return 'vietnamese'
        return 'english'
    
    def get_font_path(self, language: str, size: int, weight: str = 'normal') -> Tuple[str, int]:
        """Get appropriate font path and size for language"""
        font_config = self.font_settings.get(language, self.font_settings['english'])
        
        # Try to find available fonts
        possible_fonts = [font_config['primary_font']] + font_config['fallback_fonts']
        
        for font_name in possible_fonts:
            try:
                # On macOS, try system fonts
                if font_name == 'Arial Unicode MS':
                    font_path = '/System/Library/Fonts/Arial Unicode.ttf'
                elif font_name == 'Arial':
                    font_path = '/System/Library/Fonts/Arial.ttf'
                elif font_name == 'Helvetica':
                    font_path = '/System/Library/Fonts/Helvetica.ttc'
                else:
                    font_path = font_name  # Let PIL handle it
                
                return font_path, size
            except:
                continue
        
        # Fallback to default
        return 'arial.ttf', size
    
    def create_gradient_background(self, width: int, height: int, theme: Dict[str, Any]) -> np.ndarray:
        """Create animated gradient background"""
        background = np.zeros((height, width, 3), dtype=np.uint8)
        
        start_color = np.array(theme['background_color'])
        end_color = np.array(theme['gradient_end'])
        
        # Create vertical gradient
        for y in range(height):
            ratio = y / height
            color = start_color * (1 - ratio) + end_color * ratio
            background[y, :] = color.astype(np.uint8)
        
        return background
    
    def add_animated_effects(self, frame: np.ndarray, t: float, theme: Dict[str, Any]) -> np.ndarray:
        """Add subtle animated effects to background"""
        height, width = frame.shape[:2]
        
        # Create wave pattern overlay
        y_coords, x_coords = np.ogrid[:height, :width]
        
        # Animated wave
        wave = np.sin(x_coords * 0.01 + t * 2) * np.sin(y_coords * 0.008 + t * 1.5) * 20
        
        # Apply wave effect
        wave_effect = np.clip(wave, -30, 30).astype(np.int8)
        
        # Add subtle color variation
        for c in range(3):
            frame[:, :, c] = np.clip(
                frame[:, :, c].astype(np.int16) + wave_effect,
                0, 255
            ).astype(np.uint8)
        
        return frame
    
    def render_text_with_outline(self, draw: ImageDraw.Draw, text: str, position: Tuple[int, int], 
                                font, fill_color: Tuple[int, int, int], 
                                outline_color: Tuple[int, int, int] = (0, 0, 0), outline_width: int = 3):
        """Render text with outline for better visibility"""
        x, y = position
        
        # Draw outline
        for dx in range(-outline_width, outline_width + 1):
            for dy in range(-outline_width, outline_width + 1):
                if dx != 0 or dy != 0:
                    draw.text((x + dx, y + dy), text, font=font, fill=outline_color)
        
        # Draw main text
        draw.text(position, text, font=font, fill=fill_color)
    
    def create_lyric_frame(self, width: int, height: int, song_data: Dict[str, Any], 
                          current_lyric: str, progress: float, theme_name: str = 'vietnamese_modern') -> np.ndarray:
        """Create a single frame with lyrics overlay"""
        theme = self.visual_themes[theme_name]
        language = self.detect_language(current_lyric)
        
        # Create background
        background = self.create_gradient_background(width, height, theme)
        
        # Convert to PIL for text rendering
        pil_image = Image.fromarray(background)
        draw = ImageDraw.Draw(pil_image)
        
        # Get fonts
        title_font_path, title_size = self.get_font_path(language, self.font_settings[language]['title_size'])
        lyrics_font_path, lyrics_size = self.get_font_path(language, self.font_settings[language]['lyrics_size'])
        artist_font_path, artist_size = self.get_font_path(language, self.font_settings[language]['artist_size'])
        
        try:
            title_font = ImageFont.truetype(title_font_path, title_size)
            lyrics_font = ImageFont.truetype(lyrics_font_path, lyrics_size)
            artist_font = ImageFont.truetype(artist_font_path, artist_size)
        except:
            # Fallback to default font
            title_font = ImageFont.load_default()
            lyrics_font = ImageFont.load_default()
            artist_font = ImageFont.load_default()
        
        # Render song title
        title = song_data.get('title', 'Karaoke Song')
        title_bbox = draw.textbbox((0, 0), title, font=title_font)
        title_width = title_bbox[2] - title_bbox[0]
        title_x = (width - title_width) // 2
        title_y = height // 6
        
        self.render_text_with_outline(
            draw, title, (title_x, title_y), title_font, 
            theme['text_color'], outline_width=4
        )
        
        # Render artist
        artist = song_data.get('artist', 'Unknown Artist')
        artist_bbox = draw.textbbox((0, 0), artist, font=artist_font)
        artist_width = artist_bbox[2] - artist_bbox[0]
        artist_x = (width - artist_width) // 2
        artist_y = title_y + title_size + 20
        
        self.render_text_with_outline(
            draw, artist, (artist_x, artist_y), artist_font,
            theme['accent_color'], outline_width=3
        )
        
        # Render current lyric
        if current_lyric.strip():
            # Split long lyrics into multiple lines
            max_chars_per_line = 60
            lyric_lines = []
            words = current_lyric.split()
            current_line = ""
            
            for word in words:
                if len(current_line + " " + word) <= max_chars_per_line:
                    current_line += (" " + word) if current_line else word
                else:
                    if current_line:
                        lyric_lines.append(current_line)
                    current_line = word
            
            if current_line:
                lyric_lines.append(current_line)
            
            # Render each line
            lyrics_start_y = height // 2
            line_height = lyrics_size + 20
            
            for i, line in enumerate(lyric_lines):
                line_bbox = draw.textbbox((0, 0), line, font=lyrics_font)
                line_width = line_bbox[2] - line_bbox[0]
                line_x = (width - line_width) // 2
                line_y = lyrics_start_y + (i * line_height)
                
                # Highlight current line based on progress
                line_color = theme['highlight_color'] if i == 0 else theme['text_color']
                
                self.render_text_with_outline(
                    draw, line, (line_x, line_y), lyrics_font,
                    line_color, outline_width=4
                )
        
        # Add progress bar
        progress_bar_width = width // 2
        progress_bar_height = 8
        progress_bar_x = (width - progress_bar_width) // 2
        progress_bar_y = height - 100
        
        # Background bar
        draw.rectangle(
            [(progress_bar_x, progress_bar_y), 
             (progress_bar_x + progress_bar_width, progress_bar_y + progress_bar_height)],
            fill=(100, 100, 100)
        )
        
        # Progress fill
        progress_width = int(progress_bar_width * progress)
        if progress_width > 0:
            draw.rectangle(
                [(progress_bar_x, progress_bar_y), 
                 (progress_bar_x + progress_width, progress_bar_y + progress_bar_height)],
                fill=theme['highlight_color']
            )
        
        # Add branding
        branding_text = "🎵 AiKara Pro - Vietnamese Karaoke"
        branding_font = artist_font
        branding_bbox = draw.textbbox((0, 0), branding_text, font=branding_font)
        branding_width = branding_bbox[2] - branding_bbox[0]
        branding_x = (width - branding_width) // 2
        branding_y = height - 50
        
        self.render_text_with_outline(
            draw, branding_text, (branding_x, branding_y), branding_font,
            theme['accent_color'], outline_width=2
        )
        
        return np.array(pil_image)
    
    async def generate_karaoke_video(self, song_data: Dict[str, Any], audio_path: Path, 
                                   duration: float = 30, theme: str = 'vietnamese_modern') -> Path:
        """Generate complete karaoke video with synchronized lyrics"""
        start_time = time.time()
        
        try:
            self.stats['total_generated'] += 1
            
            # Check cache
            cache_key = self.get_cache_key(song_data, theme)
            cached_video = self.cache_dir / f"{cache_key}.mp4"
            
            if cached_video.exists():
                self.stats['cache_hits'] += 1
                self.logger.info(f"Using cached video: {cached_video}")
                return cached_video
            
            # Video settings
            width = self.current_quality['width']
            height = self.current_quality['height']
            fps = self.current_quality['fps']
            
            # Create temporary video file
            temp_video = self.cache_dir / f"temp_{cache_key}.mp4"
            
            # Initialize video writer
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            video_writer = cv2.VideoWriter(
                str(temp_video), fourcc, fps, (width, height)
            )
            
            # Get lyrics data
            lyrics_data = song_data.get('lyrics', '')
            if isinstance(lyrics_data, list):
                lyrics_lines = lyrics_data
            else:
                lyrics_lines = lyrics_data.split('\n')
            
            # Filter out empty lines
            lyrics_lines = [line.strip() for line in lyrics_lines if line.strip()]
            
            # Generate frames
            total_frames = int(duration * fps)
            lyrics_per_section = max(1, len(lyrics_lines) // 4)  # Divide lyrics into sections
            
            self.logger.info(f"Generating {total_frames} frames at {fps} FPS...")
            
            for frame_num in range(total_frames):
                t = frame_num / fps  # Current time in seconds
                progress = frame_num / total_frames
                
                # Determine current lyric
                if lyrics_lines:
                    # Cycle through lyrics based on time
                    lyric_index = int((t / duration) * len(lyrics_lines)) % len(lyrics_lines)
                    current_lyric = lyrics_lines[lyric_index]
                else:
                    current_lyric = "🎵 Vietnamese Karaoke"
                
                # Create frame
                frame = self.create_lyric_frame(width, height, song_data, current_lyric, progress, theme)
                
                # Add animated effects
                frame = self.add_animated_effects(frame, t, self.visual_themes[theme])
                
                # Convert BGR for OpenCV
                frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
                
                # Write frame
                video_writer.write(frame_bgr)
                
                # Progress logging
                if frame_num % (fps * 5) == 0:  # Every 5 seconds
                    self.logger.info(f"Generated {frame_num}/{total_frames} frames ({progress*100:.1f}%)")
            
            video_writer.release()
            
            # Combine with audio using ffmpeg
            final_video = self.cache_dir / f"{cache_key}.mp4"
            await self.combine_video_audio(temp_video, audio_path, final_video, duration)
            
            # Clean up temporary file
            if temp_video.exists():
                temp_video.unlink()
            
            generation_time = time.time() - start_time
            self.stats['average_generation_time'] = (
                (self.stats['average_generation_time'] * (self.stats['total_generated'] - 1) + generation_time)
                / self.stats['total_generated']
            )
            self.stats['successful_generations'] += 1
            
            self.logger.info(f"Video generated successfully in {generation_time:.2f}s: {final_video}")
            return final_video
            
        except Exception as e:
            self.logger.error(f"Video generation failed: {e}")
            raise
    
    async def combine_video_audio(self, video_path: Path, audio_path: Path, 
                                output_path: Path, duration: float):
        """Combine video and audio using ffmpeg"""
        try:
            cmd = [
                'ffmpeg', '-y',  # Overwrite output
                '-i', str(video_path),  # Input video
                '-i', str(audio_path),  # Input audio
                '-c:v', self.current_quality['codec'],  # Video codec
                '-c:a', 'aac',  # Audio codec
                '-b:v', self.current_quality['bitrate'],  # Video bitrate
                '-b:a', '192k',  # Audio bitrate
                '-t', str(duration),  # Duration
                '-shortest',  # Use shortest stream
                '-movflags', '+faststart',  # Web optimization
                str(output_path)
            ]
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                error_msg = stderr.decode() if stderr else "Unknown ffmpeg error"
                raise Exception(f"FFmpeg failed: {error_msg}")
            
            self.logger.info("Video and audio combined successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to combine video and audio: {e}")
            raise
    
    def get_generation_stats(self) -> Dict[str, Any]:
        """Get detailed generation statistics"""
        return {
            **self.stats,
            'cache_directory': str(self.cache_dir),
            'quality_settings': self.current_quality,
            'available_themes': list(self.visual_themes.keys()),
            'supported_languages': list(self.font_settings.keys()),
            'success_rate': (
                self.stats['successful_generations'] / max(1, self.stats['total_generated']) * 100
            )
        }

# Example usage and testing
async def main():
    """Test the karaoke video generator"""
    generator = KaraokeVideoGenerator(quality='hd')
    
    # Sample song data
    sample_song = {
        'title': 'Em Của Ngày Hôm Qua',
        'artist': 'Sơn Tùng M-TP',
        'lyrics': [
            'Ngày hôm qua em đã xa anh rồi',
            'Những lời hứa mang theo lời tạm biệt',
            'Anh cứ nhìn bóng hình em nhỏ bé',
            'Mà lòng đâu biết nói với ai',
            'Em đi rồi những chiều cuối tuần',
            'Không còn em anh biết làm gì'
        ]
    }
    
    print("🎬 Testing Karaoke Video Generator")
    print("=" * 50)
    
    try:
        # Create a dummy audio file for testing
        dummy_audio = generator.cache_dir / "test_audio.wav"
        dummy_audio.write_text("dummy audio content")  # In real use, this would be actual audio
        
        video_path = await generator.generate_karaoke_video(
            song_data=sample_song,
            audio_path=dummy_audio,
            duration=20,  # 20 second test
            theme='vietnamese_modern'
        )
        
        print(f"✅ Video generated successfully: {video_path}")
        
        # Show stats
        stats = generator.get_generation_stats()
        print(f"\n📊 Generation Stats:")
        for key, value in stats.items():
            print(f"   {key}: {value}")
            
    except Exception as e:
        print(f"❌ Test failed: {e}")

if __name__ == "__main__":
    asyncio.run(main())