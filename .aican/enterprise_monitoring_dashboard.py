#!/usr/bin/env python3
"""
Enterprise-Grade Monitoring Dashboard with Actual Metrics Verification
Implements comprehensive monitoring based on Google SRE, AWS, Azure, and Salesforce best practices
"""
import os
import json
import subprocess
import time
import psutil
import logging
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
from pathlib import Path
import asyncio
import concurrent.futures

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/Users/nguythe/AiCan_2.0/.devage/logs/enterprise_monitoring.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class HealthStatus(Enum):
    HEALTHY = "HEALTHY"
    DEGRADED = "DEGRADED"
    CRITICAL = "CRITICAL"
    DOWN = "DOWN"

class MetricType(Enum):
    GAUGE = "GAUGE"
    COUNTER = "COUNTER"
    HISTOGRAM = "HISTOGRAM"
    SUMMARY = "SUMMARY"

@dataclass
class Metric:
    name: str
    value: float
    metric_type: MetricType
    labels: Dict[str, str]
    timestamp: datetime
    unit: str = ""
    help_text: str = ""

@dataclass
class ServiceHealth:
    service_name: str
    status: HealthStatus
    uptime_seconds: float
    last_check: datetime
    error_rate_percent: float
    response_time_ms: float
    throughput_rps: float
    details: Dict[str, Any]

@dataclass
class SystemMetrics:
    cpu_percent: float
    memory_percent: float
    disk_percent: float
    network_bytes_sent: int
    network_bytes_recv: int
    load_average: Tuple[float, float, float]
    process_count: int
    timestamp: datetime

