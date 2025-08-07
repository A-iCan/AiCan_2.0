"""
Composite HTTP handler that follows SOLID principles.

This handler delegates requests to specialized handlers, following the
Composite pattern while maintaining single responsibility.
"""

import http.server
import json
import urllib.parse
from typing import Dict, Any, List, Optional

from ..protocols.service_protocols import HTTPHandlerInterface
from .solid_handlers import (
    KaraokePageHandler,
    HealthCheckHandler,
    SongCatalogHandler,
    VideoGenerationHandler,
    SongRepository,
    KaraokeHealthChecker,
)


class SOLIDKaraokeHandler(http.server.SimpleHTTPRequestHandler):
    """
    Composite HTTP handler that delegates to specialized handlers.

    This follows the Open/Closed Principle - new handlers can be added
    without modifying this class.
    """

    def __init__(self, *args, **kwargs):
        # Initialize dependencies following DIP
        self._initialize_dependencies()
        super().__init__(*args, **kwargs)

    def _initialize_dependencies(self):
        """Initialize dependencies using constructor injection pattern."""
        # In a real implementation, these would be injected via DI container
        self._song_repository = SongRepository(self._get_default_songs())
        self._health_checker = KaraokeHealthChecker(
            self._song_repository, self._get_processing_dir()
        )

        # Initialize specialized handlers
        self._handlers: List[HTTPHandlerInterface] = [
            KaraokePageHandler(),
            HealthCheckHandler(self._health_checker),
            SongCatalogHandler(self._song_repository),
            VideoGenerationHandler(None, self._song_repository),  # VideoProcessor would be injected
        ]

        # Build path-to-handler mapping for efficient routing
        self._path_handlers: Dict[str, HTTPHandlerInterface] = {}
        for handler in self._handlers:
            for path in handler.get_supported_paths():
                self._path_handlers[path] = handler

    def do_GET(self):
        """Handle GET requests by delegating to appropriate handler."""
        try:
            parsed_url = urllib.parse.urlparse(self.path)
            path = parsed_url.path
            query_params = urllib.parse.parse_qs(parsed_url.query)

            handler = self._find_handler(path)
            if handler:
                response = handler.handle_get(path, query_params)
                self._send_response(response)
            else:
                # Fallback to parent for static file serving
                super().do_GET()

        except Exception as e:
            self._send_error_response(f"Internal server error: {str(e)}", 500)

    def do_POST(self):
        """Handle POST requests by delegating to appropriate handler."""
        try:
            parsed_url = urllib.parse.urlparse(self.path)
            path = parsed_url.path

            # Read POST data
            content_length = int(self.headers.get("Content-Length", 0))
            if content_length > 0:
                post_data = self.rfile.read(content_length)
                try:
                    data = json.loads(post_data.decode("utf-8"))
                except json.JSONDecodeError:
                    data = {}
            else:
                data = {}

            handler = self._find_handler(path)
            if handler:
                response = handler.handle_post(path, data)
                self._send_response(response)
            else:
                self._send_error_response("Not found", 404)

        except Exception as e:
            self._send_error_response(f"Internal server error: {str(e)}", 500)

    def _find_handler(self, path: str) -> Optional[HTTPHandlerInterface]:
        """Find appropriate handler for the given path."""
        # Direct match first
        if path in self._path_handlers:
            return self._path_handlers[path]

        # Pattern matching for dynamic paths
        for handler_path, handler in self._path_handlers.items():
            if self._path_matches(path, handler_path):
                return handler

        return None

    def _path_matches(self, request_path: str, handler_path: str) -> bool:
        """Check if request path matches handler path pattern."""
        # Simple pattern matching - can be extended for more complex patterns
        if handler_path.endswith("/*"):
            base_path = handler_path[:-2]
            return request_path.startswith(base_path)
        return request_path == handler_path

    def _send_response(self, response: Dict[str, Any]):
        """Send HTTP response based on handler response."""
        status_code = response.get("status_code", 200)
        content_type = response.get("content_type", "application/json")
        content = response.get("content", "")

        if isinstance(content, dict):
            content = json.dumps(content)

        if isinstance(content, str):
            content = content.encode("utf-8")

        self.send_response(status_code)
        self.send_header("Content-type", content_type)
        self.send_header("Content-length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _send_error_response(self, message: str, status_code: int):
        """Send standardized error response."""
        error_response = {"error": True, "message": message, "status_code": status_code}

        response = {
            "status_code": status_code,
            "content_type": "application/json",
            "content": error_response,
        }

        self._send_response(response)

    def _get_default_songs(self) -> Dict[str, Any]:
        """Get default song database - would be replaced by real data source."""
        return {
            "sample_song": {
                "artist": "Test Artist",
                "confidence": 0.95,
                "lyrics": "Sample lyrics here...",
            }
        }

    def _get_processing_dir(self):
        """Get processing directory."""
        from pathlib import Path
        import tempfile

        processing_dir = Path(tempfile.gettempdir()) / "aikara_video_processing"
        processing_dir.mkdir(exist_ok=True)
        return processing_dir


class SOLIDKaraokeServer:
    """
    Karaoke server using SOLID principles.

    This class follows SRP by only handling server lifecycle management.
    """

    def __init__(self, handler_class=SOLIDKaraokeHandler, port: int = 8887):
        self._handler_class = handler_class
        self._port = port
        self._httpd: Optional[http.server.HTTPServer] = None
        self._server_thread: Optional[Any] = None
        self._running = False

    def start(self) -> bool:
        """Start the karaoke server."""
        try:
            import threading

            self._httpd = http.server.HTTPServer(("", self._port), self._handler_class)
            self._server_thread = threading.Thread(target=self._httpd.serve_forever)
            self._server_thread.daemon = True
            self._server_thread.start()
            self._running = True

            print(f"🎤 SOLID Karaoke server started on http://localhost:{self._port}")
            return True

        except Exception as e:
            print(f"❌ Failed to start server: {e}")
            return False

    def stop(self) -> None:
        """Stop the karaoke server."""
        if self._httpd:
            self._httpd.shutdown()
            self._running = False
            print("🛑 SOLID Karaoke server stopped")

    def is_running(self) -> bool:
        """Check if server is running."""
        return self._running

    def wait_forever(self) -> None:
        """Keep server running until interrupted."""
        try:
            import time

            while self._running:
                time.sleep(1)
        except KeyboardInterrupt:
            self.stop()


# Factory function following the Factory pattern
def create_karaoke_server(port: int = 8887) -> SOLIDKaraokeServer:
    """
    Factory function to create a SOLID-compliant karaoke server.

    This follows the Factory pattern and can be extended to create
    different server configurations.
    """
    return SOLIDKaraokeServer(SOLIDKaraokeHandler, port)
