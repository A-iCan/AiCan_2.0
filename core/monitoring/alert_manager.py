#!/usr/bin/env python3
"""
Alert Manager - Evaluate and dispatch alerts based on monitoring metrics

Implements alert rules from p2_dashboard_config.json and dispatches
notifications to configured channels.
"""

import json
import time
import sys
import requests
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Any
from collections import defaultdict

CONFIG_FILE = Path(__file__).parent / "p2_dashboard_config.json"
ALERT_STATE_FILE = Path(__file__).parent / "alert_state.json"
ALERT_HISTORY_FILE = Path(__file__).parent / "alert_history.jsonl"


class AlertManager:
    """Manage alert evaluation and notification"""

    def __init__(self):
        with open(CONFIG_FILE) as f:
            self.config = json.load(f)

        self.alert_rules = self.config['alerts']
        self.notification_channels = self.config['notification_channels']

        # Load alert state
        self.alert_state = self._load_alert_state()

        # Active alerts
        self.active_alerts = {}

    def _load_alert_state(self) -> Dict:
        """Load persisted alert state"""
        if ALERT_STATE_FILE.exists():
            with open(ALERT_STATE_FILE) as f:
                return json.load(f)
        return {}

    def _save_alert_state(self):
        """Save alert state"""
        with open(ALERT_STATE_FILE, 'w') as f:
            json.dump(self.alert_state, f, indent=2)

    def _append_alert_history(self, alert: Dict):
        """Append to alert history"""
        with open(ALERT_HISTORY_FILE, 'a') as f:
            f.write(json.dumps(alert) + '\n')

    def fetch_metrics_from_prometheus(self) -> Dict[str, Dict[str, float]]:
        """Fetch current metrics from all Prometheus endpoints"""
        all_metrics = {}

        for scrape_config in self.config['prometheus_config']['scrape_configs']:
            job_name = scrape_config['job_name']
            target = scrape_config['static_configs'][0]['targets'][0]
            url = f"http://{target}/metrics"

            try:
                response = requests.get(url, timeout=2)
                if response.status_code == 200:
                    all_metrics[job_name] = self._parse_prometheus_metrics(response.text)
            except Exception as e:
                print(f"Error fetching metrics from {job_name}: {e}")

        return all_metrics

    def _parse_prometheus_metrics(self, text: str) -> Dict[str, float]:
        """Parse Prometheus text format"""
        metrics = {}

        for line in text.split('\n'):
            line = line.strip()

            if not line or line.startswith('#'):
                continue

            try:
                if ' ' in line:
                    parts = line.split()
                    metric_name = parts[0].split('{')[0]
                    value = float(parts[-1])
                    metrics[metric_name] = value
            except:
                continue

        return metrics

    def evaluate_alert_rule(self, rule: Dict, metrics: Dict[str, Dict[str, float]]) -> List[Dict]:
        """
        Evaluate alert rule against metrics

        Returns:
            List of triggered alerts
        """
        triggered_alerts = []

        # Parse condition (simple format: "metric_name > threshold")
        condition = rule['condition']

        for agent_name, agent_metrics in metrics.items():
            # Evaluate condition
            if self._evaluate_condition(condition, agent_metrics, agent_name):
                # Check duration requirement
                alert_key = f"{rule['name']}:{agent_name}"

                # Get alert state
                if alert_key not in self.alert_state:
                    self.alert_state[alert_key] = {
                        'first_triggered': datetime.utcnow().isoformat() + 'Z',
                        'last_triggered': datetime.utcnow().isoformat() + 'Z',
                        'count': 1
                    }
                else:
                    self.alert_state[alert_key]['last_triggered'] = datetime.utcnow().isoformat() + 'Z'
                    self.alert_state[alert_key]['count'] += 1

                # Check if duration threshold met
                first_triggered = datetime.fromisoformat(
                    self.alert_state[alert_key]['first_triggered'].replace('Z', '+00:00')
                )
                duration_required = self._parse_duration(rule['duration'])
                time_elapsed = (datetime.utcnow().replace(tzinfo=first_triggered.tzinfo) - first_triggered).total_seconds()

                if time_elapsed >= duration_required:
                    # Alert should fire
                    value = self._extract_value_from_condition(condition, agent_metrics)

                    alert = {
                        'timestamp': datetime.utcnow().isoformat() + 'Z',
                        'name': rule['name'],
                        'agent': agent_name,
                        'severity': rule['severity'],
                        'message': self._format_message(rule['message'], agent_name, value),
                        'value': value,
                        'duration_elapsed': time_elapsed,
                        'notify': rule['notify']
                    }

                    triggered_alerts.append(alert)

            else:
                # Condition no longer met - clear alert state
                alert_key = f"{rule['name']}:{agent_name}"
                if alert_key in self.alert_state:
                    del self.alert_state[alert_key]

        return triggered_alerts

    def _evaluate_condition(self, condition: str, metrics: Dict[str, float], agent_name: str) -> bool:
        """Evaluate alert condition"""
        try:
            # Simple condition parser
            # Format: "metric_name > threshold" or "metric_name == value"

            for op in ['>=', '<=', '==', '>', '<']:
                if op in condition:
                    parts = condition.split(op)
                    metric_name = parts[0].strip()
                    threshold = float(parts[1].strip())

                    value = metrics.get(metric_name, 0)

                    if op == '>':
                        return value > threshold
                    elif op == '<':
                        return value < threshold
                    elif op == '>=':
                        return value >= threshold
                    elif op == '<=':
                        return value <= threshold
                    elif op == '==':
                        return value == threshold

            return False

        except Exception as e:
            print(f"Error evaluating condition '{condition}': {e}")
            return False

    def _extract_value_from_condition(self, condition: str, metrics: Dict[str, float]) -> float:
        """Extract the metric value from condition"""
        for op in ['>=', '<=', '==', '>', '<']:
            if op in condition:
                metric_name = condition.split(op)[0].strip()
                return metrics.get(metric_name, 0)
        return 0

    def _parse_duration(self, duration_str: str) -> float:
        """Parse duration string (e.g., '5m', '2h') to seconds"""
        if not duration_str or duration_str == '0m':
            return 0

        unit = duration_str[-1]
        value = float(duration_str[:-1])

        if unit == 's':
            return value
        elif unit == 'm':
            return value * 60
        elif unit == 'h':
            return value * 3600
        elif unit == 'd':
            return value * 86400

        return 0

    def _format_message(self, template: str, agent_name: str, value: float) -> str:
        """Format alert message with placeholders"""
        message = template.replace('{{agent}}', agent_name)
        message = message.replace('{{value}}', f"{value:.2f}")
        return message

    def dispatch_alert(self, alert: Dict):
        """Dispatch alert to notification channels"""
        for channel_name in alert['notify']:
            channel_config = self.notification_channels.get(channel_name)

            if not channel_config or not channel_config.get('enabled'):
                continue

            if channel_name == 'slack':
                self._send_slack_notification(alert, channel_config)
            elif channel_name == 'email':
                self._send_email_notification(alert, channel_config)
            elif channel_name == 'pagerduty':
                self._send_pagerduty_notification(alert, channel_config)

    def _send_slack_notification(self, alert: Dict, config: Dict):
        """Send Slack notification (stub)"""
        print(f"[SLACK] {alert['severity'].upper()}: {alert['message']}")
        # In production, send to Slack webhook:
        # requests.post(config['webhook_url'], json={'text': alert['message']})

    def _send_email_notification(self, alert: Dict, config: Dict):
        """Send email notification (stub)"""
        print(f"[EMAIL] {alert['severity'].upper()}: {alert['message']}")
        # In production, send via SMTP

    def _send_pagerduty_notification(self, alert: Dict, config: Dict):
        """Send PagerDuty notification (stub)"""
        print(f"[PAGERDUTY] {alert['severity'].upper()}: {alert['message']}")
        # In production, send to PagerDuty API

    def run_evaluation_loop(self, interval_seconds: int = 15):
        """Run continuous alert evaluation loop"""
        print("=" * 70)
        print("Alert Manager Started")
        print(f"Evaluation Interval: {interval_seconds}s")
        print("Press Ctrl+C to stop")
        print("=" * 70)
        print()

        try:
            iteration = 0
            while True:
                iteration += 1

                # Fetch metrics
                metrics = self.fetch_metrics_from_prometheus()

                # Evaluate all alert rules
                all_triggered_alerts = []

                for rule in self.alert_rules:
                    triggered = self.evaluate_alert_rule(rule, metrics)
                    all_triggered_alerts.extend(triggered)

                # Dispatch alerts
                for alert in all_triggered_alerts:
                    self.dispatch_alert(alert)
                    self._append_alert_history(alert)

                # Save state
                self._save_alert_state()

                # Print status
                timestamp = datetime.now().strftime('%H:%M:%S')
                print(f"[{timestamp}] Iteration {iteration}: "
                      f"{len(metrics)} agents, "
                      f"{len(all_triggered_alerts)} alerts")

                if all_triggered_alerts:
                    for alert in all_triggered_alerts:
                        print(f"  [{alert['severity'].upper()}] {alert['message']}")

                time.sleep(interval_seconds)

        except KeyboardInterrupt:
            print("\n\nAlert Manager stopped.")
            self._save_alert_state()


def main():
    """Main entry point"""
    manager = AlertManager()

    # Check if monitoring is running
    try:
        response = requests.get("http://localhost:9101/metrics", timeout=1)
        if response.status_code != 200:
            print("Warning: Monitoring endpoints may not be running")
    except:
        print("Error: Cannot connect to monitoring endpoints")
        print("Start monitoring with: python3 start_monitoring.py")
        return 1

    # Run alert evaluation
    manager.run_evaluation_loop()

    return 0


if __name__ == "__main__":
    sys.exit(main())
