#!/usr/bin/env python3
"""
Google SRE Golden Signals Engine
Calculates latency, traffic, errors, saturation from agent metrics
"""

import requests
import statistics
from typing import Dict, List, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta
import json

@dataclass
class GoldenSignal:
    name: str
    value: float
    unit: str
    status: str  # green, yellow, red
    threshold: float

class GoldenSignalsEngine:
    def __init__(self, prometheus_url='http://localhost:9090'):
        self.prometheus_url = prometheus_url
        self.cache = {}
        self.cache_ttl = 5  # seconds

    def query_prometheus(self, query: str) -> List[Dict]:
        """Execute PromQL query"""
        try:
            response = requests.get(
                f'{self.prometheus_url}/api/v1/query',
                params={'query': query},
                timeout=5
            )
            if response.status_code == 200:
                data = response.json()
                return data['data']['result']
            else:
                return []
        except Exception as e:
            print(f"⚠️  Prometheus query failed: {e}")
            return []

    def calculate_latency(self, agent_id: str) -> GoldenSignal:
        """P95 latency from agent task execution"""
        query = (
            f'histogram_quantile(0.95, '
            f'rate(agent_execution_seconds_bucket{{agent_id="{agent_id}"}}[5m]))'
        )
        results = self.query_prometheus(query)

        if results and len(results) > 0:
            try:
                value = float(results[0]['value'][1])
                # Thresholds: green <100ms, yellow <500ms, red >500ms
                status = 'green' if value < 0.1 else ('yellow' if value < 0.5 else 'red')
            except (ValueError, IndexError):
                value = 0
                status = 'gray'
        else:
            value = 0
            status = 'gray'

        return GoldenSignal(
            name='Latency (P95)',
            value=value,
            unit='seconds',
            status=status,
            threshold=0.1
        )

    def calculate_error_rate(self, agent_id: str) -> GoldenSignal:
        """Error rate percentage"""
        query = (
            f'100 * ('
            f'rate(agent_errors_total{{agent_id="{agent_id}"}}[5m]) / '
            f'(rate(agent_task_completions_total{{agent_id="{agent_id}"}}[5m]) + 0.001)'
            f')'
        )
        results = self.query_prometheus(query)

        if results and len(results) > 0:
            try:
                value = float(results[0]['value'][1])
                # Thresholds: green <0.1%, yellow <1%, red >1%
                status = 'green' if value < 0.1 else ('yellow' if value < 1.0 else 'red')
            except (ValueError, IndexError):
                value = 0
                status = 'gray'
        else:
            value = 0
            status = 'gray'

        return GoldenSignal(
            name='Error Rate',
            value=value,
            unit='%',
            status=status,
            threshold=0.1
        )

    def calculate_throughput(self, agent_id: str) -> GoldenSignal:
        """Requests per second (QPS)"""
        query = f'rate(agent_task_completions_total{{agent_id="{agent_id}"}}[1m])'
        results = self.query_prometheus(query)

        if results and len(results) > 0:
            try:
                value = float(results[0]['value'][1])
                # Thresholds: depends on agent type (default: green >0, yellow >100, red >1000)
                status = 'green' if value > 0 else 'yellow'
            except (ValueError, IndexError):
                value = 0
                status = 'gray'
        else:
            value = 0
            status = 'gray'

        return GoldenSignal(
            name='Throughput (QPS)',
            value=value,
            unit='requests/sec',
            status=status,
            threshold=0
        )

    def calculate_saturation(self, agent_id: str) -> GoldenSignal:
        """Resource utilization percentage"""
        query = f'agent_queue_depth{{agent_id="{agent_id}"}}'
        results = self.query_prometheus(query)

        if results and len(results) > 0:
            try:
                queue_depth = float(results[0]['value'][1])
                # Approximate saturation as queue depth (0-100%)
                value = min(queue_depth * 10, 100)  # 10+ queued = 100%
                # Thresholds: green <60%, yellow <80%, red >80%
                status = 'green' if value < 60 else ('yellow' if value < 80 else 'red')
            except (ValueError, IndexError):
                value = 0
                status = 'gray'
        else:
            value = 0
            status = 'gray'

        return GoldenSignal(
            name='Saturation',
            value=value,
            unit='%',
            status=status,
            threshold=80
        )

    def get_all_signals(self, agent_id: str) -> Dict[str, GoldenSignal]:
        """Get all 4 Golden Signals"""
        return {
            'latency': self.calculate_latency(agent_id),
            'error_rate': self.calculate_error_rate(agent_id),
            'throughput': self.calculate_throughput(agent_id),
            'saturation': self.calculate_saturation(agent_id),
        }

    def format_for_display(self, agent_id: str) -> str:
        """Format signals for CLI/dashboard display"""
        signals = self.get_all_signals(agent_id)

        output = f"\n🔍 Golden Signals for {agent_id}\n"
        output += "=" * 50 + "\n"

        for name, signal in signals.items():
            status_emoji = '🟢' if signal.status == 'green' else ('🟡' if signal.status == 'yellow' else '🔴')
            output += f"{status_emoji} {signal.name:20} {signal.value:10.2f} {signal.unit:15}\n"

        return output

if __name__ == '__main__':
    engine = GoldenSignalsEngine()
    print(engine.format_for_display('agent-001'))
    print(engine.format_for_display('agent-002'))
