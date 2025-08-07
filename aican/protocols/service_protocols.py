"""
Service-related protocol definitions for interface segregation.
"""

from typing import Any, Dict, List, Optional, Protocol, runtime_checkable, BinaryIO
from pathlib import Path


@runtime_checkable
class HTTPHandlerInterface(Protocol):
    """Interface for HTTP request handling."""

    def handle_get(self, path: str, query_params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle GET requests for specific paths."""
        ...

    def handle_post(self, path: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle POST requests with data."""
        ...

    def get_supported_paths(self) -> List[str]:
        """Return list of paths this handler supports."""
        ...


@runtime_checkable
class VideoProcessorInterface(Protocol):
    """Interface for video processing operations."""

    async def generate_karaoke_video(
        self, audio_path: Path, lyrics: str, output_path: Path
    ) -> bool:
        """Generate karaoke video from audio and lyrics."""
        ...

    async def extract_audio(self, video_path: Path, output_path: Path) -> bool:
        """Extract audio track from video file."""
        ...

    def get_video_info(self, video_path: Path) -> Dict[str, Any]:
        """Get video metadata information."""
        ...


@runtime_checkable
class AudioProcessorInterface(Protocol):
    """Interface for audio processing operations."""

    async def process_audio(self, audio_path: Path, output_path: Path) -> bool:
        """Process audio file with enhancements."""
        ...

    def get_audio_duration(self, audio_path: Path) -> float:
        """Get duration of audio file in seconds."""
        ...

    async def normalize_audio(self, audio_path: Path, output_path: Path) -> bool:
        """Normalize audio levels."""
        ...


@runtime_checkable
class FileServerInterface(Protocol):
    """Interface for file serving operations."""

    async def serve_file(self, file_path: Path) -> Optional[BinaryIO]:
        """Serve a file from the filesystem."""
        ...

    def is_file_allowed(self, file_path: Path) -> bool:
        """Check if file is allowed to be served."""
        ...

    def get_mime_type(self, file_path: Path) -> str:
        """Get MIME type for the file."""
        ...


@runtime_checkable
class HealthCheckInterface(Protocol):
    """Interface for health checking operations."""

    async def check_health(self) -> Dict[str, Any]:
        """Perform health check and return status."""
        ...

    def get_service_name(self) -> str:
        """Get the name of the service being checked."""
        ...


class BaseHTTPHandler:
    """Base implementation for HTTP handlers following SRP."""

    def __init__(self, service_name: str):
        self.service_name = service_name
        self._supported_paths: List[str] = []

    def register_path(self, path: str) -> None:
        """Register a supported path."""
        if path not in self._supported_paths:
            self._supported_paths.append(path)

    def get_supported_paths(self) -> List[str]:
        """Return list of paths this handler supports."""
        return self._supported_paths.copy()

    def _create_error_response(self, message: str, status_code: int = 400) -> Dict[str, Any]:
        """Create standardized error response."""
        return {
            "error": True,
            "message": message,
            "status_code": status_code,
            "service": self.service_name,
        }

    def _create_success_response(self, data: Any = None) -> Dict[str, Any]:
        """Create standardized success response."""
        return {"error": False, "data": data, "status_code": 200, "service": self.service_name}
