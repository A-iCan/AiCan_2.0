#!/usr/bin/env python3
"""
SOLID-Compliant Agent Launcher
Refactored per Tu Agent remediation requirements
"""

import subprocess
import time
import os
import sys
from pathlib import Path
from typing import Protocol, Dict, List, Any, Optional
from abc import ABC, abstractmethod
import json

# SOLID Principle: Interface Segregation - Specific interfaces
class IAgentConfigProvider(Protocol):
    """Interface for agent configuration"""
    def get_agent_configs(self) -> Dict[str, Dict[str, Any]]: ...

class IAgentProcessManager(Protocol):
    """Interface for process management"""
    def launch_process(self, agent_config: Dict[str, Any]) -> int: ...
    def terminate_process(self, pid: int) -> bool: ...
    def is_process_running(self, pid: int) -> bool: ...

class IAgentCodeGenerator(Protocol):
    """Interface for agent code generation"""
    def generate_agent_code(self, agent_name: str, interval: int) -> str: ...

class IPidFileManager(Protocol):
    """Interface for PID file management"""
    def save_pid(self, agent_name: str, pid: int) -> None: ...
    def load_pid(self, agent_name: str) -> Optional[int]: ...
    def delete_pid_file(self, agent_name: str) -> None: ...

# SOLID Principle: Single Responsibility - Configuration only
class JsonAgentConfigProvider:
    """Provides agent configuration from JSON - SRP compliant"""
    
    def __init__(self, config_file: Optional[str] = None):
        self.config_file = config_file or "agent_configs.json"
        self._default_configs = {
            "code-quality-researcher": {
                "name": "code-quality-researcher",
                "interval": 300,
                "description": "SOLID compliance monitoring"
            },
            "workflow-manager": {
                "name": "workflow-manager", 
                "interval": 600,
                "description": "Process optimization"
            },
            "general-purpose": {
                "name": "general-purpose",
                "interval": 60,
                "description": "Approval chain management"
            },
            "email-triage-assessor": {
                "name": "email-triage-assessor",
                "interval": 180,
                "description": "Email prioritization"
            },
            "notion-integration": {
                "name": "notion-integration",
                "interval": 240,
                "description": "Workspace management"
            }
        }
    
    def get_agent_configs(self) -> Dict[str, Dict[str, Any]]:
        """Get agent configurations from file or defaults"""
        config_path = Path(self.config_file)
        
        if config_path.exists():
            try:
                with open(config_path) as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                pass
        
        return self._default_configs

# SOLID Principle: Single Responsibility - Code generation only
class PythonAgentCodeGenerator:
    """Generates Python agent code - SRP compliant"""
    
    def generate_agent_code(self, agent_name: str, interval: int) -> str:
        """Generate agent Python code"""
        return f'''
import time
import os
import signal
import sys
from datetime import datetime

def signal_handler(sig, frame):
    print(f"{{datetime.now()}} - {agent_name} shutting down")
    sys.exit(0)

signal.signal(signal.SIGTERM, signal_handler)
signal.signal(signal.SIGINT, signal_handler)

print(f"{{datetime.now()}} - {agent_name} started with PID {{os.getpid()}}")

while True:
    # Simulate agent work
    print(f"{{datetime.now()}} - {agent_name} executing task (interval: {interval}s)")
    time.sleep({interval})
'''

# SOLID Principle: Single Responsibility - Process management only
class SubprocessAgentManager:
    """Manages agent subprocesses - SRP compliant"""
    
    def __init__(self, code_generator: IAgentCodeGenerator):
        self.code_generator = code_generator
    
    def launch_process(self, agent_config: Dict[str, Any]) -> int:
        """Launch agent as subprocess"""
        agent_name = agent_config["name"]
        interval = agent_config["interval"]
        
        # Generate agent code
        agent_code = self.code_generator.generate_agent_code(agent_name, interval)
        
        # Create agent file
        agent_file = f".aican/agents/{agent_name.replace('-', '_')}_agent.py"
        Path(agent_file).parent.mkdir(parents=True, exist_ok=True)
        
        with open(agent_file, 'w') as f:
            f.write(agent_code)
        
        # Launch process
        process = subprocess.Popen(
            [sys.executable, agent_file],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True
        )
        
        return process.pid
    
    def terminate_process(self, pid: int) -> bool:
        """Terminate a process by PID"""
        try:
            os.kill(pid, 15)  # SIGTERM
            return True
        except ProcessLookupError:
            return False
        except PermissionError:
            return False
    
    def is_process_running(self, pid: int) -> bool:
        """Check if process is running"""
        try:
            os.kill(pid, 0)  # Signal 0 just checks existence
            return True
        except ProcessLookupError:
            return False
        except PermissionError:
            return True  # Process exists but we can't signal it

# SOLID Principle: Single Responsibility - PID file management only
class FilePidManager:
    """Manages PID files - SRP compliant"""
    
    def __init__(self, pid_directory: str = ".aican/pids"):
        self.pid_dir = Path(pid_directory)
        self.pid_dir.mkdir(parents=True, exist_ok=True)
    
    def save_pid(self, agent_name: str, pid: int) -> None:
        """Save PID to file"""
        pid_file = self.pid_dir / f"{agent_name.replace('-', '_')}.pid"
        pid_file.write_text(str(pid))
    
    def load_pid(self, agent_name: str) -> Optional[int]:
        """Load PID from file"""
        pid_file = self.pid_dir / f"{agent_name.replace('-', '_')}.pid"
        
        if not pid_file.exists():
            return None
        
        try:
            return int(pid_file.read_text().strip())
        except (ValueError, IOError):
            return None
    
    def delete_pid_file(self, agent_name: str) -> None:
        """Delete PID file"""
        pid_file = self.pid_dir / f"{agent_name.replace('-', '_')}.pid"
        if pid_file.exists():
            pid_file.unlink()

