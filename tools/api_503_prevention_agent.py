#!/usr/bin/env python3
"""
API 503 Prevention Agent - AiCan 2.0 DevAge Generated
Prevents API 503 errors through proactive monitoring and auto-remediation
Root cause: Process hanging, port conflicts, upstream connection failures
"""

import asyncio
import json
import logging
import os
import subprocess
import time
import psutil
import requests
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("/Users/nguythe/AiCan_2.0/logs/api-503-prevention.log")
    ]
)

logger = logging.getLogger(__name__)

class API503PreventionAgent:
    """
    Proactive API 503 error prevention agent
    Monitors S² Enhanced platform and prevents upstream connection failures
    """
    
    def __init__(self):
        self.project_root = Path("/Users/nguythe/AiCan_2.0")
        self.s2_port = 9004
        self.s2_host = "localhost"
        self.check_interval = 30  # seconds
        self.max_response_time = 10  # seconds
        self.restart_threshold = 3  # failed checks before restart
        self.failed_checks = 0
        self.last_restart = None
        self.prevention_actions = []
        
    async def monitor_api_health(self) -> Dict:
        """Monitor S² Enhanced API health and detect early warning signs"""
        health_status = {
            "timestamp": datetime.now().isoformat(),
            "api_responsive": False,
            "response_time_ms": None,
            "port_available": False,
            "process_healthy": False,
            "memory_usage_mb": None,
            "cpu_usage_percent": None,
            "connection_count": 0,
            "error_indicators": []
        }
        
        try:
            # Check if port is available and not blocked
            port_check = subprocess.run(
                ["lsof", "-i", f":{self.s2_port}"],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if port_check.returncode == 0:
                health_status["port_available"] = True
                # Extract PID from lsof output
                lines = port_check.stdout.strip().split('\n')
                if len(lines) > 1:
                    pid_line = lines[1].split()
                    if len(pid_line) > 1:
                        try:
                            pid = int(pid_line[1])
                            # Check process health
                            process = psutil.Process(pid)
                            health_status["process_healthy"] = process.is_running()
                            health_status["memory_usage_mb"] = process.memory_info().rss / 1024 / 1024
                            health_status["cpu_usage_percent"] = process.cpu_percent()
                            health_status["connection_count"] = len(process.connections())
                            
                            # Check for high memory usage (potential memory leak)
                            if health_status["memory_usage_mb"] > 500:  # 500MB threshold
                                health_status["error_indicators"].append("high_memory_usage")
                            
                            # Check for high connection count (potential connection leak)
                            if health_status["connection_count"] > 100:
                                health_status["error_indicators"].append("high_connection_count")
                                
                        except (ValueError, psutil.NoSuchProcess):
                            health_status["error_indicators"].append("process_pid_invalid")
            else:
                health_status["error_indicators"].append("port_not_in_use")
            
            # Test API responsiveness
            start_time = time.time()
            try:
                response = requests.get(
                    f"http://{self.s2_host}:{self.s2_port}/live",
                    timeout=self.max_response_time
                )
                response_time = (time.time() - start_time) * 1000
                health_status["response_time_ms"] = response_time
                
                if response.status_code == 200:
                    health_status["api_responsive"] = True
                    self.failed_checks = 0  # Reset counter on success
                else:
                    health_status["error_indicators"].append(f"http_status_{response.status_code}")
                    self.failed_checks += 1
                    
                # Check for slow response times (early warning)
                if response_time > 5000:  # 5 second threshold
                    health_status["error_indicators"].append("slow_response_time")
                    
            except requests.exceptions.Timeout:
                health_status["error_indicators"].append("api_timeout")
                self.failed_checks += 1
            except requests.exceptions.ConnectionError:
                health_status["error_indicators"].append("connection_refused")
                self.failed_checks += 1
            except Exception as e:
                health_status["error_indicators"].append(f"api_error_{type(e).__name__}")
                self.failed_checks += 1
                
        except Exception as e:
            logger.error(f"Health monitoring error: {e}")
            health_status["error_indicators"].append(f"monitor_error_{type(e).__name__}")
            
        return health_status
    
    async def prevent_503_errors(self, health_status: Dict) -> List[str]:
        """Take preventive actions based on health status"""
        actions_taken = []
        
        # Action 1: Restart if too many failures
        if self.failed_checks >= self.restart_threshold:
            # Prevent restart loops (minimum 5 minutes between restarts)
            if (self.last_restart is None or 
                datetime.now() - self.last_restart > timedelta(minutes=5)):
                
                logger.warning(f"API failed {self.failed_checks} consecutive checks. Restarting S² Enhanced.")
                restart_success = await self.restart_s2_enhanced()
                if restart_success:
                    actions_taken.append("restarted_s2_enhanced")
                    self.last_restart = datetime.now()
                    self.failed_checks = 0
                else:
                    actions_taken.append("restart_failed")
        
        # Action 2: Kill hung processes on port conflicts
        if "port_not_in_use" in health_status["error_indicators"] and not health_status["api_responsive"]:
            logger.info("Port not in use but API not responsive. Starting S² Enhanced.")
            start_success = await self.start_s2_enhanced()
            if start_success:
                actions_taken.append("started_s2_enhanced")
        
        # Action 3: Memory cleanup for high memory usage
        if "high_memory_usage" in health_status["error_indicators"]:
            logger.warning("High memory usage detected. Requesting garbage collection.")
            gc_success = await self.trigger_garbage_collection()
            if gc_success:
                actions_taken.append("triggered_garbage_collection")
        
        # Action 4: Connection cleanup for connection leaks
        if "high_connection_count" in health_status["error_indicators"]:
            logger.warning("High connection count detected. Restarting to prevent connection exhaustion.")
            restart_success = await self.restart_s2_enhanced()
            if restart_success:
                actions_taken.append("connection_cleanup_restart")
                self.last_restart = datetime.now()
        
        # Action 5: Port cleanup for blocked ports
        if health_status["port_available"] and not health_status["process_healthy"]:
            logger.warning("Port occupied by unhealthy process. Cleaning up.")
            cleanup_success = await self.cleanup_port()
            if cleanup_success:
                actions_taken.append("cleaned_up_port")
        
        return actions_taken
    
    async def restart_s2_enhanced(self) -> bool:
        """Restart S² Enhanced platform safely"""
        try:
            # Kill existing processes on port 9004
            kill_result = subprocess.run(
                ["bash", "-c", f"lsof -ti:{self.s2_port} | xargs kill -9 2>/dev/null || true"],
                cwd=self.project_root,
                capture_output=True,
                text=True,
                timeout=10
            )
            
            # Wait for port to be free
            await asyncio.sleep(2)
            
            # Start S² Enhanced
            start_result = subprocess.run(
                ["./bin/aican-enhanced", "start"],
                cwd=self.project_root,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if start_result.returncode == 0:
                logger.info("S² Enhanced restarted successfully")
                await asyncio.sleep(3)  # Allow time for startup
                return True
            else:
                logger.error(f"Failed to restart S² Enhanced: {start_result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Error restarting S² Enhanced: {e}")
            return False
    
    async def start_s2_enhanced(self) -> bool:
        """Start S² Enhanced platform"""
        try:
            start_result = subprocess.run(
                ["./bin/aican-enhanced", "start"],
                cwd=self.project_root,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if start_result.returncode == 0:
                logger.info("S² Enhanced started successfully")
                return True
            else:
                logger.error(f"Failed to start S² Enhanced: {start_result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Error starting S² Enhanced: {e}")
            return False
    
    async def cleanup_port(self) -> bool:
        """Clean up processes blocking the port"""
        try:
            cleanup_result = subprocess.run(
                ["bash", "-c", f"lsof -ti:{self.s2_port} | xargs kill -15 2>/dev/null || true"],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            await asyncio.sleep(2)
            
            # Force kill if necessary
            force_cleanup = subprocess.run(
                ["bash", "-c", f"lsof -ti:{self.s2_port} | xargs kill -9 2>/dev/null || true"],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            logger.info("Port cleanup completed")
            return True
            
        except Exception as e:
            logger.error(f"Error cleaning up port: {e}")
            return False
    
    async def trigger_garbage_collection(self) -> bool:
        """Trigger garbage collection in Node.js process"""
        try:
            # Send SIGUSR2 to Node.js process to trigger GC (if enabled)
            gc_result = subprocess.run(
                ["bash", "-c", f"lsof -ti:{self.s2_port} | xargs kill -USR2 2>/dev/null || true"],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            logger.info("Garbage collection signal sent")
            return True
            
        except Exception as e:
            logger.error(f"Error triggering garbage collection: {e}")
            return False
    
    async def log_prevention_action(self, health_status: Dict, actions_taken: List[str]):
        """Log prevention actions for analysis"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "health_status": health_status,
            "actions_taken": actions_taken,
            "failed_checks_count": self.failed_checks
        }
        
        # Append to prevention log
        prevention_log_path = self.project_root / "logs" / "api-503-prevention-actions.jsonl"
        prevention_log_path.parent.mkdir(exist_ok=True)
        
        with open(prevention_log_path, "a") as f:
            f.write(json.dumps(log_entry) + "\n")
        
        # Update continuous assessment system
        status_update = {
            "api_503_prevention": {
                "status": "active",
                "last_check": datetime.now().isoformat(),
                "consecutive_failures": self.failed_checks,
                "actions_taken": actions_taken,
                "health_indicators": health_status["error_indicators"]
            }
        }
        
        status_path = self.project_root / "logs" / "api-503-prevention-status.json"
        with open(status_path, "w") as f:
            json.dump(status_update, f, indent=2)
    
    async def run_prevention_cycle(self):
        """Run one prevention cycle"""
        logger.info("Running API 503 prevention cycle")
        
        # Monitor API health
        health_status = await self.monitor_api_health()
        
        # Take preventive actions if needed
        actions_taken = await self.prevent_503_errors(health_status)
        
        # Log results
        await self.log_prevention_action(health_status, actions_taken)
        
        # Log summary
        if health_status["api_responsive"]:
            logger.info(f"API healthy - Response time: {health_status['response_time_ms']:.1f}ms")
        else:
            logger.warning(f"API issues detected: {health_status['error_indicators']}")
        
        if actions_taken:
            logger.info(f"Prevention actions taken: {actions_taken}")
    
    async def run_continuous_prevention(self):
        """Run continuous API 503 prevention"""
        logger.info("Starting continuous API 503 prevention agent")
        
        while True:
            try:
                await self.run_prevention_cycle()
                await asyncio.sleep(self.check_interval)
                
            except KeyboardInterrupt:
                logger.info("API 503 prevention agent stopped by user")
                break
            except Exception as e:
                logger.error(f"Prevention cycle error: {e}")
                await asyncio.sleep(self.check_interval)

# CLI interface
async def main():
    agent = API503PreventionAgent()
    
    if len(os.sys.argv) > 1:
        if os.sys.argv[1] == "check":
            # Single health check
            health_status = await agent.monitor_api_health()
            actions_taken = await agent.prevent_503_errors(health_status)
            await agent.log_prevention_action(health_status, actions_taken)
            
            print(json.dumps({
                "health_status": health_status,
                "actions_taken": actions_taken
            }, indent=2))
        elif os.sys.argv[1] == "status":
            # Show current status
            status_path = Path("/Users/nguythe/AiCan_2.0/logs/api-503-prevention-status.json")
            if status_path.exists():
                with open(status_path) as f:
                    print(json.dumps(json.load(f), indent=2))
            else:
                print("No status file found. Agent may not be running.")
    else:
        # Run continuous prevention
        await agent.run_continuous_prevention()

if __name__ == "__main__":
    asyncio.run(main())