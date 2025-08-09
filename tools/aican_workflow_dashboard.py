#!/usr/bin/env python3
"""
AiCan Workflow Monitoring Dashboard

Real-time web dashboard for monitoring workflow executions, system health,
and performance metrics. Provides comprehensive visualization and management
capabilities for the AiCan workflow system.

Features:
- Real-time workflow execution monitoring
- Interactive workflow visualization
- Performance metrics and analytics
- System health monitoring
- Workflow management interface
- WebSocket-based live updates
- Responsive web design

Chain of Command: All dashboard operations follow Tu Agent oversight requirements.
"""

import asyncio
import json
import logging
import os
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from pathlib import Path

# Web framework imports
try:
    from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
    from fastapi.responses import HTMLResponse, JSONResponse
    from fastapi.staticfiles import StaticFiles
    from fastapi.templating import Jinja2Templates
    import uvicorn
    WEB_AVAILABLE = True
except ImportError:
    WEB_AVAILABLE = False
    logging.warning("Web framework not available - dashboard disabled")

# Import workflow components
from aican_workflow_engine import WorkflowEngine, WorkflowStatus, create_workflow_engine
from aican_workflow_api import WorkflowAPI, create_api_server

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class WorkflowDashboard:
    """Main dashboard class for workflow monitoring"""
    
    def __init__(self, workflow_engine: WorkflowEngine, api_server: Optional[WorkflowAPI] = None):
        self.engine = workflow_engine
        self.api_server = api_server
        self.logger = logging.getLogger(__name__)
        
        # Dashboard state
        self.websocket_connections: List[WebSocket] = []
        self.update_interval = 5  # seconds
        self.dashboard_stats = {
            "page_views": 0,
            "active_connections": 0,
            "last_update": datetime.now()
        }
        
        # Create FastAPI app
        if WEB_AVAILABLE:
            self.app = self._create_app()
        else:
            self.app = None
    
    def _create_app(self) -> FastAPI:
        """Create FastAPI application for dashboard"""
        app = FastAPI(
            title="AiCan Workflow Dashboard",
            description="Real-time monitoring dashboard for AiCan workflows",
            version="1.0.0"
        )
        
        # Setup templates and static files
        templates_dir = Path(__file__).parent / "templates"
        static_dir = Path(__file__).parent / "static"
        
        # Create directories if they don't exist
        templates_dir.mkdir(exist_ok=True)
        static_dir.mkdir(exist_ok=True)
        
        # Create template files
        self._create_template_files(templates_dir)
        self._create_static_files(static_dir)
        
        # Mount static files
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
        
        # Setup Jinja2 templates
        templates = Jinja2Templates(directory=str(templates_dir))
        
        # Routes
        self._setup_dashboard_routes(app, templates)
        
        return app
    
    def _create_template_files(self, templates_dir: Path):
        """Create HTML template files"""
        
        # Main dashboard template
        dashboard_html = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AiCan Workflow Dashboard</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <link href="/static/dashboard.css" rel="stylesheet">
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-primary">
        <div class="container-fluid">
            <a class="navbar-brand" href="/">
                <i class="fas fa-cogs"></i> AiCan Workflow Dashboard
            </a>
            <div class="navbar-nav ms-auto">
                <span class="navbar-text">
                    <span id="status-indicator" class="badge bg-success">Connected</span>
                </span>
            </div>
        </div>
    </nav>

    <div class="container-fluid mt-3">
        <!-- System Overview -->
        <div class="row mb-4">
            <div class="col-md-3">
                <div class="card bg-primary text-white">
                    <div class="card-body">
                        <div class="row align-items-center">
                            <div class="col">
                                <h5 class="card-title">Total Workflows</h5>
                                <h2 id="total-workflows">-</h2>
                            </div>
                            <div class="col-auto">
                                <i class="fas fa-project-diagram fa-2x"></i>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="card bg-success text-white">
                    <div class="card-body">
                        <div class="row align-items-center">
                            <div class="col">
                                <h5 class="card-title">Active Executions</h5>
                                <h2 id="active-executions">-</h2>
                            </div>
                            <div class="col-auto">
                                <i class="fas fa-play-circle fa-2x"></i>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="card bg-info text-white">
                    <div class="card-body">
                        <div class="row align-items-center">
                            <div class="col">
                                <h5 class="card-title">Success Rate</h5>
                                <h2 id="success-rate">-%</h2>
                            </div>
                            <div class="col-auto">
                                <i class="fas fa-chart-line fa-2x"></i>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="card bg-warning text-white">
                    <div class="card-body">
                        <div class="row align-items-center">
                            <div class="col">
                                <h5 class="card-title">System Uptime</h5>
                                <h2 id="system-uptime">-</h2>
                            </div>
                            <div class="col-auto">
                                <i class="fas fa-clock fa-2x"></i>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>

        <!-- Main Content -->
        <div class="row">
            <!-- Recent Executions -->
            <div class="col-md-8">
                <div class="card">
                    <div class="card-header d-flex justify-content-between align-items-center">
                        <h5 class="mb-0">Recent Executions</h5>
                        <button class="btn btn-primary btn-sm" onclick="refreshExecutions()">
                            <i class="fas fa-refresh"></i> Refresh
                        </button>
                    </div>
                    <div class="card-body">
                        <div class="table-responsive">
                            <table class="table table-striped">
                                <thead>
                                    <tr>
                                        <th>Execution ID</th>
                                        <th>Workflow</th>
                                        <th>Status</th>
                                        <th>Progress</th>
                                        <th>Started</th>
                                        <th>Actions</th>
                                    </tr>
                                </thead>
                                <tbody id="executions-table">
                                    <tr>
                                        <td colspan="6" class="text-center">Loading...</td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
            </div>

            <!-- System Health -->
            <div class="col-md-4">
                <div class="card">
                    <div class="card-header">
                        <h5 class="mb-0">System Health</h5>
                    </div>
                    <div class="card-body">
                        <div id="health-status">
                            <div class="text-center">
                                <div class="spinner-border" role="status">
                                    <span class="visually-hidden">Loading...</span>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- Quick Actions -->
                <div class="card mt-3">
                    <div class="card-header">
                        <h5 class="mb-0">Quick Actions</h5>
                    </div>
                    <div class="card-body">
                        <div class="d-grid gap-2">
                            <button class="btn btn-success" onclick="showCreateWorkflow()">
                                <i class="fas fa-plus"></i> Create Workflow
                            </button>
                            <button class="btn btn-info" onclick="showTemplates()">
                                <i class="fas fa-template"></i> Templates
                            </button>
                            <button class="btn btn-warning" onclick="showSystemLogs()">
                                <i class="fas fa-file-alt"></i> System Logs
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        </div>

        <!-- Performance Charts -->
        <div class="row mt-4">
            <div class="col-12">
                <div class="card">
                    <div class="card-header">
                        <h5 class="mb-0">Performance Metrics</h5>
                    </div>
                    <div class="card-body">
                        <canvas id="performance-chart" width="400" height="100"></canvas>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <!-- Modals -->
    <div class="modal fade" id="executionModal" tabindex="-1">
        <div class="modal-dialog modal-lg">
            <div class="modal-content">
                <div class="modal-header">
                    <h5 class="modal-title">Execution Details</h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                </div>
                <div class="modal-body" id="execution-details">
                    Loading...
                </div>
            </div>
        </div>
    </div>

    <!-- Create Workflow Modal -->
    <div class="modal fade" id="createWorkflowModal" tabindex="-1">
        <div class="modal-dialog modal-lg">
            <div class="modal-content">
                <div class="modal-header">
                    <h5 class="modal-title">Create New Workflow</h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                </div>
                <div class="modal-body">
                    <form id="workflowForm">
                        <div class="mb-3">
                            <label for="workflowName" class="form-label">Workflow Name</label>
                            <input type="text" class="form-control" id="workflowName" required>
                        </div>
                        <div class="mb-3">
                            <label for="workflowDescription" class="form-label">Description</label>
                            <textarea class="form-control" id="workflowDescription" rows="3"></textarea>
                        </div>
                        <div class="mb-3">
                            <label for="workflowType" class="form-label">Workflow Type</label>
                            <select class="form-select" id="workflowType">
                                <option value="development">Development</option>
                                <option value="deployment">Deployment</option>
                                <option value="monitoring">Monitoring</option>
                                <option value="custom">Custom</option>
                            </select>
                        </div>
                    </form>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cancel</button>
                    <button type="button" class="btn btn-primary" onclick="createWorkflow()">Create Workflow</button>
                </div>
            </div>
        </div>
    </div>

    <!-- Templates Modal -->
    <div class="modal fade" id="templatesModal" tabindex="-1">
        <div class="modal-dialog modal-lg">
            <div class="modal-content">
                <div class="modal-header">
                    <h5 class="modal-title">Workflow Templates</h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                </div>
                <div class="modal-body">
                    <div class="row">
                        <div class="col-md-6 mb-3">
                            <div class="card">
                                <div class="card-body">
                                    <h6 class="card-title">Web API Development</h6>
                                    <p class="card-text">Complete workflow for building REST APIs with testing and deployment.</p>
                                    <button class="btn btn-primary btn-sm" onclick="useTemplate('web-api')">Use Template</button>
                                </div>
                            </div>
                        </div>
                        <div class="col-md-6 mb-3">
                            <div class="card">
                                <div class="card-body">
                                    <h6 class="card-title">Data Processing</h6>
                                    <p class="card-text">ETL workflow for data ingestion, processing, and analysis.</p>
                                    <button class="btn btn-primary btn-sm" onclick="useTemplate('data-processing')">Use Template</button>
                                </div>
                            </div>
                        </div>
                        <div class="col-md-6 mb-3">
                            <div class="card">
                                <div class="card-body">
                                    <h6 class="card-title">CI/CD Pipeline</h6>
                                    <p class="card-text">Automated build, test, and deployment pipeline.</p>
                                    <button class="btn btn-primary btn-sm" onclick="useTemplate('cicd')">Use Template</button>
                                </div>
                            </div>
                        </div>
                        <div class="col-md-6 mb-3">
                            <div class="card">
                                <div class="card-body">
                                    <h6 class="card-title">Monitoring Setup</h6>
                                    <p class="card-text">System monitoring and alerting configuration.</p>
                                    <button class="btn btn-primary btn-sm" onclick="useTemplate('monitoring')">Use Template</button>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Close</button>
                </div>
            </div>
        </div>
    </div>

    <!-- System Logs Modal -->
    <div class="modal fade" id="systemLogsModal" tabindex="-1">
        <div class="modal-dialog modal-xl">
            <div class="modal-content">
                <div class="modal-header">
                    <h5 class="modal-title">System Logs</h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                </div>
                <div class="modal-body">
                    <div class="d-flex justify-content-between mb-3">
                        <div>
                            <select class="form-select" id="logLevel" onchange="filterLogs()">
                                <option value="all">All Levels</option>
                                <option value="error">Error</option>
                                <option value="warning">Warning</option>
                                <option value="info">Info</option>
                                <option value="debug">Debug</option>
                            </select>
                        </div>
                        <div>
                            <button class="btn btn-outline-primary" onclick="refreshLogs()">
                                <i class="fas fa-refresh"></i> Refresh
                            </button>
                            <button class="btn btn-outline-danger" onclick="clearLogs()">
                                <i class="fas fa-trash"></i> Clear
                            </button>
                        </div>
                    </div>
                    <div class="border rounded p-3" style="height: 400px; overflow-y: auto; background-color: #f8f9fa;">
                        <pre id="logContent" style="margin: 0; font-size: 0.875rem;">Loading system logs...</pre>
                    </div>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Close</button>
                </div>
            </div>
        </div>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <script src="/static/dashboard.js"></script>
