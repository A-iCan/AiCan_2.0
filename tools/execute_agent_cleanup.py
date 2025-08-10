#!/usr/bin/env python3
"""
Execute Agent Cleanup - Remove redundant and underperforming agents
Based on comprehensive analysis results
"""

import os
import sys
import json
import logging
import shutil
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AgentCleanupExecutor:
    """Executes the cleanup of redundant agents"""
    
    def __init__(self, analysis_file: str = "agent_analysis_report.json"):
        self.analysis_file = analysis_file
        self.backup_dir = Path("removed_agents_backup")
        self.removed_files: List[str] = []
        self.protected_files: List[str] = [
            "comprehensive_agent_analysis.py",
            "execute_agent_cleanup.py"
        ]
        
    def load_analysis(self) -> Dict[str, Any]:
        """Load the analysis results"""
        try:
            with open(self.analysis_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load analysis file: {e}")
            return {}
    
    def create_backup_directory(self):
        """Create backup directory for removed files"""
        self.backup_dir.mkdir(exist_ok=True)
        logger.info(f"📁 Created backup directory: {self.backup_dir}")
    
    def is_safe_to_remove(self, file_path: str) -> bool:
        """Check if file is safe to remove"""
        path = Path(file_path)
        
        # Don't remove protected files
        if path.name in self.protected_files:
            logger.warning(f"⚠️  Protected file, skipping: {path.name}")
            return False
        
        # Don't remove core system files
        core_patterns = [
            "__init__.py",
            "requirements",
            "setup.py",
            "pyproject.toml"
        ]
        
        for pattern in core_patterns:
            if pattern in path.name:
                logger.warning(f"⚠️  Core file, skipping: {path.name}")
                return False
        
        # Don't remove if part of essential directories
        essential_dirs = ["config", "data", "logs"]
        if any(essential in str(path).lower() for essential in essential_dirs):
            if "agent" not in str(path).lower():
                logger.warning(f"⚠️  Essential directory file, skipping: {path}")
                return False
        
        return True
    
    def backup_file(self, file_path: str) -> bool:
        """Backup file before removal"""
        try:
            source = Path(file_path)
            if not source.exists():
                logger.warning(f"⚠️  File does not exist: {file_path}")
                return False
            
            # Create relative backup path
            relative_path = source.relative_to(Path("."))
            backup_path = self.backup_dir / relative_path
            
            # Create backup directory structure
            backup_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Copy file to backup
            shutil.copy2(source, backup_path)
            logger.debug(f"📄 Backed up: {source} -> {backup_path}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Backup failed for {file_path}: {e}")
            return False
    
    def remove_file(self, file_path: str, agent_name: str) -> bool:
        """Remove a single file"""
        try:
            path = Path(file_path)
            
            if not self.is_safe_to_remove(file_path):
                return False
            
            if not path.exists():
                logger.warning(f"⚠️  File already removed: {file_path}")
                return True
            
            # Backup first
            if not self.backup_file(file_path):
                logger.error(f"❌ Cannot remove {file_path} - backup failed")
                return False
            
            # Remove the file
            path.unlink()
            self.removed_files.append(file_path)
            logger.info(f"🗑️  Removed: {agent_name} ({file_path})")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to remove {file_path}: {e}")
            return False
    
    def cleanup_empty_directories(self):
        """Remove empty directories after cleanup"""
        def is_empty_dir(path: Path) -> bool:
            try:
                return path.is_dir() and not any(path.iterdir())
            except:
                return False
        
        # Find empty directories
        empty_dirs = []
        for root, dirs, files in os.walk(".", topdown=False):
            root_path = Path(root)
            if is_empty_dir(root_path) and root_path != Path("."):
                empty_dirs.append(root_path)
        
        # Remove empty directories
        for empty_dir in empty_dirs:
            try:
                empty_dir.rmdir()
                logger.info(f"📁 Removed empty directory: {empty_dir}")
            except Exception as e:
                logger.debug(f"Could not remove directory {empty_dir}: {e}")
    
    def execute_cleanup(self, dry_run: bool = True) -> Dict[str, Any]:
        """Execute the cleanup process"""
        logger.info(f"🧹 Starting agent cleanup (dry_run={dry_run})")
        
        # Load analysis
        analysis = self.load_analysis()
        if not analysis:
            logger.error("❌ No analysis data found")
            return {"status": "failed", "reason": "No analysis data"}
        
        removal_candidates = analysis.get("removal_candidates", [])
        agents_data = analysis.get("agents", {})
        
        logger.info(f"🎯 Found {len(removal_candidates)} agents marked for removal")
        
        if not dry_run:
            self.create_backup_directory()
        
        removal_stats = {
            "attempted": 0,
            "successful": 0,
            "failed": 0,
            "skipped": 0,
            "backup_failed": 0
        }
        
        # Process each removal candidate
        for agent_name in removal_candidates:
            if agent_name not in agents_data:
                logger.warning(f"⚠️  Agent not found in data: {agent_name}")
                removal_stats["skipped"] += 1
                continue
            
            agent_info = agents_data[agent_name]
            file_path = agent_info.get("file_path", "")
            
            removal_stats["attempted"] += 1
            
            if dry_run:
                logger.info(f"🔍 [DRY RUN] Would remove: {agent_name} ({file_path})")
                removal_stats["successful"] += 1
            else:
                if self.remove_file(file_path, agent_name):
                    removal_stats["successful"] += 1
                else:
                    removal_stats["failed"] += 1
        
        # Clean up empty directories (only in actual run)
        if not dry_run:
            self.cleanup_empty_directories()
        
        # Generate summary
        summary = {
            "status": "completed",
            "dry_run": dry_run,
            "removal_stats": removal_stats,
            "removed_files": self.removed_files if not dry_run else [],
            "backup_directory": str(self.backup_dir) if not dry_run else None,
            "agents_remaining": analysis["analysis_summary"]["agents_to_keep"],
            "timestamp": datetime.now().isoformat()
        }
        
        logger.info("📊 Cleanup Summary:")
        logger.info(f"   Attempted: {removal_stats['attempted']}")
        logger.info(f"   Successful: {removal_stats['successful']}")
        logger.info(f"   Failed: {removal_stats['failed']}")
        logger.info(f"   Skipped: {removal_stats['skipped']}")
        
        if not dry_run:
            logger.info(f"   Files backed up to: {self.backup_dir}")
            
            # Save cleanup report
            with open("cleanup_report.json", "w") as f:
                json.dump(summary, f, indent=2)
            logger.info("📄 Cleanup report saved: cleanup_report.json")
        
        return summary
    
    def generate_cleanup_recommendations(self) -> List[str]:
        """Generate additional cleanup recommendations"""
        analysis = self.load_analysis()
        if not analysis:
            return []
        
        recommendations = []
        
        # Check for backup files that might not have been caught
        backup_patterns = ["backup", "_old", "_bak", ".bak", "_temp"]
        for root, dirs, files in os.walk("."):
            for file in files:
                if any(pattern in file.lower() for pattern in backup_patterns):
                    if file.endswith(".py"):
                        recommendations.append(f"Consider removing backup file: {os.path.join(root, file)}")
        
        # Check for large files that might be redundant
        large_files = []
        for root, dirs, files in os.walk("."):
            for file in files:
                if file.endswith(".py"):
                    file_path = Path(root) / file
                    try:
                        if file_path.stat().st_size > 50000:  # > 50KB
                            large_files.append((str(file_path), file_path.stat().st_size))
                    except:
                        pass
        
        if large_files:
            large_files.sort(key=lambda x: x[1], reverse=True)
            recommendations.append("Large Python files found (consider reviewing):")
            for file_path, size in large_files[:5]:
                recommendations.append(f"  - {file_path} ({size:,} bytes)")
        
        return recommendations

def main():
    """Main cleanup execution"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Execute agent cleanup")
    parser.add_argument("--execute", action="store_true", help="Actually execute removals (default is dry run)")
    parser.add_argument("--analysis-file", default="agent_analysis_report.json", help="Analysis file to use")
    
    args = parser.parse_args()
    
    executor = AgentCleanupExecutor(args.analysis_file)
    
    # Run cleanup
    summary = executor.execute_cleanup(dry_run=not args.execute)
    
    # Generate additional recommendations
    recommendations = executor.generate_cleanup_recommendations()
    if recommendations:
        logger.info("💡 Additional Recommendations:")
        for rec in recommendations:
            logger.info(f"   {rec}")
    
    if summary["status"] == "completed":
        if args.execute:
            logger.info("✅ Agent cleanup completed successfully!")
        else:
            logger.info("✅ Dry run completed. Use --execute to perform actual cleanup.")
    else:
        logger.error("❌ Cleanup failed")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())