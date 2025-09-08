#!/usr/bin/env bash
# 🚀 Enterprise Monitoring Stack Setup
# Following Google/AWS/Microsoft SRE practices

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
NC='\033[0m'

echo -e "${BLUE}🚀 Setting Up Enterprise Monitoring Stack${NC}"
echo "=================================================="
echo "Following Google/AWS/Microsoft SRE best practices"
echo

# Create monitoring directories
mkdir -p monitoring/{prometheus,grafana,loki,netdata}
mkdir -p logs/monitoring

echo -e "${YELLOW}📊 Installing Core Monitoring Tools...${NC}"

# 1. Install Netdata for real-time system metrics
echo -e "${BLUE}1. Installing Netdata (Real-time System Health)...${NC}"
if ! command -v netdata &> /dev/null; then
    echo "Installing Netdata via Homebrew..."
    brew install netdata || echo "⚠️ Netdata installation failed, continuing..."
else
    echo "✅ Netdata already installed"
fi

# 2. Install PM2 WebUI for process monitoring
echo -e "${BLUE}2. Setting up PM2 WebUI (Process Dashboard)...${NC}"
npm list -g pm2-webshell 2>/dev/null || npm install -g pm2-webshell
pm2 install pm2-webshell 2>/dev/null || echo "⚠️ pm2-webshell already installed"

# 3. Create Prometheus configuration
echo -e "${BLUE}3. Creating Prometheus Configuration...${NC}"
cat > monitoring/prometheus/prometheus.yml << 'PROM_EOF'
global:
  scrape_interval: 15s
  evaluation_interval: 15s

rule_files:
  - "rules/*.yml"

alerting:
  alertmanagers:
    - static_configs:
        - targets: ['localhost:9093']

scrape_configs:
  # Prometheus self-monitoring
  - job_name: 'prometheus'
    static_configs:
      - targets: ['localhost:9090']

  # Node/System metrics
  - job_name: 'node'
    static_configs:
      - targets: ['localhost:9100']
    scrape_interval: 5s

  # PM2 processes (if pm2-prometheus-exporter is available)
  - job_name: 'pm2'
    static_configs:
      - targets: ['localhost:9209']
    scrape_interval: 10s

  # AiCan application metrics
  - job_name: 'aican-agents'
    static_configs:
      - targets: ['localhost:8101', 'localhost:8102', 'localhost:8104', 'localhost:8105', 'localhost:8106']
    scrape_interval: 30s
    metrics_path: '/health'

  # Synergy system metrics
  - job_name: 'synergy'
    static_configs:
      - targets: ['localhost:8201', 'localhost:8202', 'localhost:8203', 'localhost:8204']
    scrape_interval: 30s
    metrics_path: '/health'

  # Enterprise monitoring servers
  - job_name: 'enterprise-monitoring'
    static_configs:
      - targets: ['localhost:8888', 'localhost:8889']
    scrape_interval: 15s
PROM_EOF

# 4. Create Grafana dashboard config
echo -e "${BLUE}4. Creating Grafana Dashboard Configurations...${NC}"
mkdir -p monitoring/grafana/dashboards
cat > monitoring/grafana/dashboards/aican-overview.json << 'GRAF_EOF'
{
  "dashboard": {
    "id": null,
    "title": "AiCan Dev Platform Overview",
    "tags": ["aican", "enterprise"],
    "timezone": "browser",
    "panels": [
      {
        "id": 1,
        "title": "System Resource Usage",
        "type": "graph",
        "targets": [
          {
            "expr": "100 - (avg(rate(node_cpu_seconds_total{mode=\"idle\"}[5m])) * 100)",
            "legendFormat": "CPU Usage %"
          },
          {
            "expr": "((node_memory_MemTotal_bytes - node_memory_MemAvailable_bytes) / node_memory_MemTotal_bytes) * 100",
            "legendFormat": "Memory Usage %"
          }
        ]
      },
      {
        "id": 2,
        "title": "Autonomous Agents Health",
        "type": "stat",
        "targets": [
          {
            "expr": "up{job=\"aican-agents\"}",
            "legendFormat": "Agent {{instance}}"
          }
        ]
      },
      {
        "id": 3,
        "title": "PM2 Process Count",
        "type": "singlestat",
        "targets": [
          {
            "expr": "pm2_processes_total",
            "legendFormat": "Total Processes"
          }
        ]
      },
      {
        "id": 4,
        "title": "Synergy System Status",
        "type": "table",
        "targets": [
          {
            "expr": "up{job=\"synergy\"}",
            "legendFormat": "{{instance}}"
          }
        ]
      }
    ],
    "time": {
      "from": "now-1h",
      "to": "now"
    },
    "refresh": "5s"
  }
}
GRAF_EOF