# SOLID Principle: Single Responsibility - Orchestration only
class AgentLaunchOrchestrator:
    """Orchestrates agent launching - SRP compliant with dependency injection"""
    
    def __init__(self,
                 config_provider: IAgentConfigProvider,
                 process_manager: IAgentProcessManager,
                 pid_manager: IPidFileManager):
        # Dependency Inversion - depend on abstractions
        self.config_provider = config_provider
        self.process_manager = process_manager
        self.pid_manager = pid_manager
    
    def launch_all_agents(self) -> Dict[str, Dict[str, Any]]:
        """Launch all configured agents"""
        results = {}
        configs = self.config_provider.get_agent_configs()
        
        print("🚀 Launching SOLID-Compliant Autonomous Agents")
        print("=" * 50)
        
        for agent_name, agent_config in configs.items():
            try:
                result = self._launch_single_agent(agent_name, agent_config)
                results[agent_name] = result
                
                if result["success"]:
                    print(f"✅ {agent_name}: PID {result['pid']} (interval: {agent_config['interval']}s)")
                else:
                    print(f"❌ {agent_name}: {result['error']}")
                
                time.sleep(0.5)  # Brief delay between launches
                
            except Exception as e:
                results[agent_name] = {"success": False, "error": str(e)}
                print(f"❌ {agent_name}: Failed to launch - {e}")
        
        print("=" * 50)
        successful_launches = sum(1 for r in results.values() if r["success"])
        print(f"✅ {successful_launches}/{len(configs)} agents launched successfully")
        
        return results
    
    def _launch_single_agent(self, agent_name: str, agent_config: Dict[str, Any]) -> Dict[str, Any]:
        """Launch a single agent"""
        # Check if already running
        existing_pid = self.pid_manager.load_pid(agent_name)
        if existing_pid and self.process_manager.is_process_running(existing_pid):
            return {
                "success": True,
                "pid": existing_pid,
                "status": "already_running"
            }
        
        # Clean up stale PID file
        if existing_pid:
            self.pid_manager.delete_pid_file(agent_name)
        
        # Launch new process
        try:
            pid = self.process_manager.launch_process(agent_config)
            self.pid_manager.save_pid(agent_name, pid)
            
            return {
                "success": True,
                "pid": pid,
                "status": "launched"
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def stop_all_agents(self) -> Dict[str, bool]:
        """Stop all running agents"""
        results = {}
        configs = self.config_provider.get_agent_configs()
        
        for agent_name in configs:
            pid = self.pid_manager.load_pid(agent_name)
            if pid and self.process_manager.is_process_running(pid):
                success = self.process_manager.terminate_process(pid)
                if success:
                    self.pid_manager.delete_pid_file(agent_name)
                results[agent_name] = success
            else:
                results[agent_name] = True  # Already stopped
        
        return results

# SOLID Principle: Factory Pattern for object creation
class AgentLauncherFactory:
    """Factory for creating launcher components with proper dependencies"""
    
    @staticmethod
    def create_config_provider(config_file: Optional[str] = None) -> IAgentConfigProvider:
        """Create configuration provider"""
        return JsonAgentConfigProvider(config_file)
    
    @staticmethod
    def create_code_generator() -> IAgentCodeGenerator:
        """Create code generator"""
        return PythonAgentCodeGenerator()
    
    @staticmethod
    def create_process_manager(code_generator: IAgentCodeGenerator = None) -> IAgentProcessManager:
        """Create process manager"""
        code_generator = code_generator or AgentLauncherFactory.create_code_generator()
        return SubprocessAgentManager(code_generator)
    
    @staticmethod
    def create_pid_manager(pid_directory: str = ".aican/pids") -> IPidFileManager:
        """Create PID manager"""
        return FilePidManager(pid_directory)
    
    @staticmethod
    def create_orchestrator(config_file: Optional[str] = None,
                          pid_directory: str = ".aican/pids") -> AgentLaunchOrchestrator:
        """Create complete orchestrator with all dependencies"""
        config_provider = AgentLauncherFactory.create_config_provider(config_file)
        code_generator = AgentLauncherFactory.create_code_generator()
        process_manager = AgentLauncherFactory.create_process_manager(code_generator)
        pid_manager = AgentLauncherFactory.create_pid_manager(pid_directory)
        
        return AgentLaunchOrchestrator(config_provider, process_manager, pid_manager)

# SOLID Principle: Open/Closed - Extensible main function
def main():
    """Main function using factory pattern and dependency injection"""
    import sys
    
    try:
        orchestrator = AgentLauncherFactory.create_orchestrator()
        results = orchestrator.launch_all_agents()
        
        # Exit with appropriate code
        failed_count = sum(1 for r in results.values() if not r["success"])
        sys.exit(1 if failed_count > 0 else 0)
        
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()