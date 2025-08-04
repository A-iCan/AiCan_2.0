"""
Migration utilities for Tu Agent refactoring.

This module provides utilities to help migrate from the monolithic tu_notion_agent.py
to the new modular architecture while maintaining backward compatibility.
"""

import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional

from .config import LoggerMixin


class TuAgentMigrationManager(LoggerMixin):
    """
    Migration manager for Tu Agent refactoring.
    
    Provides utilities to backup, migrate, and verify the transition
    from monolithic to modular architecture.
    """
    
    def __init__(self, base_path: str):
        """
        Initialize migration manager.
        
        Args:
            base_path: Base path to the AiCan project
        """
        self.base_path = Path(base_path)
        self.agents_path = self.base_path / "aican" / "agents"
        self.backup_path = self.agents_path / "backups"
        self.backup_path.mkdir(exist_ok=True)
    
    def create_backup(self) -> str:
        """
        Create backup of the original monolithic file.
        
        Returns:
            Path to the backup file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        original_file = self.agents_path / "tu_notion_agent.py"
        backup_file = self.backup_path / f"tu_notion_agent_backup_modular_migration_{timestamp}.py"
        
        if original_file.exists():
            shutil.copy2(original_file, backup_file)
            self.logger.info(f"Created backup: {backup_file}")
            return str(backup_file)
        else:
            self.logger.warning(f"Original file not found: {original_file}")
            return ""
    
    def verify_modular_structure(self) -> Dict[str, Any]:
        """
        Verify that the modular structure is properly created.
        
        Returns:
            Verification results
        """
        tu_agent_path = self.agents_path / "tu_agent"
        expected_files = [
            "__init__.py",
            "core.py", 
            "workflow.py",
            "notion_integration.py",
            "security.py",
            "cache.py",
            "config.py",
            "deployment.py",
            "migration.py"
        ]
        
        results = {
            "structure_valid": True,
            "missing_files": [],
            "existing_files": [],
            "file_sizes": {},
            "total_lines": 0
        }
        
        for file_name in expected_files:
            file_path = tu_agent_path / file_name
            if file_path.exists():
                results["existing_files"].append(file_name)
                
                # Get file size and line count
                file_size = file_path.stat().st_size
                with open(file_path, 'r', encoding='utf-8') as f:
                    line_count = len(f.readlines())
                
                results["file_sizes"][file_name] = {
                    "bytes": file_size,
                    "lines": line_count
                }
                results["total_lines"] += line_count
                
                # Check if file meets size requirements (< 200 lines for modules)
                if file_name not in ["__init__.py", "migration.py"] and line_count > 200:
                    self.logger.warning(f"{file_name} has {line_count} lines (exceeds 200 line target)")
            else:
                results["missing_files"].append(file_name)
                results["structure_valid"] = False
        
        if results["missing_files"]:
            self.logger.error(f"Missing files: {results['missing_files']}")
        else:
            self.logger.info("All expected files are present")
        
        return results
    
    def create_compatibility_layer(self) -> str:
        """
        Create a compatibility layer for backward compatibility.
        
        Returns:
            Path to the compatibility layer file
        """
        compat_file = self.agents_path / "tu_notion_agent_compat.py"
        
        compat_content = '''"""
Backward compatibility layer for Tu Agent.

