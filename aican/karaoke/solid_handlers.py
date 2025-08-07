"""
Refactored Karaoke handlers following SOLID principles.

This module splits the monolithic BaseKaraokeHandler into focused,
single-responsibility classes.
"""

import json
import tempfile
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, urlparse

from ..protocols.service_protocols import (
    HTTPHandlerInterface,
    VideoProcessorInterface,
    FileServerInterface,
    HealthCheckInterface,
    BaseHTTPHandler,
)


class KaraokePageHandler(BaseHTTPHandler):
    """Handles karaoke page serving following SRP."""

    def __init__(self, page_template: Optional[str] = None):
        super().__init__("karaoke_page")
        self.register_path("/")
        self.register_path("/enhanced")
        self._page_template = page_template or self._default_template()

    def handle_get(self, path: str, query_params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle GET requests for karaoke pages."""
        if path in ["/", "/enhanced"]:
            return {"content_type": "text/html", "content": self._page_template, "status_code": 200}
        return self._create_error_response("Page not found", 404)

    def handle_post(self, path: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """POST not supported for page handler."""
        return self._create_error_response("Method not allowed", 405)

    def _default_template(self) -> str:
        """Default karaoke page template."""
        return """
        <!DOCTYPE html>
        <html>
        <head>
            <title>AiKara Vietnamese Karaoke</title>
            <meta charset="UTF-8">
        </head>
        <body>
            <h1>AiKara Vietnamese Karaoke</h1>
            <p>Welcome to the Vietnamese Karaoke System</p>
        </body>
        </html>
        """


class HealthCheckHandler(BaseHTTPHandler):
    """Handles health check endpoints following SRP."""

    def __init__(self, health_checker: HealthCheckInterface):
        super().__init__("health_check")
        self.register_path("/health")
        self._health_checker = health_checker

    def handle_get(self, path: str, query_params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle GET requests for health checks."""
        if path == "/health":
            try:
                # This would be async in real implementation
                health_status = {
                    "status": "healthy",
                    "timestamp": time.time(),
                    "service": self._health_checker.get_service_name(),
                }
                return self._create_success_response(health_status)
            except Exception as e:
                return self._create_error_response(f"Health check failed: {str(e)}", 500)

        return self._create_error_response("Path not found", 404)

    def handle_post(self, path: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """POST not supported for health check."""
        return self._create_error_response("Method not allowed", 405)


class SongCatalogHandler(BaseHTTPHandler):
    """Handles song catalog operations following SRP."""

    def __init__(self, song_repository):
        super().__init__("song_catalog")
        self.register_path("/api/songs")
        self.register_path("/search")
        self._song_repository = song_repository

    def handle_get(self, path: str, query_params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle GET requests for song catalog."""
        if path == "/api/songs":
            return self._list_songs()
        return self._create_error_response("Path not found", 404)

    def handle_post(self, path: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle POST requests for song search."""
        if path == "/search":
            return self._search_songs(data)
        return self._create_error_response("Path not found", 404)

    def _list_songs(self) -> Dict[str, Any]:
        """List all available songs."""
        try:
            songs = self._song_repository.get_all_songs()
            formatted_songs = []

            for song_key, song_data in songs.items():
                formatted_songs.append(
                    {
                        "id": song_key,
                        "title": song_key.title(),
                        "artist": song_data.get("artist", "Unknown"),
                        "confidence": song_data.get("confidence", 0.0),
                    }
                )

            return self._create_success_response(formatted_songs)
        except Exception as e:
            return self._create_error_response(f"Failed to list songs: {str(e)}", 500)

    def _search_songs(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Search songs by query."""
        try:
            query = data.get("query", "").lower()
            if not query:
                return self._create_error_response("Query parameter required", 400)

            songs = self._song_repository.search_songs(query)
            formatted_results = []

            for song_key, song_data in songs.items():
                formatted_results.append(
                    {
                        "id": song_key,
                        "title": song_key.title(),
                        "artist": song_data.get("artist", "Unknown"),
                        "confidence": song_data.get("confidence", 0.0),
                    }
                )

            return self._create_success_response(formatted_results)
        except Exception as e:
            return self._create_error_response(f"Search failed: {str(e)}", 500)


class VideoGenerationHandler(BaseHTTPHandler):
    """Handles video generation requests following SRP."""

    def __init__(self, video_processor: VideoProcessorInterface, song_repository):
        super().__init__("video_generation")
        self.register_path("/generate-video")
        self._video_processor = video_processor
        self._song_repository = song_repository
        self._processing_jobs: Dict[str, Dict[str, Any]] = {}

    def handle_get(self, path: str, query_params: Dict[str, Any]) -> Dict[str, Any]:
        """GET not supported for video generation."""
        return self._create_error_response("Method not allowed", 405)

    def handle_post(self, path: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle POST requests for video generation."""
        if path == "/generate-video":
            return self._generate_video(data)
        return self._create_error_response("Path not found", 404)

    def _generate_video(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate video for specified song."""
        try:
            song_title = data.get("song", "").lower()
            if not song_title:
                return self._create_error_response("Song parameter required", 400)

            if not self._song_repository.has_song(song_title):
                return self._create_error_response(f"Song '{song_title}' not found", 404)

            # Start background video generation
            video_id = str(uuid.uuid4())
            self._processing_jobs[video_id] = {
                "status": "processing",
                "song": song_title,
                "created_at": time.time(),
            }

            thread = threading.Thread(
                target=self._generate_video_background, args=(video_id, song_title)
            )
            thread.daemon = True
            thread.start()

            response_data = {
                "status": "processing",
                "video_id": video_id,
                "message": f"Generating video for '{song_title}'",
            }

            return {
                "content_type": "application/json",
                "content": json.dumps(response_data),
                "status_code": 202,
            }

        except Exception as e:
            return self._create_error_response(f"Video generation failed: {str(e)}", 500)

    def _generate_video_background(self, video_id: str, song_title: str) -> None:
        """Generate video in background thread."""
        try:
            # This would use the video processor interface in real implementation
            print(f"Generating video {video_id} for song: {song_title}")
            time.sleep(2)  # Simulate processing

            if video_id in self._processing_jobs:
                self._processing_jobs[video_id]["status"] = "completed"

        except Exception as e:
            if video_id in self._processing_jobs:
                self._processing_jobs[video_id]["status"] = "failed"
                self._processing_jobs[video_id]["error"] = str(e)


class SongRepository:
    """Repository for song data following SRP."""

    def __init__(self, songs_data: Optional[Dict[str, Any]] = None):
        self._songs = songs_data or {}

    def get_all_songs(self) -> Dict[str, Any]:
        """Get all songs."""
        return self._songs.copy()

    def search_songs(self, query: str) -> Dict[str, Any]:
        """Search songs by query."""
        results = {}
        query_lower = query.lower()

        for song_key, song_data in self._songs.items():
            if (
                query_lower in song_key.lower()
                or query_lower in song_data.get("artist", "").lower()
            ):
                results[song_key] = song_data

        return results

    def has_song(self, song_key: str) -> bool:
        """Check if song exists."""
        return song_key in self._songs

    def get_song(self, song_key: str) -> Optional[Dict[str, Any]]:
        """Get specific song data."""
        return self._songs.get(song_key)


class KaraokeHealthChecker:
    """Health checker for karaoke services."""

    def __init__(self, song_repository: SongRepository, processing_dir: Path):
        self._song_repository = song_repository
        self._processing_dir = processing_dir

    async def check_health(self) -> Dict[str, Any]:
        """Perform health check."""
        return {
            "status": "healthy",
            "timestamp": time.time(),
            "songs_count": len(self._song_repository.get_all_songs()),
            "processing_dir": str(self._processing_dir),
            "processing_dir_exists": self._processing_dir.exists(),
        }

    def get_service_name(self) -> str:
        """Get service name."""
        return "karaoke_service"
