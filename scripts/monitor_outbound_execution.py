#!/usr/bin/env python3
"""
Real-time monitoring script for warm outreach execution.
Tracks metrics and provides real-time feedback as you log customer contacts.
"""

import csv
import time
import os
from datetime import datetime
from pathlib import Path

def monitor_execution(csv_path="/Users/nguythe/AiCan_2.0/DevAge/monetization/data/mergeproof/outbound_log.csv"):
    """Monitor outbound log for real-time execution metrics."""
    
    print("=" * 80)
    print("PHASE 1 EXECUTION MONITOR - Real-time Tracking")
    print("=" * 80)
    print()
    print("Watching:", csv_path)
    print("Press Ctrl+C to stop monitoring")
    print()
    
    last_count = 0
    start_time = datetime.now()
    
    while True:
        try:
            if os.path.exists(csv_path):
                with open(csv_path, 'r') as f:
                    reader = csv.DictReader(f)
                    rows = list(reader) if reader else []
                
                current_count = len(rows)
                
                if current_count > last_count:
                    # New entries detected!
                    print(f"\n✅ NEW EXECUTION DETECTED at {datetime.now().isoformat()}")
                    print(f"   Entries: {last_count} → {current_count} (+{current_count - last_count})")
                    
                    # Show latest entries
                    for row in rows[max(0, current_count-3):]:
                        ts = row.get('timestamp', 'N/A')
                        name = row.get('contact_name', 'N/A')
                        status = row.get('response_status', 'N/A')
                        print(f"   {ts}: {name} ({status})")
                    
                    # Calculate metrics
                    elapsed = (datetime.now() - start_time).total_seconds() / 60
                    rate = current_count / elapsed if elapsed > 0 else 0
                    print(f"\n   Rate: {rate:.2f} contacts/min | Total time: {elapsed:.1f}min")
                    
                    last_count = current_count
                
                else:
                    # Show progress indicator
                    print(f"  [{elapsed_time()}] Monitoring... ({current_count} entries) | Waiting for your DMs...", end='\r')
            
            time.sleep(2)  # Check every 2 seconds
            
        except KeyboardInterrupt:
            print("\n\nMonitoring stopped.")
            break
        except Exception as e:
            print(f"  Error reading file: {e}")
            time.sleep(5)

def elapsed_time():
    """Format elapsed time since start."""
    return datetime.now().strftime("%H:%M:%S")

if __name__ == "__main__":
    monitor_execution()
