#!/usr/bin/env python3
"""
Input Validation Utilities
Comprehensive validation for Vietnamese karaoke system
"""

import re

# import magic  # Commented out for compatibility
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

from pydantic import BaseModel, Field, validator


class YouTubeProcessRequest(BaseModel):
    """Validation model for YouTube processing requests"""

    url: str = Field(..., description="YouTube video URL")

    @validator("url")
    def validate_youtube_url(cls, v):
        if not v:
            raise ValueError("URL is required")

        # Check URL length
        if len(v) > 2048:
            raise ValueError("URL too long")

        # Validate YouTube URL pattern
        youtube_patterns = [
            r"^https://(?:www\.)?youtube\.com/watch\?v=[\w-]{11}(?:&.*)?$",
            r"^https://youtu\.be/[\w-]{11}(?:\?.*)?$",
        ]

        if not any(re.match(pattern, v) for pattern in youtube_patterns):
            raise ValueError("Invalid YouTube URL format")

        # Check for suspicious parameters
        parsed = urlparse(v)
        if parsed.query:
            # Allow only safe parameters
            safe_params = {"v", "t", "list", "index", "ab_channel"}
            query_params = set(param.split("=")[0] for param in parsed.query.split("&"))
            if not query_params.issubset(safe_params):
                raise ValueError("URL contains suspicious parameters")

        return v


class FileUploadRequest(BaseModel):
    """Validation model for file upload requests"""

    filename: str = Field(..., description="Original filename")
    content_type: Optional[str] = Field(None, description="MIME content type")
    file_size: int = Field(..., description="File size in bytes")

    @validator("filename")
    def validate_filename(cls, v):
        if not v or len(v) > 255:
            raise ValueError("Invalid filename length")

        # Check for dangerous patterns
        dangerous_patterns = ["..", "<", ">", "|", ":", "*", "?", '"', "\x00"]
        if any(pattern in v for pattern in dangerous_patterns):
            raise ValueError("Filename contains dangerous characters")

        # Check extension
        allowed_extensions = {
            ".mp3",
            ".wav",
            ".m4a",
            ".aac",
            ".flac",
            ".mp4",
            ".avi",
            ".mov",
            ".mkv",
            ".webm",
        }
        file_ext = Path(v).suffix.lower()
        if file_ext not in allowed_extensions:
            raise ValueError(f"File extension {file_ext} not allowed")

        return v

    @validator("file_size")
    def validate_file_size(cls, v):
        max_size = 100 * 1024 * 1024  # 100MB
        if v <= 0:
            raise ValueError("File size must be positive")
        if v > max_size:
            raise ValueError(f"File size {v} exceeds maximum {max_size} bytes")
        return v


class ProcessingStatusRequest(BaseModel):
    """Validation model for processing status requests"""

    job_id: str = Field(..., description="Processing job ID")

    @validator("job_id")
    def validate_job_id(cls, v):
        if not v:
            raise ValueError("Job ID is required")

        # Job ID should be alphanumeric with underscores/hyphens
        if not re.match(r"^[a-zA-Z0-9_-]+$", v):
            raise ValueError("Invalid job ID format")

        if len(v) > 64:
            raise ValueError("Job ID too long")

        return v


