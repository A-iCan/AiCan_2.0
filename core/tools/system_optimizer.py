#!/usr/bin/env python3
"""
System Optimizer - Autonomous optimization and cleanup
Runs periodically to maintain system health
"""

import json
import shutil
from pathlib import Path
from datetime import datetime, timezone, timedelta
from typing import Dict, List

ROOT = Path.home() / 'DevAge'
COORDINATION = ROOT / 's23g' / 'coordination'
OUTCOME_LOCKS = ROOT / 's23g' / 'outcome_locks'
MONITORING = ROOT / 's23g' / 'monitoring'
OPTIMIZATION_LOG = MONITORING / 'system_optimization.jsonl'


class SystemOptimizer:
    """Autonomous system optimization"""

    def __init__(self):
        self.optimizations = []

    def log_optimization(self, event: Dict):
        """Log optimization events"""
        event['timestamp'] = datetime.now(timezone.utc).isoformat()
        OPTIMIZATION_LOG.parent.mkdir(parents=True, exist_ok=True)
        with open(OPTIMIZATION_LOG, 'a') as f:
            f.write(json.dumps(event) + '\n')
        self.optimizations.append(event)

    def archive_old_coordination_files(self, days: int = 7) -> int:
        """Archive coordination files older than N days"""
        archive_dir = COORDINATION / '.archive'
        archive_dir.mkdir(exist_ok=True)

        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        archived = 0

        for f in COORDINATION.glob('*.json'):
            if f.name.startswith('.'):
                continue

            mtime = datetime.fromtimestamp(f.stat().st_mtime, tz=timezone.utc)
            if mtime < cutoff:
                # Move to archive
                dest = archive_dir / f.name
                shutil.move(str(f), str(dest))
                archived += 1

        if archived > 0:
            self.log_optimization({
                'event': 'coordination_files_archived',
                'count': archived,
                'days_threshold': days
            })

        return archived

    def cleanup_stale_heartbeats(self, hours: int = 24) -> int:
        """Remove heartbeat files older than N hours"""
        cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
        removed = 0

        for f in OUTCOME_LOCKS.glob('*_HEARTBEAT.json'):
            mtime = datetime.fromtimestamp(f.stat().st_mtime, tz=timezone.utc)
            if mtime < cutoff:
                # Check if process still running
                try:
                    data = json.loads(f.read_text())
                    status = data.get('status')

                    # Only remove if not RUNNING
                    if status != 'RUNNING':
                        f.unlink()
                        removed += 1
                except:
                    # Corrupted file, remove it
                    f.unlink()
                    removed += 1

        if removed > 0:
            self.log_optimization({
                'event': 'stale_heartbeats_removed',
                'count': removed,
                'hours_threshold': hours
            })

        return removed

    def consolidate_outcome_locks(self, keep_recent: int = 100) -> int:
        """Archive old outcome locks, keep recent N"""
        archive_dir = OUTCOME_LOCKS / '.archive'
        archive_dir.mkdir(exist_ok=True)

        # Get all outcome locks sorted by modification time
        locks = sorted(
            [f for f in OUTCOME_LOCKS.glob('*.json') if not f.name.endswith('_HEARTBEAT.json')],
            key=lambda x: x.stat().st_mtime,
            reverse=True
        )

        # Archive old ones
        archived = 0
        for f in locks[keep_recent:]:
            dest = archive_dir / f.name
            shutil.move(str(f), str(dest))
            archived += 1

        if archived > 0:
            self.log_optimization({
                'event': 'outcome_locks_archived',
                'count': archived,
                'kept_recent': keep_recent
            })

        return archived

    def detect_duplicate_files(self) -> List[Dict]:
        """Detect duplicate coordination files"""
        seen = {}
        duplicates = []

        for f in COORDINATION.glob('*.json'):
            if f.name.startswith('.'):
                continue

            try:
                data = json.loads(f.read_text())
                coord_id = data.get('coordination_id')

                if coord_id:
                    if coord_id in seen:
                        duplicates.append({
                            'coordination_id': coord_id,
                            'files': [seen[coord_id], str(f)]
                        })
                    else:
                        seen[coord_id] = str(f)
            except:
                pass

        if duplicates:
            self.log_optimization({
                'event': 'duplicates_detected',
                'count': len(duplicates),
                'details': duplicates
            })

        return duplicates

    def optimize_log_files(self, max_size_mb: int = 10) -> int:
        """Rotate log files larger than N MB"""
        rotated = 0
        max_size = max_size_mb * 1024 * 1024

        for log_file in MONITORING.glob('*.log'):
            if log_file.stat().st_size > max_size:
                # Rotate log
                timestamp = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
                archive_name = log_file.with_suffix(f'.{timestamp}.log')
                shutil.move(str(log_file), str(archive_name))

                # Create new empty log
                log_file.touch()
                rotated += 1

        if rotated > 0:
            self.log_optimization({
                'event': 'log_files_rotated',
                'count': rotated,
                'max_size_mb': max_size_mb
            })

        return rotated

    def run_full_optimization(self) -> Dict:
        """Run all optimization tasks"""
        print("🔧 Starting system optimization...")

        results = {
            'coordination_archived': self.archive_old_coordination_files(days=7),
            'heartbeats_cleaned': self.cleanup_stale_heartbeats(hours=24),
            'outcome_locks_archived': self.consolidate_outcome_locks(keep_recent=100),
            'duplicates_detected': len(self.detect_duplicate_files()),
            'logs_rotated': self.optimize_log_files(max_size_mb=10)
        }

        total_actions = sum(v for v in results.values() if isinstance(v, int))

        print(f"✅ Optimization complete: {total_actions} actions performed")
        for key, value in results.items():
            if isinstance(value, int) and value > 0:
                print(f"   {key}: {value}")

        self.log_optimization({
            'event': 'full_optimization_complete',
            'results': results
        })

        return results


def main():
    """Run system optimization"""
    optimizer = SystemOptimizer()
    results = optimizer.run_full_optimization()

    # Write summary
    summary_file = MONITORING / 'optimization_summary.json'
    with open(summary_file, 'w') as f:
        json.dump({
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'results': results
        }, f, indent=2)

    print(f"\n📝 Summary: {summary_file}")


if __name__ == '__main__':
    main()
