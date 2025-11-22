# mergeproof/config.py

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

import yaml


@dataclass
class MergeProofSettings:
    """
    Simple configuration object for the MergeProof engine.

    In a more advanced version, this would be backed by a DB or feature flag
    system. For now, it reads from environment variables and repo-local config.
    """
    repo_root: Path
    experiments_path: Path
    banned_phrases_path: Optional[Path] = None
    default_block_on_high_risk: bool = False
    
    # Server/GitHub client attributes (from environment)
    github_token: str = ""
    github_api_base: str = "https://api.github.com"
    api_key: str = ""
    log_level: str = "INFO"
    allowed_origins: List[str] = field(default_factory=list)

    @classmethod
    def from_repo_root(
        cls,
        repo_root: Path,
        experiments_rel: str = "DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml",
        banned_phrases_rel: Optional[str] = None,
    ) -> "MergeProofSettings":
        import os
        experiments_path = repo_root / experiments_rel
        banned_path = repo_root / banned_phrases_rel if banned_phrases_rel else None
        allowed_origins = os.getenv("MERGEPROOF_ALLOWED_ORIGINS", "").split(",") if os.getenv("MERGEPROOF_ALLOWED_ORIGINS") else []
        return cls(
            repo_root=repo_root,
            experiments_path=experiments_path,
            banned_phrases_path=banned_path,
            github_token=os.getenv("GITHUB_TOKEN", ""),
            github_api_base=os.getenv("GITHUB_API_BASE", "https://api.github.com"),
            api_key=os.getenv("MERGEPROOF_API_KEY", ""),
            log_level=os.getenv("MERGEPROOF_LOG_LEVEL", "INFO"),
            allowed_origins=allowed_origins,
        )


def load_yaml(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")
    text = path.read_text(encoding="utf-8")
    data = yaml.safe_load(text) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Expected YAML mapping in {path}, got: {type(data)!r}")
    return data


# Default CONFIG instance for backward compatibility
# This allows imports like: from .config import CONFIG
REPO_ROOT = Path(__file__).resolve().parents[1]
CONFIG = MergeProofSettings.from_repo_root(REPO_ROOT)
