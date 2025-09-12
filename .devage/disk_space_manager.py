#!/usr/bin/env python3
"""
Intelligent Disk Space Management for DevAge System
Implements Google SRE patterns for proactive disk management
"""

import os
import shutil
import logging
import subprocess
from pathlib import Path
from typing import List, Dict, Tuple
import tempfile
import json
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class DiskSpaceManager:
    """Intelligent disk space management following Google SRE patterns"""
    
    def __init__(self, target_free_percent: float = 15.0):
        self.target_free_percent = target_free_percent
        self.minimum_free_percent = 10.0
        self.cleanup_strategies = [
            self._cleanup_temp_files,
            self._cleanup_old_logs,
            self._cleanup_cache_files,
            self._cleanup_old_reports,
            self._cleanup_redundant_data
        ]
    
    def check_and_maintain_disk_space(self) -> Dict[str, any]:
        """Check disk space and perform cleanup if needed"""
        try:
            # Get current disk usage
            total, used, free = shutil.disk_usage("/")
            free_percent = (free / total) * 100
            
            result = {
                "current_free_percent": free_percent,
                "target_free_percent": self.target_free_percent,
                "needs_cleanup": free_percent < self.target_free_percent,
                "critical": free_percent < self.minimum_free_percent,
                "freed_space_mb": 0,
                "actions_taken": []
            }
            
            if result["needs_cleanup"]:
                logger.warning(f"Disk space low: {free_percent:.1f}% free, target: {self.target_free_percent}%")
                freed_space = self._perform_cleanup()
                result["freed_space_mb"] = freed_space / (1024 * 1024)
                
                # Recheck after cleanup
                total, used, free = shutil.disk_usage("/")
                result["final_free_percent"] = (free / total) * 100
                
            return result
            
        except Exception as e:
            logger.error(f"Error in disk space management: {e}")
            return {"error": str(e)}
    
    def _perform_cleanup(self) -> int:
        """Execute cleanup strategies in priority order"""
        total_freed = 0
        
        for strategy in self.cleanup_strategies:
            try:
                freed = strategy()
                total_freed += freed
                
                # Check if we've reached target
                total, used, free = shutil.disk_usage("/")
                free_percent = (free / total) * 100
                
                if free_percent >= self.target_free_percent:
                    logger.info(f"Target disk space achieved: {free_percent:.1f}%")
                    break
                    
            except Exception as e:
                logger.error(f"Cleanup strategy failed: {e}")
                
        return total_freed
    
    def _cleanup_temp_files(self) -> int:
        """Clean up temporary files and directories"""
        freed_space = 0
        temp_paths = [
            "/tmp",
            "/var/tmp",
            tempfile.gettempdir(),
            Path.home() / "Downloads" / "*.tmp",
        ]
        
        for temp_path in temp_paths:
            try:
                if isinstance(temp_path, str):
                    path = Path(temp_path)
                else:
                    path = temp_path
                    
                if path.exists():
                    # Clean files older than 7 days
                    cutoff_time = datetime.now() - timedelta(days=7)
                    
                    for item in path.iterdir():
                        try:
                            if item.is_file() and datetime.fromtimestamp(item.stat().st_mtime) < cutoff_time:
                                size = item.stat().st_size
                                item.unlink()
                                freed_space += size
                        except Exception:
                            continue
                            
            except Exception as e:
                logger.debug(f"Error cleaning temp path {temp_path}: {e}")
                
        logger.info(f"Freed {freed_space / 1024 / 1024:.1f}MB from temp files")
        return freed_space
    
    def _cleanup_old_logs(self) -> int:
        """Clean up old log files"""
        freed_space = 0
        log_paths = [
            Path(".devage/logs"),
            Path("/var/log"),
            Path.home() / "Library" / "Logs"
        ]
        
        for log_path in log_paths:
            try:
                if log_path.exists():
                    # Keep last 30 days of logs
                    cutoff_time = datetime.now() - timedelta(days=30)
                    
                    for log_file in log_path.glob("**/*.log"):
                        try:
                            if datetime.fromtimestamp(log_file.stat().st_mtime) < cutoff_time:
                                size = log_file.stat().st_size
                                log_file.unlink()
                                freed_space += size
                        except Exception:
                            continue
                            
            except Exception as e:
                logger.debug(f"Error cleaning log path {log_path}: {e}")
                
        logger.info(f"Freed {freed_space / 1024 / 1024:.1f}MB from old logs")
        return freed_space
    
    def _cleanup_cache_files(self) -> int:
        """Clean up cache directories"""
        freed_space = 0
        cache_paths = [
            Path.home() / ".cache",
            Path.home() / "Library" / "Caches",
            Path(".devage/.cache"),
            Path("__pycache__")
        ]
        
        for cache_path in cache_paths:
            try:
                if cache_path.exists():
                    for cache_file in cache_path.rglob("*"):
                        try:
                            if cache_file.is_file():
                                size = cache_file.stat().st_size
                                cache_file.unlink()
                                freed_space += size
                        except Exception:
                            continue
                            
            except Exception as e:
                logger.debug(f"Error cleaning cache path {cache_path}: {e}")
                
        logger.info(f"Freed {freed_space / 1024 / 1024:.1f}MB from cache files")
        return freed_space
    
    def _cleanup_old_reports(self) -> int:
        """Clean up old report files"""
        freed_space = 0
        report_paths = [
            Path(".devage") / "sre_reports",
            Path(".devage") / "aws_well_architected_reports",
            Path(".devage") / "kaizen_reports",
            Path(".devage") / "verification"
        ]
        
        for report_path in report_paths:
            try:
                if report_path.exists():
                    # Keep last 14 days of reports
                    cutoff_time = datetime.now() - timedelta(days=14)
                    
                    for report_file in report_path.glob("**/*"):
                        try:
                            if report_file.is_file() and datetime.fromtimestamp(report_file.stat().st_mtime) < cutoff_time:
                                size = report_file.stat().st_size
                                report_file.unlink()
                                freed_space += size
                        except Exception:
                            continue
                            
            except Exception as e:
                logger.debug(f"Error cleaning report path {report_path}: {e}")
                
        logger.info(f"Freed {freed_space / 1024 / 1024:.1f}MB from old reports")
        return freed_space
    
    def _cleanup_redundant_data(self) -> int:
        """Clean up redundant data files"""
        freed_space = 0
        
        try:
            # Remove duplicate JSON files
            devage_path = Path(".devage")
            if devage_path.exists():
                json_files = {}
                
                for json_file in devage_path.glob("**/*.json"):
                    try:
                        with open(json_file, 'r') as f:
                            content = json.load(f)
                            content_hash = hash(str(sorted(content.items()) if isinstance(content, dict) else str(content)))
                            
                        if content_hash in json_files:
                            # Duplicate found, remove older file
                            older_file = min([json_files[content_hash], json_file], 
                                           key=lambda x: x.stat().st_mtime)
                            size = older_file.stat().st_size
                            older_file.unlink()
                            freed_space += size
                            json_files[content_hash] = max([json_files[content_hash], json_file],
                                                         key=lambda x: x.stat().st_mtime)
                        else:
                            json_files[content_hash] = json_file
                            
                    except Exception:
                        continue
                        
        except Exception as e:
            logger.debug(f"Error cleaning redundant data: {e}")
            
        logger.info(f"Freed {freed_space / 1024 / 1024:.1f}MB from redundant data")
        return freed_space
    
    def get_disk_usage_report(self) -> Dict[str, any]:
        """Generate comprehensive disk usage report"""
        try:
            total, used, free = shutil.disk_usage("/")
            
            report = {
                "timestamp": datetime.now().isoformat(),
                "total_gb": total / (1024**3),
                "used_gb": used / (1024**3),
                "free_gb": free / (1024**3),
                "free_percent": (free / total) * 100,
                "status": "healthy" if (free / total) * 100 > self.target_free_percent else "warning",
                "needs_cleanup": (free / total) * 100 < self.target_free_percent,
                "directories": {}
            }
            
            # Analyze directory usage
            devage_path = Path(".devage")
            if devage_path.exists():
                report["directories"]["devage"] = self._get_directory_size(devage_path)
            
            return report
            
        except Exception as e:
            return {"error": str(e)}
    
    def _get_directory_size(self, path: Path) -> Dict[str, any]:
        """Get size information for a directory"""
        try:
            total_size = 0
            file_count = 0
            
            for item in path.rglob("*"):
                if item.is_file():
                    try:
                        total_size += item.stat().st_size
                        file_count += 1
                    except Exception:
                        continue
                        
            return {
                "size_mb": total_size / (1024 * 1024),
                "file_count": file_count,
                "path": str(path)
            }
            
        except Exception as e:
            return {"error": str(e)}

# Integration with test system
def enhanced_disk_check(minimum_percent: float = 10.0) -> bool:
    """Enhanced disk check with automatic cleanup"""
    try:
        manager = DiskSpaceManager(target_free_percent=15.0)
        result = manager.check_and_maintain_disk_space()
        
        if result.get("error"):
            logger.error(f"Disk space management error: {result['error']}")
            return False
        
        # Check final status
        final_percent = result.get("final_free_percent", result.get("current_free_percent", 0))
        
        if final_percent > minimum_percent:
            logger.info(f"Disk space check PASSED: {final_percent:.1f}% free")
            return True
        else:
            logger.warning(f"Disk space check FAILED: {final_percent:.1f}% free, need >{minimum_percent}%")
            return False
            
    except Exception as e:
        logger.error(f"Enhanced disk check failed: {e}")
        return False

if __name__ == "__main__":
    # Test the disk space manager
    manager = DiskSpaceManager()
    result = manager.check_and_maintain_disk_space()
    print(json.dumps(result, indent=2))