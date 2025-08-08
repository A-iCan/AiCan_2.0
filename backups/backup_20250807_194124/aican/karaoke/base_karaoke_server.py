#!/usr/bin/env python3
"""
Base Karaoke Server Handler
Consolidated common functionality from multiple karaoke server implementations
"""

import http.server
import json
import os
import time
import threading
import signal
import sys
import tempfile
import uuid
from urllib.parse import urlparse, parse_qs
from pathlib import Path
from typing import Dict, Any, Optional


class BaseKaraokeHandler(http.server.SimpleHTTPRequestHandler):
    """Base class for Vietnamese karaoke server handlers"""
    
    def __init__(self, *args, **kwargs):
        # Create processing directory for video generation
        self.processing_dir = Path(tempfile.gettempdir()) / "aikara_video_processing"
        self.processing_dir.mkdir(exist_ok=True)
        
        # Initialize with empty lyrics database (to be overridden by subclasses)
        self.vietnamese_lyrics = {}
        
        super().__init__(*args, **kwargs)
    
    def do_GET(self):
        """Handle GET requests"""
        if self.path == '/' or self.path == '/enhanced':
            self.send_karaoke_page()
        elif self.path == '/health':
            self.send_health_check()
        elif self.path.startswith('/video/'):
            self.serve_video_file()
        elif self.path == '/list-videos':
            self.list_available_videos()
        elif self.path == '/api/songs':
            self.send_songs_list()
        else:
            super().do_GET()
    
    def do_POST(self):
        """Handle POST requests"""
        if self.path == '/generate-video':
            self.handle_video_generation()
        elif self.path == '/search':
            self.handle_search()
        else:
            self.send_error(404, "Not found")
    
    def send_karaoke_page(self):
        """Send the main karaoke interface page"""
        html_content = self.get_karaoke_html()
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.send_header('Content-length', str(len(html_content)))
        self.end_headers()
        self.wfile.write(html_content.encode())
    
    def send_health_check(self):
        """Send health check response"""
        health_status = {
            "status": "healthy",
            "timestamp": time.time(),
            "songs_count": len(self.vietnamese_lyrics),
            "processing_dir": str(self.processing_dir),
            "processing_dir_exists": self.processing_dir.exists()
        }
        
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(health_status).encode())
    
    def send_songs_list(self):
        """Send list of available songs"""
        songs = []
        for song_key, song_data in self.vietnamese_lyrics.items():
            songs.append({
                "id": song_key,
                "title": song_key.title(),
                "artist": song_data.get("artist", "Unknown"),
                "confidence": song_data.get("confidence", 0.0)
            })
        
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(songs).encode())
    
    def handle_video_generation(self):
        """Handle video generation requests"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            song_title = data.get('song', '').lower()
            
            if song_title not in self.vietnamese_lyrics:
                self.send_error(404, f"Song '{song_title}' not found")
                return
            
            # Generate video in background
            video_id = str(uuid.uuid4())
            thread = threading.Thread(
                target=self._generate_video_background,
                args=(video_id, song_title)
            )
            thread.daemon = True
            thread.start()
            
            response = {
                "status": "processing",
                "video_id": video_id,
                "message": f"Generating video for '{song_title}'"
            }
            
            self.send_response(202)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())
            
        except Exception as e:
            self.send_error(500, f"Error processing request: {str(e)}")
    
    def handle_search(self):
        """Handle song search requests"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            query = data.get('query', '').lower()
            results = []
            
            for song_key, song_data in self.vietnamese_lyrics.items():
                if query in song_key.lower() or query in song_data.get('artist', '').lower():
                    results.append({
                        "id": song_key,
                        "title": song_key.title(),
                        "artist": song_data.get("artist", "Unknown"),
                        "confidence": song_data.get("confidence", 0.0)
                    })
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(results).encode())
            
        except Exception as e:
            self.send_error(500, f"Error processing search: {str(e)}")
    
    def serve_video_file(self):
        """Serve generated video files"""
        try:
            video_name = self.path.split('/')[-1]
            video_path = self.processing_dir / video_name
            
            if not video_path.exists():
                self.send_error(404, "Video not found")
                return
            
            self.send_response(200)
            self.send_header('Content-type', 'video/mp4')
            self.send_header('Content-length', str(video_path.stat().st_size))
            self.end_headers()
            
            with open(video_path, 'rb') as f:
                self.wfile.write(f.read())
                
        except Exception as e:
            self.send_error(500, f"Error serving video: {str(e)}")
    
    def list_available_videos(self):
        """List all available video files"""
        try:
            videos = []
            if self.processing_dir.exists():
                for video_file in self.processing_dir.glob("*.mp4"):
                    videos.append({
                        "name": video_file.name,
                        "size": video_file.stat().st_size,
                        "url": f"/video/{video_file.name}"
                    })
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(videos).encode())
            
        except Exception as e:
            self.send_error(500, f"Error listing videos: {str(e)}")
    
    def _generate_video_background(self, video_id: str, song_title: str):
        """Generate video in background thread (to be overridden by subclasses)"""
        # Basic implementation - subclasses should override for specific video generation
        print(f"Generating video {video_id} for song: {song_title}")
        time.sleep(2)  # Simulate processing time
    
    def get_karaoke_html(self) -> str:
        """Get the HTML content for karaoke interface (to be overridden by subclasses)"""
        return """
        <!DOCTYPE html>
        <html>
        <head>
            <title>AiKara Vietnamese Karaoke</title>
            <meta charset="UTF-8">
        </head>
        <body>
            <h1>AiKara Vietnamese Karaoke</h1>
            <p>Base karaoke interface - override get_karaoke_html() in subclass</p>
        </body>
        </html>
        """


class KaraokeServer:
    """Karaoke server manager"""
    
    def __init__(self, handler_class=BaseKaraokeHandler, port=8887):
        self.handler_class = handler_class
        self.port = port
        self.httpd = None
        self.server_thread = None
        self.running = False
    
    def start(self):
        """Start the karaoke server"""
        try:
            self.httpd = http.server.HTTPServer(("", self.port), self.handler_class)
            self.server_thread = threading.Thread(target=self.httpd.serve_forever)
            self.server_thread.daemon = True
            self.server_thread.start()
            self.running = True
            print(f"🎤 Karaoke server started on http://localhost:{self.port}")
            return True
        except Exception as e:
            print(f"❌ Failed to start server: {e}")
            return False
    
    def stop(self):
        """Stop the karaoke server"""
        if self.httpd:
            self.httpd.shutdown()
            self.running = False
            print("🛑 Karaoke server stopped")
    
    def wait_forever(self):
        """Keep server running until interrupted"""
        try:
            while self.running:
                time.sleep(1)
        except KeyboardInterrupt:
            self.stop()


def setup_signal_handlers(server):
    """Setup signal handlers for graceful shutdown"""
    def signal_handler(signum, frame):
        print(f"\n📶 Received signal {signum}")
        server.stop()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)