"""
Experiment Registry

Tracks all experiments for:
- Reproducibility
- Comparison across variants
- Historical analysis
- Avoiding duplicate experiments
"""

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from .adsm import ExperimentStatus, Hypothesis
from .config import ADSM_CONFIG


@dataclass
class ExperimentMetadata:
    """
    Metadata for an experiment.

    Stored in registry for tracking and reproducibility.
    """

    experiment_id: str
    hypothesis: Hypothesis
    status: ExperimentStatus
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    updated_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    created_by: str = "ADSM"  # Agent or user who created experiment
    tags: Dict[str, Any] = field(default_factory=dict)
    notes: str = ""

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "experiment_id": self.experiment_id,
            "hypothesis": self.hypothesis.to_dict(),
            "status": self.status.value if isinstance(self.status, ExperimentStatus) else self.status,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "created_by": self.created_by,
            "tags": self.tags,
            "notes": self.notes,
        }

    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), separators=(",", ":"))


class ExperimentRegistry:
    """
    Registry for tracking experiments.

    Provides:
    - Experiment registration
    - Status tracking
    - Search and filtering
    - Duplicate detection
    """

    def __init__(self, config: Optional["ADSMConfig"] = None):
        """
        Initialize experiment registry.

        Args:
            config: Optional configuration (uses global if not provided)
        """
        self.config = config or ADSM_CONFIG
        self.registry_path = self.config.experiment_log_path.parent / "registry.jsonl"
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)

        # In-memory cache
        self._cache: Dict[str, ExperimentMetadata] = {}
        self._load_cache()

    def _load_cache(self):
        """Load registry from disk into memory cache."""
        if not self.registry_path.exists():
            return

        with open(self.registry_path, "r") as f:
            for line in f:
                if not line.strip():
                    continue

                try:
                    data = json.loads(line)
                    metadata = ExperimentMetadata(
                        experiment_id=data["experiment_id"],
                        hypothesis=Hypothesis(**data["hypothesis"]),
                        status=ExperimentStatus(data["status"]),
                        created_at=data.get("created_at", ""),
                        updated_at=data.get("updated_at", ""),
                        created_by=data.get("created_by", "ADSM"),
                        tags=data.get("tags", {}),
                        notes=data.get("notes", ""),
                    )
                    self._cache[metadata.experiment_id] = metadata

                except (json.JSONDecodeError, KeyError) as e:
                    # Skip malformed entries
                    continue

    def register(self, metadata: ExperimentMetadata):
        """
        Register a new experiment.

        Args:
            metadata: Experiment metadata
        """
        # Update cache
        self._cache[metadata.experiment_id] = metadata

        # Persist to disk
        with open(self.registry_path, "a") as f:
            f.write(metadata.to_json() + "\n")

    def update_status(self, experiment_id: str, status: ExperimentStatus):
        """
        Update experiment status.

        Args:
            experiment_id: Experiment ID
            status: New status
        """
        if experiment_id not in self._cache:
            raise ValueError(f"Experiment {experiment_id} not found in registry")

        metadata = self._cache[experiment_id]
        metadata.status = status
        metadata.updated_at = datetime.now(timezone.utc).isoformat()

        # Rewrite entire registry (small file, acceptable)
        self._rewrite_registry()

    def get(self, experiment_id: str) -> Optional[ExperimentMetadata]:
        """
        Get experiment metadata by ID.

        Args:
            experiment_id: Experiment ID

        Returns:
            ExperimentMetadata or None if not found
        """
        return self._cache.get(experiment_id)

    def list_experiments(
        self,
        status_filter: Optional[ExperimentStatus] = None,
        tag_filter: Optional[Dict[str, Any]] = None,
    ) -> List[ExperimentMetadata]:
        """
        List experiments with optional filtering.

        Args:
            status_filter: Filter by status
            tag_filter: Filter by tags

        Returns:
            List of matching experiments
        """
        experiments = list(self._cache.values())

        if status_filter:
            experiments = [e for e in experiments if e.status == status_filter]

        if tag_filter:
            experiments = [
                e
                for e in experiments
                if all(e.tags.get(k) == v for k, v in tag_filter.items())
            ]

        return experiments

    def find_similar(self, hypothesis: Hypothesis) -> List[ExperimentMetadata]:
        """
        Find similar experiments (to avoid duplicates).

        Args:
            hypothesis: Hypothesis to match

        Returns:
            List of experiments with similar hypotheses
        """
        similar = []

        for metadata in self._cache.values():
            # Simple matching: same target_metric and similar change
            if (
                metadata.hypothesis.target_metric == hypothesis.target_metric
                and metadata.hypothesis.change.lower() == hypothesis.change.lower()
            ):
                similar.append(metadata)

        return similar

    def get_stats(self) -> Dict[str, Any]:
        """
        Get registry statistics.

        Returns:
            Dictionary of stats
        """
        total = len(self._cache)
        by_status = {}

        for status in ExperimentStatus:
            count = len([e for e in self._cache.values() if e.status == status])
            by_status[status.value] = count

        return {
            "total_experiments": total,
            "by_status": by_status,
        }

    def _rewrite_registry(self):
        """Rewrite entire registry file (for updates)."""
        with open(self.registry_path, "w") as f:
            for metadata in self._cache.values():
                f.write(metadata.to_json() + "\n")
