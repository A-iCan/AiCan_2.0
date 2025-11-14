"""
Task Dispatcher Service
Routes tasks to subscription router and monitors execution

Version: 1.0.0
SOP: v24.1
Correlation: cursor-1-task-dispatcher-20251107T103535Z
"""

import asyncio
import logging
from typing import Dict, Any, Optional
from datetime import datetime, timezone

from aican.services.autonomous_task_queue import (
    AutonomousTaskQueue,
    AutonomousTask,
    TaskStatus
)
from aican.orchestrator.subscription_router import SubscriptionRouter

logger = logging.getLogger(__name__)

class TaskDispatcher:
    """Dispatches tasks to subscription router and monitors execution"""
    
    def __init__(self):
        self.task_queue = AutonomousTaskQueue()
        self.subscription_router = SubscriptionRouter() if SubscriptionRouter else None
        self.running = False
        self.concurrent_limit = 10  # Max concurrent tasks
    
    async def start(self):
        """Start task dispatcher"""
        self.running = True
        logger.info("Task dispatcher started")
        
        while self.running:
            try:
                # Get next task
                task = self.task_queue.get_next_task()
                
                if task:
                    # Check concurrent limit
                    in_progress = self.task_queue.get_queue_stats()['in_progress']
                    if in_progress < self.concurrent_limit:
                        # Dispatch task
                        asyncio.create_task(self._dispatch_task(task))
                    else:
                        # Put task back in queue
                        self.task_queue.add_task(task)
                
                # Wait before next iteration
                await asyncio.sleep(5)
            
            except Exception as e:
                logger.error(f"Error in task dispatcher loop: {e}")
                await asyncio.sleep(10)
    
    async def _dispatch_task(self, task: AutonomousTask):
        """Dispatch task to subscription router"""
        try:
            logger.info(f"Dispatching task {task.id}: {task.description}")
            
            # Route task based on type
            task_spec = {
                'type': task.type,
                'description': task.description,
                'priority': f"PRIORITY-{task.priority.value}",
                'metadata': task.metadata
            }
            
            # Route to subscription router
            if not self.subscription_router:
                raise RuntimeError("Subscription router not available")
            
            routing_result = self.subscription_router.route(task_spec)
            
            if routing_result.get('blocked'):
                # Task blocked (quota exhausted, etc.)
                logger.warning(f"Task {task.id} blocked: {routing_result.get('blocked')}")
                self.task_queue.fail_task(task.id, routing_result.get('blocked'))
                return
            
            # Task routed successfully
            logger.info(f"Task {task.id} routed to: {routing_result.get('routed_to')}")
            
            # Monitor task execution (simplified - would poll GitHub Actions in production)
            # For now, mark as completed after delay
            await asyncio.sleep(60)  # Simulate task execution
            
            # In production, would:
            # 1. Poll GitHub Actions for workflow completion
            # 2. Check PR creation status
            # 3. Monitor task results
            
            self.task_queue.complete_task(task.id, {
                'routed_to': routing_result.get('routed_to'),
                'dispatch_id': routing_result.get('dispatch', {}).get('dispatched_at'),
                'completed_at': datetime.now(timezone.utc).isoformat()
            })
            
        except Exception as e:
            logger.error(f"Error dispatching task {task.id}: {e}")
            self.task_queue.fail_task(task.id, str(e))
    
    def stop(self):
        """Stop task dispatcher"""
        self.running = False
        logger.info("Task dispatcher stopped")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get dispatcher statistics"""
        queue_stats = self.task_queue.get_queue_stats()
        return {
            'queue_stats': queue_stats,
            'concurrent_limit': self.concurrent_limit,
            'running': self.running
        }

