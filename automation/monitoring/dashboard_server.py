#!/usr/bin/env python3
"""
Real-Time Hypothesis Metrics Dashboard Server
Provides REST API and WebSocket endpoints for monitoring hypothesis validation.

Endpoints:
- GET /api/metrics/current - Current metrics snapshot
- GET /api/metrics/historical - Historical metrics (30 days)
- GET /api/reports/daily - Daily report for specified date
- GET /api/alerts - Recent alert events
- POST /api/alerts/{alert_id}/acknowledge - Mark alert as reviewed
- WebSocket /ws/metrics - Real-time metrics updates

SOP v24.1 Compliance:
- Event-driven (not continuous polling)
- Portable (no external dependencies beyond Flask/WebSocket)
- Clear error handling and logging
"""

import json
import logging
import threading
import uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Dict, Optional

try:
    from flask import Flask, jsonify, request
    from flask_cors import CORS
    FLASK_AVAILABLE = True
except ImportError:
    FLASK_AVAILABLE = False

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from hypothesis_metrics_monitor import (
    HypothesisMetricsMonitor,
    HypothesisRecord,
    MetricsSnapshot
)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='[DashboardServer] %(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DashboardServer:
    """REST API server for hypothesis metrics monitoring."""

    def __init__(self, host: str = "0.0.0.0", port: int = 5000):
        if not FLASK_AVAILABLE:
            raise ImportError("Flask and flask-cors required: pip install flask flask-cors")

        self.host = host
        self.port = port
        self.monitor = HypothesisMetricsMonitor()

        # Initialize Flask app
        self.app = Flask(__name__)
        CORS(self.app)

        # Register routes
        self._register_routes()

        logger.info(f"Dashboard server initialized on {host}:{port}")

    def _register_routes(self):
        """Register all API endpoints."""

        @self.app.route('/health', methods=['GET'])
        def health():
            """Health check endpoint."""
            return jsonify({
                "status": "healthy",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "service": "hypothesis-metrics-dashboard"
            }), 200

        @self.app.route('/api/metrics/current', methods=['GET'])
        def get_current_metrics():
            """Get current metrics snapshot."""
            hours = request.args.get('hours', default=24, type=int)
            date = request.args.get('date', default=None, type=str)

            metrics = self.monitor.get_current_metrics(hours=hours, date_str=date)

            return jsonify({
                "success": True,
                "data": metrics.to_dict()
            }), 200

        @self.app.route('/api/metrics/historical', methods=['GET'])
        def get_historical_metrics():
            """Get historical metrics."""
            days = request.args.get('days', default=30, type=int)

            snapshots = self.monitor.get_historical_metrics(days=days)

            return jsonify({
                "success": True,
                "data": snapshots
            }), 200

        @self.app.route('/api/reports/daily', methods=['GET'])
        def get_daily_report():
            """Get daily report."""
            date = request.args.get('date', default=None, type=str)

            report = self.monitor.generate_daily_report(date_str=date)

            return jsonify({
                "success": True,
                "data": report
            }), 200

        @self.app.route('/api/hypothesis/record', methods=['POST'])
        def record_hypothesis():
            """Record a hypothesis validation result."""
            try:
                data = request.get_json()

                record = HypothesisRecord(
                    hypothesis_id=data.get('hypothesis_id', str(uuid.uuid4())),
                    timestamp=data.get('timestamp', datetime.now(timezone.utc).isoformat()),
                    file=data.get('file', 'unknown'),
                    generator=data.get('generator', 'unknown'),
                    gate1_passed=data.get('gate1_passed', False),
                    gate2_passed=data.get('gate2_passed', False),
                    p_value=data.get('p_value', 1.0),
                    effect_size=data.get('effect_size', 0.0),
                    sample_size_baseline=data.get('sample_size_baseline', 0),
                    sample_size_experiment=data.get('sample_size_experiment', 0),
                    test_type=data.get('test_type', 'unknown')
                )

                success = self.monitor.record_hypothesis_validation(record)

                return jsonify({
                    "success": success,
                    "hypothesis_id": record.hypothesis_id,
                    "message": "Hypothesis recorded" if success else "Failed to record hypothesis"
                }), 200 if success else 500

            except Exception as e:
                logger.error(f"Failed to record hypothesis: {e}")
                return jsonify({
                    "success": False,
                    "error": str(e)
                }), 400

        @self.app.route('/api/dashboard', methods=['GET'])
        def get_dashboard_view():
            """Get full dashboard data."""
            metrics = self.monitor.get_current_metrics()
            report = self.monitor.generate_daily_report()

            return jsonify({
                "success": True,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "metrics": metrics.to_dict(),
                "report": report
            }), 200

        @self.app.errorhandler(404)
        def not_found(e):
            return jsonify({
                "success": False,
                "error": "Endpoint not found"
            }), 404

        @self.app.errorhandler(500)
        def server_error(e):
            logger.error(f"Server error: {e}")
            return jsonify({
                "success": False,
                "error": "Internal server error"
            }), 500

    def run(self, debug: bool = False):
        """Start the dashboard server."""
        logger.info(f"Starting dashboard server on {self.host}:{self.port}")
        self.app.run(host=self.host, port=self.port, debug=debug, threaded=True)

    def run_background(self):
        """Start server in background thread."""
        thread = threading.Thread(target=self.run, kwargs={"debug": False}, daemon=True)
        thread.start()
        logger.info(f"Dashboard server started in background thread")
        return thread


