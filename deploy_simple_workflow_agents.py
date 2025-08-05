#!/usr/bin/env python3
"""
Simple deployment script for workflow optimization agents
"""

import asyncio
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

AGENTS = [
    {
        "name": "predictive_performance_agent",
        "command": ["python", "packages/aican_core/agents/workflow_optimization_agents.py", "predictive"]
    },
    {
        "name": "resource_optimization_agent",
        "command": ["python", "packages/aican_core/agents/workflow_optimization_agents.py", "resource"]
    },
    {
        "name": "pattern_recognition_agent",
        "command": ["python", "packages/aican_core/agents/workflow_optimization_agents.py", "pattern"]
    },
    {
        "name": "self_healing_orchestrator",
        "command": ["python", "packages/aican_core/agents/workflow_optimization_agents.py", "healing"]
    },
    {
        "name": "realtime_analytics_agent",
        "command": ["python", "packages/aican_core/agents/workflow_optimization_agents.py", "analytics"]
    }
]

def log(message: str):
    """Log with timestamp"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {message}")

def deploy_agents():
    """Deploy workflow optimization agents"""
    log("🚀 Deploying Workflow Optimization Agents")
    log("=" * 60)
    
    processes = {}
    
    for agent in AGENTS:
        try:
            log(f"Starting {agent['name']}...")
            
            # Start agent process
            process = subprocess.Popen(
                agent["command"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                cwd="/Users/nguythe/AiCan_2.0"
            )
            
            processes[agent["name"]] = process
            log(f"✅ {agent['name']} started (PID: {process.pid})")
            
            # Brief pause
            time.sleep(1)
            
        except Exception as e:
            log(f"❌ Failed to start {agent['name']}: {e}")
    
    log("=" * 60)
    log(f"✅ Deployed {len(processes)} agents")
    log("Press Ctrl+C to stop all agents")
    
    try:
        # Keep running
        while True:
            time.sleep(60)
            # Check agent status
            active = sum(1 for p in processes.values() if p.poll() is None)
            log(f"Active agents: {active}/{len(processes)}")
            
    except KeyboardInterrupt:
        log("\n⌨️ Stopping agents...")
        for name, process in processes.items():
            if process.poll() is None:
                log(f"Terminating {name}...")
                process.terminate()
                process.wait(timeout=5)
        log("✅ All agents stopped")

if __name__ == "__main__":
    deploy_agents()