This module provides backward compatibility for code that imports
from the original tu_notion_agent.py file.
"""

import warnings
from aican.agents.tu_agent import (
    TuAgent,
    create_tu_agent,
    NotionIntegrationEngine,
    SecureCredentialManager,
    CacheManager,
    WorkflowOrchestrator,
    deploy_tu_workflow,
    Config,
    TuAgentError,
    NotionAPIError,
    ValidationError,
    WorkflowError,
    NotionPage,
    WorkflowTemplate
)

# Issue deprecation warning
warnings.warn(
    "Importing from tu_notion_agent is deprecated. "
    "Please use 'from aican.agents.tu_agent import ...' instead.",
    DeprecationWarning,
    stacklevel=2
)

# Maintain backward compatibility for main classes and functions
__all__ = [
    "TuAgent",
    "create_tu_agent", 
    "NotionIntegrationEngine",
    "SecureCredentialManager",
    "CacheManager",
    "WorkflowOrchestrator",
    "deploy_tu_workflow",
    "Config",
    "TuAgentError",
    "NotionAPIError",
    "ValidationError", 
    "WorkflowError",
    "NotionPage",
    "WorkflowTemplate"
]
'''
        
        with open(compat_file, 'w', encoding='utf-8') as f:
            f.write(compat_content)
        
        self.logger.info(f"Created compatibility layer: {compat_file}")
        return str(compat_file)
    
    def generate_migration_report(self) -> Dict[str, Any]:
        """
        Generate comprehensive migration report.
        
        Returns:
            Migration report with statistics and recommendations
        """
        verification = self.verify_modular_structure()
        
        # Calculate original file stats if it exists
        original_file = self.agents_path / "tu_notion_agent.py"
        original_stats = {"exists": False}
        
        if original_file.exists():
            original_stats = {
                "exists": True,
                "size_bytes": original_file.stat().st_size,
                "lines": len(original_file.read_text(encoding='utf-8').splitlines())
            }
        
        # Calculate improvements
        line_reduction = 0
        if original_stats["exists"]:
            line_reduction = original_stats["lines"] - verification["total_lines"]
        
        report = {
            "migration_timestamp": datetime.now().isoformat(),
            "original_file": original_stats,
            "modular_structure": verification,
            "improvements": {
                "line_reduction": line_reduction,
                "files_created": len(verification["existing_files"]),
                "modular_components": len([f for f in verification["existing_files"] if f.endswith('.py') and f != '__init__.py']),
                "average_file_size": verification["total_lines"] / max(1, len(verification["existing_files"]))
            },
            "architecture_benefits": [
                "Single responsibility principle applied",
                "Enhanced maintainability",
                "Improved testability", 
                "Better error isolation",
                "Flexible configuration",
                "Easier debugging",
                "Modular deployment"
            ],
            "recommendations": []
        }
        
        # Add recommendations based on analysis
        if verification["missing_files"]:
            report["recommendations"].append("Complete missing files to ensure full functionality")
        
        if any(stats["lines"] > 200 for stats in verification["file_sizes"].values()):
            report["recommendations"].append("Consider further refactoring files exceeding 200 lines")
        
        if verification["structure_valid"]:
            report["recommendations"].append("Migration completed successfully - ready for production use")
        
        return report
    
    def validate_imports(self) -> Dict[str, Any]:
        """
        Validate that all imports are working correctly.
        
        Returns:
            Import validation results
        """
        results = {
            "valid_imports": [],
            "failed_imports": [],
            "import_errors": {}
        }
        
        # Test core imports
        test_imports = [
            "from aican.agents.tu_agent import TuAgent",
            "from aican.agents.tu_agent import create_tu_agent",
            "from aican.agents.tu_agent import NotionIntegrationEngine", 
            "from aican.agents.tu_agent import WorkflowOrchestrator",
            "from aican.agents.tu_agent import SecureCredentialManager",
            "from aican.agents.tu_agent import CacheManager",
            "from aican.agents.tu_agent import deploy_tu_workflow",
            "from aican.agents.tu_agent.config import Config",
            "from aican.agents.tu_agent.core import TuAgent",
            "from aican.agents.tu_agent.workflow import WorkflowOrchestrator",
            "from aican.agents.tu_agent.notion_integration import NotionIntegrationEngine",
            "from aican.agents.tu_agent.security import SecureCredentialManager",
            "from aican.agents.tu_agent.cache import CacheManager"
        ]
        
        for import_statement in test_imports:
            try:
                exec(import_statement)
                results["valid_imports"].append(import_statement)
                self.logger.debug(f"Import successful: {import_statement}")
            except Exception as e:
                results["failed_imports"].append(import_statement)
                results["import_errors"][import_statement] = str(e)
                self.logger.error(f"Import failed: {import_statement} - {e}")
        
        return results


def run_migration(base_path: str) -> Dict[str, Any]:
    """
    Run complete migration process.
    
    Args:
        base_path: Base path to the AiCan project
    
    Returns:
        Complete migration results
    """
    manager = TuAgentMigrationManager(base_path)
    
    # Create backup
    backup_path = manager.create_backup()
    
    # Verify structure
    verification = manager.verify_modular_structure()
    
    # Create compatibility layer
    compat_path = manager.create_compatibility_layer()
    
    # Generate report
    report = manager.generate_migration_report()
    
    # Validate imports
    import_validation = manager.validate_imports()
    
    return {
        "backup_created": backup_path,
        "compatibility_layer": compat_path,
        "verification": verification,
        "migration_report": report,
        "import_validation": import_validation,
        "migration_successful": verification["structure_valid"] and not import_validation["failed_imports"]
    }