#!/usr/bin/env python3
"""
Integrated Autonomous Continue Agent
Integrates with the existing AiCan autonomous agent system
"""

import asyncio
import json
import logging
import signal
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

# Import AiCan autonomous system components
from autonomous_agents_simple import TuGuidedAgent
from run_continue_agent import ContinueAgentRunner
from continue_agent_config import ContinueAgentConfig, ContinueAgentPresets

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class ContinueTaskQueue:
    """Queue for autonomous continue tasks"""
    pending_tasks: List[Dict[str, Any]]
    completed_tasks: List[Dict[str, Any]]
    failed_tasks: List[Dict[str, Any]]
    
    def __init__(self):
        self.pending_tasks = []
        self.completed_tasks = []
        self.failed_tasks = []

class AutonomousContinueIntegratedAgent(TuGuidedAgent):
    """Autonomous continue agent that integrates with AiCan Tu guidance"""
    
    def __init__(self):
        super().__init__("AutonomousContinueAgent", "autonomous_continuation", interval=300)
        self.config = ContinueAgentConfig.from_file(Path("config/continue_agent_config.json"))
        self.runner = ContinueAgentRunner()
        self.task_queue = ContinueTaskQueue()
        self.is_initialized = False
        self.stats = {
            "tasks_completed": 0,
            "tasks_failed": 0,
            "total_iterations": 0,
            "total_cost": 0.0,
            "uptime_start": datetime.now()
        }
        
    async def initialize_runner(self):
        """Initialize the continue agent runner"""
        if not self.is_initialized:
            success = await self.runner.initialize()
            if success:
                self.is_initialized = True
                logger.info(f"✅ {self.name} runner initialized")
            else:
                logger.error(f"❌ {self.name} runner initialization failed")
            return success
        return True
        
    def add_continue_task(self, 
                         description: str,
                         prompt: str,
                         preset: str = "documentation",
                         priority: int = 1) -> str:
        """Add a task to the continue queue"""
        task_id = f"continue_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{len(self.task_queue.pending_tasks)}"
        
        task = {
            "task_id": task_id,
            "description": description,
            "prompt": prompt,
            "preset": preset,
            "priority": priority,
            "created_at": datetime.now().isoformat(),
            "status": "pending"
        }
        
        self.task_queue.pending_tasks.append(task)
        logger.info(f"📝 Added continue task: {description}")
        return task_id
        
    async def execute_task(self) -> Any:
        """Execute autonomous continue tasks under Tu guidance"""
        if not self.is_initialized:
            if not await self.initialize_runner():
                return
                
        # Check Tu guidance for resource allocation
        tu_data = self.get_tu_guidance()
        
        # Check if we should process tasks based on system state
        if not self._should_process_tasks(tu_data):
            logger.info(f"🔄 {self.name}: Waiting for better conditions")
            return
            
        # Process pending tasks
        if not self.task_queue.pending_tasks:
            # Auto-generate some demo tasks if queue is empty
            if self.task_count % 5 == 0:  # Every 5th execution
                await self._generate_demo_tasks()
            return
            
        # Sort tasks by priority
        self.task_queue.pending_tasks.sort(key=lambda x: x.get("priority", 1), reverse=True)
        
        # Process highest priority task
        task = self.task_queue.pending_tasks.pop(0)
        logger.info(f"🚀 Processing continue task: {task['description']}")
        
        try:
            # Execute the continue task
            success = await self.runner.run_task_from_preset(
                preset_name=task["preset"],
                prompt=task["prompt"],
                task_id=task["task_id"]
            )
            
            # Update task status
            task["status"] = "completed" if success else "failed"
            task["completed_at"] = datetime.now().isoformat()
            
            if success:
                self.task_queue.completed_tasks.append(task)
                self.stats["tasks_completed"] += 1
                logger.info(f"✅ Completed continue task: {task['description']}")
            else:
                self.task_queue.failed_tasks.append(task)
                self.stats["tasks_failed"] += 1
                logger.error(f"❌ Failed continue task: {task['description']}")
                
            # Update stats
            self.stats["total_iterations"] += 1
            
        except Exception as e:
            logger.error(f"Error executing continue task: {e}")
            task["status"] = "error"
            task["error"] = str(e)
            self.task_queue.failed_tasks.append(task)
            
        # Save queue state
        await self._save_queue_state()
        
    def _should_process_tasks(self, tu_data: Dict[str, Any]) -> bool:
        """Check if we should process tasks based on Tu guidance"""
        # Check Tu operational status
        if not tu_data.get("tu_status", {}).get("operational", False):
            return False
            
        # Check system resources
        metrics = tu_data.get("system_metrics", {})
        memory_percent = metrics.get("memory_percent", 0)
        cpu_percent = metrics.get("cpu_percent", 0)
        
        # Don't process if resources are high
        if memory_percent > 80 or cpu_percent > 80:
            return False
            
        # Check if we're within cost limits
        if self.stats["total_cost"] > self.config.default_max_cost_usd:
            logger.warning(f"Cost limit reached: ${self.stats['total_cost']:.2f}")
            return False
            
        # Check time limits (don't run during peak hours if configured)
        current_hour = datetime.now().hour
        if hasattr(self.config, 'quiet_hours') and current_hour in self.config.quiet_hours:
            return False
            
        return True
        
    async def _generate_demo_tasks(self):
        """Generate demo tasks to show functionality"""
        demo_tasks = [
            {
                "description": "Generate Python async programming guide",
                "prompt": "Write a comprehensive guide about Python async programming, covering asyncio, coroutines, tasks, and best practices.",
                "preset": "documentation"
            },
            {
                "description": "Create a REST API implementation",
                "prompt": "Create a complete REST API using FastAPI with authentication, database integration, and proper error handling.",
                "preset": "code_generation"
            },
            {
                "description": "Analyze AI orchestration patterns",
                "prompt": "Analyze different AI orchestration patterns and architectures, comparing their strengths and weaknesses.",
                "preset": "analysis"
            },
            {
                "description": "Write automation tutorial",
                "prompt": "Create a step-by-step tutorial for automating web tasks using Python and browser automation tools.",
                "preset": "tutorial"
            }
        ]
        
        # Add a random demo task
        import random
        demo_task = random.choice(demo_tasks)
        
        self.add_continue_task(
            description=demo_task["description"],
            prompt=demo_task["prompt"],
            preset=demo_task["preset"],
            priority=1
        )
        
        logger.info(f"🎲 Generated demo task: {demo_task['description']}")
        
    async def _save_queue_state(self):
        """Save queue state to file"""
        state = {
            "timestamp": datetime.now().isoformat(),
            "stats": self.stats,
            "pending_tasks": len(self.task_queue.pending_tasks),
            "completed_tasks": len(self.task_queue.completed_tasks),
            "failed_tasks": len(self.task_queue.failed_tasks),
            "queue": {
                "pending": self.task_queue.pending_tasks,
                "completed": self.task_queue.completed_tasks[-10:],  # Keep last 10
                "failed": self.task_queue.failed_tasks[-10:]  # Keep last 10
            }
        }
        
        state_file = Path("continue_agent_state.json")
        with open(state_file, 'w') as f:
            json.dump(state, f, indent=2)
            
    def get_status_report(self) -> Dict[str, Any]:
        """Get detailed status report"""
        uptime = datetime.now() - self.stats["uptime_start"]
        
        return {
            "agent_name": self.name,
            "status": "running" if self.running else "stopped",
            "initialized": self.is_initialized,
            "uptime": str(uptime),
            "stats": self.stats,
            "queue_status": {
                "pending": len(self.task_queue.pending_tasks),
                "completed": len(self.task_queue.completed_tasks),
                "failed": len(self.task_queue.failed_tasks)
            },
            "config": {
                "enabled": self.config.enabled,
                "max_cost": self.config.default_max_cost_usd,
                "safety_checks": self.config.safety_checks_enabled
            }
        }

