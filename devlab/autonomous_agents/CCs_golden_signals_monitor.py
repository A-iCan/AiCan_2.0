#!/usr/bin/env python3
"""
Golden Signals Monitor - Monitors key performance metrics (SRE Golden Signals)
Part of Track B Recovery - Target: $400 in 48h

Monitors the four golden signals:
- Latency: How long it takes to serve requests
- Traffic: Amount of demand on the system
- Errors: Rate of failing requests
- Saturation: How "full" the system is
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
        logging.FileHandler(LOGS_DIR / 'golden_signals_monitor.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class GoldenSignalsMonitor:
    """
    Monitors SRE Golden Signals for Chrome Extension infrastructure.
    
    Golden Signals:
    - Latency: Response time for extension operations
    - Traffic: Number of active users and requests
    - Errors: Error rate and failed operations
    - Saturation: Resource utilization (CPU, memory, network)
    """
    
    def __init__(self):
        self.running = False
        self.check_interval = 30  # Check every 30 seconds
        # Use absolute path from script location
        script_dir = Path(__file__).resolve().parent
        self.status_file = script_dir / "outcome_locks" / "golden_signals_status.json"
        self.thresholds = {
            "latency_ms": 500,      # Max acceptable latency
            "error_rate": 0.01,     # Max 1% error rate
            "saturation": 0.80      # Max 80% resource usage
        }
        
    async def start(self):
        """Start the golden signals monitor"""
        self.running = True
        logger.info("Golden Signals Monitor started")
        logger.info("Thresholds - Latency: %dms, Error Rate: %.1f%%, Saturation: %.0f%%",
                   self.thresholds["latency_ms"],
                   self.thresholds["error_rate"] * 100,
                   self.thresholds["saturation"] * 100)
        
        # Ensure outcome_locks directory exists
        self.status_file.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            while self.running:
                await self.monitor_signals()
                await asyncio.sleep(self.check_interval)
        except asyncio.CancelledError:
            logger.info("Golden Signals Monitor cancelled")
        finally:
            await self.stop()
    
    async def monitor_signals(self):
        """Monitor all golden signals"""
        try:
            # TODO: Integrate with actual monitoring system
            # For now, simulate signal monitoring
            
            signals = {
                "latency": await self.check_latency(),
                "traffic": await self.check_traffic(),
                "errors": await self.check_errors(),
                "saturation": await self.check_saturation()
            }
            
            # Determine overall health
            health_status = "HEALTHY"
            issues = []
            
            if signals["latency"]["value_ms"] > self.thresholds["latency_ms"]:
                health_status = "DEGRADED"
                issues.append(f"High latency: {signals['latency']['value_ms']}ms")
            
            if signals["errors"]["rate"] > self.thresholds["error_rate"]:
                health_status = "DEGRADED"
                issues.append(f"High error rate: {signals['errors']['rate']*100:.1f}%")
            
            if signals["saturation"]["value"] > self.thresholds["saturation"]:
                health_status = "DEGRADED"
                issues.append(f"High saturation: {signals['saturation']['value']*100:.0f}%")
            
            status = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "status": "OPERATIONAL",
                "health": health_status,
                "agent": "CCs_golden_signals_monitor",
                "signals": signals,
                "issues": issues,
                "thresholds": self.thresholds
            }
            
            # Write status to outcome lock file
            with open(self.status_file, 'w') as f:
                json.dump(status, f, indent=2)
            
            if issues:
                logger.warning("Golden Signals - Status: %s - Issues: %s", health_status, ", ".join(issues))
            else:
                logger.info("Golden Signals - Status: %s - All signals within thresholds", health_status)
            
        except Exception as e:
            logger.error("Error monitoring signals: %s", e, exc_info=True)
    
    async def check_latency(self) -> Dict[str, Any]:
        """Check latency metrics"""
        # TODO: Integrate with actual latency monitoring
        return {
            "value_ms": 120,
            "p50": 100,
            "p95": 200,
            "p99": 350,
            "status": "healthy"
        }
    
    async def check_traffic(self) -> Dict[str, Any]:
        """Check traffic metrics"""
        # TODO: Integrate with actual traffic monitoring
        return {
            "requests_per_second": 45,
            "active_users": 150,
            "status": "healthy"
        }
    
    async def check_errors(self) -> Dict[str, Any]:
        """Check error metrics"""
        # TODO: Integrate with actual error monitoring
        return {
            "rate": 0.005,  # 0.5% error rate
            "total_errors": 2,
            "total_requests": 400,
            "status": "healthy"
        }
    
    async def check_saturation(self) -> Dict[str, Any]:
        """Check saturation metrics"""
        # TODO: Integrate with actual resource monitoring
        return {
            "value": 0.45,  # 45% saturated
            "cpu": 0.40,
            "memory": 0.50,
            "network": 0.45,
            "status": "healthy"
        }
    
    async def stop(self):
        """Stop the golden signals monitor"""
        self.running = False
        logger.info("Golden Signals Monitor stopped")
        
        # Write final status
        try:
            status = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "status": "STOPPED",
                "agent": "CCs_golden_signals_monitor"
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
    
    monitor = GoldenSignalsMonitor()
    await monitor.start()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Golden Signals Monitor interrupted by user")
    except Exception as e:
        logger.error("Golden Signals Monitor failed: %s", e, exc_info=True)
        sys.exit(1)
