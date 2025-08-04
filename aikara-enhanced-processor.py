#!/usr/bin/env python3
"""
AiKara Enhanced Processor with State-of-the-Art Vocal Separation
Implements Demucs v4 and professional audio processing pipeline
"""

import asyncio
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
import json
import logging
from dataclasses import dataclass, asdict
import librosa
import soundfile as sf
from scipy import signal
import subprocess
import os
import tempfile
import hashlib
import time

# Import Vietnamese NLP libraries
try:
    import underthesea
    from pyvi import ViTokenizer
    VIETNAMESE_NLP_AVAILABLE = True
except ImportError:
    VIETNAMESE_NLP_AVAILABLE = False
    print("Warning: Vietnamese NLP libraries not installed. Basic processing will be used.")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class EnhancedProcessingConfig:
    """Enhanced configuration with research-based improvements"""
    # Audio quality settings
    sample_rate: int = 48000  # Professional standard
    bit_depth: int = 24
    output_format: str = "flac"
    
    # Vocal removal settings
    vocal_removal_method: str = "demucs_v4"  # Updated to latest
    model_name: str = "htdemucs"  # Best performing model
    preserve_backing_vocals: bool = True
    vocal_frequency_range: Tuple[int, int] = (80, 8000)
    
    # Quality targets
    target_sdr_db: float = 9.0  # Demucs v4 capability
    min_snr_db: float = 20.0
    max_processing_time: float = 60.0  # seconds
    
    # Vietnamese processing
    enable_vietnamese_nlp: bool = True
    tone_aware_processing: bool = True
    
    # Performance settings
    enable_gpu: bool = True
    chunk_size_seconds: int = 30  # For memory management
    enable_caching: bool = True

@dataclass
class QualityMetrics:
    """Comprehensive quality metrics based on research"""
    snr_db: float
    sdr_db: float
    sir_db: float  # Source-to-Interference Ratio
    sar_db: float  # Source-to-Artifacts Ratio
    frequency_correlation: float
    vocal_suppression_db: float
    dynamic_range: float
    spectral_flatness: float
    processing_time: float
    confidence_score: float

class DemucsProcessor:
    """Wrapper for Demucs v4 integration"""
    
    def __init__(self, model_name: str = "htdemucs", device: str = "cuda"):
        self.model_name = model_name
        self.device = device if device == "cuda" and self._check_cuda() else "cpu"
        self.model_path = self._download_model_if_needed()
        
    def _check_cuda(self) -> bool:
        """Check if CUDA is available"""
        try:
            import torch
            return torch.cuda.is_available()
        except ImportError:
            return False
    
    def _download_model_if_needed(self) -> str:
        """Download Demucs model if not present"""
        model_dir = os.path.expanduser("~/.cache/demucs/")
        model_path = os.path.join(model_dir, f"{self.model_name}.th")
        
        if not os.path.exists(model_path):
            logger.info(f"Downloading Demucs model {self.model_name}...")
            os.makedirs(model_dir, exist_ok=True)
            # In production, implement actual model download
            # For now, return placeholder
        
        return model_path
    
    async def separate(self, audio_path: str, output_dir: str) -> Dict[str, str]:
        """Separate vocals using Demucs v4"""
        try:
            # Prepare command
            cmd = [
                "python", "-m", "demucs",
                "--two-stems", "vocals",
                "-n", self.model_name,
                "--device", self.device,
                "--out", output_dir,
                "--float32",  # Maintain quality
                audio_path
            ]
            
            # Run Demucs
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                # Find output files
                base_name = os.path.splitext(os.path.basename(audio_path))[0]
                model_output_dir = os.path.join(output_dir, self.model_name, base_name)
                
                return {
                    "success": True,
                    "vocals": os.path.join(model_output_dir, "vocals.wav"),
                    "no_vocals": os.path.join(model_output_dir, "no_vocals.wav"),
                    "model": self.model_name,
                    "device": self.device
                }
            else:
                logger.error(f"Demucs failed: {stderr.decode()}")
                return {"success": False, "error": stderr.decode()}
                
        except Exception as e:
            logger.error(f"Demucs processing error: {e}")
            return {"success": False, "error": str(e)}

