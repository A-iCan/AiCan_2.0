"""
MigrationPlanner

Creates evidence-based migration plan for agent consolidation.
Following Google Bazel incremental migration pattern.
"""

from pathlib import Path
from typing import Dict, List
import logging

logger = logging.getLogger(__name__)


class MigrationPlanner:
    """
    Creates phased migration plan with rollback capability.

    Follows Google Bazel incremental migration pattern:
    - Small, reversible changes
    - Continuous validation
    - Rollback on failure
    """

    def __init__(self, repo_path: str = "."):
        self.repo_path = Path(repo_path)

    def categorize_agents(self, analysis: Dict) -> Dict[str, List]:
        """
        Categorize agents by consolidation priority and module.

        Returns evidence-based categorization.
        """
        categories = {
            "high_priority": [],
            "medium_priority": [],
            "low_priority": [],
            "already_consolidated": []
        }

        for target in analysis.get("consolidation_targets", []):
            if target["priority"] == "high":
                categories["high_priority"].append(target)
            else:
                categories["medium_priority"].append(target)

        logger.info(f"[Planner] Categorized agents: "
                   f"{len(categories['high_priority'])} high priority, "
                   f"{len(categories['medium_priority'])} medium priority")

        return categories

    def create_migration_phases(self, categories: Dict) -> List[Dict]:
        """
        Create phased migration plan.

        Phase structure:
        - Phase 1: Create unified registry structure
        - Phase 2: Migrate high-priority directories
        - Phase 3: Migrate medium-priority directories
        - Phase 4: Update import statements
        - Phase 5: Deprecate old locations

        Returns ordered list of migration phases.
        """
        phases = [
            {
                "id": "phase_1_registry",
                "name": "Create Unified Registry Structure",
                "description": "Create agents/ module structure",
                "priority": 1,
                "estimated_impact": "low_risk",
                "rollback_plan": "Remove created directories",
                "validation": [
                    "Directory structure created",
                    "Module __init__.py files present",
                    "Registry manifest created"
                ]
            },
            {
                "id": "phase_2_high_priority",
                "name": "Migrate High-Priority Agents",
                "description": f"Migrate {len(categories['high_priority'])} high-priority directories",
                "priority": 2,
                "targets": categories['high_priority'],
                "estimated_impact": "medium_risk",
                "rollback_plan": "Restore original file locations",
                "validation": [
                    "All files moved successfully",
                    "Import tests pass",
                    "No broken references"
                ]
            },
            {
                "id": "phase_3_medium_priority",
                "name": "Migrate Medium-Priority Agents",
                "description": f"Migrate {len(categories['medium_priority'])} medium-priority directories",
                "priority": 3,
                "targets": categories['medium_priority'],
                "estimated_impact": "medium_risk",
                "rollback_plan": "Restore original file locations",
                "validation": [
                    "All files moved successfully",
                    "Import tests pass",
                    "No broken references"
                ]
            },
            {
                "id": "phase_4_imports",
                "name": "Update Import Statements",
                "description": "Update all import statements to use unified registry",
                "priority": 4,
                "estimated_impact": "high_risk",
                "rollback_plan": "Revert import changes via git",
                "validation": [
                    "All imports updated",
                    "Tests pass",
                    "No import errors"
                ]
            },
            {
                "id": "phase_5_deprecation",
                "name": "Deprecate Old Locations",
                "description": "Mark old directories as deprecated",
                "priority": 5,
                "estimated_impact": "low_risk",
                "rollback_plan": "Remove deprecation notices",
                "validation": [
                    "Deprecation notices added",
                    "Documentation updated"
                ]
            }
        ]

        logger.info(f"[Planner] Created {len(phases)} migration phases")
        return phases

    def create_plan(self, analysis: Dict, registry: Dict) -> Dict:
        """
        Create complete migration plan.

        Returns evidence-based migration plan with:
        - Phased execution
        - Rollback procedures
        - Validation criteria
        """
        logger.info("[Planner] Creating migration plan...")

        # Categorize agents by priority
        categories = self.categorize_agents(analysis)

        # Create migration phases
        phases = self.create_migration_phases(categories)

        # Build complete plan
        plan = {
            "version": "1.0.0",
            "created_at": "2025-11-15",
            "analysis_summary": {
                "total_agents": analysis["total_agents"],
                "directories_before": analysis["unique_directories"],
                "fragmentation_score": analysis["fragmentation_score"]
            },
            "target_registry": registry,
            "phases": phases,
            "rollback_strategy": "Git-based reversion with automated validation",
            "success_criteria": [
                "≥90% agents imported from unified registry",
                "All tests passing",
                "No import errors",
                "Fragmentation score < 0.3"
            ]
        }

        logger.info(f"[Planner] Migration plan created with {len(phases)} phases")
        return plan
