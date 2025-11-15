"""
DirectoryFragmentationAnalyzer

Evidence-based analysis of agent code fragmentation.
Uses real file system scanning, not estimates.
"""

import os
from pathlib import Path
from collections import defaultdict
from typing import Dict, List
import logging

logger = logging.getLogger(__name__)


class DirectoryFragmentationAnalyzer:
    """Analyzes agent code fragmentation across directory structure"""

    def __init__(self, repo_path: str = "."):
        self.repo_path = Path(repo_path)
        self.exclude_dirs = {'.venv', 'venv', 'node_modules', '__pycache__', '.git'}

    def find_agent_files(self) -> List[Path]:
        """
        Find all agent-related Python files.
        Returns actual file paths, not estimates.
        """
        agent_files = []

        for root, dirs, files in os.walk(self.repo_path):
            # Filter out excluded directories
            dirs[:] = [d for d in dirs if d not in self.exclude_dirs]

            for file in files:
                if 'agent' in file.lower() and file.endswith('.py'):
                    agent_files.append(Path(root) / file)

        logger.info(f"[Analyzer] Found {len(agent_files)} agent files")
        return agent_files

    def analyze_directory_distribution(self, agent_files: List[Path]) -> Dict:
        """
        Analyze how agents are distributed across directories.
        Returns measured data, not estimates.
        """
        dir_counts = defaultdict(int)
        dir_files = defaultdict(list)

        for filepath in agent_files:
            dir_path = filepath.parent
            dir_counts[dir_path] += 1
            dir_files[dir_path].append(filepath.name)

        return {
            "directory_counts": dict(dir_counts),
            "directory_files": {str(k): v for k, v in dir_files.items()},
            "unique_directories": len(dir_counts)
        }

    def calculate_fragmentation_score(self, distribution: Dict) -> float:
        """
        Calculate fragmentation score using entropy-based metric.

        Score interpretation:
        - 0.0: All agents in single directory (ideal consolidation)
        - 1.0: Maximum fragmentation (agents evenly distributed)

        Returns measured score, not estimate.
        """
        import math

        counts = list(distribution["directory_counts"].values())
        total = sum(counts)

        if total == 0:
            return 0.0

        # Calculate normalized entropy
        probabilities = [count / total for count in counts]
        entropy = -sum(p * math.log2(p) for p in probabilities if p > 0)

        # Normalize by maximum possible entropy
        max_entropy = math.log2(len(counts)) if len(counts) > 1 else 1
        normalized_score = entropy / max_entropy if max_entropy > 0 else 0.0

        return normalized_score

    def identify_consolidation_targets(self, distribution: Dict) -> List[Dict]:
        """
        Identify directories that should be consolidated.

        Heuristic: Directories with few agents (<5) are consolidation candidates.
        Returns evidence-based recommendations.
        """
        targets = []

        for dir_path, count in distribution["directory_counts"].items():
            if count < 5:  # Consolidation threshold
                targets.append({
                    "directory": str(dir_path),
                    "agent_count": count,
                    "files": distribution["directory_files"][str(dir_path)],
                    "priority": "high" if count <= 2 else "medium"
                })

        # Sort by priority and count
        targets.sort(key=lambda x: (x["priority"] == "high", -x["agent_count"]), reverse=True)

        return targets

    def analyze(self) -> Dict:
        """
        Complete fragmentation analysis.
        Returns only measured data, no estimates.
        """
        logger.info("[Analyzer] Starting fragmentation analysis...")

        # Find all agent files
        agent_files = self.find_agent_files()

        # Analyze distribution
        distribution = self.analyze_directory_distribution(agent_files)

        # Calculate fragmentation score
        fragmentation_score = self.calculate_fragmentation_score(distribution)

        # Identify consolidation targets
        consolidation_targets = self.identify_consolidation_targets(distribution)

        analysis_result = {
            "total_agents": len(agent_files),
            "unique_directories": distribution["unique_directories"],
            "fragmentation_score": round(fragmentation_score, 3),
            "directory_distribution": distribution["directory_counts"],
            "consolidation_targets": consolidation_targets,
            "top_directories": sorted(
                distribution["directory_counts"].items(),
                key=lambda x: x[1],
                reverse=True
            )[:10]
        }

        logger.info(f"[Analyzer] Fragmentation score: {fragmentation_score:.3f}")
        logger.info(f"[Analyzer] Found {len(consolidation_targets)} consolidation targets")

        return analysis_result
