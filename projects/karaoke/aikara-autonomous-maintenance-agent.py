#!/usr/bin/env python3
"""
AiKara Autonomous Maintenance Agent
==================================

Continuously monitors, tests, and maintains the AiKara karaoke application
to ensure 100% uptime and functionality.

Features:
- Health monitoring and alerting
- Automated testing suite execution
- Performance optimization
- Error detection and recovery
- Self-healing capabilities
- Vietnamese lyrics quality validation
- Video processing pipeline monitoring
"""

import asyncio
import json
import logging
import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any
import subprocess
import requests
import psutil
import yaml
from dataclasses import dataclass
from enum import Enum

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/tmp/aikara_maintenance.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('AiKaraMaintenanceAgent')

class HealthStatus(Enum):
    HEALTHY = "healthy"
    WARNING = "warning" 
    CRITICAL = "critical"
    UNKNOWN = "unknown"

@dataclass
class HealthCheckResult:
    service: str
    status: HealthStatus
    response_time: float
    message: str
    timestamp: datetime
    details: Dict[str, Any] = None

class AiKaraMaintenanceAgent:
    """Autonomous maintenance agent for AiKara application"""
    
    def __init__(self, config_path: str = "maintenance_config.yaml"):
        self.config = self.load_config(config_path)
        self.health_history: List[HealthCheckResult] = []
        self.metrics = {
            'uptime_start': datetime.now(),
            'total_checks': 0,
            'successful_checks': 0,
            'failed_checks': 0,
            'auto_fixes': 0,
            'alerts_sent': 0
        }
        
    def load_config(self, config_path: str) -> Dict:
        """Load maintenance configuration"""
        default_config = {
            'monitoring': {
                'check_interval': 300,  # 5 minutes
                'timeout': 30,
                'max_retries': 3
            },
            'endpoints': {
                'main_app': 'https://aikara-web-ky3r5akxa-theanhbach-6594s-projects.vercel.app',
                'api_health': '/api/health',
                'vietnamese_lyrics': '/api/vietnamese-lyrics',
                'process_edge': '/api/process-edge'
            },
            'thresholds': {
                'response_time_warning': 5.0,
                'response_time_critical': 10.0,
                'error_rate_warning': 0.05,
                'error_rate_critical': 0.10
            },
            'maintenance': {
                'auto_restart': True,
                'auto_deploy': False,
                'backup_frequency': 24,  # hours
                'log_retention': 7  # days
            },
            'testing': {
                'run_tests': True,
                'test_command': 'npm test -- --passWithNoTests',
                'test_frequency': 6  # hours
            }
        }
        
        try:
            if os.path.exists(config_path):
                with open(config_path, 'r') as f:
                    user_config = yaml.safe_load(f)
                default_config.update(user_config)
        except Exception as e:
            logger.warning(f"Could not load config from {config_path}: {e}")
            
        return default_config

    async def check_endpoint_health(self, endpoint: str, path: str = "") -> HealthCheckResult:
        """Check health of a specific endpoint"""
        url = f"{endpoint}{path}"
        start_time = time.time()
        
        try:
            timeout = self.config['monitoring']['timeout']
            response = requests.get(url, timeout=timeout)
            response_time = time.time() - start_time
            
            if response.status_code == 200:
                status = HealthStatus.HEALTHY
                if response_time > self.config['thresholds']['response_time_critical']:
                    status = HealthStatus.CRITICAL
                elif response_time > self.config['thresholds']['response_time_warning']:
                    status = HealthStatus.WARNING
                    
                message = f"OK - Response time: {response_time:.2f}s"
            else:
                status = HealthStatus.CRITICAL
                message = f"HTTP {response.status_code} - {response.reason}"
                
        except requests.exceptions.Timeout:
            response_time = self.config['monitoring']['timeout']
            status = HealthStatus.CRITICAL
            message = "Timeout - Endpoint not responding"
            
        except Exception as e:
            response_time = time.time() - start_time
            status = HealthStatus.CRITICAL
            message = f"Error: {str(e)}"
            
        return HealthCheckResult(
            service=f"{endpoint}{path}",
            status=status,
            response_time=response_time,
            message=message,
            timestamp=datetime.now(),
            details={'url': url}
        )

    async def test_vietnamese_lyrics_api(self) -> HealthCheckResult:
        """Test Vietnamese lyrics API functionality"""
        start_time = time.time()
        
        try:
            base_url = self.config['endpoints']['main_app']
            api_path = self.config['endpoints']['vietnamese_lyrics']
            
            # Test lyrics search
            test_payload = {
                'videoId': 'demo',
                'title': 'Test Vietnamese Song',
                'dialect': 'north',
                'includeTones': True
            }
            
            response = requests.post(
                f"{base_url}{api_path}",
                json=test_payload,
                timeout=self.config['monitoring']['timeout']
            )
            
            response_time = time.time() - start_time
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success') and data.get('lyrics'):
                    # Validate Vietnamese lyrics structure
                    lyrics = data['lyrics']
                    if (lyrics.get('metadata', {}).get('language') == 'vi-VN' and
                        len(lyrics.get('lyrics', [])) > 0):
                        status = HealthStatus.HEALTHY
                        message = "Vietnamese lyrics API functioning correctly"
                    else:
                        status = HealthStatus.WARNING
                        message = "Vietnamese lyrics API returned invalid structure"
                else:
                    status = HealthStatus.WARNING
                    message = f"Vietnamese lyrics API error: {data.get('error', 'Unknown')}"
            else:
                status = HealthStatus.CRITICAL
                message = f"Vietnamese lyrics API HTTP {response.status_code}"
                
        except Exception as e:
            response_time = time.time() - start_time
            status = HealthStatus.CRITICAL
            message = f"Vietnamese lyrics API test failed: {str(e)}"
            
        return HealthCheckResult(
            service="vietnamese_lyrics_api",
            status=status,
            response_time=response_time,
            message=message,
            timestamp=datetime.now()
        )

    async def test_karaoke_processing(self) -> HealthCheckResult:
        """Test karaoke processing pipeline"""
        start_time = time.time()
        
        try:
            base_url = self.config['endpoints']['main_app']
            api_path = self.config['endpoints']['process_edge']
            
            # Test with demo URL
            test_payload = {
                'url': 'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
                'quality': 'good',
                'language': 'vi'
            }
            
            response = requests.post(
                f"{base_url}{api_path}",
                json=test_payload,
                timeout=self.config['monitoring']['timeout'] * 2  # Processing takes longer
            )
            
            response_time = time.time() - start_time
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    status = HealthStatus.HEALTHY
                    message = "Karaoke processing pipeline functioning correctly"
                else:
                    status = HealthStatus.WARNING
                    message = f"Processing failed: {data.get('error', 'Unknown')}"
            else:
                status = HealthStatus.CRITICAL
                message = f"Processing API HTTP {response.status_code}"
                
        except Exception as e:
            response_time = time.time() - start_time
            status = HealthStatus.CRITICAL
            message = f"Karaoke processing test failed: {str(e)}"
            
        return HealthCheckResult(
            service="karaoke_processing",
            status=status,
            response_time=response_time,
            message=message,
            timestamp=datetime.now()
        )

    async def run_automated_tests(self) -> HealthCheckResult:
        """Run the full automated test suite"""
        start_time = time.time()
        
        try:
            # Change to app directory
            app_dir = Path(__file__).parent / "aikara-web-app"
            if not app_dir.exists():
                app_dir = Path.cwd()
                
            test_command = self.config['testing']['test_command'].split()
            
            result = subprocess.run(
                test_command,
                cwd=str(app_dir),
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout for tests
            )
            
            response_time = time.time() - start_time
            
            if result.returncode == 0:
                # Parse test results
                test_output = result.stdout
                passed_tests = test_output.count('✓') + test_output.count('PASS')
                failed_tests = test_output.count('✗') + test_output.count('FAIL')
                
                if failed_tests == 0:
                    status = HealthStatus.HEALTHY
                    message = f"All tests passed ({passed_tests} tests)"
                else:
                    status = HealthStatus.WARNING
                    message = f"Some tests failed: {passed_tests} passed, {failed_tests} failed"
            else:
                status = HealthStatus.CRITICAL
                message = f"Test suite failed with exit code {result.returncode}"
                logger.error(f"Test stderr: {result.stderr}")
                
        except subprocess.TimeoutExpired:
            response_time = 300
            status = HealthStatus.CRITICAL
            message = "Test suite timed out after 5 minutes"
            
        except Exception as e:
            response_time = time.time() - start_time
            status = HealthStatus.CRITICAL
            message = f"Test execution failed: {str(e)}"
            
        return HealthCheckResult(
            service="automated_tests",
            status=status,
            response_time=response_time,
            message=message,
            timestamp=datetime.now()
        )

    async def check_system_resources(self) -> HealthCheckResult:
        """Monitor system resource usage"""
        start_time = time.time()
        
        try:
            # Get system metrics
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            # Determine status based on thresholds
            issues = []
            status = HealthStatus.HEALTHY
            
            if cpu_percent > 90:
                issues.append(f"High CPU usage: {cpu_percent}%")
                status = HealthStatus.CRITICAL
            elif cpu_percent > 70:
                issues.append(f"Elevated CPU usage: {cpu_percent}%")
                status = HealthStatus.WARNING
                
            if memory.percent > 90:
                issues.append(f"High memory usage: {memory.percent}%")
                status = HealthStatus.CRITICAL
            elif memory.percent > 80:
                issues.append(f"Elevated memory usage: {memory.percent}%")
                if status == HealthStatus.HEALTHY:
                    status = HealthStatus.WARNING
                    
            if disk.percent > 95:
                issues.append(f"Critical disk usage: {disk.percent}%")
                status = HealthStatus.CRITICAL
            elif disk.percent > 85:
                issues.append(f"High disk usage: {disk.percent}%")
                if status == HealthStatus.HEALTHY:
                    status = HealthStatus.WARNING
            
            response_time = time.time() - start_time
            
            if issues:
                message = "; ".join(issues)
            else:
                message = f"System healthy - CPU: {cpu_percent}%, Memory: {memory.percent}%, Disk: {disk.percent}%"
                
            details = {
                'cpu_percent': cpu_percent,
                'memory_percent': memory.percent,
                'memory_available': memory.available,
                'disk_percent': disk.percent,
                'disk_free': disk.free
            }
            
        except Exception as e:
            response_time = time.time() - start_time
            status = HealthStatus.CRITICAL
            message = f"System monitoring failed: {str(e)}"
            details = {}
            
        return HealthCheckResult(
            service="system_resources",
            status=status,
            response_time=response_time,
            message=message,
            timestamp=datetime.now(),
            details=details
        )

    async def attempt_auto_fix(self, issue: HealthCheckResult) -> bool:
        """Attempt automatic fixes for common issues"""
        if not self.config['maintenance']['auto_restart']:
            return False
            
        try:
            if "timeout" in issue.message.lower() or "not responding" in issue.message.lower():
                logger.info(f"Attempting auto-fix for {issue.service}: Service restart")
                
                # For Vercel deployment, we can trigger a redeploy
                if self.config['maintenance']['auto_deploy']:
                    result = subprocess.run(['vercel', '--prod'], capture_output=True, text=True)
                    if result.returncode == 0:
                        logger.info("Successfully triggered auto-redeploy")
                        self.metrics['auto_fixes'] += 1
                        return True
                        
            elif "high" in issue.message.lower() and "memory" in issue.message.lower():
                logger.info("Attempting memory cleanup")
                # Force garbage collection and cleanup
                subprocess.run(['npm', 'run', 'cleanup'], capture_output=True)
                self.metrics['auto_fixes'] += 1
                return True
                
        except Exception as e:
            logger.error(f"Auto-fix failed for {issue.service}: {e}")
            
        return False

    async def send_alert(self, issue: HealthCheckResult):
        """Send alert notifications"""
        alert_message = f"""
        🚨 AiKara Alert - {issue.status.value.upper()}
        
        Service: {issue.service}
        Status: {issue.status.value}
        Message: {issue.message}
        Response Time: {issue.response_time:.2f}s
        Timestamp: {issue.timestamp}
        
        Please investigate immediately.
        """
        
        logger.critical(alert_message)
        self.metrics['alerts_sent'] += 1
        
        # Here you could integrate with external alerting systems:
        # - Slack webhooks
        # - Email notifications
        # - PagerDuty
        # - Discord webhooks
        
    async def comprehensive_health_check(self) -> List[HealthCheckResult]:
        """Run all health checks"""
        results = []
        
        logger.info("Starting comprehensive health check...")
        
        # Basic endpoint health
        main_check = await self.check_endpoint_health(
            self.config['endpoints']['main_app']
        )
        results.append(main_check)
        
        # Vietnamese lyrics API
        lyrics_check = await self.test_vietnamese_lyrics_api()
        results.append(lyrics_check)
        
        # Karaoke processing
        processing_check = await self.test_karaoke_processing()
        results.append(processing_check)
        
        # System resources
        system_check = await self.check_system_resources()
        results.append(system_check)
        
        # Automated tests (run less frequently)
        if self.should_run_tests():
            test_check = await self.run_automated_tests()
            results.append(test_check)
            
        return results

    def should_run_tests(self) -> bool:
        """Determine if automated tests should run"""
        if not self.config['testing']['run_tests']:
            return False
            
        # Run tests every N hours
        test_frequency = self.config['testing']['test_frequency']
        last_test = None
        
        for result in reversed(self.health_history):
            if result.service == "automated_tests":
                last_test = result.timestamp
                break
                
        if last_test is None:
            return True
            
        return datetime.now() - last_test > timedelta(hours=test_frequency)

    def calculate_error_rate(self, service: str, window_hours: int = 1) -> float:
        """Calculate error rate for a service over time window"""
        cutoff = datetime.now() - timedelta(hours=window_hours)
        recent_results = [
            r for r in self.health_history 
            if r.service == service and r.timestamp > cutoff
        ]
        
        if not recent_results:
            return 0.0
            
        failed = sum(1 for r in recent_results if r.status != HealthStatus.HEALTHY)
        return failed / len(recent_results)

    def get_service_status_summary(self) -> Dict[str, Any]:
        """Get overall service status summary"""
        services = {}
        
        for result in self.health_history[-50:]:  # Last 50 results
            service = result.service
            if service not in services:
                services[service] = {
                    'latest_status': result.status.value,
                    'latest_check': result.timestamp.isoformat(),
                    'avg_response_time': result.response_time,
                    'check_count': 1,
                    'error_count': 0 if result.status == HealthStatus.HEALTHY else 1
                }
            else:
                services[service]['latest_status'] = result.status.value
                services[service]['latest_check'] = result.timestamp.isoformat()
                services[service]['avg_response_time'] = (
                    services[service]['avg_response_time'] + result.response_time
                ) / 2
                services[service]['check_count'] += 1
                if result.status != HealthStatus.HEALTHY:
                    services[service]['error_count'] += 1
                    
        # Calculate error rates
        for service in services:
            services[service]['error_rate'] = (
                services[service]['error_count'] / services[service]['check_count']
            )
            
        return services

    async def maintenance_cycle(self):
        """Main maintenance cycle"""
        logger.info("AiKara Autonomous Maintenance Agent started")
        
        while True:
            try:
                # Run health checks
                results = await self.comprehensive_health_check()
                
                # Update metrics
                self.metrics['total_checks'] += len(results)
                
                # Process results
                critical_issues = []
                for result in results:
                    self.health_history.append(result)
                    
                    if result.status == HealthStatus.HEALTHY:
                        self.metrics['successful_checks'] += 1
                    else:
                        self.metrics['failed_checks'] += 1
                        
                        if result.status == HealthStatus.CRITICAL:
                            critical_issues.append(result)
                            
                            # Attempt auto-fix
                            if await self.attempt_auto_fix(result):
                                logger.info(f"Auto-fix successful for {result.service}")
                            else:
                                # Send alert if auto-fix failed or not attempted
                                await self.send_alert(result)
                                
                # Cleanup old history
                cutoff = datetime.now() - timedelta(days=self.config['maintenance']['log_retention'])
                self.health_history = [
                    r for r in self.health_history if r.timestamp > cutoff
                ]
                
                # Log summary
                summary = self.get_service_status_summary()
                logger.info(f"Health check complete. Services monitored: {len(summary)}")
                for service, status in summary.items():
                    logger.info(f"  {service}: {status['latest_status']} (error rate: {status['error_rate']:.1%})")
                    
                # Save status report
                await self.save_status_report(summary)
                
            except Exception as e:
                logger.error(f"Maintenance cycle error: {e}")
                
            # Wait for next check
            await asyncio.sleep(self.config['monitoring']['check_interval'])

    async def save_status_report(self, summary: Dict[str, Any]):
        """Save detailed status report"""
        report = {
            'timestamp': datetime.now().isoformat(),
            'metrics': self.metrics.copy(),
            'services': summary,
            'uptime': str(datetime.now() - self.metrics['uptime_start']),
            'agent_version': '1.0.0'
        }
        
        try:
            with open('/tmp/aikara_status_report.json', 'w') as f:
                json.dump(report, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Failed to save status report: {e}")

    def print_status_dashboard(self):
        """Print a simple status dashboard"""
        uptime = datetime.now() - self.metrics['uptime_start']
        success_rate = (
            self.metrics['successful_checks'] / max(self.metrics['total_checks'], 1)
        ) * 100
        
        dashboard = f"""
╔════════════════════════════════════════════════════════════════════════════════╗
║                         AiKara Maintenance Agent Status                        ║
╠════════════════════════════════════════════════════════════════════════════════╣
║ Uptime: {str(uptime).split('.')[0]:<20} │ Success Rate: {success_rate:.1f}%                    ║
║ Total Checks: {self.metrics['total_checks']:<15} │ Failed Checks: {self.metrics['failed_checks']:<15}         ║
║ Auto Fixes: {self.metrics['auto_fixes']:<17} │ Alerts Sent: {self.metrics['alerts_sent']:<17}           ║
╚════════════════════════════════════════════════════════════════════════════════╝
        """
        
        print(dashboard)

async def main():
    """Main entry point"""
    agent = AiKaraMaintenanceAgent()
    
    # Print initial status
    agent.print_status_dashboard()
    
    try:
        await agent.maintenance_cycle()
    except KeyboardInterrupt:
        logger.info("Maintenance agent stopped by user")
    except Exception as e:
        logger.error(f"Maintenance agent crashed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())