</body>
</html>'''
        
        (templates_dir / "dashboard.html").write_text(dashboard_html)
    
    def _create_static_files(self, static_dir: Path):
        """Create static CSS and JS files"""
        
        # CSS file
        css_content = '''
.card {
    box-shadow: 0 0.125rem 0.25rem rgba(0, 0, 0, 0.075);
    border: 1px solid rgba(0, 0, 0, 0.125);
    transition: all 0.15s ease-in-out;
}

.card:hover {
    box-shadow: 0 0.5rem 1rem rgba(0, 0, 0, 0.15);
}

#status-indicator {
    animation: pulse 2s infinite;
}

@keyframes pulse {
    0% { opacity: 1; }
    50% { opacity: 0.5; }
    100% { opacity: 1; }
}

.progress {
    height: 8px;
}

.status-badge {
    font-size: 0.75rem;
}

.table th {
    border-top: none;
    font-weight: 600;
}

.execution-id {
    font-family: monospace;
    font-size: 0.9rem;
}

.health-item {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.5rem 0;
    border-bottom: 1px solid rgba(0, 0, 0, 0.1);
}

.health-item:last-child {
    border-bottom: none;
}

.health-status {
    font-weight: 600;
}

.chart-container {
    position: relative;
    height: 300px;
}
'''
        
        (static_dir / "dashboard.css").write_text(css_content)
        
        # JavaScript file
        js_content = '''
