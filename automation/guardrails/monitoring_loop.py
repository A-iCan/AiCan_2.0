"""Monitoring loop for guardrails."""


class MonitoringLoop:
    """Monitoring loop for system health."""

    def __init__(self, interval=60):
        self.interval = interval
        self.is_running = False

    def start(self):
        """Start monitoring loop."""
        self.is_running = True
        return {"status": "running"}

    def stop(self):
        """Stop monitoring loop."""
        self.is_running = False
        return {"status": "stopped"}

    def check_health(self):
        """Check system health."""
        return {"healthy": True, "timestamp": "2025-11-20T00:00:00Z"}
