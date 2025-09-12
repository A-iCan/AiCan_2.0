#!/usr/bin/env python3
"""
Golden Signals Monitor - Google SRE Implementation
Monitors: Latency, Traffic, Errors, Saturation
Enterprise-grade service health monitoring with alerting
"""

import asyncio
import aiohttp
import json
import time
import logging
import argparse
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path

@dataclass
class ServiceConfig:
    name: str
    url: str
    health_endpoint: str = "/health"
    metrics_endpoint: str = "/metrics"
    expected_response_time_ms: int = 100
    error_rate_threshold: float = 0.1  # 0.1% SLO
    saturation_threshold: float = 80.0  # 80% resource usage

@dataclass 
class GoldenSignalMetrics:
    service: str
    timestamp: float
    latency_ms: float
    traffic_rps: float
    error_rate: float
    saturation: float
    http_status: int
    response_size: int
    healthy: bool

class GoldenSignalsMonitor:
    """Enterprise golden signals monitoring following Google SRE practices"""
    
    def __init__(self, config_path: str = None):
        self.services = self._load_service_config(config_path)
        self.metrics_history: List[GoldenSignalMetrics] = []
        self.logger = logging.getLogger(__name__)
        
        # SLO thresholds (Google SRE recommendations)
        self.slo_thresholds = {
            "latency_p95": 100.0,  # 100ms p95 latency
            "availability": 99.9,   # 99.9% availability 
            "error_budget": 0.1,    # 0.1% error budget
        }
        
    def _load_service_config(self, config_path: str = None) -> List[ServiceConfig]:
        """Load service configuration"""
        if config_path and Path(config_path).exists():
            with open(config_path, 'r') as f:
                config_data = json.load(f)
                return [ServiceConfig(**svc) for svc in config_data["services"]]
        
        # Default DevAge services
        return [
            ServiceConfig(
                name="synergy-dashboard",
                url="http://localhost:9004",
                expected_response_time_ms=50
            ),
            ServiceConfig(
                name="devage-bridge", 
                url="http://localhost:9010",
                expected_response_time_ms=25
            ),
            ServiceConfig(
                name="research-hub",
                url="http://localhost:9014",
                expected_response_time_ms=75
            ),
        ]
    
    async def probe_service(self, service: ServiceConfig) -> GoldenSignalMetrics:
        """Probe single service for Golden Signals"""
        start_time = time.time()
        
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=5)) as session:
                # Measure latency and get response
                async with session.get(f"{service.url}{service.health_endpoint}") as response:
                    latency_ms = (time.time() - start_time) * 1000
                    
                    response_text = await response.text()
                    response_size = len(response_text.encode())
                    
                    # Parse health response for additional metrics
                    try:
                        health_data = json.loads(response_text)
                        # Extract saturation metrics if available
                        saturation = health_data.get("golden_signals", {}).get("saturation", 0.0)
                        traffic_rps = health_data.get("golden_signals", {}).get("traffic_qps", 1.0)
                    except (json.JSONDecodeError, KeyError):
                        saturation = 0.0
                        traffic_rps = 1.0
                    
                    # Calculate error rate (binary: success/failure)
                    error_rate = 0.0 if 200 <= response.status < 400 else 100.0
                    
                    # Determine overall health
                    healthy = (
                        200 <= response.status < 400 and
                        latency_ms < service.expected_response_time_ms * 2 and  # 2x threshold
                        error_rate <= service.error_rate_threshold and
                        saturation < service.saturation_threshold
                    )
                    
                    return GoldenSignalMetrics(
                        service=service.name,
                        timestamp=time.time(),
                        latency_ms=latency_ms,
                        traffic_rps=traffic_rps,
                        error_rate=error_rate,
                        saturation=saturation,
                        http_status=response.status,
                        response_size=response_size,
                        healthy=healthy
                    )
        
        except Exception as e:
            self.logger.error(f"Service probe failed for {service.name}: {e}")
            return GoldenSignalMetrics(
                service=service.name,
                timestamp=time.time(),
                latency_ms=5000.0,  # Timeout
                traffic_rps=0.0,
                error_rate=100.0,
                saturation=0.0,
                http_status=0,
                response_size=0,
                healthy=False
            )
    
    async def probe_all_services(self) -> List[GoldenSignalMetrics]:
        """Probe all configured services concurrently"""
        tasks = [self.probe_service(service) for service in self.services]
        metrics = await asyncio.gather(*tasks)
        
        # Store in history
        self.metrics_history.extend(metrics)
        
        # Keep only last 1000 metrics for memory management
        if len(self.metrics_history) > 1000:
            self.metrics_history = self.metrics_history[-1000:]
        
        return metrics
    
    def calculate_slo_compliance(self, window_minutes: int = 60) -> Dict[str, float]:
        """Calculate SLO compliance over time window"""
        cutoff_time = time.time() - (window_minutes * 60)
        recent_metrics = [m for m in self.metrics_history if m.timestamp >= cutoff_time]
        
        if not recent_metrics:
            return {}
        
        compliance = {}
        
        for service_name in set(m.service for m in recent_metrics):
            service_metrics = [m for m in recent_metrics if m.service == service_name]
            
            if not service_metrics:
                continue
            
            # Calculate availability (% of successful requests)
            healthy_count = sum(1 for m in service_metrics if m.healthy)
            availability = (healthy_count / len(service_metrics)) * 100
            
            # Calculate p95 latency
            latencies = sorted([m.latency_ms for m in service_metrics])
            p95_index = int(len(latencies) * 0.95)
            p95_latency = latencies[p95_index] if latencies else 0
            
            # Calculate average error rate
            avg_error_rate = sum(m.error_rate for m in service_metrics) / len(service_metrics)
            
            compliance[service_name] = {
                "availability": availability,
                "p95_latency_ms": p95_latency,
                "avg_error_rate": avg_error_rate,
                "sample_count": len(service_metrics)
            }
        
        return compliance
    
    def check_slo_violations(self, compliance: Dict[str, float]) -> List[Dict[str, str]]:
        """Check for SLO violations and generate alerts"""
        violations = []
        
        for service, metrics in compliance.items():
            # Check availability SLO
            if metrics["availability"] < self.slo_thresholds["availability"]:
                violations.append({
                    "service": service,
                    "type": "availability",
                    "threshold": self.slo_thresholds["availability"],
                    "actual": metrics["availability"],
                    "severity": "critical"
                })
            
            # Check latency SLO
            if metrics["p95_latency_ms"] > self.slo_thresholds["latency_p95"]:
                violations.append({
                    "service": service,
                    "type": "latency", 
                    "threshold": self.slo_thresholds["latency_p95"],
                    "actual": metrics["p95_latency_ms"],
                    "severity": "warning" if metrics["p95_latency_ms"] < 500 else "critical"
                })
            
            # Check error rate SLO
            if metrics["avg_error_rate"] > self.slo_thresholds["error_budget"]:
                violations.append({
                    "service": service,
                    "type": "error_rate",
                    "threshold": self.slo_thresholds["error_budget"], 
                    "actual": metrics["avg_error_rate"],
                    "severity": "critical"
                })
        
        return violations
    
    async def monitor_loop(self, interval_seconds: int = 30):
        """Continuous monitoring loop"""
        self.logger.info(f"Starting Golden Signals monitoring (interval: {interval_seconds}s)")
        
        while True:
            try:
                # Probe all services
                metrics = await self.probe_all_services()
                
                # Log current status
                for metric in metrics:
                    status = "✅" if metric.healthy else "❌"
                    self.logger.info(
                        f"{status} {metric.service}: "
                        f"latency={metric.latency_ms:.1f}ms "
                        f"status={metric.http_status} "
                        f"error_rate={metric.error_rate:.1f}%"
                    )
                
                # Check SLO compliance every 5 probes
                if len(self.metrics_history) % 5 == 0:
                    compliance = self.calculate_slo_compliance()
                    violations = self.check_slo_violations(compliance)
                    
                    if violations:
                        self.logger.warning(f"SLO violations detected: {len(violations)}")
                        for violation in violations:
                            self.logger.warning(
                                f"🚨 {violation['service']} {violation['type']} "
                                f"violation: {violation['actual']:.2f} > {violation['threshold']:.2f}"
                            )
                
                await asyncio.sleep(interval_seconds)
                
            except Exception as e:
                self.logger.error(f"Monitor loop error: {e}")
                await asyncio.sleep(interval_seconds)
    
    def export_metrics(self, output_path: str):
        """Export metrics to JSON file"""
        with open(output_path, 'w') as f:
            json.dump([asdict(m) for m in self.metrics_history], f, indent=2)
        
        self.logger.info(f"Exported {len(self.metrics_history)} metrics to {output_path}")

async def main():
    parser = argparse.ArgumentParser(description="Golden Signals Monitor")
    parser.add_argument("--config", help="Service configuration file")
    parser.add_argument("--interval", type=int, default=30, help="Probe interval in seconds")
    parser.add_argument("--once", action="store_true", help="Run once and exit")
    parser.add_argument("--export", help="Export metrics to JSON file")
    
    args = parser.parse_args()
    
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    monitor = GoldenSignalsMonitor(args.config)
    
    if args.once:
        # Single probe
        metrics = await monitor.probe_all_services()
        for metric in metrics:
            print(f"{metric.service}: latency={metric.latency_ms:.1f}ms healthy={metric.healthy}")
        
        if args.export:
            monitor.export_metrics(args.export)
    else:
        # Continuous monitoring
        await monitor.monitor_loop(args.interval)

if __name__ == "__main__":
    asyncio.run(main())