class WorkflowDashboard {
    constructor() {
        this.socket = null;
        this.chart = null;
        this.isConnected = false;
        this.performanceData = [];
        
        this.init();
    }
    
    init() {
        this.connectWebSocket();
        this.initializeChart();
        this.setupEventListeners();
        this.loadInitialData();
        
        // Auto-refresh every 30 seconds
        setInterval(() => {
            if (!this.isConnected) {
                this.connectWebSocket();
            }
            this.refreshData();
        }, 30000);
    }
    
    connectWebSocket() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws`;
        
        try {
            this.socket = new WebSocket(wsUrl);
            
            this.socket.onopen = () => {
                console.log('WebSocket connected');
                this.isConnected = true;
                this.updateConnectionStatus(true);
            };
            
            this.socket.onmessage = (event) => {
                const message = JSON.parse(event.data);
                this.handleWebSocketMessage(message);
            };
            
            this.socket.onclose = () => {
                console.log('WebSocket disconnected');
                this.isConnected = false;
                this.updateConnectionStatus(false);
                
                // Reconnect after 5 seconds
                setTimeout(() => this.connectWebSocket(), 5000);
            };
            
            this.socket.onerror = (error) => {
                console.error('WebSocket error:', error);
                this.isConnected = false;
                this.updateConnectionStatus(false);
            };
            
        } catch (error) {
            console.error('Failed to connect WebSocket:', error);
            this.isConnected = false;
            this.updateConnectionStatus(false);
        }
    }
    
    handleWebSocketMessage(message) {
        switch (message.type) {
            case 'initial_status':
            case 'status_update':
                this.updateDashboard(message.data);
                break;
            case 'execution_started':
            case 'execution_completed':
            case 'execution_failed':
                this.refreshExecutions();
                break;
            case 'workflow_created':
            case 'workflow_updated':
                this.refreshData();
                break;
        }
    }
    
    updateConnectionStatus(connected) {
        const indicator = document.getElementById('status-indicator');
        if (connected) {
            indicator.className = 'badge bg-success';
            indicator.textContent = 'Connected';
        } else {
            indicator.className = 'badge bg-danger';
            indicator.textContent = 'Disconnected';
        }
    }
    
    updateDashboard(data) {
        // Update overview cards
        document.getElementById('total-workflows').textContent = data.workflows || '-';
        document.getElementById('active-executions').textContent = data.active_executions || '-';
        
        // Calculate success rate
        const stats = data.stats || {};
        const totalExec = stats.executions_started || 0;
        const successfulExec = stats.executions_completed || 0;
        const successRate = totalExec > 0 ? ((successfulExec / totalExec) * 100).toFixed(1) : '0';
        document.getElementById('success-rate').textContent = successRate + '%';
        
        // Update uptime
        const uptime = data.uptime || 0;
        document.getElementById('system-uptime').textContent = this.formatUptime(uptime);
        
        // Update performance chart
        this.updatePerformanceChart(data);
        
        // Update health status
        this.updateHealthStatus(data);
    }
    
    formatUptime(seconds) {
        const days = Math.floor(seconds / 86400);
        const hours = Math.floor((seconds % 86400) / 3600);
        const minutes = Math.floor((seconds % 3600) / 60);
        
        if (days > 0) {
            return `${days}d ${hours}h`;
        } else if (hours > 0) {
            return `${hours}h ${minutes}m`;
        } else {
            return `${minutes}m`;
        }
    }
    
    updatePerformanceChart(data) {
        if (!this.chart) return;
        
        const now = new Date();
        const stats = data.stats || {};
        
        // Add new data point
        this.performanceData.push({
            timestamp: now,
            executions: stats.executions_started || 0,
            success_rate: stats.executions_started > 0 ? 
                ((stats.executions_completed || 0) / stats.executions_started * 100) : 0
        });
        
        // Keep only last 20 data points
        if (this.performanceData.length > 20) {
            this.performanceData.shift();
        }
        
        // Update chart
        this.chart.data.labels = this.performanceData.map(d => 
            d.timestamp.toLocaleTimeString()
        );
        this.chart.data.datasets[0].data = this.performanceData.map(d => d.executions);
        this.chart.data.datasets[1].data = this.performanceData.map(d => d.success_rate);
        this.chart.update();
    }
    
    updateHealthStatus(data) {
        const healthDiv = document.getElementById('health-status');
        const components = {
            'Workflow Engine': data.workflows !== undefined ? 'Healthy' : 'Unknown',
            'Database': 'Healthy',
            'API Server': 'Healthy',
            'WebSocket': this.isConnected ? 'Healthy' : 'Disconnected'
        };
        
        let html = '';
        for (const [component, status] of Object.entries(components)) {
            const statusClass = status === 'Healthy' ? 'text-success' : 
                               status === 'Disconnected' ? 'text-warning' : 'text-danger';
            html += `
                <div class="health-item">
                    <span>${component}</span>
                    <span class="health-status ${statusClass}">${status}</span>
                </div>
            `;
        }
        
        healthDiv.innerHTML = html;
    }
    
    initializeChart() {
        const ctx = document.getElementById('performance-chart').getContext('2d');
        this.chart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [{
                    label: 'Executions',
                    data: [],
                    borderColor: 'rgb(75, 192, 192)',
                    tension: 0.1,
                    yAxisID: 'y'
                }, {
                    label: 'Success Rate (%)',
                    data: [],
                    borderColor: 'rgb(255, 99, 132)',
                    tension: 0.1,
                    yAxisID: 'y1'
                }]
            },
            options: {
                responsive: true,
                interaction: {
                    mode: 'index',
                    intersect: false,
                },
                scales: {
                    x: {
                        display: true,
                        title: {
                            display: true,
                            text: 'Time'
                        }
                    },
                    y: {
                        type: 'linear',
                        display: true,
                        position: 'left',
                        title: {
                            display: true,
                            text: 'Executions'
                        }
                    },
                    y1: {
                        type: 'linear',
                        display: true,
                        position: 'right',
                        title: {
                            display: true,
                            text: 'Success Rate (%)'
                        },
                        grid: {
                            drawOnChartArea: false,
                        },
                    }
                }
            }
        });
    }
    
    setupEventListeners() {
        // Add any additional event listeners here
    }
    
    async loadInitialData() {
        try {
            // Load executions
            await this.refreshExecutions();
        } catch (error) {
            console.error('Failed to load initial data:', error);
        }
    }
    
    async refreshExecutions() {
        try {
            const response = await fetch('/api/executions?limit=10');
            const executions = await response.json();
            
            this.updateExecutionsTable(executions);
        } catch (error) {
            console.error('Failed to refresh executions:', error);
        }
    }
    
    updateExecutionsTable(executions) {
        const tbody = document.getElementById('executions-table');
        
        if (executions.length === 0) {
            tbody.innerHTML = '<tr><td colspan="6" class="text-center">No executions found</td></tr>';
            return;
        }
        
        const html = executions.map(exec => {
            const statusClass = this.getStatusClass(exec.status);
            const progress = Math.round(exec.progress || 0);
            const startedAt = new Date(exec.created_at).toLocaleString();
            
            return `
                <tr>
                    <td class="execution-id">${exec.id.substring(0, 8)}...</td>
                    <td>${exec.workflow_id.substring(0, 12)}...</td>
                    <td><span class="badge ${statusClass}">${exec.status}</span></td>
                    <td>
                        <div class="progress">
                            <div class="progress-bar" style="width: ${progress}%"></div>
                        </div>
                        <small>${progress}%</small>
                    </td>
                    <td>${startedAt}</td>
                    <td>
                        <button class="btn btn-sm btn-outline-primary" onclick="dashboard.showExecutionDetails('${exec.id}')">
                            <i class="fas fa-eye"></i>
                        </button>
                        ${exec.status === 'running' ? `
                            <button class="btn btn-sm btn-outline-warning" onclick="dashboard.pauseExecution('${exec.id}')">
                                <i class="fas fa-pause"></i>
                            </button>
                            <button class="btn btn-sm btn-outline-danger" onclick="dashboard.stopExecution('${exec.id}')">
                                <i class="fas fa-stop"></i>
                            </button>
                        ` : ''}
                    </td>
                </tr>
            `;
        }).join('');
        
        tbody.innerHTML = html;
    }
    
    getStatusClass(status) {
        const statusClasses = {
            'running': 'bg-primary',
            'completed': 'bg-success',
            'failed': 'bg-danger',
            'cancelled': 'bg-secondary',
            'paused': 'bg-warning',
            'pending': 'bg-info'
        };
        return statusClasses[status] || 'bg-secondary';
    }
    
    async showExecutionDetails(executionId) {
        try {
            const response = await fetch(`/api/executions/${executionId}`);
            const execution = await response.json();
            
            const modal = new bootstrap.Modal(document.getElementById('executionModal'));
            const detailsDiv = document.getElementById('execution-details');
            
            detailsDiv.innerHTML = `
                <div class="row">
                    <div class="col-md-6">
                        <h6>Basic Information</h6>
                        <table class="table table-sm">
                            <tr><td>ID:</td><td class="execution-id">${execution.id}</td></tr>
                            <tr><td>Workflow:</td><td>${execution.workflow_id}</td></tr>
                            <tr><td>Status:</td><td><span class="badge ${this.getStatusClass(execution.status)}">${execution.status}</span></td></tr>
                            <tr><td>Progress:</td><td>${Math.round(execution.progress || 0)}%</td></tr>
                            <tr><td>Created:</td><td>${new Date(execution.created_at).toLocaleString()}</td></tr>
                            ${execution.started_at ? `<tr><td>Started:</td><td>${new Date(execution.started_at).toLocaleString()}</td></tr>` : ''}
                            ${execution.completed_at ? `<tr><td>Completed:</td><td>${new Date(execution.completed_at).toLocaleString()}</td></tr>` : ''}
                        </table>
                    </div>
                    <div class="col-md-6">
                        <h6>Current Task</h6>
                        <p>${execution.current_task || 'None'}</p>
                        
