#!/usr/bin/env python3
"""
Continuous Agent Health Monitor

Runs periodically to verify agent health and alert on issues.
Can be run via cron or systemd timer.

Usage:
    python3 scripts/monitor_agent_health.py --alert-on-down
    python3 scripts/monitor_agent_health.py --report-only

Cron example:
    */5 * * * * cd /Users/nguythe/AiCan_2.0 && python3 scripts/monitor_agent_health.py --alert-on-down
"""

import argparse
import json
import psutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List


class AgentHealthMonitor:
    """Monitors agent health and generates alerts"""

    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.health_log = project_root / 'logs' / 'agent_health.jsonl'
        self.health_log.parent.mkdir(parents=True, exist_ok=True)

    def check_agent_health(self) -> Dict:
        """Run health checks on all agents"""
        health_report = {
            'timestamp': datetime.now().isoformat(),
            'agents': {},
            'summary': {
                'total': 0,
                'running': 0,
                'functional': 0,
                'broken': 0
            }
        }

        # Known agents to monitor
        agents_to_monitor = [
            ('MonetizationAgent', 'aican.agents.monetization_agent'),
            ('FacebookAgent', 'aican.agents.social.facebook_agent'),
            ('InstagramAgent', 'aican.agents.social.instagram_agent'),
        ]

        for agent_name, module_path in agents_to_monitor:
            health_report['summary']['total'] += 1

            agent_health = {
                'name': agent_name,
                'module': module_path,
                'checks': {}
            }

            # Check 1: Process running
            is_running = self._check_process_running(agent_name)
            agent_health['checks']['process_running'] = is_running

            if is_running:
                health_report['summary']['running'] += 1

            # Check 2: Can import
            is_importable = self._check_importable(module_path, agent_name)
            agent_health['checks']['importable'] = is_importable

            if is_importable:
                health_report['summary']['functional'] += 1
            else:
                health_report['summary']['broken'] += 1

            # Overall status
            if is_running and is_importable:
                agent_health['status'] = 'HEALTHY'
            elif is_importable and not is_running:
                agent_health['status'] = 'NOT_DEPLOYED'
            else:
                agent_health['status'] = 'BROKEN'

            health_report['agents'][agent_name] = agent_health

        return health_report

    def _check_process_running(self, agent_name: str) -> bool:
        """Check if agent process is running"""
        for proc in psutil.process_iter(['cmdline']):
            try:
                cmdline = proc.info.get('cmdline') or []
                cmdline_str = ' '.join(cmdline).lower()
                if 'python' in cmdline_str and agent_name.lower() in cmdline_str:
                    return True
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return False

    def _check_importable(self, module_path: str, agent_name: str) -> bool:
        """Check if agent can be imported"""
        test_code = f"""
import sys
sys.path.insert(0, '{self.project_root}')
try:
    from {module_path} import {agent_name}
    agent = {agent_name}()
    print('OK')
except Exception as e:
    print(f'FAIL: {{e}}')
    sys.exit(1)
"""
        try:
            result = subprocess.run(
                ['python3', '-c', test_code],
                capture_output=True,
                text=True,
                timeout=10
            )
            return result.returncode == 0 and 'OK' in result.stdout
        except:
            return False

    def log_health(self, health_report: Dict):
        """Append health report to log file"""
        with open(self.health_log, 'a') as f:
            f.write(json.dumps(health_report) + '\n')

    def generate_alert(self, health_report: Dict) -> str:
        """Generate alert message if issues detected"""
        alerts = []

        # Alert if no agents running
        if health_report['summary']['running'] == 0:
            alerts.append("🚨 CRITICAL: 0 agents running (all agents down)")

        # Alert for broken agents
        if health_report['summary']['broken'] > 0:
            broken_agents = [
                name for name, agent in health_report['agents'].items()
                if agent['status'] == 'BROKEN'
            ]
            alerts.append(f"⚠️  WARNING: {len(broken_agents)} broken agents: {', '.join(broken_agents)}")

        # Alert for not deployed but functional
        not_deployed = [
            name for name, agent in health_report['agents'].items()
            if agent['status'] == 'NOT_DEPLOYED'
        ]
        if not_deployed:
            alerts.append(f"ℹ️  INFO: {len(not_deployed)} functional but not deployed: {', '.join(not_deployed)}")

        if alerts:
            return '\n'.join([
                f"# Agent Health Alert - {health_report['timestamp']}",
                "",
                *alerts,
                "",
                f"Total agents: {health_report['summary']['total']}",
                f"Running: {health_report['summary']['running']}",
                f"Functional: {health_report['summary']['functional']}",
                f"Broken: {health_report['summary']['broken']}",
            ])
        return ""


def main():
    parser = argparse.ArgumentParser(description='Monitor agent health')
    parser.add_argument('--alert-on-down', action='store_true',
                        help='Generate alert if agents are down')
    parser.add_argument('--report-only', action='store_true',
                        help='Just generate report, no alerts')
    args = parser.parse_args()

    project_root = Path(__file__).parent.parent
    monitor = AgentHealthMonitor(project_root)

    # Run health check
    health_report = monitor.check_agent_health()

    # Log results
    monitor.log_health(health_report)

    # Print report
    print(json.dumps(health_report, indent=2))

    # Generate alerts if requested
    if args.alert_on_down or not args.report_only:
        alert = monitor.generate_alert(health_report)
        if alert:
            print("\n" + alert)

            # Exit with error code if critical
            if health_report['summary']['running'] == 0:
                sys.exit(1)

    sys.exit(0)


if __name__ == '__main__':
    main()
