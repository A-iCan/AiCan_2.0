#!/usr/bin/env python3
"""
Deployment script for VSCode Copilot Tool Monitor
Integrates with Tu Orchestrator and Agent Persistence System
"""

import asyncio
import json
import logging
import os
import sys
from pathlib import Path
from datetime import datetime
import subprocess

# Add project path
sys.path.insert(0, '/Users/nguythe/AiCan_2.0')

from vscode_copilot_tool_monitor import VSCodeCopilotToolMonitor
from agent_persistence_system import AgentPersistenceManager


class VSCodeMonitorDeployment:
    """Handles deployment and integration of VSCode Monitor"""
    
    def __init__(self):
        self.base_dir = Path("/Users/nguythe/AiCan_2.0")
        self.config_dir = self.base_dir / "config"
        self.logs_dir = self.base_dir / "logs"
        self.data_dir = self.base_dir / "data"
        
        # Ensure directories exist
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        
        self.logger = self._setup_logging()
        
    def _setup_logging(self):
        """Setup deployment logging"""
        log_file = self.logs_dir / "vscode_monitor_deployment.log"
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        return logging.getLogger(__name__)
    
    def create_agent_config(self):
        """Create configuration for the VSCode monitor agent"""
        
        config = {
            "agent_id": "vscode_copilot_monitor",
            "name": "VSCode Copilot Tool Monitor",
            "description": "Prevents 128 tools limit errors through intelligent management",
            "priority": 1,  # High priority
            "script": "vscode_copilot_tool_monitor.py",
            "max_memory_mb": 512,
            "restart_policy": "always",
            "health_check_interval": 30,
            "dependencies": ["tu_agent_supervisor"],
            "config": {
                "max_tools": 100,
                "warning_threshold": 90,
                "monitor_interval": 30,
                "selector": "intelligent",
                "circuit_breaker": {
                    "threshold": 128,
                    "fallback_limit": 100,
                    "recovery_timeout": 60
                }
            }
        }
        
        # Save configuration
        config_file = self.config_dir / "vscode_monitor_config.json"
        with open(config_file, 'w') as f:
            json.dump(config, f, indent=2)
        
        self.logger.info(f"Created agent configuration: {config_file}")
        return config
    
    def register_with_persistence_system(self, config):
        """Register the agent with the persistence system"""
        
        try:
            # Load existing persistence registry
            registry_file = self.data_dir / "persistence" / "agent_registry.json"
            
            if registry_file.exists():
                with open(registry_file, 'r') as f:
                    registry = json.load(f)
            else:
                registry = {"agents": {}}
            
            # Add VSCode monitor to registry
            registry["agents"]["vscode_copilot_monitor"] = {
                "script": config["script"],
                "description": config["description"],
                "priority": config["priority"],
                "max_memory_mb": config["max_memory_mb"],
                "restart_policy": config["restart_policy"],
                "health_check_interval": config["health_check_interval"],
                "last_restart": None,
                "restart_count": 0,
                "status": "inactive",
                "config": config["config"]
            }
            
            # Save updated registry
            registry_file.parent.mkdir(parents=True, exist_ok=True)
            with open(registry_file, 'w') as f:
                json.dump(registry, f, indent=2)
            
            self.logger.info("Registered with Agent Persistence System")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to register with persistence system: {e}")
            return False
    
    def update_tu_orchestrator_config(self):
        """Update Tu Orchestrator configuration to include VSCode monitor"""
        
        try:
            tu_config_file = self.config_dir / "tu_agent_config.json"
            
            if tu_config_file.exists():
                with open(tu_config_file, 'r') as f:
                    tu_config = json.load(f)
            else:
                tu_config = {
                    "managed_agents": [],
                    "workflows": []
                }
            
            # Add VSCode monitor to managed agents
            if "vscode_copilot_monitor" not in tu_config.get("managed_agents", []):
                tu_config.setdefault("managed_agents", []).append("vscode_copilot_monitor")
            
            # Add monitoring workflow
            vscode_workflow = {
                "id": "vscode_tool_monitoring",
                "name": "VSCode Tool Limit Monitoring",
                "trigger": "continuous",
                "agents": ["vscode_copilot_monitor"],
                "priority": "high",
                "error_handling": "circuit_breaker"
            }
            
            workflows = tu_config.setdefault("workflows", [])
            if not any(w["id"] == "vscode_tool_monitoring" for w in workflows):
                workflows.append(vscode_workflow)
            
            # Save updated configuration
            with open(tu_config_file, 'w') as f:
                json.dump(tu_config, f, indent=2)
            
            self.logger.info("Updated Tu Orchestrator configuration")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to update Tu configuration: {e}")
            return False
    
    def create_startup_script(self):
        """Create startup script for the agent"""
        
        startup_script = f"""#!/usr/bin/env python3
import asyncio
import sys
import logging
from pathlib import Path

sys.path.insert(0, '{self.base_dir}')

from vscode_copilot_tool_monitor import VSCodeCopilotToolMonitor

async def main():
    # Load configuration
    config_path = Path('{self.config_dir}') / 'vscode_monitor_config.json'
    
    # Create and start monitor
    monitor = VSCodeCopilotToolMonitor(config_path)
    
    try:
        await monitor.start()
        
        # Log startup
        logging.info("VSCode Copilot Tool Monitor started successfully")
        
        # Keep running
        while True:
            await asyncio.sleep(60)
            
    except KeyboardInterrupt:
        logging.info("Shutdown requested")
    except Exception as e:
        logging.error(f"Monitor error: {{e}}")
    finally:
        await monitor.stop()

if __name__ == "__main__":
    asyncio.run(main())
"""
        
        startup_file = self.base_dir / "start_vscode_monitor.py"
        with open(startup_file, 'w') as f:
            f.write(startup_script)
        
        # Make executable
        os.chmod(startup_file, 0o755)
        
        self.logger.info(f"Created startup script: {startup_file}")
        return startup_file
    
    def create_systemd_service(self):
        """Create systemd service file for automatic startup"""
        
        service_content = f"""[Unit]
Description=VSCode Copilot Tool Monitor
After=network.target

[Service]
Type=simple
User={os.getenv('USER', 'nguythe')}
WorkingDirectory={self.base_dir}
ExecStart=/usr/bin/python3 {self.base_dir}/start_vscode_monitor.py
Restart=always
RestartSec=10
StandardOutput=append:{self.logs_dir}/vscode_monitor.log
StandardError=append:{self.logs_dir}/vscode_monitor_error.log

[Install]
WantedBy=multi-user.target
"""
        
        service_file = self.base_dir / "vscode-monitor.service"
        with open(service_file, 'w') as f:
            f.write(service_content)
        
        self.logger.info(f"Created systemd service file: {service_file}")
        return service_file
    
    async def start_agent(self):
        """Start the VSCode monitor agent"""
        
        try:
            # Start using the persistence system if available
            persistence_manager = AgentPersistenceManager()
            
            # Add agent to persistence system
            agent_config = {
                "id": "vscode_copilot_monitor",
                "script": "start_vscode_monitor.py",
                "priority": 1
            }
            
            # Start through persistence manager
            await persistence_manager.start_agent(agent_config)
            
            self.logger.info("VSCode Monitor started through persistence system")
            return True
            
        except Exception as e:
            self.logger.warning(f"Persistence system not available: {e}")
            
            # Fallback to direct start
            try:
                process = subprocess.Popen(
                    [sys.executable, str(self.base_dir / "start_vscode_monitor.py")],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    cwd=str(self.base_dir)
                )
                
                self.logger.info(f"VSCode Monitor started directly (PID: {process.pid})")
                
                # Save PID for monitoring
                pid_file = self.base_dir / "vscode_monitor.pid"
                with open(pid_file, 'w') as f:
                    f.write(str(process.pid))
                
                return True
                
            except Exception as e:
                self.logger.error(f"Failed to start agent: {e}")
                return False
    
    def verify_deployment(self):
        """Verify the deployment is successful"""
        
        checks = {
            "config_exists": (self.config_dir / "vscode_monitor_config.json").exists(),
            "startup_script": (self.base_dir / "start_vscode_monitor.py").exists(),
            "monitor_module": (self.base_dir / "vscode_copilot_tool_monitor.py").exists(),
            "data_directory": (self.data_dir / "vscode_monitor").exists()
        }
        
        all_passed = all(checks.values())
        
        self.logger.info("Deployment verification:")
        for check, passed in checks.items():
            status = "✓" if passed else "✗"
            self.logger.info(f"  {status} {check}")
        
        return all_passed
    
    async def deploy(self):
        """Execute full deployment"""
        
        self.logger.info("="*60)
        self.logger.info("Starting VSCode Copilot Tool Monitor Deployment")
        self.logger.info("="*60)
        
        # Step 1: Create configuration
        config = self.create_agent_config()
        
        # Step 2: Register with persistence system
        if not self.register_with_persistence_system(config):
            self.logger.warning("Persistence registration failed, continuing...")
        
        # Step 3: Update Tu Orchestrator
        if not self.update_tu_orchestrator_config():
            self.logger.warning("Tu Orchestrator update failed, continuing...")
        
        # Step 4: Create startup script
        self.create_startup_script()
        
        # Step 5: Create systemd service
        self.create_systemd_service()
        
        # Step 6: Start the agent
        await self.start_agent()
        
        # Step 7: Verify deployment
        if self.verify_deployment():
            self.logger.info("✓ Deployment completed successfully!")
            
            # Generate summary report
            report = {
                "deployment_time": datetime.now().isoformat(),
                "agent_id": "vscode_copilot_monitor",
                "status": "deployed",
                "features": [
                    "Intelligent tool selection with ML-based context matching",
                    "Circuit breaker pattern for 128-tool limit protection",
                    "Real-time monitoring and observability dashboard",
                    "Integration with Tu Orchestrator",
                    "Automatic recovery and persistence",
                    "SOLID principles compliant architecture"
                ],
                "config_location": str(self.config_dir / "vscode_monitor_config.json"),
                "log_location": str(self.logs_dir / "vscode_monitor.log"),
                "dashboard_location": str(self.data_dir / "vscode_monitor" / "dashboard.txt")
            }
            
            report_file = self.base_dir / "vscode_monitor_deployment_report.json"
            with open(report_file, 'w') as f:
                json.dump(report, f, indent=2)
            
            self.logger.info(f"Deployment report saved: {report_file}")
            
            print("\n" + "="*60)
            print("VSCode Copilot Tool Monitor Deployed Successfully!")
            print("="*60)
            print(f"✓ Prevents '128 tools limit' errors")
            print(f"✓ Intelligent context-aware tool selection")
            print(f"✓ Circuit breaker protection")
            print(f"✓ Real-time monitoring dashboard")
            print(f"✓ Integrated with Tu Orchestrator")
            print(f"\nDashboard: {self.data_dir}/vscode_monitor/dashboard.txt")
            print(f"Logs: {self.logs_dir}/vscode_monitor.log")
            print("="*60)
            
        else:
            self.logger.error("✗ Deployment verification failed")
            return False
        
        return True


async def main():
    """Main deployment entry point"""
    deployer = VSCodeMonitorDeployment()
    success = await deployer.deploy()
    
    if not success:
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())