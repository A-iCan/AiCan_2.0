#!/usr/bin/env python3
"""
DevAge LangGraph Runner Service
Processes tasks from Redis queue using LangGraph workflows
"""

import asyncio
import json
import logging
import os
import signal
import sys
import time
import traceback
from datetime import datetime
from typing import Any, Dict, List, Optional

import redis
from dataclasses import dataclass, asdict

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('langgraph_runner')

# Configuration
REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379')
INPUT_QUEUE = 'devage:langgraph_tasks'
OUTPUT_QUEUE = 'devage:truth_validation'
POLL_INTERVAL = int(os.getenv('POLL_INTERVAL', '5'))  # seconds
MAX_RETRIES = int(os.getenv('MAX_RETRIES', '3'))
PROCESSING_TIMEOUT = int(os.getenv('PROCESSING_TIMEOUT', '300'))  # 5 minutes

@dataclass
class TaskResult:
    """Represents the result of processing a task"""
    task_id: str
    status: str  # 'success', 'error', 'timeout'
    result: Optional[Dict[str, Any]]
    error_message: Optional[str]
    processing_time: float
    timestamp: str
    
    def to_redis_payload(self) -> str:
        """Convert to JSON payload for Redis queue"""
        return json.dumps(asdict(self))

class LangGraphRunner:
    """Processes tasks from Redis queue using LangGraph workflows"""
    
    def __init__(self):
        self.redis_client = None
        self.running = False
        self.stats = {
            'tasks_processed': 0,
            'tasks_successful': 0,
            'tasks_failed': 0,
            'processing_time_total': 0.0,
            'start_time': time.time()
        }
        
    async def initialize(self):
        """Initialize Redis connection and validate configuration"""
        try:
            self.redis_client = redis.from_url(REDIS_URL, decode_responses=True)
            
            # Test Redis connection
            self.redis_client.ping()
            logger.info("Redis connection established")
            
            logger.info(f"LangGraph runner initialized - polling every {POLL_INTERVAL}s")
            logger.info(f"Input queue: {INPUT_QUEUE}")
            logger.info(f"Output queue: {OUTPUT_QUEUE}")
            logger.info(f"Max retries: {MAX_RETRIES}")
            logger.info(f"Processing timeout: {PROCESSING_TIMEOUT}s")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize: {e}")
            return False
    
    async def process_langgraph_task(self, task_data: Dict[str, Any]) -> TaskResult:
        """Process a single task using LangGraph workflow"""
        task_id = task_data.get('id', 'unknown')
        start_time = time.time()
        
        try:
            logger.info(f"Processing task {task_id}: {task_data.get('title', 'Untitled')}")
            
            # Simulate LangGraph processing
            # In a real implementation, this would:
            # 1. Parse the task type and parameters
            # 2. Select appropriate LangGraph workflow
            # 3. Execute the workflow with the task data
            # 4. Return structured results
            
            # For now, simulate different processing scenarios
            task_type = task_data.get('status', 'Unknown').lower()
            
            if task_type == 'error':
                # Simulate error condition
                raise Exception("Simulated processing error")
            
            elif task_type == 'timeout':
                # Simulate timeout condition
                await asyncio.sleep(PROCESSING_TIMEOUT + 1)
            
            else:
                # Simulate successful processing
                processing_delay = 2.0 + (hash(task_id) % 5)  # 2-7 seconds
                await asyncio.sleep(processing_delay)
                
                # Generate mock result based on task
                result = {
                    'task_id': task_id,
                    'workflow_type': 'notion_task_processor',
                    'input_data': {
                        'title': task_data.get('title', ''),
                        'description': task_data.get('description', ''),
                        'priority': task_data.get('priority', 'Medium')
                    },
                    'output_data': {
                        'processed_title': f"Processed: {task_data.get('title', '')}",
                        'analysis': f"LangGraph analysis of {task_type} task",
                        'recommendations': [
                            "Implement automated workflow",
                            "Add validation checkpoints",
                            "Monitor performance metrics"
                        ],
                        'confidence_score': 0.85,
                        'processing_nodes': ['input_parser', 'task_analyzer', 'result_generator']
                    },
                    'metadata': {
                        'workflow_version': '1.0.0',
                        'processing_model': 'gpt-4',
                        'tokens_used': 1250,
                        'cost_usd': 0.025
                    }
                }
            
            processing_time = time.time() - start_time
            
            return TaskResult(
                task_id=task_id,
                status='success',
                result=result,
                error_message=None,
                processing_time=processing_time,
                timestamp=datetime.utcnow().isoformat()
            )
            
        except asyncio.TimeoutError:
            processing_time = time.time() - start_time
            logger.error(f"Task {task_id} timed out after {processing_time:.2f}s")
            
            return TaskResult(
                task_id=task_id,
                status='timeout',
                result=None,
                error_message=f"Processing timeout after {processing_time:.2f}s",
                processing_time=processing_time,
                timestamp=datetime.utcnow().isoformat()
            )
            
        except Exception as e:
            processing_time = time.time() - start_time
            error_msg = f"Processing error: {str(e)}"
            logger.error(f"Task {task_id} failed: {error_msg}")
            logger.debug(f"Task {task_id} traceback: {traceback.format_exc()}")
            
            return TaskResult(
                task_id=task_id,
                status='error',
                result=None,
                error_message=error_msg,
                processing_time=processing_time,
                timestamp=datetime.utcnow().isoformat()
            )
    
    async def process_queue(self):
        """Process tasks from the Redis queue"""
        try:
            # Get task from queue (blocking pop with timeout)
            result = self.redis_client.blpop([INPUT_QUEUE], timeout=POLL_INTERVAL)
            
            if not result:
                # No task available, continue polling
                logger.debug("No tasks in queue, continuing...")
                return
            
            queue_name, task_payload = result
            logger.debug(f"Received task from {queue_name}")
            
            # Parse task data
            try:
                task_data = json.loads(task_payload)
            except json.JSONDecodeError as e:
                logger.error(f"Invalid JSON in task payload: {e}")
                return
            
            # Process the task with timeout
            try:
                task_result = await asyncio.wait_for(
                    self.process_langgraph_task(task_data),
                    timeout=PROCESSING_TIMEOUT
                )
            except asyncio.TimeoutError:
                task_result = TaskResult(
                    task_id=task_data.get('id', 'unknown'),
                    status='timeout',
                    result=None,
                    error_message=f"Processing timeout after {PROCESSING_TIMEOUT}s",
                    processing_time=PROCESSING_TIMEOUT,
                    timestamp=datetime.utcnow().isoformat()
                )
            
            # Update statistics
            self.stats['tasks_processed'] += 1
            self.stats['processing_time_total'] += task_result.processing_time
            
            if task_result.status == 'success':
                self.stats['tasks_successful'] += 1
                logger.info(f"Task {task_result.task_id} completed successfully in {task_result.processing_time:.2f}s")
            else:
                self.stats['tasks_failed'] += 1
                logger.error(f"Task {task_result.task_id} failed: {task_result.error_message}")
            
            # Send result to truth validation queue
            try:
                result_payload = task_result.to_redis_payload()
                self.redis_client.rpush(OUTPUT_QUEUE, result_payload)
                logger.debug(f"Sent result for task {task_result.task_id} to {OUTPUT_QUEUE}")
            except Exception as e:
                logger.error(f"Failed to queue result for task {task_result.task_id}: {e}")
            
            # Update Redis stats
            self.update_redis_stats()
            
        except Exception as e:
            logger.error(f"Error processing queue: {e}")
            logger.debug(f"Queue processing traceback: {traceback.format_exc()}")
    
    def update_redis_stats(self):
        """Update Redis with processing statistics"""
        try:
            uptime = time.time() - self.stats['start_time']
            avg_processing_time = 0.0
            
            if self.stats['tasks_processed'] > 0:
                avg_processing_time = self.stats['processing_time_total'] / self.stats['tasks_processed']
            
            stats = {
                'service': 'langgraph_runner',
                'uptime_seconds': uptime,
                'tasks_processed': self.stats['tasks_processed'],
                'tasks_successful': self.stats['tasks_successful'],
                'tasks_failed': self.stats['tasks_failed'],
                'success_rate': (self.stats['tasks_successful'] / max(1, self.stats['tasks_processed'])) * 100,
                'avg_processing_time': avg_processing_time,
                'input_queue_size': self.redis_client.llen(INPUT_QUEUE),
                'output_queue_size': self.redis_client.llen(OUTPUT_QUEUE),
                'last_update': datetime.utcnow().isoformat()
            }
            
            self.redis_client.set('devage:langgraph_runner:stats', json.dumps(stats), ex=3600)
            
        except Exception as e:
            logger.error(f"Failed to update Redis stats: {e}")
    
    async def run(self):
        """Main service loop"""
        self.running = True
        logger.info("Starting LangGraph runner service")
        
        while self.running:
            try:
                await self.process_queue()
                
            except Exception as e:
                logger.error(f"Unexpected error in main loop: {e}")
                await asyncio.sleep(5)  # Wait before retrying
    
    def stop(self):
        """Stop the service"""
        logger.info("Stopping LangGraph runner service")
        self.running = False
        
        # Final stats update
        self.update_redis_stats()

# Global runner instance for signal handling
runner = None

def signal_handler(signum, frame):
    """Handle shutdown signals"""
    global runner
    logger.info(f"Received signal {signum}, shutting down...")
    if runner:
        runner.stop()

async def main():
    """Main entry point"""
    global runner
    
    # Set up signal handlers
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)
    
    # Create and initialize runner
    runner = LangGraphRunner()
    
    if not await runner.initialize():
        logger.error("Failed to initialize runner")
        sys.exit(1)
    
    try:
        await runner.run()
    except KeyboardInterrupt:
        logger.info("Service interrupted by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)
    finally:
        logger.info("LangGraph runner service stopped")

if __name__ == '__main__':
    asyncio.run(main())