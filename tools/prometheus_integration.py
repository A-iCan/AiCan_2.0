#!/usr/bin/env python3
"""
Prometheus Integration Module for Unified Monitoring Dashboard
Bridges GoldenSignalsEngine with dashboard for real metric visualization
"""

import requests
import logging
from typing import Dict, Optional, List
from dataclasses import dataclass
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


@dataclass
class MetricSignal:
    """Represents a single metric signal with status"""
    name: str
    value: float
    unit: str
    status: str  # green, yellow, red, gray
    threshold: float
    timestamp: datetime


class PrometheusClient:
    """Client for querying Prometheus metrics"""

    def __init__(self, prometheus_url: str = 'http://localhost:9090'):
        self.prometheus_url = prometheus_url
        self.timeout = 5

    def query(self, query: str) -> List[Dict]:
        """Execute PromQL query"""
        try:
            response = requests.get(
                f'{self.prometheus_url}/api/v1/query',
                params={'query': query},
                timeout=self.timeout
            )
            if response.status_code == 200:
                data = response.json()
                return data.get('data', {}).get('result', [])
            else:
                logger.warning(f"Prometheus query failed with status {response.status_code}")
                return []
        except Exception as e:
            logger.error(f"Prometheus query error: {e}")
            return []

    def query_range(self, query: str, start_time: datetime, end_time: datetime, step: str = '1m') -> List[Dict]:
        """Execute PromQL range query"""
        try:
            start_timestamp = int(start_time.timestamp())
            end_timestamp = int(end_time.timestamp())

            response = requests.get(
                f'{self.prometheus_url}/api/v1/query_range',
                params={
                    'query': query,
                    'start': start_timestamp,
                    'end': end_timestamp,
                    'step': step
                },
                timeout=self.timeout
            )
            if response.status_code == 200:
                data = response.json()
                return data.get('data', {}).get('result', [])
            else:
                return []
        except Exception as e:
            logger.error(f"Prometheus range query error: {e}")
            return []


class GoldenSignalsAggregator:
    """Aggregates golden signals from Prometheus metrics"""

    def __init__(self, prometheus_client: PrometheusClient):
        self.client = prometheus_client

    def calculate_latency(self, agent_id: str) -> MetricSignal:
        """Calculate P95 latency for agent"""
        query = (
            f'histogram_quantile(0.95, '
            f'rate(agent_execution_seconds_bucket{{agent_id="{agent_id}"}}[5m]))'
        )
        results = self.client.query(query)

        if results and len(results) > 0:
            try:
                value = float(results[0]['value'][1])
                # Thresholds: green <100ms, yellow <500ms, red >500ms
                status = 'green' if value < 0.1 else ('yellow' if value < 0.5 else 'red')
            except (ValueError, IndexError, TypeError):
                value = 0
                status = 'gray'
        else:
            value = 0
            status = 'gray'

        return MetricSignal(
            name='Latency (P95)',
            value=value,
            unit='seconds',
            status=status,
            threshold=0.1,
            timestamp=datetime.now()
        )

    def calculate_error_rate(self, agent_id: str) -> MetricSignal:
        """Calculate error rate percentage"""
        query = (
            f'100 * ('
            f'rate(agent_errors_total{{agent_id="{agent_id}"}}[5m]) / '
            f'(rate(agent_task_completions_total{{agent_id="{agent_id}"}}[5m]) + 0.001)'
            f')'
        )
        results = self.client.query(query)

        if results and len(results) > 0:
            try:
                value = float(results[0]['value'][1])
                # Thresholds: green <0.1%, yellow <1%, red >1%
                status = 'green' if value < 0.1 else ('yellow' if value < 1.0 else 'red')
            except (ValueError, IndexError, TypeError):
                value = 0
                status = 'gray'
        else:
            value = 0
            status = 'gray'

        return MetricSignal(
            name='Error Rate',
            value=value,
            unit='%',
            status=status,
            threshold=0.1,
            timestamp=datetime.now()
        )

    def calculate_throughput(self, agent_id: str) -> MetricSignal:
        """Calculate requests per second (QPS)"""
        query = f'rate(agent_task_completions_total{{agent_id="{agent_id}"}}[1m])'
        results = self.client.query(query)

        if results and len(results) > 0:
            try:
                value = float(results[0]['value'][1])
                # Green if any throughput, yellow/red based on volume
                status = 'green' if value > 0 else 'yellow'
            except (ValueError, IndexError, TypeError):
                value = 0
                status = 'gray'
        else:
            value = 0
            status = 'gray'

        return MetricSignal(
            name='Throughput (QPS)',
            value=value,
            unit='requests/sec',
            status=status,
            threshold=0,
            timestamp=datetime.now()
        )

    def calculate_saturation(self, agent_id: str) -> MetricSignal:
        """Calculate resource saturation percentage"""
        query = f'agent_queue_depth{{agent_id="{agent_id}"}}'
        results = self.client.query(query)

        if results and len(results) > 0:
            try:
                queue_depth = float(results[0]['value'][1])
                # Approximate saturation as queue depth (0-100%)
                value = min(queue_depth * 10, 100)
                # Thresholds: green <60%, yellow <80%, red >80%
                status = 'green' if value < 60 else ('yellow' if value < 80 else 'red')
            except (ValueError, IndexError, TypeError):
                value = 0
                status = 'gray'
        else:
            value = 0
            status = 'gray'

        return MetricSignal(
            name='Saturation',
            value=value,
            unit='%',
            status=status,
            threshold=80,
            timestamp=datetime.now()
        )

    def get_all_signals(self, agent_id: str) -> Dict[str, MetricSignal]:
        """Get all 4 Golden Signals"""
        return {
            'latency': self.calculate_latency(agent_id),
            'error_rate': self.calculate_error_rate(agent_id),
            'throughput': self.calculate_throughput(agent_id),
            'saturation': self.calculate_saturation(agent_id),
        }

    def get_active_agents(self) -> List[str]:
        """Get list of active agents from metrics"""
        try:
            # Query all agent_execution_seconds metrics
            query = 'group by (agent_id) (agent_execution_seconds)'
            results = self.client.query(query)

            agents = []
            for result in results:
                agent_id = result.get('metric', {}).get('agent_id')
                if agent_id:
                    agents.append(agent_id)
            return sorted(list(set(agents)))
        except Exception as e:
            logger.error(f"Error getting active agents: {e}")
            return []