class AutonomousContinueOrchestrator:
    """Orchestrator for the integrated continue agent"""
    
    def __init__(self):
        self.continue_agent = AutonomousContinueIntegratedAgent()
        self.running = False
        self.api_server = None
        
    async def start(self):
        """Start the orchestrator"""
        self.running = True
        
        print("""
╔══════════════════════════════════════════════════════════════╗
║      🤖 Autonomous Continue Agent - Integrated System        ║
║        Continuous AI Model Automation with Tu Guidance       ║
╚══════════════════════════════════════════════════════════════╝
        """)
        
        logger.info("🚀 Starting Autonomous Continue Agent...")
        
        # Start the continue agent
        agent_task = asyncio.create_task(self.continue_agent.run())
        
        # Start API server for external task submission
        api_task = asyncio.create_task(self._start_api_server())
        
        # Start status reporting
        status_task = asyncio.create_task(self._status_reporter())
        
        logger.info("✅ All services started")
        
        # Display initial status
        await self._display_startup_info()
        
        try:
            await asyncio.gather(agent_task, api_task, status_task)
        except asyncio.CancelledError:
            logger.info("🛑 Orchestrator stopped")
            
    async def _start_api_server(self):
        """Start simple API server for task submission"""
        try:
            from aiohttp import web, web_request
            from aiohttp.web_response import Response
            
            async def add_task_handler(request: web_request.Request) -> Response:
                """Handle task addition requests"""
                try:
                    data = await request.json()
                    
                    task_id = self.continue_agent.add_continue_task(
                        description=data.get("description", ""),
                        prompt=data.get("prompt", ""),
                        preset=data.get("preset", "documentation"),
                        priority=data.get("priority", 1)
                    )
                    
                    return web.json_response({
                        "status": "success",
                        "task_id": task_id,
                        "message": "Task added to queue"
                    })
                    
                except Exception as e:
                    return web.json_response({
                        "status": "error",
                        "message": str(e)
                    }, status=400)
                    
            async def status_handler(request: web_request.Request) -> Response:
                """Handle status requests"""
                status = self.continue_agent.get_status_report()
                return web.json_response(status)
                
            async def presets_handler(request: web_request.Request) -> Response:
                """Handle presets list requests"""
                presets = {}
                for preset_name in ContinueAgentPresets.list_presets():
                    presets[preset_name] = ContinueAgentPresets.get_preset(preset_name)
                return web.json_response({"presets": presets})
                
            # Create web app
            app = web.Application()
            app.router.add_post('/api/tasks', add_task_handler)
            app.router.add_get('/api/status', status_handler)
            app.router.add_get('/api/presets', presets_handler)
            
            # Start server
            runner = web.AppRunner(app)
            await runner.setup()
            site = web.TCPSite(runner, 'localhost', 8080)
            await site.start()
            
            logger.info("🌐 API server started on http://localhost:8080")
            
            # Keep server running
            while self.running:
                await asyncio.sleep(1)
                
        except ImportError:
            logger.warning("aiohttp not available, API server disabled")
            while self.running:
                await asyncio.sleep(1)
        except Exception as e:
            logger.error(f"API server error: {e}")
            
    async def _status_reporter(self):
        """Report status periodically"""
        while self.running:
            await asyncio.sleep(300)  # Every 5 minutes
            
            status = self.continue_agent.get_status_report()
            
            logger.info(f"📊 STATUS UPDATE:")
            logger.info(f"   Uptime: {status['uptime']}")
            logger.info(f"   Tasks completed: {status['stats']['tasks_completed']}")
            logger.info(f"   Tasks failed: {status['stats']['tasks_failed']}")
            logger.info(f"   Queue: {status['queue_status']['pending']} pending")
            
    async def _display_startup_info(self):
        """Display startup information"""
        await asyncio.sleep(2)  # Wait for initialization
        
        print(f"\n✅ Autonomous Continue Agent Active")
        print(f"🎯 Specialized in: Continuous AI model automation")
        print(f"📊 Queue: {len(self.continue_agent.task_queue.pending_tasks)} pending tasks")
        print(f"⚙️  Configuration: {self.continue_agent.config.enabled}")
        
        # Show available presets
        presets = ContinueAgentPresets.list_presets()
        print(f"\n📋 Available Presets ({len(presets)}):")
        for preset in presets[:3]:  # Show first 3
            description = ContinueAgentPresets.get_preset(preset).get("description", "")
            print(f"   • {preset}: {description}")
        if len(presets) > 3:
            print(f"   ... and {len(presets) - 3} more")
            
        print(f"\n🌐 API Endpoints:")
        print(f"   POST http://localhost:8080/api/tasks - Add task")
        print(f"   GET  http://localhost:8080/api/status - Get status")
        print(f"   GET  http://localhost:8080/api/presets - List presets")
        
        print(f"\n📝 Logs: tail -f logs/autonomous_continue_agent.log")
        print(f"📊 State: cat continue_agent_state.json")
        print(f"🛑 Press Ctrl+C to stop")
        
    async def stop(self):
        """Stop the orchestrator"""
        self.running = False
        self.continue_agent.stop()
        logger.info("✅ Orchestrator stopped")

async def main():
    """Main function"""
    orchestrator = AutonomousContinueOrchestrator()
    
    # Setup signal handlers
    def signal_handler(sig, frame):
        logger.info("🛑 Shutdown signal received")
        asyncio.create_task(orchestrator.stop())
        sys.exit(0)
        
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        await orchestrator.start()
    except KeyboardInterrupt:
        await orchestrator.stop()

if __name__ == "__main__":
    asyncio.run(main())