class VietnameseSongRequest(BaseModel):
    """Validation model for Vietnamese song metadata"""

    title: str = Field(..., description="Song title")
    artist: str = Field(..., description="Artist name")
    lyrics: Optional[List[str]] = Field(None, description="Song lyrics")

    @validator("title", "artist")
    def validate_text_fields(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError("Field cannot be empty")

        if len(v) > 200:
            raise ValueError("Text too long")

        # Check for Vietnamese characters (optional validation)
        vietnamese_chars = re.compile(
            r"[àáảãạăắằẳẵặâấầẩẫậèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵđ]"
        )
        if not vietnamese_chars.search(v.lower()):
            # Warning: might not be Vietnamese content
            pass

        return v.strip()

    @validator("lyrics")
    def validate_lyrics(cls, v):
        if v is None:
            return v

        if len(v) > 100:  # Max 100 lines
            raise ValueError("Too many lyrics lines")

        for line in v:
            if len(line) > 500:  # Max 500 chars per line
                raise ValueError("Lyrics line too long")

        return v


class APIKeyRequest(BaseModel):
    """Validation model for API key requests"""

    api_key: str = Field(..., description="API key")
    service: str = Field(..., description="Service name")

    @validator("api_key")
    def validate_api_key(cls, v):
        if not v:
            raise ValueError("API key is required")

        # API keys should be reasonable length
        if len(v) < 10 or len(v) > 200:
            raise ValueError("Invalid API key length")

        # Should be alphanumeric with some special chars
        if not re.match(r"^[a-zA-Z0-9_.-]+$", v):
            raise ValueError("Invalid API key format")

        return v

    @validator("service")
    def validate_service(cls, v):
        allowed_services = {"genius", "musixmatch", "chartlyrics", "youtube"}
        if v not in allowed_services:
            raise ValueError(f"Service must be one of: {allowed_services}")
        return v


def validate_file_content(
    file_path: Path, expected_type: str = "auto"
) -> Tuple[bool, str]:
    """
    Validate file content using file extension (simplified for compatibility)
    """
    try:
        if not file_path.exists():
            return False, "File does not exist"

        # Check file size
        file_size = file_path.stat().st_size
        if file_size > 100 * 1024 * 1024:  # 100MB
            return False, "File too large"

        # Validate file extension (simplified validation)
        allowed_extensions = {
            ".mp3",
            ".wav",
            ".m4a",
            ".aac",
            ".flac",
            ".mp4",
            ".avi",
            ".mov",
            ".mkv",
            ".webm",
        }

        file_extension = file_path.suffix.lower()
        if file_extension not in allowed_extensions:
            return False, f"File extension {file_extension} not allowed"

        return True, "Valid"

    except Exception as e:
        return False, f"Validation error: {str(e)}"


def sanitize_user_input(input_text: str, max_length: int = 1000) -> str:
    """
    Sanitize user input text
    """
    if not input_text:
        return ""

    # Remove control characters
    sanitized = re.sub(r"[\x00-\x1f\x7f-\x9f]", "", input_text)

    # Limit length
    if len(sanitized) > max_length:
        sanitized = sanitized[:max_length]

    # Remove leading/trailing whitespace
    return sanitized.strip()


def validate_vietnamese_text(text: str) -> Tuple[bool, float]:
    """
    Validate if text contains Vietnamese characters and estimate confidence
    """
    if not text:
        return False, 0.0

    # Vietnamese character patterns
    vietnamese_chars = re.findall(
        r"[àáảãạăắằẳẵặâấầẩẫậèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵđ]",
        text.lower(),
    )

    total_chars = len(
        re.findall(
            r"[a-zàáảãạăắằẳẵặâấầẩẫậèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵđ]",
            text.lower(),
        )
    )

    if total_chars == 0:
        return False, 0.0

    confidence = len(vietnamese_chars) / total_chars
    is_vietnamese = confidence > 0.1  # At least 10% Vietnamese characters

    return is_vietnamese, confidence


from collections import defaultdict

# Rate limiting decorator
from functools import wraps
from time import time

_rate_limit_store = defaultdict(list)


def rate_limit(max_requests: int = 10, window_seconds: int = 60):
    """
    Rate limiting decorator
    """

    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Get client identifier (could be IP, user ID, etc.)
            client_id = kwargs.get("client_id", "default")

            now = time()

            # Clean old requests
            _rate_limit_store[client_id] = [
                req_time
                for req_time in _rate_limit_store[client_id]
                if now - req_time < window_seconds
            ]

            # Check rate limit
            if len(_rate_limit_store[client_id]) >= max_requests:
                raise ValueError(
                    f"Rate limit exceeded: {max_requests} requests per {window_seconds} seconds"
                )

            # Record this request
            _rate_limit_store[client_id].append(now)

            return await func(*args, **kwargs)

        return wrapper

    return decorator
