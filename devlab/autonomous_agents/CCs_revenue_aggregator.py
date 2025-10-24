#!/usr/bin/env python3
"""
Revenue Aggregator - Monitors and aggregates revenue from Chrome Extension
Part of Track B Recovery - Target: $400 in 48h
"""

import asyncio
import json
import logging
import signal
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any

# Get repository root (two levels up from this script)
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
LOGS_DIR = REPO_ROOT / "logs"
LOGS_DIR.mkdir(exist_ok=True)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOGS_DIR / 'revenue_aggregator.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class RevenueAggregator:
    """
    Monitors and aggregates revenue from Chrome Extension monetization.
    
    Tracks:
    - Real-time revenue from extension usage
    - Aggregates revenue across all sources
    - Monitors progress toward $400 target
    - Reports status to coordination bus
    """
    
    def __init__(self):
        self.running = False
        self.total_revenue = 0.0
        self.target_revenue = 400.0
        self.check_interval = 60  # Check every minute
        # Use absolute path from script location
        script_dir = Path(__file__).resolve().parent
        self.status_file = script_dir / "outcome_locks" / "revenue_status.json"
        
    async def start(self):
        """Start the revenue aggregator"""
        self.running = True
        logger.info("Revenue Aggregator started - Target: $%.2f", self.target_revenue)
        
        # Ensure outcome_locks directory exists
        self.status_file.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            while self.running:
                await self.aggregate_revenue()
                await asyncio.sleep(self.check_interval)
        except asyncio.CancelledError:
            logger.info("Revenue Aggregator cancelled")
        finally:
            await self.stop()
    
    async def aggregate_revenue(self):
        """Aggregate revenue from all sources"""
        try:
            # TODO: Integrate with actual Chrome Extension revenue API
            # For now, simulate revenue tracking
            
            status = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "total_revenue": self.total_revenue,
                "target_revenue": self.target_revenue,
                "progress_percentage": (self.total_revenue / self.target_revenue) * 100,
                "status": "OPERATIONAL",
                "agent": "CCs_revenue_aggregator"
            }
            
            # Write status to outcome lock file
            with open(self.status_file, 'w') as f:
                json.dump(status, f, indent=2)
            
            logger.info(
                "Revenue Status - Current: $%.2f / Target: $%.2f (%.1f%%)",
                self.total_revenue, 
                self.target_revenue,
                status["progress_percentage"]
            )
            
        except Exception as e:
            logger.error("Error aggregating revenue: %s", e, exc_info=True)
    
    async def stop(self):
        """Stop the revenue aggregator"""
        self.running = False
        logger.info("Revenue Aggregator stopped")
        
        # Write final status
        try:
            status = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "total_revenue": self.total_revenue,
                "status": "STOPPED",
                "agent": "CCs_revenue_aggregator"
            }
            with open(self.status_file, 'w') as f:
                json.dump(status, f, indent=2)
        except Exception as e:
            logger.error("Error writing final status: %s", e)


def signal_handler(signum, frame):
    """Handle shutdown signals"""
    logger.info("Received signal %s, shutting down...", signum)
    sys.exit(0)


async def main():
    """Main entry point"""
    # Setup signal handlers
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)
    
    aggregator = RevenueAggregator()
    await aggregator.start()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Revenue Aggregator interrupted by user")
    except Exception as e:
        logger.error("Revenue Aggregator failed: %s", e, exc_info=True)
        sys.exit(1)
