"""Integration Pipeline - Canary deployments and progressive rollout"""

from dataclasses import dataclass
from typing import Optional, Dict, Any
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class CanaryPhase(str, Enum):
    """Canary deployment phases"""
    VALIDATION = "validation"
    PHASE1 = "phase1"  # 5% traffic
    PHASE2 = "phase2"  # 25% traffic
    PHASE3 = "phase3"  # 100% traffic
    ROLLBACK = "rollback"


@dataclass
class CanaryDeployment:
    """Canary deployment with progressive rollout"""
    deployment_id: str
    change_id: str
    phase: CanaryPhase
    traffic_percent: int
    pass_rate: Optional[float] = None
    error_rate: Optional[float] = None


class ValidationGate:
    """Validation gate for deployment promotion"""
    
    def __init__(self, pass_rate_threshold: float = 0.95):
        self.pass_rate_threshold = pass_rate_threshold
    
    def can_promote(self, canary: CanaryDeployment) -> bool:
        """Check if canary can be promoted"""
        if canary.pass_rate is None:
            return False
        return canary.pass_rate >= self.pass_rate_threshold
