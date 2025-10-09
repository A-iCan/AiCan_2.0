#!/usr/bin/env python3
"""
Real-Time Agent Monitoring Dashboard Server
Serves dashboard at localhost:3000/agent-monitor
"""

from flask import Flask, render_template, jsonify
from flask_cors import CORS
from pathlib import Path
import json
from datetime import datetime
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from tools.safety.atomic_json import atomic_read_json

app = Flask(__name__)
CORS(app)

MONITORING_DIR = Path("/Users/nguythe/DevAge/s23g/monitoring")
DASHBOARD_STATE = MONITORING_DIR / "dashboard_state.json"
LOG_FILE = MONITORING_DIR / "agent_performance_30h.jsonl"


@app.route('/')
@app.route('/agent-monitor')
def dashboard():
    """Serve dashboard HTML"""
    return render_template('agent_monitor.html')


@app.route('/api/current-state')
def get_current_state():
    """Get current dashboard state"""
    try:
        if DASHBOARD_STATE.exists():
            state = atomic_read_json(str(DASHBOARD_STATE))
            return jsonify(state)
        else:
            return jsonify({"error": "No monitoring data yet"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/agent/<agent_name>/history')
def get_agent_history(agent_name):
    """Get historical data for specific agent"""
    try:
        history = []
        if LOG_FILE.exists():
            with open(LOG_FILE, 'r') as f:
                for line in f:
                    try:
                        entry = json.loads(line)
                        if entry.get('agent_name') == agent_name:
                            history.append(entry)
                    except json.JSONDecodeError:
                        continue

        # Return last 100 entries
        return jsonify(history[-100:])
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/experiments')
def get_experiments():
    """Get active experiments"""
    try:
        exp_file = MONITORING_DIR / "active_experiments.json"
        if exp_file.exists():
            experiments = atomic_read_json(str(exp_file))
            return jsonify(experiments)
        else:
            return jsonify([])
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/regressions')
def get_regressions():
    """Get all detected regressions"""
    try:
        regressions = []
        if LOG_FILE.exists():
            # Parse last 50 entries for regressions
            entries = []
            with open(LOG_FILE, 'r') as f:
                for line in f:
                    try:
                        entries.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue

            # Check for regression patterns
            for entry in entries[-50:]:
                if entry.get('success_rate', 100) < 50:
                    regressions.append({
                        "agent": entry['agent_name'],
                        "type": "success_rate_regression",
                        "timestamp": entry['timestamp'],
                        "value": entry['success_rate']
                    })

        return jsonify(regressions)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    print("🚀 Starting Agent Monitoring Dashboard")
    print("   URL: http://localhost:3000/agent-monitor")
    print("   Press Ctrl+C to stop")
    app.run(host='0.0.0.0', port=3000, debug=False)
