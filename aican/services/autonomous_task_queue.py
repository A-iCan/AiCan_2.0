"""
Autonomous Task Queue Service
Redis-based priority task queue with deduplication and retry logic

Version: 1.0.0
SOP: v24.1
Correlation: cursor-1-autonomous-task-queue-20251107T103535Z
"""

import json
import hashlib
import time
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any
from enum import Enum
import redis
from dataclasses import dataclass, asdict

# Redis connection
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379")
redis_client = redis.from_url(REDIS_URL, decode_responses=True)

class TaskPriority(Enum):
    P0 = 0  # Critical (security, production blockers)
    P1 = 1  # High (performance, important features)
    P2 = 2  # Normal (improvements, optimizations)

class TaskStatus(Enum):
    PENDING = "pending"
    QUEUED = "queued"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"

@dataclass
class AutonomousTask:
    """Autonomous infrastructure improvement task"""
    id: str
    type: str  # 'code', 'infrastructure', 'security', 'performance'
    priority: TaskPriority
    description: str
    metadata: Dict[str, Any]
    created_at: str
    status: TaskStatus
    retry_count: int = 0
    max_retries: int = 3
    fingerprint: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for Redis storage"""
        data = asdict(self)
        data['priority'] = self.priority.value
        data['status'] = self.status.value
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AutonomousTask':
        """Create from dictionary"""
        data['priority'] = TaskPriority(data['priority'])
        data['status'] = TaskStatus(data['status'])
        return cls(**data)
    
    def generate_fingerprint(self) -> str:
        """Generate task fingerprint for deduplication"""
        if self.fingerprint:
            return self.fingerprint
        
        fingerprint_data = {
            'type': self.type,
            'description': self.description,
            'metadata': json.dumps(self.metadata, sort_keys=True)
        }
        fingerprint_str = json.dumps(fingerprint_data, sort_keys=True)
        self.fingerprint = hashlib.sha256(fingerprint_str.encode()).hexdigest()
        return self.fingerprint

class AutonomousTaskQueue:
    """Redis-based priority task queue for autonomous infrastructure work"""
    
    def __init__(self):
        self.redis = redis_client
        self.queue_prefix = "autonomous_tasks"
        self.pending_key = f"{self.queue_prefix}:pending"
        self.in_progress_key = f"{self.queue_prefix}:in_progress"
        self.completed_key = f"{self.queue_prefix}:completed"
        self.failed_key = f"{self.queue_prefix}:failed"
        self.fingerprints_key = f"{self.queue_prefix}:fingerprints"
    
    def add_task(self, task: AutonomousTask) -> bool:
        """Add task to queue with deduplication"""
        # Check for duplicate
        fingerprint = task.generate_fingerprint()
        if self.redis.exists(f"{self.fingerprints_key}:{fingerprint}"):
            return False  # Duplicate task
        
        # Store fingerprint
        self.redis.setex(
            f"{self.fingerprints_key}:{fingerprint}",
            86400 * 7,  # 7 days TTL
            task.id
        )
        
        # Add to priority queue
        priority_score = task.priority.value
        self.redis.zadd(
            self.pending_key,
            {task.id: priority_score}
        )
        
        # Store task data
        self.redis.setex(
            f"{self.queue_prefix}:task:{task.id}",
            86400 * 30,  # 30 days TTL
            json.dumps(task.to_dict())
        )
        
        return True
    
    def get_next_task(self) -> Optional[AutonomousTask]:
        """Get next task from queue (highest priority first)"""
        # Get highest priority task (lowest score = highest priority)
        task_ids = self.redis.zrange(self.pending_key, 0, 0)
        if not task_ids:
            return None
        
        task_id = task_ids[0]
        
        # Move to in-progress
        self.redis.zrem(self.pending_key, task_id)
        self.redis.zadd(self.in_progress_key, {task_id: time.time()})
        
        # Load task data
        task_data = self.redis.get(f"{self.queue_prefix}:task:{task_id}")
        if not task_data:
            return None
        
        task = AutonomousTask.from_dict(json.loads(task_data))
        task.status = TaskStatus.IN_PROGRESS
        self._update_task(task)
        
        return task
    
    def complete_task(self, task_id: str, result: Dict[str, Any]) -> bool:
        """Mark task as completed"""
        task = self._get_task(task_id)
        if not task:
            return False
        
        # Remove from in-progress
        self.redis.zrem(self.in_progress_key, task_id)
        
        # Add to completed
        task.status = TaskStatus.COMPLETED
        task.metadata['result'] = result
        task.metadata['completed_at'] = datetime.now(timezone.utc).isoformat()
        self._update_task(task)
        
        self.redis.zadd(
            self.completed_key,
            {task_id: time.time()}
        )
        
        return True
    
    def fail_task(self, task_id: str, error: str) -> bool:
        """Mark task as failed and retry if possible"""
        task = self._get_task(task_id)
        if not task:
            return False
        
        # Remove from in-progress
        self.redis.zrem(self.in_progress_key, task_id)
        
        task.retry_count += 1
        task.metadata['last_error'] = error
        task.metadata['failed_at'] = datetime.now(timezone.utc).isoformat()
        
        if task.retry_count < task.max_retries:
            # Retry with exponential backoff
            task.status = TaskStatus.RETRYING
            retry_delay = 2 ** task.retry_count  # Exponential backoff
            self.redis.zadd(
                self.pending_key,
                {task_id: task.priority.value + retry_delay}
            )
        else:
            # Max retries exceeded
            task.status = TaskStatus.FAILED
            self.redis.zadd(
                self.failed_key,
                {task_id: time.time()}
            )
        
        self._update_task(task)
        return True
    
    def _get_task(self, task_id: str) -> Optional[AutonomousTask]:
        """Get task by ID"""
        task_data = self.redis.get(f"{self.queue_prefix}:task:{task_id}")
        if not task_data:
            return None
        return AutonomousTask.from_dict(json.loads(task_data))
    
    def _update_task(self, task: AutonomousTask):
        """Update task in Redis"""
        self.redis.setex(
            f"{self.queue_prefix}:task:{task.id}",
            86400 * 30,
            json.dumps(task.to_dict())
        )
    
    def get_queue_stats(self) -> Dict[str, Any]:
        """Get queue statistics"""
        return {
            'pending': self.redis.zcard(self.pending_key),
            'in_progress': self.redis.zcard(self.in_progress_key),
            'completed': self.redis.zcard(self.completed_key),
            'failed': self.redis.zcard(self.failed_key),
        }

