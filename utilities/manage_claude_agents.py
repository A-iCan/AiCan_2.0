#!/usr/bin/env python3
"""
Multi-Claude Agent Management System
AiCan 2.0 - Real-time monitoring and management for deployed Claude agents
Chain of Command: Claude Code → Tu Agent → User
"""

import asyncio
import json
import aiohttp
import time
import psutil
from datetime import datetime
from typing import Dict, List, Any, Optional
from pathlib import Path
import argparse
import sys

class AgentManager:
    """Manage deployed Claude agents"""
    
    def __init__(self, config_path: str = "multi_claude_config.json"):
        self.config_path = config_path
        self.config = self._load_config()
        self.agents = self._get_agent_endpoints()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration"""
        try:
            with open(self.config_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"❌ Failed to load config: {e}")
            sys.exit(1)
    
    def _get_agent_endpoints(self) -> List[Dict[str, Any]]:
        """Get agent endpoints from config"""
        agents = []
        for instance in self.config['claude_instances']:
            agents.append({
                'name': instance['name'],
                'id': instance['id'],
                'port': instance['port'],
                'health_url': f"http://localhost:{instance['port']}/health",
                'execute_url': f"http://localhost:{instance['port']}/execute",
                'specialization': instance['specialization'],
                'capabilities': instance['capabilities']
            })
        return agents
    
    async def check_agent_health(self, agent: Dict[str, Any]) -> Dict[str, Any]:
        """Check health of a single agent"""
        try:
            timeout = aiohttp.ClientTimeout(total=5)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(agent['health_url']) as response:
                    if response.status == 200:
                        health_data = await response.json()
                        return {
                            'agent': agent['name'],
                            'status': 'healthy',
                            'response_time': time.time(),
                            'data': health_data
                        }
                    else:
                        return {
                            'agent': agent['name'],
                            'status': 'unhealthy',
                            'error': f"HTTP {response.status}"
                        }
        except Exception as e:
            return {
                'agent': agent['name'],
                'status': 'down',
                'error': str(e)
            }
    
    async def check_all_agents_health(self) -> List[Dict[str, Any]]:
        """Check health of all agents"""
        tasks = [self.check_agent_health(agent) for agent in self.agents]
        return await asyncio.gather(*tasks)
    
    async def execute_task_on_agent(self, agent: Dict[str, Any], task_description: str, 
                                  task_id: str = None) -> Dict[str, Any]:
        """Execute a task on a specific agent"""
        if not task_id:
            task_id = f"task_{int(time.time())}"
        
        task_request = {
            "task_id": task_id,
            "description": task_description,
            "priority": 5,
            "timeout": 300,
            "context": {}
        }
        
        try:
            timeout = aiohttp.ClientTimeout(total=30)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(
                    agent['execute_url'], 
                    json=task_request,
                    headers={'Content-Type': 'application/json'}
                ) as response:
                    if response.status == 200:
                        result = await response.json()
                        return {
                            'agent': agent['name'],
                            'task_id': task_id,
                            'success': True,
                            'result': result
                        }
                    else:
                        error_text = await response.text()
                        return {
                            'agent': agent['name'],
                            'task_id': task_id,
                            'success': False,
                            'error': f"HTTP {response.status}: {error_text}"
                        }
        except Exception as e:
            return {
                'agent': agent['name'],
                'task_id': task_id,
                'success': False,
                'error': str(e)
            }
    
    async def load_balance_task(self, task_description: str, 
                              preferred_capability: str = None) -> Dict[str, Any]:
        """Load balance a task across available agents"""
        # Check agent health first
        health_results = await self.check_all_agents_health()
        healthy_agents = [
            agent for agent, health in zip(self.agents, health_results) 
            if health['status'] == 'healthy'
        ]
        
        if not healthy_agents:
            return {
                'success': False,
                'error': 'No healthy agents available'
            }
        
        # Find best agent based on capability
        best_agent = None
        if preferred_capability:
            for agent in healthy_agents:
                if preferred_capability in agent['capabilities']:
                    best_agent = agent
                    break
        
        # If no capability match, use first healthy agent
        if not best_agent:
            best_agent = healthy_agents[0]
        
        # Execute task
        result = await self.execute_task_on_agent(best_agent, task_description)
        result['load_balancer'] = {
            'selected_agent': best_agent['name'],
            'selection_reason': f"Capability match: {preferred_capability}" if preferred_capability else "First available",
            'healthy_agents_count': len(healthy_agents),
            'total_agents_count': len(self.agents)
        }
        
        return result
    
    def get_system_metrics(self) -> Dict[str, Any]:
        """Get system-level metrics"""
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        # Get process information for our agents
        agent_processes = []
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent', 'cmdline']):
            try:
                if any('claude' in str(cmd) and 'agent' in str(cmd) for cmd in proc.info['cmdline'] or []):
                    agent_processes.append({
                        'pid': proc.info['pid'],
                        'name': proc.info['name'],
                        'cpu_percent': proc.info['cpu_percent'],
                        'memory_percent': proc.info['memory_percent']
                    })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        
        return {
            'timestamp': datetime.now().isoformat(),
            'system': {
                'cpu_percent': cpu_percent,
                'memory_percent': memory.percent,
                'memory_available_gb': memory.available / (1024**3),
                'disk_percent': disk.percent,
                'disk_free_gb': disk.free / (1024**3)
            },
            'agent_processes': agent_processes,
            'agent_process_count': len(agent_processes)
        }
    
    async def monitor_agents(self, duration_seconds: int = 60, interval_seconds: int = 10):
        """Monitor agents for a specified duration"""
        print(f"🔍 Monitoring agents for {duration_seconds} seconds (interval: {interval_seconds}s)")
        print("=" * 80)
        
        start_time = time.time()
        iteration = 0
        
        while time.time() - start_time < duration_seconds:
            iteration += 1
            print(f"\n📊 Monitoring Iteration {iteration} - {datetime.now().strftime('%H:%M:%S')}")
            print("-" * 60)
            
            # Check agent health
            health_results = await self.check_all_agents_health()
            
            healthy_count = sum(1 for h in health_results if h['status'] == 'healthy')
            total_count = len(health_results)
            
            print(f"🎯 Agent Health: {healthy_count}/{total_count} healthy")
            
            for health in health_results:
                status_icon = "✅" if health['status'] == 'healthy' else "❌"
                print(f"   {status_icon} {health['agent']}: {health['status']}")
                if health['status'] != 'healthy' and 'error' in health:
                    print(f"      Error: {health['error']}")
            
            # System metrics
            metrics = self.get_system_metrics()
            print(f"\n🖥️  System Metrics:")
            print(f"   CPU: {metrics['system']['cpu_percent']:.1f}%")
            print(f"   Memory: {metrics['system']['memory_percent']:.1f}%")
            print(f"   Agent Processes: {metrics['agent_process_count']}")
            
            # Wait for next iteration
            if time.time() - start_time < duration_seconds:
                await asyncio.sleep(interval_seconds)
        
        print(f"\n✅ Monitoring completed after {duration_seconds} seconds")
    
    def print_agent_info(self):
        """Print detailed agent information"""
        print("🤖 Configured Claude Agents")
        print("=" * 80)
        
        for agent in self.agents:
            print(f"\n📋 {agent['name']} ({agent['id']})")
            print(f"   Port: {agent['port']}")
            print(f"   Specialization: {agent['specialization']}")
            print(f"   Capabilities: {', '.join(agent['capabilities'])}")
            print(f"   Health URL: {agent['health_url']}")
            print(f"   Execute URL: {agent['execute_url']}")

async def main():
    """Main management function"""
    parser = argparse.ArgumentParser(description="AiCan 2.0 Multi-Claude Agent Management")
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Health check command
    health_parser = subparsers.add_parser('health', help='Check agent health')
    
    # Execute command
    execute_parser = subparsers.add_parser('execute', help='Execute task on agent')
    execute_parser.add_argument('task', help='Task description')
    execute_parser.add_argument('--agent', help='Specific agent name')
    execute_parser.add_argument('--capability', help='Preferred capability')
    
    # Monitor command
    monitor_parser = subparsers.add_parser('monitor', help='Monitor agents')
    monitor_parser.add_argument('--duration', type=int, default=60, help='Monitoring duration (seconds)')
    monitor_parser.add_argument('--interval', type=int, default=10, help='Check interval (seconds)')
    
    # Info command
    info_parser = subparsers.add_parser('info', help='Show agent information')
    
    # Metrics command
    metrics_parser = subparsers.add_parser('metrics', help='Show system metrics')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    manager = AgentManager()
    
    if args.command == 'health':
        print("🔍 Checking agent health...")
        health_results = await manager.check_all_agents_health()
        
        print("=" * 60)
        healthy_count = 0
        for health in health_results:
            status_icon = "✅" if health['status'] == 'healthy' else "❌"
            print(f"{status_icon} {health['agent']}: {health['status']}")
            
            if health['status'] == 'healthy':
                healthy_count += 1
                if 'data' in health:
                    data = health['data']
                    print(f"   Uptime: {data.get('uptime', 'Unknown')}")
                    print(f"   Capabilities: {', '.join(data.get('capabilities', []))}")
            else:
                print(f"   Error: {health.get('error', 'Unknown error')}")
        
        print("=" * 60)
        print(f"📊 Summary: {healthy_count}/{len(health_results)} agents healthy")
    
    elif args.command == 'execute':
        print(f"⚡ Executing task: {args.task}")
        
        if args.agent:
            # Execute on specific agent
            target_agent = None
            for agent in manager.agents:
                if agent['name'] == args.agent:
                    target_agent = agent
                    break
            
            if not target_agent:
                print(f"❌ Agent '{args.agent}' not found")
                return
            
            result = await manager.execute_task_on_agent(target_agent, args.task)
        else:
            # Load balance the task
            result = await manager.load_balance_task(args.task, args.capability)
        
        print("=" * 60)
        if result['success']:
            print(f"✅ Task executed successfully")
            print(f"   Agent: {result.get('agent', 'Unknown')}")
            print(f"   Task ID: {result.get('task_id', 'Unknown')}")
            if 'result' in result:
                task_result = result['result']
                print(f"   Execution Time: {task_result.get('execution_time', 0):.2f}s")
                print(f"   Result: {json.dumps(task_result.get('result', {}), indent=2)}")
        else:
            print(f"❌ Task execution failed")
            print(f"   Error: {result.get('error', 'Unknown error')}")
    
    elif args.command == 'monitor':
        await manager.monitor_agents(args.duration, args.interval)
    
    elif args.command == 'info':
        manager.print_agent_info()
    
    elif args.command == 'metrics':
        print("📊 System Metrics")
        print("=" * 60)
        
        metrics = manager.get_system_metrics()
        system = metrics['system']
        
        print(f"🖥️  System Resources:")
        print(f"   CPU Usage: {system['cpu_percent']:.1f}%")
        print(f"   Memory Usage: {system['memory_percent']:.1f}%")
        print(f"   Available Memory: {system['memory_available_gb']:.1f} GB")
        print(f"   Disk Usage: {system['disk_percent']:.1f}%")
        print(f"   Free Disk Space: {system['disk_free_gb']:.1f} GB")
        
        print(f"\n🤖 Agent Processes ({metrics['agent_process_count']} running):")
        for proc in metrics['agent_processes']:
            print(f"   PID {proc['pid']}: CPU {proc['cpu_percent']:.1f}%, Memory {proc['memory_percent']:.1f}%")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Management interrupted by user")
    except Exception as e:
        print(f"\n❌ Management error: {e}")
        sys.exit(1)
