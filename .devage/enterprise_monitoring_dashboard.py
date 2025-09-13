#!/usr/bin/env python3
"""
Enterprise Cross-Terminal Monitoring Dashboard
Real-time quality metrics and performance tracking across S² terminals
"""

import asyncio
import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any
import subprocess
import logging

# Configure dashboard logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('EnterpriseDashboard')

class EnterpriseDashboard:
    """Real-time enterprise monitoring dashboard for S² terminals"""
    
    def __init__(self):
        self.dashboard_dir = Path('.devage/dashboard')
        self.dashboard_dir.mkdir(exist_ok=True)
        self.metrics_dir = Path('.devage/test_results')
        self.metrics_dir.mkdir(exist_ok=True)
        
    async def start_monitoring(self):
        """Start enterprise monitoring dashboard"""
        logger.info("🏢 Starting Enterprise Cross-Terminal Monitoring Dashboard")
        
        while True:
            try:
                # Collect metrics from all terminals
                terminal_metrics = await self._collect_terminal_metrics()
                
                # Generate dashboard data
                dashboard_data = await self._generate_dashboard_data(terminal_metrics)
                
                # Save dashboard state
                await self._save_dashboard_state(dashboard_data)
                
                # Display real-time status
                await self._display_dashboard(dashboard_data)
                
                # Wait before next update
                await asyncio.sleep(30)  # Update every 30 seconds
                
            except Exception as e:
                logger.error(f"Dashboard error: {e}")
                await asyncio.sleep(60)  # Wait longer on error
    
    async def _collect_terminal_metrics(self) -> Dict[str, Any]:
        """Collect metrics from all S² terminals"""
        terminal_metrics = {
            "T1_Tu": await self._collect_t1_metrics(),
            "T2_DevArch": await self._collect_t2_metrics(),
            "T3_DevAge": await self._collect_t3_metrics(),
            "T4_DevOps": await self._collect_t4_metrics()
        }
        
        return terminal_metrics
    
    async def _collect_t1_metrics(self) -> Dict[str, Any]:
        """Collect T1 Tu orchestration metrics"""
        try:
            # Check for Tu orchestration activity
            tu_processes = await self._count_processes(['tu', 'orchestrat'])
            
            # Check for recent orchestration events
            recent_events = await self._count_recent_files('state/events', minutes=60)
            
            return {
                "terminal": "T1_Tu",
                "status": "ACTIVE" if tu_processes > 0 else "STANDBY",
                "processes": tu_processes,
                "recent_events": recent_events,
                "last_activity": datetime.now().isoformat(),
                "health_score": 85 if tu_processes > 0 else 60
            }
        except Exception:
            return {"terminal": "T1_Tu", "status": "ERROR", "health_score": 0}
    
    async def _collect_t2_metrics(self) -> Dict[str, Any]:
        """Collect T2 DevArch architecture metrics"""
        try:
            # Run enterprise test suite for current metrics
            result = subprocess.run(
                ['python3', '.devage/run_88_tests.py'], 
                capture_output=True, text=True, timeout=120
            )
            
            # Parse test results
            if result.returncode == 0:
                output = result.stdout
                
                # Extract key metrics
                passed_match = None
                success_rate = 0
                enterprise_grade = False
                
                for line in output.split('\n'):
                    if 'Passed:' in line:
                        try:
                            passed_match = int(line.split('Passed:')[1].split()[0])
                        except:
                            pass
                    elif 'Success Rate:' in line:
                        try:
                            success_rate = float(line.split('Success Rate:')[1].split('%')[0])
                        except:
                            pass
                    elif 'Enterprise Grade: YES' in line:
                        enterprise_grade = True
                
                return {
                    "terminal": "T2_DevArch",
                    "status": "ACTIVE",
                    "test_results": {
                        "passed": passed_match or 0,
                        "total": 88,
                        "success_rate": success_rate,
                        "enterprise_grade": enterprise_grade
                    },
                    "last_test_run": datetime.now().isoformat(),
                    "health_score": min(100, success_rate) if success_rate > 0 else 75
                }
            else:
                return {
                    "terminal": "T2_DevArch", 
                    "status": "TEST_FAILURE",
                    "health_score": 30
                }
        except Exception:
            return {"terminal": "T2_DevArch", "status": "ERROR", "health_score": 0}
    
    async def _collect_t3_metrics(self) -> Dict[str, Any]:
        """Collect T3 DevAge development metrics"""
        try:
            # Check for DevAge processes
            devage_processes = await self._count_processes(['devage', 'agent'])
            
            # Check for recent development activity
            recent_commits = await self._count_recent_git_activity(hours=24)
            
            return {
                "terminal": "T3_DevAge",
                "status": "ACTIVE" if devage_processes > 0 else "STANDBY",
                "processes": devage_processes,
                "recent_commits": recent_commits,
                "last_activity": datetime.now().isoformat(),
                "health_score": min(100, devage_processes * 10 + recent_commits * 5)
            }
        except Exception:
            return {"terminal": "T3_DevAge", "status": "ERROR", "health_score": 0}
    
    async def _collect_t4_metrics(self) -> Dict[str, Any]:
        """Collect T4 DevOps operational metrics"""
        try:
            # Check system resources
            import psutil
            
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage("/")
            
            # Calculate operational health
            cpu_health = max(0, 100 - cpu_percent)
            memory_health = max(0, 100 - memory.percent)
            disk_health = (disk.free / disk.total) * 100
            
            overall_health = (cpu_health + memory_health + disk_health) / 3
            
            return {
                "terminal": "T4_DevOps",
                "status": "ACTIVE",
                "system_metrics": {
                    "cpu_percent": cpu_percent,
                    "memory_percent": memory.percent,
                    "disk_free_percent": disk_health
                },
                "health_score": round(overall_health, 1),
                "last_check": datetime.now().isoformat()
            }
        except Exception:
            return {"terminal": "T4_DevOps", "status": "ERROR", "health_score": 0}
    
    async def _count_processes(self, keywords: List[str]) -> int:
        """Count processes matching keywords"""
        try:
            result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
            if result.returncode == 0:
                count = 0
                for line in result.stdout.split('\n'):
                    if any(keyword.lower() in line.lower() for keyword in keywords):
                        count += 1
                return count
            return 0
        except Exception:
            return 0
    
    async def _count_recent_files(self, directory: str, minutes: int) -> int:
        """Count files modified in the last N minutes"""
        try:
            dir_path = Path(directory)
            if not dir_path.exists():
                return 0
            
            cutoff_time = datetime.now() - timedelta(minutes=minutes)
            count = 0
            
            for file_path in dir_path.rglob('*'):
                if file_path.is_file():
                    mod_time = datetime.fromtimestamp(file_path.stat().st_mtime)
                    if mod_time > cutoff_time:
                        count += 1
            
            return count
        except Exception:
            return 0
    
    async def _count_recent_git_activity(self, hours: int) -> int:
        """Count recent git commits"""
        try:
            since_time = datetime.now() - timedelta(hours=hours)
            since_str = since_time.strftime('%Y-%m-%d %H:%M:%S')
            
            result = subprocess.run(
                ['git', 'log', f'--since={since_str}', '--oneline'],
                capture_output=True, text=True
            )
            
            if result.returncode == 0:
                return len([line for line in result.stdout.split('\n') if line.strip()])
            return 0
        except Exception:
            return 0
    
    async def _generate_dashboard_data(self, terminal_metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive dashboard data"""
        
        # Calculate overall system health
        health_scores = [metrics.get('health_score', 0) for metrics in terminal_metrics.values()]
        overall_health = sum(health_scores) / len(health_scores) if health_scores else 0
        
        # Determine system status
        if overall_health >= 90:
            system_status = "EXCELLENT"
        elif overall_health >= 75:
            system_status = "GOOD"
        elif overall_health >= 50:
            system_status = "ACCEPTABLE"
        else:
            system_status = "NEEDS_ATTENTION"
        
        # Count active terminals
        active_terminals = len([m for m in terminal_metrics.values() if m.get('status') == 'ACTIVE'])
        
        return {
            "dashboard": {
                "timestamp": datetime.now().isoformat(),
                "system_status": system_status,
                "overall_health": round(overall_health, 1),
                "active_terminals": active_terminals,
                "total_terminals": len(terminal_metrics)
            },
            "terminals": terminal_metrics,
            "enterprise_metrics": {
                "test_coverage": terminal_metrics.get('T2_DevArch', {}).get('test_results', {}).get('success_rate', 0),
                "enterprise_grade": terminal_metrics.get('T2_DevArch', {}).get('test_results', {}).get('enterprise_grade', False),
                "quality_score": overall_health
            }
        }
    
    async def _save_dashboard_state(self, dashboard_data: Dict[str, Any]):
        """Save current dashboard state"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        dashboard_file = self.dashboard_dir / f"dashboard_state_{timestamp}.json"
        
        with open(dashboard_file, 'w') as f:
            json.dump(dashboard_data, f, indent=2)
        
        # Keep only last 24 hours of dashboard states
        cutoff_time = datetime.now() - timedelta(hours=24)
        for old_file in self.dashboard_dir.glob('dashboard_state_*.json'):
            try:
                file_time_str = old_file.stem.split('_')[-2] + '_' + old_file.stem.split('_')[-1]
                file_time = datetime.strptime(file_time_str, '%Y%m%d_%H%M%S')
                if file_time < cutoff_time:
                    old_file.unlink()
            except:
                continue
    
    async def _display_dashboard(self, dashboard_data: Dict[str, Any]):
        """Display real-time dashboard"""
        print("\n" + "="*80)
        print("🏢 ENTERPRISE S² CROSS-TERMINAL MONITORING DASHBOARD")
        print("="*80)
        
        dashboard = dashboard_data['dashboard']
        print(f"📊 System Status: {dashboard['system_status']}")
        print(f"💚 Overall Health: {dashboard['overall_health']}%")
        print(f"🖥️ Active Terminals: {dashboard['active_terminals']}/{dashboard['total_terminals']}")
        print(f"🕐 Last Update: {dashboard['timestamp']}")
        
        print(f"\n📋 Terminal Status:")
        for terminal_name, metrics in dashboard_data['terminals'].items():
            status_emoji = "✅" if metrics.get('status') == 'ACTIVE' else "⚠️" if metrics.get('status') == 'STANDBY' else "❌"
            health = metrics.get('health_score', 0)
            print(f"  {status_emoji} {terminal_name}: {metrics.get('status', 'UNKNOWN')} (Health: {health}%)")
            
            # Show specific metrics for T2
            if terminal_name == 'T2_DevArch' and 'test_results' in metrics:
                test_results = metrics['test_results']
                enterprise_emoji = "🏆" if test_results.get('enterprise_grade') else "🔧"
                print(f"    {enterprise_emoji} Tests: {test_results.get('passed', 0)}/88 ({test_results.get('success_rate', 0)}%)")
        
        enterprise = dashboard_data['enterprise_metrics']
        print(f"\n🏢 Enterprise Metrics:")
        print(f"  📊 Test Coverage: {enterprise['test_coverage']}%")
        print(f"  🏆 Enterprise Grade: {'YES' if enterprise['enterprise_grade'] else 'NO'}")
        print(f"  💎 Quality Score: {enterprise['quality_score']}%")
        
        print("="*80)

# Dashboard CLI
async def main():
    """Main dashboard execution"""
    dashboard = EnterpriseDashboard()
    
    print("🏢 Enterprise S² Monitoring Dashboard Starting...")
    print("📊 Real-time metrics collection active")
    print("🔄 Dashboard updates every 30 seconds")
    print("Press Ctrl+C to stop monitoring")
    
    try:
        await dashboard.start_monitoring()
    except KeyboardInterrupt:
        print("\n\n🛑 Enterprise monitoring dashboard stopped")
        print("📋 Final dashboard state saved")

if __name__ == "__main__":
    asyncio.run(main())