#!/usr/bin/env python3
"""
Email Daemon Service
Persistent service wrapper for EmailMaintenanceEngine

P0 Implementation: Basic daemon wrapper
Future: Add health checks, graceful shutdown, auto-restart
"""

import logging
import signal
import sys
import time
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/email_daemon.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Ensure logs directory exists
Path("logs").mkdir(exist_ok=True)

# Global flag for graceful shutdown
shutdown_requested = False


def signal_handler(signum, frame):
    """Handle shutdown signals gracefully"""
    global shutdown_requested
    logger.info(f"Received signal {signum}, initiating graceful shutdown...")
    shutdown_requested = True


def main():
    """Main daemon loop"""
    global shutdown_requested
    
    # Set up signal handlers
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)
    
    logger.info("=" * 70)
    logger.info("Email Daemon Service - Starting")
    logger.info("=" * 70)
    
    try:
        # Import EmailMaintenanceEngine
        from aican.email_maintenance_engine import EmailMaintenanceEngine
        
        # Initialize the engine
        logger.info("Initializing EmailMaintenanceEngine...")
        engine = EmailMaintenanceEngine()
        logger.info("✅ EmailMaintenanceEngine initialized successfully")
        
        # Start continuous monitoring
        logger.info("Starting continuous email monitoring...")
        logger.info("Press Ctrl+C to stop")
        
        # Run the continuous monitoring loop
        # Note: start_continuous_monitoring() may be blocking or return immediately
        # We'll handle both cases
        
        try:
            # Check if the method exists and is callable
            if hasattr(engine, 'start_continuous_monitoring'):
                engine.start_continuous_monitoring()
            else:
                logger.warning("start_continuous_monitoring() not found, using manual loop")
                # Fallback: Manual monitoring loop
                check_interval = 300  # 5 minutes default
                while not shutdown_requested:
                    logger.info("Checking for new emails...")
                    try:
                        # Process emails (adjust method call based on actual API)
                        engine.process_emails()
                    except Exception as e:
                        logger.error(f"Error processing emails: {e}", exc_info=True)
                    
                    # Wait for next check
                    time.sleep(check_interval)
        
        except KeyboardInterrupt:
            logger.info("Received keyboard interrupt")
            shutdown_requested = True
        
        except Exception as e:
            logger.error(f"Error in monitoring loop: {e}", exc_info=True)
            raise
    
    except ImportError as e:
        logger.error(f"Failed to import EmailMaintenanceEngine: {e}")
        logger.error("Make sure aican.email_maintenance_engine is available")
        sys.exit(1)
    
    except Exception as e:
        logger.error(f"Fatal error in email daemon: {e}", exc_info=True)
        sys.exit(1)
    
    finally:
        logger.info("=" * 70)
        logger.info("Email Daemon Service - Shutting down")
        logger.info("=" * 70)


if __name__ == "__main__":
    main()

