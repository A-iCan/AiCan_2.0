#!/usr/bin/env python3
"""
Measurement Logger for H1/E1 and E1 Experiments
Usage: python3 log_measurement.py <experiment> <metric> <value> [timestamp]
"""
import json
import sys
from pathlib import Path
from datetime import datetime, timezone

measurements_dir = Path('/Users/nguythe/DevAge/measurements')

def log_h1_e1_phase(phase, start_time=None, end_time=None):
    """Log H1/E1 phase completion"""
    tracker_path = measurements_dir / 'h1_e1_tracker.json'
    with tracker_path.open('r') as f:
        tracker = json.load(f)
    
    if start_time:
        tracker['phases'][phase]['start'] = start_time
    if end_time:
        tracker['phases'][phase]['end'] = end_time
        if tracker['phases'][phase]['start']:
            start = datetime.fromisoformat(tracker['phases'][phase]['start'].replace('Z', '+00:00'))
            end = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
            duration = int((end - start).total_seconds() / 60)
            tracker['phases'][phase]['duration_minutes'] = duration
            tracker['phases'][phase]['status'] = 'COMPLETE'
    
    # Calculate total
    total = sum(p.get('duration_minutes', 0) or 0 for p in tracker['phases'].values())
    tracker['total_duration_minutes'] = total
    
    with tracker_path.open('w') as f:
        json.dump(tracker, f, indent=2)
    
    print(f'✅ Logged {phase}: {tracker["phases"][phase].get("duration_minutes", "pending")} minutes')
    print(f'   Total: {total} / {tracker["target_minutes"]} minutes ({total/tracker["target_minutes"]*100:.1f}%)')

def log_e1_metric(metric, value, correlation_id=None):
    """Log E1 metric"""
    tracker_path = measurements_dir / 'e1_metrics_tracker.json'
    with tracker_path.open('r') as f:
        tracker = json.load(f)
    
    if metric == 'P2_time_to_insight':
        tracker['metrics']['P2_time_to_insight']['measurements'].append({
            'value': value,
            'correlation_id': correlation_id,
            'timestamp': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
        })
        # Recalculate median
        values = [m['value'] for m in tracker['metrics']['P2_time_to_insight']['measurements']]
        if values:
            tracker['metrics']['P2_time_to_insight']['current_median'] = sorted(values)[len(values)//2]
    
    elif metric == 'G1_actionability':
        tracker['metrics']['G1_actionability']['ratings'].append({
            'rating': value,
            'correlation_id': correlation_id,
            'timestamp': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
        })
        # Recalculate average
        ratings = [r['rating'] for r in tracker['metrics']['G1_actionability']['ratings']]
        if ratings:
            tracker['metrics']['G1_actionability']['current_average'] = sum(ratings) / len(ratings)
    
    elif metric == 'G3_malformed_messages':
        tracker['metrics']['G3_malformed_messages']['current_weekly_count'] += value
    
    with tracker_path.open('w') as f:
        json.dump(tracker, f, indent=2)
    
    print(f'✅ Logged {metric}: {value}')

if __name__ == '__main__':
    if len(sys.argv) < 3:
        print('Usage: log_measurement.py <experiment> <metric/phase> <value> [timestamp]')
        sys.exit(1)
    
    experiment = sys.argv[1]
    metric_or_phase = sys.argv[2]
    value = sys.argv[3] if len(sys.argv) > 3 else None
    
    if experiment == 'H1/E1':
        if metric_or_phase in ['scaffold', 'integration', 'testing', 'deployment', 'verification']:
            end_time = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
            log_h1_e1_phase(metric_or_phase, end_time=end_time)
    elif experiment == 'E1':
        if metric_or_phase in ['P2_time_to_insight', 'G1_actionability', 'G3_malformed_messages']:
            log_e1_metric(metric_or_phase, float(value) if value else 0)
