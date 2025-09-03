#!/usr/bin/env python3
"""
AiVitals Podcast Interactive Web Dashboard

Web-based interface for managing AiVitals daily AI/o podcast production workflow.
Provides real-time visualization, content management, and production controls.

Features:
- Real-time dashboard showing podcast production status
- Interactive episode planning and content management
- Dynamic sketch visualization and editing
- Workflow monitoring and control
- Analytics and performance metrics
- Mobile-responsive design
"""

import asyncio
import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional
import logging

# Web framework imports
try:
    from flask import Flask, render_template_string, jsonify, request, abort
    from flask_cors import CORS
    import socketio
    from socketio import AsyncServer

    FLASK_AVAILABLE = True
except ImportError:
    import subprocess
    import sys

    subprocess.check_call(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "flask",
            "flask-cors",
            "python-socketio",
        ]
    )
    from flask import Flask, render_template_string, jsonify, request, abort
    from flask_cors import CORS
    import socketio
    from socketio import AsyncServer

# Import podcast automation components
from aivitals_podcast_automation import (
    PodcastWorkflowOrchestrator,
    PodcastEpisode,
    DynamicSketch,
    PodcastStage,
    DEFAULT_CONFIG,
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app and SocketIO
app = Flask(__name__)
CORS(app)

# Initialize SocketIO with proper configuration
try:
    sio = AsyncServer(cors_allowed_origins="*")
    app.wsgi_app = socketio.WSGIApp(sio, app.wsgi_app)
    SOCKETIO_AVAILABLE = True
except Exception as e:
    logger.warning(f"SocketIO initialization failed: {e}")
    sio = None
    SOCKETIO_AVAILABLE = False

# Global orchestrator instance
orchestrator = None

# HTML Templates
DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AiVitals Podcast Dashboard</title>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/socket.io/4.0.1/socket.io.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #333;
            min-height: 100vh;
        }
        
        .header {
            background: rgba(255, 255, 255, 0.95);
            backdrop-filter: blur(10px);
            padding: 1rem 2rem;
            box-shadow: 0 2px 20px rgba(0,0,0,0.1);
            position: sticky;
            top: 0;
            z-index: 100;
        }
        
        .header h1 {
            color: #4a5568;
            font-size: 1.8rem;
            font-weight: 700;
        }
        
        .header .subtitle {
            color: #718096;
            font-size: 0.9rem;
            margin-top: 0.25rem;
        }
        
        .container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 2rem;
        }
        
        .dashboard-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 1.5rem;
            margin-bottom: 2rem;
        }
        
        .card {
            background: rgba(255, 255, 255, 0.95);
            backdrop-filter: blur(10px);
            border-radius: 12px;
            padding: 1.5rem;
            box-shadow: 0 4px 20px rgba(0,0,0,0.1);
            transition: transform 0.2s ease;
        }
        
        .card:hover {
            transform: translateY(-2px);
        }
        
        .card h3 {
            color: #2d3748;
            margin-bottom: 1rem;
            font-size: 1.1rem;
            font-weight: 600;
        }
        
        .status-card {
            background: linear-gradient(135deg, #4299e1 0%, #3182ce 100%);
            color: white;
        }
        
        .status-card h3 {
            color: white;
        }
        
        .metric {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0.75rem 0;
            border-bottom: 1px solid #e2e8f0;
        }
        
        .metric:last-child {
            border-bottom: none;
        }
        
        .metric-value {
            font-weight: 600;
            color: #2d3748;
        }
        
        .status-badge {
            display: inline-block;
            padding: 0.25rem 0.75rem;
            border-radius: 20px;
            font-size: 0.8rem;
            font-weight: 500;
            text-transform: uppercase;
        }
        
        .status-research { background: #fed7d7; color: #c53030; }
        .status-sketch { background: #feebc8; color: #dd6b20; }
        .status-script { background: #d6f5d6; color: #2f855a; }
        .status-audio { background: #bee3f8; color: #2b6cb0; }
        .status-review { background: #e9d8fd; color: #805ad5; }
        .status-published { background: #c6f6d5; color: #22543d; }
        
        .episode-card {
            border-left: 4px solid #4299e1;
        }
        
        .episode-title {
            font-weight: 600;
            color: #2d3748;
            margin-bottom: 0.5rem;
        }
        
        .episode-meta {
            color: #718096;
            font-size: 0.9rem;
            margin-bottom: 1rem;
        }
        
        .topic-list {
            list-style: none;
            padding: 0;
        }
        
        .topic-item {
            background: #f7fafc;
            padding: 0.5rem;
            margin: 0.25rem 0;
            border-radius: 6px;
            font-size: 0.9rem;
        }
        
        .controls {
            display: flex;
            gap: 1rem;
            margin-top: 1rem;
            flex-wrap: wrap;
        }
        
        .btn {
            padding: 0.75rem 1.5rem;
            border: none;
            border-radius: 8px;
            font-weight: 500;
            cursor: pointer;
            transition: all 0.2s ease;
            text-decoration: none;
            display: inline-block;
            text-align: center;
        }
        
        .btn-primary {
            background: linear-gradient(135deg, #4299e1 0%, #3182ce 100%);
            color: white;
        }
        
        .btn-secondary {
            background: #e2e8f0;
            color: #4a5568;
        }
        
        .btn-success {
            background: linear-gradient(135deg, #48bb78 0%, #38a169 100%);
            color: white;
        }
        
        .btn:hover {
            transform: translateY(-1px);
            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        }
        
        .progress-bar {
            width: 100%;
            height: 8px;
            background: #e2e8f0;
            border-radius: 4px;
            overflow: hidden;
            margin: 1rem 0;
        }
        
        .progress-fill {
            height: 100%;
            background: linear-gradient(90deg, #4299e1, #3182ce);
            transition: width 0.3s ease;
        }
        
        .workflow-timeline {
            position: relative;
            padding-left: 2rem;
        }
        
        .timeline-item {
            position: relative;
            padding: 1rem 0;
            border-left: 2px solid #e2e8f0;
            margin-left: 1rem;
            padding-left: 2rem;
        }
        
        .timeline-item::before {
            content: '';
            position: absolute;
            left: -6px;
            top: 1.5rem;
            width: 10px;
            height: 10px;
            border-radius: 50%;
            background: #e2e8f0;
        }
        
        .timeline-item.active::before {
            background: #4299e1;
        }
        
        .timeline-item.completed::before {
            background: #48bb78;
        }
        
        .connection-status {
            position: fixed;
            top: 1rem;
            right: 1rem;
            padding: 0.5rem 1rem;
            border-radius: 20px;
            font-size: 0.8rem;
            font-weight: 500;
        }
        
        .connected {
            background: #c6f6d5;
            color: #22543d;
        }
        
        .disconnected {
            background: #fed7d7;
            color: #c53030;
        }
        
        .loading {
            display: inline-block;
            width: 20px;
            height: 20px;
            border: 2px solid #e2e8f0;
            border-radius: 50%;
            border-top-color: #4299e1;
            animation: spin 1s ease-in-out infinite;
        }
        
        @keyframes spin {
            to { transform: rotate(360deg); }
        }
        
        .sketch-preview {
            background: #f8f9fa;
            border-radius: 8px;
            padding: 1rem;
            margin: 1rem 0;
        }
        
        .flow-item {
            display: flex;
            align-items: center;
            padding: 0.5rem;
            margin: 0.25rem 0;
            background: white;
            border-radius: 6px;
            border-left: 3px solid #4299e1;
        }
        
        .flow-duration {
            background: #4299e1;
            color: white;
            padding: 0.25rem 0.5rem;
            border-radius: 4px;
            font-size: 0.8rem;
            margin-right: 1rem;
            min-width: 3rem;
            text-align: center;
        }
        
        @media (max-width: 768px) {
            .container {
                padding: 1rem;
            }
            
            .header {
                padding: 1rem;
            }
            
            .dashboard-grid {
                grid-template-columns: 1fr;
            }
            
            .controls {
                flex-direction: column;
            }
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>🎙️ AiVitals Podcast Dashboard</h1>
        <div class="subtitle">Daily AI/o Podcast Production Management</div>
    </div>
    
    <div class="connection-status" id="connectionStatus">
        <span class="loading"></span> Connecting...
    </div>
    
    <div class="container">
        <!-- Dashboard Overview -->
        <div class="dashboard-grid">
            <div class="card status-card">
                <h3>📊 System Status</h3>
                <div class="metric">
                    <span>Active Episodes</span>
                    <span class="metric-value" id="activeEpisodes">-</span>
                </div>
                <div class="metric">
                    <span>Today's Progress</span>
                    <span class="metric-value" id="todayProgress">-</span>
                </div>
                <div class="metric">
                    <span>Automation Status</span>
                    <span class="metric-value" id="automationStatus">-</span>
                </div>
            </div>
            
            <div class="card">
                <h3>🚀 Quick Actions</h3>
                <div class="controls">
                    <button class="btn btn-primary" onclick="triggerDailyWorkflow()">
                        Start Daily Workflow
                    </button>
                    <button class="btn btn-secondary" onclick="refreshData()">
                        Refresh Data
                    </button>
                </div>
            </div>
            
            <div class="card">
                <h3>📈 Production Metrics</h3>
                <canvas id="metricsChart" width="300" height="200"></canvas>
            </div>
        </div>
        
        <!-- Current Episode -->
        <div class="card episode-card" id="currentEpisode">
            <h3>📻 Current Episode</h3>
            <div id="episodeContent">
                <p>Loading episode information...</p>
            </div>
        </div>
        
        <!-- Workflow Timeline -->
        <div class="card">
            <h3>⏱️ Workflow Timeline</h3>
            <div class="workflow-timeline" id="workflowTimeline">
                <!-- Timeline items will be populated by JavaScript -->
            </div>
        </div>
        
        <!-- Recent Episodes -->
        <div class="card">
            <h3>📋 Recent Episodes</h3>
            <div id="recentEpisodes">
                <p>Loading recent episodes...</p>
            </div>
        </div>
    </div>
    
    <script>
        // Initialize Socket.IO connection
        const socket = io();
        let currentEpisodeData = null;
        let metricsChart = null;
        
        // Connection status handling
        socket.on('connect', function() {
            document.getElementById('connectionStatus').innerHTML = 
                '<span class="connected">🟢 Connected</span>';
            console.log('Connected to server');
            refreshData();
        });
        
        socket.on('disconnect', function() {
            document.getElementById('connectionStatus').innerHTML = 
                '<span class="disconnected">🔴 Disconnected</span>';
            console.log('Disconnected from server');
        });
        
        // Data update handlers
        socket.on('episode_update', function(data) {
            console.log('Episode update received:', data);
            updateEpisodeDisplay(data);
        });
        
        socket.on('workflow_progress', function(data) {
            console.log('Workflow progress:', data);
            updateWorkflowTimeline(data);
        });
        
        socket.on('system_metrics', function(data) {
            console.log('System metrics:', data);
            updateSystemMetrics(data);
        });
        
        // Initialize metrics chart
        function initMetricsChart() {
            const ctx = document.getElementById('metricsChart').getContext('2d');
            metricsChart = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
                    datasets: [{
                        label: 'Episodes Produced',
                        data: [1, 1, 1, 1, 1, 0, 0],
                        borderColor: '#4299e1',
                        backgroundColor: 'rgba(66, 153, 225, 0.1)',
                        tension: 0.4
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {
                        y: {
                            beginAtZero: true,
                            max: 2
                        }
                    },
                    plugins: {
                        legend: {
                            display: false
                        }
                    }
                }
            });
        }
        
        // Update functions
        function updateEpisodeDisplay(episodeData) {
            currentEpisodeData = episodeData;
            const container = document.getElementById('episodeContent');
            
            if (!episodeData) {
                container.innerHTML = '<p>No active episode</p>';
                return;
            }
            
            const stageClass = `status-${episodeData.stage.toLowerCase()}`;
            const progressPercentage = getStageProgress(episodeData.stage);
            
            container.innerHTML = `
                <div class="episode-title">${episodeData.title}</div>
                <div class="episode-meta">
                    📅 ${new Date(episodeData.air_date).toLocaleDateString()} | 
                    ⏱️ ${episodeData.estimated_duration || 0} minutes |
                    <span class="status-badge ${stageClass}">${episodeData.stage}</span>
                </div>
                
                <div class="progress-bar">
                    <div class="progress-fill" style="width: ${progressPercentage}%"></div>
                </div>
                
                ${episodeData.topics_count ? `
                    <div class="sketch-preview">
                        <strong>📝 Current Sketch:</strong>
                        <div style="margin-top: 0.5rem;">
                            ${episodeData.topics_count} topics identified for ${episodeData.estimated_duration || 0} minute episode
                        </div>
                    </div>
                ` : ''}
                
                <div class="controls">
                    <button class="btn btn-primary" onclick="viewEpisodeDetails('${episodeData.episode_id}')">
                        View Details
                    </button>
                    ${episodeData.stage === 'REVIEW_APPROVAL' ? `
                        <button class="btn btn-success" onclick="approveEpisode('${episodeData.episode_id}')">
                            Approve Episode
                        </button>
                    ` : ''}
                </div>
            `;
        }
        
        function updateWorkflowTimeline(progressData) {
            const container = document.getElementById('workflowTimeline');
            const stages = [
                'CONTENT_RESEARCH',
                'SKETCH_GENERATION', 
                'SCRIPT_CREATION',
                'AUDIO_PRODUCTION',
                'REVIEW_APPROVAL',
                'PUBLISHING'
            ];
            
            const stageNames = {
                'CONTENT_RESEARCH': 'Content Research',
                'SKETCH_GENERATION': 'Sketch Generation',
                'SCRIPT_CREATION': 'Script Creation',
                'AUDIO_PRODUCTION': 'Audio Production',
                'REVIEW_APPROVAL': 'Review & Approval',
                'PUBLISHING': 'Publishing'
            };
            
            let currentStage = progressData.current_stage || 'CONTENT_RESEARCH';
            let currentIndex = stages.indexOf(currentStage);
            
            container.innerHTML = stages.map((stage, index) => {
                let className = 'timeline-item';
                if (index < currentIndex) {
                    className += ' completed';
                } else if (index === currentIndex) {
                    className += ' active';
                }
                
                return `
                    <div class="${className}">
                        <strong>${stageNames[stage]}</strong>
                        <div style="color: #718096; font-size: 0.9rem;">
                            ${index < currentIndex ? '✅ Completed' : 
                              index === currentIndex ? '🔄 In Progress' : '⏳ Pending'}
                        </div>
                    </div>
                `;
            }).join('');
        }
        
        function updateSystemMetrics(metrics) {
            document.getElementById('activeEpisodes').textContent = metrics.active_episodes || 0;
            document.getElementById('todayProgress').textContent = metrics.today_progress || '0%';
            document.getElementById('automationStatus').textContent = metrics.automation_enabled ? '🟢 Active' : '🔴 Inactive';
        }
        
        function getStageProgress(stage) {
            const stageProgress = {
                'CONTENT_RESEARCH': 20,
                'SKETCH_GENERATION': 40,
                'SCRIPT_CREATION': 60,
                'AUDIO_PRODUCTION': 80,
                'REVIEW_APPROVAL': 90,
                'PUBLISHING': 100
            };
            return stageProgress[stage] || 0;
        }
        
        // Action functions
        async function triggerDailyWorkflow() {
            try {
                const response = await fetch('/api/trigger-daily-workflow', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    }
                });
                
                const result = await response.json();
                
                if (result.success) {
                    alert(`Daily workflow started successfully!\\nEpisode: ${result.episode_title}`);
                    refreshData();
                } else {
                    alert(`Workflow failed: ${result.error}`);
                }
            } catch (error) {
                alert(`Error triggering workflow: ${error.message}`);
            }
        }
        
        async function refreshData() {
            try {
                const response = await fetch('/api/dashboard-data');
                const data = await response.json();
                
                updateEpisodeDisplay(data.current_episode);
                updateWorkflowTimeline(data.workflow_progress);
                updateSystemMetrics(data.system_metrics);
                updateRecentEpisodes(data.recent_episodes);
                
            } catch (error) {
                console.error('Error refreshing data:', error);
            }
        }
        
        function updateRecentEpisodes(episodes) {
            const container = document.getElementById('recentEpisodes');
            
            if (!episodes || episodes.length === 0) {
                container.innerHTML = '<p>No recent episodes found</p>';
                return;
            }
            
            container.innerHTML = episodes.map(episode => `
                <div style="padding: 1rem; margin: 0.5rem 0; background: #f8f9fa; border-radius: 8px;">
                    <div style="font-weight: 600;">${episode.title}</div>
                    <div style="color: #718096; font-size: 0.9rem;">
                        ${new Date(episode.air_date).toLocaleDateString()} | 
                        <span class="status-badge status-${episode.stage.toLowerCase()}">${episode.stage}</span>
                    </div>
                </div>
            `).join('');
        }
        
        function viewEpisodeDetails(episodeId) {
            // In a full implementation, this would open a detailed view
            alert(`Viewing details for episode: ${episodeId}`);
        }
        
        function approveEpisode(episodeId) {
            // In a full implementation, this would trigger approval workflow
            alert(`Approving episode: ${episodeId}`);
        }
        
        // Initialize dashboard
        document.addEventListener('DOMContentLoaded', function() {
            initMetricsChart();
            refreshData();
            
            // Auto-refresh every 30 seconds
            setInterval(refreshData, 30000);
        });
    </script>
</body>
</html>
"""


# API Routes
@app.route("/")
def dashboard():
    """Main dashboard page"""
    return render_template_string(DASHBOARD_HTML)


@app.route("/api/dashboard-data")
def get_dashboard_data():
    """Get current dashboard data"""
    try:
        # Get current episode status
        current_episode = None
        recent_episodes = []

        if orchestrator:
            # In a real implementation, get from database
            current_episode = {
                "episode_id": "episode_123",
                "title": "AiVitals Daily AI/o - 2024-01-15",
                "stage": "SKETCH_GENERATION",
                "air_date": "2024-01-15T00:00:00Z",
                "estimated_duration": 25,
                "topics_count": 4,
                "approval_status": "pending",
            }

            recent_episodes = [
                {
                    "title": "AiVitals Daily AI/o - 2024-01-14",
                    "stage": "PUBLISHED",
                    "air_date": "2024-01-14T00:00:00Z",
                },
                {
                    "title": "AiVitals Daily AI/o - 2024-01-13",
                    "stage": "PUBLISHED",
                    "air_date": "2024-01-13T00:00:00Z",
                },
            ]

        return jsonify(
            {
                "current_episode": current_episode,
                "recent_episodes": recent_episodes,
                "workflow_progress": {
                    "current_stage": (
                        current_episode["stage"]
                        if current_episode
                        else "CONTENT_RESEARCH"
                    )
                },
                "system_metrics": {
                    "active_episodes": 1,
                    "today_progress": "60%",
                    "automation_enabled": True,
                },
            }
        )

    except Exception as e:
        logger.error(f"Error getting dashboard data: {str(e)}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/trigger-daily-workflow", methods=["POST"])
def trigger_daily_workflow():
    """Trigger the daily workflow execution"""
    try:
        if not orchestrator:
            return (
                jsonify({"success": False, "error": "Orchestrator not initialized"}),
                500,
            )

        # In a real implementation, this would be async
        # For now, return a mock success response
        result = {
            "success": True,
            "episode_id": f"episode_{int(datetime.now().timestamp())}",
            "episode_title": f"AiVitals Daily AI/o - {datetime.now().strftime('%Y-%m-%d')}",
            "execution_time": datetime.now().isoformat(),
        }

        # Emit real-time update
        if SOCKETIO_AVAILABLE and sio:
            try:
                # Use synchronous emit for non-async context
                import threading

                loop = asyncio.new_event_loop()

                def emit_update():
                    asyncio.set_event_loop(loop)
                    loop.run_until_complete(
                        sio.emit(
                            "workflow_progress",
                            {
                                "current_stage": "CONTENT_RESEARCH",
                                "episode_id": result["episode_id"],
                            },
                        )
                    )
                    loop.close()

                thread = threading.Thread(target=emit_update)
                thread.start()
            except Exception as e:
                logger.warning(f"Failed to emit real-time update: {e}")

        return jsonify(result)

    except Exception as e:
        logger.error(f"Error triggering daily workflow: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/episodes")
def get_episodes():
    """Get all episodes"""
    try:
        # Mock episodes data
        episodes = [
            {
                "id": "episode_123",
                "title": "AiVitals Daily AI/o - 2024-01-15",
                "stage": "SKETCH_GENERATION",
                "air_date": "2024-01-15T00:00:00Z",
                "topics_count": 4,
                "estimated_duration": 25,
            }
        ]

        return jsonify(episodes)

    except Exception as e:
        logger.error(f"Error getting episodes: {str(e)}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/episodes/<episode_id>")
def get_episode_details(episode_id):
    """Get detailed episode information"""
    try:
        if not orchestrator:
            return jsonify({"error": "Orchestrator not available"}), 500

        episode_status = orchestrator.get_episode_status(episode_id)

        if not episode_status:
            return jsonify({"error": "Episode not found"}), 404

        return jsonify(episode_status)

    except Exception as e:
        logger.error(f"Error getting episode details: {str(e)}")
        return jsonify({"error": str(e)}), 500


# SocketIO Events
if SOCKETIO_AVAILABLE and sio:

    @sio.event
    async def connect(sid, environ):
        """Handle client connection"""
        logger.info(f"Client {sid} connected")
        await sio.emit(
            "system_metrics",
            {"active_episodes": 1, "today_progress": "60%", "automation_enabled": True},
            to=sid,
        )

    @sio.event
    async def disconnect(sid):
        """Handle client disconnection"""
        logger.info(f"Client {sid} disconnected")

    @sio.event
    async def request_update(sid, data):
        """Handle update requests from clients"""
        try:
            # Send current system status
            await sio.emit(
                "episode_update",
                {
                    "episode_id": "episode_123",
                    "title": "AiVitals Daily AI/o - 2024-01-15",
                    "stage": "SKETCH_GENERATION",
                    "air_date": "2024-01-15T00:00:00Z",
                    "estimated_duration": 25,
                    "topics_count": 4,
                },
                to=sid,
            )

        except Exception as e:
            logger.error(f"Error handling update request: {str(e)}")


# Background task to simulate real-time updates
async def background_updates():
    """Send periodic updates to connected clients"""
    if not (SOCKETIO_AVAILABLE and sio):
        return

    while True:
        try:
            await asyncio.sleep(10)  # Update every 10 seconds

            # Simulate workflow progress
            await sio.emit(
                "workflow_progress",
                {
                    "current_stage": "SKETCH_GENERATION",
                    "progress_percentage": 40,
                    "last_updated": datetime.now().isoformat(),
                },
            )

        except Exception as e:
            logger.error(f"Error in background updates: {str(e)}")


def create_app(config=None):
    """Create and configure the Flask application"""
    global orchestrator

    if config is None:
        config = DEFAULT_CONFIG

    # Initialize orchestrator
    orchestrator = PodcastWorkflowOrchestrator(config)

    return app


def run_dashboard(host="0.0.0.0", port=5000, debug=False):
    """Run the podcast dashboard"""
    logger.info(f"Starting AiVitals Podcast Dashboard on {host}:{port}")

    # Start background updates in a separate thread
    import threading

    def run_background():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(background_updates())

    background_thread = threading.Thread(target=run_background, daemon=True)
    background_thread.start()

    # Run the Flask app
    app.run(host=host, port=port, debug=debug)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="AiVitals Podcast Dashboard")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    parser.add_argument("--port", type=int, default=5000, help="Port to bind to")
    parser.add_argument("--debug", action="store_true", help="Enable debug mode")

    args = parser.parse_args()

    # Create app with default config
    app = create_app()

    # Run dashboard
    run_dashboard(host=args.host, port=args.port, debug=args.debug)
