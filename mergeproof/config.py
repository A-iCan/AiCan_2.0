from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional


@dataclass
class Config:
    """
    Configuration for a MergeProof run.

    For P0, we only support local JUnit XML files and a local Markdown report output.
    """

    junit_paths: List[Path]
    output_report: Path
    project_name: str = "Unnamed Project"
    baseline_label: str = "baseline"
    comparison_label: Optional[str] = None  # for future pre/post comparisons

    @classmethod
    def from_args(cls, junit_paths: List[str], output_report: str, **kwargs) -> "Config":
        return cls(
            junit_paths=[Path(p) for p in junit_paths],
            output_report=Path(output_report),
            project_name=kwargs.get("project_name", "Unnamed Project"),
            baseline_label=kwargs.get("baseline_label", "baseline"),
            comparison_label=kwargs.get("comparison_label"),
        )

