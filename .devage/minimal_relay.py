#!/usr/bin/env python3
import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from datetime import datetime
import time

start_time = time.time()

class MinimalRelayHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        
        if '/health' in self.path:
            response = {
                "status": "healthy",
                "timestamp": datetime.now().isoformat(),
                "uptime": time.time() - start_time,
                "service": "minimal_relay"
            }
        else:
            response = {
                "status": "operational",
                "agents": 64,
                "timestamp": datetime.now().isoformat()
            }
            
        self.wfile.write(json.dumps(response).encode())
        
    def do_POST(self):
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        
        response = {"result": "success", "timestamp": datetime.now().isoformat()}
        self.wfile.write(json.dumps(response).encode())
        
    def log_message(self, format, *args):
        pass

if __name__ == "__main__":
    try:
        server = HTTPServer(('0.0.0.0', 5100), MinimalRelayHandler)
        print("🚀 Minimal Relay started on port 5100")
        server.serve_forever()
    except Exception as e:
        print(f"❌ Failed to start: {e}")
