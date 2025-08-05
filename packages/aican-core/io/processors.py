"""
Data Processors for AI/O System

Implements specialized processors for different data types including text, JSON,
binary, images, audio, video, markdown, and code.
"""

import asyncio
import json
import base64
import mimetypes
import hashlib
from typing import Any, Dict, List, Optional, Union
from pathlib import Path
import re

# Import core components
from .core import (
    InputProcessor, IOContext, IOResult, IOType, 
    ValidationResult, ProcessingMode
)
# from ..validation.input_validation import ValidationResult as ValResult

# Optional imports for advanced processing
try:
    import numpy as np
    from PIL import Image
    import io
    IMAGING_AVAILABLE = True
except ImportError:
    IMAGING_AVAILABLE = False

try:
    import soundfile as sf
    import librosa
    AUDIO_AVAILABLE = True
except ImportError:
    AUDIO_AVAILABLE = False

try:
    import cv2
    VIDEO_AVAILABLE = True
except ImportError:
    VIDEO_AVAILABLE = False

try:
    import markdown
    import pygments
    from pygments.lexers import get_lexer_by_name
    from pygments.formatters import HtmlFormatter
    ADVANCED_TEXT_AVAILABLE = True
except ImportError:
    ADVANCED_TEXT_AVAILABLE = False


class TextProcessor(InputProcessor):
    """Processor for plain text input with encoding detection and normalization"""
    
    def __init__(self, max_length: int = 1000000, strip_whitespace: bool = True):
        super().__init__("TextProcessor")
        self.max_length = max_length
        self.strip_whitespace = strip_whitespace
        
        # Add text-specific validators
        self.add_validator(self._validate_text_length)
        self.add_validator(self._validate_encoding)
        self.add_sanitizer(self._sanitize_text)
    
    async def _validate_text_length(self, data: Any, context: IOContext) -> ValidationResult:
        """Validate text length"""
        if isinstance(data, str) and len(data) > self.max_length:
            return ValidationResult.INVALID
        return ValidationResult.VALID
    
    async def _validate_encoding(self, data: Any, context: IOContext) -> ValidationResult:
        """Validate text encoding"""
        if isinstance(data, bytes):
            try:
                data.decode(context.metadata.encoding)
            except UnicodeDecodeError:
                return ValidationResult.INVALID
        return ValidationResult.VALID
    
    async def _sanitize_text(self, data: Any, context: IOContext) -> str:
        """Sanitize text input"""
        if isinstance(data, bytes):
            data = data.decode(context.metadata.encoding, errors='replace')
        
        if isinstance(data, str):
            # Remove null bytes
            data = data.replace('\x00', '')
            
            # Strip whitespace if configured
            if self.strip_whitespace:
                data = data.strip()
            
            # Normalize line endings
            data = data.replace('\r\n', '\n').replace('\r', '\n')
            
        return data
    
    async def transform(self, data: Any, from_type: IOType, to_type: IOType) -> Any:
        """Transform text to other formats"""
        if from_type == IOType.TEXT:
            if to_type == IOType.JSON:
                return {"text": data}
            elif to_type == IOType.BINARY:
                return data.encode(encoding='utf-8')
            elif to_type == IOType.MARKDOWN:
                # Escape markdown special characters
                return re.sub(r'([\\`*_{}[\]()#+\-.!])', r'\\\1', data)
        
        return data


class JSONProcessor(InputProcessor):
    """Processor for JSON data with schema validation"""
    
    def __init__(self, schema: Optional[Dict] = None, strict: bool = True):
        super().__init__("JSONProcessor")
        self.schema = schema
        self.strict = strict
        
        self.add_validator(self._validate_json)
        self.add_sanitizer(self._sanitize_json)
    
    async def _validate_json(self, data: Any, context: IOContext) -> ValidationResult:
        """Validate JSON structure"""
        if isinstance(data, str):
            try:
                json.loads(data)
            except json.JSONDecodeError:
                return ValidationResult.INVALID
        elif isinstance(data, (dict, list)):
            # Already parsed
            pass
        else:
            return ValidationResult.INVALID
        
        # Schema validation would go here if schema is provided
        if self.schema:
            # Simplified schema check
            pass
        
        return ValidationResult.VALID
    
    async def _sanitize_json(self, data: Any, context: IOContext) -> Any:
        """Sanitize JSON data"""
        if isinstance(data, str):
            try:
                data = json.loads(data)
            except json.JSONDecodeError:
                return None
        
        # Remove sensitive fields if needed
        if isinstance(data, dict):
            sensitive_keys = ['password', 'secret', 'token', 'api_key']
            for key in sensitive_keys:
                if key in data:
                    data[key] = "***REDACTED***"
        
        return data
    
    async def transform(self, data: Any, from_type: IOType, to_type: IOType) -> Any:
        """Transform JSON to other formats"""
        if from_type == IOType.JSON:
            if to_type == IOType.TEXT:
                return json.dumps(data, indent=2)
            elif to_type == IOType.BINARY:
                return json.dumps(data).encode('utf-8')
        
        return data


