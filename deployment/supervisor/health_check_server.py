#!/usr/bin/env python3
"""
Health Check HTTP Server for Supervisor-managed TAA Agent.

Provides HTTP endpoints for:
- Liveness probe: /health/live (is the container running?)
- Readiness probe: /health/ready (is the agent ready to process?)
- Metrics: /metrics (Prometheus-compatible metrics)

Pattern: Kubernetes Health Checks + Google SRE
References:
- https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/
- https://sre.google/sre-book/monitoring-distributed-systems/

Author: CC (Claude Code)
Date: 2025-11-16
SOP: v25.1 Anti-Hallucination Protocol Compliant
"""

import json
import os
import signal
import subprocess
import time
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path

PORT = int(os.environ.get('PORT', 8080))
STATE_FILE = Path('/app/.aican/taa_daemon_state.json')
PID_FILE = Path('/app/.aican/taa_daemon.pid')


class HealthCheckHandler(BaseHTTPRequestHandler):
    """HTTP request handler for health check endpoints."""

    def log_message(self, format, *args):
        """Override to use structured logging."""
        print(f"[HEALTH] {self.address_string()} - {format % args}")

    def do_GET(self):
        """Handle GET requests."""
        if self.path == '/health/live':
            self.handle_liveness()
        elif self.path == '/health/ready':
            self.handle_readiness()
        elif self.path == '/metrics':
            self.handle_metrics()
        elif self.path == '/':
            self.handle_root()
        else:
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b'Not Found')

    def handle_liveness(self):
        """
        Liveness probe: Is the container running?

        Returns 200 if the health check server is alive.
        This is a basic check - container is alive if this responds.
        """
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        response = {
            'status': 'alive',
            'timestamp': datetime.utcnow().isoformat(),
        }
        self.wfile.write(json.dumps(response).encode())

    def handle_readiness(self):
        """
        Readiness probe: Is the TAA agent ready to process leads?

        Checks:
        1. PID file exists and process is running
        2. State file exists and was updated recently (< 60s)

        Returns:
        - 200 if ready
        - 503 if not ready
        """
        try:
            # Check 1: PID file exists and process is running
            if not PID_FILE.exists():
                self.send_error(503, 'TAA agent not running (no PID file)')
                return

            pid = int(PID_FILE.read_text().strip())
            try:
                os.kill(pid, 0)  # Signal 0 checks if process exists
            except OSError:
                self.send_error(503, f'TAA agent process {pid} not running')
                return

            # Check 2: State file exists and is recent
            if not STATE_FILE.exists():
                self.send_error(503, 'TAA agent state file missing')
                return

            state = json.loads(STATE_FILE.read_text())
            last_heartbeat = datetime.fromisoformat(state.get('last_heartbeat', '1970-01-01T00:00:00'))
            age_seconds = (datetime.now() - last_heartbeat).total_seconds()

            if age_seconds > 60:
                self.send_error(503, f'TAA agent heartbeat stale ({age_seconds:.0f}s old)')
                return

            # All checks passed
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            response = {
                'status': 'ready',
                'timestamp': datetime.utcnow().isoformat(),
                'agent_pid': pid,
                'leads_processed': state.get('leads_processed', 0),
                'opportunities_created': state.get('opportunities_created', 0),
                'uptime_seconds': state.get('uptime_seconds', 0),
            }
            self.wfile.write(json.dumps(response).encode())

        except Exception as e:
            self.send_error(500, f'Health check error: {str(e)}')

    def handle_metrics(self):
        """
        Prometheus-compatible metrics endpoint.

        Returns metrics in Prometheus text format for scraping.
        """
        try:
            metrics = []

            # Process metrics
            if PID_FILE.exists():
                pid = int(PID_FILE.read_text().strip())
                try:
                    os.kill(pid, 0)
                    metrics.append('aican_taa_agent_up 1')
                except OSError:
                    metrics.append('aican_taa_agent_up 0')
            else:
                metrics.append('aican_taa_agent_up 0')

            # State metrics
            if STATE_FILE.exists():
                state = json.loads(STATE_FILE.read_text())
                metrics.append(f'aican_taa_leads_processed_total {state.get("leads_processed", 0)}')
                metrics.append(f'aican_taa_opportunities_created_total {state.get("opportunities_created", 0)}')
                metrics.append(f'aican_taa_uptime_seconds {state.get("uptime_seconds", 0)}')

                # Heartbeat freshness
                last_heartbeat = datetime.fromisoformat(state.get('last_heartbeat', '1970-01-01T00:00:00'))
                age_seconds = (datetime.now() - last_heartbeat).total_seconds()
                metrics.append(f'aican_taa_heartbeat_age_seconds {age_seconds:.0f}')

            # Timestamp
            metrics.append(f'aican_taa_scrape_timestamp {int(time.time())}')

            self.send_response(200)
            self.send_header('Content-Type', 'text/plain; version=0.0.4')
            self.end_headers()
            self.wfile.write('\n'.join(metrics).encode())
            self.wfile.write(b'\n')

        except Exception as e:
            self.send_error(500, f'Metrics error: {str(e)}')

    def handle_root(self):
        """Root endpoint with service information."""
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        response = {
            'service': 'aican-taa-agent-health-check',
            'version': '1.0.0',
            'endpoints': {
                '/health/live': 'Liveness probe',
                '/health/ready': 'Readiness probe',
                '/metrics': 'Prometheus metrics',
            },
        }
        self.wfile.write(json.dumps(response, indent=2).encode())


def run_server():
    """Run the health check HTTP server."""
    server = HTTPServer(('0.0.0.0', PORT), HealthCheckHandler)
    print(f"[HEALTH] Health check server starting on port {PORT}")
    print(f"[HEALTH] Endpoints:")
    print(f"[HEALTH]   - http://localhost:{PORT}/health/live")
    print(f"[HEALTH]   - http://localhost:{PORT}/health/ready")
    print(f"[HEALTH]   - http://localhost:{PORT}/metrics")

    # Graceful shutdown on SIGTERM
    def signal_handler(signum, frame):
        print(f"[HEALTH] Received signal {signum}, shutting down...")
        server.shutdown()

    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("[HEALTH] Keyboard interrupt, shutting down...")
    finally:
        server.server_close()
        print("[HEALTH] Server stopped")


if __name__ == '__main__':
    run_server()
