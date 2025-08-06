#!/usr/bin/env python3
"""
Direct AiKara Vietnamese Lyrics Correction API Server
Autonomous deployment for testing
"""

import os
import json
import time
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.parse
from aikara_automation import AiKaraAutomation

class LyricsCorrectionHandler(BaseHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        self.automation = AiKaraAutomation()
        super().__init__(*args, **kwargs)
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def do_GET(self):
        if self.path == '/health':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({"status": "healthy", "service": "Vietnamese Lyrics Correction"}).encode())
        else:
            self.send_response(404)
            self.end_headers()
    
    def do_POST(self):
        if self.path == '/correct-lyrics':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            
            try:
                data = json.loads(post_data.decode('utf-8'))
                youtube_url = data.get('url', '')
                
                if youtube_url:
                    result = self.automation.auto_detect_and_correct(youtube_url)
                    
                    self.send_response(200)
                    self.send_header('Content-type', 'application/json')
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.end_headers()
                    self.wfile.write(json.dumps(result, ensure_ascii=False).encode('utf-8'))
                else:
                    self.send_response(400)
                    self.send_header('Content-type', 'application/json')
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.end_headers()
                    self.wfile.write(b'{"error": "Missing URL"}')
            
            except Exception as e:
                self.send_response(500)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                error_response = {"error": f"Processing failed: {str(e)}"}
                self.wfile.write(json.dumps(error_response).encode('utf-8'))
        else:
            self.send_response(404)
            self.end_headers()
    
    def log_message(self, format, *args):
        # Suppress default logging
        pass

def start_api_server():
    """Start the API server"""
    server = HTTPServer(('localhost', 3002), LyricsCorrectionHandler)
    print(f"🚀 Vietnamese Lyrics API running on http://localhost:3002")
    print("✅ Endpoints: /correct-lyrics (POST), /health (GET)")
    server.serve_forever()

if __name__ == "__main__":
    start_api_server()