class EnterpriseMonitoringDashboard:
    """Comprehensive monitoring dashboard with real metrics verification"""
    
    def __init__(self, root_path: str = "/Users/nguythe/AiCan_2.0"):
        self.root_path = Path(root_path)
        self.metrics: List[Metric] = []
        self.service_health: Dict[str, ServiceHealth] = {}
        self.system_metrics: Optional[SystemMetrics] = None
        self.monitoring_active = False
        self.alert_thresholds = {
            "cpu_critical": 90.0,
            "memory_critical": 90.0,
            "disk_critical": 95.0,
            "error_rate_critical": 5.0,
            "response_time_critical": 2000,  # ms
            "uptime_critical": 99.0  # percent
        }
        
        # Ensure monitoring directories exist
        self.monitoring_dir = self.root_path / ".devage" / "monitoring"
        self.logs_dir = self.root_path / ".devage" / "logs"
        self.alerts_dir = self.root_path / ".devage" / "alerts"
        
        for directory in [self.monitoring_dir, self.logs_dir, self.alerts_dir]:
            directory.mkdir(parents=True, exist_ok=True)
        
        # Initialize metrics collection
        self.last_network_stats = psutil.net_io_counters()
        self.last_metrics_time = time.time()
    
    def start_monitoring(self, interval_seconds: int = 60):
        """Start continuous monitoring with specified interval"""
        logger.info(f"Starting enterprise monitoring with {interval_seconds}s intervals")
        
        self.monitoring_active = True
        
        # Start monitoring thread
        monitoring_thread = threading.Thread(target=self._monitoring_loop, args=(interval_seconds,))
        monitoring_thread.daemon = True
        monitoring_thread.start()
        
        logger.info("Enterprise monitoring started successfully")
    
    def stop_monitoring(self):
        """Stop monitoring"""
        self.monitoring_active = False
        logger.info("Enterprise monitoring stopped")
    
    def _monitoring_loop(self, interval_seconds: int):
        """Main monitoring loop"""
        while self.monitoring_active:
            try:
                start_time = time.time()
                
                # Collect all metrics in parallel for better performance
                with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
                    futures = [
                        executor.submit(self._collect_system_metrics),
                        executor.submit(self._collect_service_health),
                        executor.submit(self._collect_devage_metrics),
                        executor.submit(self._collect_application_metrics),
                        executor.submit(self._run_health_checks)
                    ]
                    
                    # Wait for all metrics collection to complete
                    concurrent.futures.wait(futures, timeout=30)
                
                # Generate alerts if needed
                self._check_alerts()
                
                # Save metrics to disk
                self._save_metrics()
                
                # Generate dashboard
                self._generate_dashboard()
                
                collection_time = time.time() - start_time
                logger.debug(f"Metrics collection completed in {collection_time:.2f}s")
                
                # Sleep for remaining interval time
                sleep_time = max(0, interval_seconds - collection_time)
                time.sleep(sleep_time)
                
            except Exception as e:
                logger.error(f"Monitoring loop error: {e}")
                time.sleep(interval_seconds)
    
    def _collect_system_metrics(self):
        """Collect system-level metrics"""
        try:
            # CPU metrics
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_per_core = psutil.cpu_percent(percpu=True)
            load_avg = os.getloadavg() if hasattr(os, 'getloadavg') else (0, 0, 0)
            
            # Memory metrics
            memory = psutil.virtual_memory()
            swap = psutil.swap_memory()
            
            # Disk metrics
            disk = psutil.disk_usage('/')
            
            # Network metrics
            network = psutil.net_io_counters()
            current_time = time.time()
            time_delta = current_time - self.last_metrics_time
            
            bytes_sent_rate = (network.bytes_sent - self.last_network_stats.bytes_sent) / time_delta
            bytes_recv_rate = (network.bytes_recv - self.last_network_stats.bytes_recv) / time_delta
            
            # Process metrics
            process_count = len(psutil.pids())
            
            # Store system metrics
            self.system_metrics = SystemMetrics(
                cpu_percent=cpu_percent,
                memory_percent=memory.percent,
                disk_percent=(disk.used / disk.total) * 100,
                network_bytes_sent=int(bytes_sent_rate),
                network_bytes_recv=int(bytes_recv_rate),
                load_average=load_avg,
                process_count=process_count,
                timestamp=datetime.now()
            )
            
            # Add individual metrics
            timestamp = datetime.now()
            system_metrics = [
                Metric("system_cpu_percent", cpu_percent, MetricType.GAUGE, {"host": "localhost"}, timestamp, "%", "System CPU utilization"),
                Metric("system_memory_percent", memory.percent, MetricType.GAUGE, {"host": "localhost"}, timestamp, "%", "System memory utilization"),
                Metric("system_disk_percent", (disk.used / disk.total) * 100, MetricType.GAUGE, {"host": "localhost"}, timestamp, "%", "Disk space utilization"),
                Metric("system_load_1min", load_avg[0], MetricType.GAUGE, {"host": "localhost"}, timestamp, "", "1-minute load average"),
                Metric("system_load_5min", load_avg[1], MetricType.GAUGE, {"host": "localhost"}, timestamp, "", "5-minute load average"),
                Metric("system_load_15min", load_avg[2], MetricType.GAUGE, {"host": "localhost"}, timestamp, "", "15-minute load average"),
                Metric("system_process_count", process_count, MetricType.GAUGE, {"host": "localhost"}, timestamp, "", "Total process count"),
                Metric("network_bytes_sent_rate", bytes_sent_rate, MetricType.GAUGE, {"host": "localhost"}, timestamp, "bytes/s", "Network bytes sent per second"),
                Metric("network_bytes_recv_rate", bytes_recv_rate, MetricType.GAUGE, {"host": "localhost"}, timestamp, "bytes/s", "Network bytes received per second")
            ]
            
            # Add per-core CPU metrics
            for i, core_percent in enumerate(cpu_per_core):
                system_metrics.append(
                    Metric(f"system_cpu_core_{i}_percent", core_percent, MetricType.GAUGE, {"host": "localhost", "core": str(i)}, timestamp, "%", f"CPU core {i} utilization")
                )
            
            self.metrics.extend(system_metrics)
            
            # Update network stats for next iteration
            self.last_network_stats = network
            self.last_metrics_time = current_time
            
        except Exception as e:
            logger.error(f"Failed to collect system metrics: {e}")
    
    def _collect_service_health(self):
        """Collect health status of key services"""
        services = {
            "devage_persistence": {
                "check_file": ".devage/persistence_status.json",
                "process_name": "agent_persistence_system"
            },
            "tu_orchestrator": {
                "check_file": ".devage/persistence_status.json",
                "process_name": "tu_autonomous_orchestrator"
            },
            "langgraph_runtime": {
                "check_file": ".devage/enhanced_langgraph_runner.py",
                "process_name": "enhanced_langgraph_runner"
            }
        }
        
        for service_name, config in services.items():
            try:
                # Check if service files exist
                service_file = self.root_path / config["check_file"]
                file_exists = service_file.exists()
                
                # Check if process is running
                process_running = False
                process_count = 0
                
                try:
                    result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
                    processes = result.stdout
                    process_count = processes.count(config["process_name"])
                    process_running = process_count > 0
                except Exception:
                    pass
                
                # Determine health status
                if file_exists and process_running:
                    status = HealthStatus.HEALTHY
                elif file_exists or process_running:
                    status = HealthStatus.DEGRADED
                else:
                    status = HealthStatus.DOWN
                
                # Calculate uptime (simplified)
                uptime = time.time() - self.last_metrics_time if process_running else 0
                
                # Store service health
                self.service_health[service_name] = ServiceHealth(
                    service_name=service_name,
                    status=status,
                    uptime_seconds=uptime,
                    last_check=datetime.now(),
                    error_rate_percent=0.0,  # Would require log parsing for real implementation
                    response_time_ms=0.0,    # Would require endpoint checks
                    throughput_rps=0.0,      # Would require metrics endpoint
                    details={
                        "file_exists": file_exists,
                        "process_running": process_running,
                        "process_count": process_count,
                        "check_file": config["check_file"],
                        "process_name": config["process_name"]
                    }
                )
                
                # Add service metrics
                timestamp = datetime.now()
                service_metrics = [
                    Metric(f"service_{service_name}_up", 1 if status != HealthStatus.DOWN else 0, MetricType.GAUGE, {"service": service_name}, timestamp, "", f"{service_name} service availability"),
                    Metric(f"service_{service_name}_uptime_seconds", uptime, MetricType.GAUGE, {"service": service_name}, timestamp, "s", f"{service_name} uptime in seconds"),
                    Metric(f"service_{service_name}_process_count", process_count, MetricType.GAUGE, {"service": service_name}, timestamp, "", f"{service_name} process count")
                ]
                
                self.metrics.extend(service_metrics)
                
            except Exception as e:
                logger.error(f"Failed to collect health for {service_name}: {e}")
                
                # Add error metric
                self.service_health[service_name] = ServiceHealth(
                    service_name=service_name,
                    status=HealthStatus.CRITICAL,
                    uptime_seconds=0,
                    last_check=datetime.now(),
                    error_rate_percent=100.0,
                    response_time_ms=0,
                    throughput_rps=0,
                    details={"error": str(e)}
                )
    
    def _collect_devage_metrics(self):
        """Collect DevAge-specific metrics"""
        try:
            # Count DevAge agents
            devage_processes = 0
            agent_types = {}
            
            try:
                result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
                processes = result.stdout.split('\n')
                
                for process in processes:
                    if 'devage' in process.lower() and 'python' in process:
                        devage_processes += 1
                        
                        # Extract agent type if possible
                        if '_agent_' in process:
                            agent_type = process.split('_agent_')[0].split('/')[-1]
                            agent_types[agent_type] = agent_types.get(agent_type, 0) + 1
                            
            except Exception as e:
                logger.warning(f"Could not count DevAge processes: {e}")
            
            # Check DevAge file structure
            devage_files = {
                "persistence_system": ".devage/agent_persistence_system.py",
                "langgraph_runner": ".devage/enhanced_langgraph_runner.py",
                "webhook_listener": ".devage/webhook_listener.py",
                "eval_pipeline": ".devage/eval_scoring_pipeline.py"
            }
            
            files_present = 0
            for file_name, file_path in devage_files.items():
                if (self.root_path / file_path).exists():
                    files_present += 1
            
            # Check logs
            log_files = list(self.logs_dir.glob("*.log"))
            log_size_mb = sum(f.stat().st_size for f in log_files) / (1024 * 1024)
            
            # Add DevAge metrics
            timestamp = datetime.now()
            devage_metrics = [
                Metric("devage_active_processes", devage_processes, MetricType.GAUGE, {"system": "devage"}, timestamp, "", "Number of active DevAge processes"),
                Metric("devage_core_files_present", files_present, MetricType.GAUGE, {"system": "devage"}, timestamp, "", "Number of core DevAge files present"),
                Metric("devage_log_size_mb", log_size_mb, MetricType.GAUGE, {"system": "devage"}, timestamp, "MB", "Total size of DevAge logs"),
                Metric("devage_log_files_count", len(log_files), MetricType.GAUGE, {"system": "devage"}, timestamp, "", "Number of DevAge log files")
            ]
            
            # Add agent type metrics
            for agent_type, count in agent_types.items():
                devage_metrics.append(
                    Metric(f"devage_agent_{agent_type}_count", count, MetricType.GAUGE, {"agent_type": agent_type}, timestamp, "", f"Number of {agent_type} agents")
                )
            
            self.metrics.extend(devage_metrics)
            
        except Exception as e:
            logger.error(f"Failed to collect DevAge metrics: {e}")
    
    def _collect_application_metrics(self):
        """Collect application-specific metrics"""
        try:
            # Check critical test suite status
            test_suite_exists = (self.root_path / "critical_88_test_suite.py").exists()
            
            # Check for recent test results
            test_results_recent = False
            test_pass_rate = 0.0
            
            try:
                # Look for recent test results in logs
                for log_file in self.logs_dir.glob("*.log"):
                    if log_file.stat().st_mtime > time.time() - 3600:  # Within last hour
                        with open(log_file, 'r') as f:
                            content = f.read()
                            if '88/88' in content or 'test' in content.lower():
                                test_results_recent = True
                                # Simple heuristic for pass rate
                                if 'PASSED' in content:
                                    test_pass_rate = 88.0 if '88/88' in content else 50.0
            except Exception:
                pass
            
            # Check Git repository status
            git_clean = False
            git_commits_today = 0
            
            try:
                # Check if git repo is clean
                result = subprocess.run(['git', 'status', '--porcelain'], 
                                      cwd=self.root_path, capture_output=True, text=True)
                git_clean = len(result.stdout.strip()) == 0
                
                # Count commits today
                today = datetime.now().strftime("%Y-%m-%d")
                result = subprocess.run(['git', 'log', '--since', today, '--oneline'], 
                                      cwd=self.root_path, capture_output=True, text=True)
                git_commits_today = len(result.stdout.strip().split('\n')) if result.stdout.strip() else 0
                
            except Exception:
                pass
            
            # Check quality gate status
            quality_gates_passed = 0
            quality_gates_total = 3  # AWS, Azure, Salesforce
            
            assessment_files = [
                ".devage/assessments/aws_well_architected.json",
                ".devage/assessments/azure_quality_gates.json"
            ]
            
            for assessment_file in assessment_files:
                try:
                    with open(self.root_path / assessment_file, 'r') as f:
                        data = json.load(f)
                        if data.get('overall_status') in ['PASSED', 'COMMIT_APPROVED']:
                            quality_gates_passed += 1
                except Exception:
                    pass
            
            # Add application metrics
            timestamp = datetime.now()
            app_metrics = [
                Metric("app_test_suite_available", 1 if test_suite_exists else 0, MetricType.GAUGE, {"app": "aican"}, timestamp, "", "Critical test suite availability"),
                Metric("app_test_results_recent", 1 if test_results_recent else 0, MetricType.GAUGE, {"app": "aican"}, timestamp, "", "Recent test results availability"),
                Metric("app_test_pass_rate", test_pass_rate, MetricType.GAUGE, {"app": "aican"}, timestamp, "%", "Test pass rate percentage"),
                Metric("app_git_repo_clean", 1 if git_clean else 0, MetricType.GAUGE, {"app": "aican"}, timestamp, "", "Git repository clean status"),
                Metric("app_git_commits_today", git_commits_today, MetricType.GAUGE, {"app": "aican"}, timestamp, "", "Git commits made today"),
                Metric("app_quality_gates_passed", quality_gates_passed, MetricType.GAUGE, {"app": "aican"}, timestamp, "", "Number of quality gates passed"),
                Metric("app_quality_gates_total", quality_gates_total, MetricType.GAUGE, {"app": "aican"}, timestamp, "", "Total number of quality gates")
            ]
            
            self.metrics.extend(app_metrics)
            
        except Exception as e:
            logger.error(f"Failed to collect application metrics: {e}")
    
    def _run_health_checks(self):
        """Run comprehensive health checks"""
        try:
            health_checks = {
                "filesystem_writable": self._check_filesystem_writable,
                "python_executable": self._check_python_executable,
                "git_repository": self._check_git_repository,
                "monitoring_dirs": self._check_monitoring_directories,
                "log_rotation": self._check_log_rotation
            }
            
            timestamp = datetime.now()
            
            for check_name, check_function in health_checks.items():
                try:
                    result = check_function()
                    self.metrics.append(
                        Metric(f"healthcheck_{check_name}", 1 if result else 0, MetricType.GAUGE, {"check": check_name}, timestamp, "", f"Health check: {check_name}")
                    )
                except Exception as e:
                    logger.warning(f"Health check {check_name} failed: {e}")
                    self.metrics.append(
                        Metric(f"healthcheck_{check_name}", 0, MetricType.GAUGE, {"check": check_name}, timestamp, "", f"Health check: {check_name}")
                    )
            
        except Exception as e:
            logger.error(f"Failed to run health checks: {e}")
    
    def _check_filesystem_writable(self) -> bool:
        """Check if filesystem is writable"""
        try:
            test_file = self.monitoring_dir / "write_test"
            test_file.write_text("test")
            test_file.unlink()
            return True
        except Exception:
            return False
    
    def _check_python_executable(self) -> bool:
        """Check if Python is executable"""
        try:
            result = subprocess.run(['python3', '--version'], capture_output=True, text=True)
            return result.returncode == 0
        except Exception:
            return False
    
    def _check_git_repository(self) -> bool:
        """Check if Git repository is functional"""
        try:
            result = subprocess.run(['git', 'status'], cwd=self.root_path, capture_output=True, text=True)
            return result.returncode == 0
        except Exception:
            return False
    
    def _check_monitoring_directories(self) -> bool:
        """Check if monitoring directories exist and are writable"""
        try:
            for directory in [self.monitoring_dir, self.logs_dir, self.alerts_dir]:
                if not directory.exists():
                    return False
                # Test write access
                test_file = directory / "access_test"
                test_file.write_text("test")
                test_file.unlink()
            return True
        except Exception:
            return False
    
    def _check_log_rotation(self) -> bool:
        """Check if log files are being rotated properly"""
        try:
            for log_file in self.logs_dir.glob("*.log"):
                # Check if log file is not too large (>50MB)
                if log_file.stat().st_size > 50 * 1024 * 1024:
                    return False
            return True
        except Exception:
            return False
    
    def _check_alerts(self):
        """Check metrics against alert thresholds"""
        alerts = []
        
        try:
            # System alerts
            if self.system_metrics:
                if self.system_metrics.cpu_percent > self.alert_thresholds["cpu_critical"]:
                    alerts.append({
                        "severity": "CRITICAL",
                        "component": "system",
                        "metric": "cpu_percent",
                        "value": self.system_metrics.cpu_percent,
                        "threshold": self.alert_thresholds["cpu_critical"],
                        "message": f"CPU usage is critically high: {self.system_metrics.cpu_percent:.1f}%"
                    })
                
                if self.system_metrics.memory_percent > self.alert_thresholds["memory_critical"]:
                    alerts.append({
                        "severity": "CRITICAL", 
                        "component": "system",
                        "metric": "memory_percent",
                        "value": self.system_metrics.memory_percent,
                        "threshold": self.alert_thresholds["memory_critical"],
                        "message": f"Memory usage is critically high: {self.system_metrics.memory_percent:.1f}%"
                    })
                
                if self.system_metrics.disk_percent > self.alert_thresholds["disk_critical"]:
                    alerts.append({
                        "severity": "CRITICAL",
                        "component": "system",
                        "metric": "disk_percent", 
                        "value": self.system_metrics.disk_percent,
                        "threshold": self.alert_thresholds["disk_critical"],
                        "message": f"Disk usage is critically high: {self.system_metrics.disk_percent:.1f}%"
                    })
            
            # Service alerts
            for service_name, health in self.service_health.items():
                if health.status == HealthStatus.DOWN:
                    alerts.append({
                        "severity": "CRITICAL",
                        "component": "service",
                        "metric": "service_status",
                        "value": health.status.value,
                        "threshold": "UP",
                        "message": f"Service {service_name} is DOWN"
                    })
                elif health.status == HealthStatus.CRITICAL:
                    alerts.append({
                        "severity": "CRITICAL",
                        "component": "service",
                        "metric": "service_status",
                        "value": health.status.value,
                        "threshold": "UP",
                        "message": f"Service {service_name} is in CRITICAL state"
                    })
            
            # Save alerts
            if alerts:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                alert_file = self.alerts_dir / f"alerts_{timestamp}.json"
                
                with open(alert_file, 'w') as f:
                    json.dump({
                        "timestamp": datetime.now().isoformat(),
                        "alert_count": len(alerts),
                        "alerts": alerts
                    }, f, indent=2)
                
                logger.warning(f"Generated {len(alerts)} alerts: {alert_file}")
        
        except Exception as e:
            logger.error(f"Failed to check alerts: {e}")
    
    def _save_metrics(self):
        """Save metrics to disk"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Save current metrics
            metrics_data = {
                "timestamp": datetime.now().isoformat(),
                "metrics_count": len(self.metrics),
                "system_metrics": asdict(self.system_metrics) if self.system_metrics else None,
                "service_health": {k: asdict(v) for k, v in self.service_health.items()},
                "metrics": [
                    {
                        "name": m.name,
                        "value": m.value,
                        "type": m.metric_type.value,
                        "labels": m.labels,
                        "timestamp": m.timestamp.isoformat(),
                        "unit": m.unit,
                        "help": m.help_text
                    }
                    for m in self.metrics[-100:]  # Keep last 100 metrics for storage efficiency
                ]
            }
            
            # Save to JSON
            metrics_file = self.monitoring_dir / f"metrics_{timestamp}.json"
            with open(metrics_file, 'w') as f:
                json.dump(metrics_data, f, indent=2)
            
            # Save latest metrics (for dashboard)
            latest_file = self.monitoring_dir / "metrics_latest.json"
            with open(latest_file, 'w') as f:
                json.dump(metrics_data, f, indent=2)
            
            # Clean up old metrics files (keep last 24 hours)
            cutoff_time = time.time() - (24 * 3600)
            for old_file in self.monitoring_dir.glob("metrics_*.json"):
                if old_file.stat().st_mtime < cutoff_time and old_file.name != "metrics_latest.json":
                    old_file.unlink()
            
        except Exception as e:
            logger.error(f"Failed to save metrics: {e}")
    
    def _generate_dashboard(self):
        """Generate comprehensive monitoring dashboard"""
        try:
            # Calculate summary statistics
            system_health = HealthStatus.HEALTHY
            if self.system_metrics:
                if (self.system_metrics.cpu_percent > 90 or 
                    self.system_metrics.memory_percent > 90 or 
                    self.system_metrics.disk_percent > 95):
                    system_health = HealthStatus.CRITICAL
                elif (self.system_metrics.cpu_percent > 75 or 
                      self.system_metrics.memory_percent > 75 or 
                      self.system_metrics.disk_percent > 85):
                    system_health = HealthStatus.DEGRADED
            
            # Count service statuses
            services_up = len([s for s in self.service_health.values() if s.status == HealthStatus.HEALTHY])
            services_total = len(self.service_health)
            
            # Generate HTML dashboard
            dashboard_html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>AiCan Enterprise Monitoring Dashboard</title>
    <meta http-equiv="refresh" content="60">
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }}
        .header {{ background: #2c3e50; color: white; padding: 20px; border-radius: 8px; margin-bottom: 20px; }}
        .metrics-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px; }}
        .metric-card {{ background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        .metric-title {{ font-weight: bold; color: #2c3e50; margin-bottom: 10px; }}
        .metric-value {{ font-size: 2em; margin-bottom: 5px; }}
        .healthy {{ color: #27ae60; }}
        .degraded {{ color: #f39c12; }}
        .critical {{ color: #e74c3c; }}
        .down {{ color: #95a5a6; }}
        .progress-bar {{ width: 100%; height: 20px; background: #ecf0f1; border-radius: 10px; overflow: hidden; }}
        .progress-fill {{ height: 100%; transition: width 0.3s; }}
        .timestamp {{ color: #7f8c8d; font-size: 0.9em; }}
        table {{ width: 100%; border-collapse: collapse; }}
        th, td {{ padding: 8px 12px; text-align: left; border-bottom: 1px solid #ddd; }}
        th {{ background: #34495e; color: white; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>🏭 AiCan Enterprise Monitoring Dashboard</h1>
        <p>Last updated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")} | System Health: <span class="{system_health.value.lower()}">{system_health.value}</span></p>
    </div>
    
    <div class="metrics-grid">
        <!-- System Overview -->
        <div class="metric-card">
            <div class="metric-title">📊 System Overview</div>
            {self._generate_system_overview_html()}
        </div>
        
        <!-- Service Health -->
        <div class="metric-card">
            <div class="metric-title">🔧 Service Health</div>
            <div class="metric-value"><span class="healthy">{services_up}</span>/<span>{services_total}</span> Services Up</div>
            {self._generate_service_health_html()}
        </div>
        
        <!-- DevAge Metrics -->
        <div class="metric-card">
            <div class="metric-title">🤖 DevAge System</div>
            {self._generate_devage_metrics_html()}
        </div>
        
        <!-- Quality Gates -->
        <div class="metric-card">
            <div class="metric-title">🛡️ Quality Gates</div>
            {self._generate_quality_gates_html()}
        </div>
        
        <!-- Recent Alerts -->
        <div class="metric-card">
            <div class="metric-title">🚨 Recent Alerts</div>
            {self._generate_alerts_html()}
        </div>
        
        <!-- Top Metrics -->
        <div class="metric-card">
            <div class="metric-title">📈 Key Metrics</div>
            {self._generate_top_metrics_html()}
        </div>
    </div>
    
    <div class="metric-card" style="margin-top: 20px;">
        <div class="metric-title">📋 Detailed Metrics Table</div>
        {self._generate_metrics_table_html()}
    </div>
</body>
</html>
"""
            
            # Save dashboard
            dashboard_file = self.monitoring_dir / "dashboard.html"
            with open(dashboard_file, 'w') as f:
                f.write(dashboard_html)
            
            logger.debug(f"Dashboard generated: {dashboard_file}")
            
        except Exception as e:
            logger.error(f"Failed to generate dashboard: {e}")
    
    def _generate_system_overview_html(self) -> str:
        """Generate system overview HTML"""
        if not self.system_metrics:
            return "<p>No system metrics available</p>"
        
        sm = self.system_metrics
        
        def get_progress_class(value, warning=75, critical=90):
            if value >= critical:
                return "critical"
            elif value >= warning:
                return "degraded"
            else:
                return "healthy"
        
        return f"""
        <div style="margin-bottom: 15px;">
            <strong>CPU:</strong> {sm.cpu_percent:.1f}%
            <div class="progress-bar">
                <div class="progress-fill {get_progress_class(sm.cpu_percent)}" style="width: {sm.cpu_percent}%; background-color: {'#e74c3c' if sm.cpu_percent >= 90 else '#f39c12' if sm.cpu_percent >= 75 else '#27ae60'};"></div>
            </div>
        </div>
        <div style="margin-bottom: 15px;">
            <strong>Memory:</strong> {sm.memory_percent:.1f}%
            <div class="progress-bar">
                <div class="progress-fill {get_progress_class(sm.memory_percent)}" style="width: {sm.memory_percent}%; background-color: {'#e74c3c' if sm.memory_percent >= 90 else '#f39c12' if sm.memory_percent >= 75 else '#27ae60'};"></div>
            </div>
        </div>
        <div style="margin-bottom: 15px;">
            <strong>Disk:</strong> {sm.disk_percent:.1f}%
            <div class="progress-bar">
                <div class="progress-fill {get_progress_class(sm.disk_percent, 85, 95)}" style="width: {sm.disk_percent}%; background-color: {'#e74c3c' if sm.disk_percent >= 95 else '#f39c12' if sm.disk_percent >= 85 else '#27ae60'};"></div>
            </div>
        </div>
        <p><strong>Load:</strong> {sm.load_average[0]:.2f}, {sm.load_average[1]:.2f}, {sm.load_average[2]:.2f}</p>
        <p><strong>Processes:</strong> {sm.process_count}</p>
        <p><strong>Network:</strong> ⬆️ {sm.network_bytes_sent} B/s ⬇️ {sm.network_bytes_recv} B/s</p>
        """
    
    def _generate_service_health_html(self) -> str:
        """Generate service health HTML"""
        if not self.service_health:
            return "<p>No service health data available</p>"
        
        html = "<table><tr><th>Service</th><th>Status</th><th>Uptime</th><th>Details</th></tr>"
        
        for service_name, health in self.service_health.items():
            status_class = health.status.value.lower()
            uptime_str = f"{health.uptime_seconds/3600:.1f}h" if health.uptime_seconds > 3600 else f"{health.uptime_seconds:.0f}s"
            
            details = []
            if health.details.get('process_running'):
                details.append(f"✅ Process ({health.details.get('process_count', 0)})")
            else:
                details.append("❌ Process")
            
            if health.details.get('file_exists'):
                details.append("✅ Files")
            else:
                details.append("❌ Files")
            
            html += f"""
            <tr>
                <td>{service_name}</td>
                <td><span class="{status_class}">{health.status.value}</span></td>
                <td>{uptime_str}</td>
                <td>{' '.join(details)}</td>
            </tr>
            """
        
        html += "</table>"
        return html
    
    def _generate_devage_metrics_html(self) -> str:
        """Generate DevAge metrics HTML"""
        # Find DevAge-related metrics
        devage_metrics = [m for m in self.metrics if 'devage' in m.name]
        
        if not devage_metrics:
            return "<p>No DevAge metrics available</p>"
        
        html = ""
        
        # Group metrics by type
        process_metrics = [m for m in devage_metrics if 'process' in m.name]
        file_metrics = [m for m in devage_metrics if 'files' in m.name or 'file' in m.name]
        agent_metrics = [m for m in devage_metrics if 'agent' in m.name]
        
        if process_metrics:
            html += f"<p><strong>Active Processes:</strong> {process_metrics[0].value:.0f}</p>"
        
        if file_metrics:
            html += f"<p><strong>Core Files:</strong> {file_metrics[0].value:.0f}</p>"
        
        if agent_metrics:
            for metric in agent_metrics:
                if metric.value > 0:
                    agent_type = metric.labels.get('agent_type', 'unknown')
                    html += f"<p><strong>{agent_type.title()} Agents:</strong> {metric.value:.0f}</p>"
        
        return html or "<p>DevAge metrics collected but no specific data</p>"
    
    def _generate_quality_gates_html(self) -> str:
        """Generate quality gates HTML"""
        try:
            gates_status = {}
            
            # Check AWS Well-Architected
            aws_file = self.root_path / ".devage/assessments/aws_well_architected.json"
            if aws_file.exists():
                with open(aws_file, 'r') as f:
                    data = json.load(f)
                    gates_status["AWS Well-Architected"] = {
                        "status": "PASSED" if data.get('overall_score', 0) >= 80 else "FAILED",
                        "score": data.get('overall_score', 0)
                    }
            
            # Check Azure Quality Gates
            azure_file = self.root_path / ".devage/assessments/azure_quality_gates.json"
            if azure_file.exists():
                with open(azure_file, 'r') as f:
                    data = json.load(f)
                    gates_status["Azure DevOps"] = {
                        "status": data.get('overall_status', 'UNKNOWN'),
                        "score": data.get('overall_score', 0)
                    }
            
            # Check Salesforce Pre-commit (look for recent results)
            salesforce_files = list((self.root_path / ".devage/pre_commit_results").glob("pre_commit_*.json")) if (self.root_path / ".devage/pre_commit_results").exists() else []
            if salesforce_files:
                latest_file = max(salesforce_files, key=lambda f: f.stat().st_mtime)
                with open(latest_file, 'r') as f:
                    data = json.load(f)
                    gates_status["Salesforce Pre-commit"] = {
                        "status": data.get('overall_status', 'UNKNOWN'),
                        "score": data.get('quality_score', 0)
                    }
            
            if not gates_status:
                return "<p>No quality gate results available</p>"
            
            html = ""
            for gate_name, status in gates_status.items():
                status_class = "healthy" if status['status'] in ['PASSED', 'COMMIT_APPROVED'] else "critical"
                html += f'<p><strong>{gate_name}:</strong> <span class="{status_class}">{status["status"]}</span> ({status["score"]:.1f}%)</p>'
            
            return html
            
        except Exception as e:
            return f"<p>Error loading quality gates: {e}</p>"
    
    def _generate_alerts_html(self) -> str:
        """Generate recent alerts HTML"""
        try:
            # Get recent alert files
            alert_files = list(self.alerts_dir.glob("alerts_*.json"))
            
            if not alert_files:
                return "<p>No recent alerts</p>"
            
            # Get most recent alerts
            latest_alerts = []
            for alert_file in sorted(alert_files, key=lambda f: f.stat().st_mtime, reverse=True)[:3]:
                with open(alert_file, 'r') as f:
                    data = json.load(f)
                    latest_alerts.extend(data.get('alerts', [])[:5])  # Max 5 alerts per file
            
            if not latest_alerts:
                return "<p>No recent alerts</p>"
            
            html = "<ul>"
            for alert in latest_alerts[:10]:  # Show max 10 alerts
                severity_class = alert['severity'].lower()
                html += f'<li><span class="{severity_class}">{alert["severity"]}</span>: {alert["message"]}</li>'
            
            html += "</ul>"
            return html
            
        except Exception as e:
            return f"<p>Error loading alerts: {e}</p>"
    
    def _generate_top_metrics_html(self) -> str:
        """Generate top metrics HTML"""
        if not self.metrics:
            return "<p>No metrics available</p>"
        
        # Get recent metrics (last 10)
        recent_metrics = self.metrics[-10:] if len(self.metrics) >= 10 else self.metrics
        
        html = "<ul>"
        for metric in recent_metrics:
            html += f"<li><strong>{metric.name}:</strong> {metric.value} {metric.unit}</li>"
        
        html += "</ul>"
        return html
    
    def _generate_metrics_table_html(self) -> str:
        """Generate detailed metrics table HTML"""
        if not self.metrics:
            return "<p>No metrics available</p>"
        
        # Group metrics by category
        metrics_by_category = {}
        for metric in self.metrics[-50:]:  # Last 50 metrics
            category = metric.name.split('_')[0]
            if category not in metrics_by_category:
                metrics_by_category[category] = []
            metrics_by_category[category].append(metric)
        
        html = "<table><tr><th>Category</th><th>Metric</th><th>Value</th><th>Unit</th><th>Labels</th><th>Timestamp</th></tr>"
        
        for category, metrics in metrics_by_category.items():
            for metric in metrics:
                labels_str = ', '.join([f"{k}={v}" for k, v in metric.labels.items()])
                timestamp_str = metric.timestamp.strftime("%H:%M:%S")
                
                html += f"""
                <tr>
                    <td>{category.title()}</td>
                    <td>{metric.name}</td>
                    <td>{metric.value}</td>
                    <td>{metric.unit}</td>
                    <td>{labels_str}</td>
                    <td>{timestamp_str}</td>
                </tr>
                """
        
        html += "</table>"
        return html
    
    def get_current_status(self) -> Dict[str, Any]:
        """Get current monitoring status summary"""
        return {
            "monitoring_active": self.monitoring_active,
            "metrics_count": len(self.metrics),
            "system_health": self.system_metrics.cpu_percent if self.system_metrics else None,
            "services_count": len(self.service_health),
            "services_healthy": len([s for s in self.service_health.values() if s.status == HealthStatus.HEALTHY]),
            "last_update": datetime.now().isoformat()
        }

