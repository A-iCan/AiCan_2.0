#!/usr/bin/env python3
"""
AiCan 2.0 Complete System Deployment Script
Deploys all components with Tu Agent supervision and monitoring
"""

import os
import sys
import subprocess
import json
import logging
import asyncio
from pathlib import Path
from datetime import datetime
import shutil

# Configure logging
log_dir = Path(__file__).parent / "logs" / "deployment"
log_dir.mkdir(parents=True, exist_ok=True)
log_file = log_dir / f"deployment_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


class AiCanSystemDeployer:
    """Orchestrates the complete AiCan system deployment"""
    
    def __init__(self, base_path: str):
        self.base_path = Path(base_path)
        self.logs_dir = self.base_path / "logs"
        self.configs_dir = self.base_path / "config"
        self.deployment_dir = self.base_path / "deployment"
        self.systemd_dir = Path("/etc/systemd/system") if sys.platform == "linux" else None
        
        # Deployment state
        self.deployment_status = {
            "timestamp": datetime.now().isoformat(),
            "components": {},
            "errors": []
        }
    
    def create_directories(self):
        """Create necessary directories"""
        directories = [
            self.logs_dir,
            self.logs_dir / "code-improver",
            self.logs_dir / "dashboard",
            self.logs_dir / "tu-agent",
            self.configs_dir,
            self.deployment_dir / "scripts",
            self.deployment_dir / "services",
            self.deployment_dir / "configs",
            self.base_path / "data" / "code-quality",
            self.base_path / "data" / "workflows",
            self.base_path / "templates"
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
            logger.info(f"Created directory: {directory}")
    
    def install_dependencies(self):
        """Install required Python dependencies"""
        logger.info("Installing Python dependencies...")
        
        requirements = [
            "flask>=2.3.0",
            "flask-cors>=4.0.0",
            "aiohttp>=3.8.0",
            "asyncio>=3.4.3",
            "pyyaml>=6.0",
            "python-dotenv>=1.0.0",
            "prometheus-client>=0.16.0",
            "structlog>=23.1.0",
            "redis>=4.5.0",
            "psutil>=5.9.0",
            "watchdog>=3.0.0",
            "rich>=13.0.0",
            "typer>=0.9.0",
            "numpy>=1.24.0",
            "pandas>=2.0.0"
        ]
        
        try:
            subprocess.run([
                sys.executable, "-m", "pip", "install", "--upgrade", "pip"
            ], check=True)
            
            subprocess.run([
                sys.executable, "-m", "pip", "install"
            ] + requirements, check=True)
            
            logger.info("Dependencies installed successfully")
            self.deployment_status["components"]["dependencies"] = "completed"
        except subprocess.CalledProcessError as e:
            error_msg = f"Failed to install dependencies: {e}"
            logger.error(error_msg)
            self.deployment_status["errors"].append(error_msg)
            raise
    
    def create_systemd_service(self):
        """Create systemd service for autonomous code improver"""
        if sys.platform != "linux":
            logger.warning("Systemd service creation skipped (not on Linux)")
            return
        
        service_content = """[Unit]
Description=AiCan Autonomous Code Improvement Service
After=network.target redis.service
Wants=redis.service

[Service]
Type=simple
User={user}
WorkingDirectory={working_dir}
Environment="PATH=/usr/local/bin:/usr/bin:/bin:/usr/local/sbin:/usr/sbin"
Environment="PYTHONPATH={working_dir}"
ExecStart={python_path} {script_path} --config {config_path} --interval 300 --log-level INFO
Restart=always
RestartSec=10
StandardOutput=append:{log_path}/code-improver.log
StandardError=append:{log_path}/code-improver-error.log

# Resource limits
MemoryLimit=2G
CPUQuota=50%

[Install]
WantedBy=multi-user.target
""".format(
            user=os.getenv("USER", "root"),
            working_dir=self.base_path,
            python_path=sys.executable,
            script_path=self.base_path / "deploy_code_improver.py",
            config_path=self.configs_dir / "code_improver_config.json",
            log_path=self.logs_dir / "code-improver"
        )
        
        service_path = self.deployment_dir / "services" / "autonomous-code-improver.service"
        with open(service_path, 'w') as f:
            f.write(service_content)
        
        logger.info(f"Created systemd service file: {service_path}")
        self.deployment_status["components"]["systemd_service"] = "created"
    
    def create_dashboard_service(self):
        """Create service script for the code quality dashboard"""
        dashboard_script = """#!/bin/bash
# AiCan Code Quality Dashboard Service

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE_DIR="$(dirname "$SCRIPT_DIR")"
LOG_DIR="$BASE_DIR/logs/dashboard"

# Create log directory
mkdir -p "$LOG_DIR"

# Activate virtual environment if exists
if [ -d "$BASE_DIR/venv" ]; then
    source "$BASE_DIR/venv/bin/activate"
fi

# Start the dashboard
cd "$BASE_DIR"
export PYTHONPATH="$BASE_DIR:$PYTHONPATH"
export FLASK_APP="code_quality_dashboard.py"
export FLASK_ENV="production"

echo "Starting Code Quality Dashboard..."
python code_quality_dashboard.py >> "$LOG_DIR/dashboard.log" 2>&1
"""
        
        script_path = self.deployment_dir / "scripts" / "start_dashboard.sh"
        with open(script_path, 'w') as f:
            f.write(dashboard_script)
        
        os.chmod(script_path, 0o755)
        logger.info(f"Created dashboard startup script: {script_path}")
        self.deployment_status["components"]["dashboard_script"] = "created"
    
    def create_configuration_files(self):
        """Create configuration files for all components"""
        
        # Code Improver Configuration
        code_improver_config = {
            "name": "AiCan Code Improver",
            "version": "2.0.0",
            "monitoring": {
                "scan_interval": 300,
                "max_concurrent_tasks": 5,
                "priority_thresholds": {
                    "critical": 0.5,
                    "high": 0.65,
                    "medium": 0.75,
                    "low": 0.85
                }
            },
            "paths": {
                "scan_directories": [str(self.base_path)],
                "exclude_patterns": [
                    "*.pyc", "__pycache__", ".git", ".venv", 
                    "node_modules", "*.log", "*.db"
                ]
            },
            "quality_thresholds": {
                "minimum_score": 0.7,
                "security_minimum": 0.9,
                "performance_minimum": 0.75
            },
            "tu_agent": {
                "approval_required": True,
                "auto_approve_threshold": 0.95,
                "notification_webhook": "http://localhost:5556/api/notifications"
            }
        }
        
        config_path = self.configs_dir / "code_improver_config.json"
        with open(config_path, 'w') as f:
            json.dump(code_improver_config, f, indent=2)
        
        # Dashboard Configuration
        dashboard_config = {
            "name": "Code Quality Dashboard",
            "version": "2.0.0",
            "server": {
                "host": "0.0.0.0",
                "port": 5555,
                "debug": False
            },
            "refresh_interval": 10,
            "max_history_items": 1000,
            "alert_thresholds": {
                "quality_drop": 0.1,
                "security_issue": 0.85,
                "performance_degradation": 0.15
            }
        }
        
        dashboard_config_path = self.configs_dir / "dashboard_config.json"
        with open(dashboard_config_path, 'w') as f:
            json.dump(dashboard_config, f, indent=2)
        
        # Tu Agent Configuration
        tu_agent_config = {
            "name": "Tu Agent Supervisor",
            "version": "2.0.0",
            "chain_of_command": {
                "levels": ["Claude Code", "Tu Agent", "User"],
                "approval_matrix": {
                    "code_generation": "Tu Agent",
                    "code_modification": "Tu Agent",
                    "deployment": "Tu Agent",
                    "infrastructure": "Tu Agent",
                    "personal_data": "User",
                    "email_communication": "User"
                }
            },
            "monitoring": {
                "health_check_interval": 60,
                "metrics_export_interval": 300
            },
            "integration": {
                "notion_api_key": os.getenv("NOTION_API_KEY", ""),
                "workflow_engine": "aican_workflows",
                "notification_channels": ["dashboard", "logs"]
            }
        }
        
        tu_config_path = self.configs_dir / "tu_agent_config.json"
        with open(tu_config_path, 'w') as f:
            json.dump(tu_agent_config, f, indent=2)
        
        logger.info("Created all configuration files")
        self.deployment_status["components"]["configurations"] = "created"
    
    def create_monitoring_setup(self):
        """Set up monitoring and alerting"""
        monitoring_script = """#!/usr/bin/env python3
\"\"\"
AiCan System Health Monitor
Monitors all components and sends alerts
\"\"\"

import psutil
import json
import logging
from datetime import datetime
from pathlib import Path
import requests
import time

class SystemMonitor:
    def __init__(self):
        self.base_path = Path(__file__).parent.parent
        self.metrics_file = self.base_path / "data" / "system_metrics.json"
        self.alert_threshold = {
            "cpu_percent": 80,
            "memory_percent": 85,
            "disk_percent": 90
        }
    
    def collect_metrics(self):
        metrics = {
            "timestamp": datetime.now().isoformat(),
            "cpu_percent": psutil.cpu_percent(interval=1),
            "memory": psutil.virtual_memory()._asdict(),
            "disk": psutil.disk_usage(str(self.base_path))._asdict(),
            "processes": self.check_processes()
        }
        return metrics
    
    def check_processes(self):
        expected_processes = {
            "code_improver": "deploy_code_improver.py",
            "dashboard": "code_quality_dashboard.py"
        }
        
        running = {}
        for name, pattern in expected_processes.items():
            running[name] = any(
                pattern in proc.info['cmdline'][0] if proc.info['cmdline'] else False
                for proc in psutil.process_iter(['pid', 'name', 'cmdline'])
            )
        return running
    
    def check_alerts(self, metrics):
        alerts = []
        
        if metrics["cpu_percent"] > self.alert_threshold["cpu_percent"]:
            alerts.append(f"High CPU usage: {metrics['cpu_percent']}%")
        
        if metrics["memory"]["percent"] > self.alert_threshold["memory_percent"]:
            alerts.append(f"High memory usage: {metrics['memory']['percent']}%")
        
        if metrics["disk"]["percent"] > self.alert_threshold["disk_percent"]:
            alerts.append(f"High disk usage: {metrics['disk']['percent']}%")
        
        for process, running in metrics["processes"].items():
            if not running:
                alerts.append(f"Process not running: {process}")
        
        return alerts
    
    def run(self):
        while True:
            try:
                metrics = self.collect_metrics()
                alerts = self.check_alerts(metrics)
                
                # Save metrics
                with open(self.metrics_file, 'w') as f:
                    json.dump(metrics, f, indent=2)
                
                # Log alerts
                if alerts:
                    for alert in alerts:
                        logging.warning(alert)
                
                time.sleep(60)  # Check every minute
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                logging.error(f"Monitor error: {e}")
                time.sleep(60)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    monitor = SystemMonitor()
    monitor.run()
"""
        
        monitor_path = self.deployment_dir / "scripts" / "system_monitor.py"
        with open(monitor_path, 'w') as f:
            f.write(monitoring_script)
        
        os.chmod(monitor_path, 0o755)
        logger.info(f"Created monitoring script: {monitor_path}")
        self.deployment_status["components"]["monitoring"] = "created"
    
    def create_startup_script(self):
        """Create master startup script"""
        startup_script = """#!/bin/bash
# AiCan 2.0 Complete System Startup Script

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE_DIR="$(dirname "$(dirname "$SCRIPT_DIR")")"
LOG_DIR="$BASE_DIR/logs"

echo "Starting AiCan 2.0 Complete System..."
echo "=================================="

# Function to check if process is running
check_process() {
    local pattern="$1"
    if pgrep -f "$pattern" > /dev/null; then
        echo "✓ $2 is already running"
        return 0
    else
        echo "✗ $2 is not running"
        return 1
    fi
}

# Create necessary directories
mkdir -p "$LOG_DIR"/{code-improver,dashboard,tu-agent,monitoring}

# Start Tu Agent Supervisor (if not running)
if ! check_process "tu_agent_supervisor" "Tu Agent Supervisor"; then
    echo "Starting Tu Agent Supervisor..."
    cd "$BASE_DIR"
    nohup python -m aican.agents.tu_agent_supervisor >> "$LOG_DIR/tu-agent/supervisor.log" 2>&1 &
    sleep 5
fi

# Start Autonomous Code Improver
if ! check_process "deploy_code_improver" "Code Improver"; then
    echo "Starting Autonomous Code Improver..."
    cd "$BASE_DIR"
    nohup python deploy_code_improver.py "$BASE_DIR" \\
        --interval 300 \\
        --log-level INFO >> "$LOG_DIR/code-improver/startup.log" 2>&1 &
    sleep 3
fi

# Start Code Quality Dashboard
if ! check_process "code_quality_dashboard" "Code Quality Dashboard"; then
    echo "Starting Code Quality Dashboard..."
    cd "$BASE_DIR"
    nohup python code_quality_dashboard.py >> "$LOG_DIR/dashboard/startup.log" 2>&1 &
    sleep 3
fi

# Start System Monitor
if ! check_process "system_monitor" "System Monitor"; then
    echo "Starting System Monitor..."
    cd "$BASE_DIR"
    nohup python "$BASE_DIR/deployment/scripts/system_monitor.py" >> "$LOG_DIR/monitoring/monitor.log" 2>&1 &
    sleep 2
fi

# Wait and check status
echo ""
echo "Waiting for services to initialize..."
sleep 10

echo ""
echo "System Status:"
echo "=============="
check_process "tu_agent_supervisor" "Tu Agent Supervisor"
check_process "deploy_code_improver" "Code Improver"
check_process "code_quality_dashboard" "Code Quality Dashboard"
check_process "system_monitor" "System Monitor"

echo ""
echo "Dashboard URL: http://localhost:5555"
echo ""
echo "Logs available at: $LOG_DIR"
echo ""
echo "To stop all services, run: $SCRIPT_DIR/stop_all.sh"
"""
        
        startup_path = self.deployment_dir / "scripts" / "start_all.sh"
        with open(startup_path, 'w') as f:
            f.write(startup_script)
        
        os.chmod(startup_path, 0o755)
        
        # Create stop script
        stop_script = """#!/bin/bash
# Stop all AiCan services

echo "Stopping AiCan 2.0 services..."

pkill -f "tu_agent_supervisor" || true
pkill -f "deploy_code_improver" || true
pkill -f "code_quality_dashboard" || true
pkill -f "system_monitor" || true

echo "All services stopped."
"""
        
        stop_path = self.deployment_dir / "scripts" / "stop_all.sh"
        with open(stop_path, 'w') as f:
            f.write(stop_script)
        
        os.chmod(stop_path, 0o755)
        
        logger.info("Created startup and stop scripts")
        self.deployment_status["components"]["startup_scripts"] = "created"
    
    def create_deployment_summary(self):
        """Create deployment summary and documentation"""
        summary = {
            "deployment_info": {
                "timestamp": datetime.now().isoformat(),
                "version": "2.0.0",
                "base_path": str(self.base_path),
                "python_version": sys.version
            },
            "components": {
                "tu_agent_supervisor": {
                    "status": "deployed",
                    "config": str(self.configs_dir / "tu_agent_config.json"),
                    "log": str(self.logs_dir / "tu-agent" / "supervisor.log")
                },
                "autonomous_code_improver": {
                    "status": "deployed",
                    "config": str(self.configs_dir / "code_improver_config.json"),
                    "service": str(self.deployment_dir / "services" / "autonomous-code-improver.service"),
                    "log": str(self.logs_dir / "code-improver" / "code-improver.log")
                },
                "code_quality_dashboard": {
                    "status": "deployed",
                    "url": "http://localhost:5555",
                    "config": str(self.configs_dir / "dashboard_config.json"),
                    "log": str(self.logs_dir / "dashboard" / "dashboard.log")
                },
                "system_monitor": {
                    "status": "deployed",
                    "script": str(self.deployment_dir / "scripts" / "system_monitor.py"),
                    "metrics": str(self.base_path / "data" / "system_metrics.json")
                }
            },
            "scripts": {
                "start_all": str(self.deployment_dir / "scripts" / "start_all.sh"),
                "stop_all": str(self.deployment_dir / "scripts" / "stop_all.sh"),
                "start_dashboard": str(self.deployment_dir / "scripts" / "start_dashboard.sh")
            },
            "next_steps": [
                f"1. Run: {self.deployment_dir}/scripts/start_all.sh",
                "2. Access dashboard at: http://localhost:5555",
                "3. Monitor logs in: " + str(self.logs_dir),
                "4. Configure Tu Agent integration as needed",
                "5. Set up automated backups and monitoring alerts"
            ]
        }
        
        summary_path = self.deployment_dir / "deployment_summary.json"
        with open(summary_path, 'w') as f:
            json.dump(summary, f, indent=2)
        
        # Create README
        readme_content = f"""# AiCan 2.0 Complete System Deployment

## Deployment completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

### Components Deployed:

1. **Tu Agent Supervisor** - Master approval and orchestration system
2. **Autonomous Code Improver** - Continuous code quality monitoring and improvement
3. **Code Quality Dashboard** - Real-time monitoring web interface
4. **System Monitor** - Health and performance monitoring

### Quick Start:

```bash
# Start all services
{self.deployment_dir}/scripts/start_all.sh

# Access dashboard
open http://localhost:5555

# Stop all services
{self.deployment_dir}/scripts/stop_all.sh
```

### Configuration Files:

- Tu Agent: `{self.configs_dir}/tu_agent_config.json`
- Code Improver: `{self.configs_dir}/code_improver_config.json`
- Dashboard: `{self.configs_dir}/dashboard_config.json`

### Logs:

All logs are stored in: `{self.logs_dir}/`

### Monitoring:

System metrics are collected every minute and stored in:
`{self.base_path}/data/system_metrics.json`

### Integration with Tu Agent:

The system follows the chain of command:
Claude Code → Tu Agent → User

All code improvements require Tu Agent approval before implementation.

### Support:

For issues or questions, check the logs first, then consult the 
deployment summary at: `{self.deployment_dir}/deployment_summary.json`
"""
        
        readme_path = self.deployment_dir / "README.md"
        with open(readme_path, 'w') as f:
            f.write(readme_content)
        
        logger.info("Created deployment summary and documentation")
        self.deployment_status["components"]["documentation"] = "created"
    
    async def deploy(self):
        """Execute the complete deployment"""
        try:
            logger.info("Starting AiCan 2.0 Complete System Deployment")
            
            # Step 1: Create directories
            logger.info("Step 1: Creating directory structure...")
            self.create_directories()
            
            # Step 2: Install dependencies
            logger.info("Step 2: Installing dependencies...")
            self.install_dependencies()
            
            # Step 3: Create configuration files
            logger.info("Step 3: Creating configuration files...")
            self.create_configuration_files()
            
            # Step 4: Create service files
            logger.info("Step 4: Creating service files...")
            self.create_systemd_service()
            self.create_dashboard_service()
            
            # Step 5: Create monitoring setup
            logger.info("Step 5: Setting up monitoring...")
            self.create_monitoring_setup()
            
            # Step 6: Create startup scripts
            logger.info("Step 6: Creating startup scripts...")
            self.create_startup_script()
            
            # Step 7: Create deployment summary
            logger.info("Step 7: Creating deployment summary...")
            self.create_deployment_summary()
            
            # Save final deployment status
            self.deployment_status["status"] = "completed"
            self.deployment_status["completed_at"] = datetime.now().isoformat()
            
            status_path = self.deployment_dir / "deployment_status.json"
            with open(status_path, 'w') as f:
                json.dump(self.deployment_status, f, indent=2)
            
            logger.info("=" * 50)
            logger.info("DEPLOYMENT COMPLETED SUCCESSFULLY!")
            logger.info("=" * 50)
            logger.info(f"Start all services with: {self.deployment_dir}/scripts/start_all.sh")
            logger.info(f"Access dashboard at: http://localhost:5555")
            logger.info(f"Deployment summary: {self.deployment_dir}/deployment_summary.json")
            
            return True
            
        except Exception as e:
            logger.error(f"Deployment failed: {e}", exc_info=True)
            self.deployment_status["status"] = "failed"
            self.deployment_status["error"] = str(e)
            
            status_path = self.deployment_dir / "deployment_status.json"
            with open(status_path, 'w') as f:
                json.dump(self.deployment_status, f, indent=2)
            
            return False


async def main():
    """Main deployment function"""
    base_path = Path(__file__).parent
    
    print("🚀 AiCan 2.0 Complete System Deployment")
    print("=" * 50)
    print(f"Base Path: {base_path}")
    print(f"Python Version: {sys.version}")
    print("=" * 50)
    
    deployer = AiCanSystemDeployer(base_path)
    success = await deployer.deploy()
    
    if success:
        print("\n✅ Deployment completed successfully!")
        print(f"\n📋 Next steps:")
        print(f"1. Start services: {base_path}/deployment/scripts/start_all.sh")
        print(f"2. Access dashboard: http://localhost:5555")
        print(f"3. Check logs: {base_path}/logs/")
    else:
        print("\n❌ Deployment failed! Check logs for details.")
        print(f"Log file: {log_file}")
    
    return success


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)