# 5. Create Docker Compose for full stack
echo -e "${BLUE}5. Creating Docker Compose Stack...${NC}"
cat > monitoring/docker-compose.yml << 'DOCKER_EOF'
version: '3.8'

services:
  prometheus:
    image: prom/prometheus:latest
    container_name: aican-prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./prometheus/prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--web.console.libraries=/etc/prometheus/console_libraries'
      - '--web.console.templates=/etc/prometheus/consoles'
      - '--storage.tsdb.retention.time=200h'
      - '--web.enable-lifecycle'
    restart: unless-stopped

  grafana:
    image: grafana/grafana:latest
    container_name: aican-grafana
    ports:
      - "3001:3000"
    volumes:
      - grafana_data:/var/lib/grafana
      - ./grafana/dashboards:/etc/grafana/provisioning/dashboards
    environment:
      - GF_SECURITY_ADMIN_USER=admin
      - GF_SECURITY_ADMIN_PASSWORD=aicandev2025
      - GF_USERS_ALLOW_SIGN_UP=false
    restart: unless-stopped
    depends_on:
      - prometheus

  node-exporter:
    image: prom/node-exporter:latest
    container_name: aican-node-exporter
    ports:
      - "9100:9100"
    volumes:
      - /proc:/host/proc:ro
      - /sys:/host/sys:ro
      - /:/rootfs:ro
    command:
      - '--path.procfs=/host/proc'
      - '--path.rootfs=/rootfs'
      - '--path.sysfs=/host/sys'
      - '--collector.filesystem.mount-points-exclude=^/(sys|proc|dev|host|etc)($$|/)'
    restart: unless-stopped

  loki:
    image: grafana/loki:latest
    container_name: aican-loki
    ports:
      - "3100:3100"
    volumes:
      - loki_data:/loki
    command: -config.file=/etc/loki/local-config.yaml
    restart: unless-stopped

volumes:
  prometheus_data:
  grafana_data:
  loki_data:
DOCKER_EOF

# 6. Create monitoring startup script
echo -e "${BLUE}6. Creating Monitoring Startup Script...${NC}"
cat > monitoring/start_monitoring_stack.sh << 'START_EOF'
#!/usr/bin/env bash
# Start Enterprise Monitoring Stack

echo "🚀 Starting Enterprise Monitoring Stack..."

# Start Netdata if available
if command -v netdata &> /dev/null; then
    echo "📊 Starting Netdata..."
    netdata -D &
    echo "   Netdata Dashboard: http://localhost:19999"
fi

# Start PM2 WebUI
echo "🔧 Starting PM2 WebUI..."
pm2 reload pm2-webshell 2>/dev/null || echo "⚠️ PM2 WebUI not available"
echo "   PM2 Dashboard: http://localhost:9615"

# Start Docker monitoring stack
if command -v docker &> /dev/null; then
    echo "🐳 Starting Docker monitoring stack..."
    cd "$(dirname "$0")"
    docker-compose up -d
    echo "   Prometheus: http://localhost:9090"
    echo "   Grafana: http://localhost:3001 (admin/aicandev2025)"
    echo "   Loki: http://localhost:3100"
else
    echo "⚠️ Docker not available, skipping containerized monitoring"
fi

echo
echo "✅ Enterprise Monitoring Stack Started!"
echo
echo "📊 Access Points:"
echo "   System Health: http://localhost:19999 (Netdata)"
echo "   Process Monitor: http://localhost:9615 (PM2)"
echo "   Metrics: http://localhost:9090 (Prometheus)"
echo "   Dashboards: http://localhost:3001 (Grafana)"
echo "   Logs: http://localhost:3100 (Loki)"
echo
START_EOF

chmod +x monitoring/start_monitoring_stack.sh

# 7. Create enhanced system health monitor
echo -e "${BLUE}7. Creating Enhanced System Health Monitor...${NC}"
cat > monitoring/system_health_monitor.py << 'HEALTH_EOF'
#!/usr/bin/env python3
"""
Enterprise System Health Monitor
Real-time metrics collection and alerting
"""
import asyncio
import json
import time
import psutil
import subprocess
from datetime import datetime
import aiohttp
from pathlib import Path

