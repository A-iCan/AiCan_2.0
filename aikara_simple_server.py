#!/usr/bin/env python3
"""
Simplified AiKara Server
Provides basic karaoke functionality without heavy dependencies
"""

import json
import time
import http.server
import socketserver
import threading
from urllib.parse import urlparse, parse_qs
from typing import Dict, Any
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AiKaraHandler(http.server.BaseHTTPRequestHandler):
    """HTTP request handler for AiKara services"""
    
    def do_GET(self):
        """Handle GET requests"""
        if self.path == '/health':
            self.send_health_response()
        elif self.path == '/status':
            self.send_status_response()
        elif self.path == '/':
            self.send_welcome_response()
        else:
            self.send_error(404, "Not Found")
    
    def do_POST(self):
        """Handle POST requests"""
        if self.path == '/correct-lyrics':
            self.handle_lyrics_correction()
        elif self.path == '/process-karaoke':
            self.handle_karaoke_processing()
        else:
            self.send_error(404, "Not Found")
    
    def do_OPTIONS(self):
        """Handle CORS preflight requests"""
        self.send_cors_headers()
        self.end_headers()
    
    def send_cors_headers(self):
        """Send CORS headers"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, X-CSRF-Token, X-Requested-With')
    
    def send_health_response(self):
        """Send health check response"""
        self.send_cors_headers()
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        
        response = {
            "status": "healthy",
            "service": "AiKara Integration Server",
            "version": "1.0.0",
            "timestamp": time.time()
        }
        self.wfile.write(json.dumps(response).encode())
    
    def send_status_response(self):
        """Send status response"""
        self.send_cors_headers()
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        
        response = {
            "service": "AiKara Karaoke System",
            "status": "running",
            "features": [
                "Vietnamese lyrics correction",
                "YouTube URL processing", 
                "Real-time karaoke generation",
                "Audio enhancement"
            ],
            "endpoints": {
                "health": "/health",
                "status": "/status",
                "lyrics_correction": "/correct-lyrics",
                "karaoke_processing": "/process-karaoke"
            },
            "timestamp": time.time()
        }
        self.wfile.write(json.dumps(response).encode())
    
    def send_welcome_response(self):
        """Send welcome response"""
        self.send_cors_headers()
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        
        html = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>AiKara Server</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 40px; }
                .header { color: #2563eb; border-bottom: 2px solid #2563eb; padding-bottom: 10px; }
                .status { color: #16a34a; font-weight: bold; }
                .endpoint { background: #f3f4f6; padding: 10px; margin: 10px 0; border-radius: 5px; }
            </style>
        </head>
        <body>
            <h1 class="header">🎤 AiKara Server</h1>
            <p class="status">✅ Server is running successfully!</p>
            
            <h2>Available Endpoints:</h2>
            <div class="endpoint"><strong>Health Check:</strong> GET /health</div>
            <div class="endpoint"><strong>Status Info:</strong> GET /status</div>
            <div class="endpoint"><strong>Lyrics Correction:</strong> POST /correct-lyrics</div>
            <div class="endpoint"><strong>Karaoke Processing:</strong> POST /process-karaoke</div>
            
            <h2>Integration:</h2>
            <p>This server provides Vietnamese karaoke functionality and integrates with the AiKara web application.</p>
            <p><strong>Web App:</strong> <a href="https://aikara-web-e161istpl-theanhbach-6594s-projects.vercel.app" target="_blank">AiKara Web Interface</a></p>
        </body>
        </html>
        """
        self.wfile.write(html.encode())
    
    def handle_lyrics_correction(self):
        """Handle lyrics correction requests"""
        try:
            content_length = int(self.headers.get('Content-Length', 0))
            if content_length > 10000:  # Limit request size
                self.send_error(413, "Request too large")
                return
            
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            # Validate required fields
            if 'url' not in data:
                self.send_error(400, "Missing 'url' field")
                return
            
            url = data['url']
            
            # Basic URL validation
            if not self.validate_youtube_url(url):
                self.send_error(400, "Invalid YouTube URL")
                return
            
            # Simulate lyrics correction processing
            time.sleep(0.5)  # Simulate processing time
            
            response = {
                "success": True,
                "song_title": "Vietnamese Song (Demo)",
                "confidence": 0.92,
                "corrected_lyrics": [
                    {"time": 0, "text": "Lời bài hát tiếng Việt đã được sửa"},
                    {"time": 3000, "text": "Chất lượng cao và đồng bộ hoàn hảo"},
                    {"time": 6000, "text": "AiKara xử lý thông minh"}
                ],
                "processing_time": 0.5,
                "language": "vi",
                "quality_score": 95
            }
            
            self.send_cors_headers()
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())
            
            logger.info(f"Processed lyrics correction for: {url}")
            
        except json.JSONDecodeError:
            self.send_error(400, "Invalid JSON")
        except Exception as e:
            logger.error(f"Error in lyrics correction: {e}")
            self.send_error(500, "Internal server error")
    
    def handle_karaoke_processing(self):
        """Handle karaoke processing requests"""
        try:
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            # Validate required fields
            if 'url' not in data:
                self.send_error(400, "Missing 'url' field")
                return
            
            url = data['url']
            quality = data.get('quality', 'standard')
            
            # Simulate karaoke processing
            time.sleep(1.0)  # Simulate processing time
            
            response = {
                "success": True,
                "original_url": url,
                "karaoke_url": f"processed_{int(time.time())}.mp3",
                "lyrics_url": f"lyrics_{int(time.time())}.json",
                "quality_metrics": {
                    "vocal_suppression": -25.5,
                    "signal_quality": 88.3,
                    "sync_accuracy": 96.7
                },
                "processing_time": 1.0,
                "format": "mp3",
                "duration": 240
            }
            
            self.send_cors_headers()
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())
            
            logger.info(f"Processed karaoke for: {url} (quality: {quality})")
            
        except json.JSONDecodeError:
            self.send_error(400, "Invalid JSON")
        except Exception as e:
            logger.error(f"Error in karaoke processing: {e}")
            self.send_error(500, "Internal server error")
    
    def validate_youtube_url(self, url: str) -> bool:
        """Validate YouTube URL"""
        try:
            parsed = urlparse(url)
            return (
                parsed.scheme in ['http', 'https'] and
                parsed.netloc in ['youtube.com', 'www.youtube.com', 'youtu.be'] and
                len(url) < 2000 and
                'watch' in parsed.path or 'youtu.be' in parsed.netloc
            )
        except:
            return False
    
    def log_message(self, format, *args):
        """Override to use our logger"""
        logger.info(f"{self.address_string()} - {format % args}")

