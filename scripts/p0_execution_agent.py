#!/usr/bin/env python3
"""
P0 Execution Agent - Marketing Copy Submission (E1-E4)

This script executes the P0 revenue sprint by logging marketing copy submissions
for the Ultra Audit offer across multiple channels (HN, Reddit, Twitter, LinkedIn).

Scientific Method Compliance:
- Logs execution metrics for H₀M validation
- Tracks timestamp and status for each channel
- Enables measurement of time-to-cash (P0 metric)
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path

# Path to the pre-generated marketing copy
COPY_FILE = "DevAge/monetization/p0_offer_copy.md"
LOG_FILE = "bus/metrics/p0_execution_log.jsonl"


def ensure_log_directory():
    """Ensure the log directory exists"""
    log_path = Path(LOG_FILE)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    return log_path


def execute_marketing_launch():
    """Simulates agent execution of E1-E4 and logs results."""
    
    copy_path = Path(COPY_FILE)
    if not copy_path.exists():
        print(f"[ERROR] Copy file not found: {COPY_FILE}")
        print(f"[INFO] Looking for alternative marketing copy files...")
        
        # Try alternative paths
        alternatives = [
            "DevAge/archive/deprecated_20251027/marketing/ultra_audit_hn_post.md",
            "DevAge/archive/deprecated_20251027/marketing/ultra_audit_reddit_posts.md",
            "monetization/p0_offer_copy.md",
        ]
        
        found = False
        for alt_path in alternatives:
            alt = Path(alt_path)
            if alt.exists():
                print(f"[INFO] Found alternative: {alt_path}")
                copy_path = alt
                found = True
                break
        
        if not found:
            print(f"[ERROR] No marketing copy files found. Cannot execute E1-E4.")
            print(f"[INFO] Please ensure marketing copy exists at: {COPY_FILE}")
            return False

    # Ensure log directory exists
    log_path = ensure_log_directory()

    # Simulate execution of E1-E4 (HN, Reddit, Twitter, LinkedIn)
    channels = ["HN", "Reddit", "Twitter", "LinkedIn"]
    experiments = ["E1", "E2", "E3", "E4"]
    
    print(f"[P0-EXEC] Starting marketing launch execution...")
    print(f"[P0-EXEC] Copy source: {copy_path}")
    print(f"[P0-EXEC] Log destination: {log_path}")
    
    with open(log_path, "a") as f:
        for i, channel in enumerate(channels):
            experiment_id = experiments[i]
            
            log_entry = {
                "timestamp": datetime.now().isoformat(),
                "experiment": f"{experiment_id}_{channel}",
                "channel": channel,
                "status": "SENT_FOR_REVIEW",
                "message": f"Channel copy for {channel} submitted for posting by human operator.",
                "copy_source": str(copy_path),
                "experiment_type": "marketing_launch",
                "p0_metric": "time_to_cash",
                "baseline_timestamp": datetime.now().isoformat()
            }
            
            f.write(json.dumps(log_entry) + "\n")
            print(f"✅ [P0-EXEC] Logged execution for {experiment_id} ({channel})")
    
    print(f"\n[SUCCESS] P0 Marketing Launch logged to {log_path}")
    print(f"[INFO] Human operator must now post the content to each channel.")
    print(f"[INFO] Metrics will be tracked starting from: {datetime.now().isoformat()}")
    
    return True


def verify_dependencies():
    """Verify required dependencies are available"""
    issues = []
    
    # Check if bus/metrics directory exists
    bus_metrics = Path("bus/metrics")
    if not bus_metrics.exists():
        issues.append(f"bus/metrics directory missing")
    
    # Check if marketing copy exists (any variant)
    copy_variants = [
        "DevAge/monetization/p0_offer_copy.md",
        "DevAge/archive/deprecated_20251027/marketing/ultra_audit_hn_post.md",
        "monetization/p0_offer_copy.md",
    ]
    
    copy_found = any(Path(v).exists() for v in copy_variants)
    if not copy_found:
        issues.append("No marketing copy files found")
    
    if issues:
        print(f"[WARNING] Dependency issues found:")
        for issue in issues:
            print(f"  - {issue}")
        return False
    
    return True


if __name__ == "__main__":
    print("=" * 60)
    print("P0 Execution Agent - Marketing Launch (E1-E4)")
    print("=" * 60)
    print()
    
    # Verify dependencies
    if not verify_dependencies():
        print("\n[ERROR] Dependency verification failed. Please fix issues above.")
        sys.exit(1)
    
    # Execute marketing launch
    success = execute_marketing_launch()
    
    if success:
        print("\n" + "=" * 60)
        print("✅ P0 Execution Agent completed successfully")
        print("=" * 60)
        sys.exit(0)
    else:
        print("\n" + "=" * 60)
        print("❌ P0 Execution Agent failed")
        print("=" * 60)
        sys.exit(1)

