#!/usr/bin/env python3
"""
Integrated System Demonstration

Shows how all the implemented components work together:
- Memory optimization
- Enhanced health monitoring with auto-restart
- Self-healing workflows
- Tu Agent supervisor integration
"""

import asyncio
import logging
import json
from datetime import datetime
from pathlib import Path

# Import our custom modules
import sys
sys.path.append('/Users/nguythe/AiCan_2.0')
from aican.optimization.memory_manager import memory_manager, initialize_memory_management
from aican.workflows.self_healing_workflow import (
    SelfHealingWorkflow, WorkflowStep, HealingStrategy,
    workflow_monitor, DataProcessingWorkflow
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class IntegratedSystemDemo:
    """Demonstrates the integrated production system"""
    
    def __init__(self):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.status_file = self.base_path / "data" / "demo_status.json"
        
    async def run_demo(self):
        """Run the complete system demonstration"""
        logger.info("=== Starting Integrated System Demo ===")
        
        # Step 1: Show current system status
        await self.show_system_status()
        
        # Step 2: Demonstrate memory optimization
        await self.demo_memory_optimization()
        
        # Step 3: Demonstrate self-healing workflow
        await self.demo_self_healing_workflow()
        
        # Step 4: Show integrated metrics
        await self.show_integrated_metrics()
        
        logger.info("=== Demo Completed Successfully ===")
        
    async def show_system_status(self):
        """Display current system status"""
        logger.info("\n--- Current System Status ---")
        
        # Read production status
        prod_status_file = self.base_path / "data" / "production_status.json"
        if prod_status_file.exists():
            with open(prod_status_file, 'r') as f:
                status = json.load(f)
                
            logger.info(f"System Status: {status.get('system_status', 'unknown')}")
            logger.info(f"Health Score: {status.get('health_score', 0)}")
            logger.info(f"Memory Optimization: {status.get('memory_optimization_enabled', False)}")
            logger.info("Core Systems:")
            for system, state in status.get('core_systems', {}).items():
                logger.info(f"  - {system}: {state}")
                
        # Check processes
        import psutil
        logger.info("\nRunning Processes:")
        processes = [
            "enhanced_health_monitor",
            "start_tu_agent_simple",
            "deploy_code_improver",
            "workflow_manager"
        ]
        
        for proc_name in processes:
            found = False
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    cmdline = ' '.join(proc.info['cmdline'] or [])
                    if proc_name in cmdline:
                        logger.info(f"  ✓ {proc_name} (PID: {proc.info['pid']})")
                        found = True
                        break
                except:
                    continue
            if not found:
                logger.info(f"  ✗ {proc_name} (not running)")
                
    async def demo_memory_optimization(self):
        """Demonstrate memory optimization capabilities"""
        logger.info("\n--- Memory Optimization Demo ---")
        
        # Initialize if not already done
        if not hasattr(memory_manager, '_running') or not memory_manager._running:
            await initialize_memory_management()
            
        # Get current memory stats
        memory_stats = memory_manager.get_stats()
        logger.info(f"Current Memory Usage: {memory_stats['current_memory']['percent']:.1f}%")
        
        # Force optimization
        logger.info("Triggering memory optimization...")
        result = await memory_manager.optimize_memory()
        
        logger.info(f"Memory freed: {result.get('memory_freed_mb', 0):.1f} MB")
        logger.info(f"Optimizations performed: {len(result.get('optimizations', []))}")
        
        for opt in result.get('optimizations', []):
            logger.info(f"  - {opt['operation']}: {opt}")
            
    async def demo_self_healing_workflow(self):
        """Demonstrate self-healing workflow capabilities"""
        logger.info("\n--- Self-Healing Workflow Demo ---")
        
        # Create a demo workflow
        workflow = DataProcessingWorkflow()
        
        # Register with monitor
        await workflow_monitor.register_workflow(workflow)
        
        # Execute workflow
        logger.info("Executing data processing workflow...")
        try:
            result = await workflow.execute({"input_data": "demo_data"})
            logger.info(f"Workflow completed: {result}")
            
            # Show healing capabilities
            if workflow.healing_history:
                logger.info(f"Healing events: {len(workflow.healing_history)}")
                for event in workflow.healing_history:
                    logger.info(f"  - {event.error.step_name}: {event.error.message}")
                    
        except Exception as e:
            logger.error(f"Workflow failed: {e}")
            
        # Show workflow metrics
        metrics_file = self.base_path / "data" / "workflows" / "metrics_report.json"
        if metrics_file.exists():
            with open(metrics_file, 'r') as f:
                metrics = json.load(f)
                logger.info(f"Workflow Metrics: {metrics}")
                
    async def show_integrated_metrics(self):
        """Show integrated system metrics"""
        logger.info("\n--- Integrated System Metrics ---")
        
        # Memory manager stats
        mem_stats = memory_manager.get_stats()
        logger.info("Memory Management:")
        logger.info(f"  - Cleanup runs: {mem_stats['cleanup_stats'].get('total_runs', 0)}")
        logger.info(f"  - Total freed: {mem_stats['cleanup_stats'].get('total_memory_freed_mb', 0):.1f} MB")
        logger.info(f"  - Resource pools: {len(mem_stats['resource_pools'])}")
        
        # Health monitoring stats
        health_metrics_file = self.base_path / "deployment" / "data" / "enhanced_health_metrics.json"
        if health_metrics_file.exists():
            with open(health_metrics_file, 'r') as f:
                health_data = json.load(f)
                
            current = health_data.get('current', {})
            logger.info("\nHealth Monitoring:")
            logger.info(f"  - CPU: {current.get('cpu_percent', 0):.1f}%")
            logger.info(f"  - Memory: {current.get('memory', {}).get('percent', 0):.1f}%")
            logger.info(f"  - Health Score: {current.get('health_score', 0)}")
            logger.info(f"  - Status: {current.get('status', 'unknown')}")
            
            # Restart attempts
            restart_attempts = health_data.get('restart_attempts', {})
            if restart_attempts:
                logger.info("\nProcess Restart History:")
                for process, info in restart_attempts.items():
                    logger.info(f"  - {process}: {info.get('count', 0)} attempts")
                    
        # Tu Agent status
        tu_status_file = self.base_path / "data" / "tu_agent" / "status.json"
        if tu_status_file.exists():
            with open(tu_status_file, 'r') as f:
                tu_status = json.load(f)
                
            logger.info("\nTu Agent Status:")
            logger.info(f"  - Status: {tu_status.get('status', 'unknown')}")
            logger.info(f"  - Approvals Pending: {tu_status.get('approvals_pending', 0)}")
            logger.info(f"  - Last Update: {tu_status.get('last_update', 'never')}")
            
        # Save demo status
        demo_status = {
            "timestamp": datetime.now().isoformat(),
            "demo_completed": True,
            "components_tested": [
                "memory_optimization",
                "health_monitoring",
                "self_healing_workflows",
                "tu_agent_integration"
            ],
            "overall_health": current.get('health_score', 0) if 'current' in locals() else 0
        }
        
        with open(self.status_file, 'w') as f:
            json.dump(demo_status, f, indent=2)
            
        logger.info(f"\nDemo status saved to: {self.status_file}")


async def main():
    """Main entry point"""
    demo = IntegratedSystemDemo()
    await demo.run_demo()


if __name__ == "__main__":
    asyncio.run(main())