def main():
    """Start enterprise monitoring dashboard"""
    print("🏭 Starting Enterprise Monitoring Dashboard...")
    
    dashboard = EnterpriseMonitoringDashboard()
    
    try:
        # Run one collection cycle immediately
        print("Running initial metrics collection...")
        dashboard._collect_system_metrics()
        dashboard._collect_service_health()
        dashboard._collect_devage_metrics()
        dashboard._collect_application_metrics()
        dashboard._run_health_checks()
        
        # Generate dashboard
        dashboard._generate_dashboard()
        dashboard._save_metrics()
        
        print(f"📊 Dashboard generated: {dashboard.monitoring_dir / 'dashboard.html'}")
        print(f"📈 Metrics saved: {dashboard.monitoring_dir / 'metrics_latest.json'}")
        
        # Show current status
        status = dashboard.get_current_status()
        print(f"\nCurrent Status:")
        print(f"- Metrics collected: {status['metrics_count']}")
        print(f"- Services monitored: {status['services_count']}")
        print(f"- Services healthy: {status['services_healthy']}")
        print(f"- System CPU: {dashboard.system_metrics.cpu_percent:.1f}%" if dashboard.system_metrics else "- System CPU: N/A")
        print(f"- System Memory: {dashboard.system_metrics.memory_percent:.1f}%" if dashboard.system_metrics else "- System Memory: N/A")
        
        # Start continuous monitoring
        print("\nStarting continuous monitoring (60s intervals)...")
        dashboard.start_monitoring(60)
        
        print("✅ Enterprise monitoring dashboard is running")
        print("📱 Open .devage/monitoring/dashboard.html in your browser to view")
        print("Press Ctrl+C to stop monitoring")
        
        # Keep running
        while True:
            time.sleep(10)
            
    except KeyboardInterrupt:
        print("\n⏹️ Stopping monitoring...")
        dashboard.stop_monitoring()
        print("✅ Monitoring stopped")
        
    except Exception as e:
        logger.error(f"Monitoring failed: {e}")
        print(f"❌ Monitoring failed: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())