#!/usr/bin/env bash
# Enterprise monitoring dashboard (Grafana/DataDog pattern)
set -euo pipefail
source "$(dirname "$0")/../lib/utils.sh"

# Configuration
DASHBOARD_PORT="${DASHBOARD_PORT:-9004}"
METRICS_DIR="${METRICS_DIR:-/tmp/metrics}"
DASHBOARD_DIR="${DASHBOARD_DIR:-/tmp/dashboard}"
REFRESH_INTERVAL="${REFRESH_INTERVAL:-30}" # seconds
RETENTION_DAYS="${RETENTION_DAYS:-30}"

# Business metrics configuration
BUSINESS_METRICS=(
  "flight_searches_per_minute"
  "booking_conversion_rate"
  "user_satisfaction_score"
  "revenue_per_user"
  "search_to_book_time"
)

# Technical metrics configuration
TECHNICAL_METRICS=(
  "response_time_p95"
  "error_rate"
  "throughput_rps"
  "cpu_utilization"
  "memory_utilization"
  "active_connections"
)

# Initialize dashboard
init_dashboard() {
  log_info "📈 Initializing enterprise dashboard..."
  
  mkdir -p "$METRICS_DIR" "$DASHBOARD_DIR"
  
  # Create dashboard HTML
  cat > "$DASHBOARD_DIR/index.html" <<'EOF'
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AiCan Fly - Enterprise Dashboard</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #f5f7fa;
            color: #333;
        }
        
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 1rem 2rem;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        
        .header h1 {
            margin: 0;
            font-size: 2rem;
        }
        
        .status-bar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-top: 1rem;
            font-size: 0.9rem;
        }
        
        .dashboard {
            padding: 2rem;
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
            gap: 2rem;
        }
        
        .card {
            background: white;
            border-radius: 10px;
            padding: 1.5rem;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            transition: transform 0.2s;
        }
        
        .card:hover {
            transform: translateY(-2px);
        }
        
        .card h3 {
            color: #2d3748;
            margin-bottom: 1rem;
            font-size: 1.2rem;
        }
        
        .metric-grid {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 1rem;
            margin-bottom: 2rem;
        }
        
        .metric {
            text-align: center;
            padding: 1rem;
            border-radius: 8px;
        }
        
        .metric-primary {
            background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
            color: white;
        }
        
        .metric-success {
            background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
            color: white;
        }
        
        .metric-warning {
            background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
            color: white;
        }
        
        .metric-danger {
            background: linear-gradient(135deg, #ff6b6b 0%, #ee5a52 100%);
            color: white;
        }
        
        .metric-value {
            font-size: 2rem;
            font-weight: bold;
            margin-bottom: 0.5rem;
        }
        
        .metric-label {
            font-size: 0.9rem;
            opacity: 0.9;
        }
        
        .chart-container {
            position: relative;
            height: 300px;
            margin-top: 1rem;
        }
        
        .alert {
            padding: 1rem;
            margin: 1rem 0;
            border-radius: 6px;
            border-left: 4px solid;
        }
        
        .alert-info {
            background: #e3f2fd;
            border-color: #2196f3;
            color: #0d47a1;
        }
        
        .alert-warning {
            background: #fff3e0;
            border-color: #ff9800;
            color: #e65100;
        }
        
        .alert-error {
            background: #ffebee;
            border-color: #f44336;
            color: #c62828;
        }
    </style>
</head>
<body>
    <header class="header">
        <h1>🚀 AiCan Fly - Enterprise Dashboard</h1>
        <div class="status-bar">
            <div>
                <span id="status-indicator">🟢</span>
                <span id="status-text">System Operational</span>
            </div>
            <div>
                Last Updated: <span id="last-updated">--</span>
            </div>
        </div>
    </header>
    
    <div class="dashboard">
        <!-- Golden Signals -->
        <div class="card">
            <h3>📈 Golden Signals</h3>
            <div class="metric-grid">
                <div class="metric metric-primary">
                    <div class="metric-value" id="latency-p95">--</div>
                    <div class="metric-label">Latency P95 (ms)</div>
                </div>
                <div class="metric metric-success">
                    <div class="metric-value" id="throughput">--</div>
                    <div class="metric-label">Throughput (RPS)</div>
                </div>
                <div class="metric metric-warning">
                    <div class="metric-value" id="error-rate">--</div>
                    <div class="metric-label">Error Rate (%)</div>
                </div>
                <div class="metric metric-danger">
                    <div class="metric-value" id="saturation">--</div>
                    <div class="metric-label">CPU Usage (%)</div>
                </div>
            </div>
            <div class="chart-container">
                <canvas id="latencyChart"></canvas>
            </div>
        </div>
        
        <!-- Business Metrics -->
        <div class="card">
            <h3>💼 Business Metrics</h3>
            <div class="metric-grid">
                <div class="metric metric-primary">
                    <div class="metric-value" id="searches-per-minute">--</div>
                    <div class="metric-label">Searches/Min</div>
                </div>
                <div class="metric metric-success">
                    <div class="metric-value" id="conversion-rate">--</div>
                    <div class="metric-label">Conversion Rate (%)</div>
                </div>
                <div class="metric metric-warning">
                    <div class="metric-value" id="avg-search-time">--</div>
                    <div class="metric-label">Avg Search Time (s)</div>
                </div>
                <div class="metric metric-danger">
                    <div class="metric-value" id="user-satisfaction">--</div>
                    <div class="metric-label">Satisfaction Score</div>
                </div>
            </div>
            <div class="chart-container">
                <canvas id="businessChart"></canvas>
            </div>
        </div>
        
        <!-- System Health -->
        <div class="card">
            <h3>❤️ System Health</h3>
            <div id="health-alerts"></div>
            <div class="chart-container">
                <canvas id="healthChart"></canvas>
            </div>
        </div>
        
        <!-- Recent Deployments -->
        <div class="card">
            <h3>🚀 Recent Deployments</h3>
            <div id="deployment-timeline"></div>
        </div>
    </div>
    
    <script>
        // Dashboard state
        let charts = {};
        let lastUpdate = new Date();
        
        // Initialize charts
        function initCharts() {
            // Latency chart
            const latencyCtx = document.getElementById('latencyChart').getContext('2d');
            charts.latency = new Chart(latencyCtx, {
                type: 'line',
                data: {
                    labels: [],
                    datasets: [{
                        label: 'P95 Latency (ms)',
                        data: [],
                        borderColor: '#4facfe',
                        backgroundColor: 'rgba(79, 172, 254, 0.1)',
                        tension: 0.4
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {
                        y: {
                            beginAtZero: true
                        }
                    }
                }
            });
            
            // Business metrics chart
            const businessCtx = document.getElementById('businessChart').getContext('2d');
            charts.business = new Chart(businessCtx, {
                type: 'bar',
                data: {
                    labels: ['Searches', 'Bookings', 'Revenue'],
                    datasets: [{
                        label: 'Business Metrics',
                        data: [0, 0, 0],
                        backgroundColor: [
                            'rgba(67, 233, 123, 0.8)',
                            'rgba(56, 249, 215, 0.8)',
                            'rgba(79, 172, 254, 0.8)'
                        ]
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false
                }
            });
            
            // Health chart
            const healthCtx = document.getElementById('healthChart').getContext('2d');
            charts.health = new Chart(healthCtx, {
                type: 'doughnut',
                data: {
                    labels: ['Healthy', 'Warning', 'Critical'],
                    datasets: [{
                        data: [90, 8, 2],
                        backgroundColor: [
                            '#43e97b',
                            '#fee140',
                            '#ff6b6b'
                        ]
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false
                }
            });
        }
        
        // Update metrics
        function updateMetrics() {
            fetch('/api/metrics')
                .then(response => response.json())
                .then(data => {
                    // Update golden signals
                    document.getElementById('latency-p95').textContent = data.latency?.p95 || '--';
                    document.getElementById('throughput').textContent = data.traffic?.requests_per_second || '--';
                    document.getElementById('error-rate').textContent = (data.errors?.error_rate || 0).toFixed(1);
                    document.getElementById('saturation').textContent = (data.saturation?.cpu_usage || 0).toFixed(1);
                    
                    // Update business metrics
                    document.getElementById('searches-per-minute').textContent = data.business?.searches_per_minute || '--';
                    document.getElementById('conversion-rate').textContent = (data.business?.conversion_rate || 0).toFixed(1);
                    document.getElementById('avg-search-time').textContent = (data.business?.avg_search_time || 0).toFixed(1);
                    document.getElementById('user-satisfaction').textContent = (data.business?.satisfaction_score || 0).toFixed(1);
                    
                    // Update charts
                    updateCharts(data);
                    
                    // Update status
                    updateSystemStatus(data);
                    
                    lastUpdate = new Date();
                    document.getElementById('last-updated').textContent = lastUpdate.toLocaleTimeString();
                })
                .catch(error => {
                    console.error('Failed to update metrics:', error);
                    document.getElementById('status-indicator').textContent = '🔴';
                    document.getElementById('status-text').textContent = 'Connection Error';
                });
        }
        
        // Update charts with new data
        function updateCharts(data) {
            const now = new Date().toLocaleTimeString();
            
            // Update latency chart
            if (charts.latency && data.latency) {
                charts.latency.data.labels.push(now);
                charts.latency.data.datasets[0].data.push(data.latency.p95);
                
                // Keep last 20 data points
                if (charts.latency.data.labels.length > 20) {
                    charts.latency.data.labels.shift();
                    charts.latency.data.datasets[0].data.shift();
                }
                
                charts.latency.update('none');
            }
            
            // Update business chart
            if (charts.business && data.business) {
                charts.business.data.datasets[0].data = [
                    data.business.searches_per_minute || 0,
                    data.business.bookings_per_minute || 0,
                    data.business.revenue_per_minute || 0
                ];
                charts.business.update('none');
            }
        }
        
        // Update system status
        function updateSystemStatus(data) {
            let status = 'operational';
            let statusText = 'System Operational';
            let statusIcon = '🟢';
            
            // Check for issues
            if (data.errors?.error_rate > 5) {
                status = 'degraded';
                statusText = 'Degraded Performance';
                statusIcon = '🟡';
            }
            
            if (data.saturation?.cpu_usage > 80 || data.latency?.p95 > 2000) {
                status = 'outage';
                statusText = 'Service Disruption';
                statusIcon = '🔴';
            }
            
            document.getElementById('status-indicator').textContent = statusIcon;
            document.getElementById('status-text').textContent = statusText;
            
            // Update health alerts
            updateHealthAlerts(data);
        }
        
        // Update health alerts
        function updateHealthAlerts(data) {
            const alertsContainer = document.getElementById('health-alerts');
            let alerts = [];
            
            if (data.latency?.p95 > 1000) {
                alerts.push({
                    type: 'warning',
                    message: `High latency detected: ${data.latency.p95}ms (threshold: 1000ms)`
                });
            }
            
            if (data.errors?.error_rate > 1) {
                alerts.push({
                    type: 'error',
                    message: `Elevated error rate: ${data.errors.error_rate}% (threshold: 1%)`
                });
            }
            
            if (data.saturation?.cpu_usage > 70) {
                alerts.push({
                    type: 'warning',
                    message: `High CPU usage: ${data.saturation.cpu_usage}% (threshold: 70%)`
                });
            }
            
            alertsContainer.innerHTML = alerts.map(alert => 
                `<div class="alert alert-${alert.type}">${alert.message}</div>`
            ).join('');
        }
        
        // Initialize dashboard
        document.addEventListener('DOMContentLoaded', function() {
            initCharts();
            updateMetrics();
            
            // Update every 30 seconds
            setInterval(updateMetrics, 30000);
        });
    </script>
</body>
</html>
EOF
}

# Start metrics collection
start_metrics_collection() {
  log_info "📈 Starting metrics collection..."
  
  while true; do
    collect_golden_signals
    collect_business_metrics
    collect_system_health
    
    sleep "$REFRESH_INTERVAL"
  done &
  
  echo $! > "$METRICS_DIR/collector.pid"
  log_success "✅ Metrics collection started (PID: $(cat "$METRICS_DIR/collector.pid"))"
}

# Collect golden signals
collect_golden_signals() {
  local timestamp
  timestamp=$(date -Iseconds)
  
  # Use existing golden signals script
  if bash scripts/observability/golden_signals.sh > /dev/null 2>&1; then
    if [[ -f /tmp/golden_signals.json ]]; then
      cp /tmp/golden_signals.json "$METRICS_DIR/golden_signals_latest.json"
    fi
  fi
}

# Collect business metrics
collect_business_metrics() {
  local searches_per_minute=0
  local conversion_rate=0
  local avg_search_time=0
  local satisfaction_score=0
  
  # Mock business metrics (integrate with actual analytics)
  searches_per_minute=$((RANDOM % 100 + 50))
  conversion_rate=$(echo "scale=1; $RANDOM / 327.68" | bc)
  avg_search_time=$(echo "scale=1; $RANDOM / 1000 + 0.5" | bc)
  satisfaction_score=$(echo "scale=1; $RANDOM / 200 + 4.0" | bc)
  
  cat > "$METRICS_DIR/business_metrics_latest.json" <<EOF
{
  "timestamp": "$(date -Iseconds)",
  "searches_per_minute": $searches_per_minute,
  "conversion_rate": $conversion_rate,
  "avg_search_time": $avg_search_time,
  "satisfaction_score": $satisfaction_score,
  "bookings_per_minute": $((searches_per_minute * conversion_rate / 100)),
  "revenue_per_minute": $((searches_per_minute * conversion_rate * 150 / 100))
}
EOF
}

# Collect system health
collect_system_health() {
  local cpu_usage
  local memory_usage
  local disk_usage
  local active_connections
  
  cpu_usage=$(top -l 1 -n 0 | awk '/CPU usage/ {print $3}' | sed 's/%//' || echo "0")
  memory_usage=$(vm_stat | awk '/Pages free:/ {free=$3} /Pages active:/ {active=$3} /Pages inactive:/ {inactive=$3} END {printf "%.1f", (active+inactive)/(free+active+inactive)*100}' || echo "0")
  disk_usage=$(df -h . | awk 'NR==2 {print $5}' | sed 's/%//' || echo "0")
  active_connections=$(netstat -an | grep ESTABLISHED | wc -l || echo "0")
  
  cat > "$METRICS_DIR/system_health_latest.json" <<EOF
{
  "timestamp": "$(date -Iseconds)",
  "cpu_usage": $cpu_usage,
  "memory_usage": $memory_usage,
  "disk_usage": $disk_usage,
  "active_connections": $active_connections
}
EOF
}

# Start dashboard web server
start_dashboard_server() {
  log_info "🌍 Starting dashboard web server on port $DASHBOARD_PORT..."
  
  # Simple HTTP server using Node.js or Python
  if command_exists node; then
    start_node_server
  elif command_exists python3; then
    start_python_server
  else
    log_error "No web server available (need Node.js or Python)"
    return 1
  fi
}

# Start Node.js server
start_node_server() {
  cat > "$DASHBOARD_DIR/server.js" <<'EOF'
const http = require('http');
const fs = require('fs');
const path = require('path');

const PORT = process.env.DASHBOARD_PORT || 9004;
const DASHBOARD_DIR = process.env.DASHBOARD_DIR || '/tmp/dashboard';
const METRICS_DIR = process.env.METRICS_DIR || '/tmp/metrics';

const server = http.createServer((req, res) => {
  if (req.url === '/') {
    // Serve dashboard HTML
    const htmlPath = path.join(DASHBOARD_DIR, 'index.html');
    if (fs.existsSync(htmlPath)) {
      res.writeHead(200, {'Content-Type': 'text/html'});
      fs.createReadStream(htmlPath).pipe(res);
    } else {
      res.writeHead(404, {'Content-Type': 'text/plain'});
      res.end('Dashboard not found');
    }
  } else if (req.url === '/api/metrics') {
    // Serve combined metrics
    const metrics = {};
    
    try {
      // Load golden signals
      const goldenPath = path.join(METRICS_DIR, 'golden_signals_latest.json');
      if (fs.existsSync(goldenPath)) {
        const goldenData = JSON.parse(fs.readFileSync(goldenPath, 'utf8'));
        Object.assign(metrics, goldenData);
      }
      
      // Load business metrics
      const businessPath = path.join(METRICS_DIR, 'business_metrics_latest.json');
      if (fs.existsSync(businessPath)) {
        const businessData = JSON.parse(fs.readFileSync(businessPath, 'utf8'));
        metrics.business = businessData;
      }
      
      // Load system health
      const healthPath = path.join(METRICS_DIR, 'system_health_latest.json');
      if (fs.existsSync(healthPath)) {
        const healthData = JSON.parse(fs.readFileSync(healthPath, 'utf8'));
        metrics.system = healthData;
      }
      
      res.writeHead(200, {
        'Content-Type': 'application/json',
        'Access-Control-Allow-Origin': '*'
      });
      res.end(JSON.stringify(metrics));
    } catch (error) {
      res.writeHead(500, {'Content-Type': 'application/json'});
      res.end(JSON.stringify({error: error.message}));
    }
  } else {
    res.writeHead(404, {'Content-Type': 'text/plain'});
    res.end('Not found');
  }
});

server.listen(PORT, () => {
  console.log(`\u{1f680} Dashboard server running on http://localhost:${PORT}`);
});
EOF

  cd "$DASHBOARD_DIR"
  DASHBOARD_PORT="$DASHBOARD_PORT" DASHBOARD_DIR="$DASHBOARD_DIR" METRICS_DIR="$METRICS_DIR" \
    node server.js &
  echo $! > "$DASHBOARD_DIR/server.pid"
  
  log_success "✅ Dashboard server started (PID: $(cat "$DASHBOARD_DIR/server.pid"))"
}

# Start Python server
start_python_server() {
  cd "$DASHBOARD_DIR"
  python3 -m http.server "$DASHBOARD_PORT" &
  echo $! > "$DASHBOARD_DIR/server.pid"
  
  log_success "✅ Dashboard server started (PID: $(cat "$DASHBOARD_DIR/server.pid"))"
}

# Stop dashboard services
stop_dashboard() {
  log_info "🛑 Stopping dashboard services..."
  
  # Stop metrics collector
  if [[ -f "$METRICS_DIR/collector.pid" ]]; then
    local collector_pid
    collector_pid=$(cat "$METRICS_DIR/collector.pid")
    kill "$collector_pid" 2>/dev/null || true
    rm -f "$METRICS_DIR/collector.pid"
    log_info "Stopped metrics collector (PID: $collector_pid)"
  fi
  
  # Stop web server
  if [[ -f "$DASHBOARD_DIR/server.pid" ]]; then
    local server_pid
    server_pid=$(cat "$DASHBOARD_DIR/server.pid")
    kill "$server_pid" 2>/dev/null || true
    rm -f "$DASHBOARD_DIR/server.pid"
    log_info "Stopped web server (PID: $server_pid)"
  fi
  
  log_success "✅ Dashboard services stopped"
}

# Main execution
main() {
  local action="${1:-start}"
  
  case "$action" in
    "start")
      log_info "🚀 Starting enterprise dashboard..."
      
      # Initialize dashboard
      init_dashboard
      
      # Start services
      start_metrics_collection
      start_dashboard_server
      
      # Wait for services to start
      sleep 5
      
      log_success "✅ Enterprise dashboard started"
      log_info "🌍 Dashboard URL: http://localhost:$DASHBOARD_PORT"
      log_info "📋 Metrics API: http://localhost:$DASHBOARD_PORT/api/metrics"
      
      # Keep script running
      if [[ "${DAEMON_MODE:-false}" == "true" ]]; then
        log_info "📏 Running in daemon mode..."
        while true; do
          sleep 60
          # Health check
          if ! curl -sf "http://localhost:$DASHBOARD_PORT" > /dev/null; then
            log_warn "Dashboard health check failed, restarting..."
            stop_dashboard
            start_dashboard_server
          fi
        done
      else
        log_info "Press Ctrl+C to stop the dashboard"
        trap stop_dashboard EXIT INT TERM
        wait
      fi
      ;;
      
    "stop")
      stop_dashboard
      ;;
      
    "restart")
      stop_dashboard
      sleep 2
      main "start"
      ;;
      
    "status")
      log_info "📈 Dashboard Status:"
      
      if [[ -f "$METRICS_DIR/collector.pid" ]] && kill -0 "$(cat "$METRICS_DIR/collector.pid")" 2>/dev/null; then
        log_success "  ✅ Metrics collector: Running"
      else
        log_error "  ❌ Metrics collector: Stopped"
      fi
      
      if [[ -f "$DASHBOARD_DIR/server.pid" ]] && kill -0 "$(cat "$DASHBOARD_DIR/server.pid")" 2>/dev/null; then
        log_success "  ✅ Web server: Running (http://localhost:$DASHBOARD_PORT)"
      else
        log_error "  ❌ Web server: Stopped"
      fi
      ;;
      
    *)
      log_error "Usage: $0 {start|stop|restart|status}"
      exit 1
      ;;
  esac
}

if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
  main "$@"
fi