#!/usr/bin/env python3
"""
Refined Agent Cleanup - More conservative approach preserving core functionality
Only removes obvious duplicates and backup files
"""

import os
import sys
import json
import logging
import shutil
from pathlib import Path
from typing import List, Dict, Any, Tuple
from datetime import datetime

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class RefinedAgentCleanup:
    """Conservative agent cleanup targeting only obvious redundancies"""
    
    def __init__(self):
        self.backup_dir = Path("removed_agents_backup")
        self.removed_files: List[str] = []
        
        # Files to definitely remove (obvious backups/duplicates)
        self.definite_removals = [
            # Backup files with dates
            "*backup*20250802*.py",
            "*_backup_*.py",
            "*backup.py",
            
            # Compatibility files
            "*_compat.py", 
            "*_old.py",
            
            # Demo/test files (not core)
            "demo_*.py",
            "*_demo.py",
            
            # Duplicate monitoring agents
            "agent_dashboard_apple.py",  # Keep agent_dashboard_app.py 
            "agent_activities_dashboard.py",  # Keep agent_activity_dashboard.py
            
            # Duplicate deployment files
            "deploy_enhanced_tu_agent.py",  # Keep deploy_tu_agent.py
            "deploy_all_agents.py",  # Redundant deployer
            
            # Duplicate runners
            "run_autonomous_agents.py",  # Keep autonomous_agents_simple.py
            
            # Maintenance duplicates  
            "aikara-autonomous-maintenance-agent.py",  # Keep email_maintenance_agent.py
            
        ]
        
        # Directories that are safe to clean
        self.safe_cleanup_dirs = [
            "aican/agents/backups",
            "deployments/multi_claude_*"  # Old multi-claude deployments
        ]
        
        # Essential files to never remove
        self.essential_files = [
            # Core evaluation system
            "aican/evaluation/agent_eval_system.py",
            
            # Main agent interfaces
            "aican/agents/tu_agent_interface.py",
            "aican/agents/enhanced_base_agent.py", 
            "aican/agents/simple_code_agent.py",
            "aican/agents/production_code_agent.py",
            "aican/agents/autonomous_code_improver.py",
            
            # Core orchestration
            "aican/orchestration/supervisor_agent.py",
            
            # Essential workflows
            "autonomous_agents_simple.py",
            
            # Monitoring
            "agent_health_monitor.py",
            "tu_agent_monitor.py",
            
            # System files
            "__init__.py",
            "setup.py",
            "requirements*.txt"
        ]
    
    def find_backup_files(self) -> List[Path]:
        """Find obvious backup files"""
        backup_files = []
        
        patterns = [
            "**/*backup*.py", 
            "**/*_old.py",
            "**/*_bak.py",
            "**/*_compat.py",
            "**/demo_*.py"
        ]
        
        for pattern in patterns:
            backup_files.extend(Path(".").glob(pattern))
        
        # Filter out essential files
        filtered = []
        for file in backup_files:
            if not any(essential in str(file) for essential in self.essential_files):
                filtered.append(file)
        
        return filtered
    
    def find_exact_duplicates(self) -> List[Path]:
        """Find files that are exact duplicates by content"""
        import hashlib
        
        file_hashes = {}
        duplicates = []
        
        # Hash all Python files
        for py_file in Path(".").rglob("*.py"):
            try:
                if py_file.stat().st_size > 100:  # Skip tiny files
                    with open(py_file, 'rb') as f:
                        file_hash = hashlib.md5(f.read()).hexdigest()
                    
                    if file_hash in file_hashes:
                        # Found duplicate
                        original = file_hashes[file_hash]
                        duplicate = py_file
                        
                        # Keep the one with simpler name/path
                        if len(str(duplicate)) > len(str(original)) or "backup" in str(duplicate):
                            duplicates.append(duplicate)
                        else:
                            duplicates.append(original)
                            file_hashes[file_hash] = duplicate
                    else:
                        file_hashes[file_hash] = py_file
                        
            except Exception as e:
                logger.debug(f"Could not hash {py_file}: {e}")
        
        return duplicates
    
    def find_oversized_agents(self) -> List[Tuple[Path, int]]:
        """Find agents that are unusually large (may be redundant)"""
        large_agents = []
        
        for py_file in Path(".").rglob("*agent*.py"):
            try:
                size = py_file.stat().st_size
                if size > 100000:  # > 100KB
                    large_agents.append((py_file, size))
            except:
                pass
        
        return sorted(large_agents, key=lambda x: x[1], reverse=True)
    
    def create_backup_directory(self):
        """Create backup directory"""
        self.backup_dir.mkdir(exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.backup_dir = self.backup_dir / timestamp
        self.backup_dir.mkdir(exist_ok=True)
        logger.info(f"📁 Created backup directory: {self.backup_dir}")
    
    def backup_file(self, file_path: Path) -> bool:
        """Backup file before removal"""
        try:
            if not file_path.exists():
                return False
            
            # Create backup path preserving directory structure
            relative_path = file_path.relative_to(Path("."))
            backup_path = self.backup_dir / relative_path
            
            backup_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(file_path, backup_path)
            
            logger.debug(f"📄 Backed up: {file_path} -> {backup_path}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Backup failed for {file_path}: {e}")
            return False
    
    def remove_file(self, file_path: Path, reason: str) -> bool:
        """Remove a file with backup"""
        try:
            # Don't remove essential files
            file_str = str(file_path)
            if any(essential in file_str for essential in self.essential_files):
                logger.warning(f"⚠️  Skipping essential file: {file_path}")
                return False
            
            if not file_path.exists():
                logger.debug(f"⚠️  File doesn't exist: {file_path}")
                return False
            
            # Backup first
            if not self.backup_file(file_path):
                logger.error(f"❌ Cannot remove {file_path} - backup failed")
                return False
            
            # Remove
            file_path.unlink()
            self.removed_files.append(str(file_path))
            logger.info(f"🗑️  Removed: {file_path} ({reason})")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to remove {file_path}: {e}")
            return False
    
    def cleanup_empty_directories(self):
        """Remove empty directories"""
        empty_dirs = []
        
        for root, dirs, files in os.walk(".", topdown=False):
            root_path = Path(root)
            try:
                if root_path.is_dir() and not any(root_path.iterdir()) and root_path != Path("."):
                    empty_dirs.append(root_path)
            except:
                pass
        
        for empty_dir in empty_dirs:
            try:
                empty_dir.rmdir()
                logger.info(f"📁 Removed empty directory: {empty_dir}")
            except:
                pass
    
    def execute_cleanup(self, dry_run: bool = True) -> Dict[str, Any]:
        """Execute conservative cleanup"""
        logger.info(f"🧹 Starting refined agent cleanup (dry_run={dry_run})")
        
        if not dry_run:
            self.create_backup_directory()
        
        removal_stats = {
            "backup_files": 0,
            "duplicates": 0,
            "large_files_found": 0,
            "total_removed": 0,
            "total_size_saved": 0
        }
        
        # 1. Remove obvious backup files
        logger.info("🔍 Finding backup files...")
        backup_files = self.find_backup_files()
        
        for backup_file in backup_files:
            if dry_run:
                logger.info(f"🔍 [DRY RUN] Would remove backup: {backup_file}")
                removal_stats["backup_files"] += 1
            else:
                if self.remove_file(backup_file, "backup file"):
                    removal_stats["backup_files"] += 1
                    try:
                        removal_stats["total_size_saved"] += backup_file.stat().st_size
                    except:
                        pass
        
        # 2. Remove exact duplicates
        logger.info("🔍 Finding exact duplicates...")
        duplicates = self.find_exact_duplicates()
        
        for duplicate in duplicates:
            if dry_run:
                logger.info(f"🔍 [DRY RUN] Would remove duplicate: {duplicate}")
                removal_stats["duplicates"] += 1
            else:
                if self.remove_file(duplicate, "exact duplicate"):
                    removal_stats["duplicates"] += 1
                    try:
                        removal_stats["total_size_saved"] += duplicate.stat().st_size
                    except:
                        pass
        
        # 3. Report on large files (don't auto-remove)
        logger.info("🔍 Finding oversized agents...")
        large_files = self.find_oversized_agents()
        
        if large_files:
            logger.info("📊 Large agent files found (manual review recommended):")
            for file_path, size in large_files[:5]:
                size_kb = size / 1024
                logger.info(f"   📄 {file_path} ({size_kb:.1f} KB)")
                removal_stats["large_files_found"] += 1
        
        # 4. Clean up empty directories
        if not dry_run:
            self.cleanup_empty_directories()
        
        removal_stats["total_removed"] = removal_stats["backup_files"] + removal_stats["duplicates"]
        
        # Generate summary
        summary = {
            "status": "completed",
            "dry_run": dry_run,
            "removal_stats": removal_stats,
            "removed_files": self.removed_files if not dry_run else [],
            "backup_directory": str(self.backup_dir) if not dry_run else None,
            "timestamp": datetime.now().isoformat()
        }
        
        logger.info("📊 Cleanup Summary:")
        logger.info(f"   Backup files removed: {removal_stats['backup_files']}")
        logger.info(f"   Duplicate files removed: {removal_stats['duplicates']}")
        logger.info(f"   Large files found: {removal_stats['large_files_found']}")
        logger.info(f"   Total files removed: {removal_stats['total_removed']}")
        
        if not dry_run and removal_stats["total_size_saved"] > 0:
            size_mb = removal_stats["total_size_saved"] / (1024 * 1024)
            logger.info(f"   Space saved: {size_mb:.2f} MB")
            
            # Save cleanup report
            with open("refined_cleanup_report.json", "w") as f:
                json.dump(summary, f, indent=2)
            logger.info("📄 Cleanup report saved: refined_cleanup_report.json")
        
        return summary

def main():
    """Main execution"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Refined agent cleanup - conservative approach")
    parser.add_argument("--execute", action="store_true", help="Actually execute removals")
    
    args = parser.parse_args()
    
    cleanup = RefinedAgentCleanup()
    summary = cleanup.execute_cleanup(dry_run=not args.execute)
    
    if summary["status"] == "completed":
        if args.execute:
            logger.info("✅ Refined cleanup completed successfully!")
        else:
            logger.info("✅ Dry run completed. Use --execute to perform actual cleanup.")
    else:
        logger.error("❌ Cleanup failed")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())