class DashboardMetricsProvider:
    """Provides metrics for dashboard integration"""

    def __init__(self, prometheus_url: str = 'http://localhost:9090'):
        self.client = PrometheusClient(prometheus_url)
        self.aggregator = GoldenSignalsAggregator(self.client)

    def get_golden_signals_for_dashboard(self, agent_id: str) -> Dict:
        """Get golden signals formatted for Streamlit dashboard"""
        signals = self.aggregator.get_all_signals(agent_id)

        return {
            'agent_id': agent_id,
            'timestamp': datetime.now().isoformat(),
            'signals': {
                name: {
                    'value': signal.value,
                    'unit': signal.unit,
                    'status': signal.status,
                    'threshold': signal.threshold
                }
                for name, signal in signals.items()
            },
            'health_score': self._calculate_health_score(signals)
        }

    def get_agent_metrics_summary(self) -> Dict:
        """Get summary metrics for all active agents"""
        agents = self.aggregator.get_active_agents()

        summary = {
            'timestamp': datetime.now().isoformat(),
            'total_agents': len(agents),
            'agents': {}
        }

        for agent_id in agents:
            summary['agents'][agent_id] = self.get_golden_signals_for_dashboard(agent_id)

        return summary

    def _calculate_health_score(self, signals: Dict[str, MetricSignal]) -> float:
        """Calculate overall health score (0-100) from signals"""
        score_weights = {
            'latency': (1.0, 'green'),  # (weight, best_status)
            'error_rate': (1.0, 'green'),
            'throughput': (0.5, 'green'),
            'saturation': (1.0, 'green')
        }

        total_weight = 0
        total_score = 0

        for signal_name, (weight, best_status) in score_weights.items():
            if signal_name in signals:
                signal = signals[signal_name]
                # Map status to score: green=100, yellow=60, red=20, gray=0
                status_scores = {'green': 100, 'yellow': 60, 'red': 20, 'gray': 0}
                signal_score = status_scores.get(signal.status, 0)

                total_score += signal_score * weight
                total_weight += weight

        return (total_score / total_weight) if total_weight > 0 else 0


if __name__ == '__main__':
    # Test the integration
    provider = DashboardMetricsProvider()

    print("Testing Prometheus Integration...")
    print()

    # Get active agents
    agents = provider.aggregator.get_active_agents()
    print(f"Active agents: {agents}")
    print()

    # Get metrics for first agent if available
    if agents:
        agent_id = agents[0]
        summary = provider.get_golden_signals_for_dashboard(agent_id)
        print(f"Golden Signals for {agent_id}:")
        print(f"  Health Score: {summary['health_score']:.1f}/100")
        for signal_name, signal_data in summary['signals'].items():
            print(f"  {signal_name}: {signal_data['value']:.2f} {signal_data['unit']} [{signal_data['status']}]")