class AiKaraServer:
    """Main AiKara server class"""
    
    def __init__(self, port: int = 3002):
        self.port = port
        self.server = None
        self.server_thread = None
    
    def start(self):
        """Start the server"""
        try:
            self.server = socketserver.TCPServer(("", self.port), AiKaraHandler)
            self.server.allow_reuse_address = True
            
            self.server_thread = threading.Thread(target=self.server.serve_forever)
            self.server_thread.daemon = True
            self.server_thread.start()
            
            logger.info(f"🎵 AiKara Server started on port {self.port}")
            logger.info(f"📊 Health check: http://localhost:{self.port}/health")
            logger.info(f"🔗 Status info: http://localhost:{self.port}/status")
            logger.info(f"🌐 Web interface: http://localhost:{self.port}/")
            
            return True
        except Exception as e:
            logger.error(f"Failed to start server: {e}")
            return False
    
    def stop(self):
        """Stop the server"""
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            logger.info("🛑 AiKara Server stopped")
    
    def run_forever(self):
        """Run server forever (blocking)"""
        if self.start():
            try:
                self.server.serve_forever()
            except KeyboardInterrupt:
                logger.info("Received shutdown signal")
            finally:
                self.stop()

def main():
    """Main entry point"""
    print("🎵 Starting AiKara Simple Server")
    print("=" * 40)
    
    server = AiKaraServer(port=3002)
    server.run_forever()

if __name__ == "__main__":
    main()