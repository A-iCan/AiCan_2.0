"""
Job Queue
=========

Simple Redis-based job queue with priorities.
For production, consider using RQ or Celery.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from datetime import datetime
import json
import uuid

@dataclass
class Job:
    id: str
    agent_id: str
    priority: int  # 0=P0 (critical), 3=P3 (low)
    input_messages: List[Dict[str, str]]
    input_context: Dict[str, Any]
    max_tokens: int = 2048
    max_steps: int = 10
    timeout_seconds: int = 300
    max_retries: int = 3
    created_at: Optional[datetime] = None

    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.utcnow()

class JobQueue:
    """Simple job queue (in-memory for now, Redis for production)"""

    def __init__(self):
        # In-memory queues by priority
        self.queues = {
            0: [],  # P0 critical
            1: [],  # P1 high
            2: [],  # P2 normal
            3: []   # P3 low
        }

    def enqueue(self, job: Job) -> str:
        """Add job to queue"""
        self.queues[job.priority].append(job)
        return job.id

    def create_and_enqueue(
        self,
        agent_id: str,
        input_messages: List[Dict[str, str]],
        priority: int = 2,
        **kwargs
    ) -> str:
        """Create and enqueue in one step"""
        job = Job(
            id=str(uuid.uuid4()),
            agent_id=agent_id,
            priority=priority,
            input_messages=input_messages,
            input_context=kwargs.get("input_context", {}),
            max_tokens=kwargs.get("max_tokens", 2048),
            max_steps=kwargs.get("max_steps", 10),
            timeout_seconds=kwargs.get("timeout_seconds", 300),
            max_retries=kwargs.get("max_retries", 3)
        )
        return self.enqueue(job)

    def dequeue(self) -> Optional[Job]:
        """Get next job (highest priority first)"""
        for priority in sorted(self.queues.keys()):
            if self.queues[priority]:
                return self.queues[priority].pop(0)
        return None

    def size(self) -> int:
        """Total jobs in queue"""
        return sum(len(q) for q in self.queues.values())


# For production: Redis-based implementation
class RedisJobQueue:
    """Redis-based job queue (requires redis-py and rq)"""

    def __init__(self, redis_url: str = "redis://localhost:6379"):
        try:
            import redis
            from rq import Queue as RQQueue
            self.redis_conn = redis.from_url(redis_url)
            self.queues = {
                0: RQQueue("p0_critical", connection=self.redis_conn),
                1: RQQueue("p1_high", connection=self.redis_conn),
                2: RQQueue("p2_normal", connection=self.redis_conn),
                3: RQQueue("p3_low", connection=self.redis_conn),
            }
        except ImportError:
            raise ImportError("Install redis and rq: pip install redis rq")

    def enqueue(self, job: Job) -> str:
        """Enqueue to Redis"""
        queue = self.queues.get(job.priority, self.queues[2])
        rq_job = queue.enqueue(
            "aican.runtime.agent_worker.execute_job",
            job_data=asdict(job),
            job_timeout=job.timeout_seconds,
            result_ttl=86400
        )
        return rq_job.id