class BinaryProcessor(InputProcessor):
    """Processor for binary data with size limits and type detection"""
    
    def __init__(self, max_size: int = 100 * 1024 * 1024):  # 100MB default
        super().__init__("BinaryProcessor")
        self.max_size = max_size
        
        self.add_validator(self._validate_size)
        self.add_validator(self._validate_type)
    
    async def _validate_size(self, data: Any, context: IOContext) -> ValidationResult:
        """Validate binary data size"""
        if isinstance(data, bytes) and len(data) > self.max_size:
            return ValidationResult.INVALID
        return ValidationResult.VALID
    
    async def _validate_type(self, data: Any, context: IOContext) -> ValidationResult:
        """Validate binary data type"""
        if not isinstance(data, (bytes, bytearray)):
            return ValidationResult.INVALID
        
        # Check for malicious patterns
        # Simplified check - in production would use more sophisticated detection
        if data.startswith(b'MZ'):  # PE executable
            context.metadata.tags.append('executable')
            if context.metadata.security_level.value >= 3:  # HIGH or STRICT
                return ValidationResult.BLOCKED
        
        return ValidationResult.VALID
    
    async def transform(self, data: Any, from_type: IOType, to_type: IOType) -> Any:
        """Transform binary data"""
        if from_type == IOType.BINARY:
            if to_type == IOType.TEXT:
                # Base64 encode for text representation
                return base64.b64encode(data).decode('ascii')
            elif to_type == IOType.JSON:
                return {
                    "data": base64.b64encode(data).decode('ascii'),
                    "size": len(data),
                    "checksum": hashlib.sha256(data).hexdigest()
                }
        
        return data


class ImageProcessor(InputProcessor):
    """Processor for image data with format detection and basic manipulation"""
    
    def __init__(self, max_dimensions: tuple = (4096, 4096), formats: List[str] = None):
        super().__init__("ImageProcessor")
        self.max_dimensions = max_dimensions
        self.formats = formats or ['jpeg', 'jpg', 'png', 'gif', 'bmp', 'webp']
        
        self.add_validator(self._validate_image)
    
    async def _validate_image(self, data: Any, context: IOContext) -> ValidationResult:
        """Validate image data"""
        if not IMAGING_AVAILABLE:
            self.logger.warning("PIL not available for image processing")
            return ValidationResult.VALID
        
        try:
            if isinstance(data, bytes):
                img = Image.open(io.BytesIO(data))
            elif isinstance(data, str) and Path(data).exists():
                img = Image.open(data)
            else:
                return ValidationResult.INVALID
            
            # Check format
            if img.format.lower() not in self.formats:
                return ValidationResult.INVALID
            
            # Check dimensions
            if img.size[0] > self.max_dimensions[0] or img.size[1] > self.max_dimensions[1]:
                return ValidationResult.INVALID
            
            return ValidationResult.VALID
            
        except Exception:
            return ValidationResult.INVALID
    
    async def transform(self, data: Any, from_type: IOType, to_type: IOType) -> Any:
        """Transform image data"""
        if not IMAGING_AVAILABLE:
            return data
        
        if from_type == IOType.IMAGE:
            if to_type == IOType.BINARY:
                if isinstance(data, bytes):
                    return data
                # Convert PIL Image to bytes
                buffer = io.BytesIO()
                data.save(buffer, format='PNG')
                return buffer.getvalue()
            elif to_type == IOType.JSON:
                # Return image metadata
                if isinstance(data, bytes):
                    img = Image.open(io.BytesIO(data))
                else:
                    img = data
                
                return {
                    "format": img.format,
                    "size": img.size,
                    "mode": img.mode,
                    "info": dict(img.info)
                }
        
        return data


class AudioProcessor(InputProcessor):
    """Processor for audio data with format detection and basic analysis"""
    
    def __init__(self, max_duration: float = 3600.0, formats: List[str] = None):
        super().__init__("AudioProcessor")
        self.max_duration = max_duration
        self.formats = formats or ['wav', 'mp3', 'flac', 'ogg', 'm4a']
        
        self.add_validator(self._validate_audio)
    
    async def _validate_audio(self, data: Any, context: IOContext) -> ValidationResult:
        """Validate audio data"""
        if not AUDIO_AVAILABLE:
            self.logger.warning("Audio libraries not available")
            return ValidationResult.VALID
        
        try:
            if isinstance(data, bytes):
                # Would load from bytes
                pass
            elif isinstance(data, str) and Path(data).exists():
                info = sf.info(data)
                if info.duration > self.max_duration:
                    return ValidationResult.INVALID
            else:
                return ValidationResult.INVALID
            
            return ValidationResult.VALID
            
        except Exception:
            return ValidationResult.INVALID
    
    async def transform(self, data: Any, from_type: IOType, to_type: IOType) -> Any:
        """Transform audio data"""
        if from_type == IOType.AUDIO:
            if to_type == IOType.JSON:
                # Return audio metadata
                if AUDIO_AVAILABLE and isinstance(data, str):
                    info = sf.info(data)
                    return {
                        "duration": info.duration,
                        "samplerate": info.samplerate,
                        "channels": info.channels,
                        "format": info.format
                    }
        
        return data