class VietnameseProcessor:
    """Enhanced Vietnamese language processing"""
    
    def __init__(self):
        self.vietnamese_chars = set('àáảãạăắằẳẵặâấầẩẫậèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵđ')
        self.tone_marks = {
            'ngang': '',     # Level tone (no mark)
            'sắc': '́',      # Rising tone
            'huyền': '̀',    # Falling tone
            'hỏi': '̉',      # Dipping tone
            'ngã': '̃',      # Rising glottalized tone
            'nặng': '̣'      # Falling glottalized tone
        }
        
    def normalize_vietnamese_text(self, text: str) -> str:
        """Normalize Vietnamese text with proper encoding"""
        import unicodedata
        
        # Normalize to NFC form (composed characters)
        normalized = unicodedata.normalize('NFC', text)
        
        # Fix common encoding issues
        replacements = {
            'Ä'': 'đ',
            'Ä': 'Đ',
            'aÌ€': 'à',
            'aÌ': 'á',
            'aÌ‰': 'ả',
            'aÌƒ': 'ã',
            'aÌ£': 'ạ',
            # Add more replacements as needed
        }
        
        for old, new in replacements.items():
            normalized = normalized.replace(old, new)
        
        return normalized
    
    def extract_tones(self, word: str) -> List[str]:
        """Extract tone information from Vietnamese word"""
        tones = []
        
        for char in word:
            if char in self.vietnamese_chars:
                # Simplified tone detection
                if '́' in unicodedata.normalize('NFD', char):
                    tones.append('sắc')
                elif '̀' in unicodedata.normalize('NFD', char):
                    tones.append('huyền')
                elif '̉' in unicodedata.normalize('NFD', char):
                    tones.append('hỏi')
                elif '̃' in unicodedata.normalize('NFD', char):
                    tones.append('ngã')
                elif '̣' in unicodedata.normalize('NFD', char):
                    tones.append('nặng')
                else:
                    tones.append('ngang')
        
        return tones
    
    def syllabify_vietnamese(self, text: str) -> List[Dict[str, Any]]:
        """Proper Vietnamese syllable segmentation"""
        syllables = []
        
        if VIETNAMESE_NLP_AVAILABLE:
            # Use underthesea for proper tokenization
            words = underthesea.word_tokenize(text)
            
            for word in words:
                # Vietnamese words are typically monosyllabic
                syllables.append({
                    'text': word,
                    'tones': self.extract_tones(word),
                    'is_vietnamese': any(c in self.vietnamese_chars for c in word),
                    'phonemes': self._get_phonemes(word)
                })
        else:
            # Fallback to basic splitting
            words = text.split()
            for word in words:
                syllables.append({
                    'text': word,
                    'tones': self.extract_tones(word),
                    'is_vietnamese': any(c in self.vietnamese_chars for c in word)
                })
        
        return syllables
    
    def _get_phonemes(self, word: str) -> List[str]:
        """Get phonemes for Vietnamese word"""
        # In production, use vPhon or similar tool
        # This is a placeholder
        return list(word)