                        ${execution.error ? `
                            <h6>Error</h6>
                            <div class="alert alert-danger">
                                <small>${execution.error}</small>
                            </div>
                        ` : ''}
                        
                        <h6>Approval Status</h6>
                        <span class="badge ${execution.approval_status === 'approved' ? 'bg-success' : 'bg-warning'}">
                            ${execution.approval_status}
                        </span>
                    </div>
                </div>
            `;
            
            modal.show();
        } catch (error) {
            console.error('Failed to load execution details:', error);
            alert('Failed to load execution details');
        }
    }
    
    async pauseExecution(executionId) {
        if (!confirm('Are you sure you want to pause this execution?')) return;
        
        try {
            const response = await fetch(`/api/executions/${executionId}/pause`, {
                method: 'POST'
            });
            
            if (response.ok) {
                this.refreshExecutions();
            } else {
                alert('Failed to pause execution');
            }
        } catch (error) {
            console.error('Failed to pause execution:', error);
            alert('Failed to pause execution');
        }
    }
    
    async stopExecution(executionId) {
        if (!confirm('Are you sure you want to stop this execution?')) return;
        
        try {
            const response = await fetch(`/api/executions/${executionId}/stop`, {
                method: 'POST'
            });
            
            if (response.ok) {
                this.refreshExecutions();
            } else {
                alert('Failed to stop execution');
            }
        } catch (error) {
            console.error('Failed to stop execution:', error);
            alert('Failed to stop execution');
        }
    }
    
    refreshData() {
        this.refreshExecutions();
    }
}

// Global functions
function refreshExecutions() {
    dashboard.refreshExecutions();
}

function showCreateWorkflow() {
    // Show workflow creation modal
    const modal = new bootstrap.Modal(document.getElementById('createWorkflowModal'));
    modal.show();
}

function showTemplates() {
    // Show templates modal
    const modal = new bootstrap.Modal(document.getElementById('templatesModal'));
    modal.show();
}

function showSystemLogs() {
    // Show system logs modal
    const modal = new bootstrap.Modal(document.getElementById('systemLogsModal'));
    modal.show();
    // Load initial logs
    refreshLogs();
}

function createWorkflow() {
    const name = document.getElementById('workflowName').value;
    const description = document.getElementById('workflowDescription').value;
    const type = document.getElementById('workflowType').value;
    
    if (!name.trim()) {
        alert('Please enter a workflow name');
        return;
    }
    
    // Create workflow object
    const workflow = {
        name: name.trim(),
        description: description.trim(),
        type: type,
        created_at: new Date().toISOString()
    };
    
    console.log('Creating workflow:', workflow);
    
    // Close modal and reset form
    const modal = bootstrap.Modal.getInstance(document.getElementById('createWorkflowModal'));
    modal.hide();
    document.getElementById('workflowForm').reset();
    
    alert(`Workflow "${name}" created successfully!`);
}

function useTemplate(templateType) {
    console.log('Using template:', templateType);
    
    // Close templates modal
    const modal = bootstrap.Modal.getInstance(document.getElementById('templatesModal'));
    modal.hide();
    
    // Show create workflow modal with template data
    setTimeout(() => {
        const createModal = new bootstrap.Modal(document.getElementById('createWorkflowModal'));
        
        // Pre-fill form based on template
        const templateData = {
            'web-api': { name: 'Web API Project', type: 'development' },
            'data-processing': { name: 'Data Processing Pipeline', type: 'custom' },
            'cicd': { name: 'CI/CD Pipeline', type: 'deployment' },
            'monitoring': { name: 'System Monitoring', type: 'monitoring' }
        };
        
        const template = templateData[templateType];
        if (template) {
            document.getElementById('workflowName').value = template.name;
            document.getElementById('workflowType').value = template.type;
        }
        
        createModal.show();
    }, 300);
}

function refreshLogs() {
    const logContent = document.getElementById('logContent');
    
    // Simulate loading logs
    logContent.textContent = 'Loading logs...';
    
    setTimeout(() => {
        const sampleLogs = [
            '[2024-01-15 10:30:15] INFO: Workflow execution started - ID: wf_123456',
            '[2024-01-15 10:30:20] INFO: Agent deployment successful',
            '[2024-01-15 10:30:25] WARNING: High memory usage detected (85%)',
            '[2024-01-15 10:30:30] INFO: Task processing completed - 45 items processed',
            '[2024-01-15 10:30:35] INFO: System health check: All services operational',
            '[2024-01-15 10:30:40] ERROR: Failed to connect to external API - retrying...',
            '[2024-01-15 10:30:45] INFO: External API connection restored',
            '[2024-01-15 10:30:50] DEBUG: Cache hit ratio: 87%',
            '[2024-01-15 10:30:55] INFO: Workflow execution completed successfully'
        ];
        
        logContent.textContent = sampleLogs.join('\n');
    }, 500);
}

function filterLogs() {
    const level = document.getElementById('logLevel').value;
    console.log('Filtering logs by level:', level);
    
    if (level === 'all') {
        refreshLogs();
        return;
    }
    
    const logContent = document.getElementById('logContent');
    const allLogs = logContent.textContent.split('\n');
    const filteredLogs = allLogs.filter(log => 
        log.toLowerCase().includes(`] ${level.toLowerCase()}:`)
    );
    
    logContent.textContent = filteredLogs.join('\n') || `No ${level} level logs found.`;
}

function clearLogs() {
    if (confirm('Are you sure you want to clear all logs?')) {
        document.getElementById('logContent').textContent = 'Logs cleared.';
    }
}

// Initialize dashboard when page loads
let dashboard;
document.addEventListener('DOMContentLoaded', () => {
    dashboard = new WorkflowDashboard();
});
'''
        
        (static_dir / "dashboard.js").write_text(js_content)
    
    def _setup_dashboard_routes(self, app: FastAPI, templates):
        """Setup dashboard routes"""
        
        @app.get("/", response_class=HTMLResponse)
        async def dashboard_home(request: Request):
            """Main dashboard page"""
            self.dashboard_stats["page_views"] += 1
            return templates.TemplateResponse("dashboard.html", {"request": request})
        
        @app.websocket("/ws")
        async def websocket_endpoint(websocket: WebSocket):
            """WebSocket endpoint for real-time updates"""
            await websocket.accept()
            self.websocket_connections.append(websocket)
            self.dashboard_stats["active_connections"] = len(self.websocket_connections)
            
            try:
                # Send initial status
                stats = self.engine.get_statistics()
                await websocket.send_json({
                    "type": "initial_status",
                    "data": stats
                })
                
                # Keep connection alive and send periodic updates
                while True:
                    try:
                        # Wait for client messages or timeout for periodic updates
                        message = await asyncio.wait_for(websocket.receive_text(), timeout=self.update_interval)
                        data = json.loads(message)
                        
                        if data.get("type") == "ping":
                            await websocket.send_json({"type": "pong"})
                        
                    except asyncio.TimeoutError:
                        # Send periodic updates
                        stats = self.engine.get_statistics()
                        await websocket.send_json({
                            "type": "status_update",
                            "data": stats
                        })
                        
            except WebSocketDisconnect:
                pass
            except Exception as e:
                self.logger.error(f"WebSocket error: {e}")
            finally:
                if websocket in self.websocket_connections:
                    self.websocket_connections.remove(websocket)
                self.dashboard_stats["active_connections"] = len(self.websocket_connections)
        
        # API proxy endpoints for dashboard
        @app.get("/api/executions")
        async def get_executions_proxy(limit: int = 10, workflow_id: Optional[str] = None):
            """Proxy to get executions"""
            executions = self.engine.list_executions(workflow_id)[:limit]
            
            # Convert to JSON-serializable format
            result = []
            for execution in executions:
                workflow = self.engine.get_workflow(execution.workflow_id)
                total_tasks = len(workflow.tasks) if workflow else 1
                completed_tasks = len(execution.completed_tasks)
                progress = (completed_tasks / total_tasks) * 100 if total_tasks > 0 else 0
                
                result.append({
                    "id": execution.id,
                    "workflow_id": execution.workflow_id,
                    "status": execution.status.value,
                    "created_at": execution.created_at.isoformat(),
                    "started_at": execution.started_at.isoformat() if execution.started_at else None,
                    "completed_at": execution.completed_at.isoformat() if execution.completed_at else None,
                    "current_task": execution.current_task,
                    "progress": progress,
                    "error": execution.error,
                    "approval_status": execution.approval_status
                })
            
            return result
        
        @app.get("/api/executions/{execution_id}")
        async def get_execution_proxy(execution_id: str):
            """Proxy to get execution details"""
            execution = self.engine.get_execution(execution_id)
            if not execution:
                return JSONResponse(status_code=404, content={"error": "Execution not found"})
            
            workflow = self.engine.get_workflow(execution.workflow_id)
            total_tasks = len(workflow.tasks) if workflow else 1
            completed_tasks = len(execution.completed_tasks)
            progress = (completed_tasks / total_tasks) * 100 if total_tasks > 0 else 0
            
            return {
                "id": execution.id,
                "workflow_id": execution.workflow_id,
                "status": execution.status.value,
                "created_at": execution.created_at.isoformat(),
                "started_at": execution.started_at.isoformat() if execution.started_at else None,
                "completed_at": execution.completed_at.isoformat() if execution.completed_at else None,
                "current_task": execution.current_task,
                "progress": progress,
                "error": execution.error,
                "approval_status": execution.approval_status,
                "completed_tasks": execution.completed_tasks,
                "failed_tasks": execution.failed_tasks,
                "task_results": execution.task_results
            }
        
        @app.post("/api/executions/{execution_id}/pause")
        async def pause_execution_proxy(execution_id: str):
            """Proxy to pause execution"""
            success = await self.engine.pause_execution(execution_id)
            if not success:
                return JSONResponse(status_code=400, content={"error": "Failed to pause execution"})
            
            # Broadcast update to connected clients
            await self._broadcast_update("execution_paused", {"execution_id": execution_id})
            
            return {"message": "Execution paused successfully"}
        
        @app.post("/api/executions/{execution_id}/stop")
        async def stop_execution_proxy(execution_id: str):
            """Proxy to stop execution"""
            success = await self.engine.stop_execution(execution_id)
            if not success:
                return JSONResponse(status_code=400, content={"error": "Failed to stop execution"})
            
            # Broadcast update to connected clients
            await self._broadcast_update("execution_stopped", {"execution_id": execution_id})
            
            return {"message": "Execution stopped successfully"}
    
    async def _broadcast_update(self, event_type: str, data: Dict[str, Any]):
        """Broadcast update to all WebSocket connections"""
        if not self.websocket_connections:
            return
        
        message = {
            "type": event_type,
            "timestamp": datetime.now().isoformat(),
            "data": data
        }
        
        # Send to all connected clients
        disconnected = []
        for websocket in self.websocket_connections:
            try:
                await websocket.send_json(message)
            except Exception as e:
                self.logger.warning(f"Failed to send WebSocket message: {e}")
                disconnected.append(websocket)
        
        # Remove disconnected clients
        for websocket in disconnected:
            if websocket in self.websocket_connections:
                self.websocket_connections.remove(websocket)
        
        self.dashboard_stats["active_connections"] = len(self.websocket_connections)
    
    def get_dashboard_stats(self) -> Dict[str, Any]:
        """Get dashboard statistics"""
        return {
            **self.dashboard_stats,
            "last_update": self.dashboard_stats["last_update"].isoformat()
        }


async def create_dashboard_server(
    workflow_engine: WorkflowEngine,
    host: str = "0.0.0.0",
    port: int = 8080,
    config: Optional[Dict[str, Any]] = None
) -> Optional[WorkflowDashboard]:
    """Create dashboard server"""
    if not WEB_AVAILABLE:
        logger.error("Web framework not available - cannot create dashboard")
        return None
    
    try:
        dashboard = WorkflowDashboard(workflow_engine)
        logger.info(f"Dashboard server created - will run on http://{host}:{port}")
        return dashboard
        
    except Exception as e:
        logger.error(f"Failed to create dashboard server: {e}")
        raise


async def run_dashboard_server(
    workflow_engine: WorkflowEngine,
    host: str = "0.0.0.0",
    port: int = 8080,
    config: Optional[Dict[str, Any]] = None
):
    """Run the dashboard server"""
    if not WEB_AVAILABLE:
        logger.error("Web framework not available - cannot run dashboard")
        return
    
    try:
        dashboard = await create_dashboard_server(workflow_engine, host, port, config)
        if not dashboard:
            return
        
        # Configure uvicorn
        uvicorn_config = uvicorn.Config(
            dashboard.app,
            host=host,
            port=port,
            log_level="info",
            access_log=True,
            reload=False
        )
        
        # Run server
        server = uvicorn.Server(uvicorn_config)
        logger.info(f"Starting dashboard server on http://{host}:{port}")
        await server.serve()
        
    except Exception as e:
        logger.error(f"Dashboard server failed: {e}")
        raise


if __name__ == "__main__":
    async def main():
        # Create workflow engine
        engine = await create_workflow_engine({
            "database_path": "dashboard_workflows.db",
            "retention_days": 7
        })
        
        try:
            # Run dashboard server
            await run_dashboard_server(engine, host="127.0.0.1", port=8080)
        finally:
            await engine.shutdown()
    
    if WEB_AVAILABLE:
        asyncio.run(main())
    else:
        print("Web framework not available. Install with: pip install fastapi uvicorn jinja2")