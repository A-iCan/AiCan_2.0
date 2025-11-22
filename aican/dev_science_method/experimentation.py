"""Experimentation Engine - Execute and track experiments"""

from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime, timezone
import asyncio
import logging

logger = logging.getLogger(__name__)


@dataclass
class Experiment:
    """Individual experiment execution"""
    experiment_id: str
    name: str
    hypothesis_id: str
    started_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    completed_at: Optional[str] = None
    metrics: Dict[str, float] = field(default_factory=dict)
    status: str = "pending"  # pending, running, completed, failed
    error: Optional[str] = None
    duration_ms: Optional[int] = None


class ExperimentRunner:
    """Execute experiments with timeout and resource management"""
    
    def __init__(self, timeout_seconds: int = 300):
        self.timeout_seconds = timeout_seconds
    
    async def run(self, experiment: Experiment, task: Callable) -> Experiment:
        """Execute experiment with timeout"""
        experiment.status = "running"
        start = datetime.now(timezone.utc)
        
        try:
            result = await asyncio.wait_for(task(), timeout=self.timeout_seconds)
            experiment.metrics = result if isinstance(result, dict) else {}
            experiment.status = "completed"
        except asyncio.TimeoutError:
            experiment.status = "failed"
            experiment.error = f"Timeout after {self.timeout_seconds}s"
        except Exception as e:
            experiment.status = "failed"
            experiment.error = str(e)
        finally:
            experiment.completed_at = datetime.now(timezone.utc).isoformat()
            duration = (datetime.now(timezone.utc) - start).total_seconds() * 1000
            experiment.duration_ms = int(duration)
        
        return experiment


class ExperimentTracker:
    """Track experiment metrics and history"""
    
    def __init__(self):
        self.experiments: Dict[str, Experiment] = {}
        self.results: List[Dict[str, Any]] = []
    
    def record_experiment(self, experiment: Experiment) -> None:
        """Record completed experiment"""
        self.experiments[experiment.experiment_id] = experiment
        self.results.append({
            "experiment_id": experiment.experiment_id,
            "status": experiment.status,
            "metrics": experiment.metrics,
            "duration_ms": experiment.duration_ms,
        })
        logger.info(f"Recorded experiment: {experiment.experiment_id} ({experiment.status})")
    
    def get_average_metrics(self, metric_name: str) -> Optional[float]:
        """Calculate average metric across experiments"""
        values = [
            exp.metrics.get(metric_name)
            for exp in self.experiments.values()
            if metric_name in exp.metrics
        ]
        return sum(values) / len(values) if values else None
