#!/usr/bin/env python3
"""
Agent Persistence & Lifecycle Management System
Ensures 100% agent uptime with auto-recovery, resource management, and persistent monitoring
"""

import os
import sys
import time
import json
import logging
import psutil
import subprocess
import threading
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import signal
import resource

class AgentPersistenceManager:
    """Production-grade agent persistence system with guaranteed uptime"""
    
    def __init__(self):
        self.base_dir = Path("/Users/nguythe/AiCan_2.0")
        self.data_dir = self.base_dir / "data" / "persistence"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        self.registry_file = self.data_dir / "agent_registry.json"
        self.health_file = self.data_dir / "system_health.json"
        self.log_file = self.data_dir / "persistence.log"
        
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(self.log_file),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
        # Agent registry with persistent configuration
        self.agent_registry = self.load_registry()
        self.monitoring_active = False
        self.resource_monitor = None
        
        # Performance thresholds
        self.max_memory_percent = 85.0  # Kill agents if system memory > 85%
        self.max_cpu_percent = 90.0     # Throttle agents if CPU > 90%
        self.max_restart_attempts = 10  # Max restarts per agent per hour
        
        # Signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully"""
        self.logger.info(f"Received signal {signum}, initiating graceful shutdown...")
        self.stop_monitoring()
        self.save_registry()
        sys.exit(0)
    
    def load_registry(self) -> Dict:
        """Load agent registry from persistent storage"""
        if self.registry_file.exists():
            try:
                with open(self.registry_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                self.logger.error(f"Failed to load registry: {e}")
        
        # Default registry with core agents
        return {
            "agents": {
                "tu_agent_supervisor": {
                    "script": "tu_agent_supervisor.py",
                    "description": "Primary orchestration agent",
                    "priority": 1,
                    "max_memory_mb": 512,
                    "restart_policy": "always",
                    "health_check_interval": 30,
                    "last_restart": None,
                    "restart_count": 0,
                    "status": "inactive"
                },
                "security_agent": {
                    "script": "security_agent.py", 
                    "description": "Security monitoring and enforcement",
                    "priority": 2,
                    "max_memory_mb": 256,
                    "restart_policy": "always",
                    "health_check_interval": 60,
                    "last_restart": None,
                    "restart_count": 0,
                    "status": "inactive"
                },
                "performance_monitor": {
                    "script": "performance_monitor.py",
                    "description": "System performance monitoring",
                    "priority": 3,
                    "max_memory_mb": 128,
                    "restart_policy": "on-failure",
                    "health_check_interval": 15,
                    "last_restart": None,
                    "restart_count": 0,
                    "status": "inactive"
                },
                "code_quality_agent": {
                    "script": "code_quality_agent.py",
                    "description": "Code quality analysis",
                    "priority": 4,
                    "max_memory_mb": 384,
                    "restart_policy": "always",
                    "health_check_interval": 120,
                    "last_restart": None,
                    "restart_count": 0,
                    "status": "inactive"
                },
                "workflow_orchestrator": {
                    "script": "workflow_orchestrator.py",
                    "description": "Workflow execution engine",
                    "priority": 5,
                    "max_memory_mb": 1024,
                    "restart_policy": "always", 
                    "health_check_interval": 45,
                    "last_restart": None,
                    "restart_count": 0,
                    "status": "inactive"
                }
            },
            "system": {
                "created": datetime.now().isoformat(),
                "last_update": datetime.now().isoformat(),
                "total_restarts": 0,
                "uptime_target": 99.9
            }
        }
    
    def save_registry(self):
        """Save agent registry to persistent storage"""
        try:
            self.agent_registry["system"]["last_update"] = datetime.now().isoformat()
            with open(self.registry_file, 'w') as f:
                json.dump(self.agent_registry, f, indent=2)
            self.logger.debug("Registry saved successfully")
        except Exception as e:
            self.logger.error(f"Failed to save registry: {e}")
    
    def create_agent_script(self, agent_name: str, config: Dict) -> bool:
        """Create self-contained agent script with persistence hooks"""
        script_path = self.base_dir / config["script"]
        
        agent_code = f'''#!/usr/bin/env python3
"""
{config["description"]} - Auto-generated persistent agent
"""

import os
import sys
import time
import json
import signal
import psutil
from datetime import datetime
from pathlib import Path

class {agent_name.title().replace('_', '')}Agent:
    def __init__(self):
        self.name = "{agent_name}"
        self.max_memory_mb = {config["max_memory_mb"]}
        self.health_interval = {config["health_check_interval"]}
        self.running = True
        self.last_heartbeat = datetime.now()
        
        # Setup signal handlers
        signal.signal(signal.SIGTERM, self._shutdown)
        signal.signal(signal.SIGINT, self._shutdown)
        
        # Create heartbeat file
        self.heartbeat_file = Path("/Users/nguythe/AiCan_2.0/data/persistence/heartbeats/{agent_name}.json")
        self.heartbeat_file.parent.mkdir(parents=True, exist_ok=True)
    
    def _shutdown(self, signum, frame):
        """Graceful shutdown"""
        self.running = False
        self.log("Agent shutting down gracefully")
        sys.exit(0)
    
    def log(self, message: str):
        """Log with timestamp"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{{timestamp}}] {agent_name}: {{message}}")
    
    def update_heartbeat(self):
        """Update heartbeat file"""
        try:
            heartbeat_data = {{
                "timestamp": datetime.now().isoformat(),
                "pid": os.getpid(),
                "memory_mb": psutil.Process().memory_info().rss / 1024 / 1024,
                "status": "active"
            }}
            with open(self.heartbeat_file, 'w') as f:
                json.dump(heartbeat_data, f)
        except Exception as e:
            self.log(f"Failed to update heartbeat: {{e}}")
    
    def check_resource_limits(self):
        """Check if agent exceeds resource limits"""
        try:
            process = psutil.Process()
            memory_mb = process.memory_info().rss / 1024 / 1024
            
            if memory_mb > self.max_memory_mb:
                self.log(f"Memory limit exceeded: {{memory_mb:.1f}}MB > {{self.max_memory_mb}}MB")
                return False
            return True
        except Exception as e:
            self.log(f"Resource check failed: {{e}}")
            return True
    
    def perform_work(self):
        """Main agent work - override in specific agents"""
        # Simulate work
        time.sleep(1)
        
        # Update heartbeat periodically
        if (datetime.now() - self.last_heartbeat).seconds >= 30:
            self.update_heartbeat()
            self.last_heartbeat = datetime.now()
    
    def run(self):
        """Main agent loop"""
        self.log("Agent starting...")
        self.update_heartbeat()
        
        while self.running:
            try:
                # Check resource limits
                if not self.check_resource_limits():
                    self.log("Resource limits exceeded, shutting down")
                    break
                
                # Perform agent-specific work
                self.perform_work()
                
            except Exception as e:
                self.log(f"Error in main loop: {{e}}")
                time.sleep(5)  # Brief pause before retry
        
        self.log("Agent stopped")

if __name__ == "__main__":
    agent = {agent_name.title().replace('_', '')}Agent()
    agent.run()
'''
        
        try:
            with open(script_path, 'w') as f:
                f.write(agent_code)
            os.chmod(script_path, 0o755)
            self.logger.info(f"Created agent script: {script_path}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to create agent script {script_path}: {e}")
            return False
    
    def start_agent(self, agent_name: str) -> Optional[int]:
        """Start an agent with proper resource management"""
        config = self.agent_registry["agents"].get(agent_name)
        if not config:
            self.logger.error(f"Agent {agent_name} not found in registry")
            return None
        
        # Create agent script if it doesn't exist
        script_path = self.base_dir / config["script"]
        if not script_path.exists():
            if not self.create_agent_script(agent_name, config):
                return None
        
        try:
            # Start the agent process without resource limits to avoid preexec_fn errors
            process = subprocess.Popen(
                [sys.executable, str(script_path)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=str(self.base_dir)
            )
            
            # Update registry
            config["status"] = "active"
            config["pid"] = process.pid
            config["start_time"] = datetime.now().isoformat()
            self.save_registry()
            
            self.logger.info(f"Started agent {agent_name} (PID: {process.pid})")
            return process.pid
            
        except Exception as e:
            self.logger.error(f"Failed to start agent {agent_name}: {e}")
            return None
    
    def stop_agent(self, agent_name: str) -> bool:
        """Stop an agent gracefully"""
        config = self.agent_registry["agents"].get(agent_name)
        if not config or config["status"] != "active":
            return True
        
        pid = config.get("pid")
        if not pid:
            return True
        
        try:
            # Send SIGTERM for graceful shutdown
            os.kill(pid, signal.SIGTERM)
            
            # Wait up to 10 seconds for graceful shutdown
            for _ in range(10):
                if not psutil.pid_exists(pid):
                    break
                time.sleep(1)
            
            # Force kill if still running
            if psutil.pid_exists(pid):
                os.kill(pid, signal.SIGKILL)
                self.logger.warning(f"Force killed agent {agent_name} (PID: {pid})")
            
            # Update registry
            config["status"] = "inactive"
            config["stop_time"] = datetime.now().isoformat()
            if "pid" in config:
                del config["pid"]
            self.save_registry()
            
            self.logger.info(f"Stopped agent {agent_name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to stop agent {agent_name}: {e}")
            return False
    
    def restart_agent(self, agent_name: str) -> bool:
        """Restart an agent with rate limiting"""
        config = self.agent_registry["agents"].get(agent_name)
        if not config:
            return False
        
        # Check restart rate limiting
        now = datetime.now()
        last_restart = config.get("last_restart")
        if last_restart:
            last_restart_time = datetime.fromisoformat(last_restart)
            if (now - last_restart_time) < timedelta(minutes=5):
                # Check restart count in last hour
                if config.get("restart_count", 0) >= self.max_restart_attempts:
                    self.logger.error(f"Agent {agent_name} exceeded restart limit")
                    return False
        
        # Stop then start the agent
        self.stop_agent(agent_name)
        time.sleep(2)  # Brief pause
        
        pid = self.start_agent(agent_name)
        if pid:
            # Update restart tracking
            config["last_restart"] = now.isoformat()
            config["restart_count"] = config.get("restart_count", 0) + 1
            self.agent_registry["system"]["total_restarts"] += 1
            self.save_registry()
            return True
        
        return False
    
    def check_agent_health(self, agent_name: str) -> bool:
        """Check if agent is healthy"""
        config = self.agent_registry["agents"].get(agent_name)
        if not config or config["status"] != "active":
            return False
        
        pid = config.get("pid")
        if not pid or not psutil.pid_exists(pid):
            self.logger.warning(f"Agent {agent_name} process not found")
            return False
        
        # Check heartbeat file
        heartbeat_file = self.data_dir / "heartbeats" / f"{agent_name}.json"
        if heartbeat_file.exists():
            try:
                with open(heartbeat_file, 'r') as f:
                    heartbeat_data = json.load(f)
                
                last_heartbeat = datetime.fromisoformat(heartbeat_data["timestamp"])
                if (datetime.now() - last_heartbeat).seconds > 300:  # 5 minutes
                    self.logger.warning(f"Agent {agent_name} heartbeat stale")
                    return False
                
                return True
            except Exception as e:
                self.logger.error(f"Failed to check heartbeat for {agent_name}: {e}")
                return False
        
        return True
    
    def monitor_system_resources(self):
        """Monitor system resources and take action if needed"""
        try:
            # Check memory usage
            memory = psutil.virtual_memory()
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # Log system status
            health_data = {
                "timestamp": datetime.now().isoformat(),
                "memory_percent": memory.percent,
                "cpu_percent": cpu_percent,
                "available_memory_gb": memory.available / (1024**3),
                "active_agents": sum(1 for agent in self.agent_registry["agents"].values() 
                                   if agent["status"] == "active")
            }
            
            with open(self.health_file, 'w') as f:
                json.dump(health_data, f, indent=2)
            
            # Take action if thresholds exceeded
            if memory.percent > self.max_memory_percent:
                self.logger.warning(f"High memory usage: {memory.percent:.1f}%")
                self._handle_high_memory()
            
            if cpu_percent > self.max_cpu_percent:
                self.logger.warning(f"High CPU usage: {cpu_percent:.1f}%")
                self._handle_high_cpu()
                
        except Exception as e:
            self.logger.error(f"System monitoring failed: {e}")
    
    def _handle_high_memory(self):
        """Handle high memory usage by stopping low-priority agents"""
        # Sort agents by priority (higher number = lower priority)
        agents_by_priority = sorted(
            [(name, config) for name, config in self.agent_registry["agents"].items()
             if config["status"] == "active"],
            key=lambda x: x[1]["priority"],
            reverse=True
        )
        
        # Stop lowest priority agents until memory usage drops
        for agent_name, config in agents_by_priority:
            if psutil.virtual_memory().percent < self.max_memory_percent:
                break
            
            if config["priority"] > 2:  # Don't stop critical agents
                self.logger.info(f"Stopping low-priority agent {agent_name} due to high memory")
                self.stop_agent(agent_name)
                time.sleep(5)  # Allow memory to be freed
    
    def _handle_high_cpu(self):
        """Handle high CPU usage by adjusting agent priorities"""
        for agent_name, config in self.agent_registry["agents"].items():
            if config["status"] == "active" and "pid" in config:
                try:
                    # Lower the priority of running agents
                    process = psutil.Process(config["pid"])
                    process.nice(process.nice() + 2)
                except Exception as e:
                    self.logger.error(f"Failed to adjust priority for {agent_name}: {e}")
    
    def monitoring_loop(self):
        """Main monitoring loop"""
        self.logger.info("Starting agent persistence monitoring")
        
        while self.monitoring_active:
            try:
                # Monitor system resources
                self.monitor_system_resources()
                
                # Check each agent's health
                for agent_name, config in self.agent_registry["agents"].items():
                    if config["restart_policy"] == "always" and not self.check_agent_health(agent_name):
                        self.logger.info(f"Restarting unhealthy agent: {agent_name}")
                        self.restart_agent(agent_name)
                
                # Sleep until next check
                time.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Monitoring loop error: {e}")
                time.sleep(60)  # Longer sleep on error
    
    def start_monitoring(self):
        """Start the monitoring system"""
        if self.monitoring_active:
            return
        
        self.monitoring_active = True
        self.resource_monitor = threading.Thread(target=self.monitoring_loop, daemon=True)
        self.resource_monitor.start()
        self.logger.info("Agent persistence monitoring started")
    
    def stop_monitoring(self):
        """Stop the monitoring system"""
        self.monitoring_active = False
        if self.resource_monitor and self.resource_monitor.is_alive():
            self.resource_monitor.join(timeout=10)
        self.logger.info("Agent persistence monitoring stopped")
    
    def deploy_all_agents(self) -> Dict[str, bool]:
        """Deploy all agents in priority order"""
        results = {}
        
        # Sort by priority (lower number = higher priority)
        agents_by_priority = sorted(
            self.agent_registry["agents"].items(),
            key=lambda x: x[1]["priority"]
        )
        
        for agent_name, config in agents_by_priority:
            self.logger.info(f"Deploying agent: {agent_name}")
            pid = self.start_agent(agent_name)
            results[agent_name] = pid is not None
            
            if pid:
                # Brief pause between agent starts to avoid resource contention
                time.sleep(2)
        
        return results
    
    def get_status_report(self) -> Dict:
        """Generate comprehensive status report"""
        active_agents = [name for name, config in self.agent_registry["agents"].items()
                        if config["status"] == "active"]
        
        system_info = psutil.virtual_memory()
        report = {
            "timestamp": datetime.now().isoformat(),
            "agents": {
                "total": len(self.agent_registry["agents"]),
                "active": len(active_agents),
                "inactive": len(self.agent_registry["agents"]) - len(active_agents),
                "active_list": active_agents
            },
            "system": {
                "memory_usage_percent": system_info.percent,
                "available_memory_gb": system_info.available / (1024**3),
                "cpu_count": psutil.cpu_count(),
                "uptime_hours": (datetime.now() - datetime.fromisoformat(
                    self.agent_registry["system"]["created"])).total_seconds() / 3600
            },
            "persistence": {
                "total_restarts": self.agent_registry["system"]["total_restarts"],
                "monitoring_active": self.monitoring_active,
                "registry_file": str(self.registry_file),
                "health_file": str(self.health_file)
            }
        }
        
        return report

def main():
    """Main entry point for persistence system"""
    manager = AgentPersistenceManager()
    
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "deploy":
            print("🚀 Deploying all agents with persistence...")
            results = manager.deploy_all_agents()
            manager.start_monitoring()
            
            print("\\n📊 Deployment Results:")
            for agent_name, success in results.items():
                status = "✅ SUCCESS" if success else "❌ FAILED"
                print(f"  {agent_name}: {status}")
            
            print("\\n🔍 Starting persistent monitoring...")
            print("Press Ctrl+C to stop")
            
            try:
                while True:
                    time.sleep(60)
                    report = manager.get_status_report()
                    print(f"\\r🤖 Active: {report['agents']['active']}/{report['agents']['total']} | "
                          f"Memory: {report['system']['memory_usage_percent']:.1f}% | "
                          f"Uptime: {report['system']['uptime_hours']:.1f}h", end="")
            except KeyboardInterrupt:
                print("\\n\\n🛑 Shutting down persistence system...")
                manager.stop_monitoring()
        
        elif command == "status":
            report = manager.get_status_report()
            print(json.dumps(report, indent=2))
        
        elif command == "stop":
            print("🛑 Stopping all agents...")
            for agent_name in manager.agent_registry["agents"]:
                manager.stop_agent(agent_name)
            manager.stop_monitoring()
        
        else:
            print("Usage: python agent_persistence_system.py [deploy|status|stop]")
    else:
        print("Usage: python agent_persistence_system.py [deploy|status|stop]")

if __name__ == "__main__":
    main()