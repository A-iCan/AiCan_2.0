"""
DevAge API: Golden Signals Metrics Endpoints
Session: AUTONOMOUS_MVP_20251001T171800Z
SOLID: Single Responsibility
Research: Google SRE Golden Signals framework
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime, timedelta

from mvp.shared.database.base import get_db
from mvp.devage.models.metric import Metric

router = APIRouter()


# Pydantic models
class MetricCreate(BaseModel):
    experiment_id: Optional[str] = None
    phase: str
    latency_p95_ms: Optional[float] = None
    latency_avg_ms: Optional[float] = None
    error_rate: Optional[float] = None
    throughput_rps: Optional[float] = None
    saturation_cpu: Optional[float] = None
    extra_data: dict = {}
    sample_count: int = 1


class MetricResponse(BaseModel):
    id: str
    experiment_id: Optional[str] = None
    phase: str
    timestamp: Optional[str] = None
    latency_p95_ms: Optional[float] = None
    latency_avg_ms: Optional[float] = None
    error_rate: Optional[float] = None
    throughput_rps: Optional[float] = None
    saturation_cpu: Optional[float] = None
    extra_data: dict = {}
    sample_count: int = 1

    class Config:
        from_attributes = True


@router.post("/metrics/collect", response_model=MetricResponse, status_code=status.HTTP_201_CREATED)
async def collect_metric(metric: MetricCreate, db: Session = Depends(get_db)):
    """
    Collect a Golden Signals metric sample.

    Golden Signals (Google SRE):
    - Latency: How long requests take (P95, average)
    - Errors: Rate of failed requests (0.0 to 1.0)
    - Traffic: Throughput in requests/second
    - Saturation: System resource usage (CPU 0.0 to 1.0)
    """
    db_metric = Metric(
        experiment_id=metric.experiment_id,
        phase=metric.phase,
        latency_p95_ms=metric.latency_p95_ms,
        latency_avg_ms=metric.latency_avg_ms,
        error_rate=metric.error_rate,
        throughput_rps=metric.throughput_rps,
        saturation_cpu=metric.saturation_cpu,
        extra_data=metric.extra_data,
        sample_count=metric.sample_count
    )
    db.add(db_metric)
    db.commit()
    db.refresh(db_metric)

    return db_metric.to_dict()


@router.get("/metrics/current", response_model=List[MetricResponse])
async def get_current_metrics(
    experiment_id: Optional[str] = None,
    phase: Optional[str] = None,
    limit: int = 10,
    db: Session = Depends(get_db)
):
    """
    Get most recent metrics.

    Filter by experiment_id and/or phase.
    """
    query = db.query(Metric)

    if experiment_id:
        query = query.filter(Metric.experiment_id == experiment_id)

    if phase:
        query = query.filter(Metric.phase == phase)

    metrics = query.order_by(Metric.timestamp.desc()).limit(limit).all()
    return [m.to_dict() for m in metrics]


@router.get("/metrics/history", response_model=List[MetricResponse])
async def get_metrics_history(
    experiment_id: str,
    hours: int = 1,
    db: Session = Depends(get_db)
):
    """
    Get historical metrics for an experiment.

    Retrieves all metrics from the last N hours.
    """
    cutoff_time = datetime.utcnow() - timedelta(hours=hours)

    metrics = db.query(Metric).filter(
        Metric.experiment_id == experiment_id,
        Metric.timestamp >= cutoff_time
    ).order_by(Metric.timestamp.asc()).all()

    return [m.to_dict() for m in metrics]


@router.get("/metrics/summary/{experiment_id}")
async def get_metrics_summary(
    experiment_id: str,
    phase: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Get statistical summary of metrics for an experiment.

    Returns aggregated statistics (min, max, avg, p95) for each Golden Signal.
    """
    query = db.query(Metric).filter(Metric.experiment_id == experiment_id)

    if phase:
        query = query.filter(Metric.phase == phase)

    metrics = query.all()

    if not metrics:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No metrics found for experiment {experiment_id}"
        )

    # Calculate statistics
    latencies_p95 = [m.latency_p95_ms for m in metrics if m.latency_p95_ms is not None]
    latencies_avg = [m.latency_avg_ms for m in metrics if m.latency_avg_ms is not None]
    error_rates = [m.error_rate for m in metrics if m.error_rate is not None]
    throughputs = [m.throughput_rps for m in metrics if m.throughput_rps is not None]
    saturations = [m.saturation_cpu for m in metrics if m.saturation_cpu is not None]

    return {
        "experiment_id": experiment_id,
        "phase": phase,
        "sample_count": len(metrics),
        "latency_p95_ms": {
            "min": min(latencies_p95) if latencies_p95 else None,
            "max": max(latencies_p95) if latencies_p95 else None,
            "avg": sum(latencies_p95) / len(latencies_p95) if latencies_p95 else None
        },
        "latency_avg_ms": {
            "min": min(latencies_avg) if latencies_avg else None,
            "max": max(latencies_avg) if latencies_avg else None,
            "avg": sum(latencies_avg) / len(latencies_avg) if latencies_avg else None
        },
        "error_rate": {
            "min": min(error_rates) if error_rates else None,
            "max": max(error_rates) if error_rates else None,
            "avg": sum(error_rates) / len(error_rates) if error_rates else None
        },
        "throughput_rps": {
            "min": min(throughputs) if throughputs else None,
            "max": max(throughputs) if throughputs else None,
            "avg": sum(throughputs) / len(throughputs) if throughputs else None
        },
        "saturation_cpu": {
            "min": min(saturations) if saturations else None,
            "max": max(saturations) if saturations else None,
            "avg": sum(saturations) / len(saturations) if saturations else None
        }
    }