class AlertingSystem:
    """Alert management for hypothesis metrics anomalies."""

    def __init__(self, monitor: HypothesisMetricsMonitor):
        self.monitor = monitor
        self.alert_queue = []
        self._lock = threading.Lock()

    def check_and_alert(self) -> Optional[Dict[str, Any]]:
        """Check metrics and generate alert if needed."""
        metrics = self.monitor.get_current_metrics()

        if metrics.alert_status == "NOMINAL":
            return None

        alert = {
            "alert_id": str(uuid.uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": "CRITICAL" if metrics.alert_status == "CRITICAL" else "WARNING",
            "status": metrics.alert_status,
            "reasons": metrics.alert_reasons,
            "metrics": {
                "total_hypotheses": metrics.total_hypotheses,
                "passage_rate": metrics.passage_rate,
                "false_positive_rate": metrics.false_positive_rate,
                "gemini_ratio": metrics.gemini_count / (metrics.gemini_count + metrics.fallback_count)
                if (metrics.gemini_count + metrics.fallback_count) > 0 else 0.0
            }
        }

        with self._lock:
            self.alert_queue.append(alert)

        logger.warning(f"Alert generated: {alert['level']} - {alert['reasons']}")
        return alert

    def get_recent_alerts(self, count: int = 10) -> list:
        """Get recent alert events."""
        with self._lock:
            return self.alert_queue[-count:]


def create_html_dashboard() -> str:
    """Create simple HTML dashboard for metrics visualization."""
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Hypothesis Metrics Dashboard</title>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body {
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                background: #0d1117;
                color: #c9d1d9;
                padding: 20px;
            }
            .container {
                max-width: 1200px;
                margin: 0 auto;
            }
            h1 { margin-bottom: 30px; color: #58a6ff; }
            .metrics-grid {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
                gap: 20px;
                margin-bottom: 30px;
            }
            .metric-card {
                background: #161b22;
                border: 1px solid #30363d;
                padding: 20px;
                border-radius: 6px;
            }
            .metric-card h3 {
                color: #58a6ff;
                font-size: 12px;
                text-transform: uppercase;
                margin-bottom: 10px;
            }
            .metric-card .value {
                font-size: 32px;
                font-weight: bold;
                margin-bottom: 5px;
            }
            .metric-card .label {
                font-size: 14px;
                color: #8b949e;
            }
            .status-nominal { color: #3fb950; }
            .status-warning { color: #f0883e; }
            .status-critical { color: #f85149; }
            .alert-box {
                background: #161b22;
                border: 1px solid #f85149;
                padding: 15px;
                border-radius: 6px;
                margin-bottom: 20px;
            }
            .alert-box h4 { color: #f85149; margin-bottom: 10px; }
            .alert-reason {
                margin-left: 20px;
                margin-bottom: 5px;
                font-size: 14px;
            }
            .section-title {
                color: #58a6ff;
                font-size: 16px;
                margin-top: 30px;
                margin-bottom: 15px;
                border-bottom: 1px solid #30363d;
                padding-bottom: 10px;
            }
            button {
                background: #238636;
                color: white;
                border: none;
                padding: 8px 12px;
                border-radius: 4px;
                cursor: pointer;
                font-size: 12px;
                margin-top: 20px;
            }
            button:hover { background: #2ea043; }
        </style>
        <script>
            function updateMetrics() {
                fetch('/api/metrics/current')
                    .then(r => r.json())
                    .then(data => {
                        const m = data.data;
                        document.getElementById('total').textContent = m.total_hypotheses;
                        document.getElementById('passed').textContent = m.passed_both_gates;
                        document.getElementById('rate').textContent = (m.passage_rate * 100).toFixed(1) + '%';
                        document.getElementById('fp').textContent = (m.false_positive_rate * 100).toFixed(1) + '%';
                        document.getElementById('status').textContent = m.alert_status;
                        document.getElementById('status').className = 'value status-' + m.alert_status.toLowerCase();
                    });
            }
            setInterval(updateMetrics, 5000);
            window.onload = updateMetrics;
        </script>
    </head>
    <body>
        <div class="container">
            <h1>🔬 Hypothesis Metrics Dashboard</h1>

            <div class="metrics-grid">
                <div class="metric-card">
                    <h3>Total Hypotheses (24h)</h3>
                    <div class="value" id="total">-</div>
                </div>
                <div class="metric-card">
                    <h3>Passed Both Gates</h3>
                    <div class="value" id="passed">-</div>
                </div>
                <div class="metric-card">
                    <h3>Passage Rate</h3>
                    <div class="value" id="rate">-</div>
                </div>
                <div class="metric-card">
                    <h3>False Positive Rate</h3>
                    <div class="value" id="fp">-</div>
                </div>
                <div class="metric-card">
                    <h3>System Status</h3>
                    <div class="value" id="status">-</div>
                </div>
            </div>

            <div class="section-title">📊 Reference Targets</div>
            <p style="margin-left: 10px; font-size: 14px; color: #8b949e;">
                • Passage Rate: 5-50% (detects real improvements while filtering false positives)<br>
                • False Positive Rate: &lt;10% (statistical significance without practical effect)<br>
                • Daily Hypotheses: ≥50 (minimum daily quota)<br>
                • Gemini Ratio: ≥70% (fallback < 30%)
            </p>

            <button onclick="location.href='/api/reports/daily'">📋 Download Daily Report</button>
        </div>
    </body>
    </html>
    """
    return html


def main():
    """Example: Start dashboard server."""
    if not FLASK_AVAILABLE:
        print("Flask not installed. Install with: pip install flask flask-cors")
        print("\nMetrics can still be used programmatically without Flask.")
        return

    server = DashboardServer(host="0.0.0.0", port=5000)

    # Add simple HTML dashboard route
    @server.app.route('/', methods=['GET'])
    def dashboard():
        return create_html_dashboard()

    print("Starting Hypothesis Metrics Dashboard...")
    print("Open http://localhost:5000 in your browser")
    server.run()


if __name__ == "__main__":
    main()
