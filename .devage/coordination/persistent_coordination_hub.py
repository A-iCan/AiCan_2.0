#!/usr/bin/env python3
import asyncio
import json
import logging
import requests
import threading
import time
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("CoordinationHub")

class CoordinationState:
    def __init__(self):
        self.services = {
            'relay': {'port': 5100, 'status': 'unknown', 'last_check': None},
            'synergy': {'port': 5101, 'status': 'unknown', 'last_check': None},
            'agents': {'port': 5102, 'status': 'unknown', 'last_check': None}
        }
        self.start_time = datetime.now()
        self.health_checks = 0
    
    def check_services(self):
        """Continuously check service health"""
        while True:
            for service_name, service_info in self.services.items():
                try:
                    if service_name == 'relay':
                        response = requests.get(f'http://127.0.0.1:{service_info["port"]}/health', timeout=2)
                    elif service_name == 'agents':
                        response = requests.get(f'http://127.0.0.1:{service_info["port"]}/agents/health', timeout=2)
                    else:  # synergy
                        response = requests.get(f'http://127.0.0.1:{service_info["port"]}/synergy/health', timeout=2)
                    
                    if response.status_code == 200:
                        service_info['status'] = 'healthy'
                    else:
                        service_info['status'] = 'unhealthy'
                        
                except Exception:
                    service_info['status'] = 'unreachable'
                
                service_info['last_check'] = datetime.now().isoformat()
            
            self.health_checks += 1
            time.sleep(10)

coordination_state = CoordinationState()
threading.Thread(target=coordination_state.check_services, daemon=True).start()

class CoordinationHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/coordination/status':
            response_data = {
                "coordination_hub": "operational",
                "services": coordination_state.services,
                "system_health": sum(1 for s in coordination_state.services.values() if s['status'] == 'healthy'),
                "total_services": len(coordination_state.services),
                "uptime_seconds": (datetime.now() - coordination_state.start_time).total_seconds(),
                "health_checks": coordination_state.health_checks
            }
        elif self.path == '/coordination/integration':
            healthy_services = [name for name, info in coordination_state.services.items() if info['status'] == 'healthy']
            response_data = {
                "integration_status": "operational" if len(healthy_services) >= 2 else "degraded",
                "healthy_services": healthy_services,
                "integration_score": (len(healthy_services) / len(coordination_state.services)) * 100
            }
        else:
            response_data = {"error": "endpoint not found"}
            
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(response_data).encode())
    
    def log_message(self, format, *args):
        pass

def start_coordination_hub():
    try:
        server = HTTPServer(('localhost', 5103), CoordinationHandler)
        logger.info("🔗 Coordination Hub running on port 5103")
        server.serve_forever()
    except Exception as e:
        logger.error(f"Coordination hub error: {e}")

if __name__ == "__main__":
    start_coordination_hub()
