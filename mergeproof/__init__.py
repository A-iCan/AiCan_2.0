"""
MergeProof core package.

This is a small, self-contained module used for MergeProof pilot sprints.
It is intentionally decoupled from the rest of the (currently broken) AiCan_2.0 codebase.
"""

__all__ = ["Config", "parse_junit_files", "generate_report_markdown", "run_mergeproof"]

from .config import Config
from .junit_parser import parse_junit_files
from .report import generate_report_markdown
from .runner import run_mergeproof

