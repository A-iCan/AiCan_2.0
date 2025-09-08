#!/usr/bin/env python3
"""
Enterprise-Grade Platform Module Conflict Monitor
Following best practices from Google, AWS, Microsoft, Salesforce, and Keizu LTD

This script monitors for platform module conflicts and prevents them automatically.
"""

import logging
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import List, Optional

# Configure enterprise-grade logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("/tmp/platform_monitor.log"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)


class PlatformConflictMonitor:
    """Enterprise-grade platform conflict monitor following AWS/Google patterns."""

    def __init__(self, project_root: str):
        self.project_root = Path(project_root)
        self.platform_dir = self.project_root / "platform"
        self.backup_dir = self.project_root / "aican_platform_final"
        self.monitor_interval = 5  # seconds

    def check_platform_conflict(self) -> bool:
        """Check if platform directory exists and conflicts with stdlib."""
        if not self.platform_dir.exists():
            return False

        # Check if it's a Python module (has __init__.py)
        init_file = self.platform_dir / "__init__.py"
        if init_file.exists():
            logger.warning(f"Platform conflict detected: {self.platform_dir}")
            return True
        return False

    def resolve_conflict(self) -> bool:
        """Resolve platform conflict following enterprise patterns."""
        try:
            if self.platform_dir.exists():
                # Create backup with timestamp
                timestamp = int(time.time())
                backup_name = f"platform_backup_{timestamp}"
                backup_path = self.project_root / backup_name

                logger.info(f"Moving conflicting platform directory to {backup_path}")
                subprocess.run(
                    ["mv", str(self.platform_dir), str(backup_path)], check=True
                )

                # Restore the correct aican_platform if it exists
                if self.backup_dir.exists():
                    logger.info("Restoring aican_platform_final")
                    subprocess.run(
                        ["cp", "-r", str(self.backup_dir), str(self.platform_dir)],
                        check=True,
                    )
                    # Remove the __init__.py to prevent conflicts
                    init_file = self.platform_dir / "__init__.py"
                    if init_file.exists():
                        init_file.unlink()
                        logger.info("Removed conflicting __init__.py")

                return True
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to resolve conflict: {e}")
            return False
        return False

    def test_platform_import(self) -> bool:
        """Test if standard library platform module works."""
        try:
            result = subprocess.run(
                [sys.executable, "-c", "import platform; print(platform.machine())"],
                capture_output=True,
                text=True,
                timeout=10,
            )

            if result.returncode == 0:
                logger.info("✅ Standard library platform module works correctly")
                return True
            else:
                logger.error(f"Platform import failed: {result.stderr}")
                return False
        except Exception as e:
            logger.error(f"Platform import test failed: {e}")
            return False

    def monitor_loop(self):
        """Main monitoring loop following enterprise patterns."""
        logger.info("Starting platform conflict monitor...")

        while True:
            try:
                if self.check_platform_conflict():
                    logger.warning("Platform conflict detected, resolving...")
                    if self.resolve_conflict():
                        logger.info("Conflict resolved successfully")
                        # Test the fix
                        if self.test_platform_import():
                            logger.info("✅ Platform module is working correctly")
                        else:
                            logger.error("❌ Platform module still has issues")
                    else:
                        logger.error("Failed to resolve conflict")

                time.sleep(self.monitor_interval)

            except KeyboardInterrupt:
                logger.info("Monitor stopped by user")
                break
            except Exception as e:
                logger.error(f"Monitor error: {e}")
                time.sleep(self.monitor_interval)


def main():
    """Main entry point following enterprise patterns."""
    project_root = "/Users/nguythe/AiCan_2.0"

    monitor = PlatformConflictMonitor(project_root)

    # Initial check and fix
    if monitor.check_platform_conflict():
        logger.info("Initial platform conflict detected, resolving...")
        monitor.resolve_conflict()

    # Test the fix
    if monitor.test_platform_import():
        logger.info("✅ Platform module is working correctly")
        print("✅ Platform conflict resolved! Pre-commit should now work.")
    else:
        logger.error("❌ Platform module still has issues")
        print("❌ Platform conflict still exists. Manual intervention required.")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
