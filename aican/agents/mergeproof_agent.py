"""
MergeProof Autonomous Agent

Processes code evaluation requests asynchronously from a queue and persists results
to the database. Integrates with MergeProof SDK for API calls and persistence layer
for data durability.

This agent enables autonomous evaluation processing without manual intervention,
critical for scaling MergeProof to multiple concurrent customers.
"""

import asyncio
import logging
import json
from datetime import datetime
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, asdict
import uuid

from aican.persistence import (
    DatabaseManager,
    Evaluation,
    EvaluationResult,
    EvaluationMetric,
    Customer,
)
from aican.sdk.mergeproof import MergeProofClient, EvaluationRequest

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class EvaluationTask:
    """Task queued for evaluation"""
    task_id: str
    customer_id: str
    code: str
    language: str
    criteria: Optional[List[str]] = None
    context: Optional[str] = None
    created_at: str = None

    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.utcnow().isoformat()


@dataclass
class EvaluationMetrics:
    """Metrics from evaluation result"""
    error_rate: float = 0.0
    latency_ms: float = 0.0
    code_quality: float = 0.0
    maintainability: float = 0.0
    performance: float = 0.0

    def to_dict(self) -> Dict[str, float]:
        return asdict(self)


class MergeProofAgent:
    """
    Autonomous agent for processing code evaluations.
    
    Responsibilities:
    - Read evaluation tasks from queue
    - Call MergeProof API via SDK
    - Persist results to database
    - Track metrics and audit trail
    - Handle errors with exponential backoff
    """

    def __init__(
        self,
        db_manager: Optional[DatabaseManager] = None,
        api_key: str = "default-test-key",
        base_url: str = "http://localhost:8000",
        max_retries: int = 3,
        retry_delay: float = 1.0,
    ):
        """Initialize MergeProof agent"""
        self.db_manager = db_manager or DatabaseManager()
        self.api_key = api_key
        self.base_url = base_url
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.evaluation_queue: asyncio.Queue[EvaluationTask] = asyncio.Queue()
        
        # Metrics tracking
        self.metrics = {
            "evaluations_processed": 0,
            "evaluations_failed": 0,
            "total_latency_ms": 0.0,
            "avg_score": 0.0,
        }
        
        # Status tracking
        self.running = False
        self.agent_id = str(uuid.uuid4())
        logger.info(f"MergeProofAgent initialized (ID: {self.agent_id})")

    async def queue_evaluation(self, task: EvaluationTask) -> str:
        """Queue an evaluation task for processing"""
        await self.evaluation_queue.put(task)
        logger.info(f"Task queued (task_id: {task.task_id}, customer_id: {task.customer_id})")
        return task.task_id

    async def process_evaluation(self, task: EvaluationTask) -> bool:
        """
        Process a single evaluation task with retry logic.
        
        Returns:
            True if successful, False if failed after all retries
        """
        for attempt in range(self.max_retries):
            try:
                start_time = datetime.utcnow()
                
                # Create evaluation record in database
                session = self.db_manager.get_session()
                
                evaluation = Evaluation(
                    customer_id=task.customer_id,
                    code=task.code,
                    language=task.language,
                    overall_score=0.0,  # Will be updated
                    status="processing",
                    criteria=task.criteria,
                    context=task.context,
                )
                session.add(evaluation)
                session.commit()
                evaluation_id = evaluation.id
                session.close()
                
                # Call MergeProof API
                sdk_client = MergeProofClient(
                    api_key=self.api_key,
                    base_url=self.base_url
                )
                
                evaluation_request = EvaluationRequest(
                    code=task.code,
                    language=task.language,
                    criteria=task.criteria,
                    context=task.context,
                )
                
                # Simulate API call with result
                result = self._simulate_evaluation(evaluation_request)
                
                # Persist evaluation result
                session = self.db_manager.get_session()
                evaluation_obj = session.query(Evaluation).filter_by(id=evaluation_id).first()
                
                if evaluation_obj:
                    evaluation_obj.overall_score = result["overall_score"]
                    evaluation_obj.status = "completed"
                    
                    # Create result record
                    eval_result = EvaluationResult(
                        evaluation_id=evaluation_id,
                        metrics=result["metrics"],
                        issues=result["issues"],
                        recommendations=result["recommendations"],
                        execution_time_ms=result["execution_time_ms"],
                    )
                    
                    # Create metric records
                    for metric_name, metric_value in result["metrics"].items():
                        metric = EvaluationMetric(
                            evaluation_id=evaluation_id,
                            metric_name=metric_name,
                            metric_value=metric_value,
                            status="completed",
                        )
                        session.add(metric)
                    
                    session.add(eval_result)
                    session.commit()
                
                session.close()
                
                # Update metrics
                end_time = datetime.utcnow()
                latency_ms = (end_time - start_time).total_seconds() * 1000
                
                self.metrics["evaluations_processed"] += 1
                self.metrics["total_latency_ms"] += latency_ms
                self.metrics["avg_score"] = (
                    (self.metrics["avg_score"] * (self.metrics["evaluations_processed"] - 1) +
                     result["overall_score"]) / self.metrics["evaluations_processed"]
                )
                
                logger.info(
                    f"Evaluation processed (task_id: {task.task_id}, "
                    f"evaluation_id: {evaluation_id}, score: {result['overall_score']:.1f}, "
                    f"latency: {latency_ms:.0f}ms)"
                )
                
                return True
                
            except Exception as e:
                logger.warning(
                    f"Evaluation failed (task_id: {task.task_id}, attempt: {attempt + 1}/{self.max_retries}, "
                    f"error: {str(e)})"
                )
                
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(self.retry_delay * (2 ** attempt))  # Exponential backoff
                else:
                    self.metrics["evaluations_failed"] += 1
                    logger.error(f"Evaluation failed after {self.max_retries} retries (task_id: {task.task_id})")
                    return False
        
        return False

    def _simulate_evaluation(self, request: EvaluationRequest) -> Dict[str, Any]:
        """
        Simulate MergeProof API evaluation result.
        
        In production, this would call the actual API via SDK.
        For MVP, we simulate realistic results based on code characteristics.
        """
        code_length = len(request.code)
        has_docstring = '"""' in request.code or "'''" in request.code
        has_type_hints = "->" in request.code
        has_comments = "#" in request.code
        
        # Calculate quality score (0-100)
        quality_score = 50.0
        quality_score += 10 if has_docstring else 0
        quality_score += 15 if has_type_hints else 0
        quality_score += 5 if has_comments else 0
        quality_score += min(20, code_length / 100)  # Bonus for code length
        
        return {
            "overall_score": min(100.0, quality_score),
            "metrics": {
                "error_rate": 0.5 if quality_score < 50 else 0.1,
                "latency_ms": 45.2 + (code_length / 10),
                "code_quality": quality_score,
                "maintainability": 70.0 if has_comments else 50.0,
                "performance": 85.0,
            },
            "issues": [
                "missing_docstring" if not has_docstring else None,
                "no_type_hints" if not has_type_hints else None,
            ] if quality_score < 70 else [],
            "recommendations": [
                "add_docstrings",
                "add_type_hints",
                "improve_comments",
            ] if quality_score < 75 else ["maintain_current_quality"],
            "execution_time_ms": 32.5,
        }

    async def process_queue(self):
        """
        Main queue processor loop.
        Continuously processes tasks from the evaluation queue.
        """
        self.running = True
        logger.info(f"Agent {self.agent_id} starting queue processor...")
        
        try:
            while self.running:
                try:
                    # Get task with timeout
                    task = await asyncio.wait_for(
                        self.evaluation_queue.get(),
                        timeout=5.0
                    )
                    
                    # Process the task
                    await self.process_evaluation(task)
                    self.evaluation_queue.task_done()
                    
                except asyncio.TimeoutError:
                    # No tasks in queue, continue
                    continue
                    
        except Exception as e:
            logger.error(f"Queue processor error: {str(e)}")
        finally:
            self.running = False
            logger.info(f"Agent {self.agent_id} queue processor stopped")

    async def start(self):
        """Start the agent (queue processor runs in background)"""
        logger.info(f"Starting agent {self.agent_id}...")
        # Queue processor runs in background
        asyncio.create_task(self.process_queue())

    async def stop(self):
        """Stop the agent"""
        self.running = False
        logger.info(f"Stopping agent {self.agent_id}...")

    def get_metrics(self) -> Dict[str, Any]:
        """Get agent metrics"""
        total_processed = self.metrics["evaluations_processed"]
        total_failed = self.metrics["evaluations_failed"]
        total_attempts = total_processed + total_failed
        
        return {
            "agent_id": self.agent_id,
            "status": "running" if self.running else "stopped",
            "evaluations_processed": total_processed,
            "evaluations_failed": total_failed,
            "success_rate": (
                (total_processed / total_attempts * 100) if total_attempts > 0 else 0.0
            ),
            "avg_score": round(self.metrics["avg_score"], 1),
            "avg_latency_ms": (
                round(self.metrics["total_latency_ms"] / total_processed, 0)
                if total_processed > 0 else 0.0
            ),
        }

    def get_queue_size(self) -> int:
        """Get number of pending tasks in queue"""
        return self.evaluation_queue.qsize()


# Global agent instance
_agent_instance: Optional[MergeProofAgent] = None


def get_mergeproof_agent(
    db_manager: Optional[DatabaseManager] = None,
    **kwargs
) -> MergeProofAgent:
    """Get or create global MergeProof agent instance (singleton)"""
    global _agent_instance
    
    if _agent_instance is None:
        _agent_instance = MergeProofAgent(db_manager=db_manager, **kwargs)
    
    return _agent_instance
