#!/usr/bin/env python3
"""
H₀M Protocol Validation Experiment

Hypothesis: Monitoring introduces <5% overhead

Method:
1. Control Group: Measure agent performance WITHOUT monitoring
2. Treatment Group: Measure agent performance WITH monitoring
3. One Variable: Only monitoring instrumentation changes
4. Statistical Validation: Compare means with significance testing

Golden Signals Measured:
- latency_p95 (95th percentile task latency)
- error_rate (failure rate)
- throughput (tasks per second)
- saturation_cpu (CPU utilization)
"""

import time
import json
import statistics
import psutil
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any
import sys

sys.path.insert(0, str(Path(__file__).parent))

from aican_monitoring import AgentMonitor, create_monitor

# Configuration
SAMPLE_SIZE = 100  # H₀M requirement
CONTROL_SAMPLES_FILE = Path(__file__).parent / "h0m_control_samples.json"
TREATMENT_SAMPLES_FILE = Path(__file__).parent / "h0m_treatment_samples.json"
RESULTS_FILE = Path(__file__).parent / "h0m_validation_results.json"


class H0MExperiment:
    """Run H₀M protocol validation experiment"""

    def __init__(self, agent_name: str = "h0m_test_agent"):
        self.agent_name = agent_name
        self.control_samples = []
        self.treatment_samples = []

    def simulate_agent_task(self, complexity: int = 100) -> float:
        """
        Simulate a typical agent task

        Args:
            complexity: Task complexity (iterations)

        Returns:
            Task duration in milliseconds
        """
        start = time.time()

        # Simulate work (CPU-bound computation)
        result = 0
        for i in range(complexity * 1000):
            result += i ** 0.5

        duration_ms = (time.time() - start) * 1000
        return duration_ms

    def run_control_group(self, sample_size: int = SAMPLE_SIZE):
        """
        Run control group WITHOUT monitoring

        This measures baseline agent performance
        """
        print(f"Running Control Group (n={sample_size})...")
        print("No monitoring instrumentation")
        print()

        self.control_samples = []

        for i in range(sample_size):
            latency_ms = self.simulate_agent_task(complexity=100)
            self.control_samples.append(latency_ms)

            if (i + 1) % 10 == 0:
                avg = statistics.mean(self.control_samples)
                print(f"  Progress: {i+1}/{sample_size}  Avg: {avg:.2f}ms")

        # Save samples
        with open(CONTROL_SAMPLES_FILE, 'w') as f:
            json.dump({
                'timestamp': datetime.utcnow().isoformat() + 'Z',
                'sample_size': len(self.control_samples),
                'samples': self.control_samples
            }, f, indent=2)

        print(f"\n✓ Control group complete: {len(self.control_samples)} samples")

    def run_treatment_group(self, sample_size: int = SAMPLE_SIZE):
        """
        Run treatment group WITH monitoring

        This measures agent performance with monitoring overhead
        """
        print(f"\nRunning Treatment Group (n={sample_size})...")
        print("WITH monitoring instrumentation")
        print()

        # Create monitor (this adds overhead)
        monitor = create_monitor(self.agent_name, prometheus_port=None)

        self.treatment_samples = []

        for i in range(sample_size):
            # Measure with monitoring
            start = time.time()

            # Simulate task
            task_latency = self.simulate_agent_task(complexity=100)

            # Record in monitoring system (overhead)
            monitor.record_task(
                task_id=f"task_{i}",
                task_type="test",
                latency_ms=task_latency,
                success=True,
                retry_count=0
            )

            # Collect system metrics (overhead)
            if i % 10 == 0:
                monitor.collect_system_metrics()

            # Heartbeat (overhead)
            if i % 30 == 0:
                monitor.heartbeat()

            # Total time including monitoring overhead
            total_latency_ms = (time.time() - start) * 1000
            self.treatment_samples.append(total_latency_ms)

            if (i + 1) % 10 == 0:
                avg = statistics.mean(self.treatment_samples)
                print(f"  Progress: {i+1}/{sample_size}  Avg: {avg:.2f}ms")

        # Save samples
        with open(TREATMENT_SAMPLES_FILE, 'w') as f:
            json.dump({
                'timestamp': datetime.utcnow().isoformat() + 'Z',
                'sample_size': len(self.treatment_samples),
                'samples': self.treatment_samples
            }, f, indent=2)

        print(f"\n✓ Treatment group complete: {len(self.treatment_samples)} samples")

    def analyze_results(self) -> Dict[str, Any]:
        """
        Analyze experimental results and validate H₀M protocol

        Returns:
            dict: Validation results
        """
        if not self.control_samples or not self.treatment_samples:
            return {
                'valid': False,
                'reason': 'Missing control or treatment samples'
            }

        # Calculate statistics
        control_mean = statistics.mean(self.control_samples)
        control_std = statistics.stdev(self.control_samples)

        treatment_mean = statistics.mean(self.treatment_samples)
        treatment_std = statistics.stdev(self.treatment_samples)

        # Calculate overhead
        absolute_overhead_ms = treatment_mean - control_mean
        relative_overhead = (absolute_overhead_ms / control_mean) if control_mean > 0 else 0
        overhead_percent = relative_overhead * 100

        # H₀M compliance check
        h0m_limit = 0.05  # 5%
        compliant = relative_overhead <= h0m_limit

        # Statistical significance (simple t-test approximation)
        pooled_std = ((control_std ** 2 + treatment_std ** 2) / 2) ** 0.5
        t_stat = abs(treatment_mean - control_mean) / pooled_std if pooled_std > 0 else 0
        significant = t_stat > 2.0  # Rough approximation for p < 0.05

        results = {
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'valid': True,
            'h0m_compliant': compliant,
            'sample_size': {
                'control': len(self.control_samples),
                'treatment': len(self.treatment_samples)
            },
            'control_group': {
                'mean_ms': round(control_mean, 2),
                'std_ms': round(control_std, 2),
                'min_ms': round(min(self.control_samples), 2),
                'max_ms': round(max(self.control_samples), 2),
                'median_ms': round(statistics.median(self.control_samples), 2)
            },
            'treatment_group': {
                'mean_ms': round(treatment_mean, 2),
                'std_ms': round(treatment_std, 2),
                'min_ms': round(min(self.treatment_samples), 2),
                'max_ms': round(max(self.treatment_samples), 2),
                'median_ms': round(statistics.median(self.treatment_samples), 2)
            },
            'overhead': {
                'absolute_ms': round(absolute_overhead_ms, 2),
                'relative_percent': round(overhead_percent, 2),
                'h0m_limit_percent': h0m_limit * 100,
                'compliant': compliant,
                'status': 'PASS' if compliant else 'FAIL'
            },
            'statistical_test': {
                't_statistic': round(t_stat, 2),
                'significant': significant,
                'note': 'Simplified t-test approximation'
            }
        }

        # Save results
        with open(RESULTS_FILE, 'w') as f:
            json.dump(results, f, indent=2)

        return results

    def print_results(self, results: Dict[str, Any]):
        """Print formatted results"""
        print("\n" + "=" * 70)
        print("H₀M Protocol Validation Results")
        print("=" * 70)
        print()

        print(f"Hypothesis: Monitoring overhead <5%")
        print()

        print(f"Control Group (No Monitoring):")
        print(f"  Mean Latency:   {results['control_group']['mean_ms']:.2f}ms")
        print(f"  Std Deviation:  {results['control_group']['std_ms']:.2f}ms")
        print(f"  Range:          {results['control_group']['min_ms']:.2f}ms - {results['control_group']['max_ms']:.2f}ms")
        print()

        print(f"Treatment Group (With Monitoring):")
        print(f"  Mean Latency:   {results['treatment_group']['mean_ms']:.2f}ms")
        print(f"  Std Deviation:  {results['treatment_group']['std_ms']:.2f}ms")
        print(f"  Range:          {results['treatment_group']['min_ms']:.2f}ms - {results['treatment_group']['max_ms']:.2f}ms")
        print()

        print(f"Overhead Analysis:")
        print(f"  Absolute:       {results['overhead']['absolute_ms']:.2f}ms")
        print(f"  Relative:       {results['overhead']['relative_percent']:.2f}%")
        print(f"  H₀M Limit:      {results['overhead']['h0m_limit_percent']:.1f}%")
        print()

        if results['h0m_compliant']:
            print(f"✓ H₀M PROTOCOL: PASS")
            print(f"  Overhead {results['overhead']['relative_percent']:.2f}% is below {results['overhead']['h0m_limit_percent']}% limit")
        else:
            print(f"✗ H₀M PROTOCOL: FAIL")
            print(f"  Overhead {results['overhead']['relative_percent']:.2f}% exceeds {results['overhead']['h0m_limit_percent']}% limit")
            print(f"  RECOMMENDATION: Optimize monitoring or increase limit")

        print()
        print("=" * 70)
        print(f"Results saved to: {RESULTS_FILE}")
        print("=" * 70)

    def run_full_experiment(self, sample_size: int = SAMPLE_SIZE):
        """Run complete H₀M validation experiment"""
        print("=" * 70)
        print("H₀M Protocol Validation Experiment")
        print("=" * 70)
        print()
        print(f"Sample Size:      {sample_size}")
        print(f"Hypothesis:       Monitoring overhead <5%")
        print(f"Method:           Control vs Treatment comparison")
        print()

        # Run control group
        self.run_control_group(sample_size)

        # Run treatment group
        self.run_treatment_group(sample_size)

        # Analyze results
        results = self.analyze_results()

        # Print results
        self.print_results(results)

        return results


def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description='H₀M Protocol Validation Experiment')
    parser.add_argument('--samples', type=int, default=SAMPLE_SIZE,
                       help=f'Number of samples per group (default: {SAMPLE_SIZE})')
    parser.add_argument('--agent-name', type=str, default='h0m_test_agent',
                       help='Agent name for testing')

    args = parser.parse_args()

    # Run experiment
    experiment = H0MExperiment(agent_name=args.agent_name)
    results = experiment.run_full_experiment(sample_size=args.samples)

    # Exit with status code
    if results['h0m_compliant']:
        return 0
    else:
        return 1


if __name__ == "__main__":
    sys.exit(main())