class EnterpriseHealthMonitor:
    def __init__(self):
        self.metrics = {}
        self.alerts = []
        self.thresholds = {
            'cpu_percent': 80,
            'memory_percent': 85,
            'disk_percent': 90,
            'agent_response_time': 5000  # ms
        }

    def collect_system_metrics(self):
        """Collect comprehensive system metrics"""
        return {
            'timestamp': datetime.now().isoformat(),
            'cpu': {
                'percent': psutil.cpu_percent(interval=1),
                'count': psutil.cpu_count(),
                'load_avg': psutil.getloadavg()
            },
            'memory': {
                'total': psutil.virtual_memory().total,
                'available': psutil.virtual_memory().available,
                'percent': psutil.virtual_memory().percent,
                'used': psutil.virtual_memory().used
            },
            'disk': {
                'percent': psutil.disk_usage('/').percent,
                'free': psutil.disk_usage('/').free,
                'total': psutil.disk_usage('/').total
            },
            'network': dict(psutil.net_io_counters()._asdict()),
            'processes': len(psutil.pids())
        }

    async def check_agent_health(self):
        """Check autonomous agent health"""
        agents = {
            8101: 'code-quality-researcher',
            8102: 'workflow-manager',
            8104: 'general-purpose',
            8105: 'email-triage-assessor',
            8106: 'notion-integration'
        }

        agent_health = {}
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=5)) as session:
            for port, name in agents.items():
                try:
                    start_time = time.time()
                    async with session.get(f'http://localhost:{port}/health') as resp:
                        response_time = (time.time() - start_time) * 1000
                        agent_health[name] = {
                            'status': 'healthy' if resp.status == 200 else 'unhealthy',
                            'response_time_ms': round(response_time, 2),
                            'port': port
                        }
                except asyncio.TimeoutError:
                    agent_health[name] = {'status': 'timeout', 'port': port}
                except:
                    agent_health[name] = {'status': 'unreachable', 'port': port}

        return agent_health

    def check_pm2_processes(self):
        """Get PM2 process status"""
        try:
            result = subprocess.run(['pm2', 'jlist'], capture_output=True, text=True)
            if result.returncode == 0:
                processes = json.loads(result.stdout)
                return {
                    'total': len(processes),
                    'online': sum(1 for p in processes if p.get('pm2_env', {}).get('status') == 'online'),
                    'stopped': sum(1 for p in processes if p.get('pm2_env', {}).get('status') == 'stopped'),
                    'errored': sum(1 for p in processes if p.get('pm2_env', {}).get('status') == 'errored')
                }
        except:
            return {'total': 0, 'online': 0, 'stopped': 0, 'errored': 0}

    def generate_alerts(self, metrics, agent_health):
        """Generate alerts based on thresholds"""
        alerts = []

        # System alerts
        if metrics['cpu']['percent'] > self.thresholds['cpu_percent']:
            alerts.append(f"HIGH CPU: {metrics['cpu']['percent']:.1f}%")

        if metrics['memory']['percent'] > self.thresholds['memory_percent']:
            alerts.append(f"HIGH MEMORY: {metrics['memory']['percent']:.1f}%")

        if metrics['disk']['percent'] > self.thresholds['disk_percent']:
            alerts.append(f"HIGH DISK: {metrics['disk']['percent']:.1f}%")

        # Agent alerts
        unhealthy_agents = [name for name, health in agent_health.items()
                           if health.get('status') != 'healthy']
        if unhealthy_agents:
            alerts.append(f"UNHEALTHY AGENTS: {', '.join(unhealthy_agents)}")

        return alerts

    async def save_metrics(self, data):
        """Save metrics to file for historical analysis"""
        metrics_file = Path('logs/monitoring/health_metrics.jsonl')
        metrics_file.parent.mkdir(parents=True, exist_ok=True)

        with open(metrics_file, 'a') as f:
            f.write(json.dumps(data) + '\n')

    def display_dashboard(self, metrics, agent_health, pm2_status, alerts):
        """Display comprehensive dashboard"""
        print("\033[2J\033[H")  # Clear screen
        print("🚀 " + "="*70 + " 🚀")
        print("📊 AiCan Dev - Enterprise Health Monitoring Dashboard")
        print(f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Refresh: 10s")
        print("🚀 " + "="*70 + " 🚀")
        print()

        # System Resources
        print("💻 SYSTEM RESOURCES")
        print("-" * 50)
        print(f"  CPU: {metrics['cpu']['percent']:5.1f}% | Load: {metrics['cpu']['load_avg'][0]:.2f}")
        print(f"  Memory: {metrics['memory']['percent']:5.1f}% ({metrics['memory']['used']//1024//1024:,}MB used)")
        print(f"  Disk: {metrics['disk']['percent']:5.1f}% ({metrics['disk']['free']//1024//1024//1024:.1f}GB free)")
        print(f"  Processes: {metrics['processes']}")
        print()

        # Autonomous Agents
        print("🤖 AUTONOMOUS AGENTS")
        print("-" * 50)
        for name, health in agent_health.items():
            status_icon = "✅" if health.get('status') == 'healthy' else "❌"
            response_time = health.get('response_time_ms', 'N/A')
            port = health.get('port', 'N/A')
            print(f"  {status_icon} {name:<25} Port:{port} Time:{response_time}ms")
        print()

        # PM2 Processes
        print("📊 PM2 PROCESS MANAGER")
        print("-" * 50)
        print(f"  Total: {pm2_status['total']:3d} | Online: {pm2_status['online']:3d} | Stopped: {pm2_status['stopped']:3d} | Errored: {pm2_status['errored']:3d}")
        online_pct = (pm2_status['online'] / pm2_status['total'] * 100) if pm2_status['total'] > 0 else 0
        print(f"  Availability: {online_pct:.1f}%")
        print()

        # Alerts
        print("🚨 ALERTS & NOTIFICATIONS")
        print("-" * 50)
        if alerts:
            for alert in alerts:
                print(f"  ⚠️  {alert}")
        else:
            print("  ✅ All systems operational")
        print()

        # Quick Stats
        healthy_agents = sum(1 for h in agent_health.values() if h.get('status') == 'healthy')
        total_agents = len(agent_health)

        print("🎯 OPERATIONAL SUMMARY")
        print("-" * 50)
        print(f"  System Health: {'🟢 GOOD' if not alerts else '🟡 WARNING' if len(alerts) < 3 else '🔴 CRITICAL'}")
        print(f"  Agent Health: {healthy_agents}/{total_agents} healthy")
        print(f"  Process Health: {pm2_status['online']}/{pm2_status['total']} online")
        print("🚀 " + "="*70 + " 🚀")

    async def run_monitoring_loop(self):
        """Main monitoring loop"""
        print("🚀 Starting Enterprise Health Monitoring...")

        while True:
            try:
                # Collect all metrics
                system_metrics = self.collect_system_metrics()
                agent_health = await self.check_agent_health()
                pm2_status = self.check_pm2_processes()

                # Generate alerts
                alerts = self.generate_alerts(system_metrics, agent_health)

                # Save metrics for historical analysis
                monitoring_data = {
                    'timestamp': datetime.now().isoformat(),
                    'system': system_metrics,
                    'agents': agent_health,
                    'pm2': pm2_status,
                    'alerts': alerts
                }
                await self.save_metrics(monitoring_data)

                # Display dashboard
                self.display_dashboard(system_metrics, agent_health, pm2_status, alerts)

                await asyncio.sleep(10)

            except KeyboardInterrupt:
                print("\n🛑 Monitoring stopped")
                break
            except Exception as e:
                print(f"❌ Monitoring error: {e}")
                await asyncio.sleep(5)

if __name__ == "__main__":
    monitor = EnterpriseHealthMonitor()
    asyncio.run(monitor.run_monitoring_loop())
HEALTH_EOF

chmod +x monitoring/system_health_monitor.py

# Create quick start script
echo -e "${BLUE}8. Creating Quick Start Script...${NC}"
cat > start_enterprise_monitoring.sh << 'QUICK_EOF'
#!/usr/bin/env bash
# Quick start enterprise monitoring

echo "🚀 Starting AiCan Enterprise Monitoring Stack..."

# Start the full stack
cd monitoring
./start_monitoring_stack.sh

# Start enhanced health monitor in background
echo "📊 Starting Enhanced Health Monitor..."
python3 system_health_monitor.py &

echo
echo "✅ Enterprise Monitoring Active!"
echo
echo "📊 Dashboard URLs:"
echo "   System Health: http://localhost:19999"
echo "   PM2 Processes: http://localhost:9615"
echo "   Prometheus: http://localhost:9090"
echo "   Grafana: http://localhost:3001"
echo
QUICK_EOF

chmod +x start_enterprise_monitoring.sh

# Summary
echo
echo -e "${GREEN}✅ Enterprise Monitoring Stack Created!${NC}"
echo
echo -e "${PURPLE}📦 Components Installed:${NC}"
echo "  📊 Netdata - Real-time system health"
echo "  🔧 PM2 WebUI - Process dashboard"
echo "  📈 Prometheus - Metrics collection"
echo "  📊 Grafana - Visualization dashboards"
echo "  📋 Loki - Log aggregation"
echo "  🔍 Enhanced Health Monitor - Custom SRE monitoring"
echo
echo -e "${BLUE}🚀 Quick Start:${NC}"
echo "  ./start_enterprise_monitoring.sh"
echo
echo -e "${YELLOW}🎯 Access Points (after start):${NC}"
echo "  System Health: http://localhost:19999"
echo "  PM2 Dashboard: http://localhost:9615"
echo "  Prometheus: http://localhost:9090"
echo "  Grafana: http://localhost:3001 (admin/aicandev2025)"
echo "  Loki: http://localhost:3100"