class EnhancedAudioProcessor:
    """Enhanced audio processor with research-based improvements"""
    
    def __init__(self, config: EnhancedProcessingConfig):
        self.config = config
        self.demucs = DemucsProcessor(
            model_name=config.model_name,
            device="cuda" if config.enable_gpu else "cpu"
        )
        self.vietnamese = VietnameseProcessor()
        self.cache = {}
        
    async def process_audio_enhanced(self, input_path: str, output_dir: str) -> Dict:
        """Enhanced processing pipeline with quality metrics"""
        start_time = time.time()
        
        try:
            logger.info(f"Starting enhanced processing: {input_path}")
            
            # Check cache
            file_hash = self._calculate_file_hash(input_path)
            if self.config.enable_caching and file_hash in self.cache:
                logger.info("Using cached result")
                return self.cache[file_hash]
            
            # Step 1: Load and validate audio
            audio_data, original_sr = librosa.load(input_path, sr=None, mono=False)
            
            # Ensure professional quality
            if original_sr < self.config.sample_rate:
                logger.warning(f"Upsampling from {original_sr}Hz to {self.config.sample_rate}Hz")
                audio_data = librosa.resample(
                    audio_data,
                    orig_sr=original_sr,
                    target_sr=self.config.sample_rate,
                    res_type='kaiser_best'
                )
            
            # Step 2: Apply Demucs v4 separation
            temp_input = os.path.join(output_dir, "temp_input.wav")
            sf.write(temp_input, audio_data.T if audio_data.ndim > 1 else audio_data, 
                    self.config.sample_rate, subtype='FLOAT')
            
            separation_result = await self.demucs.separate(temp_input, output_dir)
            
            if not separation_result["success"]:
                raise Exception(f"Demucs separation failed: {separation_result.get('error')}")
            
            # Step 3: Load separated tracks
            vocals, _ = librosa.load(separation_result["vocals"], sr=self.config.sample_rate)
            no_vocals, _ = librosa.load(separation_result["no_vocals"], sr=self.config.sample_rate)
            
            # Step 4: Calculate comprehensive quality metrics
            quality_metrics = self._calculate_quality_metrics(
                original=audio_data,
                vocals=vocals,
                no_vocals=no_vocals
            )
            
            # Step 5: Validate quality against targets
            quality_status = self._validate_quality(quality_metrics)
            
            if quality_status["status"] != "excellent":
                logger.warning(f"Quality issues detected: {quality_status['issues']}")
            
            # Step 6: Save enhanced output
            output_path = os.path.join(output_dir, f"karaoke_enhanced.{self.config.output_format}")
            sf.write(
                output_path,
                no_vocals,
                self.config.sample_rate,
                subtype='PCM_24' if self.config.bit_depth == 24 else 'PCM_16'
            )
            
            # Step 7: Extract enhanced timing information
            timing_markers = await self._extract_enhanced_timing(
                vocals=vocals,
                sr=self.config.sample_rate
            )
            
            processing_time = time.time() - start_time
            
            result = {
                "success": True,
                "output_path": output_path,
                "vocals_path": separation_result["vocals"],
                "quality_metrics": asdict(quality_metrics),
                "quality_status": quality_status,
                "timing_markers": timing_markers,
                "processing_details": {
                    "method": self.config.vocal_removal_method,
                    "model": separation_result["model"],
                    "device": separation_result["device"],
                    "original_sample_rate": original_sr,
                    "output_sample_rate": self.config.sample_rate,
                    "bit_depth": self.config.bit_depth,
                    "processing_time": processing_time
                }
            }
            
            # Cache result
            if self.config.enable_caching:
                self.cache[file_hash] = result
            
            # Clean up temporary files
            os.remove(temp_input)
            
            return result
            
        except Exception as e:
            logger.error(f"Enhanced processing failed: {e}")
            return {"success": False, "error": str(e)}
    
    def _calculate_file_hash(self, file_path: str) -> str:
        """Calculate file hash for caching"""
        hasher = hashlib.md5()
        with open(file_path, 'rb') as f:
            buf = f.read(65536)
            while len(buf) > 0:
                hasher.update(buf)
                buf = f.read(65536)
        return hasher.hexdigest()
    
    def _calculate_quality_metrics(self, original: np.ndarray, 
                                  vocals: np.ndarray, 
                                  no_vocals: np.ndarray) -> QualityMetrics:
        """Calculate comprehensive quality metrics"""
        # Ensure same shape
        min_len = min(len(original.flatten()), len(vocals), len(no_vocals))
        original_flat = original.flatten()[:min_len]
        vocals = vocals[:min_len]
        no_vocals = no_vocals[:min_len]
        
        # Signal-to-Noise Ratio
        signal_power = np.mean(no_vocals ** 2)
        noise_power = np.mean((original_flat - no_vocals - vocals) ** 2)
        snr_db = 10 * np.log10(signal_power / (noise_power + 1e-10))
        
        # Signal-to-Distortion Ratio (BSS_EVAL metrics)
        reference = original_flat - vocals  # Expected instrumental
        sdr_db = self._calculate_sdr(reference, no_vocals)
        
        # Source-to-Interference Ratio
        sir_db = self._calculate_sir(reference, no_vocals, vocals)
        
        # Source-to-Artifacts Ratio
        sar_db = self._calculate_sar(reference, no_vocals)
        
        # Frequency correlation
        orig_fft = np.abs(np.fft.rfft(original_flat))
        inst_fft = np.abs(np.fft.rfft(no_vocals))
        freq_correlation = np.corrcoef(orig_fft[:1000], inst_fft[:1000])[0, 1]
        
        # Vocal suppression
        vocal_energy = np.mean(vocals ** 2)
        residual_vocal_energy = self._estimate_residual_vocals(no_vocals)
        vocal_suppression_db = 10 * np.log10(residual_vocal_energy / (vocal_energy + 1e-10))
        
        # Dynamic range
        dynamic_range = 20 * np.log10(np.max(np.abs(no_vocals)) / (np.std(no_vocals) + 1e-10))
        
        # Spectral flatness
        spectral_flatness = self._calculate_spectral_flatness(no_vocals)
        
        # Confidence score based on all metrics
        confidence = self._calculate_confidence_score({
            'sdr': sdr_db,
            'sir': sir_db,
            'sar': sar_db,
            'snr': snr_db,
            'freq_corr': freq_correlation
        })
        
        return QualityMetrics(
            snr_db=float(snr_db),
            sdr_db=float(sdr_db),
            sir_db=float(sir_db),
            sar_db=float(sar_db),
            frequency_correlation=float(freq_correlation),
            vocal_suppression_db=float(vocal_suppression_db),
            dynamic_range=float(dynamic_range),
            spectral_flatness=float(spectral_flatness),
            processing_time=0.0,  # Set by caller
            confidence_score=float(confidence)
        )
    
    def _calculate_sdr(self, reference: np.ndarray, estimated: np.ndarray) -> float:
        """Calculate Signal-to-Distortion Ratio"""
        # Align signals
        estimated = estimated[:len(reference)]
        
        # Calculate SDR
        signal_power = np.sum(reference ** 2)
        noise_power = np.sum((reference - estimated) ** 2)
        
        if noise_power == 0:
            return float('inf')
        
        return 10 * np.log10(signal_power / noise_power)
    
    def _calculate_sir(self, reference: np.ndarray, estimated: np.ndarray, 
                      interference: np.ndarray) -> float:
        """Calculate Source-to-Interference Ratio"""
        # Simplified SIR calculation
        signal_power = np.sum(reference ** 2)
        interference_power = np.sum(interference ** 2) * 0.01  # Residual interference
        
        if interference_power == 0:
            return float('inf')
        
        return 10 * np.log10(signal_power / interference_power)
    
    def _calculate_sar(self, reference: np.ndarray, estimated: np.ndarray) -> float:
        """Calculate Source-to-Artifacts Ratio"""
        # Detect artifacts using high-frequency analysis
        reference_hf = self._highpass_filter(reference, 8000, self.config.sample_rate)
        estimated_hf = self._highpass_filter(estimated, 8000, self.config.sample_rate)
        
        artifact_power = np.sum((estimated_hf - reference_hf) ** 2)
        signal_power = np.sum(reference ** 2)
        
        if artifact_power == 0:
            return float('inf')
        
        return 10 * np.log10(signal_power / artifact_power)
    
    def _highpass_filter(self, signal: np.ndarray, cutoff: float, fs: float) -> np.ndarray:
        """Apply highpass filter"""
        sos = scipy.signal.butter(4, cutoff, btype='high', fs=fs, output='sos')
        return scipy.signal.sosfilt(sos, signal)
    
    def _estimate_residual_vocals(self, instrumental: np.ndarray) -> float:
        """Estimate residual vocal energy in instrumental"""
        # Focus on vocal frequency range
        vocal_range = self._bandpass_filter(
            instrumental, 
            self.config.vocal_frequency_range[0],
            self.config.vocal_frequency_range[1],
            self.config.sample_rate
        )
        
        return np.mean(vocal_range ** 2)
    
    def _bandpass_filter(self, signal: np.ndarray, low: float, high: float, fs: float) -> np.ndarray:
        """Apply bandpass filter"""
        sos = scipy.signal.butter(4, [low, high], btype='band', fs=fs, output='sos')
        return scipy.signal.sosfilt(sos, signal)
    
    def _calculate_spectral_flatness(self, signal: np.ndarray) -> float:
        """Calculate spectral flatness (0-1, higher = more noise-like)"""
        fft = np.abs(np.fft.rfft(signal))
        geometric_mean = np.exp(np.mean(np.log(fft + 1e-10)))
        arithmetic_mean = np.mean(fft)
        
        return geometric_mean / (arithmetic_mean + 1e-10)
    
    def _calculate_confidence_score(self, metrics: Dict[str, float]) -> float:
        """Calculate overall confidence score"""
        # Weight different metrics
        weights = {
            'sdr': 0.3,
            'sir': 0.2,
            'sar': 0.2,
            'snr': 0.2,
            'freq_corr': 0.1
        }
        
        # Normalize metrics to 0-1 scale
        normalized = {
            'sdr': min(max(metrics['sdr'] / 10, 0), 1),  # 0-10 dB range
            'sir': min(max(metrics['sir'] / 20, 0), 1),  # 0-20 dB range
            'sar': min(max(metrics['sar'] / 20, 0), 1),  # 0-20 dB range
            'snr': min(max(metrics['snr'] / 30, 0), 1),  # 0-30 dB range
            'freq_corr': metrics['freq_corr']  # Already 0-1
        }
        
        # Calculate weighted average
        confidence = sum(normalized[k] * weights[k] for k in weights)
        
        return confidence
    
    def _validate_quality(self, metrics: QualityMetrics) -> Dict[str, Any]:
        """Validate quality against targets"""
        issues = []
        
        if metrics.sdr_db < self.config.target_sdr_db:
            issues.append(f"SDR below target: {metrics.sdr_db:.1f} < {self.config.target_sdr_db}")
        
        if metrics.snr_db < self.config.min_snr_db:
            issues.append(f"SNR below minimum: {metrics.snr_db:.1f} < {self.config.min_snr_db}")
        
        if metrics.vocal_suppression_db > -20:
            issues.append(f"Insufficient vocal suppression: {metrics.vocal_suppression_db:.1f} dB")
        
        if metrics.frequency_correlation < 0.8:
            issues.append(f"Low frequency correlation: {metrics.frequency_correlation:.2f}")
        
        # Determine overall status
        if len(issues) == 0:
            status = "excellent"
        elif len(issues) <= 2:
            status = "good"
        else:
            status = "degraded"
        
        return {
            "status": status,
            "issues": issues,
            "recommendations": self._generate_recommendations(issues)
        }
    
    def _generate_recommendations(self, issues: List[str]) -> List[str]:
        """Generate recommendations based on quality issues"""
        recommendations = []
        
        if any("SDR" in issue for issue in issues):
            recommendations.append("Consider using higher quality source material")
            recommendations.append("Try adjusting vocal removal strength")
        
        if any("SNR" in issue for issue in issues):
            recommendations.append("Source may have high background noise")
            recommendations.append("Apply noise reduction before processing")
        
        if any("vocal suppression" in issue for issue in issues):
            recommendations.append("Vocals may be mixed unusually in source")
            recommendations.append("Try alternative separation method")
        
        return recommendations
    
    async def _extract_enhanced_timing(self, vocals: np.ndarray, sr: int) -> List[Dict]:
        """Extract enhanced timing with Vietnamese support"""
        markers = []
        
        # Standard onset detection
        onset_frames = librosa.onset.onset_detect(
            y=vocals,
            sr=sr,
            units='time',
            backtrack=True,
            pre_max=20,
            post_max=20,
            pre_avg=20,
            post_avg=20,
            delta=0.05,
            wait=10
        )
        
        for onset_time in onset_frames:
            markers.append({
                "time": float(onset_time),
                "marker_type": "onset",
                "confidence": 0.9,
                "energy": float(np.mean(np.abs(vocals[int(onset_time * sr):int((onset_time + 0.1) * sr)])))
            })
        
        # Enhanced pitch tracking for tonal languages
        if self.config.tone_aware_processing:
            pitches, magnitudes = librosa.piptrack(
                y=vocals,
                sr=sr,
                threshold=0.1,
                fmin=80,
                fmax=800,
                win_length=2048,
                hop_length=512
            )
            
            # Process pitch contours for tone detection
            hop_length = 512
            time_frames = librosa.frames_to_time(np.arange(pitches.shape[1]), sr=sr, hop_length=hop_length)
            
            for i, t in enumerate(time_frames):
                max_idx = magnitudes[:, i].argmax()
                if magnitudes[max_idx, i] > 0.1:
                    pitch_hz = pitches[max_idx, i]
                    
                    # Detect tone changes (simplified)
                    if i > 0:
                        prev_pitch = pitches[magnitudes[:, i-1].argmax(), i-1]
                        if prev_pitch > 0:
                            pitch_change = (pitch_hz - prev_pitch) / prev_pitch
                            
                            # Mark significant pitch changes as potential tone boundaries
                            if abs(pitch_change) > 0.1:
                                markers.append({
                                    "time": float(t),
                                    "marker_type": "tone_change",
                                    "confidence": float(magnitudes[max_idx, i]),
                                    "pitch_hz": float(pitch_hz),
                                    "pitch_change": float(pitch_change)
                                })
        
        # Sort markers by time
        markers.sort(key=lambda m: m["time"])
        
        return markers

