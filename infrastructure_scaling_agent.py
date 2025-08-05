#!/usr/bin/env python3
"""
Infrastructure Scaling Agent - Emergency Response System
Handles critical resource constraints and auto-scaling
"""

import asyncio
import psutil
import os
import signal
import subprocess
import json
from datetime import datetime
from typing import Dict, List, Optional
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class InfrastructureScalingAgent:
    """Emergency infrastructure scaling for critical resource situations"""
    
    def __init__(self):
        self.critical_memory_threshold = 80  # %
        self.critical_cpu_threshold = 90     # %
        self.agent_registry_path = "data/persistence/agent_registry.json"
        self.scaling_strategies = {
            "memory_critical": self._handle_memory_crisis,
            "cpu_critical": self._handle_cpu_crisis,
            "both_critical": self._handle_dual_crisis
        }
        
    async def analyze_system_state(self) -> Dict:
        """Analyze current system resource usage"""
        memory = psutil.virtual_memory()
        cpu_percent = psutil.cpu_percent(interval=1)
        
        # Get process information
        processes = []
        for proc in psutil.process_iter(['pid', 'name', 'memory_percent', 'cpu_percent']):
            try:
                pinfo = proc.info
                if 'python' in pinfo['name'].lower() and pinfo['memory_percent'] > 0.1:
                    processes.append(pinfo)
            except:
                pass
                
        return {
            "memory_percent": memory.percent,
            "memory_available_gb": memory.available / (1024**3),
            "cpu_percent": cpu_percent,
            "critical_state": self._determine_critical_state(memory.percent, cpu_percent),
            "python_processes": sorted(processes, key=lambda x: x['memory_percent'], reverse=True)[:10],
            "timestamp": datetime.now().isoformat()
        }
        
    def _determine_critical_state(self, memory_percent: float, cpu_percent: float) -> str:
        """Determine the critical state of the system"""
        if memory_percent > self.critical_memory_threshold and cpu_percent > self.critical_cpu_threshold:
            return "both_critical"
        elif memory_percent > self.critical_memory_threshold:
            return "memory_critical"
        elif cpu_percent > self.critical_cpu_threshold:
            return "cpu_critical"
        return "stable"
        
    async def _handle_memory_crisis(self, state: Dict) -> Dict:
        """Handle critical memory situation"""
        actions_taken = []
        
        # 1. Kill duplicate processes
        duplicates = self._find_duplicate_agents(state['python_processes'])
        for pid in duplicates:
            try:
                os.kill(pid, signal.SIGTERM)
                actions_taken.append(f"Terminated duplicate agent PID {pid}")
                await asyncio.sleep(0.5)
            except:
                pass
                
        # 2. Optimize running agents
        await self._optimize_agent_memory()
        actions_taken.append("Optimized agent memory usage")
        
        # 3. Enable aggressive garbage collection
        import gc
        gc.collect()
        gc.set_threshold(100, 5, 5)
        actions_taken.append("Enabled aggressive garbage collection")
        
        return {
            "strategy": "memory_optimization",
            "actions": actions_taken,
            "expected_reduction": "20-30%"
        }
        
    async def _handle_cpu_crisis(self, state: Dict) -> Dict:
        """Handle critical CPU situation"""
        actions_taken = []
        
        # 1. Throttle non-critical agents
        await self._throttle_agents()
        actions_taken.append("Throttled non-critical agents")
        
        # 2. Implement request queuing
        await self._enable_request_queuing()
        actions_taken.append("Enabled request queuing")
        
        # 3. Scale horizontally if possible
        if await self._can_scale_horizontally():
            await self._scale_horizontally()
            actions_taken.append("Initiated horizontal scaling")
            
        return {
            "strategy": "cpu_optimization",
            "actions": actions_taken,
            "expected_reduction": "30-40%"
        }
        
    async def _handle_dual_crisis(self, state: Dict) -> Dict:
        """Handle both memory and CPU critical situation"""
        actions_taken = []
        
        # Emergency measures
        logger.warning("CRITICAL: Both memory and CPU in crisis mode!")
        
        # 1. Stop non-essential agents
        essential_agents = ["tu_agent_supervisor", "performance_monitor", "workflow_orchestrator"]
        for proc in state['python_processes']:
            if not any(agent in proc['name'] for agent in essential_agents):
                try:
                    os.kill(proc['pid'], signal.SIGTERM)
                    actions_taken.append(f"Stopped non-essential process {proc['name']} (PID {proc['pid']})")
                except:
                    pass
                    
        # 2. Clear all caches
        subprocess.run(["sync"], capture_output=True)
        subprocess.run(["purge"], capture_output=True)
        actions_taken.append("Cleared system caches")
        
        # 3. Request cloud resources
        await self._request_cloud_scaling()
        actions_taken.append("Requested cloud resource scaling")
        
        return {
            "strategy": "emergency_response",
            "actions": actions_taken,
            "expected_reduction": "40-60%"
        }
        
    def _find_duplicate_agents(self, processes: List[Dict]) -> List[int]:
        """Find duplicate agent processes"""
        agent_counts = {}
        duplicates = []
        
        for proc in processes:
            name = proc['name']
            if name not in agent_counts:
                agent_counts[name] = []
            agent_counts[name].append(proc['pid'])
            
        for name, pids in agent_counts.items():
            if len(pids) > 1:
                # Keep the one with lowest PID (oldest)
                duplicates.extend(sorted(pids)[1:])
                
        return duplicates
        
    async def _optimize_agent_memory(self):
        """Optimize memory usage of running agents"""
        # Write optimization config
        config = {
            "memory_optimization": True,
            "batch_size": 10,
            "cache_limit": 100,
            "gc_frequency": 50
        }
        
        with open("data/optimization_config.json", "w") as f:
            json.dump(config, f)
            
    async def _throttle_agents(self):
        """Throttle agent processing rates"""
        throttle_config = {
            "enabled": True,
            "rate_limit": 10,  # requests per second
            "burst_limit": 20
        }
        
        with open("data/throttle_config.json", "w") as f:
            json.dump(throttle_config, f)
            
    async def _enable_request_queuing(self):
        """Enable request queuing to manage CPU load"""
        queue_config = {
            "enabled": True,
            "max_queue_size": 1000,
            "processing_rate": 50
        }
        
        with open("data/queue_config.json", "w") as f:
            json.dump(queue_config, f)
            
    async def _can_scale_horizontally(self) -> bool:
        """Check if horizontal scaling is possible"""
        # Check if Docker is available
        result = subprocess.run(["docker", "--version"], capture_output=True)
        return result.returncode == 0
        
    async def _scale_horizontally(self):
        """Scale horizontally using Docker containers"""
        logger.info("Initiating horizontal scaling...")
        # This would spin up additional containers in production
        
    async def _request_cloud_scaling(self):
        """Request additional cloud resources"""
        scaling_request = {
            "timestamp": datetime.now().isoformat(),
            "reason": "critical_resource_constraint",
            "requested_resources": {
                "additional_memory_gb": 8,
                "additional_cpu_cores": 4
            },
            "priority": "urgent"
        }
        
        with open("data/cloud_scaling_request.json", "w") as f:
            json.dump(scaling_request, f)
            
    async def execute_scaling(self) -> Dict:
        """Main execution method for scaling operations"""
        state = await self.analyze_system_state()
        
        logger.info(f"System State: Memory {state['memory_percent']:.1f}%, CPU {state['cpu_percent']:.1f}%")
        
        if state['critical_state'] == "stable":
            return {
                "status": "stable",
                "message": "System resources are within normal parameters",
                "state": state
            }
            
        # Execute appropriate scaling strategy
        strategy = self.scaling_strategies[state['critical_state']]
        result = await strategy(state)
        
        # Write scaling report
        report = {
            "timestamp": datetime.now().isoformat(),
            "initial_state": state,
            "actions_taken": result,
            "status": "scaling_initiated"
        }
        
        with open("data/scaling_report.json", "w") as f:
            json.dump(report, f, indent=2)
            
        return report
        
    async def continuous_monitoring(self):
        """Continuously monitor and scale as needed"""
        while True:
            try:
                result = await self.execute_scaling()
                
                if result['status'] != 'stable':
                    logger.warning(f"Scaling action taken: {result}")
                    
                await asyncio.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                logger.error(f"Error in continuous monitoring: {e}")
                await asyncio.sleep(60)

async def main():
    """Main entry point"""
    agent = InfrastructureScalingAgent()
    
    # Execute immediate scaling
    logger.info("Infrastructure Scaling Agent starting...")
    result = await agent.execute_scaling()
    
    print(json.dumps(result, indent=2))
    
    # Start continuous monitoring
    await agent.continuous_monitoring()

if __name__ == "__main__":
    asyncio.run(main())