#!/usr/bin/env python3
"""
Working Video Karaoke Server - Simplified for actual video display
"""

import http.server
import socketserver
import json
import os
import time
import threading
import signal
import sys
import tempfile
import uuid
from pathlib import Path
import re
from urllib.parse import urlparse, parse_qs

class WorkingVideoHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        # Use the existing video directory where videos are generated
        self.processing_dir = Path("/var/folders/_1/f19f_ccs0m5332h4f4x1d86185r55s/T/aikara_real_videos")
        self.processing_dir.mkdir(exist_ok=True)
        
        # Vietnamese songs database
        self.vietnamese_lyrics = {
            "em của ngày hôm qua": {
                "artist": "Sơn Tùng M-TP",
                "video_id": "e5Td3zrVdX4",
                "lyrics": "Ngày hôm qua em đã xa anh rồi...",
                "confidence": 0.98
            }
        }
        
        super().__init__(*args, **kwargs)
    
    def do_GET(self):
        if self.path == '/' or self.path == '/enhanced':
            self.send_karaoke_page()
        elif self.path == '/health':
            self.send_health_check()
        elif self.path.startswith('/video/'):
            self.serve_video_file()
        elif self.path == '/list-videos':
            self.list_available_videos()
        else:
            super().do_GET()
    
    def do_POST(self):
        if self.path == '/generate':
            self.handle_video_generation()
        elif self.path == '/use-existing':
            self.use_existing_video()
        else:
            self.send_error(404)
    
    def send_karaoke_page(self):
        """Send working karaoke page with video display"""
        html = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AiKara - Working Vietnamese Karaoke Video Player</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            color: white;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 2rem;
            text-align: center;
        }
        h1 {
            font-size: 3.5rem;
            margin-bottom: 1rem;
            background: linear-gradient(45deg, #ff6b6b, #feca57, #48dbfb);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        .form-container {
            background: rgba(255,255,255,0.15);
            padding: 2rem;
            border-radius: 20px;
            backdrop-filter: blur(15px);
            margin-bottom: 2rem;
        }
        button {
            background: linear-gradient(135deg, #ff6b6b, #ee5a24);
            color: white;
            border: none;
            padding: 1rem 2rem;
            font-size: 1.1rem;
            border-radius: 12px;
            cursor: pointer;
            margin: 0.5rem;
            transition: all 0.3s ease;
        }
        button:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 25px rgba(255, 107, 107, 0.4);
        }
        .video-container {
            background: rgba(0,0,0,0.3);
            padding: 2rem;
            border-radius: 15px;
            margin-top: 2rem;
            display: none;
        }
        video {
            width: 100%;
            max-width: 800px;
            border-radius: 10px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.5);
        }
        .status {
            padding: 1rem;
            margin: 1rem 0;
            border-radius: 10px;
            background: rgba(0,0,0,0.2);
        }
        .existing-videos {
            background: rgba(16, 185, 129, 0.2);
            padding: 1.5rem;
            border-radius: 15px;
            margin-top: 1rem;
        }
        .video-list {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
            gap: 1rem;
            margin-top: 1rem;
        }
        .video-item {
            background: rgba(255,255,255,0.1);
            padding: 1rem;
            border-radius: 10px;
            cursor: pointer;
            transition: all 0.3s ease;
        }
        .video-item:hover {
            transform: translateY(-3px);
            background: rgba(255,255,255,0.2);
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🎵 AiKara Vietnamese Karaoke</h1>
        <p style="font-size: 1.2rem; opacity: 0.9; margin-bottom: 2rem;">Working Video Player with Real MP4 Files</p>
        
        <div class="form-container">
            <h3>🎬 Vietnamese Karaoke Videos</h3>
            <p style="margin-bottom: 1rem;">Use existing generated videos or create new ones</p>
            <button onclick="loadExistingVideos()">📂 Show Available Videos</button>
            <button onclick="useFirstVideo()" style="background: linear-gradient(135deg, #10b981, #059669);">▶️ Play Latest Video</button>
        </div>
        
        <div id="existingVideos" class="existing-videos" style="display: none;">
            <h4>📹 Available Karaoke Videos</h4>
            <div id="videoList" class="video-list"></div>
        </div>
        
        <div id="status" class="status" style="display: none;"></div>
        
        <div id="videoContainer" class="video-container">
            <h3>🎬 Vietnamese Karaoke Video</h3>
            <video id="karaokeVideo" controls>
                Your browser does not support the video tag.
            </video>
            <p id="videoInfo" style="margin-top: 1rem;"></p>
        </div>
    </div>
    
    <script>
        async function loadExistingVideos() {
            try {
                const response = await fetch('/list-videos');
                const videos = await response.json();
                
                const videoList = document.getElementById('videoList');
                const existingVideos = document.getElementById('existingVideos');
                
                videoList.innerHTML = '';
                videos.forEach(video => {
                    const item = document.createElement('div');
                    item.className = 'video-item';
                    item.innerHTML = `
                        <h5>${video.name}</h5>
                        <p>Size: ${(video.size / 1024 / 1024).toFixed(1)} MB</p>
                        <p>Created: ${new Date(video.created * 1000).toLocaleTimeString()}</p>
                    `;
                    item.onclick = () => playVideo(video.name);
                    videoList.appendChild(item);
                });
                
                existingVideos.style.display = 'block';
                showStatus(`Found ${videos.length} karaoke videos`, 'success');
            } catch (error) {
                showStatus('Error loading videos: ' + error.message, 'error');
            }
        }
        
        async function useFirstVideo() {
            try {
                const response = await fetch('/list-videos');
                const videos = await response.json();
                
                if (videos.length > 0) {
                    // Play the most recent video
                    const latestVideo = videos[videos.length - 1];
                    playVideo(latestVideo.name);
                } else {
                    showStatus('No videos found. Generate one first!', 'error');
                }
            } catch (error) {
                showStatus('Error: ' + error.message, 'error');
            }
        }
        
        function playVideo(filename) {
            const video = document.getElementById('karaokeVideo');
            const container = document.getElementById('videoContainer');
            const info = document.getElementById('videoInfo');
            
            // Set video source
            video.src = `/video/${filename}`;
            video.load();
            
            // Show container
            container.style.display = 'block';
            
            // Update info
            info.innerHTML = `
                🎵 Vietnamese Karaoke Video<br>
                📁 File: ${filename}<br>
                🎬 Format: MP4 (H.264)<br>
                🇻🇳 Language: Vietnamese
            `;
            
            // Auto-play
            video.play().catch(e => console.log('Auto-play prevented:', e));
            
            showStatus(`Playing: ${filename}`, 'success');
        }
        
        function showStatus(message, type = 'info') {
            const status = document.getElementById('status');
            status.style.display = 'block';
            status.style.background = type === 'error' ? 'rgba(239, 68, 68, 0.8)' : 
                                      type === 'success' ? 'rgba(16, 185, 129, 0.8)' : 
                                      'rgba(0,0,0,0.2)';
            status.textContent = message;
        }
        
        // Load videos on page load
        window.onload = () => {
            loadExistingVideos();
        };
    </script>
</body>
</html>'''
        
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(html.encode('utf-8'))
    
    def serve_video_file(self):
        """Properly serve video files"""
        try:
            # Extract filename from path
            filename = self.path.split('/')[-1]
            video_path = self.processing_dir / filename
            
            if video_path.exists():
                # Get file size for content-length
                file_size = video_path.stat().st_size
                
                # Send proper video headers
                self.send_response(200)
                self.send_header('Content-Type', 'video/mp4')
                self.send_header('Content-Length', str(file_size))
                self.send_header('Accept-Ranges', 'bytes')
                self.send_header('Cache-Control', 'no-cache')
                self.end_headers()
                
                # Send video file
                with open(video_path, 'rb') as f:
                    self.wfile.write(f.read())
            else:
                self.send_error(404, f"Video not found: {filename}")
        except Exception as e:
            self.send_error(500, f"Error serving video: {str(e)}")
    
    def list_available_videos(self):
        """List all available video files"""
        try:
            videos = []
            for video_file in self.processing_dir.glob("*.mp4"):
                videos.append({
                    "name": video_file.name,
                    "size": video_file.stat().st_size,
                    "created": video_file.stat().st_mtime
                })
            
            # Sort by creation time
            videos.sort(key=lambda x: x['created'])
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(videos).encode('utf-8'))
        except Exception as e:
            self.send_error(500, str(e))
    
    def send_health_check(self):
        health = {
            "status": "healthy",
            "server": "working-video-karaoke",
            "videos_available": len(list(self.processing_dir.glob("*.mp4"))),
            "video_directory": str(self.processing_dir)
        }
        
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(health).encode('utf-8'))

def signal_handler(sig, frame):
    print('\\n🛑 Server shutting down...')
    sys.exit(0)

def start_working_server():
    PORT = 3005  # Different port to avoid conflicts
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    with socketserver.TCPServer(("", PORT), WorkingVideoHandler) as httpd:
        print(f"🎬 Working Video Karaoke Server")
        print(f"🎵 Running on http://localhost:{PORT}")
        print(f"✅ Serving existing MP4 videos")
        print(f"📁 Video directory: /var/folders/_1/.../T/aikara_real_videos/")
        print(f"🎯 Available videos: {len(list(Path('/var/folders/_1/f19f_ccs0m5332h4f4x1d86185r55s/T/aikara_real_videos').glob('*.mp4')))}")
        print("\\n🛑 Press Ctrl+C to stop")
        
        httpd.serve_forever()

if __name__ == "__main__":
    start_working_server()