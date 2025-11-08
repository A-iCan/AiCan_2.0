#!/usr/bin/env python3
"""
SubAgent Database Cleanup Script

Purpose: Clean up agent_state.db to resolve disk full issues
Target: Keep last 7 days of events, delete older entries
Authority: Standard Operating Procedure v24.1

Usage:
    python3 scripts/cleanup_agent_state.py [--dry-run]

Options:
    --dry-run: Show what would be deleted without actually deleting
"""

import sqlite3
import sys
import os
from datetime import datetime, timedelta
from pathlib import Path

def format_bytes(bytes_size):
    """Format bytes to human-readable format"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if bytes_size < 1024.0:
            return f"{bytes_size:.2f} {unit}"
        bytes_size /= 1024.0
    return f"{bytes_size:.2f} TB"

def cleanup_database(db_path, dry_run=False):
    """Clean up agent_state.db with 7-day retention policy"""

    if not os.path.exists(db_path):
        print(f"❌ ERROR: Database not found at {db_path}")
        return False

    # Get initial database size
    initial_size = os.path.getsize(db_path)
    print(f"\n=== SubAgent Database Cleanup ===")
    print(f"Database: {db_path}")
    print(f"Initial size: {format_bytes(initial_size)}")
    print(f"Timestamp: {datetime.utcnow().isoformat()}Z")
    print(f"Mode: {'DRY RUN' if dry_run else 'LIVE EXECUTION'}\n")

    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Check current event count
        cursor.execute("SELECT COUNT(*) FROM processed_events")
        total_events = cursor.fetchone()[0]
        print(f"Total events: {total_events:,}")

        # Calculate 7 days ago threshold
        seven_days_ago = datetime.utcnow() - timedelta(days=7)
        threshold = seven_days_ago.isoformat() + "+00:00"
        print(f"Retention threshold: {threshold}")

        # Count events older than 7 days
        cursor.execute("""
            SELECT COUNT(*) FROM processed_events
            WHERE datetime(processed_at) < datetime(?)
        """, (threshold,))
        old_events = cursor.fetchone()[0]

        print(f"\nEvents to delete: {old_events:,}")
        print(f"Events to keep: {total_events - old_events:,}")

        # Check heartbeats table if exists
        cursor.execute("""
            SELECT name FROM sqlite_master
            WHERE type='table' AND name='heartbeats'
        """)
        has_heartbeats = cursor.fetchone() is not None

        old_heartbeats = 0
        if has_heartbeats:
            cursor.execute("""
                SELECT COUNT(*) FROM heartbeats
                WHERE datetime(last_beat) < datetime(?)
            """, (threshold,))
            old_heartbeats = cursor.fetchone()[0]
            print(f"Old heartbeats to delete: {old_heartbeats:,}")

        if dry_run:
            print(f"\n{'='*50}")
            print("🔍 DRY RUN MODE - No changes made")
            print(f"{'='*50}")
            conn.close()
            return True

        # Execute cleanup
        print(f"\n🧹 Deleting old events...")
        cursor.execute("""
            DELETE FROM processed_events
            WHERE datetime(processed_at) < datetime(?)
        """, (threshold,))
        deleted_events = cursor.rowcount
        print(f"✅ Deleted {deleted_events:,} events")

        if has_heartbeats and old_heartbeats > 0:
            print(f"\n🧹 Deleting old heartbeats...")
            cursor.execute("""
                DELETE FROM heartbeats
                WHERE datetime(last_beat) < datetime(?)
            """, (threshold,))
            deleted_heartbeats = cursor.rowcount
            print(f"✅ Deleted {deleted_heartbeats:,} heartbeats")

        # Commit changes
        conn.commit()

        # Run VACUUM to reclaim space
        print(f"\n🗜️  Running VACUUM to reclaim disk space...")
        cursor.execute("VACUUM")
        conn.commit()
        print(f"✅ VACUUM complete")

        conn.close()

        # Get final database size
        final_size = os.path.getsize(db_path)
        space_freed = initial_size - final_size

        print(f"\n{'='*50}")
        print(f"✅ CLEANUP COMPLETE")
        print(f"{'='*50}")
        print(f"Final size: {format_bytes(final_size)}")
        print(f"Space freed: {format_bytes(space_freed)}")
        print(f"Reduction: {(space_freed / initial_size * 100):.1f}%")
        print(f"\nVerify final event count:")

        # Verify final state
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM processed_events")
        remaining_events = cursor.fetchone()[0]
        cursor.execute("SELECT MIN(processed_at), MAX(processed_at) FROM processed_events")
        oldest, newest = cursor.fetchone()
        conn.close()

        print(f"Remaining events: {remaining_events:,}")
        print(f"Date range: {oldest} to {newest}")

        # Warning if database still large
        if final_size > 100 * 1024 * 1024:  # 100MB
            print(f"\n⚠️  WARNING: Database still large ({format_bytes(final_size)})")
            print(f"This may indicate a runaway event generation issue.")
            print(f"Event rate: {remaining_events:,} events in last 7 days")
            daily_rate = remaining_events / 7
            print(f"Average: {daily_rate:,.0f} events/day")

        return True

    except sqlite3.Error as e:
        print(f"❌ DATABASE ERROR: {e}")
        return False
    except Exception as e:
        print(f"❌ ERROR: {e}")
        return False

def main():
    """Main execution"""
    db_path = Path(__file__).parent.parent / "aican" / "state" / "agent_state.db"

    dry_run = "--dry-run" in sys.argv

    success = cleanup_database(str(db_path), dry_run=dry_run)

    if not success:
        sys.exit(1)

    print(f"\n✅ Script completed successfully")
    print(f"Log this execution in monitoring systems")

if __name__ == "__main__":
    main()