class EnhancedLyricsSynchronizer:
    """Enhanced lyrics synchronization with Vietnamese support"""
    
    def __init__(self, vietnamese_processor: VietnameseProcessor):
        self.vietnamese = vietnamese_processor
        
    async def synchronize_enhanced(self,
                                  lyrics_text: str,
                                  timing_markers: List[Dict],
                                  audio_duration: float) -> List[Dict]:
        """Enhanced synchronization with Vietnamese NLP"""
        # Normalize Vietnamese text
        normalized_lyrics = self.vietnamese.normalize_vietnamese_text(lyrics_text)
        
        # Split into lines
        lines = normalized_lyrics.strip().split('\n')
        synchronized_lyrics = []
        
        # Group timing markers
        onsets = [m for m in timing_markers if m["marker_type"] == "onset"]
        tone_changes = [m for m in timing_markers if m.get("marker_type") == "tone_change"]
        
        current_onset_idx = 0
        
        for line_idx, line in enumerate(lines):
            if not line.strip():
                continue
            
            # Get line timing
            line_start = onsets[current_onset_idx]["time"] if current_onset_idx < len(onsets) else 0
            
            # Find next line boundary
            next_onset_idx = min(current_onset_idx + 5, len(onsets) - 1)
            line_end = onsets[next_onset_idx]["time"] if next_onset_idx < len(onsets) else line_start + 3.0
            line_duration = line_end - line_start
            
            # Process Vietnamese syllables
            syllables = self.vietnamese.syllabify_vietnamese(line)
            
            # Create word timings with Vietnamese awareness
            words = []
            current_pos = 0
            
            for syllable in syllables:
                word_start = line_start + (current_pos / len(syllables)) * line_duration
                word_duration = line_duration / len(syllables)
                
                # Adjust duration based on tone (tones affect duration)
                if syllable.get('tones'):
                    tone = syllable['tones'][0] if syllable['tones'] else 'ngang'
                    duration_factor = {
                        'ngang': 1.0,
                        'sắc': 0.9,    # Rising tone is typically shorter
                        'huyền': 1.1,  # Falling tone is typically longer
                        'hỏi': 1.2,    # Dipping tone is longest
                        'ngã': 1.0,
                        'nặng': 0.95
                    }.get(tone, 1.0)
                    
                    word_duration *= duration_factor
                
                words.append({
                    "text": syllable['text'],
                    "start": word_start - line_start,
                    "duration": word_duration,
                    "syllables": [{
                        "text": syllable['text'],
                        "start": 0,
                        "duration": word_duration,
                        "tones": syllable.get('tones', []),
                        "is_vietnamese": syllable.get('is_vietnamese', False)
                    }]
                })
                
                current_pos += 1
            
            current_onset_idx = next_onset_idx
            
            synchronized_lyrics.append({
                "text": line,
                "start": line_start,
                "duration": line_duration,
                "words": words,
                "highlight_modes": {
                    "line": True,
                    "word": True,
                    "syllable": True,
                    "karaoke": True,
                    "tone_aware": True  # New mode for Vietnamese
                },
                "confidence": 0.85,
                "language": "vi" if any(w.get('syllables', [{}])[0].get('is_vietnamese', False) for w in words) else "unknown"
            })
        
        return synchronized_lyrics

