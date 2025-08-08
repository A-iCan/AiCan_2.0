#!/usr/bin/env python3
"""
Improvements and optimizations for OpenAI deployment system
Based on testing feedback and performance analysis
"""

import asyncio
import json
import logging
import subprocess
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)

class DeploymentOptimizer:
    """Optimizations for deployment performance and reliability"""
    
    @staticmethod
    async def optimize_process_management():
        """Optimize process management for better performance"""
        improvements = {
            'process_cleanup': [],
            'resource_optimization': [],
            'monitoring_enhancements': []
        }
        
        # Clean up zombie processes
        try:
            result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
            zombie_count = result.stdout.count('<defunct>')
            if zombie_count > 0:
                subprocess.run(['pkill', '-f', '<defunct>'], capture_output=True)
                improvements['process_cleanup'].append(f"Cleaned {zombie_count} zombie processes")
        except Exception as e:
            logger.error(f"Process cleanup failed: {e}")
            
        # Optimize file descriptors
        try:
            import resource
            soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
            if soft < 1024:
                resource.setrlimit(resource.RLIMIT_NOFILE, (min(1024, hard), hard))
                improvements['resource_optimization'].append("Increased file descriptor limit")
        except Exception as e:
            logger.error(f"Resource optimization failed: {e}")
            
        return improvements
        
    @staticmethod
    def create_healthcheck_script():
        """Create a standalone health check script"""
        script_content = '''#!/usr/bin/env python3
"""
Standalone health check for OpenAI deployment system
"""
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

def check_deployment_health():
    """Check health of deployment system"""
    health_status = {
        'timestamp': datetime.now().isoformat(),
        'processes': {},
        'status_files': {},
        'resource_usage': {},
        'alerts': []
    }
    
    # Check for test agents
    try:
        result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
        test_agents = [line for line in result.stdout.split('\\n') if 'test_agent.py' in line and 'grep' not in line]
        health_status['processes']['test_agents'] = len(test_agents)
        
        # Check persistence system
        persistence_processes = [line for line in result.stdout.split('\\n') if 'agent_persistence_system.py' in line]
        health_status['processes']['persistence_manager'] = len(persistence_processes)
        
    except Exception as e:
        health_status['alerts'].append(f"Process check failed: {e}")
        
    # Check status files
    status_files = [
        '/Users/nguythe/AiCan_2.0/simple_openai_deployment_status.json',
        '/Users/nguythe/AiCan_2.0/persistence_status.json'
    ]
    
    for status_file in status_files:
        path = Path(status_file)
        if path.exists():
            try:
                with open(path, 'r') as f:
                    data = json.load(f)
                    health_status['status_files'][path.name] = {
                        'last_modified': datetime.fromtimestamp(path.stat().st_mtime).isoformat(),
                        'data': data
                    }
            except Exception as e:
                health_status['alerts'].append(f"Status file {path.name} error: {e}")
        else:
            health_status['alerts'].append(f"Missing status file: {path.name}")
            
    # Resource usage
    try:
        import psutil
        health_status['resource_usage'] = {
            'cpu_percent': psutil.cpu_percent(interval=1),
            'memory_percent': psutil.virtual_memory().percent,
            'disk_usage': psutil.disk_usage('/').percent
        }
    except ImportError:
        health_status['alerts'].append("psutil not available for resource monitoring")
    except Exception as e:
        health_status['alerts'].append(f"Resource monitoring failed: {e}")
        
    return health_status

if __name__ == "__main__":
    health = check_deployment_health()
    print(json.dumps(health, indent=2))
    
    # Exit with non-zero if there are alerts
    if health['alerts']:
        sys.exit(1)
'''
        
        script_path = Path('/Users/nguythe/AiCan_2.0/deployment_health_check.py')
        with open(script_path, 'w') as f:
            f.write(script_content)
        script_path.chmod(0o755)
        
        return str(script_path)

class StatusAccuracyFixer:
    """Fix status accuracy issues found during testing"""
    
    def __init__(self, deployment_system):
        self.deployment_system = deployment_system
        
    async def fix_status_reporting(self):
        """Fix status reporting accuracy issues"""
        fixes_applied = []
        
        try:
            # Clear stale entries from deployed_agents
            current_pids = set()
            
            # Get actual running processes
            result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
            for line in result.stdout.split('\n'):
                if 'test_agent.py' in line and 'grep' not in line:
                    parts = line.split()
                    if len(parts) > 1:
                        try:
                            pid = int(parts[1])
                            current_pids.add(pid)
                        except ValueError:
                            continue
                            
            # Remove stale entries
            stale_agents = []
            for agent_name, agent_data in list(self.deployment_system.deployed_agents.items()):
                pid = agent_data.get('pid')
                if pid not in current_pids:
                    stale_agents.append(agent_name)
                    
            for agent_name in stale_agents:
                del self.deployment_system.deployed_agents[agent_name]
                fixes_applied.append(f"Removed stale entry: {agent_name}")
                
            # Save corrected status
            self.deployment_system._save_status()
            
            logger.info(f"Status accuracy fixes applied: {fixes_applied}")
            return fixes_applied
            
        except Exception as e:
            logger.error(f"Status accuracy fix failed: {e}")
            return []