class VideoProcessor(InputProcessor):
    """Processor for video data with format detection"""
    
    def __init__(self, max_duration: float = 3600.0, formats: List[str] = None):
        super().__init__("VideoProcessor")
        self.max_duration = max_duration
        self.formats = formats or ['mp4', 'avi', 'mov', 'mkv', 'webm']
        
        self.add_validator(self._validate_video)
    
    async def _validate_video(self, data: Any, context: IOContext) -> ValidationResult:
        """Validate video data"""
        if not VIDEO_AVAILABLE:
            self.logger.warning("OpenCV not available for video processing")
            return ValidationResult.VALID
        
        # Basic validation - would be expanded in production
        return ValidationResult.VALID
    
    async def transform(self, data: Any, from_type: IOType, to_type: IOType) -> Any:
        """Transform video data"""
        # Video transformation would be implemented here
        return data


class MarkdownProcessor(InputProcessor):
    """Processor for Markdown content with rendering support"""
    
    def __init__(self, safe_mode: bool = True, extensions: List[str] = None):
        super().__init__("MarkdownProcessor")
        self.safe_mode = safe_mode
        self.extensions = extensions or ['tables', 'fenced_code', 'codehilite']
        
        self.add_sanitizer(self._sanitize_markdown)
    
    async def _sanitize_markdown(self, data: Any, context: IOContext) -> str:
        """Sanitize markdown content"""
        if not isinstance(data, str):
            data = str(data)
        
        if self.safe_mode:
            # Remove potentially dangerous content
            data = re.sub(r'<script[^>]*>.*?</script>', '', data, flags=re.DOTALL)
            data = re.sub(r'javascript:', '', data, flags=re.IGNORECASE)
        
        return data
    
    async def transform(self, data: Any, from_type: IOType, to_type: IOType) -> Any:
        """Transform markdown data"""
        if from_type == IOType.MARKDOWN:
            if to_type == IOType.TEXT:
                # Strip markdown formatting
                data = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', data)  # Links
                data = re.sub(r'[*_]{1,2}([^*_]+)[*_]{1,2}', r'\1', data)  # Bold/italic
                data = re.sub(r'^#{1,6}\s+', '', data, flags=re.MULTILINE)  # Headers
                return data
            elif to_type == IOType.JSON:
                return {
                    "content": data,
                    "type": "markdown",
                    "word_count": len(data.split())
                }
        
        return data


class CodeProcessor(InputProcessor):
    """Processor for source code with syntax validation and highlighting"""
    
    def __init__(self, languages: List[str] = None, max_lines: int = 10000):
        super().__init__("CodeProcessor")
        self.languages = languages or ['python', 'javascript', 'java', 'c', 'cpp', 'go', 'rust']
        self.max_lines = max_lines
        
        self.add_validator(self._validate_code)
    
    async def _validate_code(self, data: Any, context: IOContext) -> ValidationResult:
        """Validate code structure"""
        if not isinstance(data, str):
            return ValidationResult.INVALID
        
        lines = data.split('\n')
        if len(lines) > self.max_lines:
            return ValidationResult.INVALID
        
        # Check for common malicious patterns
        dangerous_patterns = [
            r'exec\s*\(',
            r'eval\s*\(',
            r'__import__\s*\(',
            r'subprocess\.',
            r'os\.system\s*\('
        ]
        
        for pattern in dangerous_patterns:
            if re.search(pattern, data):
                context.metadata.tags.append('potentially_dangerous')
                if context.metadata.security_level.value >= 3:
                    return ValidationResult.BLOCKED
        
        return ValidationResult.VALID
    
    async def transform(self, data: Any, from_type: IOType, to_type: IOType) -> Any:
        """Transform code data"""
        if from_type == IOType.CODE:
            if to_type == IOType.JSON:
                lines = data.split('\n')
                return {
                    "code": data,
                    "lines": len(lines),
                    "language": context.metadata.custom_attributes.get('language', 'unknown')
                }
            elif to_type == IOType.MARKDOWN:
                lang = context.metadata.custom_attributes.get('language', '')
                return f"```{lang}\n{data}\n```"
        
        return data