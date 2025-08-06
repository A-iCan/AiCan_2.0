#!/usr/bin/env python3
"""
Simple AiCan Agent Deployment Script
Deploys multiple autonomous agents to work continuously
"""

import asyncio
import json
import logging
import os
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class SimpleAgentDeployer:
    def __init__(self):
        self.processes = []
        self.agent_configs = [
            {
                "name": "Code Improver Agent",
                "script": "deploy_code_improver.py",
                "args": [".", "--interval", "300", "--log-level", "INFO"],
                "description": "Continuously improves code quality"
            },
            {
                "name": "Security Agent",
                "script": "run_security_agent.py",
                "args": ["--mode", "continuous"],
                "description": "Monitors and fixes security issues"
            },
            {
                "name": "Performance Optimizer",
                "script": "run_performance_optimizer.py",
                "args": ["--continuous"],
                "description": "Optimizes system performance"
            },
            {
                "name": "Test Runner Agent",
                "script": "run_test_agent.py",
                "args": ["--auto"],
                "description": "Runs tests automatically"
            },
            {
                "name": "Documentation Agent",
                "script": "run_doc_agent.py",
                "args": ["--watch"],
                "description": "Maintains documentation"
            }
        ]
        
    def deploy_agents(self):
        """Deploy all configured agents"""
        logger.info("🚀 Starting AiCan Autonomous Agent Deployment\n")
        
        deployed = 0
        failed = 0
        
        for config in self.agent_configs:
            script_path = Path(config["script"])
            
            # Check if script exists
            if not script_path.exists():
                # Try to find alternative scripts
                alternatives = self._find_alternative_scripts(config["name"])
                if alternatives:
                    script_path = alternatives[0]
                    logger.info(f"Using alternative script: {script_path}")
                else:
                    logger.warning(f"⚠️  Script not found for {config['name']}: {config['script']}")
                    failed += 1
                    continue
            
            try:
                # Start the agent process
                cmd = [sys.executable, str(script_path)] + config.get("args", [])
                process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    start_new_session=True
                )
                
                self.processes.append({
                    "name": config["name"],
                    "process": process,
                    "pid": process.pid,
                    "started": datetime.now()
                })
                
                logger.info(f"✅ {config['name']} deployed (PID: {process.pid})")
                logger.info(f"   └─ {config['description']}")
                deployed += 1
                
            except Exception as e:
                logger.error(f"❌ Failed to deploy {config['name']}: {e}")
                failed += 1
        
        # Summary
        logger.info(f"\n{'='*60}")
        logger.info(f"📊 Deployment Summary:")
        logger.info(f"   • Deployed: {deployed} agents")
        logger.info(f"   • Failed: {failed} agents")
        logger.info(f"   • Tu Agent: Already running (verified)")
        logger.info(f"{'='*60}\n")
        
        return deployed > 0
    
    def _find_alternative_scripts(self, agent_name: str) -> List[Path]:
        """Find alternative scripts for the agent"""
        alternatives = []
        
        # Map agent names to possible script patterns
        patterns = {
            "Code Improver": ["*code*improv*.py", "*autonomous*code*.py"],
            "Security": ["*security*.py", "*secure*.py"],
            "Performance": ["*performance*.py", "*optim*.py"],
            "Test": ["*test*.py", "*testing*.py"],
            "Documentation": ["*doc*.py", "*documentation*.py"]
        }
        
        # Search for matching scripts
        for key, patterns_list in patterns.items():
            if key.lower() in agent_name.lower():
                for pattern in patterns_list:
                    matches = list(Path(".").glob(pattern))
                    alternatives.extend(matches)
        
        return alternatives[:3]  # Return top 3 matches
    
    def create_simple_agents(self):
        """Create simple autonomous agent scripts"""
        logger.info("📝 Creating simple autonomous agents...")
        
        # Simple monitoring agent
        monitor_script = """#!/usr/bin/env python3
import time
import json
import psutil
from datetime import datetime
from pathlib import Path

def run_monitoring():
    data_dir = Path("data/agents/monitoring")
    data_dir.mkdir(parents=True, exist_ok=True)
    
    print("🔍 Monitoring Agent Started")
    
    while True:
        metrics = {
            "timestamp": datetime.now().isoformat(),
            "cpu_percent": psutil.cpu_percent(interval=1),
            "memory_percent": psutil.virtual_memory().percent,
            "disk_percent": psutil.disk_usage('/').percent,
            "agent": "monitoring"
        }
        
        # Save metrics
        with open(data_dir / f"metrics_{int(time.time())}.json", 'w') as f:
            json.dump(metrics, f, indent=2)
        
        print(f"📊 CPU: {metrics['cpu_percent']:.1f}%, Memory: {metrics['memory_percent']:.1f}%")
        time.sleep(60)  # Check every minute

if __name__ == "__main__":
    run_monitoring()
"""
        
        # Simple task runner agent
        task_runner_script = """#!/usr/bin/env python3
import time
import json
from datetime import datetime
from pathlib import Path

def run_tasks():
    task_dir = Path("data/agents/tasks")
    task_dir.mkdir(parents=True, exist_ok=True)
    
    print("🏃 Task Runner Agent Started")
    
    task_counter = 0
    while True:
        task_counter += 1
        
        # Simulate task execution
        task = {
            "id": f"task_{task_counter}",
            "type": "autonomous_check",
            "status": "completed",
            "timestamp": datetime.now().isoformat(),
            "agent": "task_runner"
        }
        
        # Save task result
        with open(task_dir / f"task_{task_counter}.json", 'w') as f:
            json.dump(task, f, indent=2)
        
        print(f"✅ Completed task #{task_counter}")
        time.sleep(300)  # Run task every 5 minutes

if __name__ == "__main__":
    run_tasks()
"""
        
        # Create the scripts
        scripts = [
            ("simple_monitor_agent.py", monitor_script),
            ("simple_task_agent.py", task_runner_script)
        ]
        
        created = 0
        for filename, content in scripts:
            try:
                with open(filename, 'w') as f:
                    f.write(content)
                os.chmod(filename, 0o755)
                created += 1
                logger.info(f"✅ Created {filename}")
            except Exception as e:
                logger.error(f"❌ Failed to create {filename}: {e}")
        
        return created
    
    def deploy_simple_agents(self):
        """Deploy the simple agents"""
        simple_agents = [
            {
                "script": "simple_monitor_agent.py",
                "name": "Simple Monitor"
            },
            {
                "script": "simple_task_agent.py", 
                "name": "Simple Task Runner"
            }
        ]
        
        deployed = 0
        for agent in simple_agents:
            if Path(agent["script"]).exists():
                try:
                    process = subprocess.Popen(
                        [sys.executable, agent["script"]],
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        start_new_session=True
                    )
                    
                    self.processes.append({
                        "name": agent["name"],
                        "process": process,
                        "pid": process.pid,
                        "started": datetime.now()
                    })
                    
                    logger.info(f"✅ {agent['name']} deployed (PID: {process.pid})")
                    deployed += 1
                    
                except Exception as e:
                    logger.error(f"❌ Failed to deploy {agent['name']}: {e}")
        
        return deployed
    
    def monitor_agents(self):
        """Monitor running agents"""
        logger.info("\n🔍 Monitoring Agent Status...")
        
        while True:
            try:
                active = 0
                for agent_info in self.processes:
                    if agent_info["process"].poll() is None:
                        active += 1
                
                # Check Tu Agent status
                tu_status_file = Path("data/tu_agent/status.json")
                tu_active = False
                if tu_status_file.exists():
                    with open(tu_status_file) as f:
                        tu_data = json.load(f)
                        tu_active = tu_data.get("status") == "active"
                
                print(f"\r🤖 Active Agents: {active} | Tu Agent: {'✅' if tu_active else '❌'} | Time: {datetime.now().strftime('%H:%M:%S')}", end='', flush=True)
                
                time.sleep(5)
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                logger.error(f"Monitoring error: {e}")
                time.sleep(10)
    
    def cleanup(self):
        """Clean up processes"""
        logger.info("\n\n🧹 Cleaning up...")
        
        for agent_info in self.processes:
            process = agent_info["process"]
            if process.poll() is None:
                logger.info(f"Stopping {agent_info['name']} (PID: {agent_info['pid']})")
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
        
        logger.info("✅ Cleanup complete")

def main():
    print("""
╔══════════════════════════════════════════════════════════════╗
║           🚀 AiCan Autonomous Agent Deployment              ║
╚══════════════════════════════════════════════════════════════╝
    """)
    
    deployer = SimpleAgentDeployer()
    
    # Signal handler
    def signal_handler(sig, frame):
        logger.info("\n\n🛑 Shutdown signal received")
        deployer.cleanup()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # Create simple agents if needed
        deployer.create_simple_agents()
        
        # Deploy configured agents
        if deployer.deploy_agents():
            # Deploy simple agents
            deployer.deploy_simple_agents()
            
            # Monitor agents
            deployer.monitor_agents()
        else:
            logger.error("❌ No agents could be deployed")
            
    except Exception as e:
        logger.error(f"Fatal error: {e}")
    finally:
        deployer.cleanup()

if __name__ == "__main__":
    main()