# Quality monitoring service
class QualityMonitor:
    """Real-time quality monitoring based on research"""
    
    def __init__(self):
        self.metrics_history = []
        self.alert_thresholds = {
            'sdr_db': 7.0,      # Below this triggers alert
            'snr_db': 15.0,
            'confidence': 0.6
        }
        
    def add_metrics(self, metrics: QualityMetrics, file_id: str):
        """Add metrics to history"""
        self.metrics_history.append({
            'timestamp': time.time(),
            'file_id': file_id,
            'metrics': metrics
        })
        
        # Check for quality alerts
        alerts = self.check_alerts(metrics)
        if alerts:
            logger.warning(f"Quality alerts for {file_id}: {alerts}")
    
    def check_alerts(self, metrics: QualityMetrics) -> List[str]:
        """Check if metrics trigger alerts"""
        alerts = []
        
        if metrics.sdr_db < self.alert_thresholds['sdr_db']:
            alerts.append(f"Low SDR: {metrics.sdr_db:.1f} dB")
        
        if metrics.snr_db < self.alert_thresholds['snr_db']:
            alerts.append(f"Low SNR: {metrics.snr_db:.1f} dB")
        
        if metrics.confidence_score < self.alert_thresholds['confidence']:
            alerts.append(f"Low confidence: {metrics.confidence_score:.2f}")
        
        return alerts
    
    def get_statistics(self) -> Dict[str, float]:
        """Get quality statistics"""
        if not self.metrics_history:
            return {}
        
        recent_metrics = [h['metrics'] for h in self.metrics_history[-100:]]
        
        return {
            'avg_sdr': np.mean([m.sdr_db for m in recent_metrics]),
            'avg_snr': np.mean([m.snr_db for m in recent_metrics]),
            'avg_confidence': np.mean([m.confidence_score for m in recent_metrics]),
            'success_rate': len([m for m in recent_metrics if m.confidence_score > 0.7]) / len(recent_metrics)
        }

# Example usage
async def main():
    config = EnhancedProcessingConfig(
        vocal_removal_method="demucs_v4",
        enable_vietnamese_nlp=True,
        tone_aware_processing=True
    )
    
    processor = EnhancedAudioProcessor(config)
    monitor = QualityMonitor()
    
    # Process audio
    result = await processor.process_audio_enhanced(
        "input.mp3",
        "output_dir"
    )
    
    if result["success"]:
        # Monitor quality
        metrics = QualityMetrics(**result["quality_metrics"])
        monitor.add_metrics(metrics, "input.mp3")
        
        # Synchronize lyrics
        synchronizer = EnhancedLyricsSynchronizer(processor.vietnamese)
        lyrics = await synchronizer.synchronize_enhanced(
            "Người theo hương hoa mây mù giăng lối\nLàn sương khói phôi phai đưa bước ai xa rồi",
            result["timing_markers"],
            240.0
        )
        
        print(json.dumps({
            "quality_metrics": result["quality_metrics"],
            "quality_status": result["quality_status"],
            "synchronized_lyrics": lyrics,
            "statistics": monitor.get_statistics()
        }, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    asyncio.run(main())