#!/usr/bin/env python3
"""
Enhanced Autonomous Agent Launcher
Ensures all agents start properly and continue running autonomously
"""

import asyncio
import subprocess
import sys
import os
import time
import psutil
import logging
from datetime import datetime
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class AgentLauncher:
    """Enhanced launcher for autonomous agents"""
    
    def __init__(self):
        self.agents_process = None
        self.pid_file = Path(".autonomous_agents.pid")
        
    def is_already_running(self) -> bool:
        """Check if autonomous agents are already running"""
        # Check process list
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                cmdline = proc.info['cmdline'] or []
                if any('autonomous_agents_simple.py' in cmd for cmd in cmdline):
                    logger.info(f"✅ Autonomous agents already running (PID: {proc.info['pid']})")
                    return True
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return False
        
    def start_agents(self) -> bool:
        """Start autonomous agents"""
        if self.is_already_running():
            return True
            
        logger.info("🚀 Starting autonomous agents...")
        
        try:
            # Start agents in background
            self.agents_process = subprocess.Popen(
                [sys.executable, 'autonomous_agents_simple.py'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                preexec_fn=os.setsid if hasattr(os, 'setsid') else None
            )
            
            # Wait a moment for initialization
            time.sleep(3)
            
            # Check if process is still running
            if self.agents_process.poll() is None:
                # Save PID
                self.pid_file.write_text(str(self.agents_process.pid))
                logger.info(f"✅ Autonomous agents started successfully (PID: {self.agents_process.pid})")
                return True
            else:
                logger.error("❌ Agents process failed to start")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error starting agents: {e}")
            return False
            
    def stop_agents(self) -> bool:
        """Stop autonomous agents"""
        logger.info("🛑 Stopping autonomous agents...")
        
        # Find and stop all agent processes
        stopped_count = 0
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                cmdline = proc.info['cmdline'] or []
                if any('autonomous_agents_simple.py' in cmd for cmd in cmdline):
                    logger.info(f"Stopping process {proc.info['pid']}")
                    proc.terminate()
                    stopped_count += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
                
        # Wait for graceful shutdown
        time.sleep(2)
        
        # Force kill if needed
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                cmdline = proc.info['cmdline'] or []
                if any('autonomous_agents_simple.py' in cmd for cmd in cmdline):
                    proc.kill()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
                
        # Clean up PID file
        if self.pid_file.exists():
            self.pid_file.unlink()
            
        logger.info(f"✅ Stopped {stopped_count} agent processes")
        return True
        
    def status(self) -> dict:
        """Get agent status"""
        running_pids = []
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                cmdline = proc.info['cmdline'] or []
                if any('autonomous_agents_simple.py' in cmd for cmd in cmdline):
                    running_pids.append(proc.info['pid'])
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
                
        return {
            "running": len(running_pids) > 0,
            "pids": running_pids,
            "count": len(running_pids)
        }
        
    def validate_agents(self) -> bool:
        """Quick validation that agents are working"""
        logger.info("🔍 Validating agent operation...")
        
        # Check if process is running
        status = self.status()
        if not status["running"]:
            logger.error("❌ No agent processes running")
            return False
            
        # Check log file for recent activity
        log_file = Path("autonomous_agents_simple.log")
        if not log_file.exists():
            logger.warning("⚠️ Log file not found")
            return False
            
        # Check for recent log entries
        try:
            with open(log_file, 'r') as f:
                lines = f.readlines()
                if len(lines) > 0:
                    last_line = lines[-1]
                    if "INFO" in last_line:
                        logger.info("✅ Agents are logging activity")
                        return True
        except Exception as e:
            logger.error(f"Error reading log file: {e}")
            
        return False

def main():
    """Main launcher function"""
    launcher = AgentLauncher()
    
    if len(sys.argv) < 2:
        print("""
╔══════════════════════════════════════════════════════════════╗
║           🤖 AiCan 2.0 Autonomous Agent Launcher              ║
║              Enhanced Reliable Agent Management               ║
╚══════════════════════════════════════════════════════════════╝

Usage:
  python3 launch_agents_enhanced.py start      # Start agents
  python3 launch_agents_enhanced.py stop       # Stop agents  
  python3 launch_agents_enhanced.py status     # Check status
  python3 launch_agents_enhanced.py restart    # Restart agents
  python3 launch_agents_enhanced.py validate   # Validate operation
        """)
        return
        
    command = sys.argv[1].lower()
    
    if command == "start":
        print("🚀 Starting autonomous agents...")
        if launcher.start_agents():
            print("✅ Agents started successfully!")
            print("\n🤖 Active Autonomous Agents:")
            print("   • ResearchAgent - AI orchestration research (5 min intervals)")
            print("   • OptimizationAgent - System optimization (10 min intervals)")
            print("   • MonitoringAgent - Real-time monitoring (1 min intervals)")
            print("   • SecurityAgent - Security scanning (2 min intervals)")
            print("   • CoordinationAgent - Tu system coordination (3 min intervals)")
            print("\n📝 View logs: tail -f autonomous_agents_simple.log")
            print("📊 Check status: python3 launch_agents_enhanced.py status")
            print("🔍 Validate: python3 launch_agents_enhanced.py validate")
        else:
            print("❌ Failed to start agents")
            sys.exit(1)
            
    elif command == "stop":
        print("🛑 Stopping autonomous agents...")
        if launcher.stop_agents():
            print("✅ Agents stopped successfully!")
        else:
            print("❌ Error stopping agents")
            sys.exit(1)
            
    elif command == "status":
        status = launcher.status()
        print(f"📊 Agent Status:")
        print(f"   Running: {'✅ Yes' if status['running'] else '❌ No'}")
        print(f"   Process Count: {status['count']}")
        if status['pids']:
            print(f"   PIDs: {', '.join(map(str, status['pids']))}")
            
    elif command == "restart":
        print("🔄 Restarting autonomous agents...")
        launcher.stop_agents()
        time.sleep(2)
        if launcher.start_agents():
            print("✅ Agents restarted successfully!")
        else:
            print("❌ Failed to restart agents")
            sys.exit(1)
            
    elif command == "validate":
        print("🔍 Validating autonomous agent operation...")
        if launcher.validate_agents():
            print("✅ Agents are working properly!")
            # Run full validation
            print("\n📊 Running comprehensive validation...")
            result = subprocess.run([sys.executable, 'validate_autonomous_agents.py'], 
                                  capture_output=True, text=True)
            print(result.stdout)
            if result.returncode != 0:
                sys.exit(1)
        else:
            print("❌ Agent validation failed")
            sys.exit(1)
            
    else:
        print(f"❌ Unknown command: {command}")
        print("Valid commands: start, stop, status, restart, validate")
        sys.exit(1)

if __name__ == "__main__":
    main()