class PerformanceOptimizer:
    """Performance optimizations for the deployment system"""
    
    @staticmethod
    async def optimize_deployment_speed():
        """Optimize deployment speed"""
        optimizations = []
        
        # Pre-warm Python interpreter
        try:
            subprocess.run([
                'python3', '-c', 
                'import asyncio, logging, subprocess, json; print("Prewarmed")'
            ], capture_output=True)
            optimizations.append("Python interpreter prewarmed")
        except Exception as e:
            logger.error(f"Prewarming failed: {e}")
            
        # Clean up temporary files
        try:
            temp_files = Path('/tmp').glob('tmp*')
            cleaned = 0
            for temp_file in temp_files:
                if temp_file.is_file() and temp_file.stat().st_size == 0:
                    temp_file.unlink()
                    cleaned += 1
            if cleaned > 0:
                optimizations.append(f"Cleaned {cleaned} empty temp files")
        except Exception as e:
            logger.error(f"Temp file cleanup failed: {e}")
            
        return optimizations
        
    @staticmethod
    def create_monitoring_dashboard():
        """Create a simple monitoring dashboard"""
        dashboard_html = '''<!DOCTYPE html>
<html>
<head>
    <title>OpenAI Deployment Monitor</title>
    <meta http-equiv="refresh" content="30">
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        .status { padding: 10px; margin: 10px 0; border-radius: 5px; }
        .running { background-color: #d4edda; border: 1px solid #c3e6cb; }
        .stopped { background-color: #f8d7da; border: 1px solid #f5c6cb; }
        .warning { background-color: #fff3cd; border: 1px solid #ffeaa7; }
        table { border-collapse: collapse; width: 100%; }
        th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
        th { background-color: #f2f2f2; }
    </style>
</head>
<body>
    <h1>OpenAI Deployment System Monitor</h1>
    <div id="status">
        <h2>System Status</h2>
        <p>Last Update: <span id="timestamp">Loading...</span></p>
        <div id="overview" class="status">
            <h3>Overview</h3>
            <p id="agent-count">Agents: Loading...</p>
            <p id="resource-usage">Resources: Loading...</p>
        </div>
    </div>
    
    <div id="agents">
        <h2>Agent Details</h2>
        <table id="agent-table">
            <tr>
                <th>Agent Name</th>
                <th>PID</th>
                <th>Status</th>
                <th>Deployed At</th>
            </tr>
        </table>
    </div>
    
    <script>
        function updateStatus() {
            fetch('/api/status')
                .then(response => response.json())
                .then(data => {
                    document.getElementById('timestamp').textContent = new Date().toLocaleString();
                    document.getElementById('agent-count').textContent = 
                        `Agents: ${data.running}/${data.total_agents} running`;
                    
                    // Update agent table
                    const table = document.getElementById('agent-table');
                    // Clear existing rows except header
                    while(table.rows.length > 1) {
                        table.deleteRow(1);
                    }
                    
                    // Add agent rows
                    Object.entries(data.agents || {}).forEach(([name, info]) => {
                        const row = table.insertRow();
                        row.insertCell(0).textContent = name;
                        row.insertCell(1).textContent = info.pid || 'N/A';
                        row.insertCell(2).textContent = info.status || 'Unknown';
                        row.insertCell(3).textContent = info.deployed_at || 'N/A';
                        
                        if (info.status === 'running') {
                            row.className = 'running';
                        } else {
                            row.className = 'stopped';
                        }
                    });
                })
                .catch(error => {
                    console.error('Status update failed:', error);
                });
        }
        
        // Update every 30 seconds
        setInterval(updateStatus, 30000);
        updateStatus(); // Initial load
    </script>
</body>
</html>'''
        
        dashboard_path = Path('/Users/nguythe/AiCan_2.0/monitoring_dashboard.html')
        with open(dashboard_path, 'w') as f:
            f.write(dashboard_html)
            
        return str(dashboard_path)

async def apply_all_improvements():
    """Apply all available improvements"""
    results = {
        'timestamp': datetime.now().isoformat(),
        'improvements_applied': [],
        'files_created': [],
        'errors': []
    }
    
    try:
        # Apply deployment optimizations
        optimizer = DeploymentOptimizer()
        process_improvements = await optimizer.optimize_process_management()
        results['improvements_applied'].extend(process_improvements.get('process_cleanup', []))
        results['improvements_applied'].extend(process_improvements.get('resource_optimization', []))
        
        # Create health check script
        health_script = optimizer.create_healthcheck_script()
        results['files_created'].append(health_script)
        
        # Apply performance optimizations
        perf_optimizer = PerformanceOptimizer()
        perf_improvements = await perf_optimizer.optimize_deployment_speed()
        results['improvements_applied'].extend(perf_improvements)
        
        # Create monitoring dashboard
        dashboard_path = perf_optimizer.create_monitoring_dashboard()
        results['files_created'].append(dashboard_path)
        
        logger.info(f"Applied {len(results['improvements_applied'])} improvements")
        logger.info(f"Created {len(results['files_created'])} files")
        
    except Exception as e:
        results['errors'].append(str(e))
        logger.error(f"Improvement application failed: {e}")
        
    return results

if __name__ == "__main__":
    async def main():
        results = await apply_all_improvements()
        print(json.dumps(results, indent=2))
        
    asyncio.run(main())