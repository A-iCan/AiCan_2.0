"""
System Recovery Procedures for AiCan 2.0

Provides automated recovery procedures for common system issues.
Includes memory cleanup, process recovery, and system optimization.
"""
import os
import sys
import psutil
import asyncio
import logging
import subprocess
import gc
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional
logging.basicConfig(level=logging.INFO, format=
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class SystemRecovery:
    """Automated system recovery procedures"""

    def __init__(self):
        self.base_path = Path('/Users/nguythe/AiCan_2.0')
        self.recovery_log = self.base_path / 'logs' / 'recovery.log'
        self.recovery_log.parent.mkdir(parents=True, exist_ok=True)
        sys.path.append(str(self.base_path))

    async def run_full_recovery(self):
        """Execute complete system recovery procedure"""
        logger.info('=== Starting System Recovery ===')
        recovery_report = {'timestamp': datetime.now().isoformat(),
            'actions': [], 'before_metrics': self.collect_metrics(),
            'success': True}
        try:
            killed = await self.kill_zombie_processes()
            recovery_report['actions'].append({'action': 'kill_zombies',
                'killed_count': killed, 'status': 'success'})
            freed = await self.force_memory_cleanup()
            recovery_report['actions'].append({'action': 'memory_cleanup',
                'memory_freed_mb': freed, 'status': 'success'})
            cleared = await self.clear_large_logs()
            recovery_report['actions'].append({'action': 'clear_logs',
                'files_cleared': cleared, 'status': 'success'})
            restarted = await self.restart_critical_processes()
            recovery_report['actions'].append({'action':
                'restart_processes', 'processes_restarted': restarted,
                'status': 'success'})
            optimized = await self.optimize_system_settings()
            recovery_report['actions'].append({'action':
                'optimize_settings', 'optimizations': optimized, 'status':
                'success'})
            cleaned = await self.clean_temp_files()
            recovery_report['actions'].append({'action': 'clean_temp',
                'files_removed': cleaned, 'status': 'success'})
        except Exception as e:
            logger.error(f'Recovery failed: {e}')
            recovery_report['success'] = False
            recovery_report['error'] = str(e)
        recovery_report['after_metrics'] = self.collect_metrics()
        before = recovery_report['before_metrics']
        after = recovery_report['after_metrics']
        recovery_report['improvements'] = {'memory_freed_percent': before[
            'memory_percent'] - after['memory_percent'],
            'cpu_reduction_percent': before['cpu_percent'] - after[
            'cpu_percent'], 'processes_recovered': len(after[
            'running_processes']) - len(before['running_processes'])}
        self.save_recovery_report(recovery_report)
        logger.info('=== System Recovery Complete ===')
        return recovery_report

    def collect_metrics(self) ->Dict[str, Any]:
        """Collect current system metrics"""
        memory = psutil.virtual_memory()
        cpu = psutil.cpu_percent(interval=1)
        running_processes = []
        critical_processes = ['enhanced_health_monitor',
            'start_tu_agent_simple', 'deploy_code_improver',
            'workflow_manager', 'realtime_performance_dashboard']
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                cmdline = ' '.join(proc.info['cmdline'] or [])
                for critical in critical_processes:
                    if critical in cmdline:
                        running_processes.append({'name': critical, 'pid':
                            proc.info['pid']})
                        break
            except:
                continue
        return {'timestamp': datetime.now().isoformat(), 'memory_percent':
            memory.percent, 'memory_used_gb': memory.used / 1024 ** 3,
            'cpu_percent': cpu, 'running_processes': running_processes}

    async def kill_zombie_processes(self) ->int:
        """Kill zombie and stuck processes"""
        logger.info('Killing zombie processes...')
        killed_count = 0
        stuck_patterns = ['run_tu_supervisor.py', 'python3.*timeout', 'defunct'
            ]
        for proc in psutil.process_iter(['pid', 'name', 'cmdline', 'status']):
            try:
                if proc.info['status'] == 'zombie':
                    proc.kill()
                    killed_count += 1
                    logger.info(f"Killed zombie process: {proc.info['pid']}")
                    continue
                cmdline = ' '.join(proc.info['cmdline'] or [])
                for pattern in stuck_patterns:
                    if pattern in cmdline:
                        if 'start_tu_agent_simple' not in cmdline:
                            proc.terminate()
                            killed_count += 1
                            logger.info(
                                f'Terminated stuck process: {cmdline[:100]}')
                            break
            except Exception as e:
                logger.debug(f'Error checking process: {e}')
        return killed_count

    async def force_memory_cleanup(self) ->float:
        """Force aggressive memory cleanup"""
        logger.info('Forcing memory cleanup...')
        before_memory = psutil.virtual_memory().used
        gc.collect(2)
        sys.modules.clear()
        try:
            from aican.optimization.memory_manager import memory_manager
            if hasattr(memory_manager, 'optimize_memory'):
                result = await memory_manager.optimize_memory()
                logger.info(
                    f"Memory manager freed: {result.get('memory_freed_mb', 0)} MB"
                    )
        except:
            pass
        try:
            import ctypes
            libc = ctypes.CDLL('libc.dylib')
            libc.malloc_trim(0)
        except:
            pass
        after_memory = psutil.virtual_memory().used
        freed_mb = (before_memory - after_memory) / (1024 * 1024)
        return freed_mb

    async def clear_large_logs(self) ->int:
        """Clear log files that are too large"""
        logger.info('Clearing large log files...')
        cleared_count = 0
        max_log_size = 100 * 1024 * 1024
        log_dirs = [self.base_path / 'logs', self.base_path / 'logs' /
            'monitoring', self.base_path / 'deployment' / 'logs']
        for log_dir in log_dirs:
            if not log_dir.exists():
                continue
            for log_file in log_dir.glob('*.log'):
                try:
                    size = log_file.stat().st_size
                    if size > max_log_size:
                        with open(log_file, 'r') as f:
                            lines = f.readlines()
                        with open(log_file, 'w') as f:
                            f.writelines(lines[-1000:])
                        cleared_count += 1
                        logger.info(
                            f'Truncated large log: {log_file.name} ({size / 1024 / 1024:.1f}MB)'
                            )
                except Exception as e:
                    logger.error(f'Error clearing log {log_file}: {e}')
        return cleared_count

    async def restart_critical_processes(self) ->List[str]:
        """Restart critical processes that are not running"""
        logger.info('Restarting critical processes...')
        restarted = []
        processes = [{'name': 'enhanced_health_monitor', 'check':
            'enhanced_health_monitor.py', 'start':
            'python3 enhanced_health_monitor.py > logs/monitoring/enhanced_health_monitor_recovery.log 2>&1 &'
            }, {'name': 'tu_agent', 'check': 'start_tu_agent_simple.py',
            'start':
            'python3 start_tu_agent_simple.py > logs/tu_agent_recovery.log 2>&1 &'
            }, {'name': 'dashboard', 'check':
            'realtime_performance_dashboard.py', 'start':
            'python3 realtime_performance_dashboard.py > logs/dashboard_recovery.log 2>&1 &'
            }]
        for proc_config in processes:
            running = False
            for proc in psutil.process_iter(['cmdline']):
                try:
                    cmdline = ' '.join(proc.info['cmdline'] or [])
                    if proc_config['check'] in cmdline:
                        running = True
                        break
                except:
                    continue
            if not running:
                try:
                    subprocess.Popen(proc_config['start'], shell=True, cwd=
                        self.base_path)
                    restarted.append(proc_config['name'])
                    logger.info(f"Restarted: {proc_config['name']}")
                    await asyncio.sleep(2)
                except Exception as e:
                    logger.error(
                        f"Failed to restart {proc_config['name']}: {e}")
        return restarted

    async def optimize_system_settings(self) ->Dict[str, Any]:
        """Optimize system settings for better performance"""
        logger.info('Optimizing system settings...')
        optimizations = {}
        try:
            config_file = (self.base_path / 'config' /
                'enhanced_health_monitor.json')
            if config_file.exists():
                with open(config_file, 'r') as f:
                    config = json.load(f)
                memory = psutil.virtual_memory()
                if memory.percent > 80:
                    config['thresholds']['memory_percent'] = 70
                    config['memory_optimization_interval'] = 180
                with open(config_file, 'w') as f:
                    json.dump(config, f, indent=2)
                optimizations['memory_thresholds'] = 'adjusted'
        except Exception as e:
            logger.error(f'Failed to update config: {e}')
        try:
            import shutil
            pycache_dirs = list(self.base_path.rglob('__pycache__'))
            for pycache in pycache_dirs:
                shutil.rmtree(pycache)
            optimizations['pycache_cleaned'] = len(pycache_dirs)
        except:
            pass
        return optimizations

    async def clean_temp_files(self) ->int:
        """Clean temporary files"""
        logger.info('Cleaning temporary files...')
        cleaned_count = 0
        temp_patterns = ['*.tmp', '*.pyc', '.DS_Store', '*.log.old',
            'checkpoint_*.json']
        for pattern in temp_patterns:
            for temp_file in self.base_path.rglob(pattern):
                try:
                    if 'checkpoint' in str(temp_file):
                        age = datetime.now().timestamp() - temp_file.stat(
                            ).st_mtime
                        if age < 3600:
                            continue
                    temp_file.unlink()
                    cleaned_count += 1
                except:
                    pass
        return cleaned_count

    def save_recovery_report(self, report: Dict[str, Any]):
        """Save recovery report"""
        report_file = (self.base_path / 'logs' /
            f"recovery_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        logger.info(f'Recovery report saved to: {report_file}')
        latest_file = self.base_path / 'logs' / 'latest_recovery_report.json'
        with open(latest_file, 'w') as f:
            json.dump(report, f, indent=2)


async def main():
    """Run system recovery"""
    recovery = SystemRecovery()
    report = await recovery.run_full_recovery()
    print('\n=== Recovery Summary ===')
    print(f"Success: {report['success']}")
    print(
        f"Memory freed: {report['improvements']['memory_freed_percent']:.1f}%")
    print(
        f"CPU reduction: {report['improvements']['cpu_reduction_percent']:.1f}%"
        )
    print(
        f"Processes recovered: {report['improvements']['processes_recovered']}"
        )
    if report['actions']:
        print('\nActions taken:')
        for action in report['actions']:
            print(f"  - {action['action']}: {action['status']}")


if __name__ == '__main__':
    asyncio.run(main())
