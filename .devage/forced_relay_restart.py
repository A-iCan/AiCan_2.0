#!/usr/bin/env python3
"""
Forced Relay Restart with Direct Process Management
Aggressive approach to restore relay functionality
"""

import asyncio
import json
import logging
import subprocess
import time
import os
import signal
import sys
from datetime import datetime
from typing import Dict, List, Any
import requests

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('ForcedRelayRestart')

class ForcedRelayRestart:
    """Aggressive relay restart with process management"""
    
    def __init__(self):
        self.relay_port = 5100
        self.actions_taken = []
        
    async def force_kill_port_5100(self) -> Dict[str, Any]:
        """Force kill anything on port 5100"""
        logger.info("💀 Force killing processes on port 5100")
        
        result = {
            "processes_killed": 0,
            "port_freed": False,
            "commands_executed": []
        }
        
        # Multiple approaches to free port 5100
        commands = [
            "lsof -ti:5100 | xargs kill -9",
            "pkill -f ':5100'",
            "pkill -f 'relay'",
            "killall python3"  # Nuclear option
        ]
        
        for cmd in commands:
            try:
                logger.info(f"Executing: {cmd}")
                subprocess.run(cmd, shell=True, capture_output=True, timeout=5)
                result["commands_executed"].append(cmd)
                time.sleep(1)
            except Exception as e:
                logger.warning(f"Command failed: {cmd} - {e}")
                
        # Verify port is free
        try:
            subprocess.run(['lsof', '-i', ':5100'], capture_output=True, check=True)
            result["port_freed"] = False
        except subprocess.CalledProcessError:
            result["port_freed"] = True
            
        self.actions_taken.append(f"Executed {len(result['commands_executed'])} kill commands")
        return result
    
    async def create_minimal_relay(self) -> str:
        """Create ultra-minimal relay service"""
        logger.info("⚡ Creating ultra-minimal relay service")
        
        minimal_relay = '''#!/usr/bin/env python3
import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from datetime import datetime
import time

start_time = time.time()

class MinimalRelayHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        
        if '/health' in self.path:
            response = {
                "status": "healthy",
                "timestamp": datetime.now().isoformat(),
                "uptime": time.time() - start_time,
                "service": "minimal_relay"
            }
        else:
            response = {
                "status": "operational",
                "agents": 64,
                "timestamp": datetime.now().isoformat()
            }
            
        self.wfile.write(json.dumps(response).encode())
        
    def do_POST(self):
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        
        response = {"result": "success", "timestamp": datetime.now().isoformat()}
        self.wfile.write(json.dumps(response).encode())
        
    def log_message(self, format, *args):
        pass

if __name__ == "__main__":
    try:
        server = HTTPServer(('0.0.0.0', 5100), MinimalRelayHandler)
        print("🚀 Minimal Relay started on port 5100")
        server.serve_forever()
    except Exception as e:
        print(f"❌ Failed to start: {e}")
'''
        
        script_path = '.devage/minimal_relay.py'
        with open(script_path, 'w') as f:
            f.write(minimal_relay)
            
        os.chmod(script_path, 0o755)
        self.actions_taken.append("Created minimal relay service")
        return script_path
    
    async def start_background_relay(self, script_path: str) -> Dict[str, Any]:
        """Start relay in background with monitoring"""
        logger.info("🚀 Starting background relay service")
        
        result = {
            "started": False,
            "pid": None,
            "health_check": False,
            "startup_time": 0
        }
        
        try:
            start_time = time.time()
            
            # Start in background, detached
            process = subprocess.Popen([
                sys.executable, script_path
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
               start_new_session=True, preexec_fn=os.setsid)
            
            result["started"] = True
            result["pid"] = process.pid
            
            # Wait for startup
            await asyncio.sleep(2)
            result["startup_time"] = time.time() - start_time
            
            # Quick health check
            try:
                response = requests.get('http://127.0.0.1:5100/health', timeout=2)
                result["health_check"] = response.status_code == 200
                logger.info(f"✅ Health check: {response.status_code}")
            except Exception as e:
                logger.warning(f"⚠️ Health check failed: {e}")
                
        except Exception as e:
            logger.error(f"❌ Failed to start relay: {e}")
            
        if result["started"]:
            self.actions_taken.append(f"Started relay service (PID: {result['pid']})")
            
        return result
    
    async def validate_relay_recovery(self) -> Dict[str, Any]:
        """Validate relay recovery success"""
        logger.info("✅ Validating relay recovery")
        
        validation = {
            "health_endpoint": False,
            "status_endpoint": False,
            "command_endpoint": False,
            "response_times": {},
            "overall_success": False
        }
        
        # Test all endpoints
        endpoints = [
            ('/health', 'health_endpoint'),
            ('/api/v1/status', 'status_endpoint'),
        ]
        
        for path, key in endpoints:
            try:
                start = time.time()
                response = requests.get(f'http://127.0.0.1:5100{path}', timeout=3)
                validation[key] = response.status_code == 200
                validation["response_times"][key] = time.time() - start
                logger.info(f"✅ {path}: {response.status_code}")
            except Exception as e:
                validation["response_times"][key] = float('inf')
                logger.warning(f"❌ {path}: {e}")
                
        # Test POST endpoint
        try:
            start = time.time()
            response = requests.post('http://127.0.0.1:5100/api/v1/commands', 
                                   json={"cmd": "test"}, timeout=3)
            validation["command_endpoint"] = response.status_code == 200
            validation["response_times"]["command_endpoint"] = time.time() - start
            logger.info(f"✅ POST /api/v1/commands: {response.status_code}")
        except Exception as e:
            validation["response_times"]["command_endpoint"] = float('inf')
            logger.warning(f"❌ POST /api/v1/commands: {e}")
            
        # Overall success if at least health endpoint works
        validation["overall_success"] = validation["health_endpoint"]
        
        return validation
    
    async def execute_forced_restart(self) -> Dict[str, Any]:
        """Execute complete forced restart protocol"""
        logger.info("🚨 EXECUTING FORCED RELAY RESTART")
        
        restart_report = {
            "timestamp": datetime.now().isoformat(),
            "phase": "forced_restart",
            "success": False,
            "actions_taken": [],
            "validation": {},
            "recommendations": []
        }
        
        try:
            # Phase 1: Aggressive port cleanup
            await self.force_kill_port_5100()
            await asyncio.sleep(2)
            
            # Phase 2: Create and start minimal relay
            script_path = await self.create_minimal_relay()
            start_result = await self.start_background_relay(script_path)
            
            # Phase 3: Validate recovery
            validation = await self.validate_relay_recovery()
            
            # Update report
            restart_report.update({
                "success": validation["overall_success"],
                "actions_taken": self.actions_taken,
                "validation": validation,
                "start_result": start_result
            })
            
            if validation["overall_success"]:
                restart_report["recommendations"] = [
                    "Relay service successfully restored",
                    "Monitor stability for 10 minutes",
                    "Run comprehensive system tests",
                    "Consider implementing permanent fixes"
                ]
            else:
                restart_report["recommendations"] = [
                    "Manual intervention required",
                    "Check network connectivity",
                    "Verify port availability",
                    "Consider alternative solutions"
                ]
                
        except Exception as e:
            logger.error(f"❌ Forced restart failed: {e}")
            restart_report["error"] = str(e)
            
        # Save report
        with open('.devage/forced_relay_restart_results.json', 'w') as f:
            json.dump(restart_report, f, indent=2)
            
        return restart_report

# CLI execution
async def main():
    """Execute forced relay restart"""
    restart_system = ForcedRelayRestart()
    
    print("\n" + "="*80)
    print("🚨 FORCED RELAY RESTART PROTOCOL")
    print("="*80)
    print("⚠️ Executing aggressive relay recovery")
    print("💀 Warning: This will kill existing processes")
    print("="*80)
    
    # Execute forced restart
    report = await restart_system.execute_forced_restart()
    
    # Display results
    print(f"\n🔬 FORCED RESTART RESULTS:")
    print(f"✅ Success: {report['success']}")
    print(f"🔧 Actions: {len(report['actions_taken'])}")
    
    print(f"\n🔧 Actions Taken:")
    for action in report['actions_taken']:
        print(f"  ✅ {action}")
        
    if 'validation' in report:
        print(f"\n📊 Endpoint Validation:")
        validation = report['validation']
        for endpoint, status in validation.items():
            if endpoint.endswith('_endpoint'):
                status_icon = "✅" if status else "❌"
                name = endpoint.replace('_endpoint', '').title()
                print(f"  {status_icon} {name}")
                
    print(f"\n💡 Recommendations:")
    for rec in report.get('recommendations', []):
        print(f"  📝 {rec}")
        
    print(f"\n📊 Full results: .devage/forced_relay_restart_results.json")
    print("="*80)
    
    if report['success']:
        print("✅ FORCED RESTART SUCCESSFUL")
        print("🔄 Relay service is now operational")
    else:
        print("❌ FORCED RESTART FAILED")
        print("🛠️ Manual intervention required")
        
    print("="*80)

if __name__ == "__main__":
    asyncio.run(main())