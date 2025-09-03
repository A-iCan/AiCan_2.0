#!/usr/bin/env python3
"""
Security Configuration for Vietnamese Karaoke System
Centralized security settings and validation
"""

import os
import re
import secrets
from typing import List, Optional
from urllib.parse import urlparse


class SecurityConfig:
    """Centralized security configuration"""

    def __init__(self):
        # Environment-based configuration
        self.notion_api_token = self._get_required_env("NOTION_API_TOKEN")
        self.allowed_origins = self._get_env_list(
            "ALLOWED_ORIGINS", ["http://localhost:3000", "http://localhost:8003"]
        )
        self.max_file_size = int(os.getenv("MAX_FILE_SIZE_MB", "100")) * 1024 * 1024
        self.rate_limit_requests = int(os.getenv("RATE_LIMIT_REQUESTS", "100"))
        self.rate_limit_window = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "3600"))

        # Security settings
        self.session_secret = self._get_session_secret()
        self.cors_max_age = 86400  # 24 hours
        self.request_timeout = 30  # seconds

        # Validation patterns
        self.youtube_url_pattern = re.compile(
            r"^https://(?:www\.)?youtube\.com/watch\?v=[\w-]{11}(?:&.*)?$|"
            r"^https://youtu\.be/[\w-]{11}(?:\?.*)?$"
        )

        self.allowed_audio_extensions = {".mp3", ".wav", ".m4a", ".aac", ".flac"}
        self.allowed_video_extensions = {".mp4", ".avi", ".mov", ".mkv", ".webm"}
        self.allowed_mime_types = {
            "audio/mpeg",
            "audio/wav",
            "audio/mp4",
            "audio/aac",
            "audio/flac",
            "video/mp4",
            "video/x-msvideo",
            "video/quicktime",
            "video/x-matroska",
            "video/webm",
        }

    def _get_required_env(self, key: str) -> str:
        """Get required environment variable or raise error"""
        value = os.getenv(key)
        if not value:
            raise ValueError(f"Required environment variable {key} is not set")
        return value

    def _get_env_list(self, key: str, default: List[str]) -> List[str]:
        """Get environment variable as list"""
        value = os.getenv(key)
        if not value:
            return default
        return [origin.strip() for origin in value.split(",")]

    def _get_session_secret(self) -> str:
        """Get or generate session secret"""
        secret = os.getenv("SESSION_SECRET")
        if not secret:
            # Generate a secure random secret
            secret = secrets.token_hex(32)
            print(
                f"WARNING: Generated session secret. Set SESSION_SECRET environment variable to: {secret}"
            )
        return secret

    def validate_youtube_url(self, url: str) -> bool:
        """Validate YouTube URL format"""
        if not url or len(url) > 2048:  # Reasonable URL length limit
            return False
        return bool(self.youtube_url_pattern.match(url))

    def validate_file_upload(
        self, filename: str, content_type: Optional[str], file_size: int
    ) -> tuple[bool, str]:
        """Validate file upload parameters"""
        # Check file size
        if file_size > self.max_file_size:
            return (
                False,
                f"File size {file_size} exceeds maximum {self.max_file_size} bytes",
            )

        # Check filename
        if not filename or len(filename) > 255:
            return False, "Invalid filename"

        # Check for dangerous patterns
        dangerous_patterns = ["..", "/", "\\", "<", ">", "|", ":", "*", "?", '"']
        if any(pattern in filename for pattern in dangerous_patterns):
            return False, "Filename contains dangerous characters"

        # Check extension
        file_ext = os.path.splitext(filename)[1].lower()
        allowed_extensions = (
            self.allowed_audio_extensions | self.allowed_video_extensions
        )
        if file_ext not in allowed_extensions:
            return False, f"File extension {file_ext} not allowed"

        # Check MIME type if provided
        if content_type and content_type not in self.allowed_mime_types:
            return False, f"MIME type {content_type} not allowed"

        return True, "Valid"

    def sanitize_filename(self, filename: str) -> str:
        """Sanitize filename for safe storage"""
        # Remove dangerous characters
        sanitized = re.sub(r'[<>:"/\\|?*]', "_", filename)

        # Limit length
        name, ext = os.path.splitext(sanitized)
        if len(name) > 200:
            name = name[:200]

        return f"{name}{ext}"

    def validate_origin(self, origin: str) -> bool:
        """Validate if origin is allowed for CORS"""
        return origin in self.allowed_origins

    def get_security_headers(self) -> dict:
        """Get security headers for HTTP responses"""
        return {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "X-XSS-Protection": "1; mode=block",
            "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
            "Content-Security-Policy": "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'",
            "Referrer-Policy": "strict-origin-when-cross-origin",
        }


# Global security config instance
security_config = SecurityConfig()
