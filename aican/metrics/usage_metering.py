"""
Usage Metering for API Monetization
Tracks API usage by endpoint and API key for billing/metering

P0 Implementation: Basic logging-based metering
Future: Integrate with billing system (Stripe, Gumroad, etc.)
"""

import logging
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional

logger = logging.getLogger(__name__)

# Metering log directory
METERING_LOG_DIR = Path("logs/metering")
METERING_LOG_DIR.mkdir(parents=True, exist_ok=True)


def record_api_usage(api_key: str, endpoint: str, metadata: Optional[Dict] = None) -> None:
    """
    Record API usage for metering/billing purposes.
    
    Args:
        api_key: The API key used for the request
        endpoint: The API endpoint accessed
        metadata: Optional additional metadata (user_id, tokens, etc.)
    
    P0 Implementation:
    - Logs to JSONL file for later processing
    - Future: Real-time billing integration
    """
    try:
        # Create log entry
        log_entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "api_key": api_key[:8] + "..." if len(api_key) > 8 else api_key,  # Partial key for security
            "endpoint": endpoint,
            "metadata": metadata or {},
        }
        
        # Write to JSONL log file (daily rotation)
        today = datetime.utcnow().strftime("%Y%m%d")
        log_file = METERING_LOG_DIR / f"api_usage_{today}.jsonl"
        
        with open(log_file, "a") as f:
            f.write(json.dumps(log_entry) + "\n")
        
        logger.info(f"Recorded API usage: {endpoint} (key: {log_entry['api_key']})")
        
    except Exception as e:
        logger.error(f"Failed to record API usage: {e}", exc_info=True)
        # Don't fail the request if metering fails


def get_usage_stats(api_key: str, start_date: Optional[datetime] = None, end_date: Optional[datetime] = None) -> Dict:
    """
    Get usage statistics for an API key.
    
    Args:
        api_key: The API key to query
        start_date: Start date for query (default: today)
        end_date: End date for query (default: today)
    
    Returns:
        Dictionary with usage statistics
    """
    # P0: Basic implementation - count from log files
    # Future: Database-backed query
    
    if start_date is None:
        start_date = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    if end_date is None:
        end_date = datetime.utcnow()
    
    usage_count = 0
    endpoints = {}
    
    # Scan log files in date range
    current_date = start_date
    while current_date <= end_date:
        log_file = METERING_LOG_DIR / f"api_usage_{current_date.strftime('%Y%m%d')}.jsonl"
        if log_file.exists():
            with open(log_file, "r") as f:
                for line in f:
                    try:
                        entry = json.loads(line)
                        if entry.get("api_key", "").startswith(api_key[:8]):
                            usage_count += 1
                            endpoint = entry.get("endpoint", "unknown")
                            endpoints[endpoint] = endpoints.get(endpoint, 0) + 1
                    except json.JSONDecodeError:
                        continue
        
        current_date = current_date.replace(day=current_date.day + 1) if current_date.day < 28 else current_date.replace(month=current_date.month + 1, day=1)
    
    return {
        "api_key": api_key[:8] + "...",
        "total_requests": usage_count,
        "endpoints": endpoints,
        "period": {
            "start": start_date.isoformat(),
            "end": end_date.isoformat(),
        }
    }

