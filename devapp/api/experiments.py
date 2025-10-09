"""
DevAge API: Experiments (H0M) Endpoints
Session: AUTONOMOUS_MVP_20251001T171800Z
SOLID: Single Responsibility
Research: H0M protocol, statistical validation
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from uuid import UUID
from datetime import datetime

from mvp.shared.database.base import get_db
from mvp.devage.models.experiment import Experiment

router = APIRouter()


# Pydantic models
class ExperimentCreate(BaseModel):
    experiment_id: str
    hypothesis: str
    methodology: str = "H0M"
    control_config: Optional[dict] = None
    treatment_config: Optional[dict] = None


class ExperimentResponse(BaseModel):
    id: str
    experiment_id: str
    hypothesis: str
    methodology: str
    status: str
    control_config: Optional[dict] = None
    treatment_config: Optional[dict] = None
    result: Optional[dict] = None
    decision: Optional[str] = None
    created_at: Optional[str] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None

    class Config:
        from_attributes = True


class ExperimentComplete(BaseModel):
    result: dict
    decision: str


@router.post("/experiments", response_model=ExperimentResponse, status_code=status.HTTP_201_CREATED)
async def create_experiment(exp: ExperimentCreate, db: Session = Depends(get_db)):
    """
    Create a new H0M experiment.

    Hypothesis example:
    "Enabling response caching reduces P95 latency by >20% without increasing errors"
    """
    db_exp = Experiment(
        experiment_id=exp.experiment_id,
        hypothesis=exp.hypothesis,
        methodology=exp.methodology,
        control_config=exp.control_config,
        treatment_config=exp.treatment_config,
        status='pending'
    )
    db.add(db_exp)
    db.commit()
    db.refresh(db_exp)

    return db_exp.to_dict()


@router.get("/experiments/{experiment_id}", response_model=ExperimentResponse)
async def get_experiment(experiment_id: str, db: Session = Depends(get_db)):
    """Get experiment by experiment_id (e.g., H0M_STABILITY_20251001...)."""
    exp = db.query(Experiment).filter(Experiment.experiment_id == experiment_id).first()
    if not exp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Experiment {experiment_id} not found"
        )
    return exp.to_dict()


@router.get("/experiments", response_model=List[ExperimentResponse])
async def list_experiments(
    skip: int = 0,
    limit: int = 100,
    status_filter: str = None,
    decision_filter: str = None,
    db: Session = Depends(get_db)
):
    """List all experiments with optional filtering."""
    query = db.query(Experiment)

    if status_filter:
        query = query.filter(Experiment.status == status_filter)

    if decision_filter:
        query = query.filter(Experiment.decision == decision_filter)

    exps = query.order_by(Experiment.created_at.desc()).offset(skip).limit(limit).all()
    return [exp.to_dict() for exp in exps]


@router.patch("/experiments/{experiment_id}/start")
async def start_experiment(experiment_id: str, db: Session = Depends(get_db)):
    """Mark experiment as running."""
    exp = db.query(Experiment).filter(Experiment.experiment_id == experiment_id).first()
    if not exp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Experiment {experiment_id} not found"
        )

    exp.status = 'running'
    exp.started_at = datetime.utcnow()
    db.commit()

    return {
        "experiment_id": experiment_id,
        "status": "running",
        "started_at": exp.started_at.isoformat()
    }


@router.patch("/experiments/{experiment_id}/complete", response_model=ExperimentResponse)
async def complete_experiment(
    experiment_id: str,
    completion: ExperimentComplete,
    db: Session = Depends(get_db)
):
    """
    Complete experiment with results and decision.

    Decision must be one of: PASS, ROLLBACK, FAIL
    """
    if completion.decision not in ['PASS', 'ROLLBACK', 'FAIL']:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Decision must be PASS, ROLLBACK, or FAIL"
        )

    exp = db.query(Experiment).filter(Experiment.experiment_id == experiment_id).first()
    if not exp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Experiment {experiment_id} not found"
        )

    exp.status = 'completed' if completion.decision == 'PASS' else 'rollback' if completion.decision == 'ROLLBACK' else 'failed'
    exp.result = completion.result
    exp.decision = completion.decision
    exp.completed_at = datetime.utcnow()
    db.commit()
    db.refresh(exp)

    return exp.to_dict()
