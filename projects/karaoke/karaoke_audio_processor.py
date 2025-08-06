#!/usr/bin/env python3
"""
Professional Karaoke Audio Processor
High-quality YouTube audio extraction and vocal removal with lossless processing
"""

import asyncio
import logging
import tempfile
import subprocess
import numpy as np
import librosa
import soundfile as sf
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
import yt_dlp
import hashlib
import json
import time

class KaraokeAudioProcessor:
    """Professional audio processor for karaoke generation"""
    
    def __init__(self, cache_dir: str = None, quality: str = 'high'):
        self.cache_dir = Path(cache_dir or "audio_cache")
        self.cache_dir.mkdir(exist_ok=True)
        
        # Audio quality settings
        self.quality_settings = {
            'high': {
                'sample_rate': 44100,
                'bit_depth': 16,
                'format': 'wav',
                'youtube_quality': 'bestaudio/best'
            },
            'ultra': {
                'sample_rate': 48000,
                'bit_depth': 24,
                'format': 'wav', 
                'youtube_quality': 'bestaudio/best'
            }
        }
        
        self.current_quality = self.quality_settings.get(quality, self.quality_settings['high'])
        
        # Setup logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
        
        # Processing statistics
        self.stats = {
            'total_processed': 0,
            'successful_downloads': 0,
            'successful_vocal_removals': 0,
            'cache_hits': 0,
            'average_processing_time': 0
        }
    
    def get_cache_key(self, youtube_url: str, processing_type: str) -> str:
        """Generate cache key for processed audio"""
        url_hash = hashlib.md5(youtube_url.encode()).hexdigest()
        return f"{processing_type}_{url_hash}"
    
    async def get_youtube_metadata(self, youtube_url: str) -> Dict[str, Any]:
        """Extract metadata from YouTube video"""
        try:
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'extract_flat': False,
                'skip_download': True
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(youtube_url, download=False)
                
                return {
                    'title': info.get('title', 'Unknown'),
                    'uploader': info.get('uploader', 'Unknown'),
                    'duration': info.get('duration', 0),
                    'view_count': info.get('view_count', 0),
                    'upload_date': info.get('upload_date', ''),
                    'description': info.get('description', ''),
                    'thumbnail': info.get('thumbnail', ''),
                    'video_id': info.get('id', ''),
                    'formats_available': len(info.get('formats', []))
                }
                
        except Exception as e:
            self.logger.error(f"Failed to extract YouTube metadata: {e}")
            return {'title': 'Unknown', 'error': str(e)}
    
    async def download_youtube_audio(self, youtube_url: str) -> Optional[Path]:
        """Download high-quality audio from YouTube"""
        try:
            cache_key = self.get_cache_key(youtube_url, 'download')
            cached_file = self.cache_dir / f"{cache_key}.wav"
            
            if cached_file.exists():
                self.stats['cache_hits'] += 1
                self.logger.info(f"Using cached audio: {cached_file}")
                return cached_file
            
            # Create temporary download directory
            with tempfile.TemporaryDirectory() as temp_dir:
                output_template = str(Path(temp_dir) / "%(title)s.%(ext)s")
                
                ydl_opts = {
                    'format': 'bestaudio/best',
                    'outtmpl': output_template,
                    'noplaylist': True,
                    'quiet': True,
                    'no_warnings': True
                }
                
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    self.logger.info(f"Downloading audio from: {youtube_url}")
                    ydl.download([youtube_url])
                    
                    # Find downloaded file (any audio format)
                    downloaded_files = []
                    for ext in ['*.webm', '*.m4a', '*.mp3', '*.wav', '*.opus']:
                        found_files = list(Path(temp_dir).glob(ext))
                        if found_files:
                            downloaded_files = found_files
                            break
                    
                    if downloaded_files:
                        temp_file = downloaded_files[0]
                        
                        # Convert to standard format and move to cache
                        await self.normalize_audio_file(temp_file, cached_file)
                        
                        self.stats['successful_downloads'] += 1
                        self.logger.info(f"Audio downloaded and cached: {cached_file}")
                        return cached_file
                    else:
                        raise Exception("No audio file found after download")
                        
        except Exception as e:
            self.logger.error(f"YouTube download failed: {e}")
            return None
    
    async def normalize_audio_file(self, input_path: Path, output_path: Path):
        """Normalize audio file to standard format"""
        try:
            # Load audio with librosa
            audio, sr = librosa.load(
                str(input_path), 
                sr=self.current_quality['sample_rate'],
                mono=False
            )
            
            # Ensure stereo
            if audio.ndim == 1:
                audio = np.stack([audio, audio])
            
            # Normalize volume (peak normalization)
            peak = np.max(np.abs(audio))
            if peak > 0:
                audio = audio * (0.95 / peak)  # Leave headroom
            
            # Save normalized audio
            sf.write(
                str(output_path),
                audio.T,  # Transpose for soundfile format
                self.current_quality['sample_rate'],
                subtype=f"PCM_{self.current_quality['bit_depth']}"
            )
            
            self.logger.info(f"Audio normalized: {output_path}")
            
        except Exception as e:
            self.logger.error(f"Audio normalization failed: {e}")
            raise
    
    async def remove_vocals_spectral(self, audio_path: Path) -> Path:
        """Remove vocals using advanced spectral subtraction techniques"""
        try:
            cache_key = self.get_cache_key(str(audio_path), 'vocal_removed')
            output_path = self.cache_dir / f"{cache_key}_karaoke.wav"
            
            if output_path.exists():
                self.stats['cache_hits'] += 1
                return output_path
            
            # Load stereo audio
            audio, sr = librosa.load(str(audio_path), sr=None, mono=False)
            
            if audio.ndim == 1:
                # If mono, duplicate to create pseudo-stereo
                audio = np.stack([audio, audio])
            
            left_channel = audio[0]
            right_channel = audio[1]
            
            # Method 1: Center channel extraction (vocal removal)
            # This works when vocals are centered and instruments are panned
            vocal_removed_simple = left_channel - right_channel
            
            # Method 2: Advanced spectral approach
            # Convert to complex spectrograms
            stft_left = librosa.stft(left_channel, n_fft=2048, hop_length=512)
            stft_right = librosa.stft(right_channel, n_fft=2048, hop_length=512)
            
            # Calculate magnitude and phase
            mag_left = np.abs(stft_left)
            mag_right = np.abs(stft_right)
            phase_left = np.angle(stft_left)
            phase_right = np.angle(stft_right)
            
            # Enhanced vocal removal using spectral subtraction
            # Remove center-panned content (vocals) while preserving stereo content
            center_content = np.minimum(mag_left, mag_right)
            side_content_left = mag_left - 0.7 * center_content
            side_content_right = mag_right - 0.7 * center_content
            
            # Reconstruct with original phase
            enhanced_left = side_content_left * np.exp(1j * phase_left)
            enhanced_right = side_content_right * np.exp(1j * phase_right)
            
            # Convert back to time domain
            vocal_removed_left = librosa.istft(enhanced_left, hop_length=512)
            vocal_removed_right = librosa.istft(enhanced_right, hop_length=512)
            
            # Create final stereo mix
            vocal_removed_enhanced = np.stack([vocal_removed_left, vocal_removed_right])
            
            # Blend simple and advanced methods for best results
            final_mix = 0.3 * np.stack([vocal_removed_simple, vocal_removed_simple]) + 0.7 * vocal_removed_enhanced
            
            # Apply gentle high-pass filter to remove low-frequency artifacts
            final_mix = self.apply_high_pass_filter(final_mix, sr, cutoff=80)
            
            # Normalize output
            peak = np.max(np.abs(final_mix))
            if peak > 0:
                final_mix = final_mix * (0.9 / peak)
            
            # Save result
            sf.write(
                str(output_path),
                final_mix.T,
                sr,
                subtype=f"PCM_{self.current_quality['bit_depth']}"
            )
            
            self.stats['successful_vocal_removals'] += 1
            self.logger.info(f"Vocals removed successfully: {output_path}")
            return output_path
            
        except Exception as e:
            self.logger.error(f"Vocal removal failed: {e}")
            raise
    
    def apply_high_pass_filter(self, audio: np.ndarray, sr: int, cutoff: int = 80) -> np.ndarray:
        """Apply high-pass filter to remove low-frequency artifacts"""
        try:
            from scipy import signal
            
            # Design high-pass filter
            nyquist = sr / 2
            normalized_cutoff = cutoff / nyquist
            b, a = signal.butter(4, normalized_cutoff, btype='high')
            
            # Apply filter to each channel
            filtered_audio = np.zeros_like(audio)
            for i in range(audio.shape[0]):
                filtered_audio[i] = signal.filtfilt(b, a, audio[i])
            
            return filtered_audio
            
        except ImportError:
            self.logger.warning("scipy not available, skipping high-pass filter")
            return audio
        except Exception as e:
            self.logger.warning(f"High-pass filter failed: {e}")
            return audio
    
    async def enhance_karaoke_audio(self, karaoke_path: Path) -> Path:
        """Enhance karaoke audio with EQ and dynamics processing"""
        try:
            enhanced_path = karaoke_path.parent / f"{karaoke_path.stem}_enhanced.wav"
            
            # Load karaoke audio
            audio, sr = librosa.load(str(karaoke_path), sr=None, mono=False)
            
            # Apply gentle compression to balance dynamics
            compressed_audio = self.apply_gentle_compression(audio)
            
            # Enhance stereo width
            enhanced_audio = self.enhance_stereo_width(compressed_audio)
            
            # Apply gentle EQ curve optimized for karaoke
            eq_audio = self.apply_karaoke_eq(enhanced_audio, sr)
            
            # Final limiting to prevent clipping
            limited_audio = np.tanh(eq_audio * 0.9)  # Soft limiting
            
            # Save enhanced version
            sf.write(
                str(enhanced_path),
                limited_audio.T,
                sr,
                subtype=f"PCM_{self.current_quality['bit_depth']}"
            )
            
            self.logger.info(f"Audio enhanced for karaoke: {enhanced_path}")
            return enhanced_path
            
        except Exception as e:
            self.logger.error(f"Audio enhancement failed: {e}")
            return karaoke_path  # Return original if enhancement fails
    
    def apply_gentle_compression(self, audio: np.ndarray, ratio: float = 3.0, threshold: float = -20) -> np.ndarray:
        """Apply gentle compression to balance dynamics"""
        # Convert to dB
        audio_db = 20 * np.log10(np.abs(audio) + 1e-10)
        
        # Apply compression above threshold
        compressed_db = np.where(
            audio_db > threshold,
            threshold + (audio_db - threshold) / ratio,
            audio_db
        )
        
        # Convert back to linear
        compressed_audio = np.sign(audio) * np.power(10, compressed_db / 20)
        
        return compressed_audio
    
    def enhance_stereo_width(self, audio: np.ndarray, width: float = 1.2) -> np.ndarray:
        """Enhance stereo width while maintaining mono compatibility"""
        if audio.shape[0] < 2:
            return audio
            
        left = audio[0]
        right = audio[1]
        
        # Calculate mid and side
        mid = (left + right) / 2
        side = (left - right) / 2
        
        # Enhance side signal
        enhanced_side = side * width
        
        # Reconstruct stereo
        enhanced_left = mid + enhanced_side
        enhanced_right = mid - enhanced_side
        
        return np.stack([enhanced_left, enhanced_right])
    
    def apply_karaoke_eq(self, audio: np.ndarray, sr: int) -> np.ndarray:
        """Apply EQ curve optimized for karaoke playback"""
        try:
            # Simple shelving EQ using librosa
            # Slight high-frequency boost for clarity
            boosted_audio = librosa.effects.preemphasis(audio, coef=0.1)
            
            return boosted_audio
            
        except Exception as e:
            self.logger.warning(f"EQ processing failed: {e}")
            return audio
    
    async def process_youtube_to_karaoke(self, youtube_url: str) -> Dict[str, Any]:
        """Complete pipeline: YouTube URL to high-quality karaoke audio"""
        start_time = time.time()
        
        try:
            self.stats['total_processed'] += 1
            
            # Step 1: Get metadata
            self.logger.info("Step 1: Extracting YouTube metadata...")
            metadata = await self.get_youtube_metadata(youtube_url)
            
            # Step 2: Download audio
            self.logger.info("Step 2: Downloading high-quality audio...")
            audio_path = await self.download_youtube_audio(youtube_url)
            
            if not audio_path:
                raise Exception("Failed to download audio from YouTube")
            
            # Step 3: Remove vocals
            self.logger.info("Step 3: Removing vocals with spectral processing...")
            karaoke_path = await self.remove_vocals_spectral(audio_path)
            
            # Step 4: Enhance for karaoke
            self.logger.info("Step 4: Enhancing audio for karaoke playback...")
            enhanced_path = await self.enhance_karaoke_audio(karaoke_path)
            
            # Calculate processing time
            processing_time = time.time() - start_time
            self.stats['average_processing_time'] = (
                (self.stats['average_processing_time'] * (self.stats['total_processed'] - 1) + processing_time) 
                / self.stats['total_processed']
            )
            
            result = {
                'success': True,
                'metadata': metadata,
                'original_audio': str(audio_path),
                'karaoke_audio': str(enhanced_path),
                'processing_time': processing_time,
                'quality_settings': self.current_quality,
                'stats': self.stats.copy()
            }
            
            self.logger.info(f"Karaoke processing completed in {processing_time:.2f}s")
            return result
            
        except Exception as e:
            error_result = {
                'success': False,
                'error': str(e),
                'processing_time': time.time() - start_time,
                'stats': self.stats.copy()
            }
            
            self.logger.error(f"Karaoke processing failed: {e}")
            return error_result
    
    def get_processing_stats(self) -> Dict[str, Any]:
        """Get detailed processing statistics"""
        return {
            **self.stats,
            'cache_directory': str(self.cache_dir),
            'cache_size_mb': sum(f.stat().st_size for f in self.cache_dir.rglob('*') if f.is_file()) / (1024 * 1024),
            'quality_settings': self.current_quality,
            'success_rate': (
                self.stats['successful_downloads'] / max(1, self.stats['total_processed']) * 100
            )
        }

# Example usage and testing
async def main():
    """Test the karaoke audio processor"""
    processor = KaraokeAudioProcessor(quality='high')
    
    # Test with a sample URL (replace with actual Vietnamese song)
    test_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"  # Example URL
    
    print("🎵 Testing Karaoke Audio Processor")
    print("=" * 50)
    
    try:
        result = await processor.process_youtube_to_karaoke(test_url)
        
        if result['success']:
            print(f"✅ Processing successful!")
            print(f"📊 Metadata: {result['metadata']['title']}")
            print(f"🎵 Karaoke file: {result['karaoke_audio']}")
            print(f"⏱️ Processing time: {result['processing_time']:.2f}s")
        else:
            print(f"❌ Processing failed: {result['error']}")
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
    
    # Show stats
    stats = processor.get_processing_stats()
    print(f"\n📊 Processing Stats:")
    for key, value in stats.items():
        print(f"   {key}: {value}")

if __name__ == "__main__":
    asyncio.run(main())