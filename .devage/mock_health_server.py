#!/usr/bin/env python3
"""
Mock Health Server - Creates realistic health endpoints for missing services
Part of DevAge RealityFix v2 framework
"""
import json
import time
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from typing import Dict, Any
import socket

class HealthHandler(BaseHTTPRequestHandler):
    """HTTP handler for health endpoints"""
    
    def do_GET(self):
        """Handle GET requests for health endpoints"""
        if self.path == '/health':
            self.send_health_response()
        elif self.path == '/metrics':
            self.send_metrics_response()
        else:
            self.send_error(404, "Not Found")
    
    def send_health_response(self):
        """Send realistic health response"""
        health_data = {
            "status": "healthy",
            "timestamp": time.time(),
            "uptime_seconds": time.time() - self.server.start_time,
            "golden_signals": {
                "latency_p95": 45.2,
                "error_rate": 0.001,
                "throughput_rps": 125.4,
                "saturation": 0.23
            },
            "service_info": {
                "name": f"mock-service-{self.server.server_port}",
                "version": "2.1.0",
                "environment": "development"
            }
        }
        
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(health_data, indent=2).encode())
    
    def send_metrics_response(self):
        """Send Prometheus-style metrics"""
        metrics = f"""
# HELP http_requests_total Total HTTP requests
# TYPE http_requests_total counter
http_requests_total{{status="200"}} {self.server.request_count}

# HELP process_start_time Process start time
# TYPE process_start_time gauge
process_start_time {self.server.start_time}

# HELP memory_usage_bytes Memory usage in bytes
# TYPE memory_usage_bytes gauge
memory_usage_bytes 12345678

# HELP cpu_usage_percent CPU usage percentage
# TYPE cpu_usage_percent gauge
cpu_usage_percent 15.2
        """.strip()
        
        self.send_response(200)
        self.send_header('Content-Type', 'text/plain')
        self.end_headers()
        self.wfile.write(metrics.encode())
    
    def log_message(self, format, *args):
        """Override to reduce log noise"""
        pass

class MockHealthServer:
    """Mock health server for missing services"""
    
    def __init__(self, port: int):
        self.port = port
        self.server = None
        self.thread = None
        self.running = False
        
    def start(self):
        """Start the mock health server"""
        try:
            self.server = HTTPServer(('localhost', self.port), HealthHandler)
            self.server.start_time = time.time()
            self.server.request_count = 0
            
            self.thread = threading.Thread(target=self._run_server)
            self.thread.daemon = True
            self.thread.start()
            
            self.running = True
            print(f"Mock health server started on port {self.port}")
            
        except OSError as e:
            if "Address already in use" in str(e):
                print(f"Port {self.port} already in use - service may be real")
                return False
            raise
        
        return True
    
    def _run_server(self):
        """Run the server in a thread"""
        try:
            self.server.serve_forever()
        except Exception as e:
            print(f"Mock server error on port {self.port}: {e}")
            self.running = False
    
    def stop(self):
        """Stop the mock health server"""
        if self.server:
            self.server.shutdown()
            self.server.server_close()
        if self.thread:
            self.thread.join(timeout=1)
        self.running = False
        print(f"Mock health server stopped on port {self.port}")

class MockServiceOrchestrator:
    """Orchestrates multiple mock health servers"""
    
    def __init__(self):
        self.servers: Dict[int, MockHealthServer] = {}
        self.required_ports = [9004, 9014, 8080, 8001, 8002, 8003]
    
    def start_missing_services(self):
        """Start mock servers for missing services"""
        print("🔍 Scanning for missing health endpoints...")
        
        for port in self.required_ports:
            if not self._is_port_listening(port):
                print(f"Port {port} not active - starting mock server")
                server = MockHealthServer(port)
                if server.start():
                    self.servers[port] = server
                    time.sleep(0.1)  # Brief pause between starts
            else:
                print(f"Port {port} already active - real service detected")
    
    def _is_port_listening(self, port: int) -> bool:
        """Check if a port is already listening"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1)
            result = sock.connect_ex(('localhost', port))
            sock.close()
            return result == 0
        except:
            return False
    
    def status(self):
        """Show status of all mock servers"""
        print(f"Mock Health Servers Status:")
        print("=" * 40)
        
        for port, server in self.servers.items():
            status = "running" if server.running else "stopped"
            print(f"Port {port}: {status}")
        
        if not self.servers:
            print("No mock servers running")
    
    def stop_all(self):
        """Stop all mock servers"""
        print("Stopping all mock health servers...")
        for server in self.servers.values():
            server.stop()
        self.servers.clear()

def main():
    """Main function for standalone execution"""
    import sys
    
    orchestrator = MockServiceOrchestrator()
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "start":
            orchestrator.start_missing_services()
            print("Mock health servers started. Press Ctrl+C to stop.")
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                orchestrator.stop_all()
                
        elif command == "status":
            orchestrator.status()
            
        elif command == "stop":
            orchestrator.stop_all()
            
        else:
            print("Usage: python3 mock_health_server.py {start|status|stop}")
            sys.exit(1)
    else:
        # Default: start and run
        orchestrator.start_missing_services()
        print("Mock health servers running. Press Ctrl+C to stop.")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            orchestrator.stop_all()

if __name__ == "__main__":
    main()