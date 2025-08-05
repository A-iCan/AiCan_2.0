#!/usr/bin/env python3
"""
Baseline Measurement System
Establishes clean baseline metrics without optimization interference
"""

import json
import time
import psutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List
import statistics

class BaselineMeasurement:
    def __init__(self):
        self.data_dir = Path("data/baseline")
        self.data_dir.mkdir(exist_ok=True)
        self.baseline_file = self.data_dir / "baseline_metrics.json"
        
    def get_active_agents(self) -> int:
        """Count actual running agent processes"""
        try:
            # Count Python processes that look like agents
            result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
            agent_count = 0
            
            for line in result.stdout.split('\n'):
                if 'python' in line.lower() and any(agent_name in line.lower() for agent_name in [
                    'agent', 'tu_', 'workflow', 'monitor', 'optimization'
                ]):
                    # Exclude this script itself and grep processes
                    if 'establish_baseline' not in line and 'grep' not in line:
                        agent_count += 1
                        
            return agent_count
        except Exception:
            return 0
    
    def collect_single_measurement(self) -> Dict[str, Any]:
        """Collect a single set of baseline measurements"""
        return {
            'timestamp': datetime.now().isoformat(),
            'memory_percent': psutil.virtual_memory().percent,
            'cpu_percent': psutil.cpu_percent(interval=1),
            'available_memory_gb': psutil.virtual_memory().available / (1024**3),
            'active_agents': self.get_active_agents(),
            'disk_usage_percent': psutil.disk_usage('/').percent,
            'load_average': psutil.getloadavg()[0] if hasattr(psutil, 'getloadavg') else 0
        }
    
    def collect_baseline(self, duration_minutes: int = 5, sample_interval: int = 30) -> Dict[str, Any]:
        """Collect baseline measurements over specified duration"""
        print(f"🔍 Collecting baseline measurements for {duration_minutes} minutes...")
        
        measurements = []
        total_samples = (duration_minutes * 60) // sample_interval
        
        for i in range(total_samples):
            measurement = self.collect_single_measurement()
            measurements.append(measurement)
            
            print(f"📊 Sample {i+1}/{total_samples}: "
                  f"Memory: {measurement['memory_percent']:.1f}%, "
                  f"CPU: {measurement['cpu_percent']:.1f}%, "
                  f"Agents: {measurement['active_agents']}")
            
            if i < total_samples - 1:  # Don't sleep after last measurement
                time.sleep(sample_interval)
        
        # Calculate baseline statistics
        baseline_stats = self._calculate_baseline_stats(measurements)
        
        # Save baseline data
        baseline_data = {
            'collection_start': measurements[0]['timestamp'],
            'collection_end': measurements[-1]['timestamp'],
            'sample_count': len(measurements),
            'sample_interval_seconds': sample_interval,
            'duration_minutes': duration_minutes,
            'baseline_stats': baseline_stats,
            'raw_measurements': measurements
        }
        
        with open(self.baseline_file, 'w') as f:
            json.dump(baseline_data, f, indent=2)
        
        print(f"💾 Baseline saved to {self.baseline_file}")
        return baseline_data
    
    def _calculate_baseline_stats(self, measurements: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate statistical summary of baseline measurements"""
        stats = {}
        
        # Numeric fields to calculate stats for
        numeric_fields = ['memory_percent', 'cpu_percent', 'available_memory_gb', 
                         'active_agents', 'disk_usage_percent', 'load_average']
        
        for field in numeric_fields:
            values = [m[field] for m in measurements if field in m]
            if values:
                stats[field] = {
                    'mean': statistics.mean(values),
                    'median': statistics.median(values),
                    'min': min(values),
                    'max': max(values),
                    'stdev': statistics.stdev(values) if len(values) > 1 else 0,
                    'samples': len(values)
                }
        
        return stats
    
    def display_baseline_summary(self, baseline_data: Dict[str, Any]):
        """Display a summary of baseline measurements"""
        stats = baseline_data['baseline_stats']
        
        print("\n" + "="*60)
        print("📊 BASELINE MEASUREMENT SUMMARY")
        print("="*60)
        print(f"Duration: {baseline_data['duration_minutes']} minutes")
        print(f"Samples: {baseline_data['sample_count']}")
        print(f"Collection: {baseline_data['collection_start']} to {baseline_data['collection_end']}")
        print()
        
        print("📈 SYSTEM PERFORMANCE BASELINE:")
        print(f"Memory Usage: {stats['memory_percent']['mean']:.1f}% (±{stats['memory_percent']['stdev']:.1f}%)")
        print(f"CPU Usage: {stats['cpu_percent']['mean']:.1f}% (±{stats['cpu_percent']['stdev']:.1f}%)")
        print(f"Available Memory: {stats['available_memory_gb']['mean']:.2f}GB")
        print(f"Active Agents: {stats['active_agents']['mean']:.1f} (±{stats['active_agents']['stdev']:.1f})")
        print(f"Disk Usage: {stats['disk_usage_percent']['mean']:.1f}%")
        print()
        
        # Stability assessment
        memory_stability = "STABLE" if stats['memory_percent']['stdev'] < 2.0 else "VOLATILE"
        cpu_stability = "STABLE" if stats['cpu_percent']['stdev'] < 10.0 else "VOLATILE"
        
        print("🎯 STABILITY ASSESSMENT:")
        print(f"Memory Stability: {memory_stability}")
        print(f"CPU Stability: {cpu_stability}")
        print()
        
        return stats

if __name__ == "__main__":
    baseline = BaselineMeasurement()
    baseline_data = baseline.collect_baseline(duration_minutes=2, sample_interval=15)
    baseline.display_baseline_summary(baseline_data)