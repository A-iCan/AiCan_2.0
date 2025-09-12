#!/usr/bin/env python3
"""
Unified Agent Status Dashboard - Enterprise Grade Truth Verification
Provides real-time agent status without hallucinations or false reporting
"""

import json
import psutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any

class UnifiedAgentStatus:
    """Truth-verified agent status system"""
    
    def __init__(self):
        self.known_agents = {
            'continuous_verification_agent': {
                'search_pattern': 'continuous_verification_agent.py',
                'type': 'anti_hallucination',
                'description': 'Continuous verification and hallucination detection'
            },
            '0bs_agent': {
                'search_pattern': '0bs_agent.py',
                'type': 'observability',
                'description': '0 Bullshit Agent - Real-time monitoring and truth verification'
            },
            'tu_master_orchestrator': {
                'search_pattern': 'tu_orchestrator',
                'type': 'orchestration',
                'description': 'Tu Master Orchestrator for command authority'
            }
        }
    
    def get_real_agent_status(self) -> Dict[str, Any]:
        """Get actual agent status using system verification"""
        status = {
            'timestamp': datetime.now().isoformat(),
            'scan_method': 'psutil_process_verification',
            'agents': {},
            'summary': {
                'total_running': 0,
                'total_registered': len(self.known_agents),
                'discrepancies_detected': []
            }
        }
        
        # Scan actual running processes
        running_agents = []
        for proc in psutil.process_iter(['pid', 'name', 'cmdline', 'cpu_percent', 'memory_percent']):
            try:
                if proc.info['cmdline']:
                    cmdline = ' '.join(proc.info['cmdline'])
                    for agent_name, agent_config in self.known_agents.items():
                        if agent_config['search_pattern'] in cmdline:
                            agent_data = {
                                'name': agent_name,
                                'pid': proc.info['pid'],
                                'status': 'running',
                                'cpu_percent': proc.info['cpu_percent'],
                                'memory_percent': proc.info['memory_percent'],
                                'cmdline': cmdline,
                                'type': agent_config['type'],
                                'description': agent_config['description']
                            }
                            status['agents'][agent_name] = agent_data
                            running_agents.append(agent_name)
                            break
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        
        # Check for agents that should be running but aren't
        for agent_name, agent_config in self.known_agents.items():
            if agent_name not in status['agents']:
                status['agents'][agent_name] = {
                    'name': agent_name,
                    'pid': None,
                    'status': 'not_running',
                    'type': agent_config['type'],
                    'description': agent_config['description']
                }
        
        status['summary']['total_running'] = len(running_agents)
        
        # Compare with persistence status if available
        persistence_file = Path('.devage/persistence_status.json')
        if persistence_file.exists():
            try:
                with open(persistence_file) as f:
                    persistence_data = json.load(f)
                    reported_running = persistence_data.get('running_agents', 0)
                    actual_running = status['summary']['total_running']
                    
                    if reported_running != actual_running:
                        discrepancy = f"Persistence reports {reported_running} agents, actual count is {actual_running}"
                        status['summary']['discrepancies_detected'].append(discrepancy)
            except Exception as e:
                status['summary']['discrepancies_detected'].append(f"Failed to read persistence status: {e}")
        
        return status
    
    def get_services_status(self) -> Dict[str, Any]:
        """Get status of monitored services"""
        services = {
            's2_dashboard': {'port': 9004, 'endpoint': '/health'},
            's2_research_hub': {'port': 9014, 'endpoint': '/health'}
        }
        
        service_status = {}
        for service_name, config in services.items():
            try:
                result = subprocess.run([
                    'curl', '-s', '-f', '--max-time', '5',
                    f"http://localhost:{config['port']}{config['endpoint']}"
                ], capture_output=True, text=True)
                
                if result.returncode == 0:
                    service_status[service_name] = {
                        'status': 'healthy',
                        'port': config['port'],
                        'response_available': True
                    }
                else:
                    service_status[service_name] = {
                        'status': 'unhealthy',
                        'port': config['port'],
                        'error': 'connection_failed'
                    }
            except Exception as e:
                service_status[service_name] = {
                    'status': 'error',
                    'port': config['port'],
                    'error': str(e)
                }
        
        return service_status
    
    def generate_status_report(self) -> Dict[str, Any]:
        """Generate comprehensive status report"""
        agent_status = self.get_real_agent_status()
        service_status = self.get_services_status()
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'report_type': 'unified_truth_verification',
            'agents': agent_status,
            'services': service_status,
            'system_health': {
                'memory_percent': psutil.virtual_memory().percent,
                'cpu_percent': psutil.cpu_percent(),
                'disk_percent': psutil.disk_usage('/').percent
            }
        }
        
        # Save report
        report_file = Path('.devage/unified_status_report.json')
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        return report
    
    def print_status_dashboard(self):
        """Print formatted status dashboard"""
        report = self.generate_status_report()
        
        print("\n" + "="*60)
        print("🎯 UNIFIED AGENT STATUS DASHBOARD - TRUTH VERIFIED")
        print("="*60)
        print(f"📅 Timestamp: {report['timestamp']}")
        print(f"🔍 Verification Method: Process scanning + Service health checks")
        
        print("\n📊 AGENT STATUS:")
        agent_data = report['agents']
        running_count = agent_data['summary']['total_running']
        total_count = agent_data['summary']['total_registered']
        
        print(f"   Running: {running_count}/{total_count} agents")
        
        for agent_name, agent_info in agent_data['agents'].items():
            status_icon = "✅" if agent_info['status'] == 'running' else "❌"
            pid_info = f"PID: {agent_info['pid']}" if agent_info['pid'] else "Not Running"
            print(f"   {status_icon} {agent_name}: {pid_info}")
            print(f"      Type: {agent_info['type']} - {agent_info['description']}")
        
        # Show discrepancies
        if agent_data['summary']['discrepancies_detected']:
            print("\n🚨 DISCREPANCIES DETECTED:")
            for discrepancy in agent_data['summary']['discrepancies_detected']:
                print(f"   ⚠️  {discrepancy}")
        
        print("\n🌐 SERVICE STATUS:")
        for service_name, service_info in report['services'].items():
            status_icon = "✅" if service_info['status'] == 'healthy' else "❌"
            print(f"   {status_icon} {service_name}: {service_info['status']} (Port {service_info['port']})")
        
        print(f"\n💻 SYSTEM RESOURCES:")
        sys_health = report['system_health']
        print(f"   Memory: {sys_health['memory_percent']:.1f}%")
        print(f"   CPU: {sys_health['cpu_percent']:.1f}%") 
        print(f"   Disk: {sys_health['disk_percent']:.1f}%")
        
        print("="*60)

if __name__ == "__main__":
    dashboard = UnifiedAgentStatus()
    dashboard.print_status_dashboard()